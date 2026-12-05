// API client for the Django backend.
// Set VITE_API_URL in frontend/.env to point elsewhere; defaults to the
// Django dev server on port 8000.
const API_URL = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000';

function getTokens() {
  try {
    return JSON.parse(localStorage.getItem('tokens') || 'null');
  } catch {
    return null;
  }
}

function setTokens(tokens) {
  if (tokens) localStorage.setItem('tokens', JSON.stringify(tokens));
  else localStorage.removeItem('tokens');
}

async function rawRequest(path, { method = 'GET', body, auth = true, isForm = false } = {}) {
  const tokens = getTokens();
  const headers = {};
  if (auth && tokens?.access) headers['Authorization'] = `Bearer ${tokens.access}`;
  if (!isForm) headers['Content-Type'] = 'application/json';

  const res = await fetch(API_URL + path, {
    method,
    headers,
    body: body ? (isForm ? body : JSON.stringify(body)) : undefined,
  });
  return res;
}

async function refreshAccessToken() {
  const tokens = getTokens();
  if (!tokens?.refresh) return false;
  const res = await fetch(API_URL + '/api/auth/token/refresh/', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh: tokens.refresh }),
  });
  if (!res.ok) {
    setTokens(null);
    return false;
  }
  const data = await res.json();
  setTokens({ ...tokens, access: data.access });
  return true;
}

export async function api(path, options = {}) {
  let res = await rawRequest(path, options);
  if (res.status === 401 && getTokens()?.refresh) {
    // Access token expired — try once with a refreshed token.
    if (await refreshAccessToken()) {
      res = await rawRequest(path, options);
    }
  }
  return res;
}

export async function apiJson(path, options = {}) {
  const res = await api(path, options);
  const text = await res.text();
  let data = null;
  try {
    data = text ? JSON.parse(text) : null;
  } catch {
    data = text;
  }
  if (!res.ok) {
    const detail =
      (data && (data.detail || data.non_field_errors?.[0])) ||
      (data && typeof data === 'object'
        ? Object.values(data).flat().join(' ')
        : null) ||
      `Request failed (${res.status})`;
    throw new Error(detail);
  }
  return data;
}

export const auth = {
  async login(username, password) {
    const data = await apiJson('/api/auth/login/', {
      method: 'POST',
      body: { username, password },
      auth: false,
    });
    setTokens({ access: data.access, refresh: data.refresh });
    return data;
  },

  async registerCaretaker(payload) {
    return apiJson('/api/auth/register/caretaker/', {
      method: 'POST',
      body: payload,
      auth: false,
    });
  },

  async me() {
    return apiJson('/api/auth/me/');
  },

  logout() {
    setTokens(null);
  },

  isLoggedIn() {
    return Boolean(getTokens()?.access);
  },
};

export const patients = {
  list: () => apiJson('/api/patients/'),
  get: (id) => apiJson(`/api/patients/${id}/`),
  create: (payload) =>
    apiJson('/api/patients/', { method: 'POST', body: payload }),
  link: (patientId) =>
    apiJson('/api/patients/link/', { method: 'POST', body: { patient: patientId } }),
};

export const knownPeople = {
  list: () => apiJson('/api/known-people/'),
  create: (formData) =>
    apiJson('/api/known-people/', { method: 'POST', body: formData, isForm: true }),
  remove: (id) => apiJson(`/api/known-people/${id}/`, { method: 'DELETE' }),
};

export const memories = {
  list: () => apiJson('/api/memories/'),
  create: (payload) =>
    apiJson('/api/memories/', { method: 'POST', body: payload }),
  remove: (id) => apiJson(`/api/memories/${id}/`, { method: 'DELETE' }),
};

export { API_URL };
