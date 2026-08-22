"""
FastAPI HTTP & Endpoint Test Suite
Verifies all REST API endpoints, status transitions, and response payloads.
"""

import sys
import unittest
from pathlib import Path
from fastapi.testclient import TestClient

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from backend.main import app

class ApiEndpointsTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_01_root_and_static_html(self):
        """Test landing and HTML page availability."""
        res = self.client.get("/")
        self.assertEqual(res.status_code, 200)
        self.assertIn("ACDP SURVEILLANCE", res.text)

        res = self.client.get("/login.html")
        self.assertEqual(res.status_code, 200)

        res = self.client.get("/dashboard.html")
        self.assertEqual(res.status_code, 200)

    def test_02_auth_flow(self):
        """Test login as admin and police."""
        res = self.client.post("/api/auth/login", data={"username": "admin", "password": "admin123"})
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("access_token", data)
        self.assertEqual(data["user"]["role"], "admin")
        admin_token = data["access_token"]

        # Test profile /me
        res = self.client.get("/api/auth/me", headers={"Authorization": f"Bearer {admin_token}"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["user"]["username"], "admin")

    def test_03_dashboard_stats(self):
        """Test statistics aggregation."""
        res = self.client.get("/api/dashboard/stats")
        self.assertEqual(res.status_code, 200)
        stats = res.json()["stats"]
        self.assertIn("total_incidents", stats)
        self.assertIn("active_cameras", stats)
        self.assertIn("severity_distribution", stats)

    def test_04_cameras_api(self):
        """Test camera listing and status."""
        res = self.client.get("/api/cameras")
        self.assertEqual(res.status_code, 200)
        cameras = res.json()["cameras"]
        self.assertGreaterEqual(len(cameras), 1)

    def test_05_test_alert_and_lifecycle(self):
        """Test simulation trigger and incident status transition."""
        # 1. Trigger test alert
        res = self.client.post("/api/incidents/test-alert")
        self.assertEqual(res.status_code, 200)
        incident = res.json()["incident"]
        inc_id = incident["incident_id"]

        # 2. Get by ID
        res = self.client.get(f"/api/incidents/{inc_id}")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["incident"]["incident_id"], inc_id)

        # 3. Update status with police auth
        login_res = self.client.post("/api/auth/login", data={"username": "police", "password": "police123"})
        token = login_res.json()["access_token"]

        status_res = self.client.put(
            f"/api/incidents/{inc_id}/status",
            json={"status": "VERIFIED", "notes": "Officer verified via live feed."},
            headers={"Authorization": f"Bearer {token}"}
        )
        self.assertEqual(status_res.status_code, 200)
        self.assertEqual(status_res.json()["incident"]["status"], "VERIFIED")

        # 4. Filter incidents
        filter_res = self.client.get("/api/incidents?status=VERIFIED")
        self.assertEqual(filter_res.status_code, 200)
        self.assertGreaterEqual(filter_res.json()["total"], 1)

if __name__ == "__main__":
    unittest.main()
