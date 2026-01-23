import sentry_sdk
from fastapi import FastAPI
from fastapi.routing import APIRoute
from starlette.middleware.cors import CORSMiddleware

from app.api.main import api_router
from app.core.config import settings

# Import monitoring system
try:
    from monitoring import FastAPIMetricsMiddleware, lifespan
    MONITORING_AVAILABLE = True
except ImportError:
    MONITORING_AVAILABLE = False
    lifespan = None


def custom_generate_unique_id(route: APIRoute) -> str:
    return f"{route.tags[0]}-{route.name}"


if settings.SENTRY_DSN and settings.ENVIRONMENT != "local":
    sentry_sdk.init(dsn=str(settings.SENTRY_DSN), enable_tracing=True)

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    generate_unique_id_function=custom_generate_unique_id,
    lifespan=lifespan if MONITORING_AVAILABLE else None,
)

# Set all CORS enabled origins
if settings.all_cors_origins:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.all_cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# Add monitoring middleware for automatic HTTP metrics collection
if MONITORING_AVAILABLE:
    from monitoring import get_registry
    app.add_middleware(FastAPIMetricsMiddleware, metrics_registry=get_registry())

app.include_router(api_router, prefix=settings.API_V1_STR)
