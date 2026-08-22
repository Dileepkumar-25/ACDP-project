"""
YOLOv8 Accident Model Training Script
Trains or fine-tunes Ultralytics YOLOv8 on custom road accident datasets.
Automatically exports the best weights to ai/models/accident_model.pt.
"""

import os
import sys
import shutil
import argparse
from pathlib import Path

def train_accident_model(
    data_yaml: str = "ai/dataset.yaml",
    base_model: str = "yolov8n.pt",
    epochs: int = 50,
    imgsz: int = 640,
    batch: int = 16,
    output_dir: str = "ai/models"
):
    try:
        from ultralytics import YOLO
    except ImportError:
        print("[ERROR] Ultralytics is not installed. Run: pip install ultralytics")
        sys.exit(1)

    print("=" * 60)
    print("AI ROAD ACCIDENT DETECTION - YOLOv8 TRAINING PIPELINE")
    print("=" * 60)
    print(f"Base Model:    {base_model}")
    print(f"Dataset Config:{data_yaml}")
    print(f"Epochs:        {epochs}")
    print(f"Image Size:    {imgsz}")
    print(f"Batch Size:    {batch}")
    print("=" * 60)

    # Verify dataset yaml exists
    yaml_path = Path(data_yaml)
    if not yaml_path.exists():
        print(f"[ERROR] Dataset configuration file not found at: {yaml_path}")
        print("Please prepare your dataset and update ai/dataset.yaml.")
        return

    # Load base YOLO model
    print(f"[INFO] Initializing YOLOv8 with weights: {base_model}...")
    model = YOLO(base_model)

    # Execute training
    print("[INFO] Starting training run...")
    results = model.train(
        data=str(yaml_path),
        epochs=epochs,
        imgsz=imgsz,
        batch=batch,
        name="accident_detection_run",
        project="runs/detect",
        save=True,
        plots=True,
        verbose=True
    )

    # Copy best weights to ai/models/accident_model.pt
    best_weights_path = Path("runs/detect/accident_detection_run/weights/best.pt")
    target_weights_path = Path(output_dir) / "accident_model.pt"
    target_weights_path.parent.mkdir(parents=True, exist_ok=True)

    if best_weights_path.exists():
        shutil.copyfile(best_weights_path, target_weights_path)
        print("=" * 60)
        print(f"[SUCCESS] Training complete! Best weights deployed to: {target_weights_path}")
        print("=" * 60)
    else:
        print(f"[WARNING] Finished training, but best weights not found at expected path: {best_weights_path}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train custom YOLOv8 model for road accident detection.")
    parser.add_argument("--data", type=str, default="ai/dataset.yaml", help="Path to dataset.yaml")
    parser.add_argument("--model", type=str, default="yolov8n.pt", help="Pretrained model weights (yolov8n.pt, yolov8s.pt, etc.)")
    parser.add_argument("--epochs", type=int, default=50, help="Number of training epochs")
    parser.add_argument("--imgsz", type=int, default=640, help="Image resolution for training")
    parser.add_argument("--batch", type=int, default=16, help="Batch size")
    parser.add_argument("--output", type=str, default="ai/models", help="Output directory for best model")

    args = parser.parse_args()
    train_accident_model(
        data_yaml=args.data,
        base_model=args.model,
        epochs=args.epochs,
        imgsz=args.imgsz,
        batch=args.batch,
        output_dir=args.output
    )
