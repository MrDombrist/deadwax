import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models import AuditLog


def audit(
    session: AsyncSession,
    action: str,
    *,
    actor_id: uuid.UUID | None = None,
    entity: str | None = None,
    entity_id: Any = None,
    payload: dict | None = None,
    ip: str | None = None,
) -> None:
    """Adds an audit row to the current transaction, it commits together with the change"""
    session.add(
        AuditLog(
            actor_id=actor_id,
            action=action,
            entity=entity,
            entity_id=str(entity_id) if entity_id is not None else None,
            payload=payload or {},
            ip=ip,
        )
    )


def mask_email(email: str) -> str:
    """a***@domain.com, for logs and audit payloads"""
    local, _, domain = email.partition("@")
    return f"{local[:1]}***@{domain}"
