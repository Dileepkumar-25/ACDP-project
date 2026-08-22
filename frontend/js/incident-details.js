/**
 * Detailed Incident Investigation & Status Transition Controller
 */

let currentIncident = null;
let detailMap = null;

document.addEventListener('DOMContentLoaded', async () => {
  const urlParams = new URLSearchParams(window.location.search);
  const incidentId = urlParams.get('id');

  if (!incidentId) {
    alert('No Incident ID specified.');
    window.location.href = '/incidents.html';
    return;
  }

  await loadIncidentDetails(incidentId);
});

async function loadIncidentDetails(incidentId) {
  try {
    const data = await API.get(`/api/incidents/${incidentId}`);
    if (data.status === 'success') {
      currentIncident = data.incident;
      renderIncidentView(currentIncident);
    }
  } catch (err) {
    alert(`Failed to load incident details: ${err.message}`);
    window.location.href = '/incidents.html';
  }
}

function renderIncidentView(inc) {
  document.getElementById('inc-id-header').textContent = inc.incident_id;
  document.getElementById('inc-id-badge').textContent = inc.incident_id;
  document.getElementById('inc-camera-id').textContent = inc.camera_id;
  document.getElementById('inc-location-name').textContent = inc.location_name;
  document.getElementById('inc-coordinates').textContent = `${inc.latitude.toFixed(4)}, ${inc.longitude.toFixed(4)}`;
  document.getElementById('inc-confidence').textContent = `${Math.round((inc.confidence || 0) * 100)}%`;
  document.getElementById('inc-confidence-bar').style.width = `${Math.round((inc.confidence || 0) * 100)}%`;
  document.getElementById('inc-detected-time').textContent = inc.detected_at ? new Date(inc.detected_at).toLocaleString() : '-';

  // Severity Badge
  const sevEl = document.getElementById('inc-severity-badge');
  sevEl.className = `badge badge-sev-${(inc.severity || 'medium').toLowerCase()}`;
  sevEl.textContent = inc.severity;

  // Status Badge
  const statusEl = document.getElementById('inc-status-badge');
  statusEl.className = `badge badge-${(inc.status || 'new').toLowerCase().replace('_', '-')}`;
  statusEl.textContent = inc.status.replace('_', ' ');

  // Snapshot Evidence
  const snapshotImg = document.getElementById('inc-snapshot-img');
  const noSnapPlaceholder = document.getElementById('inc-no-snapshot');
  if (inc.snapshot_path) {
    snapshotImg.src = `/${inc.snapshot_path}`;
    snapshotImg.style.display = 'block';
    if (noSnapPlaceholder) noSnapPlaceholder.style.display = 'none';
  } else {
    snapshotImg.style.display = 'none';
    if (noSnapPlaceholder) noSnapPlaceholder.style.display = 'flex';
  }

  // Video Evidence
  const videoPlayer = document.getElementById('inc-video-player');
  const videoSource = document.getElementById('inc-video-source');
  const noVideoPlaceholder = document.getElementById('inc-no-video');
  if (inc.video_path) {
    videoSource.src = `/${inc.video_path}`;
    videoPlayer.load();
    videoPlayer.style.display = 'block';
    if (noVideoPlaceholder) noVideoPlaceholder.style.display = 'none';
  } else {
    videoPlayer.style.display = 'none';
    if (noVideoPlaceholder) noVideoPlaceholder.style.display = 'flex';
  }

  // Deep Map Links
  document.getElementById('link-osm').href = `https://www.openstreetmap.org/?mlat=${inc.latitude}&mlon=${inc.longitude}#map=16/${inc.latitude}/${inc.longitude}`;
  document.getElementById('link-gmaps').href = `https://www.google.com/maps/search/?api=1&query=${inc.latitude},${inc.longitude}`;

  // Mini Leaflet Map
  initMiniMap(inc.latitude, inc.longitude, inc.severity, inc.status);

  // Render Timeline
  renderTimeline(inc.timeline || []);

  // Update Status Action Buttons
  highlightActiveStatusButtons(inc.status);
}

function initMiniMap(lat, lon, severity, status) {
  if (typeof L === 'undefined') return;

  if (detailMap) {
    detailMap.remove();
  }

  detailMap = L.map('incident-mini-map', {
    zoomControl: false,
    attributionControl: false
  }).setView([lat, lon], 14);

  L.tileLayer('https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png', {
    maxZoom: 19,
    subdomains: 'abcd'
  }).addTo(detailMap);

  const markerColor = status === 'RESOLVED' ? '#10b981' : (severity === 'CRITICAL' || severity === 'HIGH' ? '#ef4444' : '#f59e0b');

  const customIcon = L.divIcon({
    className: 'mini-map-pin',
    html: `<div style="width:18px; height:18px; border-radius:50%; background:${markerColor}; border:3px solid #ffffff; box-shadow:0 0 10px rgba(0,0,0,0.6);"></div>`,
    iconSize: [18, 18],
    iconAnchor: [9, 9]
  });

  L.marker([lat, lon], { icon: customIcon }).addTo(detailMap);
}

function renderTimeline(timeline) {
  const container = document.getElementById('timeline-container');
  if (!container) return;

  if (timeline.length === 0) {
    container.innerHTML = `<div style="color:var(--text-muted); font-size:12px;">No timeline events recorded yet.</div>`;
    return;
  }

  container.innerHTML = timeline.map(item => {
    const timeStr = item.timestamp ? new Date(item.timestamp).toLocaleString() : '';
    return `
      <div class="timeline-item">
        <div class="timeline-dot"></div>
        <div class="timeline-content">
          <div class="timeline-time">${timeStr} &bull; ${item.performed_by}</div>
          <div class="timeline-title">${item.action.replace('_', ' ')}</div>
          <div class="timeline-desc">${item.description}</div>
        </div>
      </div>
    `;
  }).join('');
}

function highlightActiveStatusButtons(currentStatus) {
  // Disable current status button to prevent redundant updates
  const btns = ['VERIFIED', 'POLICE_NOTIFIED', 'RESPONDING', 'RESOLVED', 'FALSE_ALERT'];
  btns.forEach(st => {
    const btn = document.getElementById(`btn-status-${st.toLowerCase().replace('_', '-')}`);
    if (btn) {
      if (st === currentStatus) {
        btn.classList.add('btn-primary');
        btn.classList.remove('btn-outline');
      } else {
        btn.classList.remove('btn-primary');
        btn.classList.add('btn-outline');
      }
    }
  });
}

let pendingNewStatus = null;

function promptStatusUpdate(newStatus) {
  pendingNewStatus = newStatus;
  document.getElementById('status-modal-target').textContent = newStatus.replace('_', ' ');
  document.getElementById('status-notes-input').value = '';
  document.getElementById('status-update-modal').classList.add('active');
}

async function confirmStatusUpdate() {
  if (!pendingNewStatus || !currentIncident) return;

  const notes = document.getElementById('status-notes-input').value.trim();
  const confirmBtn = document.getElementById('btn-confirm-status');
  confirmBtn.disabled = true;

  try {
    const res = await API.put(`/api/incidents/${currentIncident.incident_id}/status`, {
      status: pendingNewStatus,
      notes: notes || undefined
    });

    closeModal('status-update-modal');
    await loadIncidentDetails(currentIncident.incident_id);
  } catch (err) {
    alert(`Failed to update status: ${err.message}`);
  } finally {
    confirmBtn.disabled = false;
  }
}

function zoomSnapshot() {
  const snapshotImg = document.getElementById('inc-snapshot-img');
  if (snapshotImg && snapshotImg.src) {
    window.open(snapshotImg.src, '_blank');
  }
}

function closeModal(modalId) {
  document.getElementById(modalId).classList.remove('active');
}
