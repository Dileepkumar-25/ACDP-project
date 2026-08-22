/**
 * Incidents Log & Records Management Controller
 */

let currentStatusFilter = 'ALL';
let currentSeverityFilter = 'ALL';
let currentSearchQuery = '';
let currentOffset = 0;
const pageLimit = 15;

document.addEventListener('DOMContentLoaded', () => {
  loadIncidentsTable();

  // Search input with debounce
  const searchInput = document.getElementById('search-input');
  if (searchInput) {
    let timeout = null;
    searchInput.addEventListener('input', (e) => {
      clearTimeout(timeout);
      timeout = setTimeout(() => {
        currentSearchQuery = e.target.value.trim();
        currentOffset = 0;
        loadIncidentsTable();
      }, 300);
    });
  }

  // Filter change handlers
  document.getElementById('status-filter')?.addEventListener('change', (e) => {
    currentStatusFilter = e.target.value;
    currentOffset = 0;
    loadIncidentsTable();
  });

  document.getElementById('severity-filter')?.addEventListener('change', (e) => {
    currentSeverityFilter = e.target.value;
    currentOffset = 0;
    loadIncidentsTable();
  });
});

async function loadIncidentsTable() {
  const tbody = document.getElementById('incidents-table-body');
  if (!tbody) return;

  tbody.innerHTML = `
    <tr>
      <td colspan="8" style="text-align: center; padding: 2rem; color: var(--text-muted);">
        Loading incident records...
      </td>
    </tr>
  `;

  try {
    let url = `/api/incidents?limit=${pageLimit}&offset=${currentOffset}`;
    if (currentStatusFilter !== 'ALL') url += `&status=${currentStatusFilter}`;
    if (currentSeverityFilter !== 'ALL') url += `&severity=${currentSeverityFilter}`;
    if (currentSearchQuery) url += `&search=${encodeURIComponent(currentSearchQuery)}`;

    const data = await API.get(url);
    const incidents = data.incidents || [];
    const total = data.total || 0;

    renderTableRows(incidents);
    updatePagination(total);
  } catch (err) {
    tbody.innerHTML = `
      <tr>
        <td colspan="8" style="text-align: center; padding: 2rem; color: var(--accent-danger);">
          Failed to load incidents: ${err.message}
        </td>
      </tr>
    `;
  }
}

function renderTableRows(incidents) {
  const tbody = document.getElementById('incidents-table-body');
  if (incidents.length === 0) {
    tbody.innerHTML = `
      <tr>
        <td colspan="8" style="text-align: center; padding: 2.5rem; color: var(--text-muted);">
          No matching incident records found.
        </td>
      </tr>
    `;
    return;
  }

  const user = API.getUser() || {};
  const isAdmin = user.role === 'admin';

  tbody.innerHTML = incidents.map(inc => {
    const thumb = inc.snapshot_path 
      ? `<img src="/${inc.snapshot_path}" class="incident-thumb" alt="Snapshot" />`
      : `<div class="incident-thumb" style="display:flex;align-items:center;justify-content:center;font-size:10px;color:var(--text-muted)">NO IMG</div>`;

    const timeStr = inc.detected_at ? new Date(inc.detected_at).toLocaleString() : '-';
    const confPct = Math.round((inc.confidence || 0) * 100);

    const deleteBtn = isAdmin ? `
      <button class="btn btn-outline btn-sm" onclick="deleteIncident('${inc.incident_id}')" style="color:var(--accent-danger);" title="Delete Record">
        🗑️
      </button>
    ` : '';

    return `
      <tr>
        <td>${thumb}</td>
        <td>
          <a href="/incident-details.html?id=${inc.incident_id}" style="font-weight:700; color:var(--accent-primary);">
            ${inc.incident_id}
          </a>
        </td>
        <td>
          <div style="font-weight:500;">${inc.location_name}</div>
          <div style="font-size:11px; color:var(--text-muted);">Cam: ${inc.camera_id}</div>
        </td>
        <td><span class="badge badge-sev-${(inc.severity || 'medium').toLowerCase()}">${inc.severity}</span></td>
        <td><span class="badge badge-${(inc.status || 'new').toLowerCase().replace('_', '-')}">${inc.status.replace('_', ' ')}</span></td>
        <td>
          <div style="display:flex; align-items:center; gap:6px;">
            <div style="flex:1; height:6px; background:var(--bg-input); border-radius:3px; overflow:hidden; min-width:35px;">
              <div style="width:${confPct}%; height:100%; background:var(--accent-cyan);"></div>
            </div>
            <span style="font-size:11px; font-weight:600;">${confPct}%</span>
          </div>
        </td>
        <td style="font-size:12px; color:var(--text-secondary);">${timeStr}</td>
        <td>
          <div style="display:flex; gap:6px;">
            <a href="/incident-details.html?id=${inc.incident_id}" class="btn btn-outline btn-sm">
              Details
            </a>
            ${deleteBtn}
          </div>
        </td>
      </tr>
    `;
  }).join('');
}

function updatePagination(total) {
  const infoEl = document.getElementById('pagination-info');
  const prevBtn = document.getElementById('btn-prev-page');
  const nextBtn = document.getElementById('btn-next-page');

  const start = total === 0 ? 0 : currentOffset + 1;
  const end = Math.min(currentOffset + pageLimit, total);

  if (infoEl) infoEl.textContent = `Showing ${start} - ${end} of ${total} incidents`;
  if (prevBtn) prevBtn.disabled = currentOffset <= 0;
  if (nextBtn) nextBtn.disabled = end >= total;
}

function prevPage() {
  if (currentOffset >= pageLimit) {
    currentOffset -= pageLimit;
    loadIncidentsTable();
  }
}

function nextPage() {
  currentOffset += pageLimit;
  loadIncidentsTable();
}

function exportCSV() {
  let url = `/api/incidents/export/csv?`;
  if (currentStatusFilter !== 'ALL') url += `status=${currentStatusFilter}&`;
  if (currentSeverityFilter !== 'ALL') url += `severity=${currentSeverityFilter}`;
  window.open(url, '_blank');
}

async function deleteIncident(incidentId) {
  if (!confirm(`Are you sure you want to delete incident record ${incidentId}?`)) return;

  try {
    await API.delete(`/api/incidents/${incidentId}`);
    loadIncidentsTable();
  } catch (err) {
    alert(`Failed to delete incident: ${err.message}`);
  }
}
