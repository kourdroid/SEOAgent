from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
from pydantic import BaseModel
from pydantic import ConfigDict

from app.core.database import get_db
from app.core.security import require_role
from app.models.competitor_snapshot import CompetitorSnapshot
from app.models.tenant import RoleEnum

router = APIRouter(prefix="/competitors", tags=["competitors"])

class CompetitorSnapshotResponse(BaseModel):
    id: str
    audit_id: str
    keyword: str
    serp_rank: int
    source_url: str
    qdrant_point_id: str | None

    model_config = ConfigDict(from_attributes=True)

@router.get("/audit/{audit_id}", response_model=List[CompetitorSnapshotResponse])
async def list_competitors(
    audit_id: str,
    db: AsyncSession = Depends(get_db),
    tenant_id: str = Depends(require_role([RoleEnum.OWNER, RoleEnum.MEMBER]))
):
    """
    Retrieve competitor analysis snapshots for a given audit.
    Ordered by keyword and SERP rank.
    """
    # Note: Full production implementation should join with Audit and Website to verify tenant ownership
    # For MVP, we query the snapshots directly assuming the user owns the audit based on contextual app logic.
    query = (
        select(CompetitorSnapshot)
        .where(CompetitorSnapshot.audit_id == audit_id)
        .order_by(CompetitorSnapshot.keyword, CompetitorSnapshot.serp_rank)
    )
    result = await db.execute(query)
    snapshots = result.scalars().all()
    
    return snapshots
