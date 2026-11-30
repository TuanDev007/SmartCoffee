import assert from 'node:assert/strict';
import { randomUUID } from 'node:crypto';

const url = process.env.SMARTCOFFEE_TEST_URL;
const password = process.env.SMARTCOFFEE_TEST_PASSWORD;
if (!url || !password || process.env.SMARTCOFFEE_TEST_DATA !== 'disposable') {
  throw new Error('Cần SMARTCOFFEE_TEST_URL, SMARTCOFFEE_TEST_PASSWORD và SMARTCOFFEE_TEST_DATA=disposable.');
}
const base = new URL(url);
assert.ok(['127.0.0.1', 'localhost', '[::1]'].includes(base.hostname), 'Chỉ chạy với máy chủ kiểm thử cục bộ.');
const api = base.href.replace(/\/$/, '');

async function request(method, path, { session, body, status = 200, code } = {}) {
  const headers = {};
  if (session) {
    headers.Cookie = session.cookie;
    if (session.csrf) headers['X-CSRF-Token'] = session.csrf;
  }
  if (body !== undefined) headers['Content-Type'] = 'application/json';
  const response = await fetch(api + path, {
    method, headers, body: body === undefined ? undefined : JSON.stringify(body),
  });
  const result = await response.json();
  assert.equal(response.status, status, method + ' ' + path + ' · ' + (result.error?.code ?? ''));
  if (code) assert.equal(result.error?.code, code);
  return { response, data: result.data };
}

async function login(username) {
  const { response, data } = await request('POST', '/auth/login', { body: { username, password } });
  return { cookie: response.headers.get('set-cookie').split(';')[0], csrf: data.csrf_token };
}

const [cashier, waiter, barista, manager] = await Promise.all(
  ['thungan.01', 'phucvu.01', 'phache.01', 'quanly.01'].map(login),
);
const staffPath = '/management/staff';
const admin = await login('admin');
const readStaff = async () => (await request('GET', staffPath, { session: manager })).data;
assert.deepEqual((await readStaff()).map((person) => [person.role, person.staff_code]), [
  ['cashier', 'TN01'], ['waiter', 'PV01'], ['barista', 'PC01'],
]);
await request('GET', staffPath, { status: 401, code: 'AUTH_REQUIRED' });
for (const session of [admin, cashier, waiter, barista]) {
  await request('GET', staffPath, { session, status: 403, code: 'FORBIDDEN' });
}
await request('GET', '/users', { session: manager, status: 403, code: 'FORBIDDEN' });
const { data: addedStaff } = await request('POST', '/users', {
  session: admin, status: 201,
  body: { username: 'nv.smoke', full_name: 'Đỗ Kiểm Thử', staff_code: 'PVTEST', role: 'waiter', password },
});
assert.deepEqual((await readStaff()).find((person) => person.staff_code === 'PVTEST'), {
  id: addedStaff.id, staff_code: 'PVTEST', full_name: 'Đỗ Kiểm Thử', role: 'waiter', is_active: true,
});
const addedStaffPath = '/users/' + addedStaff.id;
await request('PATCH', addedStaffPath, {
  session: admin, body: { role: 'barista', full_name: 'Đỗ Kiểm Thử mới', is_active: false },
});
assert.deepEqual((await readStaff()).find((person) => person.staff_code === 'PVTEST'), {
  id: addedStaff.id, staff_code: 'PVTEST', full_name: 'Đỗ Kiểm Thử mới', role: 'barista', is_active: false,
});
const renameStaffPath = staffPath + '/' + addedStaff.id;
const renameBody = { full_name: '  Đỗ Kiểm Thử đã sửa  ' };
const { data: renamed } = await request('PATCH', renameStaffPath, { session: manager, body: renameBody });
assert.deepEqual(renamed, {
  id: addedStaff.id, staff_code: 'PVTEST', full_name: 'Đỗ Kiểm Thử đã sửa', role: 'barista', is_active: false,
});
assert.deepEqual((await readStaff()).find((person) => person.id === addedStaff.id), renamed);
await request('PATCH', renameStaffPath, {
  session: manager, body: { ...renameBody, role: 'manager', is_active: true }, status: 422, code: 'VALIDATION_ERROR',
});
await request('PATCH', renameStaffPath, {
  session: manager, body: { full_name: '  ' }, status: 422, code: 'VALIDATION_ERROR',
});
await request('PATCH', renameStaffPath, { session: cashier, body: renameBody, status: 403, code: 'FORBIDDEN' });
await request('PATCH', renameStaffPath, {
  session: { cookie: manager.cookie }, body: renameBody, status: 403, code: 'CSRF_INVALID',
});
await request('PATCH', staffPath + '/1', { session: manager, body: renameBody, status: 404, code: 'NOT_FOUND' });
await request('PATCH', staffPath + '/4294967295', { session: manager, body: renameBody, status: 404, code: 'NOT_FOUND' });
await request('PATCH', addedStaffPath, { session: admin, body: { role: 'manager' } });
await request('PATCH', renameStaffPath, { session: manager, body: renameBody, status: 404, code: 'NOT_FOUND' });
assert.ok(!(await readStaff()).some((person) => person.staff_code === 'PVTEST'));
console.log('Đạt: danh sách cập nhật từ tài khoản, sửa họ tên đúng trường, quyền, vai trò đích và CSRF.');

const revenuePath = '/reports/revenue';
const openReport = async (query) => (await request('GET', revenuePath + query, { session: manager })).data;
const dailyRevenue = await openReport('?period=day&date=2026-11-16');
assert.deepEqual(dailyRevenue, {
  period: 'day', date: '2026-11-16', start_date: '2026-11-16', end_date: '2026-11-16',
  sales: 135000, extra_charges: 0, refunds: 42000, net_revenue: 93000,
});
const weekRevenue = await openReport('?period=week&date=2026-11-22');
assert.equal(weekRevenue.start_date, '2026-11-16');
assert.equal(weekRevenue.end_date, '2026-11-22');
assert.equal(weekRevenue.net_revenue, dailyRevenue.net_revenue);
const monthRevenue = await openReport('?period=month&date=2026-11-30');
assert.equal(monthRevenue.start_date, '2026-11-01');
assert.equal(monthRevenue.end_date, '2026-11-30');
assert.equal(monthRevenue.net_revenue, dailyRevenue.net_revenue);
const emptyRevenue = await openReport('?date=2026-11-17');
assert.deepEqual(
  [emptyRevenue.sales, emptyRevenue.extra_charges, emptyRevenue.refunds, emptyRevenue.net_revenue],
  [0, 0, 0, 0],
);
await request('GET', revenuePath + '?period=year', { session: manager, status: 422, code: 'VALIDATION_ERROR' });
await request('GET', revenuePath + '?date=2026-02-30', { session: manager, status: 422, code: 'VALIDATION_ERROR' });
await request('GET', revenuePath, { session: cashier, status: 403, code: 'FORBIDDEN' });
await request('GET', revenuePath, { status: 401, code: 'AUTH_REQUIRED' });
console.log('Đạt: doanh số và thực thu theo ngày giao dịch, ranh giới kỳ và quyền xem.');

const { data: seededShift } = await request('GET', '/shifts/current', { session: cashier });
assert.equal(seededShift?.id, 1, 'Hãy chạy trên database mới được nạp seed SmartCoffee.');
const { data: openingSummary } = await request('GET', '/shifts/1/summary', { session: cashier });
const { data: sampleOrders } = await request('GET', '/orders?status=paid&code=1611-003', { session: manager });
assert.equal(sampleOrders.length, 1);
assert.equal(sampleOrders[0].total, 77000);
assert.equal(sampleOrders[0].net_amount, 35000);
assert.equal(sampleOrders[0].item_count, 2);
await request('GET', '/orders', { session: cashier, status: 403, code: 'FORBIDDEN' });
await request('GET', '/orders?shift_id=0', { session: manager, status: 422, code: 'VALIDATION_ERROR' });
const cancelBody = { reason: 'Khách yêu cầu hủy cả đơn', refund_method: 'transfer' };
await request('POST', '/orders/3/cancel', { session: waiter, body: cancelBody, status: 403, code: 'FORBIDDEN' });
await request('POST', '/orders/3/cancel', {
  session: manager, body: { ...cancelBody, reason: '  ' }, status: 422, code: 'VALIDATION_ERROR',
});
const { data: cancelled } = await request('POST', '/orders/3/cancel', { session: manager, body: cancelBody });
assert.equal(cancelled.status, 'cancelled');
assert.equal(cancelled.cancel_reason, cancelBody.reason);
assert.ok(cancelled.items.every((row) => row.status === 'cancelled'));
assert.deepEqual(cancelled.items.map((row) => row.cancel_reason), [cancelBody.reason, 'Khách đổi yêu cầu']);
assert.deepEqual(cancelled.transactions.filter((row) => row.type === 'refund').map((row) => [row.method, row.amount]), [
  ['cash', 42000], ['transfer', 35000],
]);
await request('POST', '/orders/3/cancel', { session: manager, body: cancelBody, status: 409, code: 'ORDER_ALREADY_CANCELLED' });
const { data: cancelledRows } = await request('GET', '/orders?status=cancelled', { session: manager });
assert.equal(cancelledRows.find((row) => row.id === 3)?.net_amount, 0);
const { data: withRefund } = await request('GET', '/shifts/1/summary', { session: cashier });
assert.equal(withRefund.transfer_refund, 35000);
assert.equal(withRefund.expected_cash, openingSummary.expected_cash);
assert.equal(withRefund.invoices.find((invoice) => invoice.order_id === 3)?.status, 'cancelled');
console.log('Đạt: hủy cả đơn đã hoàn một phần, giữ lý do cũ và ghi đúng phần hoàn còn lại.');
await request('POST', '/shifts/1/close', {
  session: cashier, body: { closing_cash_counted: openingSummary.expected_cash },
});
const { data: shift } = await request('POST', '/shifts', { session: cashier, body: { opening_cash: 0 }, status: 201 });

const item = { product_id: 1, quantity: 1, sweetness: 'normal', bitterness: 'normal', ice: 'normal' };
const payment = { method: 'cash', received_amount: 35000 };
const dining = { client_request_id: randomUUID(), order_type: 'dine_in', table_id: 1, items: [item], payment };
const takeaway = { client_request_id: randomUUID(), order_type: 'takeaway', items: [item], payment };
const { data: atTable } = await request('POST', '/orders', { session: waiter, body: dining, status: 201 });
const { data: toGo } = await request('POST', '/orders', { session: cashier, body: takeaway, status: 201 });
const { data: replay } = await request('POST', '/orders', { session: waiter, body: dining });
assert.equal(replay.id, atTable.id);
await request('POST', '/orders', {
  session: cashier,
  body: { ...takeaway, client_request_id: dining.client_request_id },
  status: 409,
  code: 'REQUEST_ID_CONFLICT',
});
for (const order of [atTable, toGo]) {
  assert.equal(order.payment.amount, 35000);
  assert.ok(order.invoice_no);
  assert.equal(order.transactions.length, 1);
}
console.log('Đạt: mở ca, bán tại bàn, bán mang đi, gửi lại cùng mã thanh toán.');

const voucherBody = {
  code: 'POS-TEST-' + randomUUID().slice(0, 8),
  discount_type: 'percent', discount_value: 100, usage_limit: 2,
  expires_at: new Date(Date.now() + 86400000).toISOString().replace(/\.\d{3}Z$/, 'Z'),
};
await request('POST', '/vouchers', { session: cashier, body: voucherBody, status: 403, code: 'FORBIDDEN' });
await request('POST', '/vouchers', { session: manager, body: { ...voucherBody, discount_value: 101 }, status: 422, code: 'VALIDATION_ERROR' });
await request('POST', '/vouchers', { session: manager, body: { ...voucherBody, expires_at: '2027-02-30T12:00:00+07:00' }, status: 422, code: 'VALIDATION_ERROR' });
const { data: createdVoucher } = await request('POST', '/vouchers', { session: manager, body: voucherBody, status: 201 });
assert.equal(createdVoucher.used_count, 0);
assert.ok(createdVoucher.expires_at.endsWith('+07:00'));
await request('POST', '/vouchers', { session: manager, body: voucherBody, status: 409, code: 'CODE_TAKEN' });
await request('GET', '/vouchers', { session: cashier, status: 403, code: 'FORBIDDEN' });
await request('GET', '/vouchers?is_active=unknown', { session: manager, status: 422, code: 'VALIDATION_ERROR' });
assert.ok((await request('GET', '/vouchers?is_active=1', { session: manager })).data.some((row) => row.id === createdVoucher.id));
const voucherPath = '/vouchers/' + createdVoucher.id;
for (let index = 0; index < 2; index++) {
  const body = { ...takeaway, client_request_id: randomUUID(), voucher_code: voucherBody.code };
  const { data: freeOrder } = await request('POST', '/orders', { session: cashier, body, status: 201 });
  assert.equal(freeOrder.total, 0);
  assert.equal(freeOrder.payment, null);
  if (index === 0) {
    const { data: zeroCancelled } = await request('POST', '/orders/' + freeOrder.id + '/cancel', {
      session: manager, body: cancelBody,
    });
    assert.equal(zeroCancelled.status, 'cancelled');
    assert.deepEqual(zeroCancelled.transactions, []);
  }
}
await request('PATCH', voucherPath, { session: cashier, body: { is_active: false }, status: 403, code: 'FORBIDDEN' });
await request('PATCH', voucherPath, { session: manager, body: { usage_limit: 1 }, status: 422, code: 'VALIDATION_ERROR' });
const { data: updatedVoucher } = await request('PATCH', voucherPath, {
  session: manager, body: { is_active: false, usage_limit: 3 },
});
assert.equal(updatedVoucher.used_count, 2);
assert.equal(updatedVoucher.is_active, false);
assert.ok((await request('GET', '/vouchers?is_active=0', { session: manager })).data.some((row) => row.id === createdVoucher.id));
assert.ok(!(await request('GET', '/vouchers?is_active=1', { session: manager })).data.some((row) => row.id === createdVoucher.id));
console.log('Đạt: lọc đơn theo ca, thực thu sau hoàn tiền, tạo/lọc/sửa voucher và giữ số lượt đã dùng.');

const { data: fixedVoucher } = await request('POST', '/vouchers', { session: manager, status: 201, body: {
  ...voucherBody, code: 'FIXED-' + randomUUID().slice(0, 8), discount_type: 'amount', discount_value: 5001,
} });
const { data: discountedOrder } = await request('POST', '/orders', {
  session: cashier, status: 201, body: {
    ...takeaway, client_request_id: randomUUID(), voucher_code: fixedVoucher.code,
    items: [item, { ...item, product_id: 2 }], payment: { method: 'transfer' },
  },
});
assert.equal(discountedOrder.total, 57999);
const originalItem = discountedOrder.items[0];
const other = discountedOrder.items[1];
const itemOperation = (row, action) => '/orders/' + discountedOrder.id + '/items/' + row.id + '/' + action;
const changeBody = { reason: 'Khách đổi món', new_item: { ...item, product_id: 3 }, settlement_method: 'cash', received_amount: 5000 };
await request('POST', itemOperation(originalItem, 'replace'), {
  session: waiter, body: changeBody, status: 403, code: 'FORBIDDEN',
});
await request('POST', itemOperation(originalItem, 'replace'), {
  session: manager, body: changeBody, status: 422, code: 'INSUFFICIENT_CASH',
});
assert.equal((await request('GET', '/orders/' + discountedOrder.id, { session: manager })).data.items.length, 2);
const { data: up } = await request('POST', itemOperation(originalItem, 'replace'), {
  session: manager, body: { ...changeBody, received_amount: 6000 },
});
assert.deepEqual(up.settlement, { type: 'extra_charge', amount: 5778, change: 222 });
const replacement = up.items.find((row) => row.replaces_item_id === originalItem.id);
assert.equal(replacement.status, 'waiting');
await request('POST', itemOperation(originalItem, 'replace'), {
  session: manager, body: changeBody, status: 409, code: 'ITEM_ALREADY_PROCESSED',
});
await request('POST', itemOperation(replacement, 'cancel'), { session: cashier, body: cancelBody, status: 403, code: 'FORBIDDEN' });
const { data: afterReplacementCancel } = await request('POST', itemOperation(replacement, 'cancel'), { session: manager, body: cancelBody });
assert.equal(afterReplacementCancel.items.find((row) => row.id === replacement.id)?.status, 'cancelled');
assert.equal(afterReplacementCancel.transactions.at(-1).amount, 38000);
await request('POST', itemOperation(replacement, 'cancel'), {
  session: manager, body: cancelBody, status: 409, code: 'ITEM_ALREADY_PROCESSED',
});
const { data: afterOriginalCancel } = await request('POST', itemOperation(other, 'cancel'), { session: manager, body: cancelBody });
assert.equal(afterOriginalCancel.transactions.at(-1).amount, 25777);
const refunds = afterOriginalCancel.transactions.filter((row) => row.type === 'refund');
assert.equal(refunds.reduce((sum, row) => sum + row.amount, 0), 63777);
const { data: cheaperOrder } = await request('POST', '/orders', {
  session: cashier, status: 201, body: { ...takeaway, client_request_id: randomUUID(), payment: { method: 'transfer' } },
});
const replaceUrl = '/orders/' + cheaperOrder.id + '/items/' + cheaperOrder.items[0].id + '/replace';
const { data: down } = await request('POST', replaceUrl, { session: manager, body: {
  reason: 'Đổi sang món có giá thấp hơn', new_item: { ...item, product_id: 2 }, settlement_method: 'transfer',
} });
assert.deepEqual(down.settlement, { type: 'refund', amount: 7000, change: null });
const equalItem = down.items.find((row) => row.replaces_item_id === cheaperOrder.items[0].id);
const { data: same } = await request('POST', '/orders/' + cheaperOrder.id + '/items/' + equalItem.id + '/replace', {
  session: manager, body: { reason: 'Đổi lại đúng giá', new_item: { ...item, product_id: 2 } },
});
assert.deepEqual(same.settlement, { type: 'none', amount: 0, change: null });
assert.equal(same.transactions.length, down.transactions.length);
console.log('Đạt: hủy/đổi món có voucher, phân bổ đến từng đồng, thu thêm, hoàn và đổi ngang giá.');

const invoicePath = '/orders/' + toGo.id + '/invoice';
await request('GET', invoicePath, { session: barista, status: 403, code: 'FORBIDDEN' });
await request('GET', '/orders/4294967295/invoice', { session: waiter, status: 404, code: 'NOT_FOUND' });
const { data: bill } = await request('GET', invoicePath, { session: waiter });
assert.equal(bill.invoice.invoice_no, toGo.invoice_no);
assert.equal(bill.invoice.print_count, 0);
assert.equal(bill.order.id, toGo.id);
assert.ok(bill.store_settings.store_name);
await request('POST', invoicePath + '/print', { session: barista, body: {}, status: 403, code: 'FORBIDDEN' });
await request('POST', invoicePath + '/print', { session: { cookie: manager.cookie }, body: {}, status: 403, code: 'CSRF_INVALID' });
await request('POST', '/orders/4294967295/invoice/print', { session: manager, body: {}, status: 404, code: 'NOT_FOUND' });
const { data: printed } = await request('POST', invoicePath + '/print', { session: manager, body: {} });
const { data: reprinted } = await request('POST', invoicePath + '/print', { session: cashier, body: {} });
assert.equal(printed.print_count, 1);
assert.equal(reprinted.print_count, 2);
assert.ok(reprinted.last_printed_at);
assert.equal((await request('GET', invoicePath, { session: cashier })).data.invoice.print_count, 2);
console.log('Đạt: xem hóa đơn, ghi nhận in và in lại, bảo vệ quyền và CSRF.');

const voucherCode = process.env.SMARTCOFFEE_TEST_ZERO_VOUCHER;
if (voucherCode) {
  const payload = { ...takeaway, client_request_id: randomUUID(), voucher_code: voucherCode };
  const zero = (await request('POST', '/orders', { session: cashier, body: payload, status: 201 })).data;
  const replayedZero = (await request('POST', '/orders', { session: cashier, body: payload })).data;
  const detail = (await request('GET', '/orders/' + zero.id, { session: cashier })).data;
  for (const order of [zero, replayedZero, detail]) {
    assert.equal(order.id, zero.id);
    assert.equal(order.total, 0);
    assert.equal(order.payment, null);
    assert.deepEqual(order.transactions, []);
    assert.ok(order.invoice_no);
  }
  console.log('Đạt: đơn 0 đồng khi tạo, gửi lại và xem chi tiết.');
}

await request('GET', '/barista/queue', { session: waiter, status: 403, code: 'FORBIDDEN' });
const { data: queue } = await request('GET', '/barista/queue', { session: barista });
const prepared = atTable.items[0].id;
assert.ok(queue.some((row) => row.id === prepared && row.table?.id === 1));
assert.ok(queue.some((row) => row.id === toGo.items[0].id && row.table === null));
assert.ok(queue.every((row) => ['waiting', 'preparing'].includes(row.status)));
assert.deepEqual(queue, [...queue].sort((a, b) => a.created_at.localeCompare(b.created_at) || a.id - b.id));
const itemPath = '/order-items/' + prepared + '/status';
await request('PATCH', itemPath, { session: barista, body: { status: 'done' }, status: 409, code: 'INVALID_STATUS_TRANSITION' });
await request('PATCH', itemPath, { session: waiter, body: { status: 'preparing' }, status: 403, code: 'FORBIDDEN' });
assert.equal((await request('PATCH', itemPath, { session: barista, body: { status: 'preparing' } })).data.status, 'preparing');
assert.equal((await request('PATCH', itemPath, { session: barista, body: { status: 'done' } })).data.status, 'done');
assert.ok(!(await request('GET', '/barista/queue', { session: barista })).data.some((row) => row.id === prepared));
const { data: served } = await request('PATCH', itemPath, { session: waiter, body: { status: 'served' } });
assert.equal(served.status, 'served');
assert.ok(served.served_at);
console.log('Đạt: hàng chờ, thứ tự món, quyền pha chế và quy trình đưa món ra.');

await request('GET', '/tables/1/orders', { session: barista, status: 403, code: 'FORBIDDEN' });
const { data: original } = await request('GET', '/tables/1/orders', { session: waiter });
assert.ok(original.orders.some((order) => order.id === atTable.id));
const { data: targetBefore } = await request('GET', '/tables/2/orders', { session: manager });
assert.ok(targetBefore.orders.flatMap((order) => order.items).some((row) => row.status === 'cancelled' && row.cancel_reason));
await request('POST', '/tables/1/transfer', { session: manager, body: { target_table_id: 2 }, status: 403, code: 'FORBIDDEN' });
await request('POST', '/tables/1/transfer', { session: waiter, body: { target_table_id: 1 }, status: 422, code: 'VALIDATION_ERROR' });
const { data: merged } = await request('POST', '/tables/1/transfer', { session: waiter, body: { target_table_id: 2 } });
assert.equal(merged.target_session_id, targetBefore.session.id);
assert.equal(merged.moved_orders, original.orders.length);
const { data: targetAfter } = await request('GET', '/tables/2/orders', { session: manager });
assert.deepEqual(targetAfter.orders.map((order) => order.id).sort(), [...original.orders, ...targetBefore.orders].map((order) => order.id).sort());
const { data: empty } = await request('GET', '/tables/1/orders', { session: waiter });
assert.deepEqual(empty, { table: { id: 1, code: original.table.code, status: 'empty' }, session: null, orders: [] });
await request('POST', '/tables/1/transfer', { session: waiter, body: { target_table_id: 2 }, status: 409, code: 'SOURCE_TABLE_EMPTY' });

const moved = (await request('POST', '/tables/2/transfer', { session: waiter, body: { target_table_id: 3 } })).data;
assert.notEqual(moved.target_session_id, targetBefore.session.id);
assert.equal(moved.moved_orders, targetAfter.orders.length);
await request('POST', '/tables/3/release', { session: manager, body: {}, status: 403, code: 'FORBIDDEN' });
const { data: released } = await request('POST', '/tables/3/release', { session: waiter, body: {} });
assert.equal(released.status, 'empty');
await request('POST', '/tables/3/release', { session: waiter, body: {}, status: 409, code: 'TABLE_ALREADY_EMPTY' });
console.log('Đạt: xem đơn, gộp bàn giữ riêng từng đơn, chuyển sang bàn trống và trả bàn.');

const pending = (await request('GET', '/barista/queue', { session: barista })).data;
for (const row of pending) {
  const path = '/order-items/' + row.id + '/status';
  if (row.status === 'waiting') {
    await request('PATCH', path, { session: barista, body: { status: 'preparing' } });
  }
  await request('PATCH', path, { session: barista, body: { status: 'done' } });
}
assert.deepEqual((await request('GET', '/barista/queue', { session: barista })).data, []);

const closePath = '/shifts/' + shift.id + '/close';
const closingCash = 75778;
await request('POST', closePath, { session: waiter, body: { closing_cash_counted: closingCash }, status: 403, code: 'FORBIDDEN' });
const { data: closed } = await request('POST', closePath, { session: cashier, body: { closing_cash_counted: closingCash } });
assert.equal(closed.expected_cash, closingCash);
assert.equal(closed.difference, 0);
assert.equal(closed.transactions.filter((row) => row.method === 'cash').length, 3);
assert.equal(closed.invoices.find((invoice) => invoice.order_id === toGo.id)?.print_count, 2);
assert.ok(closed.invoices.some((invoice) => invoice.total === 0 && invoice.status === 'cancelled'));
assert.deepEqual((await request('GET', '/orders', { session: manager })).data, []);
assert.ok((await request('GET', '/orders?shift_id=' + shift.id, { session: manager })).data.some((order) => order.id === toGo.id));
await request('POST', closePath, { session: cashier, body: { closing_cash_counted: 70000 }, status: 409, code: 'SHIFT_NOT_OPEN' });
await request('POST', '/orders/' + toGo.id + '/cancel', {
  session: manager, body: cancelBody, status: 409, code: 'SHIFT_ALREADY_CLOSED',
});
await request('POST', replaceUrl, { session: manager, body: changeBody, status: 409, code: 'SHIFT_ALREADY_CLOSED' });
await request('POST', '/orders/' + toGo.id + '/items/' + toGo.items[0].id + '/cancel', {
  session: manager, body: cancelBody, status: 409, code: 'SHIFT_ALREADY_CLOSED',
});
assert.equal((await request('GET', '/orders/' + toGo.id, { session: manager })).data.status, 'paid');
await request('POST', '/orders', { session: cashier, body: { ...takeaway, client_request_id: randomUUID() }, status: 409, code: 'NO_OPEN_SHIFT' });
const { data: replayAfterClose } = await request('POST', '/orders', { session: cashier, body: takeaway });
assert.equal(replayAfterClose.id, toGo.id);
console.log('Đạt: tổng kết tiền và hóa đơn của ca, chặn bán và điều chỉnh sau kết ca, giữ kết quả thanh toán khi gửi lại.');
