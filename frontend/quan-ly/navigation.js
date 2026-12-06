// Lucian UX/UI Prompt #417 · MIT License (c) 2026 Seokwoooo · https://lucianlabs.dev/uxui-prompt/#417
const sections = [
  ['ai','Trợ lý Moki','M3 4h18v13H9l-6 4z M7 9h10 M7 13h6'],
  ['categories', 'Danh mục', 'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z'],
  ['products', 'Thực đơn món', 'M3 6h13v7a6 6 0 0 1-6 6H9a6 6 0 0 1-6-6z M16 7h2a3 3 0 0 1 0 6h-2 M3 22h16'],
  ['tables', 'Khu vực & Bàn', 'M3 8h18v5H3z M5 13v7 M19 13v7 M7 4h10'],
  ['orders', 'Đơn hàng', 'M5 3h14v18l-3-2-4 2-4-2-3 2z M8 8h8 M8 12h6'],
  ['vouchers', 'Voucher', 'M3 6h18v4a2 2 0 0 0 0 4v4H3v-4a2 2 0 0 0 0-4z M14 8v2 M14 14v2'],
  ['revenue', 'Doanh thu', 'M3 3v18h18 M7 17v-5 M12 17V8 M17 17V5'],
  ['staff', 'Nhân sự', 'M15 8a3 3 0 1 1-6 0 3 3 0 0 1 6 0z M5 20v-2a7 7 0 0 1 14 0v2'],
  ['schedule', 'Xếp ca', 'M3 5h18v16H3z M3 10h18 M7 3v4 M17 3v4'],
  ['settings', 'Cài đặt', 'M3 7h5m5 0h8M3 17h10m5 0h3 M13 7a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0z M18 17a2.5 2.5 0 1 1-5 0 2.5 2.5 0 0 1 5 0z'],
];

export function mountManagerNavigation(host, initialId, onChange) {
  const groups = [
    ['menu', 'Thực đơn & giá', ['categories', 'products', 'vouchers']],
    ['operations', 'Vận hành quán', ['tables', 'orders', 'revenue']],
    ['team', 'Nhân sự & ca', ['staff', 'schedule']],
  ];
  function link(id) {
    const [, label, path] = sections.find(section => section[0] === id);
    return `<button type="button" data-section="${id}" aria-label="${label}" title="${label}"
      ${id === initialId ? 'aria-current="page"' : ''}>
      <svg viewBox="0 0 24 24" aria-hidden="true"><path d="${path}"/></svg>
      <span class="menu-label">${label}</span></button>`;
  }
  host.innerHTML = `
    <div class="manager-menu">
      <button type="button" class="menu-toggle" aria-controls="manager-links">
        <span aria-hidden="true">☰</span><span class="menu-label">Chức năng</span>
      </button>
      <nav id="manager-links" aria-label="Chức năng quản lý">
        ${link('ai')}
        ${groups.map(([id, label, items]) => {
          const open = items.includes(initialId);
          const icon = sections.find(section => section[0] === items[0])[2];
          return `<div><button type="button" data-menu-group aria-controls="group-${id}" aria-expanded="${open}" aria-label="${label}" title="${label}">
            <svg viewBox="0 0 24 24" aria-hidden="true"><path d="${icon}"/></svg><span class="menu-label">${label}</span>
            <span class="group-arrow" aria-hidden="true">›</span></button>
            <div id="group-${id}" class="manager-submenu" ${open ? '' : 'hidden'}>${items.map(link).join('')}</div></div>`;
        }).join('')}
        ${link('settings')}
      </nav>
    </div>`;
  const menu = host.querySelector('.manager-menu');
  const toggle = host.querySelector('.menu-toggle');
  const mobile = matchMedia('(max-width: 760px)');
  let compact = false;
  let mobileOpen = false;
  function sync() {
    const expanded = mobile.matches ? mobileOpen : !compact;
    menu.classList.toggle('compact', !expanded);
    toggle.setAttribute('aria-expanded', String(expanded));
    toggle.setAttribute('aria-label', expanded ? 'Thu gọn menu quản lý' : 'Mở menu quản lý');
  }
  toggle.addEventListener('click', () => {
    if (mobile.matches) mobileOpen = !mobileOpen;
    else compact = !compact;
    sync();
  });
  function closeMobile() {
    mobileOpen = false;
    sync();
    toggle.focus();
  }
  menu.addEventListener('keydown', event => {
    if (event.key === 'Escape' && mobile.matches && mobileOpen) closeMobile();
  });
  host.querySelector('nav').addEventListener('click', event => {
    const group = event.target.closest('[data-menu-group]');
    if (group || event.target.closest('[data-section]')) {
      for (const trigger of host.querySelectorAll('[data-menu-group]')) {
        const children = document.getElementById(trigger.getAttribute('aria-controls'));
        const open = group ? trigger === group && children.hidden : children.contains(event.target);
        children.hidden = !open;
        trigger.setAttribute('aria-expanded', String(open));
      }
    }
    const button = event.target.closest('[data-section]');
    if (!button) return;
    const current = host.querySelector('[aria-current]');
    if (current !== button) {
      current.removeAttribute('aria-current');
      button.setAttribute('aria-current', 'page');
      onChange(button.dataset.section);
    }
    if (mobile.matches) closeMobile();
  });
  mobile.addEventListener('change', sync);
  sync();
}
