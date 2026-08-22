/**
 * Live Surveillance Stream & Video Analysis Controller
 */

let activeCameraId = 'CAM-001';
let statusPollInterval = null;

document.addEventListener('DOMContentLoaded', async () => {
  await loadCameraOptions();
  switchCamera(activeCameraId);

  // Poll stream diagnostics
  statusPollInterval = setInterval(pollDetectionStatus, 1500);

  // Setup Video Upload Form
  const uploadForm = document.getElementById('upload-video-form');
  if (uploadForm) {
    uploadForm.addEventListener('submit', handleVideoUpload);
  }
});

async function loadCameraOptions() {
  try {
    const data = await API.get('/api/cameras');
    const select = document.getElementById('camera-select');
    if (!select || !data.cameras) return;

    select.innerHTML = data.cameras.map(cam => `
      <option value="${cam.camera_id}" ${cam.camera_id === activeCameraId ? 'selected' : ''}>
        ${cam.camera_id} - ${cam.name} (${cam.source_type.toUpperCase()})
      </option>
    `).join('');

    if (data.cameras.length > 0 && !activeCameraId) {
      activeCameraId = data.cameras[0].camera_id;
    }
  } catch (err) {
    console.error('Failed to fetch cameras:', err);
  }
}

function switchCamera(cameraId) {
  if (!cameraId) return;
  activeCameraId = cameraId;

  const streamImg = document.getElementById('live-stream-img');
  const streamBadge = document.getElementById('stream-cam-badge');

  if (streamImg) {
    // Append timestamp query parameter to bypass browser caching on stream change
    streamImg.src = `/api/detection/stream/${cameraId}?t=${Date.now()}`;
  }

  if (streamBadge) {
    streamBadge.textContent = cameraId;
  }
}

async function startDetection() {
  try {
    const res = await API.post('/api/detection/start', { camera_id: activeCameraId });
    document.getElementById('btn-start-detection').style.display = 'none';
    document.getElementById('btn-stop-detection').style.display = 'inline-flex';
    document.getElementById('detection-status-badge').className = 'badge badge-resolved';
    document.getElementById('detection-status-badge').textContent = 'AI DETECTOR: ACTIVE';
  } catch (e) {
    alert(`Failed to start detection: ${e.message}`);
  }
}

async function stopDetection() {
  try {
    const res = await API.post('/api/detection/stop', { camera_id: activeCameraId });
    document.getElementById('btn-start-detection').style.display = 'inline-flex';
    document.getElementById('btn-stop-detection').style.display = 'none';
    document.getElementById('detection-status-badge').className = 'badge badge-false';
    document.getElementById('detection-status-badge').textContent = 'AI DETECTOR: PAUSED';
  } catch (e) {
    alert(`Failed to stop detection: ${e.message}`);
  }
}

async function triggerLiveSimulation() {
  try {
    const res = await API.post(`/api/detection/simulate/${activeCameraId}`, {});
    alert(`Collision scenario injected into stream ${activeCameraId}!\nWatch the video feed and verification progression.`);
  } catch (e) {
    alert(`Simulation error: ${e.message}`);
  }
}

async function pollDetectionStatus() {
  try {
    const data = await API.get('/api/detection/status');
    if (!data.cameras) return;

    const currentCam = data.cameras.find(c => c.camera_id === activeCameraId);
    if (!currentCam) return;

    // Update FPS
    const fpsEl = document.getElementById('live-fps');
    if (fpsEl) fpsEl.textContent = `${currentCam.fps || 0} FPS`;

    // Update Detection info
    const det = currentCam.detection || {};
    const confEl = document.getElementById('live-confidence');
    const sevEl = document.getElementById('live-severity');
    const progEl = document.getElementById('live-verif-progress');

    if (confEl) confEl.textContent = `${Math.round((det.confidence || 0) * 100)}%`;
    if (sevEl) {
      sevEl.textContent = det.severity || 'NORMAL';
      sevEl.className = `badge badge-sev-${(det.severity || 'low').toLowerCase()}`;
    }
    if (progEl) {
      const pct = Math.round((det.verification_progress || 0) * 100);
      progEl.style.width = `${pct}%`;
    }
  } catch (err) {
    // Silent fail for polling
  }
}

async function handleVideoUpload(event) {
  event.preventDefault();
  const fileInput = document.getElementById('video-file-input');
  const nameInput = document.getElementById('video-cam-name');
  const locInput = document.getElementById('video-loc-name');

  if (!fileInput.files || fileInput.files.length === 0) {
    alert('Please select a video file (.mp4, .avi).');
    return;
  }

  const formData = new FormData();
  formData.append('file', fileInput.files[0]);
  formData.append('camera_name', nameInput.value || 'Uploaded Test Video');
  formData.append('location_name', locInput.value || 'Traffic Test Feed');

  const uploadBtn = document.getElementById('btn-upload-submit');
  uploadBtn.disabled = true;
  uploadBtn.textContent = 'Uploading & Processing...';

  try {
    const res = await API.post('/api/detection/upload-video', formData);
    alert(`Video uploaded successfully! Registered camera: ${res.camera.camera_id}`);
    closeModal('upload-modal');
    await loadCameraOptions();
    switchCamera(res.camera.camera_id);
  } catch (e) {
    alert(`Upload failed: ${e.message}`);
  } finally {
    uploadBtn.disabled = false;
    uploadBtn.textContent = 'Upload & Monitor';
  }
}

function openUploadModal() {
  document.getElementById('upload-modal').classList.add('active');
}

function closeModal(modalId) {
  document.getElementById(modalId).classList.remove('active');
}
