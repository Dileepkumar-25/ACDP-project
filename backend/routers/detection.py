"""
Detection & Streaming Router
Provides live MJPEG video streaming with AI bounding boxes, start/stop detection controls, and video file upload.
"""

import os
import shutil
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from backend.database import get_db
from backend.models.camera import Camera
from backend.services.camera_service import camera_service
from backend.config import settings
from backend.utils.logger import logger

router = APIRouter(prefix="/api/detection", tags=["Detection & Video Streaming"])

class DetectionControlRequest(BaseModel):
    camera_id: str

@router.post("/start")
def start_detection(req: DetectionControlRequest, db: Session = Depends(get_db)):
    """Starts AI detection and video capture for a camera."""
    cam = db.query(Camera).filter(Camera.camera_id == req.camera_id).first()
    if not cam:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Camera '{req.camera_id}' not found."
        )

    worker = camera_service.get_or_create_worker(cam.to_dict())
    worker.is_detecting = True
    cam.is_detecting = True
    db.commit()

    return {
        "status": "success",
        "message": f"Detection started on camera {req.camera_id}",
        "camera_id": req.camera_id,
        "is_detecting": True
    }

@router.post("/stop")
def stop_detection(req: DetectionControlRequest, db: Session = Depends(get_db)):
    """Pauses AI detection on a camera stream."""
    cam = db.query(Camera).filter(Camera.camera_id == req.camera_id).first()
    if cam:
        cam.is_detecting = False
        db.commit()

    if req.camera_id in camera_service.workers:
        camera_service.workers[req.camera_id].is_detecting = False

    return {
        "status": "success",
        "message": f"Detection paused on camera {req.camera_id}",
        "camera_id": req.camera_id,
        "is_detecting": False
    }

@router.get("/status")
def get_detection_status(db: Session = Depends(get_db)):
    """Returns real-time processing statistics (FPS, current detection metrics, active workers)."""
    cameras = db.query(Camera).all()
    cam_statuses = []

    for cam in cameras:
        worker = camera_service.workers.get(cam.camera_id)
        if worker and worker.running:
            with worker.lock:
                last_det = worker.last_detection_result
                fps = worker.fps
            cam_statuses.append({
                "camera_id": cam.camera_id,
                "name": cam.name,
                "is_running": True,
                "is_detecting": worker.is_detecting,
                "fps": fps,
                "detection": last_det
            })
        else:
            cam_statuses.append({
                "camera_id": cam.camera_id,
                "name": cam.name,
                "is_running": False,
                "is_detecting": cam.is_detecting,
                "fps": 0.0,
                "detection": {}
            })

    return {"status": "success", "cameras": cam_statuses}

@router.get("/stream/{camera_id}")
def stream_camera_feed(camera_id: str, db: Session = Depends(get_db)):
    """
    Streams live annotated MJPEG video from the camera.
    Can be directly embedded in frontend <img> tag: <img src="/api/detection/stream/CAM-001" />
    """
    cam = db.query(Camera).filter(Camera.camera_id == camera_id).first()
    if not cam:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Camera '{camera_id}' not found."
        )

    # Ensure worker is running
    camera_service.get_or_create_worker(cam.to_dict())

    return StreamingResponse(
        camera_service.generate_mjpeg_stream(camera_id),
        media_type="multipart/x-mixed-replace; boundary=frame"
    )

@router.post("/upload-video")
async def upload_test_video(
    file: UploadFile = File(...),
    camera_name: str = Form("Uploaded Test Video"),
    latitude: float = Form(17.6868),
    longitude: float = Form(83.2185),
    location_name: str = Form("Uploaded Video Test Location"),
    db: Session = Depends(get_db)
):
    """
    Uploads a video file (.mp4, .avi) for accident analysis.
    Automatically registers a new camera source pointing to the uploaded video.
    """
    if not file.filename.lower().endswith(('.mp4', '.avi', '.mov', '.mkv')):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported video format. Please upload .mp4, .avi, or .mov file."
        )

    upload_dir = settings.EVIDENCE_DIR / "uploads"
    upload_dir.mkdir(parents=True, exist_ok=True)

    dest_filename = f"upload_{int(Path(file.filename).stat().st_mtime if False else 1000)}_{file.filename}"
    dest_path = upload_dir / dest_filename

    with open(dest_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    logger.info(f"Uploaded test video saved to: {dest_path}")

    # Generate unique camera ID
    cam_count = db.query(Camera).count()
    new_cam_id = f"CAM-UP-{cam_count + 1:03d}"

    new_cam = Camera(
        camera_id=new_cam_id,
        name=camera_name,
        source_type="file",
        source_url=str(dest_path),
        latitude=latitude,
        longitude=longitude,
        location_name=location_name,
        is_active=True,
        is_detecting=True
    )
    db.add(new_cam)
    db.commit()
    db.refresh(new_cam)

    # Start stream worker
    camera_service.get_or_create_worker(new_cam.to_dict())

    return {
        "status": "success",
        "message": "Video uploaded and camera feed created successfully",
        "camera": new_cam.to_dict()
    }

@router.post("/simulate/{camera_id}")
def simulate_accident_on_camera(camera_id: str, db: Session = Depends(get_db)):
    """Triggers an in-stream collision simulation on the camera's live video feed."""
    cam = db.query(Camera).filter(Camera.camera_id == camera_id).first()
    if not cam:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Camera '{camera_id}' not found."
        )

    worker = camera_service.get_or_create_worker(cam.to_dict())
    worker.trigger_simulation()

    return {
        "status": "success",
        "message": f"Collision simulation triggered on {camera_id}. Multi-frame verifier will evaluate the stream."
    }
