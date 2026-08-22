"""
Application Configuration Module
Handles environment variables, settings, and initial directory setup.
"""

import os
from pathlib import Path
from typing import List

# Base Directory of Project (root)
BASE_DIR = Path(__file__).resolve().parent.parent

try:
    from pydantic_settings import BaseSettings

    class Settings(BaseSettings):
        # Base Directory
        BASE_DIR: Path = BASE_DIR

        # App Information
        APP_NAME: str = "AI-Powered Real-Time Accident Detection and Emergency Alert System"
        ENVIRONMENT: str = "development"
        DEBUG: bool = True
        PORT: int = 8000
        HOST: str = "0.0.0.0"

        # Security & Authentication
        SECRET_KEY: str = "super-secret-key-change-this-in-production-acdp-2026"
        JWT_SECRET_KEY: str = "super-secret-jwt-key-acdp-2026-production"
        JWT_ALGORITHM: str = "HS256"
        ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours

        # Database
        DATABASE_URL: str = f"sqlite:///{BASE_DIR}/data/accidents.db"

        # AI Detection & Verification
        ACCIDENT_CONFIDENCE: float = 0.70
        VERIFICATION_FRAMES: int = 5
        ALERT_COOLDOWN_SECONDS: int = 60
        DEFAULT_YOLO_MODEL: str = "yolov8n.pt"
        CUSTOM_MODEL_PATH: str = str(BASE_DIR / "ai" / "models" / "accident_model.pt")

        # Storage Paths
        EVIDENCE_DIR: Path = BASE_DIR / "evidence"
        SNAPSHOTS_DIR: Path = BASE_DIR / "evidence" / "snapshots"
        VIDEOS_DIR: Path = BASE_DIR / "evidence" / "videos"
        LOGS_DIR: Path = BASE_DIR / "logs"
        DATA_DIR: Path = BASE_DIR / "data"
        AI_MODELS_DIR: Path = BASE_DIR / "ai" / "models"
        FRONTEND_DIR: Path = BASE_DIR / "frontend"

        # Email Notifications (Optional SMTP)
        ALERT_EMAIL_ENABLED: bool = False
        SMTP_HOST: str = "smtp.gmail.com"
        SMTP_PORT: int = 587
        SMTP_USERNAME: str = ""
        SMTP_PASSWORD: str = ""
        ALERT_RECIPIENT_EMAIL: str = "police.dispatch@emergency.gov.local"

        # CORS
        CORS_ORIGINS: List[str] = ["*"]

        model_config = {
            "env_file": str(BASE_DIR / ".env"),
            "env_file_encoding": "utf-8",
            "extra": "ignore"
        }

        def init_directories(self):
            """Ensure all required directories exist on disk."""
            for directory in [
                self.EVIDENCE_DIR,
                self.SNAPSHOTS_DIR,
                self.VIDEOS_DIR,
                self.LOGS_DIR,
                self.DATA_DIR,
                self.AI_MODELS_DIR,
            ]:
                directory.mkdir(parents=True, exist_ok=True)

except ImportError:
    class Settings:
        BASE_DIR: Path = BASE_DIR
        APP_NAME: str = os.getenv("APP_NAME", "AI-Powered Real-Time Accident Detection and Emergency Alert System")
        ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
        DEBUG: bool = os.getenv("DEBUG", "true").lower() == "true"
        PORT: int = int(os.getenv("PORT", "8000"))
        HOST: str = os.getenv("HOST", "0.0.0.0")

        SECRET_KEY: str = os.getenv("SECRET_KEY", "super-secret-key-change-this-in-production-acdp-2026")
        JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "super-secret-jwt-key-acdp-2026-production")
        JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
        ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", str(60 * 24)))

        DATABASE_URL: str = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR}/data/accidents.db")

        ACCIDENT_CONFIDENCE: float = float(os.getenv("ACCIDENT_CONFIDENCE", "0.70"))
        VERIFICATION_FRAMES: int = int(os.getenv("VERIFICATION_FRAMES", "5"))
        ALERT_COOLDOWN_SECONDS: int = int(os.getenv("ALERT_COOLDOWN_SECONDS", "60"))
        DEFAULT_YOLO_MODEL: str = os.getenv("DEFAULT_YOLO_MODEL", "yolov8n.pt")
        CUSTOM_MODEL_PATH: str = os.getenv("CUSTOM_MODEL_PATH", str(BASE_DIR / "ai" / "models" / "accident_model.pt"))

        EVIDENCE_DIR: Path = BASE_DIR / "evidence"
        SNAPSHOTS_DIR: Path = BASE_DIR / "evidence" / "snapshots"
        VIDEOS_DIR: Path = BASE_DIR / "evidence" / "videos"
        LOGS_DIR: Path = BASE_DIR / "logs"
        DATA_DIR: Path = BASE_DIR / "data"
        AI_MODELS_DIR: Path = BASE_DIR / "ai" / "models"
        FRONTEND_DIR: Path = BASE_DIR / "frontend"

        ALERT_EMAIL_ENABLED: bool = os.getenv("ALERT_EMAIL_ENABLED", "false").lower() == "true"
        SMTP_HOST: str = os.getenv("SMTP_HOST", "smtp.gmail.com")
        SMTP_PORT: int = int(os.getenv("SMTP_PORT", "587"))
        SMTP_USERNAME: str = os.getenv("SMTP_USERNAME", "")
        SMTP_PASSWORD: str = os.getenv("SMTP_PASSWORD", "")
        ALERT_RECIPIENT_EMAIL: str = os.getenv("ALERT_RECIPIENT_EMAIL", "police.dispatch@emergency.gov.local")
        CORS_ORIGINS: List[str] = ["*"]

        def init_directories(self):
            for directory in [
                self.EVIDENCE_DIR,
                self.SNAPSHOTS_DIR,
                self.VIDEOS_DIR,
                self.LOGS_DIR,
                self.DATA_DIR,
                self.AI_MODELS_DIR,
            ]:
                directory.mkdir(parents=True, exist_ok=True)

# Global settings instance
settings = Settings()
settings.init_directories()
