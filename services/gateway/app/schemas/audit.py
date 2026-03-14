import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict
from app.models.audit import AuditStatus, TriggerType

class AuditBase(BaseModel):
    website_id: uuid.UUID
    trigger_type: TriggerType = TriggerType.MANUAL
    token_budget: int = 100000

class AuditCreate(AuditBase):
    pass

class AuditUpdate(BaseModel):
    status: Optional[AuditStatus] = None
    health_score: Optional[float] = None
    pages_crawled: Optional[int] = None
    pages_total: Optional[int] = None
    tokens_used: Optional[int] = None
    error_message: Optional[str] = None

class AuditResponse(AuditBase):
    id: uuid.UUID
    status: AuditStatus
    health_score: Optional[float]
    pages_crawled: int
    pages_total: int
    tokens_used: int
    error_message: Optional[str]
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
