import enum
from sqlalchemy import Column, String, Integer, Float, ForeignKey, Enum, Boolean
from sqlalchemy.dialects.postgresql import JSONB
from app.models.base import Base

class IssueType(str, enum.Enum):
    TECHNICAL = "technical"
    CONTENT_GAP = "content_gap"
    CANNIBALIZATION = "cannibalization"

class ApprovalStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    IMPLEMENTED = "implemented"

class ActionItem(Base):
    __tablename__ = "action_items"

    audit_id = Column(ForeignKey("audits.id", ondelete="CASCADE"), nullable=False, index=True)
    url = Column(String, nullable=True) # Optional in case it's a site-wide issue
    issue_type = Column(Enum(IssueType, name="issue_type_enum", create_type=False), nullable=False, index=True)
    severity = Column(Integer, nullable=False, default=1) # 1: Critical, 2: High, 3: Medium, 4: Low
    diagnosis = Column(String, nullable=False)
    
    # Store AI recommendations and alternatives in structured format
    ai_recommendation = Column(String, nullable=True)
    ai_alternatives = Column(JSONB, nullable=True)
    
    estimated_traffic_impact = Column(Integer, nullable=True) # Estimated monthly traffic impact
    
    approval_status = Column(Enum(ApprovalStatus, name="approval_status_enum", create_type=False), nullable=False, default=ApprovalStatus.PENDING, index=True)
    approved_by = Column(ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    
    baseline_metrics = Column(JSONB, nullable=True) # Previous impressions/clicks
    impact_metrics = Column(JSONB, nullable=True) # 30-day post-approval impacts
