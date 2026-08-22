"""
Camera Fleet Management Router
Provides CRUD operations for CCTV/webcam sources and hardware connectivity testing.
"""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
import cv2

from backend.database import get_db
from backend.models.camera import Camera
from backend.models.user import User
from backend.routers.auth import get_current_user, require_admin
from backend.services.camera_service import camera_service
from backend.utils.logger import logger

router = APIRouter(prefix="/api/cameras", tags=["Camera Management"])

class CameraCreateRequest(BaseModel):
    camera_id: str = Field(..., min_length=2, max_length=50)
    name: str = Field(..., min_length=2, max_length=100)
    source_type: str = "webcam"  # webcam, file, rtsp
    source_url: str = "0"
    latitude: float = 17.6868
    longitude: float = 83.2185
    location_name: str = "Highway Surveillance Point"
    is_active: bool = True
    is_detecting: bool = True

class CameraUpdateRequest(BaseModel):
    name: Optional[str] = None
    source_type: Optional[str] = None
    source_url: Optional[str] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    location_name: Optional[str] = None
    is_active: Optional[bool] = None
    is_detecting: Optional[bool] = None

@router.get("")
def list_cameras(db: Session = Depends(get_db)):
    """Lists all configured surveillance cameras."""
    cameras = db.query(Camera).all()
    # Enrich with live streaming worker status
    cam_list = []
    for cam in cameras:
        d = cam.to_dict()
        worker = camera_service.workers.get(cam.camera_id)
        d["is_streaming"] = (worker is not None and worker.running)
        d["fps"] = worker.fps if worker else 0.0
        cam_list.append(d)
    return {"status": "success", "cameras": cam_list}

@router.post("", status_code=status.HTTP_201_CREATED)
def create_camera(
    req: CameraCreateRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Adds a new camera to the surveillance network (Admin only)."""
    existing = db.query(Camera).filter(Camera.camera_id == req.camera_id).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Camera ID '{req.camera_id}' already exists."
        )

    cam = Camera(
        camera_id=req.camera_id,
        name=req.name,
        source_type=req.source_type,
        source_url=req.source_url,
        latitude=req.latitude,
        longitude=req.longitude,
        location_name=req.location_name,
        is_active=req.is_active,
        is_detecting=req.is_detecting
    )
    db.add(cam)
    db.commit()
    db.refresh(cam)

    if cam.is_active:
        camera_service.get_or_create_worker(cam.to_dict())

    logger.info(f"New camera registered: {cam.camera_id} by {admin.username}")
    return {"status": "success", "message": "Camera created", "camera": cam.to_dict()}

@router.get("/{camera_id}")
def get_camera(camera_id: str, db: Session = Depends(get_db)):
    """Retrieves single camera metadata."""
    cam = db.query(Camera).filter(Camera.camera_id == camera_id).first()
    if not cam:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Camera '{camera_id}' not found."
        )
    return {"status": "success", "camera": cam.to_dict()}

@router.put("/{camera_id}")
def update_camera(
    camera_id: str,
    req: CameraUpdateRequest,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Updates camera configuration (Admin only)."""
    cam = db.query(Camera).filter(Camera.camera_id == camera_id).first()
    if not cam:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Camera '{camera_id}' not found."
        )

    for field, val in req.model_dump(exclude_unset=True).items():
        setattr(cam, field, val)

    db.commit()
    db.refresh(cam)

    # Refresh worker if needed
    if camera_id in camera_service.workers:
        camera_service.stop_worker(camera_id)
    if cam.is_active:
        camera_service.get_or_create_worker(cam.to_dict())

    return {"status": "success", "message": "Camera updated", "camera": cam.to_dict()}

@router.delete("/{camera_id}")
def delete_camera(
    camera_id: str,
    db: Session = Depends(get_db),
    admin: User = Depends(require_admin)
):
    """Removes a camera from the system (Admin only)."""
    cam = db.query(Camera).filter(Camera.camera_id == camera_id).first()
    if not cam:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Camera '{camera_id}' not found."
        )

    camera_service.stop_worker(camera_id)
    db.delete(cam)
    db.commit()

    logger.info(f"Camera '{camera_id}' deleted by {admin.username}")
    return {"status": "success", "message": f"Camera '{camera_id}' deleted successfully."}

@router.post("/{camera_id}/test")
def test_camera_connection(camera_id: str, db: Session = Depends(get_db)):
    """Tests if the camera video source can be opened and read."""
    cam = db.query(Camera).filter(Camera.camera_id == camera_id).first()
    if not cam:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Camera '{camera_id}' not found."
        )

    src = cam.source_url.strip()
    success = False
    details = ""

    try:
        if src.isdigit():
            cap = cv2.VideoCapture(int(src))
        else:
            cap = cv2.VideoCapture(src)

        if cap and cap.isOpened():
            ret, frame = cap.read()
            if ret and frame is not None:
                h, w = frame.shape[:2]
                success = True
                details = f"Connection successful! Frame resolution: {w}x{h}"
            else:
                details = "Camera opened but could not read test frame."
            cap.release()
        else:
            details = f"Failed to connect to source: {src}. (Note: System will use synthetic backup stream automatically)"
    except Exception as e:
        details = f"Connection test error: {e}"

    return {
        "status": "success" if success else "warning",
        "connected": success,
        "details": details,
        "camera_id": camera_id
    }
