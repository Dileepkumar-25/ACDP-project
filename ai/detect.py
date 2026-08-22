"""
Standalone CLI Accident Detection Utility
Runs YOLOv8 accident detection or heuristic vehicle collision tracking directly on webcam or video files.
"""

import sys
import time
import argparse
from pathlib import Path
import cv2
import numpy as np

# Add project root to path
ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT_DIR))

from backend.services.detector import detector
from backend.services.accident_verifier import verifier

def run_standalone_detection(
    source: str = "0",
    confidence_thresh: float = 0.70,
    save_output: bool = False,
    output_path: str = "evidence/annotated_output.mp4"
):
    print("=" * 60)
    print("AI ROAD ACCIDENT DETECTION - STANDALONE CLI INFERENCE")
    print("=" * 60)
    print(f"Video Source:       {source}")
    print(f"Confidence Thresh:  {confidence_thresh}")
    print("Press 'q' or ESC in the video window to quit.")
    print("=" * 60)

    # Open video capture
    if source.isdigit():
        cap = cv2.VideoCapture(int(source))
    else:
        cap = cv2.VideoCapture(source)

    if not cap or not cap.isOpened():
        print(f"[ERROR] Could not open video source: {source}")
        return

    fps = cap.get(cv2.CAP_PROP_FPS) or 30.0
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)) or 640
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)) or 480

    writer = None
    if save_output:
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))
        print(f"[INFO] Saving output video to: {output_path}")

    frame_idx = 0
    cam_id = "CLI-STREAM"

    try:
        while True:
            ret, frame = cap.read()
            if not ret or frame is None:
                print("[INFO] End of video stream reached.")
                break

            frame_idx += 1

            # Run detection
            result = detector.process_frame(frame)
            annotated = result["annotated_frame"]
            is_accident = result["is_accident"]
            conf = result["confidence"]
            sev = result["severity"]

            # Multi-frame verification
            v_res = verifier.verify_frame(cam_id, is_accident, conf, sev)

            if v_res["should_alert"]:
                print(f"\n🚨 [CONFIRMED ACCIDENT DETECTED] Frame #{frame_idx} | Confidence: {conf:.2f} | Severity: {sev}")

            if writer:
                writer.write(annotated)

            cv2.imshow("ACDP - Standalone AI Accident Detection", annotated)
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q') or key == 27:
                print("\n[INFO] Exiting detection.")
                break
    finally:
        cap.release()
        if writer:
            writer.release()
        cv2.destroyAllWindows()

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run standalone accident detection on video or webcam.")
    parser.add_argument("--source", type=str, default="0", help="Video source (0 for webcam, or path to .mp4)")
    parser.add_argument("--conf", type=float, default=0.70, help="Accident confidence threshold")
    parser.add_argument("--save", action="store_true", help="Save output video")
    parser.add_argument("--out", type=str, default="evidence/annotated_output.mp4", help="Output file path")

    args = parser.parse_args()
    run_standalone_detection(
        source=args.source,
        confidence_thresh=args.conf,
        save_output=args.save,
        output_path=args.out
    )
