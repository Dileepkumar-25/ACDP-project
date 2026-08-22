/**
 * ACDP API & Authentication Client Library
 */

const API = {
  baseUrl: window.location.origin,

  getToken() {
    return localStorage.getItem('acdp_token');
  },

  setToken(token) {
    localStorage.setItem('acdp_token', token);
  },

  getUser() {
    try {
      return JSON.parse(localStorage.getItem('acdp_user')) || null;
    } catch {
      return null;
    }
  },

  setUser(user) {
    localStorage.setItem('acdp_user', JSON.stringify(user));
  },

  logout() {
    localStorage.removeItem('acdp_token');
    localStorage.removeItem('acdp_user');
    window.location.href = '/login.html';
  },

  isAuthenticated() {
    return !!this.getToken();
  },

  async request(endpoint, options = {}) {
    const url = `${this.baseUrl}${endpoint}`;
    const headers = {
      'Accept': 'application/json',
      ...options.headers
    };

    const token = this.getToken();
    if (token) {
      headers['Authorization'] = `Bearer ${token}`;
    }

    if (!(options.body instanceof FormData) && !headers['Content-Type'] && options.body) {
      headers['Content-Type'] = 'application/json';
    }

    try {
      const response = await fetch(url, {
        ...options,
        headers
      });

      if (response.status === 401) {
        console.warn('Session expired or unauthorized. Redirecting to login...');
        this.logout();
        throw new Error('Unauthorized');
      }

      if (response.status === 204) {
        return null;
      }

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.detail || data.message || 'API Request Failed');
      }
      return data;
    } catch (error) {
      console.error(`API Error on ${endpoint}:`, error);
      throw error;
    }
  },

  get(endpoint) {
    return this.request(endpoint, { method: 'GET' });
  },

  post(endpoint, body) {
    const isFormData = body instanceof FormData;
    return this.request(endpoint, {
      method: 'POST',
      body: isFormData ? body : JSON.stringify(body)
    });
  },

  put(endpoint, body) {
    return this.request(endpoint, {
      method: 'PUT',
      body: JSON.stringify(body)
    });
  },

  delete(endpoint) {
    return this.request(endpoint, { method: 'DELETE' });
  },

  // Auth Methods
  async login(username, password) {
    const formData = new URLSearchParams();
    formData.append('username', username);
    formData.append('password', password);

    const res = await fetch(`${this.baseUrl}/api/auth/login`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
        'Accept': 'application/json'
      },
      body: formData
    });

    const data = await res.json();
    if (!res.ok) {
      throw new Error(data.detail || 'Login failed');
    }

    this.setToken(data.access_token);
    this.setUser(data.user);
    return data;
  },

  // UI Helper: Update Header / Sidebar Profile
  updateUserUI() {
    const user = this.getUser();
    if (!user) return;

    const nameElements = document.querySelectorAll('.js-user-name');
    nameElements.forEach(el => el.textContent = user.full_name || user.username);

    const roleElements = document.querySelectorAll('.js-user-role');
    roleElements.forEach(el => el.textContent = user.role.toUpperCase());

    const avatarElements = document.querySelectorAll('.js-user-avatar');
    avatarElements.forEach(el => el.textContent = (user.username || 'U').charAt(0).toUpperCase());
  }
};

/**
 * Emergency Alarm Synthesizer (Web Audio API)
 * Plays alert sound on high-priority verified accidents without external audio dependencies.
 */
class EmergencyAudio {
  static playAlertSound() {
    try {
      const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
      const osc1 = audioCtx.createOscillator();
      const osc2 = audioCtx.createOscillator();
      const gain = audioCtx.createGain();

      osc1.type = 'sawtooth';
      osc1.frequency.setValueAtTime(880, audioCtx.currentTime); // A5
      osc1.frequency.exponentialRampToValueAtTime(440, audioCtx.currentTime + 0.35); // A4

      osc2.type = 'sine';
      osc2.frequency.setValueAtTime(660, audioCtx.currentTime);
      osc2.frequency.exponentialRampToValueAtTime(330, audioCtx.currentTime + 0.35);

      gain.gain.setValueAtTime(0.3, audioCtx.currentTime);
      gain.gain.exponentialRampToValueAtTime(0.01, audioCtx.currentTime + 0.35);

      osc1.connect(gain);
      osc2.connect(gain);
      gain.connect(audioCtx.destination);

      osc1.start();
      osc2.start();
      osc1.stop(audioCtx.currentTime + 0.4);
      osc2.stop(audioCtx.currentTime + 0.4);
    } catch (e) {
      console.warn('AudioContext autoplay policy prevented tone:', e);
    }
  }
}

// Global Auth Guard for Protected Pages
document.addEventListener('DOMContentLoaded', () => {
  const isLoginPage = window.location.pathname.includes('login') || window.location.pathname.endsWith('/');
  if (!isLoginPage && !API.isAuthenticated()) {
    // Only redirect if on protected page
    if (!window.location.pathname.includes('index.html')) {
      window.location.href = '/login.html';
    }
  } else {
    API.updateUserUI();
  }
});
