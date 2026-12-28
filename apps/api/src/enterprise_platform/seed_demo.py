"""Idempotent DEMO data: two tenants, the four demo identities and a sample system.

Run after migrations:  python -m enterprise_platform.seed_demo
"""

from __future__ import annotations

from sqlalchemy import select, text
from sqlalchemy.orm import Session

from enterprise_platform.core.auth import DEMO_IDENTITIES
from enterprise_platform.core.config import get_settings
from enterprise_platform.database import get_session_factory
from enterprise_platform.database.models import Tenant, TenantMember, User
from enterprise_platform.domains.governance import service
from enterprise_platform.domains.governance.models import AISystem

TENANTS = {1: "Demo Telecom", 2: "Other Demo Organisation"}


def seed(db: Session) -> None:
    for tenant_id, name in TENANTS.items():
        if db.get(Tenant, tenant_id) is None:
            db.add(Tenant(id=tenant_id, name=name))
    db.flush()
    for token, identity in DEMO_IDENTITIES.items():
        if db.get(User, identity["user_id"]) is None:
            db.add(User(id=identity["user_id"], email=f"{token}@example.invalid", full_name=token))
            db.flush()
            db.add(
                TenantMember(
                    tenant_id=identity["tenant_id"],
                    user_id=identity["user_id"],
                    role=identity["roles"][0],
                )
            )
    db.flush()
    for table in ("tenants", "users"):  # explicit ids must not collide with the sequences
        db.execute(
            text(f"SELECT setval(pg_get_serial_sequence('{table}','id'), max(id)) FROM {table}")
        )
    db.commit()

    if db.scalars(select(AISystem).where(AISystem.tenant_id == 1)).first() is None:
        system = service.create_ai_system(
            db, tenant_id=1, system_identifier="SYS-001", name="Telecom Operations Assistant",
            description="Synthetic sample system", lifecycle_status="prototype",
        )
        risk = service.create_risk(
            db, tenant_id=1, ai_system_id=system.id, risk_identifier="R-001",
            title="Unapproved tool execution", likelihood=2, impact=5,
            treatment_decision="mitigate",
        )
        service.create_control(
            db, tenant_id=1, control_id="C-001", framework="INTERNAL",
            control_title="Human approval for write tools",
            implementation_state="implemented", mapped_to_risk_id=risk.id,
        )


def main() -> None:
    if get_settings().ENVIRONMENT.lower() == "production":
        raise SystemExit("Refusing to seed demo data in production")
    with get_session_factory()() as db:
        seed(db)
    print("Demo data ready")


if __name__ == "__main__":
    main()
