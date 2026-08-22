/**
 * Leaflet & OpenStreetMap Incident Visualization Manager
 */

class IncidentMapManager {
  constructor(containerId = 'incident-map', center = [17.6868, 83.2185], zoom = 12) {
    this.containerId = containerId;
    this.defaultCenter = center;
    this.defaultZoom = zoom;
    this.map = null;
    this.markers = new Map();
    this.init();
  }

  init() {
    const container = document.getElementById(this.containerId);
    if (!container) return;

    // Check if Leaflet is loaded
    if (typeof L === 'undefined') {
      console.warn('Leaflet JS is not loaded yet.');
      return;
    }

    // Initialize map
    this.map = L.map(this.containerId, {
      zoomControl: true,
      attributionControl: false
    }).setView(this.defaultCenter, this.defaultZoom);

    // Dark Map Tiles (CartoDB Dark Matter / OSM)
    L.tileLayer('https://{s}.basemaps.cartocdn.com/rastertiles/voyager/{z}/{x}/{y}{r}.png', {
      maxZoom: 19,
      subdomains: 'abcd'
    }).addTo(this.map);
  }

  getSeverityColor(severity, status) {
    if (status === 'RESOLVED') return '#10b981'; // Green
    if (status === 'FALSE_ALERT') return '#64748b'; // Gray
    switch (severity?.toUpperCase()) {
      case 'CRITICAL': return '#dc2626'; // Deep Red
      case 'HIGH': return '#ef4444';     // Red
      case 'MEDIUM': return '#f59e0b';   // Amber
      case 'LOW': return '#10b981';      // Green
      default: return '#3b82f6';
    }
  }

  createCustomIcon(severity, status, isLatest = false) {
    const color = this.getSeverityColor(severity, status);
    const pulseHtml = isLatest ? `<div style="position:absolute; width:44px; height:44px; border-radius:50%; border:2px solid ${color}; top:-12px; left:-12px; animation: pulse-danger 1.5s infinite;"></div>` : '';

    const html = `
      <div style="position: relative; width: 24px; height: 24px;">
        ${pulseHtml}
        <div style="
          width: 22px;
          height: 22px;
          border-radius: 50%;
          background: ${color};
          border: 3px solid #ffffff;
          box-shadow: 0 2px 8px rgba(0,0,0,0.6);
          display: flex;
          align-items: center;
          justify-content: center;
        ">
          <div style="width: 6px; height: 6px; border-radius: 50%; background: #ffffff;"></div>
        </div>
      </div>
    `;

    return L.divIcon({
      className: 'custom-map-marker',
      html: html,
      iconSize: [24, 24],
      iconAnchor: [12, 12],
      popupAnchor: [0, -14]
    });
  }

  addIncidentMarker(incident, panTo = false) {
    if (!this.map || !incident.latitude || !incident.longitude) return;

    // Remove existing if present
    if (this.markers.has(incident.incident_id)) {
      this.map.removeLayer(this.markers.get(incident.incident_id));
    }

    const icon = this.createCustomIcon(incident.severity, incident.status, panTo);
    const marker = L.marker([incident.latitude, incident.longitude], { icon: icon }).addTo(this.map);

    const snapshotSrc = incident.snapshot_path ? `/${incident.snapshot_path}` : '';
    const imgHtml = snapshotSrc ? `<img src="${snapshotSrc}" style="width:100%; height:110px; object-fit:cover; border-radius:6px; margin:8px 0;" />` : '';

    const popupContent = `
      <div style="font-family: system-ui, sans-serif; min-width: 220px; color: #0f172a; padding: 2px;">
        <div style="display:flex; justify-content:space-between; align-items:center; margin-bottom:4px;">
          <strong style="font-size:13px; color:#1e293b;">${incident.incident_id}</strong>
          <span style="font-size:10px; font-weight:700; padding:2px 6px; border-radius:10px; background:${this.getSeverityColor(incident.severity, incident.status)}; color:#fff;">
            ${incident.severity}
          </span>
        </div>
        <p style="font-size:11px; color:#475569; margin:2px 0;">📍 ${incident.location_name}</p>
        <p style="font-size:11px; color:#64748b; margin:2px 0;">⏰ ${incident.detected_at ? new Date(incident.detected_at).toLocaleTimeString() : 'Just now'}</p>
        <p style="font-size:11px; color:#0284c7; margin:2px 0;">🎯 AI Confidence: ${Math.round((incident.confidence || 0) * 100)}%</p>
        ${imgHtml}
        <a href="/incident-details.html?id=${incident.incident_id}" style="display:block; text-align:center; padding:6px; background:#0f172a; color:#ffffff; border-radius:6px; font-size:11px; font-weight:600; text-decoration:none; margin-top:6px;">
          View Incident Details &rarr;
        </a>
      </div>
    `;

    marker.bindPopup(popupContent);
    this.markers.set(incident.incident_id, marker);

    if (panTo) {
      this.map.flyTo([incident.latitude, incident.longitude], 14, { duration: 1.2 });
      marker.openPopup();
    }
  }

  loadIncidents(incidents = []) {
    if (!this.map) return;
    this.clearMarkers();
    const bounds = [];

    incidents.forEach(inc => {
      if (inc.latitude && inc.longitude) {
        this.addIncidentMarker(inc);
        bounds.push([inc.latitude, inc.longitude]);
      }
    });

    if (bounds.length > 0) {
      this.map.fitBounds(bounds, { padding: [40, 40], maxZoom: 14 });
    }
  }

  clearMarkers() {
    this.markers.forEach(marker => this.map.removeLayer(marker));
    this.markers.clear();
  }
}
