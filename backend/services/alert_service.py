"""
Alert Dispatcher & WebSocket Notification Service
Broadcasting real-time accident alerts to web dashboards via WebSocket and optional SMTP email dispatch.
"""

import json
import asyncio
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Dict, Any, Set
from fastapi import WebSocket

from backend.config import settings
from backend.utils.logger import logger

class AlertService:
    """Manages real-time alert broadcasts and external notifications."""

    def __init__(self):
        # Active WebSocket connections
        self.active_connections: Set[WebSocket] = set()

    async def connect(self, websocket: WebSocket):
        """Registers a new client WebSocket connection."""
        await websocket.accept()
        self.active_connections.add(websocket)
        logger.info(f"[WEBSOCKET] Client connected. Total active clients: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        """Removes a disconnected client."""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            logger.info(f"[WEBSOCKET] Client disconnected. Active clients: {len(self.active_connections)}")

    async def broadcast_alert(self, incident_data: Dict[str, Any]):
        """
        Broadcasts an emergency accident alert payload to all connected dashboard WebSocket clients.
        """
        if not self.active_connections:
            logger.debug("No active WebSocket clients connected to receive alert.")
            return

        payload = {
            "type": "EMERGENCY_ALERT",
            "title": "🚨 ACCIDENT DETECTED",
            "data": incident_data,
            "message": (
                f"🚨 ACCIDENT DETECTED\n\n"
                f"Incident ID: {incident_data.get('incident_id')}\n"
                f"Location: {incident_data.get('location_name')}\n"
                f"Time: {incident_data.get('detected_at')}\n"
                f"Severity: {incident_data.get('severity')}\n"
                f"AI Confidence: {int(incident_data.get('confidence', 0.0) * 100)}%\n"
                f"Evidence: Snapshot Available\n\n"
                f"Immediate verification required."
            )
        }

        dead_connections = set()
        for connection in list(self.active_connections):
            try:
                await connection.send_json(payload)
            except Exception as e:
                logger.warning(f"Failed to send alert to WebSocket client: {e}")
                dead_connections.add(connection)

        for dead in dead_connections:
            self.disconnect(dead)

    async def broadcast_status_update(self, incident_id: str, new_status: str, updated_by: str):
        """Broadcasts status change events to dashboard clients."""
        payload = {
            "type": "STATUS_UPDATE",
            "incident_id": incident_id,
            "status": new_status,
            "updated_by": updated_by
        }
        dead_connections = set()
        for connection in list(self.active_connections):
            try:
                await connection.send_json(payload)
            except Exception:
                dead_connections.add(connection)

        for dead in dead_connections:
            self.disconnect(dead)

    def send_email_alert(self, incident_data: Dict[str, Any]):
        """
        Sends an emergency email notification if SMTP is configured.
        Non-blocking background execution.
        """
        if not settings.ALERT_EMAIL_ENABLED:
            logger.debug("Email alerts are disabled in settings (ALERT_EMAIL_ENABLED=false).")
            return

        if not settings.SMTP_USERNAME or not settings.SMTP_PASSWORD:
            logger.warning("SMTP credentials not provided in .env; skipping email alert.")
            return

        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = f"🚨 EMERGENCY ALERT: Accident Detected [{incident_data.get('incident_id')}]"
            msg["From"] = settings.SMTP_USERNAME
            msg["To"] = settings.ALERT_RECIPIENT_EMAIL

            text_body = (
                f"🚨 ACCIDENT DETECTED\n\n"
                f"Incident ID: {incident_data.get('incident_id')}\n"
                f"Camera: {incident_data.get('camera_id')}\n"
                f"Location: {incident_data.get('location_name')}\n"
                f"Severity: {incident_data.get('severity')}\n"
                f"Confidence: {int(incident_data.get('confidence', 0) * 100)}%\n"
                f"Time: {incident_data.get('detected_at')}\n\n"
                f"Please open the Emergency Dashboard to review evidence and coordinate response."
            )
            msg.attach(MIMEText(text_body, "plain"))

            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
                server.starttls()
                server.login(settings.SMTP_USERNAME, settings.SMTP_PASSWORD)
                server.send_message(msg)
                logger.info(f"[EMAIL] Emergency alert sent to {settings.ALERT_RECIPIENT_EMAIL}")
        except Exception as e:
            logger.error(f"[EMAIL] Failed to send email alert: {e}")

# Singleton Alert Service Instance
alert_service = AlertService()
