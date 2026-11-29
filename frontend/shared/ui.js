import { api, setCsrfToken } from './api.js';
import { initTheme, mountThemeToggle, pushToast } from './lucian.js';

initTheme();

export function escapeHtml(value) {
  return String(value ?? '')
    .replaceAll('&', '&amp;')
    .replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;')
    .replaceAll('"', '&quot;')
    .replaceAll("'", '&#39;');
}

export function formatVnd(amount) {
  const num = Number(amount || 0);
  return `${new Intl.NumberFormat('vi-VN').format(num)} đ`;
}

export function formatDateTime(iso) {
  if (!iso) return '—';
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return String(iso);
  return d.toLocaleString('vi-VN', {
    hour: '2-digit',
    minute: '2-digit',
    day: '2-digit',
    month: '2-digit',
    year: 'numeric',
  });
}

export function roleLabel(role) {
  return (
    {
      admin: 'Quản trị',
      manager: 'Quản lý',
      cashier: 'Thu ngân',
      waiter: 'Phục vụ',
      barista: 'Pha chế',
    }[role] || role
  );
}

const LEVEL_LABELS = {
  none: 'Không',
  less: 'Ít',
  normal: 'Bình thường',
  more: 'Nhiều',
};

const ORDER_ITEM_LABELS = {
  waiting: 'Chờ pha',
  preparing: 'Đang pha',
  done: 'Đã pha xong',
  served: 'Đã mang ra',
  cancelled: 'Đã hủy',
  replaced: 'Đã đổi món',
};

export function orderItemStatusLabel(status) {
  return ORDER_ITEM_LABELS[status] ?? status;
}

export function customizationText(item) {
  const parts = [];
  if (item.sweetness) parts.push(`Ngọt: ${LEVEL_LABELS[item.sweetness] || item.sweetness}`);
  if (item.bitterness) parts.push(`Đắng: ${LEVEL_LABELS[item.bitterness] || item.bitterness}`);
  if (item.ice) parts.push(`Đá: ${LEVEL_LABELS[item.ice] || item.ice}`);
  if (item.note) parts.push(`Ghi chú: ${item.note}`);
  return parts.join(' · ');
}

const COFFEE_SVG = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M17 8h1a4 4 0 1 1 0 8h-1"/><path d="M3 8h14v9a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4Z"/><line x1="6" y1="2" x2="6" y2="4"/><line x1="10" y1="2" x2="10" y2="4"/><line x1="14" y1="2" x2="14" y2="4"/></svg>';

export function renderTopbar(container, user, { title = 'SmartCoffee', shiftBadge = '' } = {}) {
  container.innerHTML = `
    <header class="topbar">
      <div class="topbar-brand">
        <span class="brand-mark">${COFFEE_SVG}<span>SmartCoffee</span></span>
        <span class="badge badge-muted">${escapeHtml(title)}</span>
        ${shiftBadge}
      </div>
      <div class="topbar-meta">
        <span class="badge">${escapeHtml(user.full_name)} (${escapeHtml(user.staff_code)}) · ${escapeHtml(roleLabel(user.role))}</span>
        <span id="themeToggleHost"></span>
        <button type="button" class="btn-sm" id="btnLogout">Đăng xuất</button>
      </div>
    </header>
  `;

  mountThemeToggle(container.querySelector('#themeToggleHost'));

  container.querySelector('#btnLogout').addEventListener('click', async () => {
    try {
      await api.post('/auth/logout');
    } catch {
      // Bỏ qua lỗi và quay về đăng nhập
    } finally {
      setCsrfToken(null);
      location.replace('../login/');
    }
  });
}

export function renderState(container, { type = 'loading', message = '', actionLabel = '', onAction = null } = {}) {
  const cls = type === 'error' ? 'state-box error' : 'state-box';
  const icons = {
    loading: '<svg class="spin" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><circle cx="12" cy="12" r="9" opacity="0.25"/><path d="M21 12a9 9 0 0 0-9-9"/></svg>',
    empty: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="4" width="18" height="16" rx="3"/><path d="M3 14h6l2 2h2l2-2h6"/></svg>',
    error: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>',
  };
  const defaultMsg =
    type === 'loading'
      ? 'Đang tải dữ liệu...'
      : type === 'error'
        ? 'Không thể tải dữ liệu.'
        : 'Chưa có dữ liệu.';
  container.innerHTML = `
    <div class="${cls}" role="${type === 'error' ? 'alert' : 'status'}">
      ${icons[type] || icons.empty}
      <p style="margin: 0;">${escapeHtml(message || defaultMsg)}</p>
      ${actionLabel ? `<button type="button" class="btn-sm" id="stateActionBtn">${escapeHtml(actionLabel)}</button>` : ''}
    </div>
  `;
  if (actionLabel && typeof onAction === 'function') {
    container.querySelector('#stateActionBtn').addEventListener('click', onAction);
  }
}

export function showToast(message, type = 'info') {
  const kind = type === 'error' ? 'err' : 'ok';
  pushToast({ title: message, kind });
}

let activeModalCleanup = null;

export function openModal({ title, bodyHtml, onMount }) {
  closeModal();
  const previousFocus = document.activeElement instanceof HTMLElement ? document.activeElement : null;

  const backdrop = document.createElement('div');
  backdrop.id = 'modal-backdrop';
  backdrop.className = 'modal-backdrop';
  backdrop.innerHTML = `
    <div class="modal-panel" role="dialog" aria-modal="true" aria-labelledby="modalTitle" tabindex="-1">
      <div class="row-between" style="margin-bottom: 12px;">
        <h3 id="modalTitle" style="margin: 0;">${escapeHtml(title)}</h3>
        <button type="button" class="btn-sm" id="modalCloseBtn" aria-label="Đóng hộp thoại">Đóng</button>
      </div>
      <div id="modalBody">${bodyHtml}</div>
    </div>
  `;
  document.body.appendChild(backdrop);

  const panel = backdrop.querySelector('.modal-panel');
  const focusableSelector = 'button:not(:disabled), [href], input:not(:disabled), select:not(:disabled), textarea:not(:disabled), [tabindex]:not([tabindex="-1"])';

  function onKeyDown(e) {
    if (e.key === 'Escape') {
      e.preventDefault();
      closeModal();
      return;
    }
    if (e.key === 'Tab') {
      const items = Array.from(panel.querySelectorAll(focusableSelector)).filter(
        (el) => el.offsetParent !== null
      );
      if (items.length === 0) {
        e.preventDefault();
        return;
      }
      const first = items[0];
      const last = items[items.length - 1];
      if (e.shiftKey && (document.activeElement === first || document.activeElement === panel)) {
        e.preventDefault();
        last.focus();
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault();
        first.focus();
      }
    }
  }

  document.addEventListener('keydown', onKeyDown);
  activeModalCleanup = () => {
    document.removeEventListener('keydown', onKeyDown);
    if (previousFocus && previousFocus.isConnected) {
      previousFocus.focus();
    }
  };

  backdrop.querySelector('#modalCloseBtn').addEventListener('click', closeModal);
  backdrop.addEventListener('click', (e) => {
    if (e.target === backdrop) closeModal();
  });

  if (typeof onMount === 'function') {
    onMount(backdrop.querySelector('#modalBody'), closeModal);
  }

  const firstInput = panel.querySelector('input:not(:disabled), select:not(:disabled), button.btn-primary:not(:disabled)');
  if (firstInput) firstInput.focus();
  else panel.focus();
}

export function closeModal() {
  const existing = document.querySelector('#modal-backdrop');
  if (existing) existing.remove();
  if (typeof activeModalCleanup === 'function') {
    const cleanup = activeModalCleanup;
    activeModalCleanup = null;
    cleanup();
  }
}
