from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from enterprise_platform.agents.workflow import (
    AgentState,
    WorkflowStatus,
)
from enterprise_platform.core.database import get_engine
from enterprise_platform.database import async_session_factory
from enterprise_platform.database.models import (
    AgentRun,
)

router = APIRouter(prefix="/api/v1/agents", tags=["agents"])


@router.post("/runs", response_model=Dict[str, Any])
async def start_agent_run(
    incident_id: str,
    tenant_id: int,
    title: str,
    description: str,
    user_id: int | None = None,
) -> Dict[str, Any]:
    """Start a new agent workflow run."""
    from enterprise_platform.agents.workflow import workflow_graph
    
    run_id = f"run_{incident_id}_{tenant_id}_{int(__import__('time').time())}"
    thread_id = f"thread_{tenant_id}_{incident_id}"
    
    # Initialize workflow state
    initial_state = AgentState(
        run_id=run_id,
        thread_id=thread_id,
        tenant_id=tenant_id,
        user_id=user_id,
        agent_id="telecom_ops_assistant",
        status=WorkflowStatus.PENDING,
    )
    
    # Store the run in database
    engine = get_engine()
    async with async_session_factory() as session:
        db_run = AgentRun(
            run_id=run_id,
            thread_id=thread_id,
            tenant_id=tenant_id,
            user_id=user_id,
            agent_id="telecom_ops_assistant",
            status="PENDING",
        )
        session.add(db_run)
        await session.commit()
        await session.refresh(db_run)
    
    # Run the workflow with the initial state
    # The workflow will execute up to the first interrupt (human approval)
    
    # Compile with checkpointer for persistence
    checkpointer = PostgresCheckpointSaver(
        engine=engine,
    )
    compiled = workflow_graph.compile(checkpointer=checkpointer)
    
    # Run the workflow
    try:
        result = await compiled.ainvoke(
            initial_state,
            config={"configurable": {"thread_id": thread_id}},
        )
        
        # Check if we're waiting for approval
        if result.status == WorkflowStatus.WAITING_FOR_APPROVAL:
            return {
                "run_id": run_id,
                "status": "waiting_for_approval",
                "thread_id": thread_id,
                "tool_proposal": result.tool_proposal,
                "message": "Human approval required for this operation",
            }
        else:
            return {
                "run_id": run_id,
                "status": result.status.value,
                "thread_id": thread_id,
                "result": result.tool_result,
            }
    
    except Exception as e:
        # Log error and return failed status
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Agent run failed: {e}")
        return {
            "run_id": run_id,
            "status": "failed",
            "error": str(e),
        }


@router.get("/runs", response_model=Dict[str, Any])
async def list_agent_runs(
    tenant_id: int | None = None,
    status: str | None = None,
) -> Dict[str, Any]:
    """List agent runs, optionally filtered by tenant and status."""
    engine = get_engine()
    async with async_session_factory() as session:
        query = select(AgentRun)
        if tenant_id is not None:
            query = query.where(AgentRun.tenant_id == tenant_id)
        if status is not None:
            query = query.where(AgentRun.status == status)
        
        result = await session.execute(query.order_by(AgentRun.created_at.desc()))
        runs = result.scalars().all()
        
        return {
            "runs": [
                {
                    "run_id": r.run_id,
                    "tenant_id": r.tenant_id,
                    "user_id": r.user_id,
                    "agent_id": r.agent_id,
                    "status": r.status,
                    "created_at": r.created_at.isoformat() if r.created_at else None,
                }
                for r in runs
            ]
        }


@router.get("/runs/{run_id}", response_model=Dict[str, Any])
async def get_agent_run(run_id: str) -> Dict[str, Any]:
    """Get a specific agent run by ID."""
    engine = get_engine()
    async with async_session_factory() as session:
        result = await session.execute(
            select(AgentRun).where(AgentRun.run_id == run_id)
        )
        run = result.scalar_one_or_none()
        
        if run is None:
            raise HTTPException(status_code=404, detail="Agent run not found")
        
        return {
            "run_id": run.run_id,
            "tenant_id": run.tenant_id,
            "user_id": run.user_id,
            "agent_id": run.agent_id,
            "status": run.status,
            "current_node": run.current_node,
            "tool_proposal": run.tool_proposal,
            "approval_state": run.approval_state,
            "tool_arguments": run.tool_arguments,
            "tool_result": run.tool_result,
            "error": run.error,
            "created_at": run.created_at.isoformat() if r.created_at else None,
            "updated_at": run.updated_at.isoformat() if r.updated_at else None,
        }