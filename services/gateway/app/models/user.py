import enum
from sqlalchemy import Column, String, ForeignKey, Enum, DateTime
from app.models.base import Base

class UserRole(str, enum.Enum):
    VIEWER = "VIEWER"
    EDITOR = "EDITOR"
    ADMIN = "ADMIN"

class User(Base):
    __tablename__ = "users"

    tenant_id = Column(ForeignKey("tenants.id", ondelete="CASCADE"), nullable=False, index=True)
    email = Column(String, nullable=False, unique=True, index=True)
    display_name = Column(String, nullable=False)
    google_id = Column(String, nullable=False, unique=True)
    avatar_url = Column(String, nullable=True)
    role = Column(Enum(UserRole), nullable=False, default=UserRole.VIEWER)
    last_login_at = Column(DateTime(timezone=True), nullable=True)
