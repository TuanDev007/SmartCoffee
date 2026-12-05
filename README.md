# SmartCoffee

Phần mềm quản trị quán cà phê và POS cho **một quán** (luồng **thanh toán trước, pha sau**). Nhóm 2, môn WEB212.

Quy tắc nghiệp vụ gốc nằm tại [docs/business-rules.md](docs/business-rules.md), hợp đồng API nằm tại [docs/api-contract.md](docs/api-contract.md), thiết kế CSDL nằm tại [docs/database-design.md](docs/database-design.md).

## Trạng thái

| Phần | Trạng thái |
|---|---|
| Cơ sở dữ liệu (`database/smartcoffee_v2.sql`) | Đã có script 13 bảng theo luồng thanh toán trước, pha sau; đã import và kiểm thử trên MariaDB |
| Backend (`backend/`) | API đợt 1–10, gồm điều chỉnh món, hóa đơn, báo cáo doanh thu và cài đặt họ tên nhân viên |
| Frontend (`frontend/`) | Đăng nhập, POS, sơ đồ bàn, hàng chờ pha chế và quản lý. `pos-v2-mvc` là prototype tĩnh tham khảo |
| Tài liệu (`docs/`) | Hợp đồng API đợt 1–10 đã duyệt. Nhật ký quyết định ghi quyền xem doanh thu, danh sách nhân viên và cài đặt tài khoản |

Setup dùng intro và landing page có sẵn trong `old-version/` làm lối vào POS.

## Cấu trúc & Phân công (đã chốt theo D-69)

```text
backend/
  public/            Điểm vào duy nhất của API (index.php)
  config/            Cấu hình kết nối CSDL, hằng số
  routes/            Khai báo đường dẫn API
  app/Core/          Router, kết nối PDO, định dạng JSON, xác thực
  app/Controllers/   Nhận request, trả JSON
  app/Models/        Truy vấn CSDL
  app/Middleware/    Kiểm tra đăng nhập, vai trò và CSRF
frontend/
  login/             Màn đăng nhập chung (không chọn vai trò)
  phuc-vu/           Sơ đồ bàn, chọn món và thanh toán tại bàn
  thu-ngan/          Mở ca, POS bán mang đi, tổng kết ca và kết ca
  pha-che/           Hàng chờ và cập nhật trạng thái món
  quan-ly/           Quản lý quán, doanh thu, nhân viên và cài đặt tài khoản theo vai trò
  shared/            API client, CSS và UI component dùng chung
  pos-v2-mvc/        Prototype tĩnh tham khảo
database/            Script MySQL (smartcoffee_v2.sql)
docs/                Tài liệu nghiệp vụ, thiết kế DB, hợp đồng API và báo cáo
old-version/         Phiên bản cũ, giữ nguyên để tham khảo
```

| Thư mục | Phụ trách |
|---|---|
| `backend/`, `database/` | Hùng |
| `frontend/login`, `frontend/phuc-vu`, `frontend/thu-ngan` | Tuấn Anh |
| `frontend/pha-che`, `frontend/quan-ly`, `frontend/shared` | Huy |

## Chạy nhanh trên Windows

1. Bật MySQL/MariaDB. Nếu dùng XAMPP, bật MySQL trong XAMPP Control Panel.
2. Nếu kết nối khác mặc định XAMPP, chép `backend/config/config.example.php` thành `backend/config/config.php` và chỉnh thông tin kết nối.
3. Bấm đúp `setup.bat` ở thư mục gốc. Setup tìm PHP 8.1+ trong PATH hoặc tại `C:\xampp\php\php.exe`, khởi động máy chủ cục bộ và mở intro SmartCoffee. Giữ cửa sổ setup mở trong lúc sử dụng.
4. Khi intro tải xong, chọn **ENTER EXPERIENCE** và cuộn đến phần pha chế, rồi chọn **Vào trang chủ SmartCoffee**. Trên landing page, chọn **Đăng nhập nhân viên** ở thanh điều hướng hoặc trong menu điện thoại để vào hệ thống.

Để vào thẳng màn đăng nhập nhân viên, mở terminal tại thư mục dự án và chạy `.\setup.bat -Pos`. Thêm `-Port 8080` để chọn cổng hoặc `-NoBrowser` để chỉ khởi động máy chủ. Dùng `.\setup.bat -Help` để xem các tùy chọn.

Setup phục vụ trực tiếp mã nguồn trong thư mục hiện tại. Sau khi cập nhật giao diện hoặc API, tải lại trang để dùng bản mới. Tài khoản manager vào **Quản lý** để mở **Doanh thu**, **Nhân viên** hoặc **Cài đặt**.

Nếu dùng MySQL/MariaDB dưới dạng dịch vụ Windows, đặt **Startup type** thành **Automatic** trong **Services** để dịch vụ chạy cùng máy. Setup thử kết nối lại trong lúc dịch vụ đang khởi động và báo địa chỉ, cổng đã dùng nếu vẫn chưa kết nối được.

Nếu database chưa tồn tại, tài khoản kết nối cần quyền tạo database để setup nạp dữ liệu mẫu. Khi database đã có đủ bảng, setup dùng lại dữ liệu hiện có. Tài khoản mẫu được liệt kê ở mục Cơ sở dữ liệu.

## Cơ sở dữ liệu

`database/smartcoffee_v2.sql` tạo database `smartcoffee_v2` gồm 13 bảng, thiết kế ở [docs/database-design.md](docs/database-design.md). Yêu cầu MariaDB 10.4+ (XAMPP).

1. Mở XAMPP, bật **Apache** và **MySQL** (hoặc dùng MariaDB + PHP dev-router cục bộ).
2. Import `database/smartcoffee_v2.sql` vào MySQL/MariaDB.
3. Chép `backend/config/config.example.php` thành `backend/config/config.php` và chỉnh thông số kết nối đúng máy cá nhân.

Script bắt đầu bằng `DROP DATABASE IF EXISTS smartcoffee_v2`, chạy lại sẽ xóa dữ liệu cũ. Tài khoản mẫu: `admin`, `quanly.01`, `thungan.01`, `phucvu.01`, `phache.01`, mật khẩu `123456` (chỉ dùng khi phát triển).

## In hóa đơn

Mở hóa đơn từ chi tiết đơn hoặc từ danh sách hóa đơn trong tổng kết ca. Khi hộp thoại in xuất hiện, chọn máy in và khổ cuộn 80 mm trong thiết lập máy in hoặc trình điều khiển. SmartCoffee ghi lại số lượt bấm in từ ứng dụng.

## Làm việc nhóm

- Đọc kỹ [AGENTS.md](AGENTS.md) trước khi chỉnh sửa bất kỳ file nào.
- Mỗi việc là một task Jira (mã `SC-n`). Tên nhánh git theo mã task, ví dụ `SC-4-wireframe-pos`.
- Commit nhỏ theo Conventional Commits (`feat`, `fix`, `docs`, `refactor`, `test`, `chore` + mô tả tiếng Việt). Không sửa file ngoài phạm vi task, không tự commit/push khi chưa được PM cho phép.

### Dữ liệu Nhân sự và Xếp ca của bản v2

Bộ chạy Windows tạo bảng từ `database/workforce.sql`. Khi tạo mới toàn bộ database demo, setup nạp cả bộ mẫu nhân sự từ commit Sơn Hùng 134cd76. Với database demo có sẵn, chạy `php tools/local-pos.php --workforce-demo` để nhập một lần. Trên database đang sử dụng, lệnh setup thông thường chỉ tạo bảng còn thiếu. Việc nhập mẫu cần các bảng nhân sự trống và ghi dấu phiên bản trong cùng transaction. ID nguồn được giữ trong các bảng HR riêng. Tài khoản POS, mật khẩu, phiên đăng nhập và PIN chấm công không được nhập.

### Trợ lý Moki
Quản lý → Trợ lý Moki dùng giao diện và bộ công cụ từ nhánh son-hung (134cd76). Setup tạo bảng moki_messages trong MariaDB. Worker cần Python 3.10+ và openpyxl. Có thể đặt MOKI_PYTHON thành đường dẫn trình thông dịch trước khi mở setup. Chat dùng Ollama tại http://127.0.0.1:11434/api/chat với model qwen3:8b. Để đổi model cục bộ, đặt MOKI_MODEL. Giao diện đã build trong frontend/quan-ly/moki. Khi sửa giao diện gốc, chạy npm install và npm run build trong tools/moki-ui.
