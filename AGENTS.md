# AGENTS.md — Smart Cafe mini

Hướng dẫn cho AI agent (Codex, Claude Code...) làm việc trong project này.
Trả lời người dùng bằng tiếng Việt.

## 1. Đọc trước khi làm
- Luôn đọc `SPEC.md` trước. SPEC là nguồn chuẩn duy nhất về nghiệp vụ, dữ liệu và phạm vi.
- Không tự thay đổi nghiệp vụ, quy tắc lương hay cấu trúc dữ liệu trong SPEC.
- Nếu yêu cầu mâu thuẫn với SPEC hoặc SPEC chưa rõ: DỪNG LẠI và hỏi, không tự đoán.

## 2. Quy trình mỗi lần làm việc
1. Chỉ làm đúng bước được giao (theo mục "Kế hoạch các bước" trong SPEC). Không làm sang bước khác.
2. Lên kế hoạch trước: liệt kê file sẽ tạo/sửa và cách làm. Chờ người dùng duyệt rồi mới viết code.
3. Viết code, tự chạy thử, kiểm tra theo tiêu chí "Xong khi" của bước đó.
   Phần agent không tự kiểm tra được (vd thử trên điện thoại thật, người không biết code dùng thử) thì ghi rõ để người dùng tự làm.
4. Tự giải thích lại code vừa viết và tự sửa ít nhất một chỗ chưa ổn.
5. Ghi nhật ký: thêm mục mới (theo ngày) vào `nhat-ky.md` gồm:
   - "Đã làm": lấy từ git log và các file thay đổi, kèm mã commit nếu có
   - 2–3 câu hỏi gợi ý về kiến thức mới của bước đó
   - KHÔNG tự viết phần "Tôi hiểu được" và "Còn chưa hiểu"; để người dùng tự trả lời
   - Sửa lại mục "Đang làm tới đâu" ở đầu `nhat-ky.md` (bước nào xong, việc chờ duyệt, lỗi còn mở)
   Sau đó báo cáo khi xong:
   - Đã làm gì, file nào thay đổi
   - Cách chạy và cách tự kiểm tra
   - Lỗi đã gặp, nguyên nhân và cách sửa
   - Điều gì chưa làm, chưa tự kiểm tra được, hoặc còn rủi ro
6. Chỉ commit khi người dùng cho phép (xem mục 4).
7. Không thêm tính năng ngoài SPEC. Ý tưởng mới thì đề xuất trong báo cáo, không tự làm.

## 3. Người dùng đang học lập trình
- Viết code đơn giản, dễ đọc; ưu tiên rõ ràng hơn ngắn gọn.
- Comment bằng tiếng Việt, giải thích mục đích của từng phần quan trọng.
- Khi dùng khái niệm mới (async, ORM, JWT...), giải thích ngắn gọn trong báo cáo.
- Không tuyên bố đã chạy thử hay kiểm tra nếu thực tế chưa làm.

## 4. Git
- KHÔNG commit, push, merge hay tạo branch khi chưa được người dùng cho phép.
- Không commit: `.env`, `.venv/`, `node_modules/`, `__pycache__/`, file database `*.db`, file backup (vd `backend/cafe.backup-*.db`),
  cookie đăng nhập của test (`frontend/e2e/.cookie.json`), `backend/uploads/`, kết quả chạy test và dữ liệu runtime khác,
  thư mục `design-assets/` (font dùng thử, PDF branding).
- Ngoại lệ duy nhất: `backend/cafe.db` là database demo (dữ liệu giả) PM cho phép đưa lên Git, đã commit nguyên trạng
  (`.gitignore` có dòng `!backend/cafe.db`). Không sửa, làm sạch hay thay file này trong commit nếu PM chưa yêu cầu;
  mọi database khác vẫn không commit.

## 5. Cấu trúc và cách chạy
```
smart-cafe-mini/
├─ SPEC.md
├─ AGENTS.md
├─ backend/        # Python + FastAPI + SQLite
│  ├─ main.py        # chỉ tạo app, CORS và ghép các controller
│  ├─ seed.py        # tạo dữ liệu giả (xóa dữ liệu cũ!)
│  ├─ models/        # Model: dữ liệu + quy tắc nghiệp vụ
│  │                 #   ho_so, lich, off, doi_ca, quay, sua_cong, luong
│  ├─ controllers/   # Controller: route API, kiểm tra quyền, gọi model, trả JSON
│  │                 #   dang_nhap, nhan_vien, lich_ca, tien_luong, cham_cong, ai
│  ├─ services/      # auth.py, bao_mat.py (đăng nhập, mã hóa, chặn đoán mật khẩu)
│  │  └─ ai/         # trợ lý Moki: ket_noi_llm.py, cong_cu_ai.py, tro_ly_ai.py
│  ├─ core/          # db.py (bảng, kết nối cafe.db), phu_thuoc.py (dùng chung cho controller)
│  ├─ tests/         # test_*.py (pytest); conftest.py trỏ DB và uploads/ sang thư mục tạm
│  ├─ pytest.ini     # pytest tìm test trong tests/, import được core, models...
│  └─ requirements-dev.txt  # thư viện chỉ dùng khi phát triển (pytest), không cần để chạy app
└─ frontend/         # React + Vite (View của MVC)
   ├─ e2e/          # Playwright: chụp ảnh giao diện để so trước/sau khi sửa CSS
   └─ src/
      ├─ App.jsx, main.jsx, api.js (gọi backend), thang.js, viTri.js
      ├─ styles/       # CSS dùng chung: tokens.css (biến màu), reset.css, global.css (card, nút, bảng, form, modal)
      ├─ pages/        # 7 trang có đường dẫn: Login, Layout, Dashboard, NhanVien, XepCa, CaiDat, Quay
      └─ components/   # mỗi component 1 file, chia theo chức năng
         ├─ chung/     # Card, Icon, NutChonThang, ThanhCanhBao
         ├─ moki/  nhan_su/  lich_ca/  cham_cong/  luong/  cai_dat/  quay/
         └─ <thư mục>/tienIch.js  # hàm phụ dùng chung trong thư mục đó
```
- Frontend: trang chỉ giữ phần riêng của trang; card, hộp thoại dùng ở đâu cũng để trong `components/`. Card có tiêu đề thì dùng `components/chung/Card.jsx`.
- CSS: phần dùng chung ở `src/styles/` (biến màu ở `tokens.css`; card, nút, bảng, form, modal, nhãn trạng thái ở `global.css`; biến thể của class chung như `.nhan-tt.nghi` cũng để ở đây); class chỉ một trang / component dùng thì để ở file `.css` cùng tên nằm cạnh file `.jsx` đó (vd `pages/Quay.css`), import trong file `.jsx`.
- Sửa CSS: trước khi sửa chụp ảnh mốc, sửa xong so lại (chạy sẵn backend + `npm run dev`, trong thư mục frontend):
  `npx playwright test --update-snapshots` (ảnh mốc) rồi `npx playwright test` (so); ảnh lệch xem bằng `npx playwright show-report`.
- Backend chia theo mô hình MVC: logic và SQL để trong `models/`, route để trong `controllers/`; controller không viết logic nghiệp vụ dài, chỉ gọi model.
- Test backend (PowerShell, trong thư mục `backend`):
  - Cài lần đầu: `.venv\Scripts\python -m pip install -r requirements-dev.txt`
  - Chạy hết: `.venv\Scripts\python -m pytest`; một file: `.venv\Scripts\python -m pytest tests\test_luong.py`
  - Kiểu cũ vẫn chạy được: `.venv\Scripts\python -m tests.test_luong`
  - Test không được đụng `cafe.db` hay `uploads/`: dùng `sqlite3.connect(":memory:")` hoặc `tmp_path`.
- Backend dùng môi trường ảo riêng: `backend/.venv`. Người dùng chạy tay thì dùng `.venv\Scripts\activate`.
- Agent không dùng `activate` (mỗi lệnh agent chạy là một phiên riêng); gọi thẳng `backend\.venv\Scripts\python`.
- Claude Code: khi dựng khung, tạo `.claude/launch.json` khai báo lệnh chạy backend và frontend để tự mở trang kiểm tra.
- Ghi lệnh chạy backend, frontend và test vào `README.md` khi tạo khung.
- Máy người dùng: Windows 11, PowerShell. Lệnh hướng dẫn phải chạy được trên PowerShell.

## 6. Quy tắc kỹ thuật bắt buộc
- Tiền lưu số nguyên VNĐ. Thời gian theo múi giờ Việt Nam (UTC+7).
- Giờ chấm công lấy theo đồng hồ máy chủ, không theo thiết bị của nhân viên.
- Mã PIN và mật khẩu chủ quán lưu dạng hash, không lưu chữ thường.
- Xóa dữ liệu: nhân viên chưa có công được xóa hẳn; nhân viên đã có công chỉ đánh dấu nghỉ việc; ca làm không xóa, chỉ hủy (`trang_thai = da_huy`, bắt buộc lý do). Mọi lần sửa hoặc hủy công phải ghi vào `lich_su_sua`.
- Ca đã hủy không tính vào bảng lương, tổng giờ và danh sách ca thiếu Ra ca.
- Chủ quán đăng nhập bằng tài khoản + mật khẩu; nhân viên không đăng nhập web, chỉ dùng PIN ở màn hình quầy.
- Kiểm tra quyền (chủ quán / nhân viên) ở backend, không chỉ ẩn nút trên giao diện.
- Bí mật (API key, mật khẩu) để trong `.env`, không viết thẳng vào code. Riêng tài khoản demo `admin01` do script dữ liệu giả tạo (lưu hash), chỉ dùng cho demo.
- Logic tính lương phải có test tự động (pytest), gồm trường hợp ca thiếu Ra ca và ca đã hủy; test ngày lễ thêm ở bước 9.

## 7. Quy tắc cho phần AI
- Model chạy qua Ollama (`qwen3:8b`, tắt thinking). Phần gọi LLM tách riêng trong một module để sau này đổi sang LLM cloud.
- Trợ lý AI tên **Moki**. Lõi AI (gọi LLM + vòng lặp tool) viết mới trong project này; không lấy code hay tên từ project khác.
- Tool của AI chỉ ĐỌC dữ liệu qua các hàm của backend, không truy vấn thẳng database.
- Mọi con số AI trả lời phải lấy từ kết quả tool; không có dữ liệu thì nói rõ là chưa có.
- Thao tác ghi (bước 9) chỉ được ĐỀ XUẤT; người dùng bấm xác nhận thì backend mới lưu.
- Workspace chỉ hiển thị component có trong danh mục (`EmployeeTable`, `ShiftTable`, `HoursChart`, `PayrollTable`, `ScheduleCheck`).
