from sqlalchemy import Column, String, Integer, ForeignKey, Boolean
from sqlalchemy.dialects.postgresql import JSONB, ARRAY

from app.models.base import Base

class CrawlPage(Base):
    __tablename__ = "crawl_pages"

    audit_id = Column(ForeignKey("audits.id", ondelete="CASCADE"), nullable=False, index=True)
    url = Column(String, nullable=False, index=True)
    title_tag = Column(String, nullable=True)
    meta_description = Column(String, nullable=True)
    h_tags = Column(JSONB, nullable=False, default=list) # e.g. [{"level": 1, "text": "H1"}]
    word_count = Column(Integer, nullable=False, default=0)
    internal_links = Column(ARRAY(String), nullable=False, default=list)
    external_links = Column(ARRAY(String), nullable=False, default=list)
    http_status = Column(Integer, nullable=True)
    load_time_ms = Column(Integer, nullable=True)
    is_crawlable = Column(Boolean, nullable=False, default=True)
    crawl_block_reason = Column(String, nullable=True) # e.g. "robots_txt", "login_wall", "timeout"
