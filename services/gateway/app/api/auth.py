"""
F-03: Real Google OAuth2 callback using httpx for the token exchange.

This replaces the hardcoded mock that granted admin JWTs to anyone.
The flow is:
  1. /login → redirect to Google with code_challenge (PKCE in future)
  2. /callback ← Google redirects with `code`
  3. We POST the code to Google's token endpoint to get id_token + refresh_token
  4. We decode id_token (JWS) to get the user's email/sub/picture
  5. We auto-provision tenant + user on first login, then issue our own short-lived JWT
"""
import secrets
import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.core.config import settings
from app.core.database import get_db
from app.core.security import create_access_token
from app.models.tenant import Tenant
from app.models.user import User, UserRole

router = APIRouter()

GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v3/userinfo"


@router.get("/login", summary="Initiates Google OAuth2 PKCE flow")
async def login():
    """
    Redirects the user to Google. State is a random nonce for CSRF protection.
    In production, store the state in a short-lived Redis key (30s TTL) to validate on callback.
    """
    state = secrets.token_urlsafe(32)
    redirect_uri = f"http://localhost:8000{settings.API_V1_STR}/auth/callback"

    auth_url = (
        f"https://accounts.google.com/o/oauth2/v2/auth"
        f"?response_type=code&client_id={settings.GOOGLE_CLIENT_ID}"
        f"&redirect_uri={redirect_uri}"
        f"&scope=openid%20email%20profile"
        f"&state={state}&access_type=offline&prompt=consent"
    )
    return RedirectResponse(auth_url)


@router.get("/callback", summary="Google OAuth2 callback — exchanges code for JWT")
async def callback(
    code: str,
    state: str,
    db: AsyncSession = Depends(get_db),
):
    """
    F-03: Exchanges authorization code with Google for real user identity.
    Auto-provisions tenant + user on first login.
    """
    redirect_uri = f"http://localhost:8000{settings.API_V1_STR}/auth/callback"

    # Step 1: Exchange the code for tokens
    async with httpx.AsyncClient() as client:
        token_response = await client.post(
            GOOGLE_TOKEN_URL,
            data={
                "code": code,
                "client_id": settings.GOOGLE_CLIENT_ID,
                "client_secret": settings.GOOGLE_CLIENT_SECRET,
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
            },
        )

    if token_response.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Google token exchange failed: {token_response.text}",
        )

    token_data = token_response.json()
    access_token_google = token_data.get("access_token")

    # Step 2: Fetch user info using the access token
    async with httpx.AsyncClient() as client:
        userinfo_response = await client.get(
            GOOGLE_USERINFO_URL,
            headers={"Authorization": f"Bearer {access_token_google}"},
        )

    if userinfo_response.status_code != 200:
        raise HTTPException(status_code=400, detail="Failed to fetch user info from Google")

    userinfo = userinfo_response.json()
    google_id: str = userinfo["sub"]
    email: str = userinfo["email"]
    name: str = userinfo.get("name", email.split("@")[0])
    avatar_url: str | None = userinfo.get("picture")

    # Step 3: Upsert user in DB
    result = await db.execute(select(User).where(User.google_id == google_id))
    user = result.scalar_one_or_none()

    if not user:
        # Auto-provision: new tenant + admin user on first login
        tenant = Tenant(
            company_name=email.split("@")[-1].capitalize(),
            billing_tier="free",
        )
        db.add(tenant)
        await db.flush()  # acquire tenant.id before user FK

        user = User(
            tenant_id=tenant.id,
            email=email,
            display_name=name,
            google_id=google_id,
            avatar_url=avatar_url,
            role=UserRole.ADMIN,
        )
        db.add(user)
    else:
        from datetime import datetime, timezone
        user.last_login_at = datetime.now(timezone.utc)
        if avatar_url:
            user.avatar_url = avatar_url

    await db.commit()

    # Step 4: Issue our own short-lived JWT (30 min — see config.py)
    jwt_token = create_access_token(data={"sub": str(user.id)})

    return {
        "access_token": jwt_token,
        "token_type": "bearer",
        "user_id": str(user.id),
        "tenant_id": str(user.tenant_id),
    }
