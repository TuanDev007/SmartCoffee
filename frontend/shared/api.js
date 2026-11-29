const API_BASE = location.pathname.toLowerCase().includes('/smartcoffee/')
  ? '/SmartCoffee/backend/public/api'
  : '/api';

let csrfToken = null;

export class ApiError extends Error {
  constructor(status, error = {}) {
    super(error.message || 'Có lỗi xảy ra.');
    this.name = 'ApiError';
    this.status = status;
    this.code = error.code || 'UNKNOWN_ERROR';
    this.fields = error.fields || {};
    this.extra = error;
  }
}

export function setCsrfToken(token) {
  csrfToken = token || null;
}

export function roleHomePath(role) {
  switch (role) {
    case 'waiter':
      return '../phuc-vu/';
    case 'cashier':
      return '../thu-ngan/';
    case 'barista':
      return '../pha-che/';
    case 'manager':
    case 'admin':
      return '../quan-ly/';
    default:
      return '../login/';
  }
}

export function generateRequestId() {
  if (globalThis.crypto && typeof globalThis.crypto.randomUUID === 'function') {
    return globalThis.crypto.randomUUID();
  }
  const bytes = new Uint8Array(16);
  globalThis.crypto.getRandomValues(bytes);
  bytes[6] = (bytes[6] & 0x0f) | 0x40;
  bytes[8] = (bytes[8] & 0x3f) | 0x80;
  const hex = Array.from(bytes, (b) => b.toString(16).padStart(2, '0')).join('');
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
}

async function request(method, path, body, options = {}) {
  const headers = {};
  if (body !== undefined) {
    headers['Content-Type'] = 'application/json; charset=utf-8';
  }
  if (['POST', 'PATCH', 'DELETE'].includes(method) && csrfToken) {
    headers['X-CSRF-Token'] = csrfToken;
  }

  let response;
  try {
    response = await fetch(`${API_BASE}${path}`, {
      method,
      credentials: 'include',
      headers,
      body: body !== undefined ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError(0, { code: 'NETWORK_ERROR', message: 'Không thể kết nối tới máy chủ API.' });
  }

  let json = null;
  try {
    json = await response.json();
  } catch {
    json = null;
  }

  if (!response.ok) {
    const err = json?.error || { code: 'HTTP_ERROR', message: `Lỗi HTTP ${response.status}` };
    if (response.status === 401 && err.code === 'AUTH_REQUIRED' && !options.skipAuthRedirect) {
      location.replace('../login/');
    }
    throw new ApiError(response.status, err);
  }

  return json?.data ?? null;
}

export const api = {
  get: (path, options) => request('GET', path, undefined, options),
  post: (path, body, options) => request('POST', path, body, options),
  patch: (path, body, options) => request('PATCH', path, body, options),
  del: (path, body, options) => request('DELETE', path, body, options),
};

export async function requireAuth(allowedRoles = null) {
  try {
    const data = await api.get('/auth/me', { skipAuthRedirect: true });
    setCsrfToken(data.csrf_token);
    const user = data.user;
    if (Array.isArray(allowedRoles) && !allowedRoles.includes(user.role)) {
      location.replace(roleHomePath(user.role));
      return null;
    }
    return user;
  } catch (err) {
    if (err.status === 401) {
      location.replace('../login/');
      return null;
    }
    throw err;
  }
}
