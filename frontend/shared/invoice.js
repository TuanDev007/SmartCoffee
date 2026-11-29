import { api } from './api.js';
import { escapeHtml, formatDateTime, formatVnd, openModal, orderItemStatusLabel, renderState } from './ui.js';

const transactionLabels = { payment: 'Thanh toán', extra_charge: 'Thu thêm', refund: 'Hoàn tiền' };

function receiptHtml({ store_settings: store, invoice, order }) {
  const net = order.transactions.reduce((sum, tx) => sum + (tx.type === 'refund' ? -tx.amount : tx.amount), 0);
  const adjustments = order.transactions.filter((tx) => tx.type !== 'payment');
  return `<!doctype html><html lang="vi"><head><meta charset="utf-8"><title>${escapeHtml(invoice.invoice_no)}</title>
  <style>
    @page { margin: 0; }
    * { box-sizing: border-box; }
    html { color-scheme: light; background: #fff; color: #111; }
    body { width: 80mm; max-width: 100%; margin: 0 auto; padding: 4mm; font: 12px/1.45 system-ui, sans-serif; overflow-wrap: anywhere; }
    h1 { font-size: 17px; margin: 0 0 2mm; }
    p { margin: 0 0 1mm; }
    header, footer { text-align: center; }
    section, footer { border-top: 1px dashed #555; padding-top: 2mm; margin-top: 2mm; }
    .line { display: flex; justify-content: space-between; gap: 2mm; }
    .line > :last-child { flex-shrink: 0; text-align: right; }
    .item { margin-bottom: 2mm; }
    .total { font-weight: bold; font-size: 14px; }
    @media print { body { width: 80mm; max-width: none; margin: 0; } .item { break-inside: avoid; } }
  </style></head><body>
  <header>
    <h1>${escapeHtml(store.store_name)}</h1>
    <p>${escapeHtml(store.address)}</p>
    <p>${escapeHtml(store.phone)}</p>
    <p><strong>HÓA ĐƠN ${escapeHtml(invoice.invoice_no)}</strong></p>
    <p>${escapeHtml(formatDateTime(invoice.issued_at))}</p>
  </header>
  <section>
    <div class="line"><span>Đơn ${escapeHtml(order.code)}</span><span>${order.table ? 'Bàn ' + escapeHtml(order.table.code) : 'Mang đi'}</span></div>
    <p>Nhân viên: ${escapeHtml(invoice.issued_by.full_name)}</p>
    ${order.status === 'cancelled' ? '<p><strong>ĐƠN ĐÃ HỦY</strong></p>' : ''}
  </section>
  <section>
    ${order.items.map((item) => `<div class="item">
      <div class="line"><span>${escapeHtml(item.product_name)} × ${item.quantity}</span><span>${formatVnd(item.unit_price * item.quantity)}</span></div>
      ${['cancelled', 'replaced'].includes(item.status) ? `<small>${escapeHtml(orderItemStatusLabel(item.status))}${item.cancel_reason ? ' · ' + escapeHtml(item.cancel_reason) : ''}</small>` : ''}
    </div>`).join('')}
  </section>
  <section>
    <div class="line"><span>Tạm tính khi bán</span><span>${formatVnd(order.subtotal)}</span></div>
    ${order.discount ? `<div class="line"><span>Giảm giá</span><span>−${formatVnd(order.discount)}</span></div>` : ''}
    <div class="line"><span>Đã thanh toán ban đầu</span><span>${formatVnd(order.total)}</span></div>
    ${adjustments.map((tx) => `<div class="line">
      <span>${transactionLabels[tx.type]} · ${tx.method === 'cash' ? 'Tiền mặt' : 'Chuyển khoản'}</span>
      <span>${tx.type === 'refund' ? '−' : '+'}${formatVnd(tx.amount)}</span>
    </div>`).join('')}
    <div class="line total"><span>Thực thu</span><span>${formatVnd(net)}</span></div>
  </section>
  <footer>
    ${store.wifi_info ? `<p>${escapeHtml(store.wifi_info)}</p>` : ''}
    ${store.bill_footer ? `<p>${escapeHtml(store.bill_footer)}</p>` : ''}
  </footer>
  </body></html>`;
}

export function openInvoice(orderId, { onPrinted } = {}) {
  openModal({
    title: 'Hóa đơn 80 mm',
    bodyHtml: '',
    async onMount(body) {
      renderState(body, { type: 'loading', message: 'Đang tải hóa đơn...' });
      try {
        const data = await api.get('/orders/' + orderId + '/invoice');
        if (!body.isConnected) return;
        body.innerHTML = `<div class="stack">
          <div class="row-between">
            <p data-print-count></p>
            <button type="button" class="btn-primary" data-print disabled>In hóa đơn</button>
          </div>
          <p class="field-error" role="alert"></p>
          <iframe title="Bản xem trước hóa đơn 80 mm" style="border: 0; background: white; width: 100%; height: 420px;"></iframe>
        </div>`;
        const frame = body.querySelector('iframe');
        const button = body.querySelector('[data-print]');
        const count = body.querySelector('[data-print-count]');
        const errorBox = body.querySelector('[role="alert"]');
        const renderCount = (value) => {
          count.textContent = 'Lượt yêu cầu in: ' + value;
          button.textContent = value > 0 ? 'In lại hóa đơn' : 'In hóa đơn';
        };
        renderCount(data.invoice.print_count);
        frame.addEventListener('load', () => {
          if (frame.contentDocument?.querySelector('.total')) {
            frame.style.height = Math.min(520, Math.max(180, frame.contentDocument.body.scrollHeight)) + 'px';
            button.disabled = false;
          }
        });
        frame.srcdoc = receiptHtml(data);
        button.addEventListener('click', async () => {
          button.disabled = true;
          errorBox.textContent = '';
          try {
            const updated = await api.post('/orders/' + orderId + '/invoice/print', {});
            renderCount(updated.print_count);
            if (frame.isConnected) frame.contentWindow.print();
            onPrinted?.(updated);
          } catch (error) {
            errorBox.textContent = error.message;
          } finally {
            button.disabled = false;
          }
        });
      } catch (error) {
        renderState(body, { type: 'error', message: error.message, actionLabel: 'Thử lại',
          onAction: () => openInvoice(orderId, { onPrinted }) });
      }
    },
  });
}
