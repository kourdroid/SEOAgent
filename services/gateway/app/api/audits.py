from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.core.security import get_current_user, get_current_editor
from app.models.user import User
from app.schemas.audit import AuditCreate, AuditResponse
from app.services.audit_service import AuditService

router = APIRouter()

@router.post("", response_model=AuditResponse, status_code=status.HTTP_201_CREATED, summary="Trigger a new SEO audit")
async def trigger_audit(
    audit_in: AuditCreate,
    current_user: User = Depends(get_current_editor),
    db: AsyncSession = Depends(get_db),
):
    audit_service = AuditService(db)
    # The service layer checks ownership and prevents concurrent duplicates
    audit = await audit_service.create_audit(
        website_id=str(audit_in.website_id),
        tenant_id=str(current_user.tenant_id),
        trigger_type=audit_in.trigger_type
    )
    return audit

@router.get("/website/{website_id}", response_model=List[AuditResponse], summary="List all audits for a website")
async def list_website_audits(
    website_id: str,
    skip: int = 0,
    limit: int = 20,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    audit_service = AuditService(db)
    return await audit_service.list_audits_for_website(
        website_id=website_id,
        tenant_id=str(current_user.tenant_id),
        skip=skip,
        limit=limit
    )

@router.get("/{audit_id}", response_model=AuditResponse, summary="Get details of a specific audit")
async def get_audit(
    audit_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    audit_service = AuditService(db)
    return await audit_service.get_audit(
        audit_id=audit_id,
        tenant_id=str(current_user.tenant_id)
    )
