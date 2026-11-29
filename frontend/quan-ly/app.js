import { api, requireAuth } from '../shared/api.js';
import { mountSlidingTabs } from '../shared/lucian.js';
import { mountOrderList, mountVoucherList } from './management.js';
import {
  closeModal,
  customizationText,
  escapeHtml,
  formatDateTime,
  formatVnd,
  openModal,
  orderItemStatusLabel,
  renderState,
  renderTopbar,
  roleLabel,
  showToast,
} from '../shared/ui.js';

const topbarEl = document.querySelector('#topbar');
const appEl = document.querySelector('#app');

let currentUser = null;
let activeTab = 'categories';
let productFilterCat = '';
let productFilterStatus = '';

function refreshTopbar() {
  const title = currentUser.role === 'admin' ? 'Quản trị tài khoản' : 'Quản lý quán';
  renderTopbar(topbarEl, currentUser, { title });
}

/* ==================== ADMIN: QUẢN LÝ TÀI KHOẢN (D-04, D-64, D-69) ==================== */

async function renderAdminUsers() {
  renderState(appEl, { type: 'loading', message: 'Đang tải danh sách tài khoản...' });
  try {
    const users = await api.get('/users');
    appEl.innerHTML = `
      <div class="stack">
        <div class="row-between">
          <div>
            <h1 class="card-title" style="margin: 0;">Quản lý tài khoản nhân viên</h1>
            <div class="muted">Admin chỉ quản lý hệ thống, không tham gia bán hàng (D-04).</div>
          </div>
          <button type="button" class="btn-primary" id="newUserBtn">+ Tạo tài khoản</button>
        </div>

        ${
          users.length === 0
            ? '<div class="state-box"><p>Chưa có tài khoản nào.</p></div>'
            : `<div class="table-wrap">
                <table class="data-table">
                  <thead>
                    <tr>
                      <th>Mã NV</th>
                      <th>Tên đăng nhập</th>
                      <th>Họ tên</th>
                      <th>Vai trò</th>
                      <th>Trạng thái</th>
                      <th>Thao tác</th>
                    </tr>
                  </thead>
                  <tbody>
                    ${users
                      .map(
                        (u) => `
                      <tr>
                        <td><strong>${escapeHtml(u.staff_code)}</strong></td>
                        <td>${escapeHtml(u.username)}</td>
                        <td>${escapeHtml(u.full_name)}</td>
                        <td>${escapeHtml(roleLabel(u.role))}</td>
                        <td><span class="badge ${u.is_active ? 'badge-ok' : 'badge-danger'}">${u.is_active ? 'Hoạt động' : 'Đã khóa'}</span></td>
                        <td>
                          <div class="row">
                            <button type="button" class="btn-sm edit-user-btn" data-id="${u.id}">Sửa</button>
                            <button type="button" class="btn-sm ${u.is_active ? 'btn-danger' : ''} toggle-user-btn" data-id="${u.id}" ${u.id === currentUser.id ? 'disabled' : ''}>
                              ${u.is_active ? 'Khóa' : 'Mở khóa'}
                            </button>
                          </div>
                        </td>
                      </tr>`
                      )
                      .join('')}
                  </tbody>
                </table>
              </div>`
        }
      </div>
    `;

    const userMap = new Map(users.map((u) => [u.id, u]));
    appEl.querySelector('#newUserBtn').addEventListener('click', () => openUserModal(null));
    appEl.querySelectorAll('.edit-user-btn').forEach((btn) => {
      btn.addEventListener('click', () => openUserModal(userMap.get(Number(btn.dataset.id))));
    });
    appEl.querySelectorAll('.toggle-user-btn').forEach((btn) => {
      btn.addEventListener('click', async () => {
        const u = userMap.get(Number(btn.dataset.id));
        try {
          await api.patch(`/users/${u.id}`, { is_active: !u.is_active });
          showToast(`Đã ${u.is_active ? 'khóa' : 'mở khóa'} tài khoản ${u.username}`);
          renderAdminUsers();
        } catch (err) {
          showToast(err.message, 'error');
        }
      });
    });
  } catch (err) {
    renderState(appEl, {
      type: 'error',
      message: err.message,
      actionLabel: 'Thử lại',
      onAction: renderAdminUsers,
    });
  }
}

function openUserModal(user) {
  const isEdit = user !== null;
  openModal({
    title: isEdit ? `Cập nhật tài khoản · ${user.username}` : 'Tạo tài khoản nhân viên',
    bodyHtml: `
      <form id="userForm" class="stack" novalidate>
        ${
          !isEdit
            ? `
          <div class="field" style="margin-bottom: 0;">
            <label for="uUsername">Tên đăng nhập (chữ thường, số, ., _)</label>
            <input id="uUsername" type="text" required placeholder="ví dụ: phucvu.02">
          </div>
          <div class="field" style="margin-bottom: 0;">
            <label for="uStaffCode">Mã nhân viên</label>
            <input id="uStaffCode" type="text" required placeholder="ví dụ: PV02">
          </div>`
            : ''
        }
        <div class="field" style="margin-bottom: 0;">
          <label for="uFullName">Họ và tên</label>
          <input id="uFullName" type="text" required value="${escapeHtml(user?.full_name || '')}">
        </div>
        <div class="field" style="margin-bottom: 0;">
          <label for="uRole">Vai trò</label>
          <select id="uRole">
            ${['waiter', 'cashier', 'barista', 'manager', 'admin']
              .map((r) => `<option value="${r}" ${user?.role === r ? 'selected' : ''}>${escapeHtml(roleLabel(r))}</option>`)
              .join('')}
          </select>
        </div>
        <div class="field" style="margin-bottom: 0;">
          <label for="uPassword">${isEdit ? 'Mật khẩu mới (để trống nếu giữ nguyên)' : 'Mật khẩu (tối thiểu 6 ký tự)'}</label>
          <input id="uPassword" type="password" ${isEdit ? '' : 'required'}>
        </div>
        <div id="userFormErr" class="field-error"></div>
        <button type="submit" class="btn-primary">${isEdit ? 'Lưu thay đổi' : 'Tạo tài khoản'}</button>
      </form>
    `,
    onMount(body) {
      body.querySelector('#userForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const errEl = body.querySelector('#userFormErr');
        errEl.textContent = '';
        try {
          if (isEdit) {
            const payload = {
              full_name: body.querySelector('#uFullName').value.trim(),
              role: body.querySelector('#uRole').value,
            };
            const pw = body.querySelector('#uPassword').value;
            if (pw !== '') payload.password = pw;
            await api.patch(`/users/${user.id}`, payload);
            showToast('Đã cập nhật tài khoản.');
          } else {
            await api.post('/users', {
              username: body.querySelector('#uUsername').value.trim(),
              staff_code: body.querySelector('#uStaffCode').value.trim(),
              full_name: body.querySelector('#uFullName').value.trim(),
              role: body.querySelector('#uRole').value,
              password: body.querySelector('#uPassword').value,
            });
            showToast('Đã tạo tài khoản mới.');
          }
          closeModal();
          renderAdminUsers();
        } catch (err) {
          const detail = err.fields && Object.keys(err.fields).length ? Object.values(err.fields).join(' ') : '';
          errEl.textContent = detail ? `${err.message} (${detail})` : err.message;
        }
      });
    },
  });
}

/* ==================== MANAGER: DANH MỤC, MÓN, KHU VỰC & BÀN, TRA CỨU ĐƠN ==================== */

function renderManagerShell() {
  appEl.innerHTML = `
    <div class="stack">
      <div id="mgrTabsHost"></div>
      <div id="mgrPanel"></div>
    </div>
  `;

  mountSlidingTabs(appEl.querySelector('#mgrTabsHost'), {
    tabs: [
      { id: 'categories', label: 'Danh mục' },
      { id: 'products', label: 'Thực đơn món' },
      { id: 'tables', label: 'Khu vực & Bàn' },
      { id: 'orders', label: 'Đơn hàng' },
      { id: 'vouchers', label: 'Voucher' },
    ],
    activeId: activeTab,
    ariaLabel: 'Chức năng quản lý',
    onChange(id) {
      activeTab = id;
      renderManagerPanel();
    },
  });

  renderManagerPanel();
}

function renderManagerPanel() {
  const panel = document.createElement('div');
  panel.className = 'stack';
  appEl.querySelector('#mgrPanel').replaceChildren(panel);
  if (activeTab === 'categories') loadCategories(panel);
  else if (activeTab === 'products') loadProducts(panel);
  else if (activeTab === 'tables') loadTablesAdmin(panel);
  else if (activeTab === 'vouchers') mountVoucherList(panel);
  else {
    const list = document.createElement('div');
    const lookup = document.createElement('div');
    panel.append(list, lookup);
    mountOrderList(list, orderDetailsHtml);
    renderOrderLookup(lookup);
  }
}

async function loadCategories(panel) {
  renderState(panel, { type: 'loading', message: 'Đang tải danh mục...' });
  try {
    const categories = await api.get('/categories');
    panel.innerHTML = `
      <section class="card stack">
        <div class="row-between">
          <h2 class="card-title" style="margin: 0;">Danh mục món</h2>
          <button type="button" class="btn-primary" id="newCatBtn">+ Thêm danh mục</button>
        </div>
        ${
          categories.length === 0
            ? '<div class="state-box"><p>Chưa có danh mục nào.</p></div>'
            : `<div class="table-wrap">
                <table class="data-table">
                  <thead><tr><th>Tên danh mục</th><th>Thứ tự</th><th>Trạng thái</th><th>Thao tác</th></tr></thead>
                  <tbody>
                    ${categories
                      .map(
                        (c) => `
                      <tr>
                        <td><strong>${escapeHtml(c.name)}</strong></td>
                        <td>${c.sort_order}</td>
                        <td><span class="badge ${c.is_active ? 'badge-ok' : 'badge-muted'}">${c.is_active ? 'Đang bật' : 'Đã tắt'}</span></td>
                        <td>
                          <div class="row">
                            <button type="button" class="btn-sm edit-cat-btn" data-id="${c.id}">Sửa</button>
                            <button type="button" class="btn-sm toggle-cat-btn" data-id="${c.id}">${c.is_active ? 'Tắt' : 'Bật lại'}</button>
                          </div>
                        </td>
                      </tr>`
                      )
                      .join('')}
                  </tbody>
                </table>
              </div>`
        }
      </section>
    `;
    const map = new Map(categories.map((c) => [c.id, c]));
    panel.querySelector('#newCatBtn').addEventListener('click', () => openCategoryModal(null, panel));
    panel.querySelectorAll('.edit-cat-btn').forEach((b) =>
      b.addEventListener('click', () => openCategoryModal(map.get(Number(b.dataset.id)), panel))
    );
    panel.querySelectorAll('.toggle-cat-btn').forEach((b) =>
      b.addEventListener('click', async () => {
        const c = map.get(Number(b.dataset.id));
        try {
          await api.patch(`/categories/${c.id}`, { is_active: !c.is_active });
          showToast(`Đã cập nhật danh mục ${c.name}`);
          loadCategories(panel);
        } catch (err) {
          showToast(err.message, 'error');
        }
      })
    );
  } catch (err) {
    renderState(panel, { type: 'error', message: err.message, actionLabel: 'Thử lại', onAction: () => loadCategories(panel) });
  }
}

function openCategoryModal(cat, panel) {
  const isEdit = cat !== null;
  openModal({
    title: isEdit ? `Sửa danh mục · ${cat.name}` : 'Thêm danh mục mới',
    bodyHtml: `
      <form id="catForm" class="stack" novalidate>
        <div class="field" style="margin-bottom: 0;">
          <label for="catName">Tên danh mục</label>
          <input id="catName" type="text" required value="${escapeHtml(cat?.name || '')}">
        </div>
        <div class="field" style="margin-bottom: 0;">
          <label for="catSort">Thứ tự hiển thị</label>
          <input id="catSort" type="number" min="0" value="${cat?.sort_order ?? 0}">
        </div>
        <div id="catErr" class="field-error"></div>
        <button type="submit" class="btn-primary">${isEdit ? 'Lưu thay đổi' : 'Thêm danh mục'}</button>
      </form>
    `,
    onMount(body) {
      body.querySelector('#catForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const errEl = body.querySelector('#catErr');
        errEl.textContent = '';
        const payload = {
          name: body.querySelector('#catName').value.trim(),
          sort_order: Number.parseInt(body.querySelector('#catSort').value || '0', 10),
        };
        try {
          if (isEdit) await api.patch(`/categories/${cat.id}`, payload);
          else await api.post('/categories', payload);
          closeModal();
          showToast(isEdit ? 'Đã sửa danh mục.' : 'Đã thêm danh mục.');
          loadCategories(panel);
        } catch (err) {
          errEl.textContent = err.message;
        }
      });
    },
  });
}

async function loadProducts(panel) {
  renderState(panel, { type: 'loading', message: 'Đang tải thực đơn...' });
  try {
    const qs = new URLSearchParams();
    if (productFilterCat) qs.set('category_id', productFilterCat);
    if (productFilterStatus) qs.set('status', productFilterStatus);
    const [categories, products] = await Promise.all([
      api.get('/categories'),
      api.get(`/products${qs.toString() ? '?' + qs.toString() : ''}`),
    ]);
    const catName = new Map(categories.map((c) => [c.id, c.name]));
    const statusMap = {
      available: ['Đang bán', 'badge-ok'],
      sold_out: ['Tạm hết', 'badge-warn'],
      discontinued: ['Ngừng bán', 'badge-danger'],
    };

    panel.innerHTML = `
      <section class="card stack">
        <div class="row-between">
          <h2 class="card-title" style="margin: 0;">Quản lý món</h2>
          <button type="button" class="btn-primary" id="newProdBtn">+ Thêm món mới</button>
        </div>
        <div class="row">
          <select id="filterCat" style="max-width: 220px;">
            <option value="">Tất cả danh mục</option>
            ${categories
              .map((c) => `<option value="${c.id}" ${String(productFilterCat) === String(c.id) ? 'selected' : ''}>${escapeHtml(c.name)}</option>`)
              .join('')}
          </select>
          <select id="filterStatus" style="max-width: 220px;">
            <option value="">Tất cả trạng thái</option>
            <option value="available" ${productFilterStatus === 'available' ? 'selected' : ''}>Đang bán</option>
            <option value="sold_out" ${productFilterStatus === 'sold_out' ? 'selected' : ''}>Tạm hết</option>
            <option value="discontinued" ${productFilterStatus === 'discontinued' ? 'selected' : ''}>Ngừng bán</option>
          </select>
        </div>
        ${
          products.length === 0
            ? '<div class="state-box"><p>Không có món nào khớp bộ lọc.</p></div>'
            : `<div class="table-wrap">
                <table class="data-table">
                  <thead>
                    <tr><th>Tên món</th><th>Danh mục</th><th>Giá</th><th>Tùy chỉnh</th><th>Trạng thái</th><th>Thao tác</th></tr>
                  </thead>
                  <tbody>
                    ${products
                      .map((p) => {
                        const [label, cls] = statusMap[p.status] || [p.status, 'badge-muted'];
                        const flags = [
                          p.has_sweetness ? 'Ngọt' : null,
                          p.has_bitterness ? 'Đắng' : null,
                          p.has_ice ? 'Đá' : null,
                        ]
                          .filter(Boolean)
                          .join(', ');
                        return `
                          <tr>
                            <td><strong>${escapeHtml(p.name)}</strong></td>
                            <td>${escapeHtml(catName.get(p.category_id) || '')}</td>
                            <td>${formatVnd(p.price)}</td>
                            <td>${escapeHtml(flags || 'Không')}</td>
                            <td><span class="badge ${cls}">${label}</span></td>
                            <td><button type="button" class="btn-sm edit-prod-btn" data-id="${p.id}">Sửa</button></td>
                          </tr>`;
                      })
                      .join('')}
                  </tbody>
                </table>
              </div>`
        }
      </section>
    `;

    panel.querySelector('#filterCat').addEventListener('change', (e) => {
      productFilterCat = e.target.value;
      loadProducts(panel);
    });
    panel.querySelector('#filterStatus').addEventListener('change', (e) => {
      productFilterStatus = e.target.value;
      loadProducts(panel);
    });
    const prodMap = new Map(products.map((p) => [p.id, p]));
    panel.querySelector('#newProdBtn').addEventListener('click', () => openProductModal(null, categories, panel));
    panel.querySelectorAll('.edit-prod-btn').forEach((b) =>
      b.addEventListener('click', () => openProductModal(prodMap.get(Number(b.dataset.id)), categories, panel))
    );
  } catch (err) {
    renderState(panel, { type: 'error', message: err.message, actionLabel: 'Thử lại', onAction: () => loadProducts(panel) });
  }
}

function openProductModal(product, categories, panel) {
  const isEdit = product !== null;
  openModal({
    title: isEdit ? `Sửa món · ${product.name}` : 'Thêm món mới',
    bodyHtml: `
      <form id="prodForm" class="stack" novalidate>
        <div class="field" style="margin-bottom: 0;">
          <label for="pCat">Danh mục</label>
          <select id="pCat">
            ${categories
              .map((c) => `<option value="${c.id}" ${product?.category_id === c.id ? 'selected' : ''}>${escapeHtml(c.name)}</option>`)
              .join('')}
          </select>
        </div>
        <div class="field" style="margin-bottom: 0;">
          <label for="pName">Tên món</label>
          <input id="pName" type="text" required value="${escapeHtml(product?.name || '')}">
        </div>
        <div class="field" style="margin-bottom: 0;">
          <label for="pPrice">Giá bán (VND)</label>
          <input id="pPrice" type="number" min="1" step="1000" required value="${product?.price ?? 35000}">
        </div>
        <div class="field" style="margin-bottom: 0;">
          <label for="pDesc">Mô tả (tùy chọn)</label>
          <input id="pDesc" type="text" maxlength="255" value="${escapeHtml(product?.description || '')}">
        </div>
        ${
          isEdit
            ? `
          <div class="field" style="margin-bottom: 0;">
            <label for="pStatus">Trạng thái</label>
            <select id="pStatus">
              <option value="available" ${product.status === 'available' ? 'selected' : ''}>Đang bán</option>
              <option value="sold_out" ${product.status === 'sold_out' ? 'selected' : ''}>Tạm hết</option>
              <option value="discontinued" ${product.status === 'discontinued' ? 'selected' : ''}>Ngừng bán</option>
            </select>
          </div>`
            : ''
        }
        <div>
          <label class="checkbox-row"><input type="checkbox" id="pSweet" ${product ? (product.has_sweetness ? 'checked' : '') : 'checked'}> Cho tùy chỉnh độ ngọt</label>
          <label class="checkbox-row"><input type="checkbox" id="pBitter" ${product ? (product.has_bitterness ? 'checked' : '') : 'checked'}> Cho tùy chỉnh độ đắng</label>
          <label class="checkbox-row"><input type="checkbox" id="pIce" ${product ? (product.has_ice ? 'checked' : '') : 'checked'}> Cho tùy chỉnh mức đá</label>
        </div>
        <div id="prodErr" class="field-error"></div>
        <button type="submit" class="btn-primary">${isEdit ? 'Lưu thay đổi' : 'Thêm món'}</button>
      </form>
    `,
    onMount(body) {
      body.querySelector('#prodForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const errEl = body.querySelector('#prodErr');
        errEl.textContent = '';
        const payload = {
          category_id: Number.parseInt(body.querySelector('#pCat').value, 10),
          name: body.querySelector('#pName').value.trim(),
          price: Number.parseInt(body.querySelector('#pPrice').value || '0', 10),
          description: body.querySelector('#pDesc').value.trim() || null,
          has_sweetness: body.querySelector('#pSweet').checked,
          has_bitterness: body.querySelector('#pBitter').checked,
          has_ice: body.querySelector('#pIce').checked,
        };
        if (isEdit) {
          payload.status = body.querySelector('#pStatus').value;
        }
        try {
          if (isEdit) await api.patch(`/products/${product.id}`, payload);
          else await api.post('/products', payload);
          closeModal();
          showToast(isEdit ? 'Đã cập nhật món.' : 'Đã thêm món mới.');
          loadProducts(panel);
        } catch (err) {
          const detail = err.fields && Object.keys(err.fields).length ? Object.values(err.fields).join(' ') : '';
          errEl.textContent = detail ? `${err.message} (${detail})` : err.message;
        }
      });
    },
  });
}

async function loadTablesAdmin(panel) {
  renderState(panel, { type: 'loading', message: 'Đang tải khu vực và bàn...' });
  try {
    const areas = await api.get('/tables?include_inactive=1');
    panel.innerHTML = `
      <div class="stack">
        <div class="row-between">
          <h2 class="card-title" style="margin: 0;">Khu vực & Bàn (gồm cả bàn đã tắt · D-67)</h2>
          <div class="row">
            <button type="button" id="newAreaBtn">+ Thêm khu vực</button>
            <button type="button" class="btn-primary" id="newTableBtn">+ Thêm bàn</button>
          </div>
        </div>
        ${
          areas.length === 0
            ? '<div class="state-box"><p>Chưa có khu vực bàn nào.</p></div>'
            : areas
                .map(
                  (area) => `
                <section class="card stack">
                  <div class="row-between">
                    <div>
                      <strong>${escapeHtml(area.name)}</strong>
                      <span class="muted"> · Thứ tự: ${area.sort_order ?? 0}</span>
                    </div>
                    <button type="button" class="btn-sm edit-area-btn" data-id="${area.id}">Sửa khu vực</button>
                  </div>
                  ${
                    area.tables.length === 0
                      ? '<div class="muted">Khu vực chưa có bàn nào.</div>'
                      : `<div class="table-grid">
                          ${area.tables
                            .map((t) => {
                              const occupied = t.status === 'occupied';
                              return `
                                <div class="dining-card ${occupied ? 'occupied' : ''} ${t.is_active ? '' : 'inactive'}">
                                  <div class="row-between">
                                    <span class="dining-code">${escapeHtml(t.code)}</span>
                                    <span class="badge ${t.is_active ? 'badge-ok' : 'badge-muted'}">${t.is_active ? 'Bật' : 'Đã tắt'}</span>
                                  </div>
                                  <div class="muted">Thứ tự: ${t.sort_order ?? 0} · ${occupied ? 'Có khách' : 'Trống'}</div>
                                  <div class="row">
                                    <button type="button" class="btn-sm edit-table-btn" data-aid="${area.id}" data-tid="${t.id}">Sửa</button>
                                    ${occupied ? `<button type="button" class="btn-sm table-orders-btn" data-tid="${t.id}">Xem đơn của bàn</button>` : ''}
                                    <button type="button" class="btn-sm ${t.is_active ? 'btn-danger' : 'btn-primary'} toggle-table-btn" data-tid="${t.id}">
                                      ${t.is_active ? 'Tắt' : 'Bật lại'}
                                    </button>
                                  </div>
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

    const areaMap = new Map(areas.map((a) => [a.id, a]));
    const tableMap = new Map();
    for (const a of areas) {
      for (const t of a.tables) tableMap.set(t.id, { ...t, area_id: a.id });
    }

    panel.querySelector('#newAreaBtn').addEventListener('click', () => openAreaModal(null, panel));
    panel.querySelector('#newTableBtn').addEventListener('click', () => openTableModal(null, areas, panel));
    panel.querySelectorAll('.edit-area-btn').forEach((b) =>
      b.addEventListener('click', () => openAreaModal(areaMap.get(Number(b.dataset.id)), panel))
    );
    panel.querySelectorAll('.edit-table-btn').forEach((b) =>
      b.addEventListener('click', () => openTableModal(tableMap.get(Number(b.dataset.tid)), areas, panel))
    );
    panel.querySelectorAll('.table-orders-btn').forEach((button) =>
      button.addEventListener('click', () => openTableOrders(tableMap.get(Number(button.dataset.tid))))
    );
    panel.querySelectorAll('.toggle-table-btn').forEach((b) =>
      b.addEventListener('click', async () => {
        const t = tableMap.get(Number(b.dataset.tid));
        try {
          await api.patch(`/tables/${t.id}`, { is_active: !t.is_active });
          showToast(`Đã ${t.is_active ? 'tắt' : 'bật lại'} bàn ${t.code}`);
          loadTablesAdmin(panel);
        } catch (err) {
          showToast(err.message, 'error');
        }
      })
    );
  } catch (err) {
    renderState(panel, { type: 'error', message: err.message, actionLabel: 'Thử lại', onAction: () => loadTablesAdmin(panel) });
  }
}

function openAreaModal(area, panel) {
  const isEdit = area !== null;
  openModal({
    title: isEdit ? `Sửa khu vực · ${area.name}` : 'Thêm khu vực bàn',
    bodyHtml: `
      <form id="areaForm" class="stack" novalidate>
        <div class="field" style="margin-bottom: 0;">
          <label for="areaName">Tên khu vực</label>
          <input id="areaName" type="text" required value="${escapeHtml(area?.name || '')}">
        </div>
        <div class="field" style="margin-bottom: 0;">
          <label for="areaSort">Thứ tự</label>
          <input id="areaSort" type="number" min="0" value="${area?.sort_order ?? 0}">
        </div>
        <div id="areaErr" class="field-error"></div>
        <button type="submit" class="btn-primary">${isEdit ? 'Lưu thay đổi' : 'Thêm khu vực'}</button>
      </form>
    `,
    onMount(body) {
      body.querySelector('#areaForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const errEl = body.querySelector('#areaErr');
        errEl.textContent = '';
        const payload = {
          name: body.querySelector('#areaName').value.trim(),
          sort_order: Number.parseInt(body.querySelector('#areaSort').value || '0', 10),
        };
        try {
          if (isEdit) await api.patch(`/table-areas/${area.id}`, payload);
          else await api.post('/table-areas', payload);
          closeModal();
          showToast(isEdit ? 'Đã sửa khu vực.' : 'Đã thêm khu vực.');
          loadTablesAdmin(panel);
        } catch (err) {
          errEl.textContent = err.message;
        }
      });
    },
  });
}

function openTableModal(table, areas, panel) {
  const isEdit = table !== null;
  openModal({
    title: isEdit ? `Sửa bàn · ${table.code}` : 'Thêm bàn mới',
    bodyHtml: `
      <form id="tableForm" class="stack" novalidate>
        <div class="field" style="margin-bottom: 0;">
          <label for="tArea">Khu vực</label>
          <select id="tArea">
            ${areas
              .map((a) => `<option value="${a.id}" ${table?.area_id === a.id ? 'selected' : ''}>${escapeHtml(a.name)}</option>`)
              .join('')}
          </select>
        </div>
        <div class="field" style="margin-bottom: 0;">
          <label for="tCode">Mã bàn</label>
          <input id="tCode" type="text" maxlength="10" required value="${escapeHtml(table?.code || '')}" placeholder="Ví dụ: B05">
        </div>
        <div class="field" style="margin-bottom: 0;">
          <label for="tSort">Thứ tự</label>
          <input id="tSort" type="number" min="0" value="${table?.sort_order ?? 0}">
        </div>
        <div id="tableErr" class="field-error"></div>
        <button type="submit" class="btn-primary">${isEdit ? 'Lưu thay đổi' : 'Thêm bàn'}</button>
      </form>
    `,
    onMount(body) {
      body.querySelector('#tableForm').addEventListener('submit', async (e) => {
        e.preventDefault();
        const errEl = body.querySelector('#tableErr');
        errEl.textContent = '';
        const payload = {
          area_id: Number.parseInt(body.querySelector('#tArea').value, 10),
          code: body.querySelector('#tCode').value.trim(),
          sort_order: Number.parseInt(body.querySelector('#tSort').value || '0', 10),
        };
        try {
          if (isEdit) await api.patch(`/tables/${table.id}`, payload);
          else await api.post('/tables', payload);
          closeModal();
          showToast(isEdit ? 'Đã sửa bàn.' : 'Đã thêm bàn.');
          loadTablesAdmin(panel);
        } catch (err) {
          errEl.textContent = err.message;
        }
      });
    },
  });
}

function openTableOrders(table) {
  openModal({
    title: `Đơn của bàn ${table.code}`,
    bodyHtml: '',
    async onMount(body) {
      renderState(body, { type: 'loading', message: 'Đang tải đơn của bàn...' });
      try {
        const { orders } = await api.get(`/tables/${table.id}/orders`);
        if (orders.length === 0) {
          renderState(body, { type: 'empty', message: 'Bàn chưa có đơn trong lượt khách này.' });
          return;
        }
        body.innerHTML = `<div class="stack">${orders.map(orderDetailsHtml).join('')}</div>`;
      } catch (err) {
        renderState(body, { type: 'error', message: err.message, actionLabel: 'Thử lại', onAction: () => openTableOrders(table) });
      }
    },
  });
}

function renderOrderLookup(panel) {
  panel.innerHTML = `
    <section class="card stack">
      <h2 class="card-title" style="margin: 0;">Tra cứu chi tiết đơn hàng (theo ID)</h2>
      <form id="lookupForm" class="row">
        <input id="orderIdInput" type="number" min="1" placeholder="Nhập ID đơn (ví dụ: 1, 2, 3)" style="max-width: 280px;" required>
        <button type="submit" class="btn-primary">Xem đơn</button>
      </form>
      <div id="orderResult"></div>
    </section>
  `;

  panel.querySelector('#lookupForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const id = panel.querySelector('#orderIdInput').value.trim();
    const out = panel.querySelector('#orderResult');
    if (!id) return;
    renderState(out, { type: 'loading', message: 'Đang tải thông tin đơn...' });
    try {
      const order = await api.get(`/orders/${id}`);
      out.innerHTML = orderDetailsHtml(order);
    } catch (err) {
      renderState(out, { type: 'error', message: err.message });
    }
  });
}

function orderDetailsHtml(order) {
  return `
        <div class="card stack" style="background: var(--surface); box-shadow: none;">
          <div class="row-between">
            <strong>${escapeHtml(order.code)} · ${order.table ? `Bàn ${escapeHtml(order.table.code)}` : 'Mang đi'}</strong>
            <span class="badge ${order.status === 'paid' ? 'badge-ok' : 'badge-danger'}">${order.status === 'paid' ? 'Đã thanh toán' : 'Đã hủy'}</span>
          </div>
          <div class="muted">Hóa đơn: ${escapeHtml(order.invoice_no || '—')} · Lúc ${escapeHtml(formatDateTime(order.paid_at))}</div>
          ${order.status === 'cancelled' ? `<div class="notice-danger">
            <strong>Lý do hủy: </strong>${escapeHtml(order.cancel_reason)}
            <div>${escapeHtml(order.cancelled_by)} · ${escapeHtml(formatDateTime(order.cancelled_at))}</div>
          </div>` : ''}
          <div class="table-wrap">
            <table class="data-table">
              <thead><tr><th>Món</th><th>SL</th><th>Đơn giá</th><th>Trạng thái</th><th>Ghi chú / Lý do</th></tr></thead>
              <tbody>
                ${order.items
                  .map(
                    (it) => `
                  <tr>
                    <td><strong>${escapeHtml(it.product_name)}</strong><div class="muted">${escapeHtml(customizationText(it) || 'Mặc định')}</div></td>
                    <td>${it.quantity}</td>
                    <td>${formatVnd(it.unit_price)}</td>
                    <td>${escapeHtml(orderItemStatusLabel(it.status))}</td>
                    <td>${escapeHtml(it.cancel_reason || it.note || '—')}</td>
                  </tr>`
                  )
                  .join('')}
              </tbody>
            </table>
          </div>
          <div class="summary-line"><span>Tạm tính</span><span>${formatVnd(order.subtotal)}</span></div>
          <div class="summary-line"><span>Giảm giá</span><span>-${formatVnd(order.discount)}</span></div>
          <div class="summary-line summary-total"><span>Tổng đơn</span><span>${formatVnd(order.total)}</span></div>
        </div>
  `;
}

currentUser = await requireAuth(['manager', 'admin']);
if (currentUser) {
  refreshTopbar();
  if (currentUser.role === 'admin') {
    renderAdminUsers();
  } else {
    renderManagerShell();
  }
}
