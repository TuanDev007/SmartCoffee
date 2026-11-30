import { api } from '../shared/api.js';
import { openInvoice } from '../shared/invoice.js';
import { escapeHtml, formatDateTime, formatVnd, openModal, renderState, showToast } from '../shared/ui.js';
import { mountOrderAdjustments } from './adjustments.js';

export function mountOrderDetail(out, order, orderDetailsHtml) {
  out.innerHTML = orderDetailsHtml(order);
  if (!order.invoice_no) return;

  const invoice = document.createElement('button');
  invoice.type = 'button';
  invoice.textContent = 'Xem hóa đơn';
  invoice.className = 'order-invoice-button';
  invoice.addEventListener('click', () => openInvoice(order.id));
  out.querySelector('.order-detail').append(invoice);
}

export function mountOrderList(panel, orderDetailsHtml) {
  panel.innerHTML = `
    <section class="card stack">
      <h2 class="card-title">Đơn hàng theo ca</h2>
      <form class="row">
        <label>Mã ca <input name="shift_id" type="number" min="1" placeholder="Ca đang mở"></label>
        <label>Mã đơn <input name="code" maxlength="20" placeholder="Tìm theo mã đơn"></label>
        <label>Trạng thái
          <select name="status">
            <option value="">Tất cả</option><option value="paid">Đã thanh toán</option><option value="cancelled">Đã hủy</option>
          </select>
        </label>
        <button type="submit" class="btn-primary">Lọc đơn</button>
      </form>
      <p class="muted" data-order-scope aria-live="polite">Để trống mã ca để tìm trong ca đang mở.</p>
      <div data-orders></div>
    </section>`;
  const form = panel.querySelector('form');
  const out = panel.querySelector('[data-orders]');
  const scope = panel.querySelector('[data-order-scope]');
  let version = 0;
  async function load() {
    const requestVersion = ++version;
    const params = new URLSearchParams();
    for (const [key, value] of new FormData(form)) {
      if (value.trim()) params.set(key, value.trim());
    }
    scope.textContent = 'Để trống mã ca để tìm trong ca đang mở.';
    renderState(out, { type: 'loading', message: 'Đang tải đơn hàng...' });
    try {
      const shiftId = params.get('shift_id');
      const [orders, currentShift] = await Promise.all([
        api.get('/orders?' + params),
        shiftId ? null : api.get('/shifts/current'),
      ]);
      if (version !== requestVersion) return;
      scope.textContent = shiftId ? 'Đang tìm trong ca #' + shiftId
        : currentShift ? 'Đang tìm trong ca đang mở #' + currentShift.id
          : 'Để trống mã ca để tìm trong ca đang mở.';
      if (orders.length === 0) {
        const message = !shiftId && !currentShift
          ? 'Chưa có ca mở. Nhập mã ca để tìm đơn của ca đã kết.'
          : 'Không tìm thấy đơn hàng cho bộ lọc này.';
        renderState(out, { type: 'empty', message });
        return;
      }
      out.innerHTML = `<div class="table-wrap"><table class="data-table management-table" role="table">
        <thead role="rowgroup"><tr role="row"><th scope="col" role="columnheader">Mã đơn</th><th scope="col" role="columnheader">Ca / bàn</th><th scope="col" role="columnheader">Trạng thái</th><th scope="col" role="columnheader">Thực thu</th><th scope="col" role="columnheader">Thời gian</th><th scope="col" role="columnheader">Chi tiết</th></tr></thead>
        <tbody role="rowgroup">${orders.map((order) => `<tr role="row">
          <td role="cell" class="management-primary"><strong>${escapeHtml(order.code)}</strong></td>
          <td role="cell" data-label="Ca / bàn">#${order.shift_id} · ${order.table ? escapeHtml(order.table.code) : 'Mang đi'}</td>
          <td role="cell" data-label="Trạng thái">${order.status === 'paid' ? 'Đã thanh toán' : 'Đã hủy'}</td>
          <td role="cell" data-label="Thực thu">${formatVnd(order.net_amount)}</td>
          <td role="cell" data-label="Thời gian">${escapeHtml(formatDateTime(order.paid_at))}</td>
          <td role="cell" class="management-action"><button type="button" aria-label="Xem đơn ${escapeHtml(order.code)}" data-order-id="${order.id}">Xem</button></td>
        </tr>`).join('')}</tbody>
      </table></div>`;
    } catch (error) {
      if (version === requestVersion) renderState(out, { type: 'error', message: error.message, actionLabel: 'Thử lại', onAction: load });
    }
  }
  form.addEventListener('submit', (event) => {
    event.preventDefault();
    load();
  });
  out.addEventListener('click', (event) => {
    const button = event.target.closest('[data-order-id]');
    if (!button) return;
    openModal({
      title: 'Chi tiết đơn',
      bodyHtml: '',
      async onMount(body) {
        renderState(body, { type: 'loading', message: 'Đang tải chi tiết đơn...' });
        try {
          const [order, shift] = await Promise.all([
            api.get('/orders/' + button.dataset.orderId),
            api.get('/shifts/current'),
          ]);
          if (!body.isConnected) return;
          mountOrderDetail(body, order, orderDetailsHtml);
          if (order.status === 'paid' && order.shift_id === shift?.id) {
            mountOrderAdjustments(body, order, (out, updated) => mountOrderDetail(out, updated, orderDetailsHtml), load);
            const action = document.createElement('button');
            action.type = 'button';
            action.className = 'btn-danger';
            action.textContent = 'Hủy cả đơn';
            action.addEventListener('click', () => openCancelOrder(order, orderDetailsHtml, load));
            body.append(action);
          }
        } catch (error) {
          renderState(body, { type: 'error', message: error.message });
        }
      },
    });
  });
  load();
}

function openCancelOrder(order, orderDetailsHtml, reload) {
  const remaining = order.transactions.reduce((sum, transaction) =>
    sum + (transaction.type === 'refund' ? -transaction.amount : transaction.amount), 0);
  openModal({
    title: 'Hủy cả đơn ' + order.code,
    bodyHtml: `<form class="stack">
      <div class="summary-line"><span>Số tiền còn phải hoàn</span><strong>${formatVnd(Math.max(0, remaining))}</strong></div>
      <label>Lý do hủy <textarea name="reason" maxlength="255" required></textarea></label>
      <label>Phương thức hoàn
        <select name="refund_method" required>
          <option value="">Chọn phương thức</option>
          <option value="cash">Tiền mặt</option>
          <option value="transfer">Chuyển khoản</option>
        </select>
      </label>
      <p class="field-error" role="alert"></p>
      <button type="submit" class="btn-danger">Xác nhận hủy đơn</button>
    </form>`,
    onMount(body) {
      const form = body.querySelector('form');
      form.addEventListener('submit', async (event) => {
        event.preventDefault();
        const button = form.querySelector('[type="submit"]');
        const errorBox = form.querySelector('[role="alert"]');
        errorBox.textContent = '';
        button.disabled = true;
        try {
          const result = await api.post('/orders/' + order.id + '/cancel', {
            reason: form.elements.reason.value.trim(),
            refund_method: form.elements.refund_method.value,
          });
          mountOrderDetail(body, result, orderDetailsHtml);
          showToast('Đã hủy đơn ' + result.code + '.');
          reload();
        } catch (error) {
          errorBox.textContent = Object.values(error.fields ?? {}).join(' ') || error.message;
        } finally {
          button.disabled = false;
        }
      });
    },
  });
}

export function mountVoucherList(panel) {
  panel.innerHTML = `
    <section class="card stack">
      <div class="row-between">
        <h2 class="card-title">Voucher</h2>
        <button type="button" class="btn-primary" data-new-voucher>Thêm voucher</button>
      </div>
      <label>Trạng thái
        <select data-voucher-filter>
          <option value="">Tất cả</option><option value="1">Đang bật</option><option value="0">Đã tắt</option>
        </select>
      </label>
      <div data-vouchers></div>
    </section>`;
  const filter = panel.querySelector('[data-voucher-filter]');
  const out = panel.querySelector('[data-vouchers]');
  let vouchers = [];
  let version = 0;
  async function load() {
    const current = ++version;
    renderState(out, { type: 'loading', message: 'Đang tải voucher...' });
    try {
      const result = await api.get(filter.value === '' ? '/vouchers' : '/vouchers?is_active=' + filter.value);
      if (current !== version) return;
      vouchers = result;
      const now = Date.now();
      if (vouchers.length === 0) {
        renderState(out, { type: 'empty', message: 'Chưa có voucher phù hợp.' });
        return;
      }
      out.innerHTML = `<div class="table-wrap"><table class="data-table management-table" role="table">
        <thead role="rowgroup"><tr role="row"><th scope="col" role="columnheader">Mã</th><th scope="col" role="columnheader">Giảm</th><th scope="col" role="columnheader">Hạn dùng</th><th scope="col" role="columnheader">Lượt đã dùng / tối đa</th><th scope="col" role="columnheader">Trạng thái</th><th scope="col" role="columnheader">Thao tác</th></tr></thead>
        <tbody role="rowgroup">${vouchers.map((voucher) => `<tr role="row">
          <td role="cell" class="management-primary"><strong>${escapeHtml(voucher.code)}</strong></td>
          <td role="cell" data-label="Giảm">${voucher.discount_type === 'percent' ? voucher.discount_value + '%' : formatVnd(voucher.discount_value)}</td>
          <td role="cell" data-label="Hạn dùng">${escapeHtml(formatDateTime(voucher.expires_at))}</td>
          <td role="cell" data-label="Lượt đã dùng / tối đa">${voucher.used_count} / ${voucher.usage_limit}</td>
          <td role="cell" data-label="Trạng thái">
            <div class="row">
              <span class="badge ${voucher.is_active ? 'badge-ok' : 'badge-muted'}">${voucher.is_active ? 'Đang bật' : 'Đã tắt'}</span>
              ${Date.parse(voucher.expires_at) < now ? '<span class="badge badge-warn">Hết hạn</span>' : ''}
              ${voucher.used_count >= voucher.usage_limit ? '<span class="badge badge-warn">Hết lượt</span>' : ''}
            </div>
          </td>
          <td role="cell" class="management-action"><button type="button" aria-label="Sửa voucher ${escapeHtml(voucher.code)}" data-voucher-id="${voucher.id}">Sửa</button></td>
        </tr>`).join('')}</tbody>
      </table></div>`;
    } catch (error) {
      if (current === version) renderState(out, { type: 'error', message: error.message, actionLabel: 'Thử lại', onAction: load });
    }
  }
  filter.addEventListener('change', load);
  panel.querySelector('[data-new-voucher]').addEventListener('click', () => openVoucherForm(null, load));
  out.addEventListener('click', (event) => {
    const button = event.target.closest('[data-voucher-id]');
    if (button) openVoucherForm(vouchers.find((voucher) => voucher.id === Number(button.dataset.voucherId)), load);
  });
  load();
}

function openVoucherForm(voucher, reload) {
  openModal({
    title: voucher ? 'Sửa voucher ' + voucher.code : 'Thêm voucher',
    bodyHtml: `<form class="stack">
      ${voucher ? '' : `
        <label>Mã voucher <input name="code" maxlength="30" required></label>
        <label>Loại giảm giá
          <select name="discount_type"><option value="percent">Phần trăm</option><option value="amount">Số tiền (VND)</option></select>
        </label>
        <label>Mức giảm <input name="discount_value" type="number" min="1" max="100" required></label>`}
      <label>Hết hạn (giờ Việt Nam)
        <input name="expires_at" type="datetime-local" step="1" required value="${escapeHtml(voucher?.expires_at.slice(0, 19) ?? '')}">
      </label>
      <label>Số lượt tối đa
        <input name="usage_limit" type="number" min="${Math.max(1, voucher?.used_count ?? 0)}" max="4294967295" required value="${voucher?.usage_limit ?? ''}">
      </label>
      ${voucher ? `<label><input name="is_active" type="checkbox" ${voucher.is_active ? 'checked' : ''}> Đang bật</label>` : ''}
      <p class="field-error" role="alert"></p>
      <button type="submit" class="btn-primary">Lưu voucher</button>
    </form>`,
    onMount(body, close) {
      const form = body.querySelector('form');
      form.elements.discount_type?.addEventListener('change', (event) => {
        form.elements.discount_value.max = event.target.value === 'percent' ? '100' : '4294967295';
      });
      form.addEventListener('submit', async (event) => {
        event.preventDefault();
        const date = form.elements.expires_at.value;
        const payload = {
          expires_at: (date.length === 16 ? date + ':00' : date) + '+07:00',
          usage_limit: Number(form.elements.usage_limit.value),
        };
        const button = form.querySelector('[type="submit"]');
        const errorBox = form.querySelector('[role="alert"]');
        errorBox.textContent = '';
        button.disabled = true;
        try {
          if (voucher) {
            await api.patch('/vouchers/' + voucher.id, { ...payload, is_active: form.elements.is_active.checked });
          } else {
            await api.post('/vouchers', {
              ...payload,
              code: form.elements.code.value.trim(),
              discount_type: form.elements.discount_type.value,
              discount_value: Number(form.elements.discount_value.value),
            });
          }
          close();
          showToast('Đã lưu voucher.');
          reload();
        } catch (error) {
          errorBox.textContent = Object.values(error.fields ?? {}).join(' ') || error.message;
        } finally {
          button.disabled = false;
        }
      });
    },
  });
}
