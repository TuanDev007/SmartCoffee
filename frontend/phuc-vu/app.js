import { api, requireAuth } from '../shared/api.js';
import { openInvoice } from '../shared/invoice.js';
import { mountSlidingTabs } from '../shared/lucian.js';
import { mountPosOrder } from '../shared/pos.js';
import {
  customizationText,
  escapeHtml,
  formatDateTime,
  openModal,
  orderItemStatusLabel,
  renderState,
  renderTopbar,
  showToast,
} from '../shared/ui.js';

const topbarEl = document.querySelector('#topbar');
const appEl = document.querySelector('#app');

let currentUser = null;
let currentShift = null;
let areas = [];
let activeAreaId = 'all';
let selectedTable = null;

const pickupPanel = document.querySelector('#pickupPanel');
const pickupItems = document.querySelector('#pickupItems');
let pickupSnapshot = '';
let pickupIds = new Set();
let updatingPickup = false;
let seatingIds = new Set();
let counterOrders = [];

function counterNote(table) {
  if (!table.session) return '';
  const orders = counterOrders.filter(order => order.tableId === table.id && order.sessionId === table.session.id);
  if (!orders.length) return '';
  return `<div class="counter-order-note"><strong>Đã thanh toán tại quầy</strong>
    ${orders.map(order => `<div>Dùng tại quán · ${escapeHtml(order.code)}</div>`).join('')}</div>`;
}

function updateSeating(details, layout) {
  const entries = details.flatMap(({ table, session, orders }) => orders
    .filter(order => order.seller_role === 'cashier' && order.status === 'paid')
    .map(order => ({ id: order.id, code: order.code, table: table.code, tableId: table.id, sessionId: session.id })));
  const changed = JSON.stringify(layout) !== JSON.stringify(areas) || JSON.stringify(entries) !== JSON.stringify(counterOrders);
  counterOrders = entries;
  const newEntries = entries.filter(order => !seatingIds.has(order.id));
  if (newEntries.length) showToast('Đón khách tại quầy đến bàn ' + [...new Set(newEntries.map(o => o.table))].join(', ') + '.');
  seatingIds = new Set(entries.map(o => o.id));
  areas = layout;
  if (changed && appEl.querySelector('#areaTabsHost')) renderTablesView();
}

async function refreshPickup() {
  if (updatingPickup || document.hidden) return;
  updatingPickup = true;
  try {
    const layout = await api.get('/tables');
    const occupied = layout.flatMap(area => area.tables.filter(table => table.status === 'occupied'));
    const details = await Promise.all(occupied.map(table => api.get(`/tables/${table.id}/orders`)));
    updateSeating(details, layout);
    const ready = details.flatMap(({ table, orders }) => orders
      .filter(order => order.status === 'paid')
      .flatMap(order => order.items.filter(item => item.status === 'done')
        .map(item => ({ id: item.id, table: table.code, name: item.product_name, quantity: item.quantity }))));
    const snapshot = JSON.stringify(ready);
    if (snapshot !== pickupSnapshot) {
      const added = ready.filter(item => !pickupIds.has(item.id));
      if (added.length) {
        const first = added[0];
        showToast(`Đến quầy lấy ${first.name} × ${first.quantity} cho bàn ${first.table}${added.length > 1 ? ` và ${added.length - 1} món khác` : ''}.`);
      }
      pickupItems.innerHTML = ready.map(item => `<div class="row-between cart-item">
        <strong>Bàn ${escapeHtml(item.table)} · ${escapeHtml(item.name)} × ${item.quantity}</strong>
        <button type="button" class="btn-primary btn-sm" data-pickup="${item.id}">Đã mang ra</button>
      </div>`).join('');
      pickupPanel.hidden = !ready.length;
      pickupIds = new Set(ready.map(item => item.id));
      pickupSnapshot = snapshot;
    }
  } catch {
    pickupPanel.hidden = false;
    pickupItems.textContent = 'Chưa cập nhật được món từ quầy pha chế. Đang chờ kết nối lại…';
    pickupSnapshot = '';
  } finally {
    updatingPickup = false;
  }
}

pickupItems.addEventListener('click', async event => {
  const button = event.target.closest('[data-pickup]');
  if (!button || button.disabled) return;
  button.disabled = true;
  try {
    await api.patch(`/order-items/${button.dataset.pickup}/status`, { status: 'served' });
    const detailButton = appEl.querySelector(`[data-serve="${button.dataset.pickup}"]`);
    if (detailButton) {
      detailButton.closest('.cart-item').querySelector('.badge').textContent = orderItemStatusLabel('served');
      detailButton.remove();
    }
  } catch (error) {
    showToast(error.message, 'error');
  } finally {
    await refreshPickup();
    button.disabled = false;
  }
});

function refreshTopbar() {
  const badge = currentShift
    ? `<span class="badge badge-ok">Ca ${escapeHtml(currentShift.code)} · ${escapeHtml(currentShift.cashier.full_name)}</span>`
    : '<span class="badge badge-danger">Chưa mở ca</span>';
  renderTopbar(topbarEl, currentUser, { title: 'Phục vụ', shiftBadge: badge });
}

function renderTablesView() {
  const shiftOpen = currentShift !== null;
  const visibleAreas =
    activeAreaId === 'all'
      ? areas
      : areas.filter((a) => String(a.id) === String(activeAreaId));

  appEl.innerHTML = `
    <div class="stack">
      ${
        !shiftOpen
          ? `<div class="notice-danger">
              <strong>Chưa có ca thu ngân mở.</strong> Phục vụ chưa thể chọn món hay tạo đơn cho tới khi thu ngân mở ca (D-38).
             </div>`
          : ''
      }

      <div class="row-between">
        <div id="areaTabsHost"></div>
        <button type="button" class="btn-sm" id="reloadTablesBtn">Làm mới sơ đồ</button>
      </div>

      ${
        visibleAreas.length === 0
          ? '<div class="state-box"><p>Chưa có khu vực bàn nào.</p></div>'
          : visibleAreas
              .map(
                (area) => `
              <section class="card stack">
                <h2 class="card-title" style="margin: 0;">${escapeHtml(area.name)}</h2>
                ${
                  area.tables.length === 0
                    ? '<div class="muted">Chưa có bàn đang bật trong khu vực này.</div>'
                    : `<div class="table-grid service-table-grid">
                        ${area.tables
                          .map((t) => {
                            const occupied = t.status === 'occupied';
                            return `
                              <div class="dining-card ${occupied ? 'occupied' : ''}">
                                <div class="row-between">
                                  <span class="dining-code">${escapeHtml(t.code)}</span>
                                  <span class="badge ${occupied ? 'badge-warn' : 'badge-ok'}">${occupied ? 'Có khách' : 'Trống'}</span>
                                </div>
                                ${
                                  occupied && t.session
                                    ? `<div class="muted">Từ ${escapeHtml(formatDateTime(t.session.started_at))} · ${t.session.order_count} đơn</div>`
                                    : '<div class="muted">Sẵn sàng đón khách</div>'
                                }
                                ${counterNote(t)}
                                <button type="button" class="btn-primary btn-sm select-table-btn" data-tid="${t.id}" ${shiftOpen ? '' : 'disabled'}>
                                  ${occupied ? '<span>Gọi&nbsp;thêm (đơn&nbsp;mới)</span>' : 'Chọn món'}
                                </button>
                                ${occupied ? `<button type="button" class="btn-sm" data-table-orders="${t.id}"><span>Xem&nbsp;đơn của&nbsp;bàn</span></button>` : ''}
                              </div>`;
                          })
                          .join('')}
                      </div>`
                }
              </section>`
              )
              .join('')
      }
    </div>
  `;

  mountSlidingTabs(appEl.querySelector('#areaTabsHost'), {
    tabs: [{ id: 'all', label: 'Tất cả khu vực' }, ...areas.map((a) => ({ id: a.id, label: a.name }))],
    activeId: activeAreaId,
    ariaLabel: 'Khu vực bàn',
    onChange(id) {
      activeAreaId = id;
      renderTablesView();
    },
  });

  appEl.querySelector('#reloadTablesBtn').addEventListener('click', loadTablesData);

  const tableMap = new Map();
  for (const a of areas) {
    for (const t of a.tables) tableMap.set(t.id, t);
  }

  appEl.querySelectorAll('.select-table-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      const t = tableMap.get(Number(btn.dataset.tid));
      if (!t) return;
      selectedTable = t;
      renderOrderView();
    });
  });
  appEl.querySelectorAll('[data-table-orders]').forEach((button) => {
    button.addEventListener('click', () => loadTableOrders(Number(button.dataset.tableOrders)));
  });
}

async function loadTableOrders(id) {
  renderState(appEl, { type: 'loading', message: 'Đang tải đơn của bàn...' });
  try {
    const { table, orders } = await api.get(`/tables/${id}/orders`);
    appEl.innerHTML = `
      <div class="stack">
        <div class="row-between">
          <button type="button" id="backToMap">← Sơ đồ bàn</button>
          <h2>Bàn ${escapeHtml(table.code)}</h2>
        </div>
        ${table.status === 'occupied' ? `
          <div class="row-between">
            <button type="button" id="transferTable">Chuyển hoặc gộp bàn</button>
            <button type="button" class="btn-danger" id="releaseTable">Trả bàn</button>
          </div>` : ''}
        ${orders.length === 0 ? '<div class="state-box">Bàn chưa có đơn trong lượt khách này.</div>' : orders.map((order) => `
          <section class="card stack">
            <div class="row-between">
              <strong>${escapeHtml(order.code)}${order.status === 'cancelled' ? ' · Đã hủy' : ''}</strong>
              <span>${escapeHtml(formatDateTime(order.paid_at))}</span>
            </div>
            ${order.seller_role === 'cashier' && order.status === 'paid'
              ? '<div class="muted">Đã thanh toán tại quầy · Dùng tại quán</div>' : ''}
            ${order.items.map((item) => `
              <div class="cart-item">
                <div class="row-between">
                  <strong>${escapeHtml(item.product_name)} × ${item.quantity}</strong>
                  <span class="badge">${escapeHtml(orderItemStatusLabel(item.status))}</span>
                </div>
                <div class="muted">${escapeHtml(customizationText(item))}</div>
                ${item.cancel_reason ? `<div>Lý do: ${escapeHtml(item.cancel_reason)}</div>` : ''}
                ${item.status === 'done' && order.status === 'paid'
                  ? `<button type="button" class="btn-primary" data-serve="${item.id}">Đã mang ra</button>` : ''}
              </div>`).join('')}
            ${order.invoice_no ? `<button type="button" data-invoice="${order.id}">Xem hóa đơn</button>` : ''}
          </section>`).join('')}
      </div>`;
    appEl.querySelector('#backToMap').addEventListener('click', loadTablesData);
    appEl.querySelector('#transferTable')?.addEventListener('click', () => openTableAction(table, 'transfer'));
    appEl.querySelector('#releaseTable')?.addEventListener('click', () => openTableAction(table, 'release'));
    appEl.querySelectorAll('[data-invoice]').forEach((button) => {
      button.addEventListener('click', () => openInvoice(Number(button.dataset.invoice)));
    });
    appEl.querySelectorAll('[data-serve]').forEach((button) => {
      button.addEventListener('click', async () => {
        button.disabled = true;
        try {
          await api.patch(`/order-items/${button.dataset.serve}/status`, { status: 'served' });
        } catch (error) {
          showToast(error.message, 'error');
        }
        await loadTableOrders(id);
        await refreshPickup();
      });
    });
  } catch (error) {
    renderState(appEl, { type: 'error', message: error.message, actionLabel: 'Về sơ đồ bàn', onAction: loadTablesData });
  }
}

function openTableAction(table, action) {
  const transferring = action === 'transfer';
  const destinations = areas.flatMap((area) => area.tables.filter((target) => target.id !== table.id).map((target) => ({
    id: target.id, label: `${area.name} · ${target.code} · ${target.status === 'occupied' ? 'Có khách (gộp bàn)' : 'Trống'}`,
  })));
  openModal({
    title: `${transferring ? 'Chuyển hoặc gộp bàn' : 'Trả bàn'} · ${table.code}`,
    bodyHtml: transferring && destinations.length === 0
      ? '<div class="state-box">Không có bàn đích đang sử dụng.</div>'
      : `<form class="stack">
          ${transferring ? `
            <label for="targetTable">Bàn đích</label>
            <select id="targetTable" required>
              <option value="">Chọn bàn đích</option>
              ${destinations.map((entry) => `<option value="${entry.id}">${escapeHtml(entry.label)}</option>`).join('')}
            </select>`
            : '<p>Xác nhận đóng lượt khách và đưa bàn về trạng thái Trống.</p>'}
          <div class="field-error" role="alert"></div>
          <button type="submit" class="btn-primary">${transferring ? 'Xác nhận chuyển bàn' : 'Xác nhận trả bàn'}</button>
        </form>`,
    onMount(body, close) {
      const form = body.querySelector('form');
      form?.addEventListener('submit', async (event) => {
        event.preventDefault();
        const button = form.querySelector('button');
        button.disabled = true;
        try {
          const payload = transferring ? { target_table_id: Number(form.querySelector('select').value) } : {};
          await api.post(`/tables/${table.id}/${action}`, payload);
          close();
          await loadTablesData();
        } catch (error) {
          form.querySelector('[role="alert"]').textContent = error.message;
        } finally {
          button.disabled = false;
        }
      });
    },
  });
}

function renderOrderView() {
  appEl.innerHTML = `
    <div class="stack">
      <div class="row-between">
        <button type="button" id="backTablesBtn">← Quay lại sơ đồ bàn</button>
        <span class="badge ${selectedTable.status === 'occupied' ? 'badge-warn' : 'badge-ok'}">
          Bàn ${escapeHtml(selectedTable.code)} · ${selectedTable.status === 'occupied' ? 'Đang có khách (tạo đơn mới)' : 'Trống'}
        </span>
      </div>
      <div id="posHost"></div>
    </div>
  `;

  appEl.querySelector('#backTablesBtn').addEventListener('click', () => {
    selectedTable = null;
    loadTablesData();
  });

  mountPosOrder({
    container: appEl.querySelector('#posHost'),
    orderType: 'dine_in',
    table: selectedTable,
    onOrderSuccess: async () => {
      showToast(`Đã gửi đơn bàn ${selectedTable.code} vào quầy pha chế.`);
      try {
        areas = await api.get('/tables');
        for (const a of areas) {
          const updated = a.tables.find((t) => t.id === selectedTable.id);
          if (updated) selectedTable = updated;
        }
      } catch {
        // Bỏ qua nếu refresh nền thất bại
      }
    },
  });
}

async function loadTablesData() {
  renderState(appEl, { type: 'loading', message: 'Đang tải ca làm việc và sơ đồ bàn...' });
  try {
    const [shift, tables] = await Promise.all([api.get('/shifts/current'), api.get('/tables')]);
    currentShift = shift;
    areas = tables;
    refreshTopbar();
    renderTablesView();
  } catch (err) {
    renderState(appEl, {
      type: 'error',
      message: err.message,
      actionLabel: 'Thử lại',
      onAction: loadTablesData,
    });
  }
}

currentUser = await requireAuth(['waiter']);
if (currentUser) {
  refreshTopbar();
  loadTablesData();
  refreshPickup();
  window.setInterval(refreshPickup, 5000);
  document.addEventListener('visibilitychange', refreshPickup);
}
