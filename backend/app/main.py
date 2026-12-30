from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.database.connection import check_db_connection
from app.modules.admin.router import router as admin_router
from app.modules.authentication.router import router as auth_router
from app.modules.enquiries.router import router as enquiries_router
from app.modules.favourites.router import router as favourites_router
from app.modules.owners.router import router as owners_router
from app.modules.properties.router import router as properties_router
from app.modules.search.router import router as search_router
from app.modules.seo.router import router as seo_router
from app.modules.users.router import router as users_router

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    docs_url="/docs" if settings.debug else None,
    redoc_url=None,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.get(f"{settings.api_prefix}/health", tags=["system"])
def health_check() -> JSONResponse:
    db_ok, db_error = check_db_connection()
    status_code = 200 if db_ok else 503
    payload = {
        "status": "ok" if db_ok else "degraded",
        "database": "connected" if db_ok else f"error:{db_error}",
        "auth_configured": settings.supabase_configured,
        "storage_configured": settings.storage_configured,
    }
    return JSONResponse(status_code=status_code, content=payload)


@app.get(f"{settings.api_prefix}/config/public", tags=["system"])
def public_config() -> dict[str, str | bool]:
    """Return strictly non-secret configuration for the vanilla JS frontend."""
    return {
        "app_name": settings.app_name,
        "supabase_url": settings.supabase_url,
        "supabase_anon_key": settings.supabase_anon_key,
        "auth_configured": settings.supabase_configured,
        "storage_configured": settings.storage_configured,
    }


for module_router in (
    auth_router,
    users_router,
    properties_router,
    search_router,
    owners_router,
    favourites_router,
    enquiries_router,
    admin_router,
    seo_router,
):
    app.include_router(module_router, prefix=settings.api_prefix)
