"""Runs the workflow with a PostgreSQL checkpointer, so approvals survive restarts."""

from __future__ import annotations

from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from langgraph.checkpoint.postgres import PostgresSaver
from sqlalchemy.engine import make_url

from enterprise_platform.agents.workflow import build_agent_workflow
from enterprise_platform.core.config import get_settings


@contextmanager
def _graph() -> Iterator[Any]:
    url = make_url(get_settings().get_database_url()).set(drivername="postgresql")
    with PostgresSaver.from_conn_string(url.render_as_string(hide_password=False)) as saver:
        saver.setup()  # idempotent: creates the checkpoint tables when missing
        yield build_agent_workflow().compile(checkpointer=saver)


def run_workflow(thread_id: str, payload: Any) -> dict[str, Any]:
    """Start (payload is the initial state) or resume (payload is a Command)."""
    with _graph() as graph:
        return graph.invoke(payload, config={"configurable": {"thread_id": thread_id}})
