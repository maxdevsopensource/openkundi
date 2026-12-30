import logging
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.audit import AuditEvent

logger = logging.getLogger("openkundi.auth.audit")


async def record_auth_event(
    db: AsyncSession,
    request_id: str,
    action: str,
    outcome: str,
    actor_user_id: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> None:
    event = AuditEvent(
        organization_id=None,
        actor_user_id=actor_user_id,
        action=action,
        resource_type="authentication",
        resource_id=None,
        outcome=outcome,
        request_id=request_id,
        metadata=metadata,
    )
    db.add(event)
    await db.flush()
