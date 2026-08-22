"""
Database Connection & Session Factory
Uses SQLite by default with easy migration capability to PostgreSQL / MySQL.
Includes initial seeding of default roles and cameras.
"""

from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from sqlalchemy.engine import Engine
from backend.config import settings
from backend.utils.logger import logger

# SQLite specific connect args (check_same_thread=False for multithreading)
connect_args = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args["check_same_thread"] = False

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    echo=False
)

# Enable Foreign Key support in SQLite
@event.listens_for(Engine, "connect")
def set_sqlite_pragma(dbapi_connection, connection_record):
    if settings.DATABASE_URL.startswith("sqlite"):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    """FastAPI Dependency for database session management."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """Creates tables and seeds default admin, operator, and sample cameras."""
    from backend.models.user import User
    from backend.models.incident import Incident, IncidentTimeline
    from backend.models.camera import Camera
    from backend.utils.helpers import hash_password

    logger.info("Initializing database tables...")
    Base.metadata.create_all(bind=engine)

    db: Session = SessionLocal()
    try:
        # Seed default Admin user
        admin_user = db.query(User).filter(User.username == "admin").first()
        if not admin_user:
            logger.info("Seeding default admin user (admin / admin123)...")
            admin_user = User(
                username="admin",
                email="admin@emergency.local",
                hashed_password=hash_password("admin123"),
                full_name="System Administrator",
                role="admin",
                is_active=True
            )
            db.add(admin_user)

        # Seed default Police / Operator user
        police_user = db.query(User).filter(User.username == "police").first()
        if not police_user:
            logger.info("Seeding default police user (police / police123)...")
            police_user = User(
                username="police",
                email="police.operator@emergency.local",
                hashed_password=hash_password("police123"),
                full_name="Duty Officer Rajesh",
                role="police",
                is_active=True
            )
            db.add(police_user)

        # Seed default sample Cameras
        default_cameras = [
            {
                "camera_id": "CAM-001",
                "name": "Main Highway Junction - Sector 4",
                "source_type": "webcam",
                "source_url": "0",
                "latitude": 17.6868,
                "longitude": 83.2185,
                "location_name": "NH-16 Express Junction, Visakhapatnam",
                "is_active": True
            },
            {
                "camera_id": "CAM-002",
                "name": "Downtown Expressway - Bridge Point",
                "source_type": "file",
                "source_url": "evidence/sample_traffic.mp4",
                "latitude": 17.7215,
                "longitude": 83.3082,
                "location_name": "Beach Road Flyover, Visakhapatnam",
                "is_active": True
            },
            {
                "camera_id": "CAM-003",
                "name": "North Toll Gate Cam 2",
                "source_type": "rtsp",
                "source_url": "rtsp://127.0.0.1:8554/live/cam3",
                "latitude": 17.8102,
                "longitude": 83.2504,
                "location_name": "Anandapuram Toll Plaza, Visakhapatnam",
                "is_active": True
            }
        ]

        for cam_data in default_cameras:
            existing_cam = db.query(Camera).filter(Camera.camera_id == cam_data["camera_id"]).first()
            if not existing_cam:
                logger.info(f"Seeding default camera: {cam_data['camera_id']} ({cam_data['name']})...")
                cam = Camera(**cam_data)
                db.add(cam)

        db.commit()
        logger.info("Database initialized successfully.")
    except Exception as e:
        db.rollback()
        logger.error(f"Error during DB initialization: {e}")
    finally:
        db.close()
