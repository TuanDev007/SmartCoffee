// Lucian UX/UI Prompt #403 · MIT License (c) 2026 Seokwoooo · https://lucianlabs.dev/uxui-prompt/#403
// Lucian UX/UI Prompt #447 · MIT License (c) 2026 Seokwoooo · https://lucianlabs.dev/uxui-prompt/#447

import { api, roleHomePath, setCsrfToken } from '../shared/api.js';
import { initTheme, mountThemeToggle } from '../shared/lucian.js';
import { escapeHtml } from '../shared/ui.js';

initTheme();
mountThemeToggle(document.querySelector('#loginThemeHost'));

const form = document.querySelector('#loginForm');
const fields = [document.querySelector('#fieldUser'), document.querySelector('#fieldPass')];
const usernameInput = document.querySelector('#username');
const passwordInput = document.querySelector('#password');
const inputs = [usernameInput, passwordInput];
const eyeBtn = document.querySelector('#togglePwBtn');
const submitBtn = document.querySelector('#submitBtn');
const formError = document.querySelector('#formError');
const liveEl = document.querySelector('#loginLive');
const statusBox = document.querySelector('#loginStatus');
const reducedMotion = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

function syncFloatingLabels() {
  fields.forEach((f, idx) => {
    f.classList.toggle('is-up', f.classList.contains('is-f') || Boolean(inputs[idx].value));
  });
}

function clearFieldError(idx) {
  fields[idx].classList.remove('is-err', 'is-shake');
  inputs[idx].removeAttribute('aria-invalid');
  inputs[idx].removeAttribute('aria-describedby');
  if (!fields.some((f) => f.classList.contains('is-err'))) {
    formError.classList.remove('is-on');
    formError.textContent = '';
  }
}

function showFieldError(idx, message) {
  const f = fields[idx];
  const inp = inputs[idx];
  f.classList.remove('is-shake');
  void f.offsetWidth;
  f.classList.add('is-err', 'is-shake');
  inp.setAttribute('aria-invalid', 'true');
  inp.setAttribute('aria-describedby', formError.id);
  formError.textContent = message;
  formError.classList.add('is-on');
}

inputs.forEach((inp, idx) => {
  inp.addEventListener('focus', () => {
    fields[idx].classList.add('is-f');
    syncFloatingLabels();
  });
  inp.addEventListener('blur', () => {
    fields[idx].classList.remove('is-f');
    syncFloatingLabels();
  });
  inp.addEventListener('input', () => {
    clearFieldError(idx);
    syncFloatingLabels();
  });
});

eyeBtn.addEventListener('click', () => {
  const show = eyeBtn.getAttribute('aria-pressed') !== 'true';
  eyeBtn.setAttribute('aria-pressed', String(show));
  eyeBtn.setAttribute('aria-label', show ? 'Ẩn mật khẩu' : 'Hiện mật khẩu');
  passwordInput.type = show ? 'text' : 'password';
});

document.querySelector('#quickUsers').addEventListener('click', (e) => {
  const btn = e.target.closest('button[data-user]');
  if (!btn) return;
  usernameInput.value = btn.dataset.user;
  clearFieldError(0);
  syncFloatingLabels();
  passwordInput.focus();
});

async function checkSession() {
  statusBox.innerHTML = '<div class="muted">Đang kiểm tra phiên đăng nhập...</div>';
  try {
    const data = await api.get('/auth/me', { skipAuthRedirect: true });
    if (data?.user) {
      setCsrfToken(data.csrf_token);
      location.replace(roleHomePath(data.user.role));
      return;
    }
  } catch (err) {
    if (err.status !== 401) {
      statusBox.innerHTML = `<div class="notice-danger">${escapeHtml(err.message)}</div>`;
      return;
    }
  }
  statusBox.innerHTML = '';
}

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  if (submitBtn.classList.contains('is-busy') || submitBtn.classList.contains('is-ok')) return;

  clearFieldError(0);
  clearFieldError(1);

  const username = usernameInput.value.trim();
  const password = passwordInput.value;

  if (!username) {
    showFieldError(0, 'Vui lòng nhập tên đăng nhập.');
    usernameInput.focus({ preventScroll: true });
    return;
  }
  if (!password) {
    showFieldError(1, 'Vui lòng nhập mật khẩu.');
    passwordInput.focus({ preventScroll: true });
    return;
  }

  fields.forEach((f) => f.classList.remove('is-f'));
  syncFloatingLabels();
  submitBtn.classList.add('is-busy');
  submitBtn.setAttribute('aria-busy', 'true');
  liveEl.textContent = 'Đang kiểm tra tài khoản';

  try {
    const data = await api.post(
      '/auth/login',
      { username, password },
      { skipAuthRedirect: true }
    );
    setCsrfToken(data.csrf_token);
    submitBtn.classList.remove('is-busy');
    submitBtn.removeAttribute('aria-busy');
    submitBtn.classList.add('is-ok');
    liveEl.textContent = 'Đăng nhập thành công';
    setTimeout(() => {
      location.replace(roleHomePath(data.user.role));
    }, reducedMotion ? 0 : 380);
  } catch (err) {
    submitBtn.classList.remove('is-busy');
    submitBtn.removeAttribute('aria-busy');

    const msg = err.fields && Object.keys(err.fields).length > 0
      ? Object.values(err.fields).join(' ')
      : (err.message || 'Đăng nhập thất bại.');

    if (err.fields?.username) {
      showFieldError(0, msg);
      usernameInput.focus({ preventScroll: true });
    } else {
      showFieldError(1, msg);
      passwordInput.focus({ preventScroll: true });
    }
    liveEl.textContent = msg;
  }
});

syncFloatingLabels();
checkSession();
