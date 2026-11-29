import { api, generateRequestId } from './api.js';
import { openInvoice } from './invoice.js';
import { mountQuantityStepper, mountSlidingTabs } from './lucian.js';
import {
  closeModal,
  customizationText,
  escapeHtml,
  formatDateTime,
  formatVnd,
  openModal,
  renderState,
  showToast,
} from './ui.js';

const demoQrUrl = new URL('./vietqr-demo.svg', import.meta.url).href;

const SWEET_OPTS = [
  ['less', 'Ít ngọt'],
  ['normal', 'Bình thường'],
  ['more', 'Nhiều ngọt'],
];
const BITTER_OPTS = [
  ['less', 'Ít đắng'],
  ['normal', 'Bình thường'],
  ['more', 'Nhiều đắng'],
];
const ICE_OPTS = [
  ['none', 'Không đá'],
  ['less', 'Ít đá'],
  ['normal', 'Bình thường'],
  ['more', 'Nhiều đá'],
];

export function mountPosOrder({ container, orderType, table = null, onOrderSuccess = null }) {
  const state = {
    menu: [],
    activeCategoryId: 'all',
    search: '',
    cart: [],
    voucherCode: '',
    preview: null,
    voucherError: null,
    loadingMenu: true,
    menuError: null,
  };

  function voucherErrorText(code) {
    return (
      {
        VOUCHER_INVALID: 'Mã voucher không hợp lệ hoặc đã ngừng áp dụng.',
        VOUCHER_EXPIRED: 'Mã voucher đã hết hạn sử dụng.',
        VOUCHER_USED_UP: 'Mã voucher đã hết lượt sử dụng.',
      }[code] || 'Voucher không dùng được.'
    );
  }

  function cartSubtotal() {
    return state.cart.reduce((sum, item) => sum + item.unit_price * item.quantity, 0);
  }

  function buildOrderItemsPayload() {
    return state.cart.map((item) => ({
      product_id: item.product_id,
      quantity: item.quantity,
      sweetness: item.sweetness,
      bitterness: item.bitterness,
      ice: item.ice,
      note: item.note || null,
    }));
  }

  async function refreshPreview({ showVoucherToast = false } = {}) {
    if (state.cart.length === 0) {
      state.preview = null;
      state.voucherError = null;
      render();
      return;
    }
    try {
      const data = await api.post('/orders/preview', {
        order_type: orderType,
        table_id: orderType === 'dine_in' ? table.id : null,
        voucher_code: state.voucherCode.trim() || null,
        items: buildOrderItemsPayload(),
      });
      state.preview = data;
      state.voucherError = data.voucher_error ? voucherErrorText(data.voucher_error) : null;
      if (showVoucherToast && state.voucherCode.trim()) {
        if (data.voucher) {
          showToast(`Đã áp dụng voucher ${data.voucher.code}`);
        } else if (state.voucherError) {
          showToast(state.voucherError, 'error');
        }
      }
      render();
    } catch (err) {
      showToast(err.message, 'error');
    }
  }

  function openCustomizeModal(product) {
    const draft = {
      quantity: 1,
      sweetness: product.has_sweetness ? 'normal' : null,
      bitterness: product.has_bitterness ? 'normal' : null,
      ice: product.has_ice ? 'normal' : null,
      note: '',
    };

    const renderGroup = (label, key, opts, enabled) => {
      if (!enabled) return '';
      return `
        <div class="field">
          <label>${escapeHtml(label)}</label>
          <div class="pill-group" data-group="${key}">
            ${opts
              .map(
                ([val, text]) =>
                  `<button type="button" class="pill-btn ${draft[key] === val ? 'selected' : ''}" data-val="${val}">${escapeHtml(text)}</button>`
              )
              .join('')}
          </div>
        </div>
      `;
    };

    openModal({
      title: `Tùy chỉnh · ${product.name}`,
      bodyHtml: `
        <div class="stack">
          <div class="row-between">
            <span class="muted">Đơn giá</span>
            <strong class="product-price">${formatVnd(product.price)}</strong>
          </div>
          <div id="qtyStepperHost"></div>
          ${renderGroup('Độ ngọt', 'sweetness', SWEET_OPTS, product.has_sweetness)}
          ${renderGroup('Độ đắng', 'bitterness', BITTER_OPTS, product.has_bitterness)}
          ${renderGroup('Mức đá', 'ice', ICE_OPTS, product.has_ice)}
          <div class="field">
            <label for="itemNote">Ghi chú món (tùy chọn)</label>
            <input id="itemNote" type="text" maxlength="255" placeholder="Ví dụ: Ly giấy, ít bọt...">
          </div>
          <button type="button" id="addToCartBtn" class="btn-primary num">Thêm vào đơn · ${formatVnd(product.price)}</button>
        </div>
      `,
      onMount(body) {
        const addBtn = body.querySelector('#addToCartBtn');
        mountQuantityStepper(body.querySelector('#qtyStepperHost'), {
          initial: 1,
          min: 1,
          max: 99,
          unitPrice: product.price,
          formatTotal: (val) => formatVnd(val),
          onChange(qty) {
            draft.quantity = qty;
            addBtn.textContent = `Thêm vào đơn · ${formatVnd(product.price * qty)}`;
          },
        });

        body.querySelectorAll('.pill-group').forEach((group) => {
          const key = group.dataset.group;
          group.addEventListener('click', (e) => {
            const btn = e.target.closest('button[data-val]');
            if (!btn) return;
            draft[key] = btn.dataset.val;
            group.querySelectorAll('.pill-btn').forEach((b) => b.classList.remove('selected'));
            btn.classList.add('selected');
          });
        });

        addBtn.addEventListener('click', async () => {
          draft.note = body.querySelector('#itemNote').value.trim();
          const existing = state.cart.find(
            (c) =>
              c.product_id === product.id &&
              c.sweetness === draft.sweetness &&
              c.bitterness === draft.bitterness &&
              c.ice === draft.ice &&
              (c.note || '') === draft.note
          );
          if (existing) {
            existing.quantity = Math.min(99, existing.quantity + draft.quantity);
          } else {
            state.cart.push({
              product_id: product.id,
              product_name: product.name,
              unit_price: product.price,
              quantity: draft.quantity,
              sweetness: draft.sweetness,
              bitterness: draft.bitterness,
              ice: draft.ice,
              note: draft.note,
            });
          }
          closeModal();
          await refreshPreview();
        });
      },
    });
  }

  function openPaymentModal() {
    const subtotal = state.preview ? state.preview.subtotal : cartSubtotal();
    const discount = state.preview ? state.preview.discount : 0;
    const total = state.preview ? state.preview.total : subtotal;
    const validVoucherCode = state.preview?.voucher?.code || null;

    // Tạo client_request_id một lần khi mở màn thanh toán để chống thanh toán trùng (D-66)
    let clientRequestId = generateRequestId();
    let method = 'cash';

    openModal({
      title: orderType === 'dine_in' ? `Thanh toán · Bàn ${table.code}` : 'Thanh toán đơn mang đi',
      bodyHtml: `
        <div class="stack">
          <div class="card" style="background: var(--surface); box-shadow: none;">
            <div class="summary-line"><span>Tạm tính</span><span>${formatVnd(subtotal)}</span></div>
            <div class="summary-line"><span>Giảm giá ${validVoucherCode ? `(${escapeHtml(validVoucherCode)})` : ''}</span><span>-${formatVnd(discount)}</span></div>
            <div class="summary-line summary-total"><span>Tổng thanh toán</span><span>${formatVnd(total)}</span></div>
          </div>

          <div class="field">
            <label>Phương thức thanh toán (mỗi đơn 1 phương thức)</label>
            <div class="pill-group" id="payMethodGroup">
              <button type="button" class="pill-btn selected" data-method="cash">Tiền mặt</button>
              <button type="button" class="pill-btn" data-method="transfer">Chuyển khoản</button>
            </div>
          </div>

          <div id="cashSection">
            <div class="field">
              <label for="receivedCash">Tiền khách đưa (VND)</label>
              <input id="receivedCash" type="number" min="0" step="1000" value="${total}">
              <div class="chip-row" style="margin-top: 8px;" id="quickCash">
                <button type="button" class="btn-sm" data-amt="${total}">Đủ tiền (${formatVnd(total)})</button>
                <button type="button" class="btn-sm" data-amt="50000">50.000 đ</button>
                <button type="button" class="btn-sm" data-amt="100000">100.000 đ</button>
                <button type="button" class="btn-sm" data-amt="200000">200.000 đ</button>
                <button type="button" class="btn-sm" data-amt="500000">500.000 đ</button>
              </div>
            </div>
            <div class="summary-line">
              <span>Tiền thối lại</span>
              <strong id="changeValue" class="num">0 đ</strong>
            </div>
          </div>

          <div id="transferSection" style="display: none;">
            ${total > 0 ? `<section class="card transfer-card" aria-labelledby="transferTitle">
              <h3 class="card-title" id="transferTitle">VietQR · Bản demo</h3>
              <img class="transfer-qr" alt="Mã QR minh họa của SmartCoffee" data-transfer-qr>
              <p class="muted" data-qr-status>Quét thử bằng camera điện thoại. Mã này chỉ hiển thị nội dung demo.</p>
              <div class="summary-line summary-total"><span>Số tiền cần chuyển</span><strong class="num">${formatVnd(total)}</strong></div>
              <p>Không chuyển tiền thật khi dùng mã demo.</p>
            </section>` : '<div class="notice-banner">Đơn 0 đồng. Khách không cần chuyển khoản.</div>'}
          </div>

          <div id="payError" class="field-error" role="alert"></div>
          <button type="button" id="confirmPayBtn" class="btn-primary num">Xác nhận thanh toán · ${formatVnd(total)}</button>
        </div>
      `,
      onMount(body) {
        const cashSection = body.querySelector('#cashSection');
        const transferSection = body.querySelector('#transferSection');
        const receivedInput = body.querySelector('#receivedCash');
        const changeEl = body.querySelector('#changeValue');
        const errEl = body.querySelector('#payError');
        const confirmBtn = body.querySelector('#confirmPayBtn');

        function updateChange() {
          const received = Number(receivedInput.value || 0);
          const diff = received - total;
          if (diff < 0) {
            changeEl.textContent = `Thiếu ${formatVnd(Math.abs(diff))}`;
            changeEl.style.color = 'var(--danger)';
          } else {
            changeEl.textContent = formatVnd(diff);
            changeEl.style.color = 'var(--primary)';
          }
        }
        updateChange();

        receivedInput.addEventListener('input', updateChange);
        body.querySelector('#quickCash').addEventListener('click', (e) => {
          const btn = e.target.closest('button[data-amt]');
          if (!btn) return;
          receivedInput.value = btn.dataset.amt;
          updateChange();
        });

        body.querySelector('#payMethodGroup').addEventListener('click', (e) => {
          const btn = e.target.closest('button[data-method]');
          if (!btn) return;
          method = btn.dataset.method;
          body.querySelectorAll('#payMethodGroup .pill-btn').forEach((b) => b.classList.remove('selected'));
          btn.classList.add('selected');
          cashSection.style.display = method === 'cash' ? 'block' : 'none';
          transferSection.style.display = method === 'transfer' ? 'block' : 'none';
          const qr = transferSection.querySelector('[data-transfer-qr]');
          if (method === 'transfer' && qr && !qr.hasAttribute('src')) {
            qr.addEventListener('error', () => {
              qr.hidden = true;
              transferSection.querySelector('[data-qr-status]').textContent =
                'Không tải được mã QR demo.';
            }, { once: true });
            qr.src = demoQrUrl;
          }
          errEl.textContent = '';
        });

        confirmBtn.addEventListener('click', async () => {
          errEl.textContent = '';
          const paymentPayload = { method };
          if (method === 'cash') {
            const rawVal = receivedInput.value.trim();
            if (rawVal === '' || !/^\d+$/.test(rawVal)) {
              errEl.textContent = 'Tiền khách đưa phải là số nguyên VND.';
              return;
            }
            const amt = Number.parseInt(rawVal, 10);
            if (amt < total) {
              errEl.textContent = 'Tiền khách đưa chưa đủ tổng thanh toán.';
              return;
            }
            paymentPayload.received_amount = amt;
          }

          confirmBtn.disabled = true;
          confirmBtn.textContent = 'Đang xử lý...';
          try {
            const created = await api.post('/orders', {
              client_request_id: clientRequestId,
              order_type: orderType,
              table_id: orderType === 'dine_in' ? table.id : null,
              voucher_code: validVoucherCode,
              items: buildOrderItemsPayload(),
              payment: paymentPayload,
            });
            state.cart = [];
            state.voucherCode = '';
            state.preview = null;
            state.voucherError = null;
            closeModal();
            openOrderDetailModal(created, true);
            showToast(`Đã thanh toán đơn ${created.code}`);
            if (typeof onOrderSuccess === 'function') {
              onOrderSuccess(created);
            }
            render();
          } catch (err) {
            if (err.code === 'REQUEST_ID_CONFLICT') {
              clientRequestId = generateRequestId();
            }
            errEl.textContent = err.message;
          } finally {
            confirmBtn.disabled = false;
            confirmBtn.textContent = `Xác nhận thanh toán · ${formatVnd(total)}`;
          }
        });
      },
    });
  }

  function openOrderDetailModal(order, justPaid = false) {
    openModal({
      title: justPaid ? `Thanh toán thành công · ${order.code}` : `Chi tiết đơn · ${order.code}`,
      bodyHtml: `
        <div class="stack">
          <div class="card" style="background: var(--surface); box-shadow: none;">
            <div class="summary-line"><span>Mã đơn</span><strong>${escapeHtml(order.code)}</strong></div>
            <div class="summary-line"><span>Số hóa đơn</span><strong>${escapeHtml(order.invoice_no || '—')}</strong></div>
            <div class="summary-line"><span>Loại đơn</span><span>${order.table ? `Tại bàn (${escapeHtml(order.table.code)})` : 'Mang đi'}</span></div>
            <div class="summary-line"><span>Thời gian</span><span>${escapeHtml(formatDateTime(order.paid_at))}</span></div>
          </div>
          <div>
            <strong>Danh sách món (đã gửi quầy pha chế)</strong>
            <div style="margin-top: 8px;">
              ${order.items
                .map(
                  (it) => `
                <div class="cart-item">
                  <div class="row-between">
                    <span><strong>${escapeHtml(it.product_name)}</strong> × ${it.quantity}</span>
                    <span class="num">${formatVnd(it.unit_price * it.quantity)}</span>
                  </div>
                  <div class="muted">${escapeHtml(customizationText(it) || 'Mặc định')} · Trạng thái: ${escapeHtml(it.status)}</div>
                </div>`
                )
                .join('')}
            </div>
          </div>
          <div class="card" style="background: var(--surface); box-shadow: none;">
            <div class="summary-line"><span>Tạm tính</span><span>${formatVnd(order.subtotal)}</span></div>
            <div class="summary-line"><span>Giảm giá</span><span>-${formatVnd(order.discount)}</span></div>
            <div class="summary-line summary-total"><span>Đã thanh toán</span><span>${formatVnd(order.total)}</span></div>
            ${
              order.payment
                ? `
              <div class="summary-line"><span>Phương thức</span><span>${order.payment.method === 'cash' ? 'Tiền mặt' : 'Chuyển khoản'}</span></div>
              ${
                order.payment.method === 'cash'
                  ? `
                <div class="summary-line"><span>Khách đưa</span><span>${formatVnd(order.payment.received_amount)}</span></div>
                <div class="summary-line"><span>Tiền thối</span><strong>${formatVnd(order.payment.change)}</strong></div>`
                  : ''
              }`
                : ''
            }
          </div>
          ${order.invoice_no ? '<button type="button" class="btn-primary" id="orderInvoice">Xem hóa đơn</button>' : ''}
          ${
            justPaid
              ? '<button type="button" id="reloadDetailBtn" class="btn-sm">Làm mới chi tiết đơn</button>'
              : ''
          }
        </div>
      `,
      onMount(body) {
        body.querySelector('#orderInvoice')?.addEventListener('click', () => openInvoice(order.id));
        const reloadBtn = body.querySelector('#reloadDetailBtn');
        if (reloadBtn) {
          reloadBtn.addEventListener('click', async () => {
            try {
              const fresh = await api.get(`/orders/${order.id}`);
              openOrderDetailModal(fresh, false);
            } catch (err) {
              showToast(err.message, 'error');
            }
          });
        }
      },
    });
  }

  function render() {
    if (state.loadingMenu) {
      renderState(container, { type: 'loading', message: 'Đang tải thực đơn...' });
      return;
    }
    if (state.menuError) {
      renderState(container, {
        type: 'error',
        message: state.menuError,
        actionLabel: 'Thử lại',
        onAction: loadMenu,
      });
      return;
    }

    const keyword = state.search.trim().toLowerCase();
    const categories = state.menu;
    const products = [];
    for (const cat of categories) {
      if (state.activeCategoryId !== 'all' && String(cat.id) !== String(state.activeCategoryId)) {
        continue;
      }
      for (const p of cat.products) {
        if (keyword && !p.name.toLowerCase().includes(keyword)) continue;
        products.push(p);
      }
    }

    const subtotal = state.preview ? state.preview.subtotal : cartSubtotal();
    const discount = state.preview ? state.preview.discount : 0;
    const total = state.preview ? state.preview.total : subtotal;

    container.innerHTML = `
      <div class="pos-layout">
        <section class="card stack">
          <div class="row-between">
            <h2 class="card-title" style="margin: 0;">${orderType === 'dine_in' ? `Thực đơn · Bàn ${escapeHtml(table.code)}` : 'Thực đơn bán mang đi'}</h2>
            <input id="menuSearch" type="search" aria-label="Tìm món trong thực đơn" placeholder="Tìm món..." value="${escapeHtml(state.search)}" style="max-width: 240px;">
          </div>

          <div id="catTabsHost"></div>

          ${
            products.length === 0
              ? '<div class="state-box"><p style="margin: 0;">Không có món phù hợp.</p></div>'
              : `<div class="product-grid">
                  ${products
                    .map((p) => {
                      const soldOut = p.status !== 'available';
                      return `
                      <div class="product-card ${soldOut ? 'sold-out' : ''}">
                        <div>
                          <div class="product-name">${escapeHtml(p.name)}</div>
                          <div class="product-price">${formatVnd(p.price)}</div>
                          ${p.description ? `<div class="muted">${escapeHtml(p.description)}</div>` : ''}
                        </div>
                        <button type="button" class="${soldOut ? '' : 'btn-primary'} btn-sm add-product-btn" data-pid="${p.id}" ${soldOut ? 'disabled' : ''}>
                          ${soldOut ? 'Tạm hết' : '+ Chọn món'}
                        </button>
                      </div>`;
                    })
                    .join('')}
                </div>`
          }
        </section>

        <section class="card stack">
          <div class="row-between">
            <h2 class="card-title" style="margin: 0;">Đơn hàng mới</h2>
            ${state.cart.length > 0 ? '<button type="button" class="btn-sm btn-danger" id="clearCartBtn">Xóa giỏ</button>' : ''}
          </div>

          ${
            state.cart.length === 0
              ? '<div class="state-box"><p style="margin: 0;">Chưa có món nào. Chọn món từ thực đơn bên trái.</p></div>'
              : `
                <div>
                  ${state.cart
                    .map(
                      (item, idx) => `
                    <div class="cart-item">
                      <div class="row-between">
                        <strong>${escapeHtml(item.product_name)}</strong>
                        <strong class="num">${formatVnd(item.unit_price * item.quantity)}</strong>
                      </div>
                      <div class="muted">${escapeHtml(customizationText(item) || 'Mặc định')}</div>
                      <div class="row-between">
                        <span class="muted num">${formatVnd(item.unit_price)} / món</span>
                        <div class="row">
                          <button type="button" class="btn-sm cart-dec" aria-label="Giảm ${escapeHtml(item.product_name)}" data-idx="${idx}">−</button>
                          <strong class="num">${item.quantity}</strong>
                          <button type="button" class="btn-sm cart-inc" aria-label="Tăng ${escapeHtml(item.product_name)}" data-idx="${idx}">+</button>
                          <button type="button" class="btn-sm btn-danger cart-del" data-idx="${idx}">Xóa</button>
                        </div>
                      </div>
                    </div>`
                    )
                    .join('')}
                </div>

                <div class="field" style="margin-bottom: 0;">
                  <label for="voucherInput">Mã voucher (nếu có)</label>
                  <div class="row">
                    <input id="voucherInput" type="text" placeholder="Ví dụ: CAFE5" value="${escapeHtml(state.voucherCode)}" style="flex: 1;">
                    <button type="button" id="applyVoucherBtn">Áp dụng</button>
                  </div>
                  ${state.voucherError ? `<div class="field-error" role="alert">${escapeHtml(state.voucherError)}</div>` : ''}
                  ${
                    state.preview?.voucher
                      ? `<div class="muted" style="color: var(--ok-text); margin-top: 4px; font-weight: 600;">Đang áp dụng: ${escapeHtml(state.preview.voucher.code)}</div>`
                      : ''
                  }
                </div>

                <div style="border-top: 1px solid var(--border); padding-top: 10px;">
                  <div class="summary-line"><span>Tạm tính</span><span>${formatVnd(subtotal)}</span></div>
                  <div class="summary-line"><span>Giảm giá</span><span>-${formatVnd(discount)}</span></div>
                  <div class="summary-line summary-total"><span>Tổng cộng</span><span>${formatVnd(total)}</span></div>
                </div>

                <button type="button" id="checkoutBtn" class="btn-primary num">Thanh toán · ${formatVnd(total)}</button>
              `
          }
        </section>
      </div>
    `;

    mountSlidingTabs(container.querySelector('#catTabsHost'), {
      tabs: [{ id: 'all', label: 'Tất cả' }, ...categories.map((c) => ({ id: c.id, label: c.name }))],
      activeId: state.activeCategoryId,
      ariaLabel: 'Danh mục thực đơn',
      onChange(id) {
        state.activeCategoryId = id;
        render();
      },
    });

    const searchEl = container.querySelector('#menuSearch');
    searchEl.addEventListener('input', (e) => {
      state.search = e.target.value;
      const pos = e.target.selectionStart;
      render();
      const restored = container.querySelector('#menuSearch');
      restored.focus();
      restored.setSelectionRange(pos, pos);
    });

    const productById = new Map();
    for (const c of state.menu) {
      for (const p of c.products) productById.set(p.id, p);
    }

    container.querySelectorAll('.add-product-btn').forEach((btn) => {
      btn.addEventListener('click', () => {
        const p = productById.get(Number(btn.dataset.pid));
        if (p) openCustomizeModal(p);
      });
    });

    const clearBtn = container.querySelector('#clearCartBtn');
    if (clearBtn) {
      clearBtn.addEventListener('click', () => {
        state.cart = [];
        state.preview = null;
        state.voucherError = null;
        render();
      });
    }

    container.querySelectorAll('.cart-dec').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const idx = Number(btn.dataset.idx);
        if (state.cart[idx].quantity > 1) {
          state.cart[idx].quantity -= 1;
        } else {
          state.cart.splice(idx, 1);
        }
        await refreshPreview();
      });
    });

    container.querySelectorAll('.cart-inc').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const idx = Number(btn.dataset.idx);
        if (state.cart[idx].quantity < 99) {
          state.cart[idx].quantity += 1;
          await refreshPreview();
        }
      });
    });

    container.querySelectorAll('.cart-del').forEach((btn) => {
      btn.addEventListener('click', async () => {
        state.cart.splice(Number(btn.dataset.idx), 1);
        await refreshPreview();
      });
    });

    const voucherInput = container.querySelector('#voucherInput');
    if (voucherInput) {
      voucherInput.addEventListener('input', (e) => {
        state.voucherCode = e.target.value;
      });
    }

    const applyVoucherBtn = container.querySelector('#applyVoucherBtn');
    if (applyVoucherBtn) {
      applyVoucherBtn.addEventListener('click', () => refreshPreview({ showVoucherToast: true }));
    }

    const checkoutBtn = container.querySelector('#checkoutBtn');
    if (checkoutBtn) {
      checkoutBtn.addEventListener('click', openPaymentModal);
    }
  }

  async function loadMenu() {
    state.loadingMenu = true;
    state.menuError = null;
    render();
    try {
      state.menu = await api.get('/menu');
      state.loadingMenu = false;
      render();
    } catch (err) {
      state.loadingMenu = false;
      state.menuError = err.message;
      render();
    }
  }

  loadMenu();
  return {
    reloadMenu: loadMenu,
    changeTable(nextTable) {
      table = nextTable;
      render();
    },
  };
}
