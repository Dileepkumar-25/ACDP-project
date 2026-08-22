"""
Evidence Capture Service
Saves high-resolution snapshot images and short video clips for confirmed accident incidents.
"""

import os
import time
import threading
from pathlib import Path
from typing import List, Optional, Any
import numpy as np
import cv2

from backend.config import settings
from backend.utils.logger import logger

class EvidenceService:
    """Handles snapshot and video evidence generation for confirmed accidents."""

    def __init__(self):
        self.snapshots_dir = settings.SNAPSHOTS_DIR
        self.videos_dir = settings.VIDEOS_DIR
        self.snapshots_dir.mkdir(parents=True, exist_ok=True)
        self.videos_dir.mkdir(parents=True, exist_ok=True)

    def save_snapshot(
        self,
        incident_id: str,
        frame: np.ndarray,
        camera_id: str,
        confidence: float,
        severity: str,
        location_name: str
    ) -> str:
        """
        Saves annotated high-resolution JPEG snapshot.
        Returns the relative file path for database storage.
        """
        filename = f"{incident_id}.jpg"
        abs_path = self.snapshots_dir / filename
        rel_path = f"evidence/snapshots/{filename}"

        try:
            # Create a copy with clean evidence timestamp watermark
            evidence_img = frame.copy()
            h, w = evidence_img.shape[:2]

            # Bottom metadata banner
            watermark_h = 36
            banner = np.zeros((watermark_h, w, 3), dtype=np.uint8)
            cv2.addWeighted(evidence_img[h-watermark_h:h, 0:w], 0.2, banner, 0.8, 0, evidence_img[h-watermark_h:h, 0:w])

            meta_text = f"EVIDENCE | ID: {incident_id} | CAM: {camera_id} | CONF: {int(confidence*100)}% | SEV: {severity} | {location_name}"
            cv2.putText(
                evidence_img,
                meta_text,
                (12, h - 12),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.45,
                (255, 255, 255),
                1,
                cv2.LINE_AA
            )

            # Save high-quality JPEG
            cv2.imwrite(str(abs_path), evidence_img, [int(cv2.IMWRITE_JPEG_QUALITY), 95])
            logger.info(f"[EVIDENCE] Snapshot saved: {abs_path}")
            return rel_path
        except Exception as e:
            logger.error(f"Failed to save snapshot for {incident_id}: {e}")
            return ""

    def save_video_clip(
        self,
        incident_id: str,
        pre_event_frames: List[np.ndarray],
        post_event_frames: Optional[List[np.ndarray]] = None,
        fps: int = 20
    ) -> str:
        """
        Assembles frames from pre-accident rolling buffer and post-accident recording into an MP4 clip.
        Returns the relative file path for database storage.
        """
        filename = f"{incident_id}.mp4"
        abs_path = self.videos_dir / filename
        rel_path = f"evidence/videos/{filename}"

        all_frames = list(pre_event_frames)
        if post_event_frames:
            all_frames.extend(post_event_frames)

        if not all_frames:
            logger.warning(f"No frames available to generate video clip for {incident_id}")
            return ""

        def _write_video_worker(frames: List[np.ndarray], target_path: Path):
            try:
                h, w = frames[0].shape[:2]
                # Use mp4v or H264 codec
                fourcc = cv2.VideoWriter_fourcc(*'mp4v')
                writer = cv2.VideoWriter(str(target_path), fourcc, fps, (w, h))

                for f in frames:
                    if f.shape[:2] == (h, w):
                        writer.write(f)
                writer.release()
                logger.info(f"[EVIDENCE] Video clip saved: {target_path} ({len(frames)} frames)")
            except Exception as ex:
                logger.error(f"Error encoding video clip {target_path}: {ex}")

        # Run encoding asynchronously in a background thread to prevent streaming latency
        t = threading.Thread(target=_write_video_worker, args=(all_frames, abs_path), daemon=True)
        t.start()

        return rel_path

# Singleton Evidence Service
evidence_service = EvidenceService()
