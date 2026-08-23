"""
ACDP System Launcher & Initialization Script
Initializes directories, database, sample traffic video, and starts the FastAPI server.
"""

import os
import sys
import time
from pathlib import Path

# Add project root to sys.path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

# Ensure UTF-8 stdout/stderr encoding on Windows
if sys.platform == "win32":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    if hasattr(sys.stderr, "reconfigure"):
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")


def generate_sample_traffic_video(target_path: Path):
    """Generates a synthetic sample traffic video clip if missing."""
    if target_path.exists() and target_path.stat().st_size > 10000:
        return

    try:
        import cv2
        import numpy as np

        target_path.parent.mkdir(parents=True, exist_ok=True)
        w, h = 640, 360
        fps = 25
        duration_sec = 8
        total_frames = fps * duration_sec

        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        writer = cv2.VideoWriter(str(target_path), fourcc, fps, (w, h))

        print(f"[INIT] Generating synthetic demo traffic video at: {target_path}...")
        for i in range(total_frames):
            t = i / float(fps)
            frame = np.zeros((h, w, 3), dtype=np.uint8)

            # Road
            frame[70:300, :] = (45, 45, 45)
            # Terrain
            frame[0:70, :] = (25, 60, 30)
            frame[300:h, :] = (25, 60, 30)

            # Lanes
            offset = int((t * 150) % 50)
            for x in range(-50, w + 50, 50):
                cv2.line(frame, (x + offset, 185), (x + offset + 25, 185), (240, 240, 240), 2)
            cv2.line(frame, (0, 70), (w, 70), (200, 200, 200), 2)
            cv2.line(frame, (0, 300), (w, 300), (200, 200, 200), 2)

            # Vehicle 1
            car1_x = int((t * 140) % (w + 120)) - 80
            cv2.rectangle(frame, (car1_x, 100), (car1_x + 75, 140), (190, 60, 40), -1)
            cv2.rectangle(frame, (car1_x + 12, 108), (car1_x + 60, 132), (230, 210, 190), -1)

            # Vehicle 2
            car2_x = w - int((t * 120) % (w + 120))
            cv2.rectangle(frame, (car2_x, 210), (car2_x + 85, 255), (40, 150, 210), -1)
            cv2.rectangle(frame, (car2_x + 15, 218), (car2_x + 70, 247), (220, 220, 200), -1)

            writer.write(frame)

        writer.release()
        print("[INIT] Synthetic demo video generated successfully.")
    except Exception as e:
        print(f"[WARN] Could not generate sample video: {e}")

def main():
    print("=" * 70)
    print("AI-POWERED REAL-TIME ACCIDENT DETECTION & EMERGENCY ALERT SYSTEM")
    print("=" * 70)

    from backend.config import settings
    from backend.database import init_db
    from backend.utils.logger import logger

    # Ensure required folders exist
    settings.init_directories()

    # Generate sample video if needed
    sample_video_path = settings.BASE_DIR / "evidence" / "sample_traffic.mp4"
    generate_sample_traffic_video(sample_video_path)

    # Initialize Database Schema & Seed default accounts
    init_db()

    host = settings.HOST
    port = settings.PORT

    print("\n" + "=" * 70)
    print(f"🚀 SYSTEM READY! Server starting at: http://127.0.0.1:{port}")
    print("=" * 70)
    print("Default Authentication Accounts:")
    print("  🛡️  Administrator:   admin  /  admin123   (Full management & deletion)")
    print("  👮  Police / Duty:   police /  police123   (Surveillance & dispatch)")
    print("-" * 70)
    print("Key Web Navigation Endpoints:")
    print(f"  📊  Emergency Dashboard:  http://127.0.0.1:{port}/dashboard.html")
    print(f"  📹  Live AI Surveillance: http://127.0.0.1:{port}/live.html")
    print(f"  🚨  Incident Log:         http://127.0.0.1:{port}/incidents.html")
    print(f"  🎥  Cameras Fleet:        http://127.0.0.1:{port}/cameras.html")
    print(f"  ⚙️   System Settings:      http://127.0.0.1:{port}/settings.html")
    print(f"  📖  API Documentation:    http://127.0.0.1:{port}/docs")
    print("=" * 70 + "\n")

    try:
        import uvicorn
        uvicorn.run("backend.main:app", host=host, port=port, reload=False, log_level="info")
    except KeyboardInterrupt:
        print("\n[INFO] Server stopped by user.")
    except Exception as e:
        print(f"\n[ERROR] Failed to start server: {e}")

if __name__ == "__main__":
    main()
