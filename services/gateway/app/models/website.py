from sqlalchemy import Column, String, Integer, ForeignKey, UniqueConstraint
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy import DateTime
from app.models.base import Base

class Website(Base):
    __tablename__ = "websites"

    # F-08 fix: database-level unique constraint on (tenant_id, domain).
    # Application-level duplicate check alone is not atomic under concurrent inserts.
    __table_args__ = (
        UniqueConstraint("tenant_id", "domain", name="uq_website_tenant_domain"),
    )

    tenant_id = Column(ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    domain = Column(String, nullable=False, index=True)
    target_keywords = Column(ARRAY(String), nullable=False, default=list)
    max_crawl_pages = Column(Integer, nullable=False, default=100)
    last_audit_at = Column(DateTime(timezone=True), nullable=True)
