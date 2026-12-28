from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from langgraph.graph import END, StateGraph


class WorkflowStatus(Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    WAITING_FOR_APPROVAL = "WAITING_FOR_APPROVAL"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    EXPIRED = "EXPIRED"


@dataclass
class AgentState:
    """Typed state for the LangGraph agent workflow."""
    
    # Execution context
    run_id: str = ""
    thread_id: str = ""
    tenant_id: int = 0
    user_id: int | None = None
    agent_id: str = ""
    workflow_version: str = "1.0.0"
    
    # Execution status
    status: WorkflowStatus = WorkflowStatus.PENDING
    current_node: str = ""
    
    # Tool proposal and approval
    tool_proposal: str = ""
    tool_arguments: dict[str, Any] = field(default_factory=dict)
    approval_state: WorkflowStatus = WorkflowStatus.PENDING
    approval_id: str = ""
    approved_arguments: dict[str, Any] = field(default_factory=dict)
    
    # Results and errors
    tool_result: dict[str, Any] | None = None
    error: str | None = None
    
    # Audit trail
    execution_steps: list[str] = field(default_factory=list)
    audit_events: list[dict[str, Any]] = field(default_factory=list)


class WorkflowNode(Enum):
    """Explicit workflow nodes."""
    
    REQUEST_VALIDATION = "request_validation"
    CONTEXT_LOADING = "context_loading"
    AGENT_REASONING = "agent_reasoning"
    TOOL_PROPOSAL = "tool_proposal"
    SECURITY_POLICY = "security_policy"
    HUMAN_APPROVAL = "human_approval"
    TOOL_EXECUTION = "tool_execution"
    RESULT_VERIFICATION = "result_verification"
    AUDIT_RECORDING = "audit_recording"
    FINAL_RESPONSE = "final_response"


def validate_request(state: AgentState) -> AgentState:
    """Node 1: Validate the incoming request."""
    state.execution_steps.append("request_validation")
    state.status = WorkflowStatus.RUNNING
    state.current_node = WorkflowNode.REQUEST_VALIDATION.value
    
    # Basic validation - ensure required fields are present
    if not state.run_id:
        state.error = "Missing run_id"
        state.status = WorkflowStatus.FAILED
        return state
    
    if not state.agent_id:
        state.error = "Missing agent_id"
        state.status = WorkflowStatus.FAILED
        return state
    
    state.execution_steps.append("request_validation_completed")
    return state


def load_context(state: AgentState) -> AgentState:
    """Node 2: Load context - tenant, user, prior state."""
    state.execution_steps.append("context_loading")
    state.current_node = WorkflowNode.CONTEXT_LOADING.value
    
    # In a real implementation, this would load from database
    # For now, just record the step
    state.execution_steps.append("context_loading_completed")
    return state


def agent_reasoning(state: AgentState) -> AgentState:
    """Node 3: Agent reasoning - determine what needs to be done."""
    state.execution_steps.append("agent_reasoning")
    state.current_node = WorkflowNode.AGENT_REASONING.value
    
    # Placeholder for LLM reasoning
    # The LLM would analyze the situation and propose tools
    if state.status != WorkflowStatus.RUNNING:
        state.status = WorkflowStatus.FAILED
        return state
    
    state.execution_steps.append("agent_reasoning_completed")
    return state


def propose_tool(state: AgentState) -> AgentState:
    """Node 4: Propose which tool to execute."""
    state.execution_steps.append("tool_proposal")
    state.current_node = WorkflowNode.TOOL_PROPOSAL.value
    
    # Placeholder - in real implementation, LLM proposes tool
    # For demonstration, we'll set a generic proposal
    state.tool_proposal = "diagnose_incident"
    state.approval_state = WorkflowStatus.WAITING_FOR_APPROVAL
    
    state.execution_steps.append("tool_proposal_completed")
    return state


def evaluate_security(state: AgentState) -> AgentState:
    """Node 5: Security policy evaluation."""
    state.execution_steps.append("security_policy")
    state.current_node = WorkflowNode.SECURITY_POLICY.value
    
    # Check tool against security policies
    # In real implementation, check against tool registry and tenant policies
    if state.tool_proposal == "diagnose_incident":
        # This is a MEDIUM risk operation - requires approval
        state.approval_state = WorkflowStatus.WAITING_FOR_APPROVAL
    
    state.execution_steps.append("security_policy_completed")
    return state


def request_approval(state: AgentState) -> AgentState:
    """Node 6: Request human approval."""
    state.execution_steps.append("human_approval")
    state.current_node = WorkflowNode.HUMAN_APPROVAL.value
    
    # The workflow interrupts here for human approval
    # In LangGraph, this is done with interrupt()
    # For now, just record the step and wait
    state.execution_steps.append("human_approval_requested")
    state.status = WorkflowStatus.WAITING_FOR_APPROVAL
    
    # The workflow will pause here until approval is received
    # The resume will come from the API endpoint
    
    state.execution_steps.append("human_approval_completed")
    return state


def execute_tool(state: AgentState) -> AgentState:
    """Node 7: Execute the approved tool."""
    state.execution_steps.append("tool_execution")
    state.current_node = WorkflowNode.TOOL_EXECUTION.value
    
    # In real implementation, execute the tool with validated arguments
    # For demonstration, simulate execution
    if state.approval_state == WorkflowStatus.APPROVED:
        state.tool_result = {
            "diagnosis": "Network incident analyzed",
            "recommendation": "Apply configured mitigation",
            "risk_level": "MEDIUM",
        }
        state.status = WorkflowStatus.COMPLETED
    else:
        state.error = "Tool not approved"
        state.status = WorkflowStatus.FAILED
    
    state.execution_steps.append("tool_execution_completed")
    return state


def verify_results(state: AgentState) -> AgentState:
    """Node 8: Verify tool results."""
    state.execution_steps.append("result_verification")
    state.current_node = WorkflowNode.RESULT_VERIFICATION.value
    
    # Verify the tool result is valid and complete
    if state.tool_result and state.status == WorkflowStatus.COMPLETED:
        state.execution_steps.append("results_valid")
    else:
        state.error = "Invalid or missing results"
        state.status = WorkflowStatus.FAILED
    
    state.execution_steps.append("result_verification_completed")
    return state


def record_audit(state: AgentState) -> AgentState:
    """Node 9: Record audit event."""
    state.execution_steps.append("audit_recording")
    state.current_node = WorkflowNode.AUDIT_RECORDING.value
    
    # Record audit event for this execution
    audit_event = {
        "run_id": state.run_id,
        "tenant_id": state.tenant_id,
        "agent_id": state.agent_id,
        "status": state.status.value,
        "tool_proposal": state.tool_proposal,
        "approval_outcome": state.approval_state.value,
        "tool_result": state.tool_result,
        "executed_steps": state.execution_steps,
    }
    state.audit_events.append(audit_event)
    
    state.execution_steps.append("audit_recording_completed")
    return state


def final_response(state: AgentState) -> AgentState:
    """Node 10: Generate final response."""
    state.execution_steps.append("final_response")
    state.current_node = WorkflowNode.FINAL_RESPONSE.value
    
    # Assemble the final response from the workflow state
    state.status = WorkflowStatus.COMPLETED if not state.error else WorkflowStatus.FAILED
    
    state.execution_steps.append("workflow_complete")
    return state


def build_agent_workflow() -> StateGraph:
    """Build and return the LangGraph agent workflow."""
    
    # Create the state graph
    workflow = StateGraph(AgentState)
    
    # Add all nodes
    workflow.add_node(WorkflowNode.REQUEST_VALIDATION.value, validate_request)
    workflow.add_node(WorkflowNode.CONTEXT_LOADING.value, load_context)
    workflow.add_node(WorkflowNode.AGENT_REASONING.value, agent_reasoning)
    workflow.add_node(WorkflowNode.TOOL_PROPOSAL.value, propose_tool)
    workflow.add_node(WorkflowNode.SECURITY_POLICY.value, evaluate_security)
    workflow.add_node(WorkflowNode.HUMAN_APPROVAL.value, request_approval)
    workflow.add_node(WorkflowNode.TOOL_EXECUTION.value, execute_tool)
    workflow.add_node(WorkflowNode.RESULT_VERIFICATION.value, verify_results)
    workflow.add_node(WorkflowNode.AUDIT_RECORDING.value, record_audit)
    workflow.add_node(WorkflowNode.FINAL_RESPONSE.value, final_response)
    
    # Set entry point
    workflow.set_entry_point(WorkflowNode.REQUEST_VALIDATION.value)
    
    # Add edges (sequential flow)
    workflow.add_edge(WorkflowNode.REQUEST_VALIDATION.value, WorkflowNode.CONTEXT_LOADING.value)
    workflow.add_edge(WorkflowNode.CONTEXT_LOADING.value, WorkflowNode.AGENT_REASONING.value)
    workflow.add_edge(WorkflowNode.AGENT_REASONING.value, WorkflowNode.TOOL_PROPOSAL.value)
    workflow.add_edge(WorkflowNode.TOOL_PROPOSAL.value, WorkflowNode.SECURITY_POLICY.value)
    workflow.add_edge(WorkflowNode.SECURITY_POLICY.value, WorkflowNode.HUMAN_APPROVAL.value)
    
    # After approval, execute tool or end if rejected
    workflow.add_conditional_edges(
        WorkflowNode.HUMAN_APPROVAL.value,
        lambda state: "execute_tool" if state.approval_state == WorkflowStatus.APPROVED else "end",
        {"execute_tool": WorkflowNode.TOOL_EXECUTION.value, "end": END},
    )
    
    workflow.add_edge(WorkflowNode.TOOL_EXECUTION.value, WorkflowNode.RESULT_VERIFICATION.value)
    workflow.add_edge(WorkflowNode.RESULT_VERIFICATION.value, WorkflowNode.AUDIT_RECORDING.value)
    workflow.add_edge(WorkflowNode.AUDIT_RECORDING.value, WorkflowNode.FINAL_RESPONSE.value)
    workflow.add_edge(WorkflowNode.FINAL_RESPONSE.value, END)
    
    return workflow


# Create the compiled workflow
workflow_graph = build_agent_workflow()
workflow = workflow_graph.compile(checkpointer=None)  # Checkpointer set at runtime

if __name__ == "__main__":
    print("Agent workflow built successfully")
    print(f"Nodes: {[n.value for n in WorkflowNode]}")