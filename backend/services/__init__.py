"""Services Package for ACDP System."""

from backend.services.detector import detector, AccidentDetector
from backend.services.accident_verifier import verifier, AccidentVerifier
from backend.services.camera_service import camera_service, CameraService
from backend.services.evidence_service import evidence_service, EvidenceService
from backend.services.location_service import location_service, LocationService
from backend.services.alert_service import alert_service, AlertService

__all__ = [
    "detector",
    "AccidentDetector",
    "verifier",
    "AccidentVerifier",
    "camera_service",
    "CameraService",
    "evidence_service",
    "EvidenceService",
    "location_service",
    "LocationService",
    "alert_service",
    "AlertService"
]
