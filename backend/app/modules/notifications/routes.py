from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.dependencies import get_current_account
from app.db.session import get_db
from app.models.identity import User
from app.models.notifications import Notification
from app.models.organizations import OrganizationMembership

router = APIRouter(tags=["Notifications"])


@router.get("/me/notifications")
async def list_my_notifications(
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 25,
    account: User = Depends(get_current_account),
    db: AsyncSession = Depends(get_db),
) -> dict:
    active_organization_ids = select(OrganizationMembership.organization_id).where(
        OrganizationMembership.user_id == account.id,
        OrganizationMembership.status == "active",
    )
    filters = (
        Notification.user_id == account.id,
        (
            Notification.organization_id.is_(None)
            | Notification.organization_id.in_(active_organization_ids)
        ),
        Notification.archived_at.is_(None),
    )
    total = await db.scalar(select(func.count(Notification.id)).where(*filters))
    notifications = (
        await db.scalars(
            select(Notification)
            .where(*filters)
            .order_by(Notification.created_at.desc(), Notification.id)
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
    ).all()
    total_count = total or 0
    return {
        "data": [
            {
                "id": str(notification.id),
                "organization_id": (
                    str(notification.organization_id)
                    if notification.organization_id is not None
                    else None
                ),
                "title": notification.title,
                "body": notification.body,
                "payload": notification.payload,
                "is_read": notification.is_read,
                "read_at": notification.read_at.isoformat()
                if notification.read_at is not None
                else None,
                "created_at": notification.created_at.isoformat(),
            }
            for notification in notifications
        ],
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": total_count,
            "total_pages": (total_count + page_size - 1) // page_size,
        },
    }
