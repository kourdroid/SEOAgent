import uuid
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, ConfigDict, computed_field

# Tenant Schemas
class TenantBase(BaseModel):
    company_name: str
    billing_tier: str = "free"
    retention_days: int = 30

class TenantCreate(TenantBase):
    pass

class TenantUpdate(BaseModel):
    company_name: Optional[str] = None
    billing_tier: Optional[str] = None
    retention_days: Optional[int] = None

class TenantResponse(TenantBase):
    id: uuid.UUID
    created_at: datetime
    updated_at: datetime
    # F-06 fix: keep token as optional private-ish field so computed_field can read it.
    # We never expose the raw token — only the boolean derived from it.
    gsc_refresh_token: Optional[str] = None

    @computed_field  # type: ignore[misc]
    @property
    def gsc_connected(self) -> bool:
        """Derived from the presence of a stored refresh token. Never exposes the token itself."""
        return self.gsc_refresh_token is not None

    model_config = ConfigDict(from_attributes=True)
