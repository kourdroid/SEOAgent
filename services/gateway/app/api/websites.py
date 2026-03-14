"""
F-05: Websites endpoints updated to use async SQLAlchemy.
F-08: UniqueConstraint on (tenant_id, domain) is enforced at DB level; this catches the
      IntegrityError from concurrent inserts and returns a clean 409 Conflict.
"""
from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_
from sqlalchemy.exc import IntegrityError
from app.core.database import get_db
from app.core.security import get_current_user, get_current_editor
from app.models.user import User
from app.models.website import Website
from app.schemas.website import WebsiteCreate, WebsiteResponse, WebsiteUpdate

router = APIRouter()


@router.post("", response_model=WebsiteResponse, status_code=status.HTTP_201_CREATED)
async def create_website(
    website_in: WebsiteCreate,
    current_user: User = Depends(get_current_editor),
    db: AsyncSession = Depends(get_db),
):
    website = Website(tenant_id=current_user.tenant_id, **website_in.model_dump())
    db.add(website)
    try:
        await db.commit()
        await db.refresh(website)
    except IntegrityError:
        # F-08: Catches concurrent duplicate insert that app-level check would miss
        await db.rollback()
        raise HTTPException(status_code=409, detail="Domain already registered for this tenant")
    return website


@router.get("", response_model=List[WebsiteResponse], summary="List all websites for tenant")
async def list_websites(
    skip: int = 0,
    limit: int = 100,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Website)
        .where(Website.tenant_id == current_user.tenant_id)
        .offset(skip)
        .limit(limit)
    )
    return result.scalars().all()


@router.get("/{website_id}", response_model=WebsiteResponse, summary="Get website details")
async def get_website(
    website_id: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Website).where(
            and_(Website.id == website_id, Website.tenant_id == current_user.tenant_id)
        )
    )
    website = result.scalar_one_or_none()
    if not website:
        raise HTTPException(status_code=404, detail="Website not found")
    return website


@router.patch("/{website_id}", response_model=WebsiteResponse, summary="Update website settings")
async def update_website(
    website_id: str,
    website_in: WebsiteUpdate,
    current_user: User = Depends(get_current_editor),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Website).where(
            and_(Website.id == website_id, Website.tenant_id == current_user.tenant_id)
        )
    )
    website = result.scalar_one_or_none()
    if not website:
        raise HTTPException(status_code=404, detail="Website not found")

    for field, value in website_in.model_dump(exclude_unset=True).items():
        setattr(website, field, value)

    await db.commit()
    await db.refresh(website)
    return website


@router.delete("/{website_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete a website")
async def delete_website(
    website_id: str,
    current_user: User = Depends(get_current_editor),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Website).where(
            and_(Website.id == website_id, Website.tenant_id == current_user.tenant_id)
        )
    )
    website = result.scalar_one_or_none()
    if not website:
        raise HTTPException(status_code=404, detail="Website not found")

    await db.delete(website)
    await db.commit()
    return None
