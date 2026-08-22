"""
Incident Management Router
Provides CRUD operations, status transitions, timeline logging, filtering, and CSV export.
"""

import io
import csv
from datetime import datetime, timezone
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.incident import Incident, IncidentTimeline
from backend.models.camera import Camera
from backend.models.user import User
from backend.routers.auth import get_current_user, require_admin
from backend.services.alert_service import alert_service
from backend.services.evidence_service import evidence_service
from backend.utils.helpers import generate_incident_id, get_current_utc_datetime
from backend.utils.logger import logger
import numpy as np

router = APIRouter(prefix="/api/incidents", tags=["Incidents"])

# Pydantic Request Models
class CreateIncidentRequest(BaseModel):
    camera_id: str
    latitude: float
    longitude: float
    location_name: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    severity: str = "MEDIUM"
    status: str = "NEW"
    notes: Optional[str] = None
    snapshot_path: Optional[str] = None
    video_path: Optional[str] = None

class UpdateIncidentStatusRequest(BaseModel):
    status: str  # NEW, VERIFIED, POLICE_NOTIFIED, RESPONDING, RESOLVED, FALSE_ALERT
    notes: Optional[str] = None

VALID_STATUSES = {"NEW", "VERIFIED", "POLICE_NOTIFIED", "RESPONDING", "RESOLVED", "FALSE_ALERT"}
VALID_SEVERITIES = {"LOW", "MEDIUM", "HIGH", "CRITICAL"}

@router.get("")
def get_incidents(
    status_filter: Optional[str] = Query(None, alias="status"),
    severity_filter: Optional[str] = Query(None, alias="severity"),
    camera_id: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db)
):
    """Retrieves list of accident incidents with comprehensive filtering and pagination."""
    query = db.query(Incident)

    if status_filter and status_filter.upper() != "ALL":
        query = query.filter(Incident.status == status_filter.upper())

    if severity_filter and severity_filter.upper() != "ALL":
        query = query.filter(Incident.severity == severity_filter.upper())

    if camera_id:
        query = query.filter(Incident.camera_id == camera_id)

    if search:
        search_fmt = f"%{search}%"
        query = query.filter(
            (Incident.incident_id.ilike(search_fmt)) |
            (Incident.location_name.ilike(search_fmt)) |
            (Incident.camera_id.ilike(search_fmt))
        )

    total_count = query.count()
    incidents = query.order_by(Incident.detected_at.desc()).offset(offset).limit(limit).all()

    return {
        "status": "success",
        "total": total_count,
        "limit": limit,
        "offset": offset,
        "incidents": [inc.to_dict() for inc in incidents]
    }

@router.get("/export/csv")
def export_incidents_csv(
    status_filter: Optional[str] = Query(None, alias="status"),
    severity_filter: Optional[str] = Query(None, alias="severity"),
    db: Session = Depends(get_db)
):
    """Exports filtered incidents as downloadable CSV."""
    query = db.query(Incident)
    if status_filter and status_filter.upper() != "ALL":
        query = query.filter(Incident.status == status_filter.upper())
    if severity_filter and severity_filter.upper() != "ALL":
        query = query.filter(Incident.severity == severity_filter.upper())

    incidents = query.order_by(Incident.detected_at.desc()).all()

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        "Incident ID", "Camera ID", "Location", "Latitude", "Longitude",
        "AI Confidence", "Severity", "Status", "Detected At", "Notes"
    ])

    for inc in incidents:
        writer.writerow([
            inc.incident_id,
            inc.camera_id,
            inc.location_name,
            inc.latitude,
            inc.longitude,
            f"{int(inc.confidence * 100)}%",
            inc.severity,
            inc.status,
            inc.detected_at.strftime("%Y-%m-%d %H:%M:%S") if inc.detected_at else "",
            inc.notes or ""
        ])

    csv_data = output.getvalue()
    return Response(
        content=csv_data,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=accident_incidents_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"}
    )

@router.get("/{incident_id}")
def get_incident_by_id(incident_id: str, db: Session = Depends(get_db)):
    """Retrieves full details of a specific incident, including timeline audit logs."""
    incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident '{incident_id}' not found."
        )
    return {"status": "success", "incident": incident.to_dict()}

@router.post("", status_code=status.HTTP_201_CREATED)
async def create_incident(
    req: CreateIncidentRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Creates a new incident record manually or via external sensor integration."""
    incident_id = generate_incident_id()
    now_dt = get_current_utc_datetime()

    incident = Incident(
        incident_id=incident_id,
        camera_id=req.camera_id,
        latitude=req.latitude,
        longitude=req.longitude,
        location_name=req.location_name,
        confidence=req.confidence,
        severity=req.severity.upper() if req.severity.upper() in VALID_SEVERITIES else "MEDIUM",
        status=req.status.upper() if req.status.upper() in VALID_STATUSES else "NEW",
        snapshot_path=req.snapshot_path,
        video_path=req.video_path,
        notes=req.notes,
        detected_at=now_dt,
        created_at=now_dt
    )
    db.add(incident)

    timeline_entry = IncidentTimeline(
        incident_id=incident_id,
        action="CREATED",
        description=f"Incident recorded manually by {current_user.username}.",
        performed_by=current_user.username,
        timestamp=now_dt
    )
    db.add(timeline_entry)
    db.commit()
    db.refresh(incident)

    incident_dict = incident.to_dict()
    await alert_service.broadcast_alert(incident_dict)

    return {"status": "success", "message": "Incident created", "incident": incident_dict}

@router.put("/{incident_id}/status")
async def update_incident_status(
    incident_id: str,
    req: UpdateIncidentStatusRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Updates incident status (e.g., VERIFIED, POLICE_NOTIFIED, RESPONDING, RESOLVED, FALSE_ALERT) with audit logs."""
    incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident '{incident_id}' not found."
        )

    new_status = req.status.upper()
    if new_status not in VALID_STATUSES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid status '{req.status}'. Must be one of {list(VALID_STATUSES)}"
        )

    prev_status = incident.status
    incident.status = new_status
    incident.updated_at = get_current_utc_datetime()

    if req.notes:
        existing_notes = incident.notes or ""
        incident.notes = f"{existing_notes}\n[{current_user.username}]: {req.notes}".strip()

    # Record Timeline Log
    desc = f"Status changed from {prev_status} to {new_status} by {current_user.username}."
    if req.notes:
        desc += f" Note: {req.notes}"

    timeline_entry = IncidentTimeline(
        incident_id=incident_id,
        action=f"STATUS_{new_status}",
        description=desc,
        performed_by=current_user.username,
        timestamp=get_current_utc_datetime()
    )
    db.add(timeline_entry)
    db.commit()
    db.refresh(incident)

    # Broadcast status change to connected clients
    await alert_service.broadcast_status_update(incident_id, new_status, current_user.username)

    logger.info(f"Incident '{incident_id}' status updated to {new_status} by {current_user.username}")
    return {"status": "success", "message": "Status updated successfully", "incident": incident.to_dict()}

@router.delete("/{incident_id}")
def delete_incident(
    incident_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Deletes an incident record (Admin only)."""
    incident = db.query(Incident).filter(Incident.incident_id == incident_id).first()
    if not incident:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Incident '{incident_id}' not found."
        )

    db.delete(incident)
    db.commit()
    logger.info(f"Incident '{incident_id}' deleted by Admin {admin.username}")
    return {"status": "success", "message": f"Incident '{incident_id}' deleted successfully."}

@router.post("/test-alert")
async def trigger_test_alert(db: Session = Depends(get_db)):
    """
    Triggers an instant simulated accident event.
    Creates a sample high-confidence incident with snapshot and broadcasts live emergency alert via WebSocket.
    """
    incident_id = generate_incident_id()
    now_dt = get_current_utc_datetime()

    # Create synthetic demonstration image
    demo_img = np.zeros((480, 640, 3), dtype=np.uint8)
    demo_img[100:380, :] = (50, 50, 50)
    # Save snapshot
    snapshot_path = evidence_service.save_snapshot(
        incident_id=incident_id,
        frame=demo_img,
        camera_id="CAM-001",
        confidence=0.94,
        severity="HIGH",
        location_name="NH-16 Express Junction, Visakhapatnam"
    )

    incident = Incident(
        incident_id=incident_id,
        camera_id="CAM-001",
        latitude=17.6868,
        longitude=83.2185,
        location_name="NH-16 Express Junction, Visakhapatnam",
        confidence=0.94,
        severity="HIGH",
        status="NEW",
        snapshot_path=snapshot_path,
        video_path=None,
        notes="Automated Simulation Test Triggered by Operator.",
        detected_at=now_dt,
        created_at=now_dt
    )
    db.add(incident)

    timeline_entry = IncidentTimeline(
        incident_id=incident_id,
        action="TEST_SIMULATION",
        description="Simulated emergency alert generated for end-to-end verification.",
        performed_by="OPERATOR_TEST",
        timestamp=now_dt
    )
    db.add(timeline_entry)
    db.commit()
    db.refresh(incident)

    incident_dict = incident.to_dict()
    await alert_service.broadcast_alert(incident_dict)

    logger.info(f"[SIMULATION] Test accident triggered: {incident_id}")
    return {
        "status": "success",
        "message": "Simulated accident alert dispatched successfully!",
        "incident": incident_dict
    }
