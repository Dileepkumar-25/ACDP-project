"""
Accident Verification Module
Implements multi-frame temporal verification, false-positive suppression, and alert cooldown management.
Ensures that a single noisy frame never triggers an emergency alert.
"""

import time
from typing import Dict, List, Tuple, Optional, Any
from collections import deque
from backend.config import settings
from backend.utils.logger import logger

class CameraVerificationState:
    """Maintains consecutive frame history and alert cooldown for a specific camera."""
    def __init__(self, camera_id: str):
        self.camera_id = camera_id
        # Rolling window of the last N frame detection results: [(is_accident, confidence, severity, timestamp)]
        self.frame_buffer: deque = deque(maxlen=settings.VERIFICATION_FRAMES * 2)
        self.consecutive_positive_count: int = 0
        self.last_confirmed_alert_time: float = 0.0
        self.last_incident_id: Optional[str] = None
        self.is_incident_active: bool = False

class AccidentVerifier:
    """
    Accident Verification Engine.
    Validates candidate detections across consecutive frames to confirm authentic accidents.
    """
    def __init__(self):
        self.camera_states: Dict[str, CameraVerificationState] = {}

    def _get_or_create_state(self, camera_id: str) -> CameraVerificationState:
        if camera_id not in self.camera_states:
            self.camera_states[camera_id] = CameraVerificationState(camera_id)
        return self.camera_states[camera_id]

    def verify_frame(
        self,
        camera_id: str,
        is_accident_candidate: bool,
        confidence: float,
        severity: str
    ) -> Dict[str, Any]:
        """
        Processes current frame detection output against temporal verification rules.
        
        Returns:
            - is_verified (bool): True if verified across the required consecutive frames
            - should_alert (bool): True only for the INITIAL confirmation (cooldown enforced)
            - avg_confidence (float): Smoothed confidence over the verification window
            - final_severity (str): Evaluated severity level
            - verification_progress (float): 0.0 to 1.0 showing progress towards confirmation
        """
        state = self._get_or_create_state(camera_id)
        now = time.time()

        # Check if detection meets minimum confidence threshold
        is_valid_candidate = is_accident_candidate and (confidence >= settings.ACCIDENT_CONFIDENCE)

        # Append to temporal sliding buffer
        state.frame_buffer.append({
            "is_valid": is_valid_candidate,
            "confidence": confidence,
            "severity": severity,
            "timestamp": now
        })

        if is_valid_candidate:
            state.consecutive_positive_count += 1
        else:
            # Gradually decay consecutive count to handle brief single-frame drops
            state.consecutive_positive_count = max(0, state.consecutive_positive_count - 1)

        # Compute progress ratio towards required verification frame threshold
        required_frames = max(1, settings.VERIFICATION_FRAMES)
        progress = min(1.0, state.consecutive_positive_count / float(required_frames))

        # Check if consecutive positive detections reach the verification threshold
        is_verified = state.consecutive_positive_count >= required_frames

        # Check if cooldown has elapsed since the last alert on this camera
        cooldown_elapsed = (now - state.last_confirmed_alert_time) >= settings.ALERT_COOLDOWN_SECONDS

        should_alert = False
        if is_verified and cooldown_elapsed and not state.is_incident_active:
            # Fresh verified accident confirmed!
            should_alert = True
            state.last_confirmed_alert_time = now
            state.is_incident_active = True
            logger.info(
                f"[VERIFIER] Accident CONFIRMED on Camera {camera_id}! "
                f"Consecutive Frames: {state.consecutive_positive_count}/{required_frames}, "
                f"Confidence: {confidence:.2f}, Severity: {severity}"
            )

        # Reset active status once no accidents are detected for several frames
        if state.consecutive_positive_count == 0 and state.is_incident_active:
            # Cooldown is still active, but scene has stabilized
            state.is_incident_active = False

        # Calculate average confidence across positive window frames
        positive_confidences = [
            f["confidence"] for f in state.frame_buffer if f["is_valid"]
        ]
        avg_confidence = (
            sum(positive_confidences) / len(positive_confidences)
            if positive_confidences
            else confidence
        )

        return {
            "is_verified": is_verified,
            "should_alert": should_alert,
            "avg_confidence": round(avg_confidence, 4),
            "final_severity": severity,
            "verification_progress": round(progress, 2),
            "consecutive_frames": state.consecutive_positive_count,
            "required_frames": required_frames,
            "in_cooldown": not cooldown_elapsed
        }

    def reset_camera_state(self, camera_id: str):
        """Resets verification state for a camera."""
        if camera_id in self.camera_states:
            del self.camera_states[camera_id]

# Singleton Verifier Instance
verifier = AccidentVerifier()
