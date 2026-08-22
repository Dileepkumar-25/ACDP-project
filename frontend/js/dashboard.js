/**
 * Main Dashboard Controller & Real-Time Alert Manager
 */

let mapManager = null;
let alertSocket = null;

document.addEventListener('DOMContentLoaded', async () => {
  // Initialize Leaflet Map
  mapManager = new IncidentMapManager('incident-map');

  // Load Dashboard Data
  await loadDashboardData();

  // Connect WebSocket for Live Alerts
  connectAlertWebSocket();

  // Polling fallback every 30 seconds
  setInterval(loadDashboardData, 30000);
});

async function loadDashboardData() {
  try {
    const data = await API.get('/api/dashboard/stats');
    if (data.status === 'success') {
      updateStatsCards(data.stats);
      renderRecentIncidents(data.stats.recent_incidents || []);
      if (mapManager) {
        mapManager.loadIncidents(data.stats.recent_incidents || []);
      }
    }
  } catch (error) {
    console.error('Failed to load dashboard statistics:', error);
  }
}

function updateStatsCards(stats) {
  document.getElementById('stat-total-incidents').textContent = stats.total_incidents || 0;
  document.getElementById('stat-today-incidents').textContent = stats.today_incidents || 0;
  document.getElementById('stat-new-alerts').textContent = stats.new_alerts || 0;
  document.getElementById('stat-high-severity').textContent = stats.high_severity_incidents || 0;
  document.getElementById('stat-resolved').textContent = stats.resolved_incidents || 0;
  document.getElementById('stat-active-cameras').textContent = stats.active_cameras || 0;

  const topbarNewBadge = document.getElementById('topbar-new-badge');
  if (topbarNewBadge) {
    topbarNewBadge.textContent = stats.new_alerts || 0;
    topbarNewBadge.style.display = stats.new_alerts > 0 ? 'inline-flex' : 'none';
  }
}

function renderRecentIncidents(incidents) {
  const tbody = document.getElementById('recent-incidents-body');
  if (!tbody) return;

  if (incidents.length === 0) {
    tbody.innerHTML = `
      <tr>
        <td colspan="7" style="text-align: center; color: var(--text-muted); padding: 2rem;">
          No incidents detected. All monitored camera sectors clear.
        </td>
      </tr>
    `;
    return;
  }

  tbody.innerHTML = incidents.map(inc => {
    const thumb = inc.snapshot_path 
      ? `<img src="/${inc.snapshot_path}" class="incident-thumb" alt="Snapshot" />`
      : `<div class="incident-thumb" style="display:flex;align-items:center;justify-content:center;font-size:10px;color:var(--text-muted)">NO IMG</div>`;

    const timeStr = inc.detected_at ? new Date(inc.detected_at).toLocaleTimeString() : 'Just now';
    const confPct = Math.round((inc.confidence || 0) * 100);

    return `
      <tr>
        <td>${thumb}</td>
        <td>
          <a href="/incident-details.html?id=${inc.incident_id}" style="font-weight:600; color:var(--accent-primary);">
            ${inc.incident_id}
          </a>
        </td>
        <td>${inc.location_name}</td>
        <td><span class="badge badge-sev-${(inc.severity || 'medium').toLowerCase()}">${inc.severity}</span></td>
        <td><span class="badge badge-${(inc.status || 'new').toLowerCase().replace('_', '-')}">${inc.status.replace('_', ' ')}</span></td>
        <td>
          <div style="display:flex; align-items:center; gap:6px;">
            <div style="flex:1; height:6px; background:var(--bg-input); border-radius:3px; overflow:hidden; min-width:40px;">
              <div style="width:${confPct}%; height:100%; background:var(--accent-cyan);"></div>
            </div>
            <span style="font-size:11px; font-weight:600;">${confPct}%</span>
          </div>
        </td>
        <td>${timeStr}</td>
      </tr>
    `;
  }).join('');
}

function connectAlertWebSocket() {
  const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
  const wsUrl = `${protocol}//${window.location.host}/ws/alerts`;

  try {
    alertSocket = new WebSocket(wsUrl);

    alertSocket.onopen = () => {
      console.log('✅ Real-Time Emergency WebSocket Connected.');
      const statusEl = document.getElementById('ws-connection-status');
      if (statusEl) {
        statusEl.innerHTML = '<span class="status-dot"></span> LIVE SURVEILLANCE ACTIVE';
      }
    };

    alertSocket.onmessage = (event) => {
      try {
        const message = JSON.parse(event.data);
        if (message.type === 'EMERGENCY_ALERT') {
          handleIncomingEmergencyAlert(message.data);
        } else if (message.type === 'STATUS_UPDATE') {
          loadDashboardData();
        }
      } catch (e) {
        console.error('Error parsing WebSocket payload:', e);
      }
    };

    alertSocket.onclose = () => {
      console.warn('WebSocket disconnected. Retrying in 5 seconds...');
      const statusEl = document.getElementById('ws-connection-status');
      if (statusEl) {
        statusEl.innerHTML = '<span class="status-dot" style="background:#f59e0b"></span> RECONNECTING...';
      }
      setTimeout(connectAlertWebSocket, 5000);
    };

    alertSocket.onerror = (err) => {
      console.error('WebSocket Error:', err);
      alertSocket.close();
    };
  } catch (err) {
    console.error('Could not initialize WebSocket:', err);
  }
}

function handleIncomingEmergencyAlert(incident) {
  console.log('🚨 REAL-TIME EMERGENCY ALERT RECEIVED:', incident);

  // Play audio chime
  EmergencyAudio.playAlertSound();

  // Show Banner Toast
  const banner = document.getElementById('emergency-alert-banner');
  if (banner) {
    document.getElementById('alert-banner-id').textContent = incident.incident_id;
    document.getElementById('alert-banner-loc').textContent = incident.location_name;
    document.getElementById('alert-banner-sev').textContent = incident.severity;
    document.getElementById('alert-banner-conf').textContent = `${Math.round((incident.confidence || 0) * 100)}%`;
    document.getElementById('alert-banner-link').href = `/incident-details.html?id=${incident.incident_id}`;
    banner.style.display = 'flex';
  }

  // Update Map
  if (mapManager) {
    mapManager.addIncidentMarker(incident, true);
  }

  // Refresh Stats & List
  loadDashboardData();
}

function dismissEmergencyBanner() {
  const banner = document.getElementById('emergency-alert-banner');
  if (banner) {
    banner.style.display = 'none';
  }
}

async function triggerQuickTestAlert() {
  try {
    const btn = document.getElementById('btn-test-alert');
    if (btn) btn.disabled = true;

    const res = await API.post('/api/incidents/test-alert', {});
    alert('Simulated Accident Incident Dispatched!\nCheck live alert banner and map marker.');
  } catch (e) {
    alert(`Test dispatch error: ${e.message}`);
  } finally {
    const btn = document.getElementById('btn-test-alert');
    if (btn) btn.disabled = false;
  }
}
