"""LangGraph agent workflow with a human approval interrupt.

DEMO behaviour is deterministic: there is no LLM reasoning and no external tool.
The only side effect is creating a demonstration ticket in PostgreSQL, and only
after a different, authorised user has approved the exact arguments.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any, TypedDict

from langgraph.graph import END, StateGraph
from langgraph.types import interrupt
from sqlalchemy import select

from enterprise_platform.agents.tool_registry import get_tool, validate_tool_arguments
from enterprise_platform.core.audit import record_audit
from enterprise_platform.database import get_session_factory
from enterprise_platform.database.models import (
    AgentAction,
    AgentApproval,
    AgentRun,
    DemoTicket,
)

APPROVAL_TTL = timedelta(hours=1)


class AgentState(TypedDict, total=False):
    run_id: str
    tenant_id: int
    user_id: int
    incident_id: str
    title: str
    description: str
    diagnosis: dict[str, Any]
    tool_name: str
    tool_arguments: dict[str, Any]
    approval_id: str
    decision: str
    status: str
    tool_result: dict[str, Any]
    error: str


def argument_hash(arguments: dict[str, Any]) -> str:
    return hashlib.sha256(json.dumps(arguments, sort_keys=True).encode()).hexdigest()


def validate_request(state: AgentState) -> AgentState:
    missing = [k for k in ("run_id", "incident_id", "title", "description") if not state.get(k)]
    if missing:
        return {"status": "FAILED", "error": f"Missing fields: {', '.join(missing)}"}
    return {"status": "RUNNING"}


def agent_reasoning(state: AgentState) -> AgentState:
    """Deterministic DEMO diagnosis (read-only, LOW risk). No model is called."""
    return {
        "diagnosis": {
            "mode": "DEMO_DETERMINISTIC",
            "summary": f"Synthetic diagnosis for incident {state['incident_id']}",
            "recommendation": "Open a ticket for an operator to follow up",
        }
    }


def propose_tool(state: AgentState) -> AgentState:
    return {
        "tool_name": "generate_demo_ticket",
        "tool_arguments": {
            "incident_id": state["incident_id"],
            "tenant_id": state["tenant_id"],
            "title": state["title"],
            "description": state["description"],
        },
    }


def evaluate_security(state: AgentState) -> AgentState:
    """Deny by default: unknown tools and invalid arguments stop the run."""
    tool = get_tool(state["tool_name"])
    valid, error = validate_tool_arguments(state["tool_name"], state["tool_arguments"])
    if tool is None or not valid:
        return {"status": "FAILED", "error": error or "Unknown tool"}
    if not tool.approval_required:
        return {"decision": "NOT_REQUIRED"}

    approval_id = f"apr_{uuid.uuid4().hex}"
    principal = {"tenant_id": state["tenant_id"], "user_id": state["user_id"]}
    with get_session_factory()() as db:
        db.add(
            AgentApproval(
                approval_id=approval_id,
                run_id=state["run_id"],
                tenant_id=state["tenant_id"],
                user_id=state["user_id"],
                tool_name=tool.name,
                risk_level=tool.risk_level.value,
                approved_arguments=state["tool_arguments"],
                argument_hash=argument_hash(state["tool_arguments"]),
                expires_at=datetime.now(UTC) + APPROVAL_TTL,
            )
        )
        db.add(
            AgentAction(
                run_id=state["run_id"],
                tenant_id=state["tenant_id"],
                action_type="PROPOSE",
                tool_name=tool.name,
                arguments=state["tool_arguments"],
                status="COMPLETED",
            )
        )
        record_audit(
            db, principal, "agent.tool.proposed",
            resource_type="agent_run", correlation_id=state["run_id"],
        )
        db.commit()
    return {"approval_id": approval_id, "status": "WAITING_FOR_APPROVAL"}


def human_approval(state: AgentState) -> AgentState:
    """Pause until the approval endpoint resumes the graph with a decision."""
    decision = interrupt({"approval_id": state["approval_id"]})
    if decision != "APPROVED":
        return {"decision": "REJECTED", "status": "REJECTED"}
    return {"decision": "APPROVED", "status": "APPROVED"}


def execute_tool(state: AgentState) -> AgentState:
    """Create the demo ticket, re-checking the approval at execution time."""
    with get_session_factory()() as db:
        approval = db.scalars(
            select(AgentApproval)
            .where(
                AgentApproval.approval_id == state["approval_id"],
                AgentApproval.tenant_id == state["tenant_id"],
            )
            .with_for_update()
        ).first()
        if (
            approval is None
            or approval.approval_outcome != "APPROVED"
            or approval.used_for_run_id is not None
            or approval.argument_hash != argument_hash(state["tool_arguments"])
        ):
            return {"status": "FAILED", "error": "Approval is missing, used or does not match"}

        args = approval.approved_arguments
        ticket_id = f"TCK-{uuid.uuid4().hex[:12].upper()}"
        db.add(
            DemoTicket(
                ticket_id=ticket_id,
                tenant_id=state["tenant_id"],
                title=args["title"],
                description=args["description"],
                related_run_id=state["run_id"],
            )
        )
        approval.used_for_run_id = state["run_id"]
        result = {"ticket_id": ticket_id, "title": args["title"], "status": "OPEN"}
        db.add(
            AgentAction(
                run_id=state["run_id"],
                tenant_id=state["tenant_id"],
                action_type="EXECUTE",
                tool_name=approval.tool_name,
                arguments=args,
                result=result,
                status="COMPLETED",
                executed_at=datetime.now(UTC),
            )
        )
        db.commit()
    return {"tool_result": result, "status": "COMPLETED"}


def record_result(state: AgentState) -> AgentState:
    """Persist the final run state and its audit event."""
    principal = {"tenant_id": state["tenant_id"], "user_id": state["user_id"]}
    with get_session_factory()() as db:
        run = db.scalars(select(AgentRun).where(AgentRun.run_id == state["run_id"])).one()
        run.status = state["status"]
        run.current_node = "audit_recording"
        run.tool_result = state.get("tool_result")
        run.error = state.get("error")
        record_audit(
            db, principal, "agent.run.finished",
            resource_type="agent_run", resource_id=run.id,
            outcome=state["status"], correlation_id=state["run_id"],
        )
        db.commit()
    return {}


def build_agent_workflow() -> StateGraph:
    graph = StateGraph(AgentState)
    graph.add_node("request_validation", validate_request)
    graph.add_node("agent_reasoning", agent_reasoning)
    graph.add_node("tool_proposal", propose_tool)
    graph.add_node("security_policy", evaluate_security)
    graph.add_node("human_approval", human_approval)
    graph.add_node("tool_execution", execute_tool)
    graph.add_node("audit_recording", record_result)
    graph.set_entry_point("request_validation")

    def unless_failed(next_node: str):
        return lambda s: "audit_recording" if s["status"] == "FAILED" else next_node

    targets = ["agent_reasoning", "human_approval", "tool_execution", "audit_recording"]
    graph.add_conditional_edges("request_validation", unless_failed("agent_reasoning"), targets)
    graph.add_edge("agent_reasoning", "tool_proposal")
    graph.add_edge("tool_proposal", "security_policy")
    graph.add_conditional_edges("security_policy", unless_failed("human_approval"), targets)
    graph.add_conditional_edges(
        "human_approval",
        lambda s: "tool_execution" if s["decision"] == "APPROVED" else "audit_recording",
        targets,
    )
    graph.add_edge("tool_execution", "audit_recording")
    graph.add_edge("audit_recording", END)
    return graph
