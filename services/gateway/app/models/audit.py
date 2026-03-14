import enum
from sqlalchemy import Column, String, Integer, ForeignKey, Enum, Float
from sqlalchemy.dialects.postgresql import JSONB

from app.models.base import Base

class AuditStatus(str, enum.Enum):
    PENDING = "pending"
    CRAWLING = "crawling"
    ANALYZING = "analyzing"
    COMPLETED = "completed"
    FAILED = "failed"
    HALTED_BUDGET = "halted_budget"

class TriggerType(str, enum.Enum):
    MANUAL = "manual"
    SCHEDULED = "scheduled"

class Audit(Base):
    __tablename__ = "audits"

    website_id = Column(ForeignKey("websites.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(Enum(AuditStatus, name="audit_status_enum", create_type=False), nullable=False, default=AuditStatus.PENDING, index=True)
    trigger_type = Column(Enum(TriggerType, name="trigger_type_enum", create_type=False), nullable=False, default=TriggerType.MANUAL)
    health_score = Column(Float, nullable=True)
    pages_crawled = Column(Integer, nullable=False, default=0)
    pages_total = Column(Integer, nullable=False, default=0)
    tokens_used = Column(Integer, nullable=False, default=0)
    token_budget = Column(Integer, nullable=False, default=100000)
    
    # Metadata for errors/details
    error_message = Column(String, nullable=True)
