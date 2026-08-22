"""
Incident and Timeline Models
Tracks accident events, AI confidence scores, severity, status lifecycles, and audit history.
"""

from datetime import datetime, timezone
from sqlalchemy import Column, Integer, Float, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from backend.database import Base

class Incident(Base):
    __tablename__ = "incidents"

    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(String(50), unique=True, index=True, nullable=False)
    camera_id = Column(String(50), index=True, nullable=False)
    latitude = Column(Float, nullable=False)
    longitude = Column(Float, nullable=False)
    location_name = Column(String(255), nullable=False)
    confidence = Column(Float, nullable=False)  # e.g., 0.92 (92%)
    severity = Column(String(20), default="MEDIUM", nullable=False)  # LOW, MEDIUM, HIGH, CRITICAL
    status = Column(String(30), default="NEW", nullable=False)  # NEW, VERIFIED, POLICE_NOTIFIED, RESPONDING, RESOLVED, FALSE_ALERT
    snapshot_path = Column(String(255), nullable=True)
    video_path = Column(String(255), nullable=True)
    notes = Column(Text, nullable=True)
    detected_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationship to timeline logs
    timeline = relationship("IncidentTimeline", back_populates="incident", cascade="all, delete-orphan", order_by="IncidentTimeline.timestamp.asc()")

    def to_dict(self):
        return {
            "id": self.id,
            "incident_id": self.incident_id,
            "camera_id": self.camera_id,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "location_name": self.location_name,
            "confidence": round(self.confidence, 4),
            "confidence_pct": round(self.confidence * 100, 1),
            "severity": self.severity,
            "status": self.status,
            "snapshot_path": self.snapshot_path,
            "video_path": self.video_path,
            "notes": self.notes,
            "detected_at": self.detected_at.isoformat() if self.detected_at else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "timeline": [t.to_dict() for t in self.timeline] if self.timeline else []
        }

class IncidentTimeline(Base):
    __tablename__ = "incident_timelines"

    id = Column(Integer, primary_key=True, index=True)
    incident_id = Column(String(50), ForeignKey("incidents.incident_id", ondelete="CASCADE"), nullable=False)
    action = Column(String(50), nullable=False)  # e.g., "DETECTED", "VERIFIED", "POLICE_NOTIFIED", "STATUS_CHANGE", "NOTE_ADDED"
    description = Column(Text, nullable=False)
    performed_by = Column(String(50), default="SYSTEM", nullable=False)  # "SYSTEM", "admin", "police"
    timestamp = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    incident = relationship("Incident", back_populates="timeline")

    def to_dict(self):
        return {
            "id": self.id,
            "incident_id": self.incident_id,
            "action": self.action,
            "description": self.description,
            "performed_by": self.performed_by,
            "timestamp": self.timestamp.isoformat() if self.timestamp else None
        }
