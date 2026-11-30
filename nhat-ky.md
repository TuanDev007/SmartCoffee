# Nhật ký Smart Cafe mini

## 27/11/2026
### Đã làm
- Chốt `SPEC.md`: thêm đăng nhập chủ quán (bảng `tai_khoan`, tài khoản demo `admin01`), quy tắc xóa nhân viên và hủy ca (`trang_thai = da_huy`), nhân viên xem tổng giờ tháng sau khi nhập PIN, qwen3:8b tắt thinking, tham khảo Cloudy ở `D:\Claudeapp\butler`, đổi "Bốn bảng" thành "Tám bảng".
- Chốt `AGENTS.md`: thêm vào quy trình bước tự giải thích, tự sửa và ghi `nhat-ky.md`; chỉ commit khi được cho phép; agent gọi thẳng `backend\.venv\Scripts\python`; tạo `.claude/launch.json` khi dựng khung; cập nhật quy tắc xóa, đăng nhập, test lương.
- Tạo `CLAUDE.md` chỉ có dòng `@AGENTS.md` để Claude Code tự đọc AGENTS.md mỗi phiên.
- `git init` cho project, tạo `.gitignore` (bỏ qua `.env`, `.venv/`, `node_modules/`, `__pycache__/`, `*.db`).
- Commit đầu tiên `1cdd13d` "Chốt SPEC, AGENTS, CLAUDE cho v1" (4 file: SPEC.md, AGENTS.md, CLAUDE.md, .gitignore). Chưa push.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Commit khác push ở chỗ nào?
2. Vì sao .gitignore bỏ qua .venv?
3. Vì sao mật khẩu phải lưu dạng hash?

- ...

### Còn chưa hiểu
- ...

## 30/11/2026 (bước 1)
### Đã làm
- Bước 1 (dựng khung + dữ liệu giả), chưa commit:
- `backend/db.py`: tạo đủ 8 bảng SQLite theo SPEC.
- `backend/auth.py`: hàm băm (hash) PIN và mật khẩu dùng chung.
- `backend/seed.py`: tạo tài khoản `admin01`, 6 nhân viên, đơn giá giờ, 129 ca làm trong 30 ngày (cố ý để 3 ca thiếu Ra ca), tự `assert` kiểm tra dữ liệu.
- `backend/main.py`: FastAPI, API `GET /api/nhan-vien` (không trả pin_hash).
- `frontend/`: React (Vite), trang gọi `/api/nhan-vien` và hiện bảng nhân viên.
- `.claude/launch.json`: khai báo lệnh chạy backend và frontend.
- Chạy thử: `seed.py` báo "Kiểm tra OK: 6 nhân viên, 129 ca làm, 3 ca thiếu Ra ca"; mở `http://localhost:5173` thấy đúng bảng 6 nhân viên lấy từ API.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao PIN và mật khẩu lưu "salt:hash" thay vì chỉ lưu hash?
2. Vite proxy `/api` sang backend để làm gì, nếu bỏ proxy thì điều gì sẽ xảy ra khi gọi `fetch("/api/nhan-vien")`?
3. Vì sao `seed.py` xóa dữ liệu cũ trước khi tạo lại, thay vì cứ thêm vào?

- ...

### Còn chưa hiểu
- ...

## 30/11/2026 (bước 2)
### Đã làm
- Bước 2 (đăng nhập chủ quán + quản lý nhân viên + đơn giá), chưa commit:
- `backend/db.py`: thêm bảng `phien_dang_nhap` (lưu token phiên đăng nhập).
- `backend/auth.py`: thêm `tao_phien`, `kiem_tra_phien`, `xoa_phien` (phiên hết hạn sau 12 giờ).
- `backend/main.py`: viết lại — thêm `POST /api/dang-nhap`, `POST /api/dang-xuat`, `POST/PUT/DELETE /api/nhan-vien`, `POST /api/nhan-vien/{id}/don-gia`; mọi API quản lý bắt buộc cookie phiên hợp lệ (dependency `yeu_cau_dang_nhap`), thiếu thì trả 401.
- `frontend/src/api.js`: hàm gọi API dùng chung, tự gửi cookie.
- `frontend/src/pages/Login.jsx`, `frontend/src/pages/NhanVien.jsx`: trang đăng nhập và trang quản lý nhân viên (modal Thêm/Sửa, nút Cho nghỉ/Xóa/Đăng xuất).
- `frontend/src/App.jsx`: thêm `react-router-dom`, điều hướng giữa 2 trang.
- Chạy thử bằng `curl` và qua trình duyệt thật: sai mật khẩu bị từ chối (401); đúng thì đăng nhập được; gọi API khi chưa đăng nhập bị chặn (401); thêm nhân viên qua giao diện thành công; thêm PIN trùng của người đang làm bị chặn (400); xóa nhân viên đã có công bị chặn, nhân viên mới (chưa có công) xóa được; Cho nghỉ đổi đúng trạng thái; Đăng xuất xong vào lại bị đẩy về trang đăng nhập.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao cookie đăng nhập đặt `HttpOnly`, và nếu không đặt thì rủi ro gì?
2. `Depends()` trong FastAPI dùng để làm gì, vì sao các API quản lý đều có `_: int = Depends(yeu_cau_dang_nhap)`?
3. Vì sao xóa nhân viên kiểm tra "đã có `ca_lam` chưa" thay vì chỉ kiểm tra trạng thái đang làm/nghỉ?

- ...

### Còn chưa hiểu
- ...

## 30/11/2026 (sidebar + cài đặt)
### Đã làm
- Thêm sidebar menu 2 mục: "Nhân sự" và "Cài đặt" (ngoài phạm vi gốc của bước 2 trong SPEC, làm theo yêu cầu riêng).
- `backend/main.py`: thêm `PUT /api/tai-khoan/mat-khau` (đổi mật khẩu chủ quán, bắt buộc đăng nhập, kiểm tra mật khẩu cũ đúng, mật khẩu mới từ 6 ký tự).
- `frontend/src/pages/Layout.jsx` (mới): khung sidebar + nút Đăng xuất, dùng `<Outlet />` của react-router.
- `frontend/src/pages/CaiDat.jsx` (mới): form đổi mật khẩu.
- `frontend/src/App.jsx`: bọc 2 route `/nhan-vien` và `/cai-dat` trong `Layout`.
- `frontend/src/pages/NhanVien.jsx`: bỏ nút Đăng xuất trùng (chuyển vào sidebar).
- `backend/seed.py`: thêm nhân viên thứ 7 ("Việt") cố ý chưa có ca làm, để luôn có sẵn người thử nút Xóa.
- Xóa `.claude/launch.json` theo yêu cầu (chưa dùng được vì lý do thư mục gốc phiên).
- Chạy thử qua trình duyệt thật: sidebar hiện đúng 2 mục, mục đang chọn tô đậm; đổi mật khẩu sai mật khẩu cũ bị từ chối; đổi đúng thì thành công; đã đổi thử rồi đổi lại `123456` để giữ nguyên tài khoản demo.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. `<Outlet />` trong react-router dùng để làm gì, vì sao Layout dùng nó thay vì gọi trực tiếp `<NhanVien />`?
2. Vì sao đổi mật khẩu phải bắt nhập "mật khẩu hiện tại", không cho đổi thẳng sang mật khẩu mới?
3. Route lồng nhau (`<Route element={<Layout />}>` chứa 2 route con) khác gì so với khai route rời từng cái?

- ...

### Còn chưa hiểu
- ...

## 30/11/2026 (sidebar thu gọn)
### Đã làm
- `frontend/src/pages/Layout.jsx`: sidebar có nút ☰ để thu gọn (64px, chỉ hiện icon) và mở rộng (200px, icon + chữ); có hiệu ứng chuyển 0.2 giây.
- Icon Nhân sự, Cài đặt, Đăng xuất, Menu vẽ bằng SVG ngay trong code, không cài thêm thư viện.
- Khi thu gọn, rê chuột vào icon hiện tên mục (thuộc tính `title`); mỗi nút có `aria-label` cho trình đọc màn hình.
- Chạy thử qua trình duyệt: thu gọn còn icon, mở rộng hiện lại chữ, chiều rộng 64px ↔ 200px.
- Lưu trạng thái thu gọn vào `localStorage` (khóa `sidebarThuGon`), F5 vẫn nhớ. Đã thử cả hai chiều: thu gọn → F5 → vẫn 64px; mở rộng → F5 → vẫn 200px.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. `useState(false)` trong Layout lưu trạng thái gì, và vì sao chuyển qua lại Nhân sự ↔ Cài đặt mà sidebar không bị mở rộng lại?
2. `localStorage` lưu dữ liệu ở đâu, và vì sao `useState` một mình không giữ được trạng thái sau khi F5?
3. `aria-label` và `title` khác nhau ở chỗ nào?

- ...

### Còn chưa hiểu
- ...
