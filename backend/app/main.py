"""
FastAPI application entry point.
Configures middleware, routes, and lifecycle events.
"""

from contextlib import asynccontextmanager
from datetime import datetime
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware

from app.config import settings
from app.database import init_db, close_db
from app.middleware.security import SecurityHeadersMiddleware
from app.middleware.rate_limit import RateLimitMiddleware
from app.api.v1.router import api_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Lifecycle manager for startup and shutdown events.
    """
    # Startup
    if settings.debug:
        print(f"Starting {settings.app_name} v{settings.app_version}")
        print(f"Environment: {settings.environment}")

    # Initialize database (in production, use Alembic migrations)
    if settings.environment == "development":
        await init_db()

    # Install fonts for PDF generation (woff2 -> TTF + fontconfig)
    try:
        from scripts.install_fonts import install_fonts
        install_fonts()
    except Exception as e:
        print(f"Font installation skipped: {e}")

    yield

    # Shutdown
    await close_db()
    if settings.debug:
        print("Application shutdown complete")


if settings.sentry_dsn:
    import sentry_sdk
    sentry_sdk.init(dsn=settings.sentry_dsn, send_default_pii=False, traces_sample_rate=0.05)

# Create FastAPI application with enhanced OpenAPI/Swagger configuration
app = FastAPI(
    title=settings.app_name,
    version=settings.app_version,
    description="""
## Think Tank Intelligence Platform API

AI-powered platform for monitoring, translating, and analyzing publications from international think tanks.

### Features

* **Automated Crawling**: Scrapes 26+ think tanks every 6 hours
* **AI Translation**: Persian translation powered by OpenAI/Claude
* **PDF Generation**: Professional bilingual PDFs with RTL support
* **Smart Search**: Full-text search across English and Persian content
* **Personalization**: Tag-based interests and recommendations
* **Quota Management**: Tier-based subscription limits (Free/Pro/Enterprise)

### Authentication

Most endpoints require JWT authentication. Use `/api/v1/auth/register` or `/api/v1/auth/login`
to obtain access and refresh tokens. Include the access token in the Authorization header:

```
Authorization: Bearer <your_access_token>
```

### Rate Limiting

API endpoints are rate-limited based on subscription tier:
- Free: 100 requests/hour
- Pro: 1000 requests/hour
- Enterprise: Unlimited

### Support

For support, contact: [support@thinktank-platform.com](mailto:support@thinktank-platform.com)
    """,
    summary="Think Tank Intelligence Platform - Monitor and translate global policy research",
    terms_of_service="https://thinktank-platform.com/terms",
    contact={
        "name": "Think Tank Platform Support",
        "url": "https://thinktank-platform.com/support",
        "email": "support@thinktank-platform.com",
    },
    license_info={
        "name": "Proprietary",
        "url": "https://thinktank-platform.com/license",
    },
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    openapi_tags=[
        {
            "name": "root",
            "description": "API root and general information",
        },
        {
            "name": "health",
            "description": "Health check endpoints for monitoring",
        },
        {
            "name": "auth",
            "description": "Authentication operations - register, login, token refresh, OAuth",
        },
        {
            "name": "reports",
            "description": "Browse, search, and download think tank publications",
        },
        {
            "name": "sources",
            "description": "Manage think tank sources and set preferences",
        },
        {
            "name": "tags",
            "description": "Browse topics, regions, and policy areas for filtering",
        },
        {
            "name": "users",
            "description": "User profile, preferences, and interests management",
        },
        {
            "name": "alerts",
            "description": "Configure custom alerts for topics of interest",
        },
        {
            "name": "notifications",
            "description": "Manage email notifications and digest preferences",
        },
        {
            "name": "subscription",
            "description": "Subscription tier management and billing",
        },
        {
            "name": "admin",
            "description": "Admin operations (restricted access) - manage sources, users, crawlers",
        },
    ],
    lifespan=lifespan,
    swagger_ui_parameters={
        "defaultModelsExpandDepth": -1,  # Hide schemas section by default
        "docExpansion": "list",  # Expand only tags, not operations
        "filter": True,  # Enable search/filter
        "showCommonExtensions": True,
        "syntaxHighlight.theme": "monokai",
    },
)


# Security and CORS wrap rate limiting, including its 429/503 responses.
app.add_middleware(RateLimitMiddleware)
app.add_middleware(GZipMiddleware, minimum_size=1000)
app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_credentials=True,
    allow_methods=["*"], allow_headers=["*"])


# Include API routes
app.include_router(api_router, prefix="/api/v1")


@app.get(
    "/",
    tags=["root"],
    summary="API Root",
    response_description="API information and status",
)
async def root():
    """
    Get API root information.

    Returns basic information about the API including name, version, and operational status.
    This endpoint doesn't require authentication.
    """
    return {
        "name": settings.app_name,
        "version": settings.app_version,
        "status": "operational",
        "docs": "/api/docs",
        "redoc": "/api/redoc",
        "openapi": "/api/openapi.json",
    }


@app.get(
    "/health",
    tags=["health"],
    summary="Health Check",
    response_description="System health status",
)
async def health_check():
    """
    Health check endpoint for monitoring and load balancers.

    Returns the current health status of the application and the environment it's running in.
    This endpoint is typically used by:
    - Kubernetes/Docker health probes
    - Load balancers
    - Monitoring systems (Datadog, New Relic, etc.)

    No authentication required.
    """
    return {
        "status": "healthy",
        "environment": settings.environment,
        "timestamp": datetime.utcnow().isoformat(),
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level="debug" if settings.debug else "info",
    )


@app.get('/ready', tags=['health'])
async def readiness():
    from sqlalchemy import text
    from app.database import get_db
    from app.utils.redis_client import get_redis
    from fastapi import HTTPException
    try:
        async with get_db() as db:
            await db.execute(text('SELECT 1'))
        redis=await get_redis()
        if not redis._available:
            raise RuntimeError('Redis unavailable')
        await redis.redis.ping()
    except Exception:
        raise HTTPException(503,'Dependencies unavailable')
    return {'status':'ready'}
