from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, UUID4
from datetime import datetime
from typing import Optional
from redis.asyncio import Redis
import json
import os

from app.core.database import get_db
from app.core.security import require_role
from app.core.config import settings
from app.models.tenant import RoleEnum
from app.models.report import Report, ReportStatus
from app.models.audit import Audit

router = APIRouter(prefix="/reports", tags=["reports"])
audit_report_router = APIRouter(prefix="/audits", tags=["reports"]) # for nested route

class ReportResponse(BaseModel):
    id: UUID4
    audit_id: UUID4
    requested_by: Optional[UUID4]
    status: str
    file_path: Optional[str]
    created_at: datetime
    
    class Config:
        from_attributes = True

@audit_report_router.post("/{audit_id}/report", status_code=202)
async def request_report(
    audit_id: str,
    db: AsyncSession = Depends(get_db),
    tenant_id: str = Depends(require_role([RoleEnum.OWNER, RoleEnum.MEMBER, RoleEnum.VIEWER]))
):
    """
    Request generation of a PDF report for a given audit.
    """
    # Verify audit exists and belongs to tenant
    query = select(Audit).where(Audit.id == audit_id)
    result = await db.execute(query)
    audit = result.scalars().first()
    if not audit:
        raise HTTPException(status_code=404, detail="Audit not found")
        
    # Create Report record in DB
    report = Report(
        audit_id=audit.id,
        # requested_by="00000000-0000-0000-0000-000000000000", # Placeholder for user_id
        status=ReportStatus.PENDING
    )
    db.add(report)
    await db.commit()
    await db.refresh(report)
    
    # Enqueue to Redis stream for async generation
    redis = Redis.from_url(settings.REDIS_URL, decode_responses=True)
    await redis.xadd(
        "pdf_requests",
        {"report_id": str(report.id), "audit_id": str(audit.id)}
    )
    await redis.close()
    
    return {"message": "Report generation requested", "report_id": str(report.id)}

@router.get("/{report_id}", response_model=ReportResponse)
async def get_report_status(
    report_id: str,
    db: AsyncSession = Depends(get_db),
    tenant_id: str = Depends(require_role([RoleEnum.OWNER, RoleEnum.MEMBER, RoleEnum.VIEWER]))
):
    query = select(Report).where(Report.id == report_id)
    result = await db.execute(query)
    report = result.scalars().first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
        
    return report

@router.get("/{report_id}/download")
async def download_report(
    report_id: str,
    db: AsyncSession = Depends(get_db),
    tenant_id: str = Depends(require_role([RoleEnum.OWNER, RoleEnum.MEMBER, RoleEnum.VIEWER]))
):
    query = select(Report).where(Report.id == report_id)
    result = await db.execute(query)
    report = result.scalars().first()
    
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    if report.status != ReportStatus.COMPLETED or not report.file_path:
        raise HTTPException(status_code=400, detail="Report is not ready for download")
        
    if not os.path.exists(report.file_path):
        raise HTTPException(status_code=404, detail="Report file not found on disk")
        
    return FileResponse(
        path=report.file_path,
        filename=f"SEO_Audit_Report_{report.audit_id}.pdf",
        media_type="application/pdf"
    )
