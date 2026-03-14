from sqlalchemy import Column, String, Integer, ForeignKey
from app.models.base import Base

class CompetitorSnapshot(Base):
    __tablename__ = "competitor_snapshots"

    audit_id = Column(ForeignKey("audits.id", ondelete="CASCADE"), nullable=False, index=True)
    keyword = Column(String, nullable=False, index=True)
    serp_rank = Column(Integer, nullable=False)
    source_url = Column(String, nullable=False)
    content_text = Column(String, nullable=True) # The raw extracted background text for potential reference
    qdrant_point_id = Column(String, nullable=True) # Reference to the Qdrant vector payload
