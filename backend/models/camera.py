"""
Camera Model Definition
Represents camera feeds (Webcam, RTSP, Video File) and associated GPS location data.
"""

from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime
from backend.database import Base

class Camera(Base):
    __tablename__ = "cameras"

    id = Column(Integer, primary_key=True, index=True)
    camera_id = Column(String(50), unique=True, index=True, nullable=False)
    name = Column(String(100), nullable=False)
    source_type = Column(String(20), default="webcam", nullable=False)  # "webcam", "file", "rtsp"
    source_url = Column(String(255), default="0", nullable=False)
    latitude = Column(Float, nullable=False, default=17.6868)
    longitude = Column(Float, nullable=False, default=83.2185)
    location_name = Column(String(255), nullable=False, default="Highway Surveillance Zone")
    is_active = Column(Boolean, default=True)
    is_detecting = Column(Boolean, default=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": self.id,
            "camera_id": self.camera_id,
            "name": self.name,
            "source_type": self.source_type,
            "source_url": self.source_url,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "location_name": self.location_name,
            "is_active": self.is_active,
            "is_detecting": self.is_detecting,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None
        }
