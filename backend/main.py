"""
Main FastAPI Application Entry Point
Configures CORS, static file mounts, database lifecycle hooks, background workers, and API routers.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import RedirectResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from backend.config import settings
from backend.database import init_db, SessionLocal
from backend.models.camera import Camera
from backend.services.camera_service import camera_service
from backend.routers import (
    auth_router,
    incidents_router,
    detection_router,
    cameras_router,
    alerts_router
)
from backend.utils.logger import logger

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handles startup and graceful shutdown routines."""
    logger.info("==================================================")
    logger.info(f"Starting {settings.APP_NAME}")
    logger.info("==================================================")

    # Initialize directories & database tables + seed default data
    settings.init_directories()
    init_db()

    # Pre-warm active camera workers
    db = SessionLocal()
    try:
        active_cams = db.query(Camera).filter(Camera.is_active == True).all()
        for cam in active_cams:
            try:
                camera_service.get_or_create_worker(cam.to_dict())
            except Exception as e:
                logger.warning(f"Could not auto-start camera {cam.camera_id}: {e}")
    finally:
        db.close()

    yield

    # Shutdown routines
    logger.info("Shutting down ACDP System... stopping camera workers.")
    camera_service.stop_all()

# Create FastAPI app
app = FastAPI(
    title="AI-Powered Real-Time Accident Detection & Emergency Alert System",
    description="Intelligent computer vision surveillance, multi-frame verification, and emergency dispatch system.",
    version="1.0.0",
    lifespan=lifespan
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Routers
app.include_router(auth_router)
app.include_router(incidents_router)
app.include_router(detection_router)
app.include_router(cameras_router)
app.include_router(alerts_router)

# Mount Evidence Storage (snapshots & videos)
app.mount("/evidence", StaticFiles(directory=str(settings.EVIDENCE_DIR)), name="evidence")

# Mount Static Frontend
app.mount("/static", StaticFiles(directory=str(settings.FRONTEND_DIR)), name="static")

# Root redirect to Landing Page or Dashboard
@app.get("/")
def read_root():
    return FileResponse(settings.FRONTEND_DIR / "index.html")

# Direct HTML page endpoints for clean URLs
@app.get("/login")
def login_page():
    return FileResponse(settings.FRONTEND_DIR / "login.html")

@app.get("/dashboard")
def dashboard_page():
    return FileResponse(settings.FRONTEND_DIR / "dashboard.html")

@app.get("/live")
def live_page():
    return FileResponse(settings.FRONTEND_DIR / "live.html")

@app.get("/incidents")
def incidents_page():
    return FileResponse(settings.FRONTEND_DIR / "incidents.html")

@app.get("/incident-details")
def incident_details_page():
    return FileResponse(settings.FRONTEND_DIR / "incident-details.html")

@app.get("/cameras")
def cameras_page():
    return FileResponse(settings.FRONTEND_DIR / "cameras.html")

@app.get("/settings")
def settings_page():
    return FileResponse(settings.FRONTEND_DIR / "settings.html")

# Direct file serving fallback for root-level HTML files
@app.get("/{filename}.html")
def serve_html_file(filename: str):
    file_path = settings.FRONTEND_DIR / f"{filename}.html"
    if file_path.exists():
        return FileResponse(file_path)
    return RedirectResponse(url="/")
