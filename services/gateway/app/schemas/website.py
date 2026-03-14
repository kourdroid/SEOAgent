import uuid
from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, ConfigDict

# Website Schemas
class WebsiteBase(BaseModel):
    domain: str
    target_keywords: List[str] = []
    max_crawl_pages: int = 100

class WebsiteCreate(WebsiteBase):
    pass

class WebsiteUpdate(BaseModel):
    target_keywords: Optional[List[str]] = None
    max_crawl_pages: Optional[int] = None

class WebsiteResponse(WebsiteBase):
    id: uuid.UUID
    tenant_id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    last_audit_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)
