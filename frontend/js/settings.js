/**
 * System Settings & Simulation Configuration Controller
 */

document.addEventListener('DOMContentLoaded', () => {
  // Setup range slider feedback
  const confSlider = document.getElementById('setting-conf');
  const confValue = document.getElementById('setting-conf-val');
  if (confSlider && confValue) {
    confSlider.addEventListener('input', (e) => {
      confValue.textContent = `${Math.round(e.target.value * 100)}%`;
    });
  }
});

async function saveSettings(e) {
  if (e) e.preventDefault();
  alert('Settings updated in application runtime.');
}

async function triggerSimulationTest() {
  const btn = document.getElementById('btn-sim-test');
  if (btn) {
    btn.disabled = true;
    btn.textContent = 'Simulating Accident Event...';
  }

  try {
    const res = await API.post('/api/incidents/test-alert', {});
    alert(`🚨 SUCCESS: Simulated accident incident generated (${res.incident.incident_id})!\nReal-time broadcast dispatched to all connected responder screens.`);
    window.location.href = `/incident-details.html?id=${res.incident.incident_id}`;
  } catch (err) {
    alert(`Simulation failed: ${err.message}`);
  } finally {
    if (btn) {
      btn.disabled = false;
      btn.textContent = '⚡ Trigger Test Accident Incident';
    }
  }
}
