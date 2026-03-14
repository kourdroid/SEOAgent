from pydantic import BaseModel, UUID4
from datetime import datetime
from typing import Optional

class NotificationResponse(BaseModel):
    id: UUID4
    user_id: UUID4
    audit_id: Optional[UUID4] = None
    type: str
    message: str
    read: bool
    created_at: datetime
    
    class Config:
        from_attributes = True

class NotificationCountResponse(BaseModel):
    unread_count: int
