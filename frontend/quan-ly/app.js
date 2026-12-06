import { mountWorkforceSettings } from './workforce-settings.js';
import { api, requireAuth, roleHomePath } from '../shared/api.js';
import { mountManagerNavigation } from './navigation.js';
import { mountRevenueReport } from './revenue.js';
import { mountEmployees, mountSchedule, mountTemplateSettings } from './workforce.js';
import { mountStaffDirectory } from './staff.js';
import { mountOrderDetail, mountOrderList, mountVoucherList } from './management.js';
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
const requestedTab = new URLSearchParams(location.search).get('section');
let activeTab = ['ai', 'schedule', 'staff', 'settings'].includes(requestedTab) ? requestedTab : 'categories';
let productFilterCat = '';
let productFilterStatus = '';

function refreshTopbar() {
  const title = currentUser.role === 'admin' ? 'Quản lý hệ thống' : 'Quản lý quán';
  renderTopbar(topbarEl, currentUser, { title });
}

function bindStatusChange(button, { deactivate, action, name, message, save, reload }) {
  async function update(trigger, close, errorBox) {
    trigger.disabled = true;
    button.disabled = true;
    if (errorBox) errorBox.textContent = '';
    try {
      await save();
      if (trigger.isConnected) close?.();
      showToast(message);
      reload();
    } catch (error) {
      if (errorBox?.isConnected) errorBox.textContent = error.message;
      else showToast(error.message, 'error');
    } finally {
      trigger.disabled = false;
      button.disabled = false;
    }
  }

  button.addEventListener('click', () => {
    if (!deactivate) {
      update(button);
      return;
    }
    openModal({
      title: action + ' ' + name + '?',
      bodyHtml: `<div class="stack">
        <p class="field-error" role="alert"></p>
        <div class="row">
          <button type="button" data-abort class="btn-primary">Quay lại</button>
          <button type="button" data-confirm class="btn-danger">${escapeHtml(action)}</button>
        </div>
      </div>`,
      onMount(body, close) {
        body.querySelector('[data-abort]').addEventListener('click', close);
        const confirm = body.querySelector('[data-confirm]');
        const errorBox = body.querySelector('[role="alert"]');
        confirm.addEventListener('click', () => update(confirm, close, errorBox));
      },
    });
  });
}

/* ==================== ADMIN: QUẢN LÝ TÀI KHOẢN (D-04, D-64, D-69) ==================== */

async function renderAdminUsers() {
  renderState(appEl, { type: 'loading', message: 'Đang tải danh sách tài khoản...' });
  try {
    const users = await api.get('/users');
    appEl.innerHTML = `
      <section class="stack" aria-labelledby="admin-settings-title">
        <h1 id="admin-settings-title" class="settings-title">Cài đặt</h1>
        <div class="row-between">
          <h2 class="card-title settings-title">Tài khoản</h2>
          <button type="button" class="btn-primary" id="newUserBtn">+ Tạo tài khoản</button>
        </div>

        ${
          users.length === 0
            ? '<div class="state-box"><p>Chưa có tài khoản nào.</p></div>'
            : `<div class="table-wrap">
                <table class="data-table management-table" role="table">
                  <thead role="rowgroup">
                    <tr role="row">
                      <th scope="col" role="columnheader">Mã NV</th>
                      <th scope="col" role="columnheader">Tên đăng nhập</th>
                      <th scope="col" role="columnheader">Họ tên</th>
                      <th scope="col" role="columnheader">Vai trò</th>
                      <th scope="col" role="columnheader">Trạng thái</th>
                      <th scope="col" role="columnheader">Thao tác</th>
                    </tr>
                  </thead>
                  <tbody role="rowgroup">
                    ${users
                      .map(
                        (u) => `
                      <tr role="row">
                        <td role="cell" class="management-primary"><strong>${escapeHtml(u.staff_code)}</strong></td>
                        <td role="cell" data-label="Tên đăng nhập">${escapeHtml(u.username)}</td>
                        <td role="cell" data-label="Họ tên">${escapeHtml(u.full_name)}</td>
                        <td role="cell" data-label="Vai trò">${escapeHtml(roleLabel(u.role))}</td>
                        <td role="cell" data-label="Trạng thái"><span class="badge ${u.is_active ? 'badge-ok' : 'badge-danger'}">${u.is_active ? 'Hoạt động' : 'Đã khóa'}</span></td>
                        <td role="cell" class="management-action">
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
      </section>
    `;

    const userMap = new Map(users.map((u) => [u.id, u]));
    appEl.querySelector('#newUserBtn').addEventListener('click', () => openUserModal(null));
    appEl.querySelectorAll('.edit-user-btn').forEach((btn) => {
      btn.addEventListener('click', () => openUserModal(userMap.get(Number(btn.dataset.id))));
    });
    appEl.querySelectorAll('.toggle-user-btn').forEach((btn) => {
      if (btn.disabled) return;
      const u = userMap.get(Number(btn.dataset.id));
      bindStatusChange(btn, {
        deactivate: u.is_active,
        action: 'Khóa tài khoản',
        name: u.username,
        message: `Đã ${u.is_active ? 'khóa' : 'mở khóa'} tài khoản ${u.username}.`,
        save: () => api.patch(`/users/${u.id}`, { is_active: !u.is_active }),
        reload: renderAdminUsers,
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
    title: isEdit ? 'Chỉnh sửa tài khoản' : 'Tạo tài khoản nhân viên',
    bodyHtml: `
      <form id="userForm" class="stack">
        ${
          isEdit
            ? `<dl class="account-identity">
                <div><dt>Tên đăng nhập</dt><dd>${escapeHtml(user.username)}</dd></div>
                <div><dt>Mã nhân viên</dt><dd>${escapeHtml(user.staff_code)}</dd></div>
              </dl>`
            : `
          <div class="field" style="margin-bottom: 0;">
            <label for="uUsername">Tên đăng nhập (chữ thường, số, ., _)</label>
            <input id="uUsername" type="text" required maxlength="50" autocomplete="off" placeholder="ví dụ: phucvu.02">
          </div>
          <div class="field" style="margin-bottom: 0;">
            <label for="uStaffCode">Mã nhân viên</label>
            <input id="uStaffCode" type="text" required maxlength="20" placeholder="ví dụ: PV02">
          </div>`
        }
        <div class="field" style="margin-bottom: 0;">
          <label for="uFullName">Họ và tên</label>
          <input id="uFullName" type="text" required maxlength="100" value="${escapeHtml(user?.full_name || '')}">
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
          <input id="uPassword" type="password" autocomplete="new-password" minlength="6" maxlength="255" ${isEdit ? '' : 'required'}>
        </div>
        ${user?.id === currentUser.id ? '<p class="muted" data-role-change-note hidden>SmartCoffee sẽ mở màn hình theo vai trò mới của bạn sau khi lưu.</p>' : ''}
        <div id="userFormErr" class="field-error" role="alert"></div>
        <button type="submit" class="btn-primary">${isEdit ? 'Lưu thay đổi' : 'Tạo tài khoản'}</button>
      </form>
    `,
    onMount(body, close) {
      const form = body.querySelector('#userForm');
      const fullName = form.querySelector('#uFullName');
      const role = form.querySelector('#uRole');
      const roleNote = form.querySelector('[data-role-change-note]');
      const submit = form.querySelector('[type="submit"]');
      const errorBox = form.querySelector('#userFormErr');

      role.addEventListener('change', () => {
        if (roleNote) roleNote.hidden = role.value === currentUser.role;
      });

      form.addEventListener('submit', async (event) => {
        event.preventDefault();
        if (submit.disabled) return;
        errorBox.textContent = '';
        const name = fullName.value.trim();
        if (!name) {
          errorBox.textContent = 'Vui lòng nhập họ và tên.';
          fullName.focus();
          return;
        }

        submit.disabled = true;
        const password = form.querySelector('#uPassword').value;
        try {
          if (isEdit) {
            const changes = {};
            if (name !== user.full_name) changes.full_name = name;
            if (role.value !== user.role) changes.role = role.value;
            if (password !== '') changes.password = password;
            if (!Object.keys(changes).length) {
              close();
              return;
            }
            const updated = await api.patch(`/users/${user.id}`, changes);
            if (updated.id === currentUser.id) {
              if (updated.role !== 'admin') {
                location.replace(roleHomePath(updated.role));
                return;
              }
              currentUser = updated;
              refreshTopbar();
            }
            showToast('Đã cập nhật tài khoản.');
          } else {
            await api.post('/users', {
              username: form.querySelector('#uUsername').value.trim(),
              staff_code: form.querySelector('#uStaffCode').value.trim(),
              full_name: name,
              role: role.value,
              password,
            });
            showToast('Đã tạo tài khoản mới.');
          }
          if (body.isConnected) close();
          renderAdminUsers();
        } catch (error) {
          errorBox.textContent = Object.values(error.fields ?? {}).join(' ') || error.message;
        } finally {
          submit.disabled = false;
        }
      });
    },
  });
}

/* ==================== MANAGER: DANH MỤC, MÓN, KHU VỰC & BÀN, TRA CỨU ĐƠN ==================== */

function renderManagerShell() {
  appEl.innerHTML = '<div id="mgrTabsHost"></div><div id="mgrPanel"></div>';
  appEl.classList.add('manager-workspace');
  mountManagerNavigation(appEl.querySelector('#mgrTabsHost'), activeTab, (id) => {
    activeTab = id;
    const url = new URL(location.href);
    if (['ai','staff','schedule','settings'].includes(id)) url.searchParams.set('section', id);
    else url.searchParams.delete('section');
    history.replaceState(null, '', url);
    renderManagerPanel();
  });
  const menu = appEl.querySelector('.manager-menu');
  menu.querySelector('.menu-toggle .menu-label').textContent = 'SmartCoffee';
  const meta = topbarEl.querySelector('.topbar-meta');
  if (meta) menu.append(meta);
  topbarEl.hidden = true;
  renderManagerPanel();
}

function renderManagerPanel() {
  const panel = document.createElement('div');
  panel.className = 'stack';
  appEl.querySelector('#mgrPanel').replaceChildren(panel);
  if (activeTab === 'ai') {
    const frame=document.createElement('iframe');
    frame.src='./moki/index.html';
    frame.title='Trợ lý Moki';
    frame.style.cssText='border:0;width:100%;height:calc(100dvh - 80px);min-height:450px';
    panel.append(frame);
  } else if (activeTab === 'categories') loadCategories(panel);
  else if (activeTab === 'products') loadProducts(panel);
  else if (activeTab === 'tables') loadTablesAdmin(panel);
  else if (activeTab === 'vouchers') mountVoucherList(panel);
  else if (activeTab === 'revenue') mountRevenueReport(panel);
  else if (activeTab === 'staff') mountEmployees(panel);
  else if (activeTab === 'schedule') mountSchedule(panel);
  else if (activeTab === 'settings') {
    const groups = [
      {id:'templates', label:'Ca làm & lương'},
      {id:'counter', label:'Màn hình quầy'},
      {id:'accounts', label:'Tài khoản & bảo mật'},
    ];
    panel.innerHTML = `<nav class="settings-groups" aria-label="Nhóm cài đặt">${groups.map(group =>
      `<button type="button" data-group="${group.id}">${group.label}</button>`).join('')}</nav><div data-content class="settings-sections"></div>`;
    const content = panel.querySelector('[data-content]');
    function selectGroup(group) {
      for (const button of panel.querySelectorAll('[data-group]')) {
        const selected = button.dataset.group === group.id;
        button.setAttribute('aria-pressed', String(selected));
        button.classList.toggle('btn-primary', selected);
      }
      content.replaceChildren();
      if (group.id === 'templates') {
        const templates = document.createElement('div');
        content.append(templates);
        mountTemplateSettings(templates);
      }
      const settings = document.createElement('div');
      content.append(settings);
      mountWorkforceSettings(settings,group.id);
      if (group.id === 'accounts') {
        const directory = document.createElement('div');
        content.append(directory);
        mountStaffDirectory(directory, { editable:true });
      }
    }
    for (const group of groups) panel.querySelector(`[data-group="${group.id}"]`).onclick = () => selectGroup(group);
    selectGroup(groups[0]);
  }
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
                <table class="data-table management-table" role="table">
                  <thead role="rowgroup"><tr role="row"><th scope="col" role="columnheader">Tên danh mục</th><th scope="col" role="columnheader">Thứ tự</th><th scope="col" role="columnheader">Trạng thái</th><th scope="col" role="columnheader">Thao tác</th></tr></thead>
                  <tbody role="rowgroup">
                    ${categories
                      .map(
                        (c) => `
                      <tr role="row">
                        <td role="cell" class="management-primary"><strong>${escapeHtml(c.name)}</strong></td>
                        <td role="cell" data-label="Thứ tự">${c.sort_order}</td>
                        <td role="cell" data-label="Trạng thái"><span class="badge ${c.is_active ? 'badge-ok' : 'badge-muted'}">${c.is_active ? 'Đang bật' : 'Đã tắt'}</span></td>
                        <td role="cell" class="management-action">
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
    panel.querySelectorAll('.toggle-cat-btn').forEach((button) => {
      const category = map.get(Number(button.dataset.id));
      bindStatusChange(button, {
        deactivate: category.is_active,
        action: 'Tắt danh mục',
        name: category.name,
        message: `Đã ${category.is_active ? 'tắt' : 'bật lại'} danh mục ${category.name}.`,
        save: () => api.patch(`/categories/${category.id}`, { is_active: !category.is_active }),
        reload: () => loadCategories(panel),
      });
    });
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
    const categoryById = new Map(categories.map((category) => [category.id, category]));
    const statusMap = {
      available: ['Đang bán', 'badge-ok'],
      sold_out: ['Tạm hết', 'badge-warn'],
      discontinued: ['Ngừng bán', 'badge-danger'],
    };

    panel.innerHTML = `
      <section class="card stack">
        <div class="row-between">
          <h2 class="card-title" style="margin: 0;">Quản lý món</h2>
          ${categories.length
            ? '<button type="button" class="btn-primary" id="newProdBtn">+ Thêm món mới</button>'
            : '<button type="button" class="btn-primary" id="goToCategories">Đến danh mục</button>'}
        </div>
        ${categories.length ? '' : '<p class="muted">Tạo danh mục trước khi thêm món.</p>'}
        <div class="row">
          <select aria-label="Lọc theo danh mục" id="filterCat" style="max-width: 220px;">
            <option value="">Tất cả danh mục</option>
            ${categories
              .map((c) => `<option value="${c.id}" ${String(productFilterCat) === String(c.id) ? 'selected' : ''}>${escapeHtml(c.name)}</option>`)
              .join('')}
          </select>
          <select aria-label="Lọc theo trạng thái món" id="filterStatus" style="max-width: 220px;">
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
                <table class="data-table management-table" role="table">
                  <thead role="rowgroup">
                    <tr role="row"><th scope="col" role="columnheader">Tên món</th><th scope="col" role="columnheader">Danh mục</th><th scope="col" role="columnheader">Giá</th><th scope="col" role="columnheader">Tùy chỉnh</th><th scope="col" role="columnheader">Trạng thái</th><th scope="col" role="columnheader">Thao tác</th></tr>
                  </thead>
                  <tbody role="rowgroup">
                    ${products
                      .map((p) => {
                        const [label, cls] = statusMap[p.status] || [p.status, 'badge-muted'];
                        const category = categoryById.get(p.category_id);
                        const flags = [
                          p.has_sweetness ? 'Ngọt' : null,
                          p.has_bitterness ? 'Đắng' : null,
                          p.has_ice ? 'Đá' : null,
                        ]
                          .filter(Boolean)
                          .join(', ');
                        return `
                          <tr role="row">
                            <td role="cell" class="management-primary"><strong>${escapeHtml(p.name)}</strong></td>
                            <td role="cell" data-label="Danh mục">${escapeHtml(category?.name || '—')}</td>
                            <td role="cell" data-label="Giá">${formatVnd(p.price)}</td>
                            <td role="cell" data-label="Tùy chỉnh">${escapeHtml(flags || 'Không')}</td>
                            <td role="cell" data-label="Trạng thái"><div class="row">
                              <span class="badge ${cls}">${escapeHtml(label)}</span>
                              ${category?.is_active === false ? '<span class="badge badge-warn">Danh mục đang tắt</span>' : ''}
                            </div></td>
                            <td role="cell" class="management-action"><button type="button" class="btn-sm edit-prod-btn" data-id="${p.id}">Sửa</button></td>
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
    panel.querySelector('#goToCategories')?.addEventListener('click', () => {
      const tab = appEl.querySelector('[data-tab-id="categories"]');
      tab.focus();
      tab.click();
    });
    panel.querySelector('#newProdBtn')?.addEventListener('click', () => openProductModal(null, categories, panel));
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
      <form id="prodForm" class="stack">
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
          <input id="pName" type="text" required maxlength="100" value="${escapeHtml(product?.name || '')}">
        </div>
        <div class="field" style="margin-bottom: 0;">
          <label for="pPrice">Giá bán (VND)</label>
          <input id="pPrice" type="number" min="1" max="100000000" step="1" required aria-describedby="pPriceHint prodErr" value="${product?.price ?? 35000}">
          <small class="muted" id="pPriceHint">Nhập số nguyên từ 1 đến 100.000.000 đồng.</small>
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
        <div id="prodErr" class="field-error" role="alert"></div>
        <button type="submit" class="btn-primary">${isEdit ? 'Lưu thay đổi' : 'Thêm món'}</button>
      </form>
    `,
    onMount(body) {
      const form = body.querySelector('#prodForm');
      const priceInput = form.querySelector('#pPrice');
      const submit = form.querySelector('[type="submit"]');
      const errEl = body.querySelector('#prodErr');
      priceInput.addEventListener('invalid', () => {
        errEl.textContent = 'Giá bán phải là số nguyên từ 1 đến 100.000.000 đồng.';
        priceInput.setAttribute('aria-invalid', 'true');
      });
      priceInput.addEventListener('input', () => {
        errEl.textContent = '';
        priceInput.removeAttribute('aria-invalid');
      });
      form.addEventListener('submit', async (e) => {
        e.preventDefault();
        if (submit.disabled || !form.reportValidity()) return;
        errEl.textContent = '';
        submit.disabled = true;
        const payload = {
          category_id: Number.parseInt(body.querySelector('#pCat').value, 10),
          name: body.querySelector('#pName').value.trim(),
          price: priceInput.valueAsNumber,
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
          if (body.isConnected) closeModal();
          showToast(isEdit ? 'Đã cập nhật món.' : 'Đã thêm món mới.');
          loadProducts(panel);
        } catch (err) {
          const detail = err.fields && Object.keys(err.fields).length ? Object.values(err.fields).join(' ') : '';
          errEl.textContent = detail ? `${err.message} (${detail})` : err.message;
        } finally {
          submit.disabled = false;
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
          <h2 class="card-title" style="margin: 0;">Khu vực và bàn</h2>
          <div class="row">
            <button type="button" id="newAreaBtn">+ Thêm khu vực</button>
            <button type="button" class="btn-primary" id="newTableBtn" ${areas.length ? '' : 'disabled'}>+ Thêm bàn</button>
          </div>
        </div>
        ${
          areas.length === 0
            ? '<div class="state-box"><p>Thêm khu vực trước khi tạo bàn.</p></div>'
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
                                    <button type="button" class="btn-sm ${t.is_active ? 'btn-danger' : 'btn-primary'} toggle-table-btn" data-tid="${t.id}" ${occupied && t.is_active ? 'disabled' : ''}>
                                      ${t.is_active ? 'Tắt' : 'Bật lại'}
                                    </button>
                                  </div>
                                  ${occupied && t.is_active ? '<p class="muted">Đang có khách, chưa thể tắt bàn.</p>' : ''}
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
    panel.querySelectorAll('.toggle-table-btn:not(:disabled)').forEach((button) => {
      const table = tableMap.get(Number(button.dataset.tid));
      bindStatusChange(button, {
        deactivate: table.is_active,
        action: 'Tắt bàn',
        name: table.code,
        message: `Đã ${table.is_active ? 'tắt' : 'bật lại'} bàn ${table.code}.`,
        save: () => api.patch(`/tables/${table.id}`, { is_active: !table.is_active }),
        reload: () => loadTablesAdmin(panel),
      });
    });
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
      <h2 class="card-title" style="margin: 0;">Tra cứu theo ID đơn</h2>
      <form id="lookupForm" class="row">
        <input id="orderIdInput" aria-label="ID đơn" type="number" min="1" placeholder="Nhập ID đơn (ví dụ: 1, 2, 3)" style="max-width: 280px;" required>
        <button type="submit" class="btn-primary">Xem đơn</button>
      </form>
      <div id="orderResult"></div>
    </section>
  `;

  let requestVersion = 0;
  panel.querySelector('#lookupForm').addEventListener('submit', async (e) => {
    e.preventDefault();
    const id = panel.querySelector('#orderIdInput').value.trim();
    const out = panel.querySelector('#orderResult');
    if (!id) return;
    const version = ++requestVersion;
    renderState(out, { type: 'loading', message: 'Đang tải thông tin đơn...' });
    try {
      const order = await api.get(`/orders/${id}`);
      if (version === requestVersion) mountOrderDetail(out, order, orderDetailsHtml);
    } catch (err) {
      if (version === requestVersion) renderState(out, { type: 'error', message: err.message });
    }
  });
}

function orderDetailsHtml(order) {
  const refunds = order.transactions.filter((transaction) => transaction.type === 'refund')
    .reduce((sum, transaction) => sum + transaction.amount, 0);
  const extraCharges = order.transactions.filter((transaction) => transaction.type === 'extra_charge')
    .reduce((sum, transaction) => sum + transaction.amount, 0);
  const transactionLabels = { payment: 'Thanh toán', refund: 'Hoàn tiền', extra_charge: 'Thu thêm' };

  return `
        <div class="card stack order-detail">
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
            <table class="data-table management-table" role="table">
              <thead role="rowgroup"><tr role="row"><th scope="col" role="columnheader">Món</th><th scope="col" role="columnheader">SL</th><th scope="col" role="columnheader">Đơn giá</th><th scope="col" role="columnheader">Trạng thái</th><th scope="col" role="columnheader">Ghi chú / Lý do</th></tr></thead>
              <tbody role="rowgroup">
                ${order.items
                  .map(
                    (it) => `
                  <tr role="row">
                    <td role="cell" class="management-primary"><strong>${escapeHtml(it.product_name)}</strong><div class="muted">${escapeHtml(customizationText(it) || 'Mặc định')}</div></td>
                    <td role="cell" data-label="SL">${it.quantity}</td>
                    <td role="cell" data-label="Đơn giá">${formatVnd(it.unit_price)}</td>
                    <td role="cell" data-label="Trạng thái">${escapeHtml(orderItemStatusLabel(it.status))}</td>
                    <td role="cell" data-label="Ghi chú / Lý do">${escapeHtml(it.cancel_reason || it.note || '—')}</td>
                  </tr>`
                  )
                  .join('')}
              </tbody>
            </table>
          </div>
          <div class="summary-line"><span>Tạm tính</span><span>${formatVnd(order.subtotal)}</span></div>
          <div class="summary-line"><span>Giảm giá</span><span>-${formatVnd(order.discount)}</span></div>
          <div class="summary-line"><span>Tổng lúc thanh toán</span><span>${formatVnd(order.total)}</span></div>
          <div class="summary-line"><span>Đã hoàn</span><span>${formatVnd(refunds)}</span></div>
          <div class="summary-line"><span>Thu thêm</span><span>${formatVnd(extraCharges)}</span></div>
          <div class="summary-line summary-total"><span>Thực thu</span><span>${formatVnd(order.total + extraCharges - refunds)}</span></div>
          ${order.transactions.length ? `
            <section class="stack order-transactions">
              <h4>Lịch sử giao dịch</h4>
              <ul class="stack">
                ${order.transactions.map((transaction) => `
                  <li>
                    <div class="summary-line">
                      <strong>${transactionLabels[transaction.type]} · ${transaction.method === 'cash' ? 'Tiền mặt' : 'Chuyển khoản'}</strong>
                      <strong>${formatVnd(transaction.amount)}</strong>
                    </div>
                    <div class="muted">${escapeHtml(formatDateTime(transaction.created_at))} · ${escapeHtml(transaction.handled_by.full_name)} (${escapeHtml(transaction.handled_by.staff_code)})</div>
                    ${transaction.reason ? `<div>Lý do: ${escapeHtml(transaction.reason)}</div>` : ''}
                  </li>
                `).join('')}
              </ul>
            </section>` : ''}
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
