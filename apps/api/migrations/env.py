from __future__ import annotations

import os
import sys

# Ensure the project package is importable
_project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

# Import alembic runtime context
from alembic import context  # noqa: E402

# Import project base for metadata
from enterprise_platform.database import Base  # noqa: E402


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode."""
    url = "postgresql+psycopg://app_user:***@localhost:5432/enterprise_ai"
    context.configure(
        url=url,
        target_metadata=Base.metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    import subprocess

    result = subprocess.run(
        ["python", "-c",
         "from enterprise_platform.core.config import get_settings; print(get_settings().get_database_url())"],
        capture_output=True,
        text=True,
        check=True,
    )
    db_url = result.stdout.strip() or "postgresql+psycopg://app_user:***@localhost:5432/enterprise_ai"

    connectable = context.config.get_section(context.config_ini_section)
    connectable["sqlalchemy.url"] = db_url

    async def do_run_migrations(connection) -> None:
        context.configure(
            connection=connection,
            target_metadata=Base.metadata,
            process_type="default",
        )
        with context.begin_transaction():
            context.run_migrations()

    async def run_async_migrations() -> None:
        async with context.from_connectable(connectable) as connection:
            await do_run_migrations(connection)

    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()