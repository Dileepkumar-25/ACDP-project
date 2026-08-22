/**
 * Camera Fleet Management Controller
 */

let editingCameraId = null;

document.addEventListener('DOMContentLoaded', () => {
  loadCamerasList();

  const addForm = document.getElementById('camera-form');
  if (addForm) {
    addForm.addEventListener('submit', handleSaveCamera);
  }
});

async function loadCamerasList() {
  const container = document.getElementById('cameras-grid');
  if (!container) return;

  container.innerHTML = `<div style="grid-column: 1/-1; text-align: center; padding: 3rem; color: var(--text-muted);">Loading cameras...</div>`;

  try {
    const data = await API.get('/api/cameras');
    const cameras = data.cameras || [];
    renderCameraCards(cameras);
  } catch (err) {
    container.innerHTML = `<div style="grid-column: 1/-1; text-align: center; color: var(--accent-danger); padding: 3rem;">Error loading cameras: ${err.message}</div>`;
  }
}

function renderCameraCards(cameras) {
  const container = document.getElementById('cameras-grid');
  if (cameras.length === 0) {
    container.innerHTML = `<div style="grid-column: 1/-1; text-align: center; padding: 3rem; color: var(--text-muted);">No cameras registered yet. Click "Add New Camera" to register one.</div>`;
    return;
  }

  const user = API.getUser() || {};
  const isAdmin = user.role === 'admin';

  container.innerHTML = cameras.map(cam => {
    const isOnline = cam.is_streaming;
    const statusDot = isOnline 
      ? `<span class="status-dot" style="background:#10b981;"></span> ONLINE (${cam.fps || 0} FPS)`
      : `<span class="status-dot" style="background:#64748b;"></span> STANDBY`;

    const adminButtons = isAdmin ? `
      <button class="btn btn-outline btn-sm" onclick="openEditCameraModal('${cam.camera_id}')">Edit</button>
      <button class="btn btn-outline btn-sm" onclick="deleteCamera('${cam.camera_id}')" style="color:var(--accent-danger);">Delete</button>
    ` : '';

    return `
      <div class="card" style="border-top: 3px solid ${isOnline ? 'var(--accent-success)' : 'var(--border-color)'};">
        <div class="card-header">
          <div>
            <div style="font-weight:700; font-size:15px; display:flex; align-items:center; gap:6px;">
              <span>📹</span> ${cam.camera_id} - ${cam.name}
            </div>
            <div style="font-size:11px; color:var(--text-muted); margin-top:2px;">Type: ${cam.source_type.toUpperCase()} &bull; Source: ${cam.source_url}</div>
          </div>
          <div class="system-status-indicator" style="font-size:11px; background:${isOnline ? 'rgba(16,185,129,0.1)' : 'rgba(100,116,139,0.1)'}; color:${isOnline ? 'var(--accent-success)' : 'var(--text-muted)'};">
            ${statusDot}
          </div>
        </div>
        <div class="card-body" style="display:flex; flex-direction:column; gap:10px;">
          <div>
            <div style="font-size:11px; color:var(--text-muted);">SURVEILLANCE SECTOR</div>
            <div style="font-size:13px; font-weight:500;">📍 ${cam.location_name}</div>
            <div style="font-size:11px; font-family:var(--font-mono); color:var(--text-secondary);">${cam.latitude.toFixed(4)}, ${cam.longitude.toFixed(4)}</div>
          </div>

          <div style="background:var(--bg-secondary); border-radius:6px; padding:8px 12px; font-size:12px; display:flex; justify-content:space-between;">
            <span style="color:var(--text-muted);">AI Detector:</span>
            <span style="font-weight:600; color:${cam.is_detecting ? 'var(--accent-success)' : 'var(--text-muted)'};">
              ${cam.is_detecting ? 'ENABLED' : 'DISABLED'}
            </span>
          </div>

          <div style="display:flex; gap:8px; margin-top:auto; padding-top:8px;">
            <button class="btn btn-outline btn-sm" onclick="testCameraConnection('${cam.camera_id}')" style="flex:1;">
              ⚡ Test Ping
            </button>
            <a href="/live.html" class="btn btn-primary btn-sm" style="flex:1;">
              👁️ View Live
            </a>
            ${adminButtons}
          </div>
        </div>
      </div>
    `;
  }).join('');
}

async function testCameraConnection(cameraId) {
  try {
    const res = await API.post(`/api/cameras/${cameraId}/test`, {});
    alert(`[CAMERA TEST RESULT]\n${res.details}`);
  } catch (err) {
    alert(`Connection test error: ${err.message}`);
  }
}

function openAddCameraModal() {
  editingCameraId = null;
  document.getElementById('modal-camera-title').textContent = 'Add New Surveillance Camera';
  document.getElementById('cam-id-input').value = '';
  document.getElementById('cam-id-input').disabled = false;
  document.getElementById('cam-name-input').value = '';
  document.getElementById('cam-type-input').value = 'webcam';
  document.getElementById('cam-url-input').value = '0';
  document.getElementById('cam-lat-input').value = '17.6868';
  document.getElementById('cam-lon-input').value = '83.2185';
  document.getElementById('cam-loc-input').value = '';
  document.getElementById('camera-modal').classList.add('active');
}

async function openEditCameraModal(cameraId) {
  try {
    const data = await API.get(`/api/cameras/${cameraId}`);
    const cam = data.camera;
    editingCameraId = cameraId;

    document.getElementById('modal-camera-title').textContent = `Edit Camera ${cameraId}`;
    document.getElementById('cam-id-input').value = cam.camera_id;
    document.getElementById('cam-id-input').disabled = true;
    document.getElementById('cam-name-input').value = cam.name;
    document.getElementById('cam-type-input').value = cam.source_type;
    document.getElementById('cam-url-input').value = cam.source_url;
    document.getElementById('cam-lat-input').value = cam.latitude;
    document.getElementById('cam-lon-input').value = cam.longitude;
    document.getElementById('cam-loc-input').value = cam.location_name;
    document.getElementById('camera-modal').classList.add('active');
  } catch (err) {
    alert(`Error loading camera info: ${err.message}`);
  }
}

async function handleSaveCamera(e) {
  e.preventDefault();
  const payload = {
    camera_id: document.getElementById('cam-id-input').value.trim(),
    name: document.getElementById('cam-name-input').value.trim(),
    source_type: document.getElementById('cam-type-input').value,
    source_url: document.getElementById('cam-url-input').value.trim(),
    latitude: parseFloat(document.getElementById('cam-lat-input').value),
    longitude: parseFloat(document.getElementById('cam-lon-input').value),
    location_name: document.getElementById('cam-loc-input').value.trim() || 'Highway Surveillance Point',
    is_active: true,
    is_detecting: true
  };

  try {
    if (editingCameraId) {
      await API.put(`/api/cameras/${editingCameraId}`, payload);
    } else {
      await API.post('/api/cameras', payload);
    }
    closeModal('camera-modal');
    loadCamerasList();
  } catch (err) {
    alert(`Failed to save camera: ${err.message}`);
  }
}

async function deleteCamera(cameraId) {
  if (!confirm(`Are you sure you want to delete camera ${cameraId}?`)) return;
  try {
    await API.delete(`/api/cameras/${cameraId}`);
    loadCamerasList();
  } catch (err) {
    alert(`Failed to delete camera: ${err.message}`);
  }
}

function closeModal(modalId) {
  document.getElementById(modalId).classList.remove('active');
}
