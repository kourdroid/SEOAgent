from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List

from app.core.database import get_db
from app.core.security import require_role
from app.models.tenant import RoleEnum
from app.services.notification_service import NotificationService
from app.schemas.notification import NotificationResponse, NotificationCountResponse

router = APIRouter(prefix="/notifications", tags=["notifications"])

@router.get("", response_model=List[NotificationResponse])
async def list_notifications(
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db),
    tenant_id: str = Depends(require_role([RoleEnum.OWNER, RoleEnum.MEMBER, RoleEnum.VIEWER]))
    # Need user id, normally we would extract from token. Assuming token middleware sets request.state.user
):
    # For now, placeholder user_id or we extract from token in real implementation
    # user_id = request.state.user.id
    # We will pass a dummy string for compilation until auth middleware is fully wired with users
    user_id = "00000000-0000-0000-0000-000000000000" # Placeholder
    return await NotificationService.get_notifications(db, user_id, limit, offset)

@router.get("/unread-count", response_model=NotificationCountResponse)
async def get_unread_count(
    db: AsyncSession = Depends(get_db),
    tenant_id: str = Depends(require_role([RoleEnum.OWNER, RoleEnum.MEMBER, RoleEnum.VIEWER]))
):
    user_id = "00000000-0000-0000-0000-000000000000" # Placeholder
    count = await NotificationService.get_unread_count(db, user_id)
    return {"unread_count": count}

@router.post("/{notification_id}/mark-read")
async def mark_notification_read(
    notification_id: str,
    db: AsyncSession = Depends(get_db),
    tenant_id: str = Depends(require_role([RoleEnum.OWNER, RoleEnum.MEMBER, RoleEnum.VIEWER]))
):
    user_id = "00000000-0000-0000-0000-000000000000" # Placeholder
    success = await NotificationService.mark_as_read(db, notification_id, user_id)
    if not success:
        raise HTTPException(status_code=404, detail="Notification not found")
    return {"status": "success"}
