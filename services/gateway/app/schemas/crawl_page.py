import uuid
from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel, ConfigDict

class HTag(BaseModel):
    level: int
    text: str

class CrawlPageBase(BaseModel):
    url: str
    title_tag: Optional[str] = None
    meta_description: Optional[str] = None
    h_tags: List[Dict[str, Any]] = [] # Flexible for now, can map to HTag later
    word_count: int = 0
    internal_links: List[str] = []
    external_links: List[str] = []
    http_status: Optional[int] = None
    load_time_ms: Optional[int] = None
    is_crawlable: bool = True
    crawl_block_reason: Optional[str] = None

class CrawlPageCreate(CrawlPageBase):
    audit_id: uuid.UUID

class CrawlPageResponse(CrawlPageBase):
    id: uuid.UUID
    audit_id: uuid.UUID
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
