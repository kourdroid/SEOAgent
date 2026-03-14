import uuid
from sqlalchemy import Column, String, Boolean, ForeignKey, Enum, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.sql import func
import enum

from app.models.base import Base

class NotificationType(str, enum.Enum):
    AUDIT_COMPLETE = "AUDIT_COMPLETE"
    ACTION_ITEM_APPROVED = "ACTION_ITEM_APPROVED"
    ACTION_ITEM_REJECTED = "ACTION_ITEM_REJECTED"
    IMPACT_ALERT = "IMPACT_ALERT"
    REAUDIT_RECOMMENDED = "REAUDIT_RECOMMENDED"

class Notification(Base):
    __tablename__ = "notifications"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    audit_id = Column(UUID(as_uuid=True), ForeignKey("audits.id", ondelete="CASCADE"), nullable=True)
    type = Column(Enum(NotificationType, name="notification_type_enum", create_type=False), nullable=False)
    message = Column(String, nullable=False)
    read = Column(Boolean, default=False, nullable=False)
    
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
