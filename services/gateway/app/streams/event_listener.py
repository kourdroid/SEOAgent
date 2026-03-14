import asyncio
import logging
from redis.asyncio import Redis
from sqlalchemy import select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine

from app.core.config import settings
from app.models.audit import Audit
from app.models.website import Website
from app.models.user import User
from app.models.tenant import TenantUser
from app.models.notification import NotificationType
from app.services.notification_service import NotificationService
from app.services.email_service import EmailService

logger = logging.getLogger(__name__)

engine = create_async_engine(settings.DATABASE_URL, echo=False)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

class GatewayEventListener:
    def __init__(self):
        self.redis = Redis.from_url(settings.REDIS_URL, decode_responses=True)
        self.stream_name = "audit_events"
        self.group_name = "gateway_group"
        self.consumer_name = "gateway_listener_1"
        self.email_service = EmailService()

    async def initialize(self):
        try:
            await self.redis.xgroup_create(self.stream_name, self.group_name, id="0", mkstream=True)
        except Exception as e:
            if "BUSYGROUP" not in str(e):
                logger.error(f"Error creating consumer group: {e}")

    async def process_completion(self, audit_id: str):
        async with AsyncSessionLocal() as db:
            # 1. Get Audit & Website details
            query = select(Audit, Website).join(Website).where(Audit.id == audit_id)
            result = await db.execute(query)
            row = result.first()
            if not row:
                logger.warning(f"Audit {audit_id} not found for notification.")
                return
                
            audit, website = row
            
            # 2. Get all users for this tenant
            user_query = select(User).join(TenantUser).where(TenantUser.tenant_id == website.tenant_id)
            users_result = await db.execute(user_query)
            tenant_users = users_result.scalars().all()
            
            # 3. Create Notifications
            emails = []
            for user in tenant_users:
                msg = f"Audit complete for {website.domain}. Health Score: {audit.health_score or 'N/A'}"
                await NotificationService.create_notification(
                    db, str(user.id), NotificationType.AUDIT_COMPLETE, msg, str(audit.id)
                )
                emails.append(user.email)
                
            # 4. Send Email
            if emails:
                await self.email_service.send_audit_completion_email(
                    recipients=emails, 
                    website_domain=website.domain, 
                    audit_id=str(audit.id),
                    health_score=audit.health_score or 0
                )

    async def run(self):
        await self.initialize()
        logger.info(f"Gateway Event Listener started listening on stream {self.stream_name}")
        
        while True:
            try:
                messages = await self.redis.xreadgroup(
                    groupname=self.group_name,
                    consumername=self.consumer_name,
                    streams={self.stream_name: ">"},
                    count=1,
                    block=5000
                )
                
                for stream, msg_list in messages:
                    for message_id, data in msg_list:
                        event_type = data.get("event_type")
                        audit_id = data.get("audit_id")
                        
                        if event_type == "analysis_complete" and audit_id:
                            logger.info(f"Received analysis_complete event for audit {audit_id}")
                            await self.process_completion(audit_id)
                            
                        await self.redis.xack(self.stream_name, self.group_name, message_id)
            except Exception as e:
                logger.error(f"Error in event listener loop: {e}")
                await asyncio.sleep(5)

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    listener = GatewayEventListener()
    asyncio.run(listener.run())
