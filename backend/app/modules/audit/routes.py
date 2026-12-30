from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.authorization import require_permission
from app.db.session import get_db
from app.models.audit import AuditEvent
from app.models.organizations import Organization

router = APIRouter(tags=["Audit"])


@router.get("/organizations/{organization_id}/audit-events")
async def list_organization_audit_events(
    organization_id: UUID,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
    organization: Organization = Depends(
        require_permission("audit:read", allow_auditor=True)
    ),
    db: AsyncSession = Depends(get_db),
) -> dict:
    del organization_id
    filters = (AuditEvent.organization_id == organization.id,)
    total = await db.scalar(
        select(func.count(AuditEvent.id)).where(*filters)
    )
    events = (
        await db.scalars(
            select(AuditEvent)
            .where(*filters)
            .order_by(AuditEvent.created_at.desc(), AuditEvent.id)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    total_count = total or 0
    return {
        "data": [
            {
                "id": str(event.id),
                "actor_user_id": (
                    str(event.actor_user_id)
                    if event.actor_user_id is not None
                    else None
                ),
                "action": event.action,
                "resource_type": event.resource_type,
                "resource_id": (
                    str(event.resource_id)
                    if event.resource_id is not None
                    else None
                ),
                "outcome": event.outcome,
                "created_at": event.created_at.isoformat(),
            }
            for event in events
        ],
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": total_count,
            "total_pages": (total_count + page_size - 1) // page_size,
        },
    }
