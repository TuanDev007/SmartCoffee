import { api, requireAuth } from '../shared/api.js';
import { openInvoice } from '../shared/invoice.js';
import { mountSlidingTabs } from '../shared/lucian.js';
import { mountPosOrder } from '../shared/pos.js';
import {
  escapeHtml,
  formatDateTime,
  formatVnd,
  renderState,
  renderTopbar,
  roleLabel,
  showToast,
} from '../shared/ui.js';

const topbarEl = document.querySelector('#topbar');
const appEl = document.querySelector('#app');

let currentUser = null;
let currentShift = null;
let activeTab = 'pos';
let selectedDate = '';
let shiftsList = [];
let selectedSummary = null;

function refreshTopbar() {
  const badge = currentShift
    ? `<span class="badge badge-ok">Ca ${escapeHtml(currentShift.code)} · ${escapeHtml(currentShift.cashier.full_name)}</span>`
    : '<span class="badge badge-warn">Chưa mở ca</span>';
  renderTopbar(topbarEl, currentUser, { title: 'Thu ngân', shiftBadge: badge });
}

function renderOpenShiftScreen() {
  appEl.innerHTML = `
    <div class="container-narrow">
      <section class="card stack">
        <div>
          <h1 class="card-title">Mở ca thu ngân</h1>
          <p class="muted" style="margin: 0;">Nhân viên: <strong>${escapeHtml(currentUser.full_name)} (${escapeHtml(currentUser.staff_code)})</strong></p>
        </div>
        <form id="openShiftForm" class="stack" novalidate>
          <div class="field" style="margin-bottom: 0;">
            <label for="openingCash">Tiền mặt đầu ca (VND)</label>
            <input id="openingCash" type="number" min="0" step="1000" required value="500000">
            <div class="field-error" id="openingCashErr"></div>
          </div>
          <button type="submit" class="btn-primary" id="openShiftBtn">Mở ca làm việc</button>
        </form>
        <div style="border-top: 1px solid var(--border); padding-top: 12px;">
          <button type="button" class="btn-sm" id="viewPastShiftsBtn">Xem lịch sử ca của tôi</button>
        </div>
      </section>
    </div>
  `;

  appEl.querySelector('#openShiftForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const errEl = appEl.querySelector('#openingCashErr');
    errEl.textContent = '';
    const raw = appEl.querySelector('#openingCash').value.trim();
    if (raw === '' || !/^\d+$/.test(raw)) {
      errEl.textContent = 'Phải là số nguyên lớn hơn hoặc bằng 0.';
      return;
    }
    const btn = appEl.querySelector('#openShiftBtn');
    btn.disabled = true;
    try {
      currentShift = await api.post('/shifts', { opening_cash: Number.parseInt(raw, 10) });
      showToast(`Đã mở ca ${currentShift.code}`);
      activeTab = 'pos';
      refreshTopbar();
      renderMain();
    } catch (err) {
      errEl.textContent = err.message;
      if (err.code === 'SHIFT_ALREADY_OPEN') {
        await loadInitial();
      }
    } finally {
      btn.disabled = false;
    }
  });

  appEl.querySelector('#viewPastShiftsBtn').addEventListener('click', () => {
    activeTab = 'shifts';
    renderShiftHistoryOnly();
  });
}

async function renderShiftHistoryOnly() {
  appEl.innerHTML = `
    <div class="stack">
      <div class="row-between">
        <h1 class="card-title" style="margin: 0;">Lịch sử ca của ${escapeHtml(currentUser.full_name)}</h1>
        <button type="button" id="backToOpenBtn">← Quay lại mở ca</button>
      </div>
      <div id="shiftPanel"></div>
    </div>
  `;
  appEl.querySelector('#backToOpenBtn').addEventListener('click', renderOpenShiftScreen);
  await loadShiftsAndSummary(appEl.querySelector('#shiftPanel'));
}

function renderBlockedShiftScreen() {
  appEl.innerHTML = `
    <div class="container-narrow">
      <section class="card stack">
        <h1 class="card-title">Đang có ca mở của thu ngân khác</h1>
        <div class="notice-banner">
          Ca <strong>${escapeHtml(currentShift.code)}</strong> đang được giữ bởi
          <strong>${escapeHtml(currentShift.cashier.full_name)} (${escapeHtml(currentShift.cashier.staff_code)})</strong>
          từ ${escapeHtml(formatDateTime(currentShift.opened_at))}.
          Mỗi lúc hệ thống chỉ cho phép một ca mở (D-47).
        </div>
        <button type="button" id="retryShiftBtn">Kiểm tra lại trạng thái ca</button>
      </section>
    </div>
  `;
  appEl.querySelector('#retryShiftBtn').addEventListener('click', loadInitial);
}

function renderSummaryContent(panel, summary, { allowClose = false } = {}) {
  const shift = summary.shift;
  const isOpen = shift.status === 'open';
  const txTypeLabel = (t) => ({ payment: 'Thu tiền', extra_charge: 'Thu thêm', refund: 'Hoàn tiền' }[t] || t);
  const methodLabel = (m) => (m === 'cash' ? 'Tiền mặt' : 'Chuyển khoản');

  return `
    <div class="card stack">
      <div class="row-between">
        <div>
          <h2 class="card-title" style="margin: 0;">Tổng kết ca ${escapeHtml(shift.code)}</h2>
          <div class="muted">Mở lúc: ${escapeHtml(formatDateTime(shift.opened_at))} ${shift.closed_at ? `· Kết lúc: ${escapeHtml(formatDateTime(shift.closed_at))}` : ''}</div>
        </div>
        <span class="badge ${isOpen ? 'badge-ok' : 'badge-muted'}">${isOpen ? 'Đang mở' : 'Đã kết ca'}</span>
      </div>

      <div class="table-wrap">
        <table class="data-table">
          <tbody>
            <tr><td>Tiền mặt đầu ca</td><td><strong>${formatVnd(summary.opening_cash)}</strong></td></tr>
            <tr><td>Tiền mặt thu trong ca</td><td>+${formatVnd(summary.cash_in)}</td></tr>
            <tr><td>Tiền mặt hoàn trong ca</td><td>-${formatVnd(summary.cash_refund)}</td></tr>
            <tr><td><strong>Tiền mặt cuối ca dự kiến</strong></td><td><strong style="color: var(--primary);">${formatVnd(summary.expected_cash)}</strong></td></tr>
            <tr><td>Chuyển khoản thu trong ca</td><td>+${formatVnd(summary.transfer_in)}</td></tr>
            <tr><td>Chuyển khoản hoàn trong ca</td><td>-${formatVnd(summary.transfer_refund)}</td></tr>
            ${
              summary.closing_cash_counted !== null
                ? `
              <tr><td>Tiền mặt đếm thực tế</td><td><strong>${formatVnd(summary.closing_cash_counted)}</strong></td></tr>
              <tr><td>Chênh lệch</td><td><strong>${formatVnd(summary.difference)}</strong></td></tr>`
                : ''
            }
          </tbody>
        </table>
      </div>

      <div>
        <h3 style="margin: 6px 0 8px;">Giao dịch thu chi trong ca (${summary.transactions.length})</h3>
        ${
          summary.transactions.length === 0
            ? '<div class="state-box"><p>Chưa có giao dịch nào trong ca này.</p></div>'
            : `<div class="table-wrap">
                <table class="data-table">
                  <thead>
                    <tr>
                      <th>Mã đơn</th>
                      <th>Loại</th>
                      <th>Phương thức</th>
                      <th>Số tiền</th>
                      <th>Người thu / hoàn</th>
                      <th>Lý do</th>
                      <th>Thời gian</th>
                    </tr>
                  </thead>
                  <tbody>
                    ${summary.transactions
                      .map(
                        (tx) => `
                      <tr>
                        <td><strong>${escapeHtml(tx.order_code)}</strong></td>
                        <td>${escapeHtml(txTypeLabel(tx.type))}</td>
                        <td>${escapeHtml(methodLabel(tx.method))}</td>
                        <td>${tx.type === 'refund' ? '-' : ''}${formatVnd(tx.amount)}</td>
                        <td>${escapeHtml(tx.handled_by.full_name)} (${escapeHtml(tx.handled_by.staff_code)} · ${escapeHtml(roleLabel(tx.handled_by.role))})</td>
                        <td>${escapeHtml(tx.reason || '—')}</td>
                        <td>${escapeHtml(formatDateTime(tx.created_at))}</td>
                      </tr>`
                      )
                      .join('')}
                  </tbody>
                </table>
              </div>`
        }
      </div>

      <section>
        <h3>Hóa đơn trong ca (${(summary.invoices ?? []).length})</h3>
        ${!summary.invoices?.length ? '<div class="state-box">Ca này chưa có hóa đơn.</div>'
          : `<div class="table-wrap"><table class="data-table">
            <thead><tr><th>Số hóa đơn</th><th>Mã đơn</th><th>Trạng thái</th><th>Tiền khi xuất</th><th>Giờ xuất</th><th>Lượt yêu cầu in</th><th>Thao tác</th></tr></thead>
            <tbody>${summary.invoices.map((invoice) => `<tr>
              <td><strong>${escapeHtml(invoice.invoice_no)}</strong></td>
              <td>${escapeHtml(invoice.order_code)}</td>
              <td>${invoice.status === 'cancelled' ? 'Đã hủy' : 'Đã thanh toán'}</td>
              <td>${formatVnd(invoice.total)}</td>
              <td>${escapeHtml(formatDateTime(invoice.issued_at))}</td>
              <td data-invoice-count>${invoice.print_count}</td>
              <td><button type="button" data-invoice-id="${invoice.order_id}">Xem hóa đơn</button></td>
            </tr>`).join('')}</tbody>
          </table></div>`}
      </section>

      ${
        isOpen && allowClose
          ? `
        <form id="closeShiftForm" class="card stack" style="background: var(--surface); box-shadow: none;">
          <h3 style="margin: 0;">Kết ca làm việc</h3>
          <div class="field" style="margin-bottom: 0;">
            <label for="closingCounted">Tiền mặt cuối ca đếm được (VND)</label>
            <input id="closingCounted" type="number" min="0" step="1000" required value="${summary.expected_cash}">
          </div>
          <div class="field" style="margin-bottom: 0;">
            <label for="closeNote">Ghi chú kết ca (tùy chọn)</label>
            <input id="closeNote" type="text" maxlength="255" placeholder="Ví dụ: Đủ tiền trong két">
          </div>
          <div id="closeShiftErr" class="field-error"></div>
          <button type="submit" class="btn-danger" id="closeShiftBtn">Xác nhận kết ca ${escapeHtml(shift.code)}</button>
        </form>`
          : ''
      }
    </div>
  `;
}

function bindSummaryInvoices(container, summary) {
  container.querySelectorAll('[data-invoice-id]').forEach((button) => {
    button.addEventListener('click', () => {
      const id = Number(button.dataset.invoiceId);
      const invoice = summary.invoices.find((entry) => entry.order_id === id);
      openInvoice(id, {
        onPrinted(updated) {
          Object.assign(invoice, updated);
          button.closest('tr').querySelector('[data-invoice-count]').textContent = updated.print_count;
        },
      });
    });
  });
}

async function loadShiftsAndSummary(panel) {
  renderState(panel, { type: 'loading', message: 'Đang tải danh sách ca...' });
  try {
    const query = selectedDate ? `?date=${encodeURIComponent(selectedDate)}` : '';
    shiftsList = await api.get(`/shifts${query}`);

    const defaultId = currentShift && (!selectedDate || shiftsList.some((s) => s.id === currentShift.id))
      ? currentShift.id
      : shiftsList[0]?.id ?? null;

    if (defaultId !== null) {
      selectedSummary = await api.get(`/shifts/${defaultId}/summary`);
    } else {
      selectedSummary = null;
    }
    renderShiftsPanel(panel);
  } catch (err) {
    renderState(panel, {
      type: 'error',
      message: err.message,
      actionLabel: 'Thử lại',
      onAction: () => loadShiftsAndSummary(panel),
    });
  }
}

function renderShiftsPanel(panel) {
  panel.innerHTML = `
    <div class="stack">
      <section class="card stack">
        <div class="row-between">
          <h2 class="card-title" style="margin: 0;">Các ca của ${escapeHtml(currentUser.full_name)}</h2>
          <div class="row">
            <input id="shiftDateFilter" type="date" value="${escapeHtml(selectedDate)}" style="width: auto;">
            <button type="button" class="btn-sm" id="clearDateBtn">Tất cả ngày</button>
          </div>
        </div>
        ${
          shiftsList.length === 0
            ? '<div class="state-box"><p>Không có ca nào trong ngày đã chọn.</p></div>'
            : `<div class="table-wrap">
                <table class="data-table">
                  <thead>
                    <tr>
                      <th>Mã ca</th>
                      <th>Trạng thái</th>
                      <th>Mở lúc</th>
                      <th>Kết lúc</th>
                      <th>Đầu ca</th>
                      <th>Dự kiến</th>
                      <th>Thực tế</th>
                      <th></th>
                    </tr>
                  </thead>
                  <tbody>
                    ${shiftsList
                      .map(
                        (s) => `
                      <tr>
                        <td><strong>${escapeHtml(s.code)}</strong></td>
                        <td><span class="badge ${s.status === 'open' ? 'badge-ok' : 'badge-muted'}">${s.status === 'open' ? 'Đang mở' : 'Đã kết'}</span></td>
                        <td>${escapeHtml(formatDateTime(s.opened_at))}</td>
                        <td>${escapeHtml(formatDateTime(s.closed_at))}</td>
                        <td>${formatVnd(s.opening_cash)}</td>
                        <td>${s.expected_cash !== null ? formatVnd(s.expected_cash) : '—'}</td>
                        <td>${s.closing_cash_counted !== null ? formatVnd(s.closing_cash_counted) : '—'}</td>
                        <td><button type="button" class="btn-sm view-shift-btn" data-id="${s.id}">Xem tổng kết</button></td>
                      </tr>`
                      )
                      .join('')}
                  </tbody>
                </table>
              </div>`
        }
      </section>
      <section id="summarySlot"></section>
    </div>
  `;

  panel.querySelector('#shiftDateFilter').addEventListener('change', (e) => {
    selectedDate = e.target.value;
    loadShiftsAndSummary(panel);
  });

  panel.querySelector('#clearDateBtn').addEventListener('click', () => {
    selectedDate = '';
    loadShiftsAndSummary(panel);
  });

  panel.querySelectorAll('.view-shift-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const slot = panel.querySelector('#summarySlot');
      renderState(slot, { type: 'loading', message: 'Đang tải tổng kết ca...' });
      try {
        selectedSummary = await api.get(`/shifts/${btn.dataset.id}/summary`);
        renderSummarySlot(panel);
      } catch (err) {
        renderState(slot, { type: 'error', message: err.message });
      }
    });
  });

  renderSummarySlot(panel);
}

function renderSummarySlot(panel) {
  const slot = panel.querySelector('#summarySlot');
  if (!selectedSummary) {
    slot.innerHTML = '';
    return;
  }
  slot.innerHTML = renderSummaryContent(panel, selectedSummary, {
    allowClose: Boolean(currentShift && selectedSummary.shift.id === currentShift.id),
  });
  bindSummaryInvoices(slot, selectedSummary);

  const form = slot.querySelector('#closeShiftForm');
  if (form) {
    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const errEl = slot.querySelector('#closeShiftErr');
      errEl.textContent = '';
      const raw = slot.querySelector('#closingCounted').value.trim();
      if (raw === '' || !/^\d+$/.test(raw)) {
        errEl.textContent = 'Tiền đếm được phải là số nguyên không âm.';
        return;
      }
      const btn = slot.querySelector('#closeShiftBtn');
      btn.disabled = true;
      try {
        const closedSummary = await api.post(`/shifts/${selectedSummary.shift.id}/close`, {
          closing_cash_counted: Number.parseInt(raw, 10),
          note: slot.querySelector('#closeNote').value.trim() || null,
        });
        showToast(`Đã kết ca ${closedSummary.shift.code}`);
        currentShift = null;
        selectedSummary = closedSummary;
        refreshTopbar();
        renderShiftClosedResult(closedSummary);
      } catch (err) {
        errEl.textContent = err.message;
      } finally {
        btn.disabled = false;
      }
    });
  }
}

function renderShiftClosedResult(summary) {
  appEl.innerHTML = `
    <div class="stack">
      <div class="row-between">
        <h1 class="card-title" style="margin: 0;">Đã kết ca thành công</h1>
        <button type="button" class="btn-primary" id="goOpenNewBtn">Mở ca mới</button>
      </div>
      ${renderSummaryContent(appEl, summary, { allowClose: false })}
    </div>
  `;
  appEl.querySelector('#goOpenNewBtn').addEventListener('click', loadInitial);
  bindSummaryInvoices(appEl, summary);
}

function renderMain() {
  appEl.innerHTML = `
    <div id="cashierTabsHost" style="margin-bottom: 16px;"></div>
    <div id="tabContent"></div>
  `;

  mountSlidingTabs(appEl.querySelector('#cashierTabsHost'), {
    tabs: [
      { id: 'pos', label: 'Mang đi' },
      { id: 'dine', label: 'Tại quán' },
      { id: 'shifts', label: 'Tổng kết ca & Kết ca' },
    ],
    activeId: activeTab,
    ariaLabel: 'Chức năng thu ngân',
    onChange(id) {
      activeTab = id;
      renderTabContent();
    },
  });

  renderTabContent();
}

function renderTabContent() {
  const content = appEl.querySelector('#tabContent');
  if (activeTab === 'pos') {
    mountPosOrder({
      container: content,
      orderType: 'takeaway',
    });
  } else if (activeTab === 'dine') {
    const host = document.createElement('div');
    content.replaceChildren(host);
    renderDiningSale(host);
  } else {
    loadShiftsAndSummary(content);
  }
}

async function renderDiningSale(host) {
  renderState(host, { type: 'loading', message: 'Đang tải danh sách bàn trống…' });
  try {
    const areas = await api.get('/tables');
    if (!host.isConnected) return;
    const available = areas.flatMap(area => area.tables.filter(t => t.status === 'empty')
      .map(t => ({ ...t, areaName: area.name })));
    host.innerHTML = `<section class="card stack">
      <label for="diningTable"><strong>Chọn bàn cho khách</strong></label>
      ${available.length ? `<select id="diningTable"><option value="" disabled selected>Chọn bàn trống</option>
        ${available.map(t => `<option value="${t.id}">${escapeHtml(t.areaName)} · ${escapeHtml(t.code)}</option>`).join('')}
      </select>` : '<p>Hiện chưa có bàn trống.</p><button type="button" class="btn-sm">Làm mới danh sách bàn</button>'}
      </section><div class="dining-pos"></div>`;
    host.querySelector('button')?.addEventListener('click', () => renderDiningSale(host));
    let pos = null;
    host.querySelector('select')?.addEventListener('change', event => {
      const table = available.find(t => t.id === Number(event.target.value));
      if (pos) pos.changeTable(table);
      else pos = mountPosOrder({ container: host.querySelector('.dining-pos'), orderType: 'dine_in', table,
        onOrderSuccess: () => renderDiningSale(host) });
    });
  } catch (error) {
    renderState(host, { type: 'error', message: error.message, actionLabel: 'Thử lại', onAction: () => renderDiningSale(host) });
  }
}

async function loadInitial() {
  renderState(appEl, { type: 'loading', message: 'Đang kiểm tra trạng thái ca...' });
  try {
    currentShift = await api.get('/shifts/current');
    refreshTopbar();
    if (!currentShift) {
      renderOpenShiftScreen();
    } else if (currentShift.cashier.id !== currentUser.id) {
      renderBlockedShiftScreen();
    } else {
      renderMain();
    }
  } catch (err) {
    renderState(appEl, {
      type: 'error',
      message: err.message,
      actionLabel: 'Thử lại',
      onAction: loadInitial,
    });
  }
}

currentUser = await requireAuth(['cashier']);
if (currentUser) {
  refreshTopbar();
  loadInitial();
}
