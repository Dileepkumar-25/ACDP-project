"""
Alerts & Dashboard Statistics Router
Handles WebSocket connections for real-time alerting and delivers dashboard aggregation metrics.
"""

from datetime import datetime, date, timezone
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from backend.database import get_db
from backend.models.incident import Incident
from backend.models.camera import Camera
from backend.services.alert_service import alert_service
from backend.utils.logger import logger

router = APIRouter(tags=["Alerts & Dashboard Analytics"])

@router.websocket("/ws/alerts")
async def websocket_alerts_endpoint(websocket: WebSocket):
    """
    WebSocket endpoint for real-time dashboard alerts.
    Clients connect to this to receive instantaneous accident broadcast payloads.
    """
    await alert_service.connect(websocket)
    try:
        while True:
            # Keep-alive ping/pong
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_text("pong")
    except WebSocketDisconnect:
        alert_service.disconnect(websocket)
    except Exception as e:
        logger.warning(f"WebSocket client exception: {e}")
        alert_service.disconnect(websocket)

@router.get("/api/dashboard/stats")
def get_dashboard_statistics(db: Session = Depends(get_db)):
    """Computes high-level monitoring statistics for dashboard KPI cards and charts."""
    today_start = datetime.combine(date.today(), datetime.min.time())

    total_incidents = db.query(Incident).count()
    today_incidents = db.query(Incident).filter(Incident.detected_at >= today_start).count()
    new_alerts = db.query(Incident).filter(Incident.status.in_(["NEW", "VERIFIED"])).count()
    high_severity = db.query(Incident).filter(Incident.severity.in_(["HIGH", "CRITICAL"])).count()
    resolved_incidents = db.query(Incident).filter(Incident.status == "RESOLVED").count()
    active_cameras = db.query(Camera).filter(Camera.is_active == True).count()

    # Severity distribution
    severity_counts = {
        "LOW": db.query(Incident).filter(Incident.severity == "LOW").count(),
        "MEDIUM": db.query(Incident).filter(Incident.severity == "MEDIUM").count(),
        "HIGH": db.query(Incident).filter(Incident.severity == "HIGH").count(),
        "CRITICAL": db.query(Incident).filter(Incident.severity == "CRITICAL").count(),
    }

    # Status distribution
    status_counts = {
        "NEW": db.query(Incident).filter(Incident.status == "NEW").count(),
        "VERIFIED": db.query(Incident).filter(Incident.status == "VERIFIED").count(),
        "POLICE_NOTIFIED": db.query(Incident).filter(Incident.status == "POLICE_NOTIFIED").count(),
        "RESPONDING": db.query(Incident).filter(Incident.status == "RESPONDING").count(),
        "RESOLVED": db.query(Incident).filter(Incident.status == "RESOLVED").count(),
        "FALSE_ALERT": db.query(Incident).filter(Incident.status == "FALSE_ALERT").count(),
    }

    # Recent 5 incidents
    recent_incidents = db.query(Incident).order_by(Incident.detected_at.desc()).limit(5).all()

    avg_conf = db.query(func.avg(Incident.confidence)).scalar() or 0.0

    return {
        "status": "success",
        "stats": {
            "total_incidents": total_incidents,
            "today_incidents": today_incidents,
            "new_alerts": new_alerts,
            "high_severity_incidents": high_severity,
            "resolved_incidents": resolved_incidents,
            "active_cameras": active_cameras,
            "avg_confidence": round(float(avg_conf) * 100, 1),
            "severity_distribution": severity_counts,
            "status_distribution": status_counts,
            "recent_incidents": [inc.to_dict() for inc in recent_incidents]
        }
    }
