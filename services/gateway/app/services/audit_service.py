import uuid
import json
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, func
from fastapi import HTTPException
from app.models.audit import Audit, AuditStatus, TriggerType
from app.models.website import Website
from app.streams.producer import RedisProducer

class AuditService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.producer = RedisProducer()

    async def create_audit(self, website_id: str, tenant_id: str, trigger_type: TriggerType = TriggerType.MANUAL) -> Audit:
        # First verify website belongs to tenant
        result = await self.db.execute(select(Website).where(and_(Website.id == website_id, Website.tenant_id == tenant_id)))
        website = result.scalar_one_or_none()
        if not website:
            raise HTTPException(status_code=404, detail="Website not found or not owned by tenant")

        # Prevent concurrent duplicate audits for the same website
        active_audit_result = await self.db.execute(
            select(Audit).where(
                and_(
                    Audit.website_id == website.id,
                    Audit.status.in_([AuditStatus.PENDING, AuditStatus.CRAWLING, AuditStatus.ANALYZING])
                )
            )
        )
        if active_audit_result.scalar_one_or_none():
            raise HTTPException(status_code=409, detail="An audit is already running for this website")

        # Create new audit
        audit = Audit(
            website_id=website.id,
            status=AuditStatus.PENDING,
            trigger_type=trigger_type,
            token_budget=100000 # default
        )
        self.db.add(audit)
        await self.db.flush() # flush to get the audit.id

        # Update last_audit_at on website
        website.last_audit_at = datetime.now(timezone.utc)

        # Dispatch job to Redis Stream
        job_data = {
            "audit_id": str(audit.id),
            "website_id": str(website.id),
            "tenant_id": str(tenant_id),
            "domain": website.domain,
            "target_keywords": json.dumps(website.target_keywords),
            "max_crawl_pages": str(website.max_crawl_pages)
        }
        
        try:
            await self.producer.publish_audit_job(job_data)
        except Exception as e:
            # If we fail to publish, rollback the audit creation
            await self.db.rollback()
            raise HTTPException(status_code=500, detail=f"Failed to queue audit job: {str(e)}")

        await self.db.commit()
        await self.db.refresh(audit)
        
        return audit

    async def get_audit(self, audit_id: str, tenant_id: str) -> Audit:
        # We must join with Website to enforce tenant isolation
        result = await self.db.execute(
            select(Audit)
            .join(Website, Audit.website_id == Website.id)
            .where(and_(Audit.id == audit_id, Website.tenant_id == tenant_id))
        )
        audit = result.scalar_one_or_none()
        if not audit:
            raise HTTPException(status_code=404, detail="Audit not found")
        return audit

    async def list_audits_for_website(self, website_id: str, tenant_id: str, skip: int = 0, limit: int = 20) -> list[Audit]:
        # Verify website
        result = await self.db.execute(select(Website).where(and_(Website.id == website_id, Website.tenant_id == tenant_id)))
        website = result.scalar_one_or_none()
        if not website:
            raise HTTPException(status_code=404, detail="Website not found")

        result = await self.db.execute(
            select(Audit)
            .where(Audit.website_id == website_id)
            .order_by(Audit.created_at.desc())
            .offset(skip)
            .limit(limit)
        )
        return list(result.scalars().all())
