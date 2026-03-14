import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timedelta

from app.models.website import Website
from app.models.audit import Audit
from app.models.notification import NotificationType
from app.services.notification_service import NotificationService

logger = logging.getLogger(__name__)

class ReAuditDetectorService:
    @staticmethod
    async def detect_stale_audits(db: AsyncSession, threshold_days: int = 14):
        """
        Scan for websites whose last audit was more than `threshold_days` ago
        and recommend a fresh audit.
        """
        logger.info(f"Running elapsed-time re-audit detector (threshold: {threshold_days} days)")
        threshold_date = datetime.utcnow() - timedelta(days=threshold_days)
        
        # Find websites with no recent audits
        # For simplicity, getting all websites and checking latest audit
        query = select(Website)
        result = await db.execute(query)
        websites = result.scalars().all()
        
        for website in websites:
            # Get latest audit
            audit_query = select(Audit).where(Audit.website_id == website.id).order_by(Audit.created_at.desc()).limit(1)
            audit_result = await db.execute(audit_query)
            latest_audit = audit_result.scalars().first()
            
            if latest_audit and latest_audit.created_at < threshold_date:
                logger.info(f"Website {website.domain} hasn't been audited in over {threshold_days} days. Recommending re-audit.")
                
                # Create notification
                dummy_user_id = str("00000000-0000-0000-0000-000000000000")
                message = f"It has been over {threshold_days} days since the last audit for {website.domain}. It's time for a fresh check."
                await NotificationService.create_notification(
                    db=db,
                    user_id=dummy_user_id,
                    type=NotificationType.REAUDIT_RECOMMENDED,
                    message=message,
                    audit_id=str(latest_audit.id)
                )
