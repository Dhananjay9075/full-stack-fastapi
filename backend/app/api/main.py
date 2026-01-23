from fastapi import APIRouter

from app.api.routes import items, login, private, users, utils
from app.core.config import settings

# Import monitoring router
try:
    from app.api.monitoring.monitoring import router as monitoring_router
    MONITORING_AVAILABLE = True
except ImportError:
    MONITORING_AVAILABLE = False

api_router = APIRouter()
api_router.include_router(login.router)
api_router.include_router(users.router)
api_router.include_router(utils.router)
api_router.include_router(items.router)

# Include monitoring endpoints if available
if MONITORING_AVAILABLE:
    api_router.include_router(monitoring_router, prefix="/monitoring", tags=["monitoring"])

if settings.ENVIRONMENT == "local":
    api_router.include_router(private.router)
