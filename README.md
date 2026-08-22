# AI-Powered Real-Time Accident Detection and Emergency Alert System

An end-to-end, production-grade Computer Vision and Emergency Dispatch platform that continuously monitors video streams (CCTV cameras, webcams, video files, RTSP/IP streams), automatically detects road accidents using AI (YOLOv8 + kinematic collision verification), captures snapshot & video evidence, logs geocoordinates, and broadcasts real-time alerts to responder dashboards via WebSockets.

---

## 1. System Architecture

```mermaid
flowchart TD
    subgraph Video_Input ["Video Ingestion Layer"]
        CCTV["CCTV / IP RTSP Camera"]
        Webcam["USB Webcam (Device 0)"]
        File["Uploaded Video File (.mp4)"]
        Synth["Synthetic Traffic Stream"]
    end

    subgraph AI_Engine ["AI & Computer Vision Core"]
        YOLO["Ultralytics YOLOv8 Inference\n(accident_model.pt / yolov8n.pt)"]
        Tracker["Multi-Vehicle Kinematic Tracker\n(IoU Overlap & Velocity Estimation)"]
        Verifier["Temporal Multi-Frame Verifier\n(N=5 Consecutive Frames + Cooldown)"]
    end

    subgraph Storage ["Database & Evidence Storage"]
        DB[(SQLite Database\naccidents.db)]
        Snapshots["High-Res Snapshots\n(evidence/snapshots/*.jpg)"]
        Clips["Pre/Post Video Clips\n(evidence/videos/*.mp4)"]
    end

    subgraph Backend_Services ["FastAPI Backend & Dispatch"]
        API["FastAPI REST & Streaming Server"]
        WS["WebSocket Alert Broadcaster\n(/ws/alerts)"]
        Email["SMTP Email Dispatcher"]
    end

    subgraph Frontend_UI ["Web Command Center"]
        Dashboard["Emergency Dashboard & Leaflet Map"]
        LiveView["Live MJPEG Stream & HUD Telemetry"]
        Incidents["Incident Investigation & Timeline"]
        Fleet["Camera Fleet Management"]
    end

    Video_Input --> YOLO
    YOLO --> Tracker
    Tracker --> Verifier
    Verifier -- "Confirmed Accident" --> Storage
    Storage --> Backend_Services
    Backend_Services --> WS
    WS --> Frontend_UI
    Backend_Services --> Email
```

---

## 2. Key Features

- **Dual-Mode AI Vision Engine**:
  - **Custom Model Mode**: Automatically loads `ai/models/accident_model.pt` if available to classify `accident`, `car`, `truck`, `bus`, and `motorcycle`.
  - **Intelligent Heuristic Fallback**: Utilizes pretrained YOLOv8 (`yolov8n.pt`) with vehicle centroid tracking, calculating inter-vehicle bounding box intersection (IoU $> 0.15$), sudden deceleration, and post-collision stationary blockage.
  - **In-Stream Simulation Mode**: Allows immediate demonstration with one-click synthetic accident injection.
- **Multi-Frame Verification & False Alarm Suppression**:
  - Requires $N$ consecutive positive frames (`VERIFICATION_FRAMES = 5`) above confidence threshold (`ACCIDENT_CONFIDENCE = 0.70`).
  - Enforces `ALERT_COOLDOWN_SECONDS = 60` to eliminate alert spamming on continuous incidents.
- **Evidence Capture**:
  - High-resolution annotated JPEG snapshot with detection watermark.
  - Circular frame buffer encoding a 10-second MP4 video clip ($\approx 150$ frames before and after the event).
- **Interactive GIS Mapping**:
  - Leaflet + OpenStreetMap integration with severity color-coded markers (Critical, High, Medium, Low, Resolved).
  - Deep links for instant directions in Google Maps and OpenStreetMap.
- **Real-Time Push Alerts & Audio Alarm**:
  - Instant WebSocket notification broadcast to all connected dispatcher screens.
  - Browser audio alarm synthesizer (Web Audio API) for audible alerts without missing media dependencies.
- **Role-Based JWT Security**:
  - `admin`: Full system management, user registration, camera CRUD, and incident deletion.
  - `police`: Emergency surveillance, incident verification, status transitions, and note logging.

---

## 3. Project Structure

```text
ACDP/
├── backend/
│   ├── config.py                   # App configuration & environment loader
│   ├── database.py                 # SQLite database engine & default seeders
│   ├── main.py                     # FastAPI application entry & static routes
│   ├── requirements.txt            # Python dependencies
│   ├── models/
│   │   ├── __init__.py
│   │   ├── user.py                 # User & authentication models
│   │   ├── incident.py             # Incident & IncidentTimeline models
│   │   └── camera.py               # Camera source model
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── auth.py                 # JWT login & registration endpoints
│   │   ├── incidents.py            # Incidents CRUD, filtering, CSV export
│   │   ├── detection.py            # Live MJPEG streaming & video upload
│   │   ├── cameras.py              # Camera fleet management
│   │   └── alerts.py               # WebSocket /ws/alerts & KPI stats
│   ├── services/
│   │   ├── __init__.py
│   │   ├── detector.py             # Dual-mode YOLOv8 accident detector
│   │   ├── accident_verifier.py    # Temporal multi-frame verifier & cooldown
│   │   ├── camera_service.py       # Threaded frame reader & MJPEG streamer
│   │   ├── evidence_service.py     # High-res snapshot & MP4 clip encoder
│   │   ├── location_service.py     # GPS coordinate resolver & map links
│   │   └── alert_service.py        # WebSocket broadcaster & SMTP sender
│   └── utils/
│       ├── __init__.py
│       ├── logger.py               # Rotating file & console logger
│       └── helpers.py              # Security & incident ID generators
│
├── frontend/
│   ├── index.html                  # Landing portal
│   ├── login.html                  # Dark tech login with 1-click demo buttons
│   ├── dashboard.html              # Command center with stats, map, & alert toast
│   ├── live.html                   # Dedicated multi-camera surveillance view
│   ├── incidents.html              # Filterable incident table & CSV exporter
│   ├── incident-details.html       # Deep investigation, evidence player, timeline
│   ├── cameras.html                # Camera fleet manager
│   ├── settings.html               # Threshold configuration & test sandbox
│   ├── css/
│   │   ├── style.css               # Design system & CSS variables
│   │   ├── dashboard.css           # Grid layouts, HUD badges, tables, modals
│   │   └── responsive.css          # Mobile & tablet responsiveness
│   └── js/
│       ├── api.js                  # Central API client & audio alarm synth
│       ├── map.js                  # Leaflet map manager
│       ├── dashboard.js            # Dashboard stats & WebSocket listener
│       ├── live.js                 # Live camera controls & video uploader
│       ├── incidents.js            # Incidents log & CSV exporter
│       ├── incident-details.js     # Detail view, snapshot zoom, status updater
│       ├── cameras.js              # Camera fleet manager
│       └── settings.js             # System settings & simulation triggers
│
├── ai/
│   ├── dataset.yaml                # YOLOv8 dataset configuration template
│   ├── train.py                    # YOLOv8 fine-tuning script
│   ├── detect.py                   # Standalone CLI inference script
│   └── models/
│       └── README.md               # Model placement & fallback guide
│
├── data/                           # Auto-created SQLite database (accidents.db)
├── evidence/
│   ├── snapshots/                  # Saved JPEG incident snapshots
│   ├── videos/                     # Saved MP4 incident video clips
│   └── uploads/                    # Uploaded video files
├── logs/                           # System rotating logs (app.log)
├── .env.example                    # Environment template
├── .env                            # Local configuration file
├── README.md                       # Comprehensive guide
└── run.py                          # One-command system launcher
```

---

## 4. Installation & Setup Instructions

### Prerequisites
- Python 3.10, 3.11, 3.12, 3.13, or 3.14 installed.
- Modern web browser (Chrome, Edge, Firefox).
- Webcam or video file (optional: system includes an automatic synthetic traffic stream generator).

### Step 1: Clone or Navigate to the Workspace
```powershell
cd "c:\Users\150 LAB\Downloads\ACDP"
```

### Step 2: Create and Activate a Python Virtual Environment
```powershell
python -m venv venv
.\venv\Scripts\activate
```

### Step 3: Install Required Dependencies
```powershell
pip install -r backend/requirements.txt
```

---

## 5. Running the System

Start the entire full-stack system with a single command:

```powershell
python run.py
```

The system automatically initializes directories, generates a synthetic sample traffic video, builds database tables, seeds default administrative users, and boots the FastAPI server on:

📍 **http://127.0.0.1:8000**

---

## 6. Default User Accounts

| Role | Username | Password | Capabilities |
| :--- | :--- | :--- | :--- |
| **Administrator** | `admin` | `admin123` | Full access, user registration, camera CRUD, incident deletion |
| **Police / Duty Officer** | `police` | `police123` | Live surveillance, verify incidents, update status, view evidence |

*(The login page at `http://127.0.0.1:8000/login.html` features one-click demo credentials buttons for instant access).*

---

## 7. How to Test the System

### Test Method 1: Instant Simulation Trigger (Zero Setup)
1. Open `http://127.0.0.1:8000/dashboard.html`.
2. Click **⚡ Trigger Simulation Alert** on the top navigation bar (or in the Settings page).
3. Hear the emergency audio tone, watch the alert banner appear, see the incident marker pulse on the map, and click **Investigate & Dispatch** to view the generated snapshot and timeline.

### Test Method 2: Live Video Stream & In-Stream Collision Simulation
1. Navigate to **Live Monitoring** (`http://127.0.0.1:8000/live.html`).
2. Watch the live annotated AI vision stream.
3. Click **⚡ Simulate In-Stream Collision**.
4. Observe the AI detection bounding boxes turn red, the multi-frame verification bar fill to 100%, and an emergency incident record auto-generate.

### Test Method 3: Testing with Physical Webcam
1. Navigate to **Cameras Fleet** (`http://127.0.0.1:8000/cameras.html`).
2. Click **➕ Add New Camera**, select **Source Type: Webcam**, set **Source URL: 0**, and click Save.
3. Go to **Live Monitoring** and switch the active feed to your webcam.

### Test Method 4: Testing with an Uploaded Video File
1. On **Live Monitoring**, click **📤 Upload Video File**.
2. Select any local `.mp4` video file of traffic.
3. The system will upload the file, register a camera channel, and stream the video with AI overlays.

### Test Method 5: Standalone CLI Inference
Run inference directly from the command line without opening the web dashboard:
```powershell
python ai/detect.py --source evidence/sample_traffic.mp4 --conf 0.70
```

---

## 8. REST API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `POST` | `/api/auth/login` | Authenticate user & receive JWT token |
| `GET` | `/api/auth/me` | Retrieve profile of authenticated user |
| `GET` | `/api/dashboard/stats` | KPI statistics & recent incident summary |
| `GET` | `/api/incidents` | List incidents (filter by `status`, `severity`, search, pagination) |
| `GET` | `/api/incidents/{incident_id}` | Full incident details with timeline audit history |
| `PUT` | `/api/incidents/{incident_id}/status` | Update incident status (`VERIFIED`, `POLICE_NOTIFIED`, `RESOLVED`, etc.) |
| `DELETE`| `/api/incidents/{incident_id}` | Delete incident record (Admin only) |
| `GET` | `/api/incidents/export/csv` | Download filtered incidents as CSV |
| `POST` | `/api/incidents/test-alert` | Dispatch simulated test accident incident |
| `GET` | `/api/detection/stream/{camera_id}` | Live MJPEG video stream with AI HUD |
| `POST` | `/api/detection/start` | Start AI detection on a camera stream |
| `POST` | `/api/detection/stop` | Pause AI detection on a camera stream |
| `POST` | `/api/detection/upload-video` | Upload a video file for AI analysis |
| `POST` | `/api/detection/simulate/{camera_id}`| Inject simulated accident into live stream |
| `GET` | `/api/cameras` | List all surveillance cameras |
| `POST` | `/api/cameras` | Register a new camera |
| `POST` | `/api/cameras/{camera_id}/test` | Test camera source connectivity |
| `WS` | `/ws/alerts` | Real-time WebSocket channel for emergency broadcasts |

Interactive Swagger documentation is available at: **http://127.0.0.1:8000/docs**

---

## 9. AI Model Fine-Tuning Guide

To train YOLOv8 on your custom road accident dataset:
1. Format your dataset in YOLO format (`images/train`, `labels/train`, `images/val`, `labels/val`).
2. Configure `ai/dataset.yaml`.
3. Execute the training script:
   ```powershell
   python ai/train.py --data ai/dataset.yaml --model yolov8n.pt --epochs 50 --batch 16
   ```
4. The best weights are automatically saved to `ai/models/accident_model.pt` and loaded upon next startup.

---

## 10. Limitations & Future Scope

### Prototype Scope & Safety Notice
- Alerts generated in this prototype are dispatched to the web dashboard and configurable SMTP email.
- The prototype does **not** directly call live 911 / 112 dispatch systems without official government gateway authorization.

### Future Enhancements
- Hardware edge deployment on NVIDIA Jetson Xavier / Orin devices.
- License Plate Recognition (ANPR / OCR) for hit-and-run tracking.
- Audio acoustic sensor fusion (screeching tires & glass break detection).
- Automatic drone dispatch integration to survey accident scenes prior to ambulance arrival.
