from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.core.config import settings

def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        openapi_url=f"{settings.API_V1_STR}/openapi.json"
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:3000"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    from app.api.auth import router as auth_router
    from app.api.tenants import router as tenants_router
    from app.api.users import router as users_router
    from app.api.websites import router as websites_router
    from app.api.gsc import router as gsc_router
    from app.api.audits import router as audits_router
    from app.api.competitors import router as competitors_router
    from app.api.actions import router as actions_router
    from app.api.notifications import router as notifications_router
    from app.api.reports import router as reports_router, audit_report_router
    
    app.include_router(auth_router, prefix=f"{settings.API_V1_STR}/auth", tags=["Auth"])
    app.include_router(tenants_router, prefix=f"{settings.API_V1_STR}/tenants", tags=["Tenants"])
    app.include_router(users_router, prefix=f"{settings.API_V1_STR}/users", tags=["Users"])
    app.include_router(websites_router, prefix=f"{settings.API_V1_STR}/websites", tags=["Websites"])
    app.include_router(gsc_router, prefix=f"{settings.API_V1_STR}/gsc", tags=["Google Search Console"])
    app.include_router(audits_router, prefix=f"{settings.API_V1_STR}/audits", tags=["Audits"])
    app.include_router(competitors_router, prefix=f"{settings.API_V1_STR}/competitors", tags=["Competitors"])
    app.include_router(actions_router, prefix=f"{settings.API_V1_STR}/actions", tags=["Actions"])
    app.include_router(notifications_router, prefix=f"{settings.API_V1_STR}/notifications", tags=["Notifications"])
    app.include_router(reports_router, prefix=f"{settings.API_V1_STR}/reports", tags=["Reports"])
    app.include_router(audit_report_router, prefix=f"{settings.API_V1_STR}/audits", tags=["Reports"])

    @app.get("/health")
    async def health_check():
        return {"status": "ok", "service": "gateway"}

    return app

app = create_app()
