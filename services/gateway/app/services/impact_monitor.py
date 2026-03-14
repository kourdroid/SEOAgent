import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from datetime import datetime, timedelta

from app.models.website import Website
from app.models.action_item import ActionItem
from app.models.notification import NotificationType
from app.services.notification_service import NotificationService

logger = logging.getLogger(__name__)

class ImpactMonitorService:
    @staticmethod
    async def monitor_30_day_impact(db: AsyncSession):
        """
        Scheduled job to check impact of approved and implemented action items
        after 30 days.
        """
        logger.info("Running 30-day impact monitor job...")
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        
        # In a real scenario, we would:
        # 1. Find ActionItems approved > 30 days ago
        # 2. Get the Audit -> Website -> GSC connection
        # 3. Pull GSC metrics for 30 days prior vs 30 days post
        # 4. Calculate delta
        # 5. Create Impact Notifications for the Tenant Users
        
        # MOCK IMPLEMENTATION FOR DEMO
        # Since we don't have historical 30-day GSC data locally, we simulate the structure
        
        query = select(ActionItem).where(
            ActionItem.approval_status == 'APPROVED'
            # ActionItem.updated_at <= thirty_days_ago # commented for testing
        ).limit(10)
        
        result = await db.execute(query)
        action_items = result.scalars().all()
        
        if not action_items:
            logger.info("No actionable items ready for 30-day impact review.")
            return
            
        logger.info(f"Found {len(action_items)} action items to review for impact.")
        # Create notifications for demonstration purposes
        for item in action_items:
            # Simulate a positive traffic delta 
            traffic_delta = "+15%" 
            message = f"Impact Report: Fixing '{item.issue_type}' resulted in an estimated {traffic_delta} traffic change over 30 days."
            
            # Ideally grab user_id associated with tenant. Using a placeholder for dummy data.
            dummy_user_id = str("00000000-0000-0000-0000-000000000000")
            
            await NotificationService.create_notification(
                db=db,
                user_id=dummy_user_id,
                type=NotificationType.IMPACT_ALERT,
                message=message,
                audit_id=str(item.audit_id)
            )
