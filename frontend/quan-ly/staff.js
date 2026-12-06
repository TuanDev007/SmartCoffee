import { api } from '../shared/api.js';
import { escapeHtml, openModal, renderState, roleLabel, showToast } from '../shared/ui.js';

const staffRoles = ['cashier', 'waiter', 'barista'];

function searchText(value) {
  return value.normalize('NFD').replace(/\p{M}/gu, '').toLocaleLowerCase('vi')
    .replaceAll('đ', 'd').trim().replace(/\s+/g, ' ');
}

export function mountStaffDirectory(panel, { editable = false } = {}) {
  panel.innerHTML = `
    <section class="card stack">
      <div class="row-between">
        <h2 class="card-title settings-title">${editable ? 'Tài khoản nhân viên' : 'Nhân viên trong quán'}</h2>
        <button type="button" data-refresh-staff>Làm mới</button>
      </div>
      ${editable ? '<p class="muted settings-title">Chỉnh sửa họ tên của thu ngân, phục vụ và pha chế.</p>' : ''}
      <form class="row staff-filters" role="search" aria-label="Tìm nhân viên">
        <label class="stack staff-search">
          Tìm nhân viên
          <input type="search" name="query" placeholder="Nhập họ tên hoặc mã nhân viên">
        </label>
        <label class="stack">
          Bộ phận
          <select name="role">
            <option value="">Tất cả bộ phận</option>
            ${staffRoles.map((role) => `<option value="${role}">${escapeHtml(roleLabel(role))}</option>`).join('')}
          </select>
        </label>
        <label class="stack">
          Trạng thái tài khoản
          <select name="status">
            <option value="">Tất cả trạng thái</option>
            <option value="active">Được phép đăng nhập</option>
            <option value="locked">Đã khóa</option>
          </select>
        </label>
      </form>
      <p class="muted staff-count" data-staff-count role="status"></p>
      <div data-staff-list></div>
    </section>`;

  const form = panel.querySelector('form');
  const refresh = panel.querySelector('[data-refresh-staff]');
  const count = panel.querySelector('[data-staff-count]');
  const list = panel.querySelector('[data-staff-list]');
  let staff = null;

  function renderStaff() {
    if (staff === null) return;
    if (!staff.length) {
      renderState(list, { type: 'empty', message: 'Chưa có tài khoản thu ngân, phục vụ hoặc pha chế.' });
      return;
    }

    const query = searchText(form.elements.query.value);
    const role = form.elements.role.value;
    const status = form.elements.status.value;
    const visible = staff.filter((person) =>
      (!query || searchText(person.full_name).includes(query) || searchText(person.staff_code).includes(query))
      && (!role || person.role === role)
      && (!status || person.is_active === (status === 'active'))
    );

    count.textContent = visible.length + ' / ' + staff.length + ' nhân viên';
    if (!visible.length) {
      renderState(list, {
        type: 'empty',
        message: 'Không tìm thấy nhân viên phù hợp.',
        actionLabel: 'Xóa bộ lọc',
        onAction: () => {
          form.reset();
          form.elements.query.focus();
          renderStaff();
        },
      });
      return;
    }

    list.innerHTML = `<div class="table-wrap">
      <table class="data-table management-table" role="table">
        <thead role="rowgroup"><tr role="row">
          <th scope="col" role="columnheader">Họ tên</th>
          <th scope="col" role="columnheader">Mã nhân viên</th>
          <th scope="col" role="columnheader">Bộ phận</th>
          <th scope="col" role="columnheader">Trạng thái tài khoản</th>
          ${editable ? '<th scope="col" role="columnheader">Thao tác</th>' : ''}
        </tr></thead>
        <tbody role="rowgroup">${visible.map((person) => `<tr role="row">
          <td role="cell" class="management-primary"><strong>${escapeHtml(person.full_name)}</strong></td>
          <td role="cell" data-label="Mã nhân viên">${escapeHtml(person.staff_code)}</td>
          <td role="cell" data-label="Bộ phận">${escapeHtml(roleLabel(person.role))}</td>
          <td role="cell" data-label="Trạng thái">
            <span class="badge ${person.is_active ? 'badge-ok' : 'badge-muted'}">${person.is_active ? 'Được phép đăng nhập' : 'Đã khóa'}</span>
          </td>
          ${editable ? `<td role="cell" class="management-action">
            <button type="button" class="btn-sm" data-edit-staff="${person.id}" aria-label="Sửa họ tên ${escapeHtml(person.staff_code)}">Sửa họ tên</button>
          </td>` : ''}
        </tr>`).join('')}</tbody>
      </table>
    </div>`;
  }

  async function load() {
    refresh.disabled = true;
    staff = null;
    count.textContent = '';
    renderState(list, { type: 'loading', message: 'Đang tải danh sách nhân viên...' });
    try {
      staff = await api.get('/management/staff');
      if (panel.isConnected) renderStaff();
    } catch (error) {
      if (panel.isConnected) {
        renderState(list, { type: 'error', message: error.message, actionLabel: 'Thử lại', onAction: load });
      }
    } finally {
      refresh.disabled = false;
    }
  }

  form.addEventListener('submit', (event) => {
    event.preventDefault();
    renderStaff();
  });
  form.elements.query.addEventListener('input', renderStaff);
  form.elements.role.addEventListener('change', renderStaff);
  form.elements.status.addEventListener('change', renderStaff);
  refresh.addEventListener('click', load);
  if (editable) {
    list.addEventListener('click', (event) => {
      const button = event.target.closest('[data-edit-staff]');
      if (!button || !staff) return;
      const person = staff.find((entry) => entry.id === Number(button.dataset.editStaff));
      if (person) openStaffEditor(person, load);
    });
  }
  load();
}

function openStaffEditor(person, reload) {
  openModal({
    title: 'Sửa họ tên nhân viên',
    bodyHtml: `
      <form class="stack">
        <p class="muted settings-title">${escapeHtml(person.staff_code)} · ${escapeHtml(roleLabel(person.role))}</p>
        <label class="stack">
          Họ và tên
          <input name="full_name" type="text" required maxlength="100" value="${escapeHtml(person.full_name)}">
        </label>
        <p class="field-error" role="alert"></p>
        <button type="submit" class="btn-primary">Lưu họ tên</button>
      </form>`,
    onMount(body, close) {
      const form = body.querySelector('form');
      const name = form.elements.full_name;
      const submit = form.querySelector('[type="submit"]');
      const errorBox = form.querySelector('[role="alert"]');
      form.addEventListener('submit', async (event) => {
        event.preventDefault();
        if (submit.disabled) return;
        const fullName = name.value.trim();
        errorBox.textContent = '';
        if (!fullName) {
          errorBox.textContent = 'Vui lòng nhập họ và tên.';
          name.focus();
          return;
        }
        if (fullName === person.full_name) {
          close();
          return;
        }

        submit.disabled = true;
        try {
          const saved = await api.patch('/management/staff/' + person.id, { full_name: fullName });
          if (saved?.id !== person.id || saved.full_name !== fullName) throw new Error('Chưa nhận được xác nhận. Hãy tải lại danh sách để kiểm tra.');
          if (body.isConnected) close();
          showToast('Đã cập nhật họ tên nhân viên.');
          reload();
        } catch (error) {
          errorBox.textContent = Object.values(error.fields ?? {}).join(' ') || error.message;
        } finally {
          submit.disabled = false;
        }
      });
    },
  });
}
