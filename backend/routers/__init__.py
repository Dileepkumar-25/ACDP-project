"""API Routers Package for ACDP System."""

from backend.routers.auth import router as auth_router
from backend.routers.incidents import router as incidents_router
from backend.routers.detection import router as detection_router
from backend.routers.cameras import router as cameras_router
from backend.routers.alerts import router as alerts_router

__all__ = [
    "auth_router",
    "incidents_router",
    "detection_router",
    "cameras_router",
    "alerts_router"
]
