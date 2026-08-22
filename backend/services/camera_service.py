"""
Camera Service & Live Stream Manager
Handles multi-source video capture (Webcam, File, RTSP, Synthetic Stream),
threaded frame reading, rolling frame buffer, AI detection pipeline, and MJPEG stream encoding.
"""

import os
import time
import asyncio
import threading
from typing import Dict, Optional, Generator, Any, List
from collections import deque
import numpy as np
import cv2

from backend.config import settings
from backend.utils.logger import logger
from backend.services.detector import detector
from backend.services.accident_verifier import verifier
from backend.services.evidence_service import evidence_service
from backend.services.alert_service import alert_service
from backend.utils.helpers import generate_incident_id, get_current_utc_datetime

class CameraStreamWorker:
    """Runs a dedicated background thread for a camera source."""

    def __init__(self, camera_id: str, name: str, source_url: str, source_type: str,
                 latitude: float, longitude: float, location_name: str):
        self.camera_id = camera_id
        self.name = name
        self.source_url = source_url
        self.source_type = source_type
        self.latitude = latitude
        self.longitude = longitude
        self.location_name = location_name

        self.running = False
        self.is_detecting = True
        self.thread: Optional[threading.Thread] = None
        self.cap: Optional[cv2.VideoCapture] = None
        
        # Frame buffers
        self.latest_raw_frame: Optional[np.ndarray] = None
        self.latest_annotated_frame: Optional[np.ndarray] = None
        self.frame_buffer: deque = deque(maxlen=150)  # ~5-7 seconds pre-accident buffer
        
        # Stream statistics
        self.fps = 0.0
        self.frame_count = 0
        self.last_detection_result: Dict[str, Any] = {}
        self.simulate_accident_flag = False
        self.lock = threading.Lock()

    def start(self):
        """Starts the capture and analysis worker thread."""
        if self.running:
            return
        self.running = True
        self.thread = threading.Thread(target=self._run_loop, name=f"CamWorker-{self.camera_id}", daemon=True)
        self.thread.start()
        logger.info(f"[CAMERA] Started worker for {self.camera_id} ({self.name}) on source: {self.source_url}")

    def stop(self):
        """Stops the worker thread."""
        self.running = False
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=1.0)
        if self.cap:
            try:
                self.cap.release()
            except Exception:
                pass
        logger.info(f"[CAMERA] Stopped worker for {self.camera_id}")

    def trigger_simulation(self):
        """Manually triggers a simulated accident event for live testing."""
        self.simulate_accident_flag = True

    def _open_capture(self) -> Optional[cv2.VideoCapture]:
        """Attempts to open the video source (webcam device, video file, or network stream)."""
        src = self.source_url.strip()
        try:
            if src.isdigit():
                cap = cv2.VideoCapture(int(src), cv2.CAP_DSHOW if os.name == 'nt' else cv2.CAP_ANY)
            elif os.path.exists(src):
                cap = cv2.VideoCapture(src)
            elif src.startswith("rtsp://") or src.startswith("http://") or src.startswith("https://"):
                cap = cv2.VideoCapture(src)
            else:
                # Video file relative path
                candidate = str(settings.BASE_DIR / src)
                if os.path.exists(candidate):
                    cap = cv2.VideoCapture(candidate)
                else:
                    return None

            if cap and cap.isOpened():
                return cap
            return None
        except Exception as e:
            logger.warning(f"Error opening capture for {self.camera_id}: {e}")
            return None

    def _generate_synthetic_traffic_frame(self, t: float) -> np.ndarray:
        """Generates a realistic synthetic highway traffic frame when no hardware camera or file is connected."""
        w, h = 640, 360
        frame = np.zeros((h, w, 3), dtype=np.uint8)

        # Draw road tarmac
        road_y1, road_y2 = 80, 320
        frame[road_y1:road_y2, :] = (45, 45, 45)

        # Draw grass/terrain
        frame[0:road_y1, :] = (30, 70, 35)
        frame[road_y2:h, :] = (30, 70, 35)

        # Draw road lane markings
        lane_offset = int((t * 120) % 60)
        for x in range(-60, w + 60, 60):
            cv2.line(frame, (x + lane_offset, 200), (x + lane_offset + 30, 200), (240, 240, 240), 2)

        # Draw curbs
        cv2.line(frame, (0, road_y1), (w, road_y1), (200, 200, 200), 2)
        cv2.line(frame, (0, road_y2), (w, road_y2), (200, 200, 200), 2)

        # Animated synthetic vehicles
        # Car 1: moving left to right
        car1_x = int((t * 160) % (w + 100)) - 60
        car1_y = 120
        cv2.rectangle(frame, (car1_x, car1_y), (car1_x + 80, car1_y + 45), (180, 50, 40), -1)
        cv2.rectangle(frame, (car1_x + 15, car1_y + 8), (car1_x + 65, car1_y + 37), (220, 200, 180), -1)

        # Car 2: moving right to left
        car2_x = w - int((t * 130) % (w + 100))
        car2_y = 230
        cv2.rectangle(frame, (car2_x, car2_y), (car2_x + 90, car2_y + 50), (40, 140, 200), -1)
        cv2.rectangle(frame, (car2_x + 20, car2_y + 10), (car2_x + 70, car2_y + 40), (220, 220, 200), -1)

        return frame

    def _run_loop(self):
        """Worker thread loop."""
        self.cap = self._open_capture()
        sim_start_time = time.time()
        fps_timer = time.time()
        fps_counter = 0

        while self.running:
            raw_frame = None

            if self.cap and self.cap.isOpened():
                ret, frame = self.cap.read()
                if ret and frame is not None:
                    raw_frame = frame
                else:
                    # If video file ended, loop back to start
                    if self.source_type == "file":
                        self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                    else:
                        # Reconnect delay
                        time.sleep(0.5)
                        self.cap = self._open_capture()
            
            if raw_frame is None:
                # Use synthetic traffic generator so the stream always displays video
                raw_frame = self._generate_synthetic_traffic_frame(time.time() - sim_start_time)
                time.sleep(0.033)  # ~30 FPS throttle for synthetic mode

            # Resize if huge to maintain fast real-time inference
            h, w = raw_frame.shape[:2]
            if w > 1280:
                raw_frame = cv2.resize(raw_frame, (1280, int(h * 1280 / w)))

            # Store in rolling buffer for evidence clips
            with self.lock:
                self.latest_raw_frame = raw_frame
                self.frame_buffer.append(raw_frame)

            # Run AI Accident Detection
            if self.is_detecting:
                sim_trigger = self.simulate_accident_flag
                if self.simulate_accident_flag:
                    self.simulate_accident_flag = False  # Reset one-shot trigger

                det_result = detector.process_frame(raw_frame, simulate_accident=sim_trigger)
                annotated = det_result["annotated_frame"]
                is_accident = det_result["is_accident"]
                confidence = det_result["confidence"]
                severity = det_result["severity"]

                # Run Multi-Frame Verification
                verif_result = verifier.verify_frame(
                    camera_id=self.camera_id,
                    is_accident_candidate=is_accident,
                    confidence=confidence,
                    severity=severity
                )

                # If confirmed and should trigger alert
                if verif_result["should_alert"]:
                    self._handle_confirmed_incident(
                        frame=annotated,
                        confidence=verif_result["avg_confidence"],
                        severity=verif_result["final_severity"]
                    )

                with self.lock:
                    self.latest_annotated_frame = annotated
                    self.last_detection_result = {
                        "is_accident": is_accident,
                        "is_verified": verif_result["is_verified"],
                        "confidence": verif_result["avg_confidence"],
                        "severity": verif_result["final_severity"],
                        "verification_progress": verif_result["verification_progress"],
                        "in_cooldown": verif_result["in_cooldown"]
                    }
            else:
                with self.lock:
                    self.latest_annotated_frame = raw_frame

            # Calculate FPS
            fps_counter += 1
            now = time.time()
            if now - fps_timer >= 1.0:
                self.fps = round(fps_counter / (now - fps_timer), 1)
                fps_counter = 0
                fps_timer = now

        if self.cap:
            self.cap.release()

    def _handle_confirmed_incident(self, frame: np.ndarray, confidence: float, severity: str):
        """Creates incident in database, saves snapshots/videos, and broadcasts alerts."""
        try:
            from backend.database import SessionLocal
            from backend.models.incident import Incident, IncidentTimeline

            incident_id = generate_incident_id()
            logger.info(f"[CAMERA] Generating new verified incident record: {incident_id}")

            # 1. Save Snapshot Evidence
            snapshot_path = evidence_service.save_snapshot(
                incident_id=incident_id,
                frame=frame,
                camera_id=self.camera_id,
                confidence=confidence,
                severity=severity,
                location_name=self.location_name
            )

            # 2. Save Video Clip Evidence
            with self.lock:
                pre_frames = list(self.frame_buffer)
            video_path = evidence_service.save_video_clip(
                incident_id=incident_id,
                pre_event_frames=pre_frames,
                fps=20
            )

            # 3. Store in Database
            db = SessionLocal()
            try:
                now_dt = get_current_utc_datetime()
                incident = Incident(
                    incident_id=incident_id,
                    camera_id=self.camera_id,
                    latitude=self.latitude,
                    longitude=self.longitude,
                    location_name=self.location_name,
                    confidence=confidence,
                    severity=severity,
                    status="NEW",
                    snapshot_path=snapshot_path,
                    video_path=video_path,
                    notes=f"AI-Verified road collision on {self.name}. Multi-frame verification passed.",
                    detected_at=now_dt,
                    created_at=now_dt
                )
                db.add(incident)

                # Add initial timeline log
                timeline_entry = IncidentTimeline(
                    incident_id=incident_id,
                    action="DETECTED",
                    description=f"Accident detected by AI Vision model on {self.name} with {int(confidence*100)}% confidence.",
                    performed_by="AI_SYSTEM",
                    timestamp=now_dt
                )
                db.add(timeline_entry)
                db.commit()
                db.refresh(incident)

                incident_dict = incident.to_dict()

                # 4. Broadcast via WebSocket asynchronously
                try:
                    loop = asyncio.get_event_loop()
                    if loop.is_running():
                        asyncio.run_coroutine_threadsafe(alert_service.broadcast_alert(incident_dict), loop)
                    else:
                        asyncio.run(alert_service.broadcast_alert(incident_dict))
                except Exception as ex:
                    logger.warning(f"WebSocket broadcast scheduling: {ex}")

                # 5. Dispatch Email (if configured)
                evidence_service_thread = threading.Thread(
                    target=alert_service.send_email_alert,
                    args=(incident_dict,),
                    daemon=True
                )
                evidence_service_thread.start()

            finally:
                db.close()

        except Exception as e:
            logger.error(f"Error handling confirmed incident: {e}", exc_info=True)


class CameraService:
    """Fleet manager for all camera workers."""

    def __init__(self):
        self.workers: Dict[str, CameraStreamWorker] = {}

    def get_or_create_worker(self, camera_data: Dict[str, Any]) -> CameraStreamWorker:
        """Retrieves an existing worker or starts a new one for the camera."""
        cam_id = camera_data["camera_id"]
        if cam_id not in self.workers:
            worker = CameraStreamWorker(
                camera_id=cam_id,
                name=camera_data.get("name", f"Camera {cam_id}"),
                source_url=camera_data.get("source_url", "0"),
                source_type=camera_data.get("source_type", "webcam"),
                latitude=camera_data.get("latitude", 17.6868),
                longitude=camera_data.get("longitude", 83.2185),
                location_name=camera_data.get("location_name", "Highway Zone")
            )
            worker.start()
            self.workers[cam_id] = worker
        return self.workers[cam_id]

    def stop_worker(self, camera_id: str):
        """Stops and removes a camera worker."""
        if camera_id in self.workers:
            self.workers[camera_id].stop()
            del self.workers[camera_id]

    def stop_all(self):
        """Stops all active camera workers."""
        for cam_id in list(self.workers.keys()):
            self.stop_worker(cam_id)

    def generate_mjpeg_stream(self, camera_id: str) -> Generator[bytes, None, None]:
        """Generates MJPEG multipart byte stream for live video feed."""
        worker = self.workers.get(camera_id)
        if not worker:
            return

        while worker.running:
            with worker.lock:
                frame = worker.latest_annotated_frame

            if frame is not None:
                ret, jpeg = cv2.imencode('.jpg', frame, [int(cv2.IMWRITE_JPEG_QUALITY), 75])
                if ret:
                    yield (
                        b'--frame\r\n'
                        b'Content-Type: image/jpeg\r\n\r\n' + jpeg.tobytes() + b'\r\n'
                    )
            time.sleep(0.04)  # ~25 FPS output stream

# Singleton Camera Service
camera_service = CameraService()
