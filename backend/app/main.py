import sentry_sdk
from fastapi import FastAPI, Request, Response
from fastapi.routing import APIRoute
from starlette.middleware.cors import CORSMiddleware
import time

from app.api.main import api_router
from app.core.config import settings

# Import monitoring system
from app.monitoring import (
    record_http_request,
    start_monitoring,
    get_metrics_snapshot,
    get_health_snapshot,
    get_alerts_snapshot,
)


def custom_generate_unique_id(route: APIRoute) -> str:
    return f"{route.tags[0]}-{route.name}"


if settings.SENTRY_DSN and settings.ENVIRONMENT != "local":
    sentry_sdk.init(dsn=str(settings.SENTRY_DSN), enable_tracing=True)

app = FastAPI(
    title=settings.PROJECT_NAME,
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    generate_unique_id_function=custom_generate_unique_id,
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

# Monitoring is handled by the middleware below

app.include_router(api_router, prefix=settings.API_V1_STR)


# Add monitoring middleware for request tracking
@app.middleware("http")
async def monitoring_middleware(request: Request, call_next):
    """Middleware to track HTTP requests for monitoring."""
    start_time = time.time()

    try:
        response = await call_next(request)
        duration = time.time() - start_time

        # Record HTTP request metrics
        await record_http_request(
            method=request.method,
            endpoint=str(request.url.path),
            status_code=response.status_code,
            duration=duration,
        )

        return response
    except Exception as e:
        duration = time.time() - start_time
        # Record failed request
        await record_http_request(
            method=request.method,
            endpoint=str(request.url.path),
            status_code=500,
            duration=duration,
        )
        raise e


# Monitoring endpoints
@app.get("/metrics", tags=["monitoring"])
async def get_metrics():
    """
    Get comprehensive application metrics.

    Returns real-time metrics including:
    - HTTP request statistics
    - Database query performance
    - System resource usage
    - Custom application metrics
    """
    return await get_metrics_snapshot()


@app.get("/health", tags=["monitoring"])
async def get_health():
    """
    Get comprehensive application health status.

    Returns multi-dimensional health assessment including:
    - Database connectivity
    - External service availability
    - System resource status
    - Application component health
    """
    return await get_health_snapshot()


@app.get("/alerts", tags=["monitoring"])
async def get_alerts():
    """
    Get active alerts and alert statistics.

    Returns current alerting status including:
    - Active alerts by severity
    - Recent alert history
    - Alert trigger statistics
    """
    return await get_alerts_snapshot()


# Startup event to initialize monitoring
@app.on_event("startup")
async def startup_event():
    """Initialize monitoring system on application startup."""
    await start_monitoring()
