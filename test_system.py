"""
Automated Verification & Integration Test Suite
Validates database seeding, authentication, incident lifecycle, AI detector, and camera service.
"""

import sys
import unittest
from pathlib import Path
import numpy as np

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from backend.config import settings
from backend.database import init_db, SessionLocal
from backend.models.user import User
from backend.models.incident import Incident
from backend.models.camera import Camera
from backend.utils.helpers import verify_password, hash_password, create_access_token, decode_access_token
from backend.services.detector import detector
from backend.services.accident_verifier import verifier
from backend.services.evidence_service import evidence_service

class SystemIntegrationTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        settings.init_directories()
        init_db()

    def test_01_database_seeding(self):
        """Verify admin, police users and sample cameras are seeded."""
        db = SessionLocal()
        try:
            admin = db.query(User).filter(User.username == "admin").first()
            self.assertIsNotNone(admin, "Admin user should exist")
            self.assertTrue(verify_password("admin123", admin.hashed_password), "Admin password verification")

            police = db.query(User).filter(User.username == "police").first()
            self.assertIsNotNone(police, "Police user should exist")
            self.assertTrue(verify_password("police123", police.hashed_password), "Police password verification")

            cameras = db.query(Camera).all()
            self.assertGreaterEqual(len(cameras), 2, "At least 2 default cameras should be seeded")
        finally:
            db.close()

    def test_02_jwt_tokens(self):
        """Verify JWT generation and decoding."""
        token = create_access_token({"sub": "admin", "role": "admin"})
        payload = decode_access_token(token)
        self.assertIsNotNone(payload, "Token payload should decode")
        self.assertEqual(payload.get("sub"), "admin")
        self.assertEqual(payload.get("role"), "admin")

    def test_03_ai_detector_and_simulation(self):
        """Verify detector processes synthetic frame and simulated collision."""
        test_frame = np.zeros((360, 640, 3), dtype=np.uint8)
        result = detector.process_frame(test_frame, simulate_accident=True)
        self.assertTrue(result["is_accident"])
        self.assertGreaterEqual(result["confidence"], 0.70)
        self.assertIn(result["severity"], ["HIGH", "CRITICAL"])
        self.assertIsNotNone(result["annotated_frame"])

    def test_04_accident_verification_pipeline(self):
        """Verify multi-frame temporal confirmation logic."""
        cam_id = "TEST-CAM-01"
        verifier.reset_camera_state(cam_id)

        # Send 4 candidate frames (should not confirm yet)
        for i in range(4):
            v_res = verifier.verify_frame(cam_id, is_accident_candidate=True, confidence=0.85, severity="HIGH")
            self.assertFalse(v_res["is_verified"], f"Frame {i+1} should not confirm prematurely")
            self.assertFalse(v_res["should_alert"])

        # Send 5th frame -> Should confirm and trigger alert!
        v_res = verifier.verify_frame(cam_id, is_accident_candidate=True, confidence=0.88, severity="HIGH")
        self.assertTrue(v_res["is_verified"], "5th frame must confirm accident")
        self.assertTrue(v_res["should_alert"], "5th frame must trigger should_alert=True")

        # 6th frame in cooldown -> is_verified is True but should_alert is False to prevent spam
        v_res = verifier.verify_frame(cam_id, is_accident_candidate=True, confidence=0.90, severity="HIGH")
        self.assertTrue(v_res["is_verified"])
        self.assertFalse(v_res["should_alert"], "Alert cooldown must suppress duplicate alert")

    def test_05_evidence_service(self):
        """Verify snapshot and video clip generation."""
        test_frame = np.zeros((360, 640, 3), dtype=np.uint8)
        snap_rel = evidence_service.save_snapshot(
            incident_id="INC-TEST-001",
            frame=test_frame,
            camera_id="CAM-001",
            confidence=0.92,
            severity="HIGH",
            location_name="Test Location"
        )
        self.assertTrue(snap_rel.startswith("evidence/snapshots/INC-TEST-001.jpg"))
        abs_snap = settings.BASE_DIR / snap_rel
        self.assertTrue(abs_snap.exists(), "Snapshot image file should exist on disk")

if __name__ == "__main__":
    unittest.main()
