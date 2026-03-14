"""
F-05: Tenant endpoints updated to use async SQLAlchemy session.
F-06: TenantResponse now uses @computed_field — no more manual post-validation mutation.
"""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.database import get_db
from app.core.security import get_current_admin, get_current_user
from app.models.tenant import Tenant
from app.models.user import User
from app.schemas.tenant import TenantResponse, TenantUpdate

router = APIRouter()


@router.get("/me", response_model=TenantResponse, summary="Get current tenant info")
async def get_tenant_me(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Tenant).where(Tenant.id == current_user.tenant_id))
    tenant = result.scalar_one_or_none()
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    # F-06: computed_field handles gsc_connected automatically — no manual assignment needed
    return TenantResponse.model_validate(tenant)


@router.patch("/me", response_model=TenantResponse, summary="Update current tenant")
async def update_tenant_me(
    tenant_in: TenantUpdate,
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Tenant).where(Tenant.id == current_user.tenant_id))
    tenant = result.scalar_one_or_none()
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    for field, value in tenant_in.model_dump(exclude_unset=True).items():
        setattr(tenant, field, value)

    await db.commit()
    await db.refresh(tenant)
    return TenantResponse.model_validate(tenant)
