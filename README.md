# Smart Cafe mini

App quản lý quán cà phê nhỏ: nhân sự, xếp ca, chấm công bằng PIN ở màn hình quầy, tính lương và trợ lý AI Moki.
Backend Python (FastAPI + SQLite), frontend React (Vite). Nghiệp vụ chi tiết xem `SPEC.md`.

## Cài và chạy nhanh trên Windows

Cần cài sẵn (setup không tự cài, không cần quyền admin):

- **Python 3.10 trở lên**: https://www.python.org/downloads/ (lúc cài tick "Add python.exe to PATH")
- **Node.js 20 trở lên** (kèm npm): https://nodejs.org/ (bản LTS)

Sau đó bấm đúp **`setup.bat`** ở thư mục gốc. File này sẽ:

1. Kiểm tra phiên bản Python, Node.js, npm; thiếu thì báo cách cài rồi dừng.
2. Tạo môi trường ảo `backend\.venv` (nếu chưa có) và cài `backend\requirements.txt`.
3. Chạy `npm ci` trong `frontend` (cài đúng phiên bản theo `package-lock.json`).
4. Dùng database `backend\cafe.db` nếu đã có, tuyệt đối không ghi đè. Chưa có (lỡ xóa) thì lấy lại bản demo đã commit
   trong Git; không lấy được (thiếu Git) thì báo cách tạo dữ liệu giả bằng `backend\.venv\Scripts\python backend\seed.py`
   (lệnh này XÓA dữ liệu cũ rồi tạo lại, setup không tự chạy).
5. Mở 2 cửa sổ riêng: backend (cổng 8000) và frontend (cổng 5173). Đóng 2 cửa sổ này là tắt app.

Mở trình duyệt: http://localhost:5173 — tài khoản demo `admin01` / `123456` (chỉ dùng cho demo).
Màn hình quầy cho nhân viên: http://localhost:5173/quay (điện thoại cùng WiFi: `http://<IP máy>:5173/quay`).

App hiện không cần file `.env`. Cấu hình AI có giá trị mặc định trong code, muốn đổi thì đặt biến môi trường
`MOKI_MODEL` (mặc định `qwen3:8b`) và `OLLAMA_URL` (mặc định `http://127.0.0.1:11434/api/chat`).

## Database demo

`backend\cafe.db` đi kèm repo là **dữ liệu demo giả** (nhân viên, lịch, chấm công, chat, tài khoản `admin01`), không có
dữ liệu thật của quán. File được commit nguyên trạng, kể cả các dòng phiên đăng nhập demo trong bảng `phien_dang_nhap`.
Không dùng file này làm database thật: dùng thật thì tạo database mới và đổi mật khẩu.

## Trợ lý Moki (tùy chọn)

App vẫn chạy khi chưa có AI, chỉ trợ lý Moki chưa trả lời được. Muốn dùng Moki:

1. Cài Ollama: https://ollama.com/download
2. Tự tải model (khoảng 5 GB): `ollama pull qwen3:8b`
3. Mở Ollama rồi chạy lại app.

`setup.bat` không tự tải model.

## Chạy tay (PowerShell)

Backend (thư mục `backend`):

```powershell
.venv\Scripts\python -m uvicorn main:app --port 8000
```

Frontend (thư mục `frontend`):

```powershell
npm run dev
```

## Kiểm tra

- Test backend (thư mục `backend`): cài lần đầu `.venv\Scripts\python -m pip install -r requirements-dev.txt`,
  chạy `.venv\Scripts\python -m pytest`. Test dùng database tạm, không đụng `cafe.db` hay `uploads/`.
- Build frontend (thư mục `frontend`): `npm run build`.
- Playwright (so ảnh giao diện): xem `AGENTS.md` mục 5.
