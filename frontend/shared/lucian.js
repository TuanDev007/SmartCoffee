// Lucian UX/UI Prompt #447 · MIT License (c) 2026 Seokwoooo · https://lucianlabs.dev/uxui-prompt/#447
// Lucian UX/UI Prompt #039 · MIT License (c) 2026 Seokwoooo · https://lucianlabs.dev/uxui-prompt/#039
// Lucian UX/UI Prompt #070 · MIT License (c) 2026 Seokwoooo · https://lucianlabs.dev/uxui-prompt/#070
// Lucian UX/UI Prompt #018 · MIT License (c) 2026 Seokwoooo · https://lucianlabs.dev/uxui-prompt/#018

const THEME_STORAGE_KEY = 'smartcoffee_theme';

export function initTheme() {
  const saved = localStorage.getItem(THEME_STORAGE_KEY);
  if (saved === 'light' || saved === 'dark') {
    document.documentElement.dataset.theme = saved;
    return saved;
  }
  const prefersDark = window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches;
  return prefersDark ? 'dark' : 'light';
}

export function isDarkTheme() {
  const explicit = document.documentElement.dataset.theme;
  if (explicit === 'dark') return true;
  if (explicit === 'light') return false;
  return Boolean(window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches);
}

/** Gắn công tắc chuyển Light / Dark (#447) vào một phần tử chứa. */
export function mountThemeToggle(container) {
  const dark = isDarkTheme();
  container.innerHTML = `
    <div class="ux u447 u447-compact">
      <button type="button" class="u447-b" role="switch" aria-checked="${dark}" aria-label="${dark ? 'Chuyển sang giao diện sáng' : 'Chuyển sang giao diện tối'}">
        <span class="u447-sky"></span>
        <span class="u447-ngt"></span>
        <svg class="u447-sr" viewBox="0 0 90 58" aria-hidden="true"><path d="M14 9Q14 14 19 14Q14 14 14 19Q14 14 9 14Q14 14 14 9Z"/><path d="M42 6Q42 10 46 10Q42 10 42 14Q42 10 38 10Q42 10 42 6Z"/><path d="M28 31Q28 35 32 35Q28 35 28 39Q28 35 24 35Q28 35 28 31Z"/><path d="M60 23Q60 26 63 26Q60 26 60 29Q60 26 57 26Q60 26 60 23Z"/><circle cx="7" cy="31" r="1.3"/><circle cx="50" cy="42" r="1.1"/><circle cx="68" cy="10" r="1.3"/><circle cx="36" cy="51" r="1"/><circle cx="76" cy="38" r="1"/></svg>
        <span class="u447-halo"><i></i><i></i><i></i></span>
        <svg class="u447-cl" viewBox="0 0 136 68" aria-hidden="true"><g fill="#CFE7FF"><circle cx="34" cy="46" r="18"/><circle cx="58" cy="36" r="20"/><circle cx="86" cy="40" r="18"/><circle cx="110" cy="28" r="21"/><circle cx="132" cy="40" r="18"/></g><g fill="#FFFFFF"><circle cx="22" cy="60" r="16"/><circle cx="46" cy="52" r="18"/><circle cx="74" cy="56" r="18"/><circle cx="98" cy="46" r="19"/><circle cx="124" cy="54" r="19"/></g></svg>
        <span class="u447-th"><svg viewBox="0 0 62 62" aria-hidden="true"><circle cx="22" cy="24" r="6.5"/><circle cx="40" cy="38" r="8"/><circle cx="39" cy="18" r="3.6"/></svg></span>
      </button>
    </div>
  `;
  const btn = container.querySelector('.u447-b');
  btn.addEventListener('click', () => {
    const nextDark = btn.getAttribute('aria-checked') !== 'true';
    const nextTheme = nextDark ? 'dark' : 'light';
    document.documentElement.dataset.theme = nextTheme;
    localStorage.setItem(THEME_STORAGE_KEY, nextTheme);
    btn.setAttribute('aria-checked', String(nextDark));
    btn.setAttribute('aria-label', nextDark ? 'Chuyển sang giao diện sáng' : 'Chuyển sang giao diện tối');
  });
}

/** Thanh tab trượt viên thuốc (#039), hỗ trợ bàn phím Left/Right và responsive. */
export function mountSlidingTabs(container, { tabs, activeId, ariaLabel = 'Điều hướng tab', onChange }) {
  container.innerHTML = '';
  const wrap = document.createElement('div');
  wrap.className = 'ux u039-wrap';
  const bar = document.createElement('div');
  bar.className = 'u039-tabs';
  bar.setAttribute('role', 'tablist');
  bar.setAttribute('aria-label', ariaLabel);

  const pill = document.createElement('span');
  pill.className = 'u039-pill';
  pill.setAttribute('aria-hidden', 'true');
  bar.appendChild(pill);

  let currentId = String(activeId);
  const buttons = tabs.map((tab) => {
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.className = 'u039-tab';
    btn.setAttribute('role', 'tab');
    const selected = String(tab.id) === currentId;
    btn.setAttribute('aria-selected', String(selected));
    btn.tabIndex = selected ? 0 : -1;
    btn.dataset.tabId = String(tab.id);
    btn.textContent = tab.label;
    bar.appendChild(btn);
    return btn;
  });

  function movePill(animate) {
    const activeBtn = buttons.find((b) => b.dataset.tabId === currentId) || buttons[0];
    if (!activeBtn) return;
    if (!animate) pill.style.transition = 'none';
    pill.style.setProperty('--x', `${activeBtn.offsetLeft}px`);
    pill.style.setProperty('--w', `${activeBtn.offsetWidth}px`);
    if (!animate) {
      void pill.offsetWidth;
      pill.style.transition = '';
    }
  }

  function selectByIndex(idx, focus = false) {
    const target = buttons[idx];
    if (!target) return;
    const nextId = target.dataset.tabId;
    if (nextId === currentId) return;
    currentId = nextId;
    buttons.forEach((b, i) => {
      const sel = i === idx;
      b.setAttribute('aria-selected', String(sel));
      b.tabIndex = sel ? 0 : -1;
    });
    if (focus) target.focus();
    target.scrollIntoView({ inline: 'nearest', block: 'nearest' });
    movePill(true);
    if (typeof onChange === 'function') {
      onChange(tabs[idx].id);
    }
  }

  buttons.forEach((btn, idx) => {
    btn.addEventListener('click', () => selectByIndex(idx, false));
    btn.addEventListener('keydown', (e) => {
      const delta = e.key === 'ArrowRight' ? 1 : e.key === 'ArrowLeft' ? -1 : 0;
      if (delta !== 0) {
        e.preventDefault();
        selectByIndex((idx + delta + buttons.length) % buttons.length, true);
      }
    });
  });

  wrap.appendChild(bar);
  container.appendChild(wrap);
  requestAnimationFrame(() => movePill(false));

  if (typeof ResizeObserver === 'function') {
    const ro = new ResizeObserver(() => movePill(false));
    ro.observe(bar);
  }
}

/* ==================== #070 Stacking Toasts ==================== */
let toastState = null;

function ensureToastDock() {
  if (toastState && toastState.root.isConnected) return toastState;
  const root = document.createElement('div');
  root.className = 'ux u070 u070-dock';
  root.innerHTML = `
    <div class="u070-zone" role="region" aria-label="Thông báo" tabindex="-1">
      <div class="u070-live" aria-live="polite"></div>
    </div>
  `;
  document.body.appendChild(root);

  const zone = root.querySelector('.u070-zone');
  const live = root.querySelector('.u070-live');
  const list = [];
  const DUR = 4200;
  let open = false;
  let seq = 0;
  let last = performance.now();

  function layout() {
    let acc = 0;
    list.forEach((t, i) => {
      const el = t.el;
      el.classList.toggle('back', !open && i > 0);
      if (open) {
        el.style.setProperty('--y', `${-acc}px`);
        el.style.setProperty('--s', '1');
        el.style.setProperty('--o', '1');
        acc += el.offsetHeight + 8;
      } else {
        el.style.setProperty('--y', `${-(i * 12)}px`);
        el.style.setProperty('--s', (1 - i * 0.06).toFixed(2));
        el.style.setProperty('--o', i > 2 ? '0' : '1');
      }
      el.style.zIndex = String(50 - i);
      el.inert = !open && i > 0;
    });
    zone.classList.toggle('is-open', open && list.length > 0);
  }

  function remove(t, dir = 0) {
    const i = list.indexOf(t);
    if (i < 0) return;
    list.splice(i, 1);
    t.el.classList.add('leave');
    if (dir) {
      t.el.style.setProperty('--dir', String(dir));
      t.el.classList.add('side');
    }
    setTimeout(() => t.el.remove(), 450);
    layout();
  }

  function setOpen(v) {
    if (open === v) return;
    open = v;
    layout();
  }

  zone.addEventListener('pointerenter', (e) => {
    if (e.pointerType === 'mouse' && list.length > 0) setOpen(true);
  });
  zone.addEventListener('pointerleave', (e) => {
    if (e.pointerType === 'mouse' && !zone.contains(document.activeElement)) setOpen(false);
  });
  zone.addEventListener('focusin', () => {
    if (list.length > 0) setOpen(true);
  });
  zone.addEventListener('focusout', (e) => {
    if (!zone.contains(e.relatedTarget)) setOpen(false);
  });
  zone.addEventListener('click', (e) => {
    if (!e.target.closest('button') && list.length > 1) setOpen(!open);
  });

  (function loop(now) {
    if (!root.isConnected) return;
    const dt = now - last;
    last = now;
    if (!open) {
      list.slice().forEach((t, i) => {
        if (i > 0 || t.left === Infinity) return;
        t.left -= dt;
        t.el.style.setProperty('--left', Math.max(0, t.left / DUR).toFixed(3));
        if (t.left <= 0) remove(t);
      });
    }
    requestAnimationFrame(loop);
  })(last);

  toastState = { root, zone, live, list, DUR, layout, remove, nextSeq: () => ++seq };
  return toastState;
}

export function pushToast({ title, detail = '', kind = 'ok' }) {
  const st = ensureToastDock();
  const ICON = {
    ok: '<svg viewBox="0 0 18 18"><path d="M4 9.4l3.2 3.2L14 5.6"/></svg>',
    err: '<svg viewBox="0 0 18 18"><path d="M9 5v5M9 13h.01"/></svg>',
    info: '<svg viewBox="0 0 18 18"><path d="M9 5v1M9 8.5v4.5"/></svg>',
  };
  const COLOR = {
    ok: 'var(--ux-mint)',
    err: 'var(--ux-danger)',
    info: 'var(--ux-accent)',
  };

  const el = document.createElement('div');
  el.className = 'u070-t enter';
  el.style.setProperty('--c', COLOR[kind] || COLOR.info);
  el.setAttribute('role', kind === 'err' ? 'alert' : 'status');
  el.innerHTML = `
    <span class="u070-ic" aria-hidden="true">${ICON[kind] || ICON.info}</span>
    <span class="u070-tx"><b></b>${detail ? '<small></small>' : ''}</span>
    <button class="u070-x" type="button" aria-label="Đóng thông báo"><svg viewBox="0 0 14 14"><path d="M3.5 3.5l7 7M10.5 3.5l-7 7"/></svg></button>
    <span class="u070-bar" aria-hidden="true"></span>
  `;
  el.querySelector('b').textContent = title;
  if (detail) el.querySelector('small').textContent = detail;

  const t = { el, left: st.DUR, id: st.nextSeq(), k: kind };
  st.zone.appendChild(el);
  st.list.unshift(t);
  void el.offsetWidth;
  el.classList.remove('enter');
  st.layout();
  st.live.textContent = detail ? `${title}: ${detail}` : title;

  el.querySelector('.u070-x').addEventListener('click', () => st.remove(t));

  let sx = 0;
  let dx = 0;
  let down = false;
  el.addEventListener('pointerdown', (e) => {
    if (e.target.closest('button')) return;
    down = true;
    sx = e.clientX;
    dx = 0;
    el.setPointerCapture(e.pointerId);
    el.classList.add('drag');
  });
  el.addEventListener('pointermove', (e) => {
    if (!down) return;
    dx = e.clientX - sx;
    el.style.setProperty('--dx', `${dx}px`);
    el.style.setProperty('--o', String(Math.max(0.2, 1 - Math.abs(dx) / 260)));
  });
  const endDrag = () => {
    if (!down) return;
    down = false;
    el.classList.remove('drag');
    if (Math.abs(dx) > 90) {
      st.remove(t, dx > 0 ? 1 : -1);
    } else {
      el.style.setProperty('--dx', '0px');
      st.layout();
    }
  };
  el.addEventListener('pointerup', endDrag);
  el.addEventListener('pointercancel', endDrag);
}

/** Bộ đếm số lượng cuộn odometer (#018) kèm tính tổng tiền mượt. */
export function mountQuantityStepper(container, { initial = 1, min = 1, max = 99, unitPrice = 0, formatTotal, onChange }) {
  const rm = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let q = Math.max(min, Math.min(max, initial));
  let shown = q * unitPrice;
  let raf = 0;

  container.innerHTML = `
    <div class="ux u018 u018-row">
      <div class="u018-step" role="group" aria-label="Số lượng">
        <button class="u018-b mi" type="button" aria-label="Giảm 1"><svg viewBox="0 0 20 20"><path d="M5 10h10"/></svg></button>
        <span class="u018-num" aria-live="polite" aria-atomic="true">
          <span class="u018-sr"></span>
          <span class="u018-col" aria-hidden="true"></span>
          <span class="u018-col" aria-hidden="true"></span>
        </span>
        <button class="u018-b pl" type="button" aria-label="Tăng 1"><svg viewBox="0 0 20 20"><path d="M10 5v10M5 10h10"/></svg></button>
      </div>
      <div class="u018-sum"><small>Thành tiền</small><b class="u018-total"></b></div>
    </div>
  `;

  const step = container.querySelector('.u018-step');
  const mi = container.querySelector('.mi');
  const pl = container.querySelector('.pl');
  const cols = container.querySelectorAll('.u018-col');
  const sr = container.querySelector('.u018-sr');
  const totalEl = container.querySelector('.u018-total');

  cols.forEach((c) => {
    for (let d = 0; d < 10; d++) {
      const s = document.createElement('span');
      s.textContent = String(d);
      c.appendChild(s);
    }
  });

  function countTo(target) {
    cancelAnimationFrame(raf);
    const from = shown;
    const t0 = performance.now();
    const D = rm ? 1 : 450;
    (function frame(now) {
      const x = Math.min(1, (now - t0) / D);
      shown = Math.round(from + (target - from) * (1 - Math.pow(1 - x, 3)));
      totalEl.textContent = formatTotal ? formatTotal(shown) : String(shown);
      if (x < 1 && container.isConnected) raf = requestAnimationFrame(frame);
    })(t0);
  }

  function render(animateTotal = true) {
    const tens = Math.floor(q / 10);
    const ones = q % 10;
    cols[0].style.transform = `translateY(${-tens * 34}px)`;
    cols[0].classList.toggle('is-hide', tens === 0);
    cols[1].style.transform = `translateY(${-ones * 34}px)`;
    mi.setAttribute('aria-disabled', String(q <= min));
    pl.setAttribute('aria-disabled', String(q >= max));
    sr.textContent = `${q} món`;
    if (animateTotal) countTo(q * unitPrice);
    else {
      shown = q * unitPrice;
      totalEl.textContent = formatTotal ? formatTotal(shown) : String(shown);
    }
  }

  function bump(delta) {
    const next = q + delta;
    if (next < min || next > max) {
      step.classList.remove('is-shake');
      void step.offsetWidth;
      step.classList.add('is-shake');
      return;
    }
    q = next;
    render(true);
    if (typeof onChange === 'function') onChange(q);
  }

  mi.addEventListener('click', () => bump(-1));
  pl.addEventListener('click', () => bump(1));
  step.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowUp' || e.key === 'ArrowRight') {
      e.preventDefault();
      bump(1);
    } else if (e.key === 'ArrowDown' || e.key === 'ArrowLeft') {
      e.preventDefault();
      bump(-1);
    }
  });

  render(false);
}
