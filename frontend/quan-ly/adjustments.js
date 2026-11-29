import { api } from '../shared/api.js';
import { escapeHtml, formatVnd, openModal, renderState, showToast } from '../shared/ui.js';

function effectiveAmounts(order) {
  const totals = new Map(order.items.map((item) => [item.id, item.unit_price * item.quantity]));
  if (order.discount === 0) return totals;
  const originals = order.items.filter((item) => item.replaces_item_id === null).sort((a, b) => b.id - a.id);
  const shares = originals.map((item) => Number(BigInt(totals.get(item.id)) * BigInt(order.discount) / BigInt(order.subtotal)));
  let remaining = order.discount - shares.reduce((sum, share) => sum + share, 0);
  originals.forEach((item, index) => {
    const total = totals.get(item.id);
    const extra = Math.min(remaining, total - shares[index]);
    totals.set(item.id, total - shares[index] - extra);
    remaining -= extra;
  });
  return totals;
}

export function mountOrderAdjustments(body, order, renderOrder, reload) {
  const eligible = order.items.filter((item) => ['waiting', 'preparing', 'done', 'served'].includes(item.status));
  if (eligible.length === 0) return;
  const amounts = effectiveAmounts(order);
  const section = document.createElement('section');
  section.className = 'card stack';
  section.innerHTML = `<h4>Điều chỉnh món</h4>${eligible.map((item) => `
    <div class="row-between">
      <strong>${escapeHtml(item.product_name)} × ${item.quantity}</strong>
      <div class="row">
        <button type="button" data-item="${item.id}" data-action="replace">Đổi món</button>
        <button type="button" class="btn-danger" data-item="${item.id}" data-action="cancel">Hủy món</button>
      </div>
    </div>`).join('')}`;
  section.addEventListener('click', (event) => {
    const button = event.target.closest('button[data-item]');
    if (!button) return;
    const item = eligible.find((entry) => entry.id === Number(button.dataset.item));
    openAdjustment(order, item, button.dataset.action, amounts.get(item.id), renderOrder, reload);
  });
  body.prepend(section);
}

const methods = '<option value="">Chọn phương thức</option><option value="cash">Tiền mặt</option><option value="transfer">Chuyển khoản</option>';

function openAdjustment(order, item, action, oldAmount, renderOrder, reload) {
  const replacing = action === 'replace';
  openModal({
    title: (replacing ? 'Đổi món · ' : 'Hủy món · ') + item.product_name,
    bodyHtml: '',
    async onMount(body) {
      if (!replacing) {
        mountForm(body, order, item, action, oldAmount, [], renderOrder, reload);
        return;
      }
      renderState(body, { type: 'loading', message: 'Đang tải món đang bán...' });
      try {
        const products = await api.get('/products?status=available');
        if (products.length === 0) {
          renderState(body, { type: 'empty', message: 'Không có món đang bán để thay thế.' });
          return;
        }
        mountForm(body, order, item, action, oldAmount, products, renderOrder, reload);
      } catch (error) {
        renderState(body, { type: 'error', message: error.message, actionLabel: 'Thử lại',
          onAction: () => openAdjustment(order, item, action, oldAmount, renderOrder, reload) });
      }
    },
  });
}

function levelField(name, label, noIce = false) {
  return `<label data-level="${name}" hidden>${label}
    <select name="${name}">
      <option value="">Mặc định</option>
      ${noIce ? '<option value="none">Không đá</option>' : ''}
      <option value="less">Ít</option><option value="normal">Bình thường</option><option value="more">Nhiều</option>
    </select></label>`;
}

function mountForm(body, order, item, action, oldAmount, products, renderOrder, reload) {
  const replacing = action === 'replace';
  body.innerHTML = `<form class="stack">
    <div class="summary-line"><span>Giá trị món hiện tại</span><strong>${formatVnd(oldAmount)}</strong></div>
    ${replacing ? `
      <label>Món thay thế <select name="product_id" required>
        <option value="">Chọn món</option>
        ${products.map((p) => `<option value="${p.id}">${escapeHtml(p.name)} · ${formatVnd(p.price)}</option>`).join('')}
      </select></label>
      <label>Số lượng <input name="quantity" type="number" min="1" max="99" value="${item.quantity}" required></label>
      ${levelField('sweetness', 'Độ ngọt')}
      ${levelField('bitterness', 'Độ đắng')}
      ${levelField('ice', 'Đá', true)}
      <label>Ghi chú món thay thế <input name="note" maxlength="255"></label>
      <p data-difference aria-live="polite"></p>` : ''}
    <label>Lý do <textarea name="reason" maxlength="255" required></textarea></label>
    <label data-method>Phương thức ${replacing ? 'thu thêm hoặc hoàn' : 'hoàn'}
      <select name="method" required>${methods}</select>
    </label>
    ${replacing ? '<label data-received hidden>Tiền khách đưa <input name="received_amount" type="number" min="0" max="4294967295"></label>' : ''}
    <p class="field-error" role="alert"></p>
    <button type="submit" class="${replacing ? 'btn-primary' : 'btn-danger'}">${replacing ? 'Xác nhận đổi món' : 'Xác nhận hủy món'}</button>
  </form>`;
  const form = body.querySelector('form');
  const fields = form.elements;
  const button = form.querySelector('[type="submit"]');
  const errorBox = form.querySelector('[role="alert"]');
  const selectedProduct = () => products.find((p) => p.id === Number(fields.product_id.value));
  const difference = () => (selectedProduct()?.price ?? 0) * Number(fields.quantity.value) - oldAmount;
  function refreshReplacement() {
    const product = selectedProduct();
    for (const label of form.querySelectorAll('[data-level]')) {
      const field = label.dataset.level;
      label.hidden = !product?.['has_' + field];
      fields[field].disabled = label.hidden;
      if (label.hidden) fields[field].value = '';
    }
    const delta = product ? difference() : 0;
    const summary = form.querySelector('[data-difference]');
    summary.textContent = !product ? '' : delta === 0 ? 'Chênh lệch 0 đ'
      : (delta > 0 ? 'Dự kiến thu thêm ' : 'Dự kiến hoàn ') + formatVnd(Math.abs(delta));
    const showMethod = Boolean(product) && delta !== 0;
    form.querySelector('[data-method]').hidden = !showMethod;
    fields.method.required = showMethod;
    const showReceived = delta > 0 && fields.method.value === 'cash';
    form.querySelector('[data-received]').hidden = !showReceived;
    fields.received_amount.required = showReceived;
  }
  if (replacing) {
    form.addEventListener('input', refreshReplacement);
    form.addEventListener('change', refreshReplacement);
    refreshReplacement();
  }

  form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const payload = { reason: fields.reason.value.trim() };
    if (replacing) {
      const delta = difference();
      payload.new_item = {
        product_id: Number(fields.product_id.value), quantity: Number(fields.quantity.value),
        sweetness: fields.sweetness.value || null, bitterness: fields.bitterness.value || null,
        ice: fields.ice.value || null, note: fields.note.value.trim() || null,
      };
      if (delta !== 0) payload.settlement_method = fields.method.value;
      if (delta > 0 && fields.method.value === 'cash') payload.received_amount = Number(fields.received_amount.value);
    } else {
      payload.refund_method = fields.method.value;
    }

    button.disabled = true;
    errorBox.textContent = '';
    try {
      const result = await api.post(`/orders/${order.id}/items/${item.id}/${action}`, payload);
      body.innerHTML = renderOrder(result);
      const settlement = result.settlement;
      const cashChange = settlement?.change > 0 ? ' · Tiền thối ' + formatVnd(settlement.change) : '';
      const summary = settlement?.type === 'extra_charge' ? 'Thu thêm ' + formatVnd(settlement.amount) + cashChange
        : settlement?.type === 'refund' ? 'Hoàn ' + formatVnd(settlement.amount) : '';
      showToast((replacing ? 'Đã đổi món' : 'Đã hủy món') + (summary ? ' · ' + summary : '.'));
      reload();
    } catch (error) {
      errorBox.textContent = Object.values(error.fields ?? {}).join(' ') || error.message;
    } finally {
      button.disabled = false;
    }
  });
}
