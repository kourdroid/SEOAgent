import logging
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, update
from app.models.notification import Notification, NotificationType

logger = logging.getLogger(__name__)

class NotificationService:
    @staticmethod
    async def get_unread_count(db: AsyncSession, user_id: str) -> int:
        query = select(func.count(Notification.id)).where(
            Notification.user_id == user_id,
            Notification.read == False
        )
        result = await db.execute(query)
        return result.scalar_one_or_none() or 0

    @staticmethod
    async def get_notifications(db: AsyncSession, user_id: str, limit: int = 50, offset: int = 0):
        query = select(Notification).where(
            Notification.user_id == user_id
        ).order_by(Notification.created_at.desc()).limit(limit).offset(offset)
        result = await db.execute(query)
        return result.scalars().all()

    @staticmethod
    async def mark_as_read(db: AsyncSession, notification_id: str, user_id: str) -> bool:
        stmt = update(Notification).where(
            Notification.id == notification_id,
            Notification.user_id == user_id
        ).values(read=True)
        result = await db.execute(stmt)
        await db.commit()
        return result.rowcount > 0

    @staticmethod
    async def create_notification(db: AsyncSession, user_id: str, type: NotificationType, message: str, audit_id: str = None) -> Notification:
        notif = Notification(
            user_id=user_id,
            type=type,
            message=message,
            audit_id=audit_id,
            read=False
        )
        db.add(notif)
        await db.commit()
        await db.refresh(notif)
        return notif
