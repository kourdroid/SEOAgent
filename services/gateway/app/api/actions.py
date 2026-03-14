from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List

from app.core.database import get_db
from app.core.security import require_role
from app.schemas.action_item import ActionItemResponse
from app.models.action_item import ActionItem
from app.models.tenant import RoleEnum

router = APIRouter(prefix="/actions", tags=["action_items"])

@router.get("/audit/{audit_id}", response_model=List[ActionItemResponse])
async def list_action_items(
    audit_id: str,
    issue_type: str | None = None,
    db: AsyncSession = Depends(get_db),
    tenant_id: str = Depends(require_role([RoleEnum.OWNER, RoleEnum.MEMBER, RoleEnum.VIEWER]))
):
    """
    List action items for an audit, sorted by severity.
    Optionally filter by issue_type.
    """
    query = select(ActionItem).where(ActionItem.audit_id == audit_id)
    if issue_type:
        query = query.where(ActionItem.issue_type == issue_type)
        
    query = query.order_by(ActionItem.severity.asc(), ActionItem.created_at.desc())
    
    result = await db.execute(query)
    actions = result.scalars().all()
    
    return actions

@router.post("/{action_id}/approve", response_model=ActionItemResponse)
async def approve_action_item(
    action_id: str,
    db: AsyncSession = Depends(get_db),
    tenant_id: str = Depends(require_role([RoleEnum.OWNER, RoleEnum.MEMBER]))
):
    """
    Approve an AI recommendation for implementation.
    """
    query = select(ActionItem).where(ActionItem.id == action_id)
    result = await db.execute(query)
    action = result.scalars().first()
    
    if not action:
        raise HTTPException(status_code=404, detail="Action item not found")
        
    action.approval_status = "APPROVED"
    await db.commit()
    await db.refresh(action)
    return action

@router.post("/{action_id}/reject", response_model=ActionItemResponse)
async def reject_action_item(
    action_id: str,
    db: AsyncSession = Depends(get_db),
    tenant_id: str = Depends(require_role([RoleEnum.OWNER, RoleEnum.MEMBER]))
):
    """
    Reject an AI recommendation.
    """
    query = select(ActionItem).where(ActionItem.id == action_id)
    result = await db.execute(query)
    action = result.scalars().first()
    
    if not action:
        raise HTTPException(status_code=404, detail="Action item not found")
        
    action.approval_status = "REJECTED"
    await db.commit()
    await db.refresh(action)
    return action
