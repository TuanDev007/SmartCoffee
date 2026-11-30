import { api } from '../shared/api.js';
import { escapeHtml, formatVnd, renderState } from '../shared/ui.js';

const dateFormatter = new Intl.DateTimeFormat('vi-VN', {
  day: '2-digit', month: '2-digit', year: 'numeric', timeZone: 'UTC',
});

function formatDate(date) {
  return dateFormatter.format(new Date(date + 'T00:00:00Z'));
}

export function mountRevenueReport(panel) {
  panel.innerHTML = `
    <section class="card stack">
      <h2 class="card-title">Doanh thu của quán</h2>
      <form class="revenue-filters">
        <label class="stack">
          Kỳ báo cáo
          <select name="period">
            <option value="day">Ngày</option>
            <option value="week">Tuần</option>
            <option value="month">Tháng</option>
          </select>
        </label>
        <label class="stack">
          Ngày tham chiếu
          <input type="date" name="date" aria-describedby="revenue-date-hint" required>
        </label>
        <button type="submit" class="btn-primary">Xem báo cáo</button>
      </form>
      <p class="muted" id="revenue-date-hint">Chọn một ngày trong kỳ cần xem. Tuần tính từ thứ Hai theo giờ Việt Nam.</p>
      <div data-revenue-result class="stack" aria-live="polite" aria-atomic="true"></div>
    </section>`;

  const form = panel.querySelector('form');
  const date = form.elements.date;
  const result = panel.querySelector('[data-revenue-result]');
  let version = 0;

  async function load() {
    const current = ++version;
    const params = new URLSearchParams({ period: form.elements.period.value });
    if (date.value) params.set('date', date.value);
    renderState(result, { type: 'loading', message: 'Đang tải báo cáo doanh thu...' });

    try {
      const report = await api.get('/reports/revenue?' + params);
      if (current !== version || !panel.isConnected) return;
      if (!params.has('date') && !date.value) date.value = report.date;

      const start = formatDate(report.start_date);
      const end = formatDate(report.end_date);
      const range = start === end ? start : start + ' – ' + end;
      const empty = report.sales === 0 && report.extra_charges === 0 && report.refunds === 0;
      result.innerHTML = `
        <p class="revenue-range"><strong>${escapeHtml(range)}</strong> · Giờ Việt Nam</p>
        <dl class="revenue-totals">
          <div class="card">
            <dt>Doanh số sau voucher</dt>
            <dd>${formatVnd(report.sales)}</dd>
          </div>
          <div class="card revenue-net">
            <dt>Doanh thu thực thu</dt>
            <dd>${formatVnd(report.net_revenue)}</dd>
          </div>
          <div class="card">
            <dt>Thu thêm</dt>
            <dd>${formatVnd(report.extra_charges)}</dd>
          </div>
          <div class="card">
            <dt>Hoàn tiền</dt>
            <dd>${formatVnd(report.refunds)}</dd>
          </div>
        </dl>
        ${empty ? '<p class="muted">Kỳ này chưa có giao dịch thu hoặc hoàn tiền.</p>' : ''}
        <p class="muted">Thực thu bằng doanh số cộng thu thêm, trừ hoàn tiền theo thời điểm giao dịch.</p>`;
    } catch (error) {
      if (current !== version || !panel.isConnected) return;
      const message = Object.values(error.fields ?? {}).join(' ') || error.message;
      renderState(result, { type: 'error', message, actionLabel: 'Thử lại', onAction: load });
    }
  }

  form.addEventListener('submit', (event) => {
    event.preventDefault();
    load();
  });
  load();
}
