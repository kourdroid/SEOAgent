from sqlalchemy import Column, String, Integer
from app.models.base import Base

class Tenant(Base):
    __tablename__ = "tenants"

    company_name = Column(String, nullable=False)
    billing_tier = Column(String, nullable=False, default="free")
    retention_days = Column(Integer, nullable=False, default=30)
    gsc_refresh_token = Column(String, nullable=True)
