# AI Accident Detection Models Directory

This directory holds weights for YOLOv8 computer vision models.

## Model Hierarchy & Fallback Mode

1. **Custom Accident Model (`accident_model.pt`)**:
   - If present in this folder, the system automatically loads this custom-trained model to detect `accident`, `car`, `truck`, `bus`, and `motorcycle` classes.
   - You can place your trained YOLOv8 weights file here: `ai/models/accident_model.pt`.

2. **Automated Intelligent Fallback Mode**:
   - If `accident_model.pt` is not present, the system loads pretrained `yolov8n.pt` and enables the kinematic vehicle collision tracking engine.
   - It tracks vehicles across frames, computes bounding-box Intersection-over-Union (IoU), identifies rapid deceleration/velocity drops, and flags collision anomalies.

3. **Training Your Own Model**:
   - Update `ai/dataset.yaml` with your annotated dataset paths.
   - Run `python ai/train.py --epochs 50 --batch 16`.
   - The best weights will automatically be saved to `ai/models/accident_model.pt`.
