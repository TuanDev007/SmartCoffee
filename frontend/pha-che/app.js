import { api, requireAuth } from '../shared/api.js';
import { customizationText, escapeHtml, formatDateTime, orderItemStatusLabel, renderState, renderTopbar, showToast } from '../shared/ui.js';

const topbar = document.querySelector('#topbar');
const app = document.querySelector('#app');
let loading = false;
let lastQueue = null;

function renderQueue(items) {
  app.innerHTML = `
    <section class="card stack">
      <div class="row-between">
        <h2 class="card-title">Hàng chờ pha chế</h2>
        <button type="button" id="refreshQueue">Làm mới</button>
      </div>
      ${items.length === 0
        ? '<div class="state-box">Chưa có món cần pha.</div>'
        : `<div class="product-grid">${items.map((item) => {
            const preparing = item.status === 'preparing';
            return `<article class="card stack">
              <div class="row-between">
                <strong>${escapeHtml(item.product_name)} × ${item.quantity}</strong>
                <span class="badge ${preparing ? 'badge-warn' : 'badge-ok'}">${escapeHtml(orderItemStatusLabel(item.status))}</span>
              </div>
              <div>${escapeHtml(item.order_code)} · ${item.table ? 'Bàn ' + escapeHtml(item.table.code) : 'Mang đi'}</div>
              <div class="muted">${escapeHtml(formatDateTime(item.created_at))}</div>
              <div>${escapeHtml(customizationText(item))}</div>
              <button type="button" class="btn-primary" data-id="${item.id}" data-status="${preparing ? 'done' : 'preparing'}">
                ${preparing ? 'Xong món' : 'Bắt đầu pha'}
              </button>
            </article>`;
          }).join('')}</div>`}
    </section>`;
  app.querySelector('#refreshQueue').addEventListener('click', () => loadQueue());
  app.querySelectorAll('button[data-id]').forEach((button) => {
    button.addEventListener('click', async () => {
      if (loading) return;
      loading = true;
      button.disabled = true;
      try {
        await api.patch(`/order-items/${button.dataset.id}/status`, { status: button.dataset.status });
      } catch (error) {
        showToast(error.message, 'error');
      } finally {
        loading = false;
        await loadQueue();
      }
    });
  });
}

async function loadQueue(showLoading = true) {
  if (loading) return;
  loading = true;
  if (showLoading) renderState(app, { type: 'loading', message: 'Đang tải hàng chờ...' });
  try {
    const items = await api.get('/barista/queue');
    const snapshot = JSON.stringify(items);
    if (showLoading || lastQueue !== snapshot) {
      renderQueue(items);
      lastQueue = snapshot;
    }
  } catch (error) {
    lastQueue = null;
    renderState(app, { type: 'error', message: error.message, actionLabel: 'Thử lại', onAction: loadQueue });
  } finally {
    loading = false;
  }
}

const user = await requireAuth(['barista']);
if (user) {
  renderTopbar(topbar, user, { title: 'Quầy pha chế' });
  await loadQueue();
  window.setInterval(() => {
    if (!document.hidden) loadQueue(false);
  }, 10000);
}
