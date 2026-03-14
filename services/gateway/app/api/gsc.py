"""
F-01: HMAC-signed state parameter to prevent CSRF in OAuth flow.
F-02: Fernet-encrypted GSC refresh token stored in DB.
F-05: All DB calls use async SQLAlchemy (AsyncSession).
"""
import hmac
import hashlib
import secrets
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.config import settings
from app.core.database import get_db
from app.core.encryption import get_encryptor
from app.core.security import get_current_admin
from app.models.tenant import Tenant
from app.models.user import User

router = APIRouter()

GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"


def _sign_state(tenant_id: str, nonce: str) -> str:
    """Creates an HMAC-signed state to prevent CSRF on the OAuth callback."""
    payload = f"{tenant_id}:{nonce}"
    signature = hmac.new(
        settings.JWT_SECRET_KEY.encode(),
        payload.encode(),
        hashlib.sha256,
    ).hexdigest()
    return f"{payload}.{signature}"


def _verify_and_parse_state(state: str) -> str:
    """
    F-01: Verifies the HMAC signature and returns the tenant_id.
    Raises HTTPException 400 if the state has been tampered with.
    """
    try:
        payload, received_sig = state.rsplit(".", 1)
    except ValueError:
        raise HTTPException(status_code=400, detail="Malformed OAuth state parameter")

    expected_sig = hmac.new(
        settings.JWT_SECRET_KEY.encode(),
        payload.encode(),
        hashlib.sha256,
    ).hexdigest()

    # Constant-time comparison to prevent timing attacks
    if not hmac.compare_digest(received_sig, expected_sig):
        raise HTTPException(status_code=400, detail="OAuth state CSRF validation failed")

    tenant_id = payload.split(":")[0]
    return tenant_id


@router.get("/connect", summary="Initiate GSC OAuth flow for a tenant")
async def connect_gsc(current_admin: User = Depends(get_current_admin)):
    """
    F-01 fix: State parameter is now HMAC-signed with JWT_SECRET_KEY.
    Cannot be forged or substituted by an attacker.
    """
    nonce = secrets.token_urlsafe(16)
    signed_state = _sign_state(str(current_admin.tenant_id), nonce)

    redirect_uri = f"http://localhost:8000{settings.API_V1_STR}/gsc/callback"

    auth_url = (
        f"https://accounts.google.com/o/oauth2/v2/auth"
        f"?response_type=code&client_id={settings.GOOGLE_CLIENT_ID}"
        f"&redirect_uri={redirect_uri}"
        f"&scope=https://www.googleapis.com/auth/webmasters.readonly"
        f"&state={signed_state}&access_type=offline&prompt=consent"
    )
    return RedirectResponse(auth_url)


@router.get("/callback", summary="Handle GSC OAuth callback")
async def gsc_callback(
    state: str,
    code: str,
    db: AsyncSession = Depends(get_db),
):
    """
    F-01: Validates HMAC-signed state before processing.
    F-02: Encrypts the refresh token with Fernet before storing.
    """
    # F-01: Validate the state CSRF signature FIRST
    tenant_id = _verify_and_parse_state(state)

    result = await db.execute(select(Tenant).where(Tenant.id == tenant_id))
    tenant = result.scalar_one_or_none()
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")

    # Exchange code for tokens with Google
    import httpx
    async with httpx.AsyncClient() as client:
        token_response = await client.post(
            GOOGLE_TOKEN_URL,
            data={
                "code": code,
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "redirect_uri": f"http://localhost:8000{settings.API_V1_STR}/gsc/callback",
                "grant_type": "authorization_code",
            },
        )

    if token_response.status_code != 200:
        raise HTTPException(status_code=400, detail="Google GSC token exchange failed")

    refresh_token = token_response.json().get("refresh_token")
    if not refresh_token:
        raise HTTPException(status_code=400, detail="Google did not return a refresh token — ensure prompt=consent was set")

    # F-02: Encrypt before persisting to database
    encryptor = get_encryptor()
    tenant.gsc_refresh_token = encryptor.encrypt(refresh_token)
    await db.commit()

    return RedirectResponse("http://localhost:3000/dashboard/onboarding?gsc_connected=true")


@router.get("/websites/{website_id}/baseline", summary="Get GSC baseline metrics")
async def get_gsc_baseline(
    website_id: str,
    current_user: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    from sqlalchemy import and_
    from app.models.website import Website
    from app.services.gsc_service import GSCService

    result = await db.execute(
        select(Website).where(
            and_(Website.id == website_id, Website.tenant_id == current_user.tenant_id)
        )
    )
    website = result.scalar_one_or_none()
    if not website:
        raise HTTPException(status_code=404, detail="Website not found")

    result = await db.execute(select(Tenant).where(Tenant.id == current_user.tenant_id))
    tenant = result.scalar_one_or_none()

    if not tenant or not tenant.gsc_refresh_token:
        raise HTTPException(status_code=400, detail="Search Console not connected for this tenant")

    # F-02: Decrypt the stored token before using it
    encryptor = get_encryptor()
    raw_refresh_token = encryptor.decrypt(tenant.gsc_refresh_token)

    service = GSCService(refresh_token=raw_refresh_token)
    metrics = service.get_baseline_metrics(domain=website.domain, keywords=website.target_keywords)

    return {"baseline_metrics": metrics}
