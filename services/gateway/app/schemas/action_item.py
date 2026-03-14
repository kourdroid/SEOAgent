from pydantic import BaseModel, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime
from app.models.action_item import IssueType, ApprovalStatus

class ActionItemBase(BaseModel):
    audit_id: str
    url: Optional[str] = None
    issue_type: IssueType
    severity: int
    diagnosis: str
    ai_recommendation: Optional[str] = None
    ai_alternatives: Optional[Dict[str, Any]] = None
    estimated_traffic_impact: Optional[int] = None
    approval_status: Optional[ApprovalStatus] = ApprovalStatus.PENDING

class ActionItemCreate(ActionItemBase):
    pass

class ActionItemUpdate(BaseModel):
    approval_status: Optional[ApprovalStatus] = None
    approved_by: Optional[str] = None
    impact_metrics: Optional[Dict[str, Any]] = None

class ActionItemResponse(ActionItemBase):
    id: str
    approved_by: Optional[str] = None
    baseline_metrics: Optional[Dict[str, Any]] = None
    impact_metrics: Optional[Dict[str, Any]] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
