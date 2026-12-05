# SmartCoffee: Hợp đồng API và dữ liệu

**Trạng thái: API đợt 1 đến 10 đã duyệt.** Đợt 7 và 8 gồm điều chỉnh món, hóa đơn và danh sách hóa đơn trong tổng kết ca (D-74 đến D-77).

**Chỉ PM hiện tại được phê duyệt thay đổi hợp đồng API và database schema** (D-22, D-73). Thành viên và AI có thể phát hiện vấn đề và đề xuất thay đổi theo mục 6.

Nghiệp vụ nằm ở [business-rules.md](business-rules.md), database ở [database-design.md](database-design.md); không lặp lại ở đây.

Ký hiệu nguồn: **[D-xx]** quyết định đã chốt; **[P-xx]** nội dung chờ PM duyệt; **[ĐX]** đề xuất kỹ thuật của AI.

## 1. Quy ước chung (Đã duyệt, D-65)

### 1.1 Địa chỉ và xác thực
- Mọi endpoint bắt đầu bằng `/api`. Backend trả JSON, frontend riêng [D-09].
- Frontend và backend chạy **chung một Origin** (qua Apache XAMPP hoặc dev-router cục bộ), không mở CORS [D-68].
- Đăng nhập bằng **session PHP** (cookie `SMARTCOFFEE_SESSID`, `HttpOnly`, `SameSite=Lax`), không dùng JWT [D-02]. Frontend gọi API với `credentials: 'include'`.
- **Chống CSRF:** sau khi đăng nhập, server trả `csrf_token`. Mọi request `POST`, `PATCH`, `DELETE` phải gửi header `X-CSRF-Token`. Sai hoặc thiếu thì trả `403 CSRF_INVALID` [ĐX].
- Quyền kiểm ở server theo vai trò cố định [D-03]. Cột **Quyền** ở mỗi endpoint là danh sách vai trò được gọi.

### 1.2 Định dạng
- Request và response: `Content-Type: application/json; charset=utf-8`.
- Thành công: `{ "data": ... }`. Danh sách: `{ "data": [ ... ] }`.
- Lỗi:
  ```json
  { "error": { "code": "VALIDATION_ERROR", "message": "Thông báo tiếng Việt cho người dùng", "fields": { "opening_cash": "Phải là số nguyên ≥ 0" } } }
  ```
  `fields` chỉ có khi lỗi dữ liệu đầu vào.
- Tên trường `snake_case`, giống cột database.
- **Tiền:** số nguyên VND, không có số lẻ [D-64]. **Server tự tính mọi số tiền**; frontend không gửi tổng tiền, giá món, tiền giảm [ĐX].
- **Thời gian:** chuỗi ISO 8601 giờ Việt Nam, ví dụ `"2026-11-16T08:05:00+07:00"`.
- Giá trị liệt kê dùng đúng giá trị `ENUM` trong database (mục 4).

### 1.3 Mã HTTP và mã lỗi dùng chung
| HTTP | `error.code` | Khi nào |
|---|---|---|
| 401 | `AUTH_REQUIRED` | Chưa đăng nhập hoặc hết phiên |
| 403 | `FORBIDDEN` | Vai trò không được dùng chức năng này |
| 403 | `CSRF_INVALID` | Thiếu hoặc sai `X-CSRF-Token` |
| 404 | `NOT_FOUND` | Không có bản ghi |
| 409 | (mã riêng từng endpoint) | Đúng dữ liệu nhưng sai trạng thái nghiệp vụ |
| 422 | `VALIDATION_ERROR` | Dữ liệu gửi lên sai định dạng hoặc thiếu |
| 500 | `SERVER_ERROR` | Lỗi server; không lộ chi tiết kỹ thuật ra ngoài |

## 2. Endpoint

Các endpoint đợt 1 đến 8 dưới đây đã duyệt.

### Đợt 1: Nền

| Method, path | Quyền | Mô tả |
|---|---|---|
| `GET /api/health` | Không cần đăng nhập | Kiểm tra server và kết nối database chạy. Trả `{ "data": { "status": "ok" } }` |

Đợt 1 chủ yếu là phần dựng bên trong (router, kết nối PDO, session, kiểm quyền, định dạng lỗi ở mục 1), không có thêm endpoint.

### Đợt 2: Đăng nhập và tài khoản

**`POST /api/auth/login`**: không cần đăng nhập, không cần CSRF.
- Request: `{ "username": "thungan.01", "password": "123456" }`
- 200: `{ "data": { "user": { "id": 3, "full_name": "Minh", "staff_code": "TN01", "role": "cashier" }, "csrf_token": "..." } }`
- Lỗi: 422 `VALIDATION_ERROR` (thiếu trường); 401 `LOGIN_FAILED` (sai tên hoặc mật khẩu, hoặc tài khoản bị khóa; cùng một thông báo để không lộ tài khoản nào tồn tại).
- Server đổi `session_id` sau khi đăng nhập [ĐX]. Vai trò lấy theo tài khoản, không chọn ở màn đăng nhập [D-64].

**`POST /api/auth/logout`**: mọi vai trò. 200 `{ "data": null }`. Hủy session.

**`GET /api/auth/me`**: mọi vai trò. 200 trả `user` và `csrf_token` như login. Frontend gọi khi mở app để biết còn đăng nhập không.

**Tài khoản** (admin tạo, không có đăng ký [D-64], admin chỉ quản lý hệ thống [D-04]):

| Method, path | Quyền | Request | Ghi chú |
|---|---|---|---|
| `GET /api/users` | admin | | Danh sách, không trả `password_hash` |
| `POST /api/users` | admin | `username, password, full_name, staff_code, role` | 409 `USERNAME_TAKEN`, `STAFF_CODE_TAKEN` |
| `PATCH /api/users/{id}` | admin | Một hoặc nhiều trường: `full_name, role, is_active, password` | Không xóa tài khoản, chỉ khóa (`is_active: false`). Admin không tự khóa chính mình (409 `CANNOT_DISABLE_SELF`) |

### Đợt 3: Thực đơn và bàn

**`GET /api/menu`**: waiter, cashier, barista, manager.
- Trả danh mục đang bật, mỗi danh mục kèm món `available` và `sold_out`; món `discontinued` không trả [D-58].
- 200:
  ```json
  { "data": [ { "id": 1, "name": "Cà phê", "products": [
      { "id": 1, "name": "Cà phê sữa", "price": 35000, "description": null, "image_path": null,
        "status": "available", "has_sweetness": true, "has_bitterness": true, "has_ice": true } ] } ] }
  ```

**Quản lý thực đơn** (manager [D-64]):

| Method, path | Request | Ghi chú |
|---|---|---|
| `GET /api/categories` | | Kể cả danh mục đã tắt |
| `POST /api/categories` | `name, sort_order` | 409 `NAME_TAKEN` |
| `PATCH /api/categories/{id}` | `name, sort_order, is_active` | |
| `GET /api/products` | Lọc `?category_id=&status=` | Kể cả món ngừng bán |
| `POST /api/products` | `category_id, name, price, description, has_sweetness, has_bitterness, has_ice` | `price` > 0 |
| `PATCH /api/products/{id}` | Các trường trên và `status` | Đổi giá không ảnh hưởng đơn cũ (đơn lưu giá lúc bán [D-64]) |

Ảnh món: chưa đặc tả, làm sau đợt 5.

**`GET /api/tables`**: waiter, cashier, manager.
- Lọc `?area_id=`. Mặc định trả các khu vực phù hợp bộ lọc, kể cả khu vực chưa có bàn đang bật. Trong mỗi khu vực chỉ trả bàn đang bật (`is_active = true`), kèm trạng thái tính từ lượt khách đang mở [D-31, D-41, D-79].
- Hỗ trợ `?include_inactive=1` (chỉ `manager`; `waiter` truyền lên trả `403 FORBIDDEN`) [D-67]: trả thêm cả bàn đã tắt (`is_active = false`), đồng thời bổ sung `sort_order` cho khu vực và `sort_order`, `is_active` cho từng bàn. Trạng thái bật/tắt áp dụng theo từng bàn [D-79].
- 200 (mặc định):
  ```json
  { "data": [ { "id": 1, "name": "Tầng trệt", "tables": [
      { "id": 1, "code": "B01", "status": "occupied", "session": { "id": 1, "started_at": "2026-11-16T08:05:00+07:00", "order_count": 1 } },
      { "id": 3, "code": "B03", "status": "empty", "session": null } ] } ] }
  ```
- 200 khi có `?include_inactive=1` (chỉ `manager`): mỗi khu vực có thêm `"sort_order": 1`, mỗi bàn có thêm `"sort_order": 1, "is_active": true`.
- Không có số khách [D-10].

**Quản lý khu vực và bàn** (manager [D-64]): `POST /api/table-areas` (`name, sort_order`), `PATCH /api/table-areas/{id}` (`name, sort_order`), `POST /api/tables` (`area_id, code, sort_order`), `PATCH /api/tables/{id}` (`area_id, code, sort_order, is_active`). 409 `CODE_TAKEN`; không tắt được bàn đang có khách (409 `TABLE_OCCUPIED`).

### Đợt 4: Ca thu ngân

**`GET /api/shifts/current`**: mọi vai trò trừ admin.
- 200 khi có ca mở: `{ "data": { "id": 1, "code": "CA1611-01", "cashier": { "id": 3, "full_name": "Minh", "staff_code": "TN01" }, "opened_at": "...", "opening_cash": 500000 } }`
- 200 khi chưa có ca: `{ "data": null }`. Phục vụ dùng để hiện trạng thái "Chưa mở ca" và chặn bán [D-38].

**`POST /api/shifts`**: cashier. Thu ngân tự mở ca [D-47].
- Request: `{ "opening_cash": 500000 }` (số nguyên ≥ 0).
- 201: ca vừa mở (cùng dạng `current`). Server tự sinh `code`.
- Lỗi: 409 `SHIFT_ALREADY_OPEN` (đã có ca mở, kèm tên thu ngân đang giữ ca) [D-47].

**`GET /api/shifts`**: cashier. Chỉ trả các ca **của chính tài khoản này** [D-32].
- Lọc `?date=2026-11-16`. Trả `id, code, status, opened_at, closed_at, opening_cash, closing_cash_counted, expected_cash`.

**`GET /api/shifts/{id}/summary`**: cashier (chỉ ca của mình).
- 200:
  ```json
  { "data": {
      "shift": { "id": 1, "code": "CA1611-01", "status": "open", "opened_at": "...", "closed_at": null },
      "opening_cash": 500000,
      "cash_in": 58000, "cash_refund": 42000,
      "transfer_in": 77000, "transfer_refund": 0,
      "expected_cash": 516000,
      "closing_cash_counted": null, "difference": null,
      "transactions": [
        { "order_code": "SC-1611-001", "type": "payment", "method": "cash", "amount": 30000,
          "handled_by": { "full_name": "Tuấn Anh", "staff_code": "PV01", "role": "waiter" }, "reason": null, "created_at": "..." },
        { "order_code": "SC-1611-003", "type": "refund", "method": "cash", "amount": 42000,
          "handled_by": { "full_name": "Quản lý", "staff_code": "QL01", "role": "manager" }, "reason": "Khách đổi yêu cầu", "created_at": "..." } ] } }
  ```
- Mỗi giao dịch ghi rõ ai thu và vai trò, để biết đơn nào phục vụ thu, đơn nào thu ngân thu [D-33]. Hoàn tiền tính vào ca của đơn [D-49].
- `data.invoices` liệt kê hóa đơn của ca, mới nhất trước, kể cả hóa đơn của đơn đã hủy hoặc đơn 0 đồng [D-77]. Mỗi dòng gồm `order_id, order_code, status, invoice_no, total, issued_at, print_count, last_printed_at`. `total` là số tiền trên hóa đơn khi phát hành.

**`POST /api/shifts/{id}/close`**: cashier (chỉ ca của mình, đang mở).
- Request: `{ "closing_cash_counted": 516000, "note": null }`.
- Server tính và lưu `expected_cash`, đổi ca sang `closed`. 200 trả `summary` như trên.
- Lỗi: 409 `SHIFT_NOT_OPEN` nếu ca đã kết. Nếu tiền mặt dự kiến âm, trả 409 `NEGATIVE_EXPECTED_CASH` và giữ ca mở để đối soát [D-70].

### Đợt 5: Bán hàng (đợt lõi)

Thanh toán xong mới có đơn; tạo đơn, món, tiền, lượt bàn, hóa đơn trong **một transaction** [D-25, D-26, ĐX].

**`POST /api/orders/preview`**: waiter, cashier. Tính tiền trước khi thanh toán, **không lưu gì**.
- Request:
  ```json
  { "order_type": "dine_in", "table_id": 1, "voucher_code": "CAFE5",
    "items": [ { "product_id": 1, "quantity": 1, "sweetness": "less", "bitterness": "normal", "ice": "less", "note": null } ] }
  ```
- 200:
  ```json
  { "data": { "subtotal": 35000, "discount": 5000, "total": 30000,
      "voucher": { "code": "CAFE5", "discount_type": "amount", "discount_value": 5000 },
      "items": [ { "product_id": 1, "product_name": "Cà phê sữa", "unit_price": 35000, "quantity": 1, "line_total": 35000 } ] } }
  ```
- Voucher sai không làm hỏng cả preview: trả 200 với `"voucher": null` và `"voucher_error": "VOUCHER_EXPIRED"`, để màn hình hiện dòng báo lỗi dưới ô voucher.

**`POST /api/orders`**: waiter (chỉ `dine_in`), cashier (`takeaway` hoặc `dine_in`) [D-78]. Thu ngân xếp khách mới vào bàn trống. Nếu bàn đã có khách khi thanh toán, trả 409 `TABLE_OCCUPIED`.
- Request: như preview, thêm `payment`:
  ```json
  { "client_request_id": "8f2c1e4a-3b7d-4c55-9a10-2f6e8d1b0c3e",
    "order_type": "dine_in", "table_id": 1, "voucher_code": "CAFE5",
    "items": [ { "product_id": 1, "quantity": 1, "sweetness": "less", "bitterness": "normal", "ice": "less", "note": null } ],
    "payment": { "method": "cash", "received_amount": 50000 } }
  ```
  - `client_request_id` **bắt buộc**: chuỗi ngẫu nhiên (UUID) do frontend tạo **một lần khi mở màn thanh toán**; bấm lại hoặc gửi lại thì dùng đúng mã cũ [D-66].
  - `table_id` bắt buộc khi `dine_in`, không gửi khi `takeaway`.
  - `received_amount` chỉ dùng khi `cash`, phải ≥ tổng tiền [D-64].
  - Món không cho tùy chỉnh (ví dụ trà không có độ đắng) thì trường đó phải `null`.
- 201:
  ```json
  { "data": { "id": 1, "code": "SC-1611-001", "order_type": "dine_in", "table": { "id": 1, "code": "B01" },
      "subtotal": 35000, "discount": 5000, "total": 30000,
      "payment": { "method": "cash", "amount": 30000, "received_amount": 50000, "change": 20000 },
      "invoice_no": "HD-1611-001", "paid_at": "...",
      "items": [ { "id": 1, "product_name": "Cà phê sữa", "quantity": 1, "unit_price": 35000, "status": "waiting" } ] } }
  ```
- **Gửi trùng:** `client_request_id` đã có đơn thì trả **200** với đúng đơn đó, không tạo đơn mới, không thu tiền lần hai [D-66]. Mã đã dùng bởi người khác: 409 `REQUEST_ID_CONFLICT`.
- Server làm theo thứ tự, lỗi ở bước nào thì không lưu gì:
  1. Có ca mở, nếu không: 409 `NO_OPEN_SHIFT` [D-38].
  2. Vai trò khớp loại đơn, nếu không: 403 `ORDER_TYPE_NOT_ALLOWED`.
  3. Bàn tồn tại và đang bật; món tồn tại và `available`, nếu không: 409 `PRODUCT_UNAVAILABLE` (kèm `product_id`) [D-58].
  4. Voucher (nếu có): tồn tại và bật (422 `VOUCHER_INVALID`), còn hạn (422 `VOUCHER_EXPIRED`), còn lượt (422 `VOUCHER_USED_UP`) [D-48]. Tối đa một voucher [D-57].
  5. Tính tiền. Percent: `discount = floor(subtotal × value / 100)`; amount: `discount = min(value, subtotal)` [ĐX].
  6. Tiền mặt thiếu: 422 `INSUFFICIENT_CASH`.
  7. Bàn chưa có lượt mở thì tạo lượt mới (bàn thành Có khách) [D-31]; có rồi thì gắn đơn vào lượt đó (gọi thêm là đơn mới [D-28]).
   8. Lưu đơn `paid`, món `waiting` (vào hàng chờ pha chế), hóa đơn, tăng `used_count` của voucher. Với tổng tiền lớn hơn 0, ghi dòng `payment` với `handled_by` là người đang đăng nhập [D-33].
- Với đơn có tổng tiền bằng 0, bỏ qua dòng giao dịch thanh toán và trả `"payment": null` khi tạo, gửi lại yêu cầu hoặc xem chi tiết đơn [D-71].

**`GET /api/orders/{id}`**: waiter, cashier, manager. Chi tiết đơn như response ở trên, thêm trạng thái từng món, lý do hủy hoặc đổi, các giao dịch hoàn hoặc thu thêm.

### Đợt 6 (Đã duyệt): Pha chế và vận hành bàn

**`GET /api/barista/queue`**: barista.
- Trả danh sách món có `status` là `waiting` hoặc `preparing` thuộc các đơn `orders.status = 'paid'`, sắp xếp cũ trước (`created_at ASC, id ASC`) [P-07].
- 200:
  ```json
  { "data": [ { "id": 1, "order_id": 1, "order_code": "SC-1611-001", "order_type": "dine_in",
      "table": { "id": 1, "code": "B01" }, "product_name": "Cà phê sữa", "quantity": 1,
      "sweetness": "less", "bitterness": "normal", "ice": "less", "note": null,
      "status": "waiting", "created_at": "2026-11-16T08:05:00+07:00" } ] }
  ```
  (`table` là `null` nếu `order_type = "takeaway"`).

**`PATCH /api/order-items/{id}/status`**: barista, waiter.
- Request: `{ "status": "preparing" }` (giá trị hợp lệ: `preparing`, `done`, `served`).
- Chỉ cho chuyển tiến từng bước theo đúng vai trò [P-06, D-12, D-64]:
  - `barista`: `waiting → preparing`, `preparing → done` (ghi `prepared_by` khi sang `done`).
  - `waiter`: `done → served` (ghi `served_by`, `served_at`).
- Lỗi: `404 NOT_FOUND`; `403 FORBIDDEN` (sai vai trò với bước chuyển đó); `409 INVALID_STATUS_TRANSITION` (món không ở trạng thái trước đó, hoặc đã `cancelled`/`replaced`).
- 200: trả lại đối tượng món vừa cập nhật.

**`GET /api/tables/{id}/orders`**: waiter, manager. Mỗi đơn có thêm `seller_role`, vai trò hiện tại của người tạo đơn, để phục vụ nhận diện đơn do thu ngân xếp bàn [D-78].
- Kiểm tra bàn tồn tại (`404 NOT_FOUND`). Trả trạng thái bàn, lượt khách đang mở (`ended_at IS NULL`) và các đơn thuộc lượt đó, kèm từng món (bao gồm cả món `cancelled`, `replaced` kèm nhãn và lý do [D-29]).
- 200 khi bàn trống: `{ "data": { "table": { "id": 3, "code": "B03", "status": "empty" }, "session": null, "orders": [] } }`.

**`POST /api/tables/{id}/release`**: waiter [D-41, D-51, D-61].
- Trả bàn không điều kiện [D-51]: đóng lượt khách đang mở của bàn (`ended_at = NOW()`, `ended_by` = người đang đăng nhập).
- Lỗi: `404 NOT_FOUND`; `409 TABLE_ALREADY_EMPTY` (bàn đang trống).
- 200: `{ "data": { "table_id": 1, "status": "empty", "ended_at": "2026-11-16T09:15:00+07:00" } }`.

**`POST /api/tables/{id}/transfer`**: waiter [D-34, D-42, D-53].
- Request: `{ "target_table_id": 4 }`.
- Chạy trong **một transaction**:
  1. Bàn nguồn và bàn đích phải tồn tại (`404 NOT_FOUND`); bàn đích phải đang bật và khác bàn nguồn (`422 VALIDATION_ERROR`).
  2. Bàn nguồn phải đang có khách (`409 SOURCE_TABLE_EMPTY`).
  3. Nếu bàn đích đang trống: tạo lượt `table_sessions` mới; nếu bàn đích đang có khách (gộp bàn [D-42]): dùng lượt đang mở của bàn đích.
  4. Cập nhật `orders.table_session_id` của toàn bộ đơn thuộc lượt bàn nguồn sang lượt bàn đích — **các đơn giữ riêng, không gộp đơn** [D-53].
  5. Đóng lượt khách của bàn nguồn (`ended_at = NOW()`, `ended_by` = người đang đăng nhập).
- 200: `{ "data": { "from_table_id": 1, "to_table_id": 4, "target_session_id": 3, "moved_orders": 2 } }`.

### Đợt 7: Manager xử lý sau thanh toán và quản lý voucher

**`GET /api/orders`** (đã duyệt, D-74): manager.
- Lọc `?shift_id=&status=&code=`. Nếu không truyền `shift_id`, mặc định lọc theo ca đang mở (`shifts.status = 'open'`; chưa có ca mở thì trả `[]`), sắp xếp mới nhất trước (`paid_at DESC`). Bộ lọc mã đơn áp dụng trong ca được chọn hoặc ca đang mở [D-79].
- 200: danh sách đơn gồm `id, code, order_type, table, shift_id, status, subtotal, discount, total, net_amount, paid_at, item_count`.

#### Hủy hoặc đổi từng món (đã duyệt, D-76)

**Quy tắc chung cho hủy hoặc đổi món của manager** (mỗi thao tác chạy trong **một transaction**):
- Chỉ `manager` thực hiện, bắt buộc gửi `reason` (không rỗng, tối đa 255 ký tự) [D-06, D-29, D-35].
- Đơn phải tồn tại (`404 NOT_FOUND`), ở trạng thái `paid` (`409 ORDER_ALREADY_CANCELLED`), và **ca của đơn (`orders.shift_id`) phải còn `open`** — nếu ca đã `closed` trả `409 SHIFT_ALREADY_CLOSED` [D-52].
- Mọi dòng thu thêm/hoàn tiền ghi `shift_id = orders.shift_id` [D-49], `handled_by` = manager đang đăng nhập, `method` ghi theo cách thực tế đưa hoặc nhận tiền (`cash` hoặc `transfer`) [D-62].
- Phân bổ giảm giá chỉ trên các dòng món gốc theo tỷ lệ thành tiền, lấy phần nguyên. Dồn phần dư vào dòng gốc cuối theo ID, tối đa bằng thành tiền còn lại của dòng. Nếu còn dư, tiếp tục với dòng đứng trước. Giữ phân bổ này khi hủy hoặc đổi món [D-76].
- Khi thay thế, giá ghi trên dòng món mới là giá tại lúc đổi. Dùng giá đó nhân số lượng nếu dòng này được hủy hoặc đổi tiếp. Món thay thế không nhận thêm phần giảm từ voucher của đơn gốc [D-76].

**`POST /api/orders/{id}/items/{item_id}/cancel`**: manager [D-29, D-30, D-60].
- Request: `{ "reason": "Khách đổi yêu cầu", "refund_method": "cash" }`.
- Hủy được món ở trạng thái `waiting`, `preparing`, `done`, hoặc `served` [D-30]; món đã `cancelled` hoặc `replaced` trả `409 ITEM_ALREADY_PROCESSED`.
- Tiền hoàn theo số tiền của dòng món đã ghi nhận, áp dụng phần giảm cố định nếu là món gốc [D-60, D-76].
- Đổi món sang `status = 'cancelled'`, ghi `cancelled_by, cancelled_at, cancel_reason`; nếu số tiền hoàn > 0 thì ghi dòng `refund` vào `payment_transactions`.
- 200: trả chi tiết đơn sau cập nhật (như `GET /api/orders/{id}`).

**`POST /api/orders/{id}/items/{item_id}/replace`**: manager [D-29, D-36, D-60, D-62].
- Request:
  ```json
  { "reason": "Khách đổi sang Bạc xỉu",
    "new_item": { "product_id": 3, "quantity": 1, "sweetness": "normal", "bitterness": "normal", "ice": "normal", "note": null },
    "settlement_method": "cash",
    "received_amount": 10000 }
  ```
- Món cũ phải ở `waiting`, `preparing`, `done`, hoặc `served` (`409 ITEM_ALREADY_PROCESSED` nếu đã `cancelled`/`replaced`). Món mới phải tồn tại và `available` (`409 PRODUCT_UNAVAILABLE`).
- Món cũ đổi sang `status = 'replaced'` kèm `cancelled_by, cancelled_at, cancel_reason`; tạo dòng món mới trong đơn với `status = 'waiting'` và `replaces_item_id = item_id`.
- Chênh lệch `diff = new_line_total - old_discounted_amount` [D-60]:
  - `diff > 0`: bắt buộc `settlement_method` (`cash`|`transfer`); nếu `cash` thì kiểm `received_amount >= diff` (`422 INSUFFICIENT_CASH`); ghi dòng `extra_charge`.
  - `diff < 0`: bắt buộc `settlement_method` (`cash`|`transfer`); ghi dòng `refund` với `amount = abs(diff)`.
  - `diff = 0`: không ghi dòng giao dịch mới (do `amount > 0`).
- 200: trả chi tiết đơn sau cập nhật kèm `settlement: { "type": "extra_charge"|"refund"|"none", "amount": 3000, "change": 7000 }`.

#### Hủy cả đơn (đã duyệt, D-75)

**`POST /api/orders/{id}/cancel`**: manager [D-35, D-50, D-62, D-75].
- Request: `{ "reason": "Khách hủy đơn", "refund_method": "cash" }`. Lý do bắt buộc, tối đa 255 ký tự. Phương thức hoàn là `cash` hoặc `transfer`.
- Đơn phải tồn tại (`404 NOT_FOUND`), còn ở trạng thái `paid` (`409 ORDER_ALREADY_CANCELLED` nếu đã hủy) và thuộc ca còn mở (`409 SHIFT_ALREADY_CLOSED` nếu ca đã kết).
- Đổi `orders.status = 'cancelled'` kèm `cancelled_by, cancelled_at, cancel_reason`; đổi các món chưa `cancelled`/`replaced` sang `cancelled` với cùng lý do.
- Hoàn **100% số tiền thực tế còn lại của đơn** (`SUM(payment + extra_charge) - SUM(refund)` hiện có) [D-50]; nếu > 0 thì ghi dòng `refund` với `method = refund_method`.
- Cập nhật đơn, món và khoản hoàn trong cùng một transaction. Giao dịch hoàn ghi vào ca của đơn, kèm tài khoản quản lý đang đăng nhập và lý do.
- 200: trả chi tiết đơn sau cập nhật.

#### Quản lý voucher (đã duyệt, D-74)

Quyền `manager` [D-43, D-48, D-57].

| Method, path | Request | Ghi chú |
|---|---|---|
| `GET /api/vouchers` | Lọc `?is_active=` | Danh sách `id, code, discount_type, discount_value, expires_at, usage_limit, used_count, is_active, created_at` |
| `POST /api/vouchers` | `code, discount_type, discount_value, expires_at, usage_limit` | `discount_type`: `percent` (1..100) hoặc `amount` (> 0); `usage_limit > 0`; 409 `CODE_TAKEN`. Trả 201 |
| `PATCH /api/vouchers/{id}` | Một hoặc nhiều trường: `expires_at, usage_limit, is_active` | Kiểm `usage_limit >= used_count` (422 `VALIDATION_ERROR`) |

### Đợt 8 (đã duyệt, D-77): Hóa đơn

**`GET /api/orders/{id}/invoice`**: waiter, cashier, manager.
- 200: trả `store_settings` (`store_name, address, phone, wifi_info, bill_footer`), `invoice` (`invoice_no, issued_at, issued_by, print_count, last_printed_at`) và `order` theo cấu trúc chi tiết đơn, gồm món và giao dịch. `issued_by` gồm `id, full_name, staff_code`.

**`POST /api/orders/{id}/invoice/print`**: waiter, cashier, manager.
- Tăng `invoices.print_count` thêm 1 và cập nhật `last_printed_at = NOW()`.
- Bộ đếm ghi nhận yêu cầu in từ ứng dụng. Trình duyệt và máy in xử lý việc in giấy.
- 200: `{ "data": { "invoice_no": "HD-1611-001", "print_count": 2, "last_printed_at": "2026-11-16T08:06:00+07:00" } }`.

### Đợt 9 (đã duyệt, D-80): Doanh thu của quán

**`GET /api/reports/revenue`**: manager.
- Query `?period=day|week|month&date=YYYY-MM-DD`. Mặc định `period=day` và `date` là ngày hiện tại tại Việt Nam. Ngày tham chiếu phải hợp lệ. Kỳ không hợp lệ hoặc nằm ngoài phạm vi ngày hỗ trợ trả 422 `VALIDATION_ERROR`.
- `start_date` và `end_date` là ngày đầu và cuối kỳ, tính cả hai ngày. Tuần từ thứ Hai đến Chủ nhật. Tháng theo lịch dương.
- Báo cáo lấy các dòng `payment_transactions` có `created_at` trong kỳ theo giờ Việt Nam, gồm tiền mặt và chuyển khoản. `sales` cộng các dòng `payment` (tiền thanh toán ban đầu sau voucher), `extra_charges` cộng các dòng `extra_charge` và `refunds` cộng các dòng `refund`. `net_revenue = sales + extra_charges - refunds` và có thể âm.
- 200: `{ "data": { "period": "day", "date": "2026-11-16", "start_date": "2026-11-16", "end_date": "2026-11-16", "sales": 135000, "extra_charges": 0, "refunds": 42000, "net_revenue": 93000 } }`. Các số tiền là số nguyên VND. Kỳ không có giao dịch trả bốn số tiền bằng 0.

### Đợt 10 (đã duyệt, D-81, D-82): Tài khoản nhân viên vận hành

**`GET /api/management/staff`**: manager.
- Đọc tài khoản hiện có thuộc các vai trò `cashier`, `waiter` và `barista`. Gồm cả tài khoản đã khóa. Sắp xếp theo vai trò, họ tên và mã nhân viên.
- 200: `{ "data": [ { "id": 3, "staff_code": "TN01", "full_name": "Minh", "role": "cashier", "is_active": true } ] }`. Trả danh sách rỗng nếu chưa có nhân viên thuộc các vai trò trên. `is_active` là quyền đăng nhập của tài khoản.
- Chỉ trả các trường trong ví dụ. API đợt 2 dành cho Admin quản trị tài khoản.

**`PATCH /api/management/staff/{id}`**: manager [D-82], dùng CSRF theo quy ước chung.
- Request chỉ nhận `{ "full_name": "Nguyễn Văn Minh" }`. Họ tên được cắt khoảng trắng hai đầu, bắt buộc có nội dung và tối đa 100 ký tự. Dữ liệu sai hoặc có trường khác trả 422 `VALIDATION_ERROR`.
- Tài khoản đích phải đang thuộc vai trò `cashier`, `waiter` hoặc `barista`. ID ngoài phạm vi hoặc không tồn tại trả 404 `NOT_FOUND`.
- 200: trả bản ghi nhân viên sau cập nhật, cùng cấu trúc một dòng trong `GET /api/management/staff`.

### V2 · Hồ sơ nhân sự và lịch phân công (PM duyệt 04/12/2026)

Các đường dẫn sau thuộc `/api/management`, yêu cầu phiên manager. Thao tác ghi kiểm tra CSRF. ID hồ sơ độc lập với ID tài khoản POS. API tài khoản đợt 10 tiếp tục phục vụ Cài đặt.

| Phương thức và đường dẫn | Dữ liệu và kết quả |
|---|---|
| GET /employees | Danh sách hồ sơ, vị trí, điện thoại, ngày làm và đơn giá hiện hành. |
| GET /employees/{id} | Chi tiết hồ sơ, thông tin ngân hàng và lịch sử đơn giá. |
| POST /employees | Tạo hồ sơ đang làm. Nhận full_name, position (barista/waiter/cashier), hourly_rate (VND), tùy chọn phone, identity_no, address, bank, bank_account. Trả 201 và id. |
| PATCH /employees/{id} | Ghi biểu mẫu hồ sơ với các trường như khi tạo và employed. Khi nghỉ cần ended_on hợp lệ. Thay đổi đơn giá có hiệu lực từ ngày hiện tại. Trả id. |
| POST /templates | Tạo ca mẫu gồm name, starts và ends (HH:MM), số người cần barista, waiter, cashier. Hai giờ khác nhau, kết thúc sớm hơn bắt đầu là qua đêm. Trả 201 và id. |
| GET /schedule?date=YYYY-MM-DD | Trả monday, sunday, templates và assignments của tuần chứa ngày đó. |
| POST /assignments | Nhận employee_id, template_id và work_date. Trả 201 và id. Trùng phân công, nghỉ việc hoặc đã duyệt nghỉ trả 409. |
| DELETE /assignments/{id} | Bỏ đúng lượt phân ca, trả removed. |
| GET /schedule/review?date=YYYY-MM-DD | Cảnh báo chênh giờ cùng vị trí, trùng/quá giờ, thiếu người, chấm công và tổng lương ước tính theo đơn giá từng ngày. |

Lỗi chung gồm 401 khi chưa đăng nhập, 403 khi sai vai trò hoặc thiếu CSRF, 404 khi không tìm thấy và 422 khi đầu vào sai.

### Cài đặt quản lý (PM duyệt 05/12/2026)

GET /api/management/settings trả limits (9 ngưỡng và phu_cap_dem), email và devices (thông tin máy quầy). PATCH cùng đường dẫn nhận các khóa cần lưu, trả cấu hình đã lưu. Hai thao tác yêu cầu manager, PATCH kiểm tra CSRF. Email rỗng để bỏ địa chỉ. Mức phụ cấp dưới 30% yêu cầu confirm_night_rate=true. Không nhập thông tin xác thực của máy quầy.

GET settings cũng trả trạng thái khóa quầy và thông tin công khai của tài khoản hiện tại. Manager dùng POST /api/management/counter/unlock để đặt lại trạng thái khóa, POST /api/management/employees/{id}/pin để cấp PIN mới cho người đang làm, POST /api/management/password để đổi mật khẩu của chính mình bằng current_password và new_password. Cả ba yêu cầu CSRF. PIN mới chỉ trả trong lần cấp.

### Trợ lý Moki của quản lý

GET và DELETE /api/ai/lich-su đọc và xóa hội thoại riêng của manager hiện tại. POST /api/ai/chat nhận cau_hoi (1–1000 ký tự), trả luồng NDJSON. POST /api/ai/workspace nhận tool và tham_so, tính lại kết quả với dữ liệu MariaDB hiện tại. Mọi thao tác ghi yêu cầu session manager và CSRF.

## 3. Quy tắc tương thích frontend và backend

- Frontend **không tự định nghĩa endpoint**. Cần endpoint thì đề xuất theo mục 6.
- Chỉ gọi endpoint "Đã duyệt" như hợp đồng. Endpoint "Đề xuất" có thể còn đổi.
- Thay đổi database schema cần được PM hiện tại phê duyệt.

## 4. Database schema

- Thiết kế: [docs/database-design.md](database-design.md), phiên bản 0.1. PM cho viết SQL ngày 17/11/2026.
- Script: [`database/smartcoffee_v2.sql`](../database/smartcoffee_v2.sql), database `smartcoffee_v2`, 13 bảng. **PM đã import và kiểm thử trên XAMPP ngày 17/11/2026**, ràng buộc "một ca mở" chặn đúng.
- Bản cũ `database/smartcoffee_pos.sql` (luồng cũ) đã xóa khỏi `main` ngày 17/11, còn trong lịch sử git.
- Giá trị liệt kê: xem các cột `ENUM` trong [database-design.md](database-design.md), mục 3.

## 5. Trạng thái các đợt sau (Đề xuất ở mục 2)

- Đợt 7 và 8 đã được duyệt theo D-74 đến D-77. Đợt 9 đã được duyệt theo D-80. Đợt 10 đã được duyệt theo D-81 và D-82.

## 6. Quy trình đề xuất và phê duyệt thay đổi

Áp dụng cho mọi thay đổi endpoint, định dạng request/response, cấu trúc dữ liệu hoặc database schema.

1. **Phát hiện vấn đề:** ai cũng có quyền, kể cả AI.
2. Gửi đề xuất cho PM hiện tại (comment Jira). Nêu vấn đề, **tối đa 2 phương án**, khuyến nghị và tác động lên frontend, backend, database, tài liệu.
3. PM hiện tại xác nhận rõ các thay đổi được phê duyệt.
4. **Thực hiện:** sau khi được phê duyệt mới sửa. Cập nhật tài liệu này trong cùng commit với thay đổi.
5. Không tự ý thay đổi hợp đồng đã chốt dù tin rằng đề xuất là đúng.

## 7. Việc đang chờ PM quyết

- Chưa có đề xuất API trong mục 2 đang chờ phê duyệt.
