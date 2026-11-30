# Đặc tả v1 — Smart Cafe mini

Nov 27, 2026 · @Sơn Hùng

## Mục tiêu và phạm vi

v1 cho chủ quán cà phê nhỏ quản lý nhân viên, chấm công bằng mã PIN và xuất bảng lương theo giờ, kèm một dashboard để hỏi AI về các dữ liệu đó. Demo chạy với dữ liệu giả, trên máy của Hùng.

**Làm ở v1**

- Đăng nhập chủ quán bằng tài khoản + mật khẩu
- Quản lý nhân viên
- Chấm công bằng mã PIN trên thiết bị ở quầy
- Bảng lương theo tháng, xuất Excel
- Dashboard: chat với AI bên trái, workspace hiển thị dữ liệu bên phải

**Không làm ở v1**

- Bán hàng, kho, doanh thu
- Kết nối máy vân tay (ZKTeco K20) và nhập file chấm công
- AI tự sửa dữ liệu mà không qua xác nhận (bước 8 chỉ cho AI đề xuất, người bấm xác nhận)
- Nhiều chi nhánh, ca làm cố định, tăng ca
- Bảo hiểm, thuế TNCN
- Đưa lên internet cho khách thật

## Quyết định nghiệp vụ đã chốt

Lương bằng số phút làm thực tế nhân đơn giá giờ. Hùng chốt ngày 27/11/2026.

| Chủ đề | Quyết định v1 |
| --- | --- |
| Cách tính lương | Theo giờ: tổng phút làm ÷ 60 × đơn giá giờ của từng nhân viên |
| Nguồn chấm công | Mã PIN 4 số trên thiết bị đặt ở quầy |
| Đi trễ, về sớm | Chỉ ghi nhận, không trừ tiền; ít giờ hơn thì tự ít lương hơn |
| Tăng ca | Chưa có ở v1 |
| Làm tròn giờ | Không làm tròn, tính theo phút thực tế |
| Ai xem bảng lương | Chỉ chủ quán; nhân viên chỉ xem giờ công của mình |
| Đăng nhập | Chủ quán đăng nhập web bằng tài khoản + mật khẩu (lưu hash). Nhân viên không đăng nhập web, chỉ dùng PIN ở màn hình quầy |
| Xóa dữ liệu | Nhân viên chưa có công: được xóa hẳn. Nhân viên đã có công: chỉ đánh dấu nghỉ việc. Ca làm: không xóa, chỉ hủy (da_huy), bắt buộc ghi lý do vào `lich_su_sua` |
| Quên bấm Ra ca | Chủ quán sửa tay; hệ thống ghi lại ai sửa, sửa lúc nào, lý do |
| Làm ngày lễ | Nhân hệ số lương lễ do chủ quán xác nhận; gợi ý 300% (sàn theo Điều 98 BLLĐ 2019); nhập dưới 300% vẫn lưu được nhưng phải hiện cảnh báo, chủ quán tick xác nhận đã hiểu rủi ro, hệ thống ghi lại; không cho dưới 100% |

## Chức năng chi tiết

Có ba màn hình nghiệp vụ, đều do chủ quán dùng, trừ màn hình chấm công ở quầy.

**1. Quản lý nhân viên**

- Thêm, sửa, ngưng làm việc: họ tên, SĐT, vị trí, đơn giá giờ.
- Mã PIN 4 số do hệ thống tự sinh ngẫu nhiên khi thêm nhân viên, hiện cho chủ quán đúng một lần. Nhân viên quên PIN thì chủ quán cấp PIN mới ở trang Cài đặt.
- Nhân viên chưa có công thì được xóa hẳn. Nhân viên đã có công thì không xóa, chỉ đánh dấu nghỉ việc, để bảng lương cũ còn đúng.
- Mã PIN không trùng giữa hai nhân viên đang làm; lưu dạng mã hóa (hash), không lưu chữ thường.
- Đổi đơn giá giờ chỉ áp dụng từ ngày đổi trở đi.

**2. Chấm công bằng PIN (màn hình ở quầy)**

1. Nhân viên nhập PIN 4 số.
2. App hiện tên và một nút: **Vào ca** nếu đang ngoài ca, **Ra ca** nếu đang trong ca.
3. Bấm nút, app ghi giờ theo đồng hồ máy chủ, không theo điện thoại.
4. Sau khi nhập đúng PIN, nhân viên xem được tổng giờ công tháng này của mình.
5. Nhập sai PIN 5 lần liên tiếp thì khóa 1 phút.

**3. Sửa công và bảng lương (chủ quán)**

- Danh sách ca chưa bấm Ra ca được nêu riêng để chủ quán sửa.
- Mọi lần sửa ghi lại: giờ cũ, giờ mới, ai sửa, lúc nào, lý do.
- Ca làm không xóa, chỉ hủy: chuyển trạng thái sang `da_huy`, bắt buộc nhập lý do, ghi vào `lich_su_sua`. Ca đã hủy không tính vào bảng lương, tổng giờ và danh sách ca thiếu Ra ca.
- Bảng lương theo tháng: mỗi nhân viên một dòng gồm số ca, tổng giờ, đơn giá, thành tiền.
- Tháng còn ca chưa đóng thì báo trước khi xuất.
- Nút **Xuất Excel** tải file .xlsx đúng nội dung bảng.

## AI Dashboard

Chủ quán hỏi bằng lời; AI chỉ được lấy số liệu qua tool đọc, rồi trả lời ngắn trong chat và hiện bảng hay biểu đồ ở workspace.

**Bố cục:** chat bên trái, workspace bên phải. Workspace giữ kết quả mới nhất; câu hỏi sau thay kết quả trước.

**Tool v1 (chỉ đọc)**

| Tool | Tham số | Workspace hiện | Ví dụ câu hỏi |
| --- | --- | --- | --- |
| `danh_sach_nhan_vien` | trạng thái (đang làm / nghỉ) | Bảng nhân viên | Quán đang có mấy nhân viên? |
| `cham_cong` | nhân viên (tuỳ chọn), từ ngày, đến ngày | Bảng ca làm | Tuần này Lan làm những ca nào? |
| `tong_gio_cong` | tháng | Biểu đồ cột giờ theo nhân viên | Tháng này ai làm nhiều giờ nhất? |
| `ca_chua_ra` | không | Bảng ca thiếu Ra ca | Có ai quên bấm ra ca không? |
| `bang_luong` | tháng | Bảng lương + nút Xuất Excel | Tổng lương tháng 11 bao nhiêu? |

**Cách AI trả về workspace:** tool trả JSON dạng `{component, data}`; frontend chỉ vẽ component có trong danh mục (`EmployeeTable`, `ShiftTable`, `HoursChart`, `PayrollTable`). Tên lạ thì hiện lỗi, không vẽ gì.

**Luật chống bịa**

- Mọi con số trong câu trả lời phải lấy từ kết quả tool của lượt đó.
- Câu hỏi ngoài phạm vi (doanh thu, kho, thuế) thì nói rõ v1 chưa có dữ liệu này.
- Không nói "em sẽ kiểm tra" rồi dừng; cần dữ liệu thì gọi tool ngay trong lượt.
- Tool `bang_luong` kiểm tra quyền chủ quán trong code backend, không dựa vào lời dặn.

## Mô hình dữ liệu

Tám bảng đủ cho v1; bảng lương được tính từ ca làm, không lưu riêng.

| Bảng | Trường chính | Ghi chú |
| --- | --- | --- |
| `tai_khoan` | id, ten_dang_nhap, mat_khau_hash | Tài khoản chủ quán; mật khẩu lưu hash. Dữ liệu giả tạo sẵn `admin01` / `123456`: chỉ dùng cho demo, dùng thật phải đổi mật khẩu |
| `nhan_vien` | id, ho_ten, sdt, vi_tri, pin_hash, trang_thai (dang_lam / nghi), ngay_vao | PIN lưu dạng hash |
| `don_gia` | id, nhan_vien_id, gia_gio (VNĐ), ap_dung_tu | Giữ lịch sử đổi giá; ca tính theo giá đang áp dụng ngày đó |
| `ca_lam` | id, nhan_vien_id, gio_vao, gio_ra (có thể trống), nguon (pin / sua_tay / file / may), trang_thai (hop_le / da_huy) | `nguon` để sau này thêm file và máy K20 mà không đổi bảng |
| `lich_su_sua` | id, ca_lam_id, gia_tri_cu, gia_tri_moi, nguoi_sua, thoi_diem, ly_do | Ghi mọi lần sửa công |
| ngay_le | id, ngay, ten_le, nam | Cập nhật mỗi năm theo lịch Nhà nước công bố; không viết cứng trong code |
| he_so_le | id, ngay, nhan_vien_id (tuỳ chọn), he_so (%), xac_nhan_rui_ro, nguoi_xac_nhan, thoi_diem | he_so >= 100; dưới 300 bắt buộc xac_nhan_rui_ro = true; chỉ lưu sau khi chủ quán bấm Xác nhận |
| thong_bao | id, noi_dung, gui_cho (chu_quan / nhan_vien), tao_luc, da_xem | Nhân viên thấy khi nhập PIN ở màn hình quầy |

Thời gian lưu theo múi giờ Việt Nam (UTC+7). Tiền lưu số nguyên VNĐ, làm tròn đến đồng khi tính thành tiền.

## Kiến trúc kỹ thuật

Backend Python (FastAPI) là trung tâm: giao diện React gọi API, lõi AI chỉ đọc dữ liệu qua tool, SQLite lưu trữ, Ollama chạy model trên laptop (qwen3:8b, tắt thinking).

```
[Màn hình quầy: nhập PIN]   [Trang chủ quán: Nhân sự · Sửa công · Lương · Dashboard AI]
        |                              |                         |
        v                              v                         v
+------------------------ Backend Python (FastAPI) ----------------------------+
| [Nguồn chấm công] ---> [API nghiệp vụ (kiểm tra quyền)] <--- [Lõi AI (từ Cloudy)] |
+--------------------------------------------------------------------------------+
        ^                              |                         |
        :                              v                         v
[Máy ZKTeco K20 (sau)]             [SQLite]            [Ollama · qwen3:8b]
```

Lõi AI gọi các hàm của API nghiệp vụ chứ không truy vấn database, nên quyền xem lương được kiểm tra ở một chỗ. Nguồn chấm công tách riêng, nên thêm nhập file hay máy K20 sau này không đổi bảng `ca_lam` hay cách tính lương.

Stack đề xuất: React (Vite), FastAPI, SQLite, Ollama qwen3:8b (tắt thinking), openpyxl để xuất Excel.

## Kế hoạch các bước

Bảy bước lõi cộng bước 8 nhắc ngày lễ, làm tuần tự; xong tiêu chí của bước này mới qua bước sau. Ước lượng thô 4–6 tuần với 1–2 giờ mỗi ngày.

1. **Dựng khung + dữ liệu giả.** FastAPI + SQLite + React (Vite); script tạo 6 nhân viên, 30 ngày ca làm và tài khoản chủ quán demo `admin01`.
   - Xong khi: mở trang thấy danh sách nhân viên lấy từ API.
2. **Đăng nhập chủ quán + quản lý nhân viên + đơn giá.** Làm màn hình đăng nhập trước.
   - Xong khi: đăng nhập bằng `admin01` được, sai mật khẩu bị từ chối; chưa đăng nhập thì API quản lý trả lỗi; thêm, sửa, cho nghỉ việc và đổi đơn giá qua giao diện; PIN trùng bị chặn.
3. **Chấm công PIN.**
   - Xong khi: trên điện thoại cùng WiFi, nhập PIN vào ca rồi ra ca, giờ ghi đúng; sai 5 lần bị khóa 1 phút.
4. **Sửa công + lịch sử sửa.**
   - Xong khi: ca thiếu Ra ca hiện ra; sửa xong thì lịch sử có đủ giờ cũ, giờ mới, người sửa, lý do.
5. **Bảng lương + xuất Excel.**
   - Xong khi: tổng lương của 2 nhân viên khớp với cách tính tay; file .xlsx mở được.
6. **AI Dashboard.** Tham khảo `llm.py` và vòng lặp tool của Cloudy ở `D:\Claudeapp\butler` rồi viết lại trong project này (không import trực tiếp), thêm 5 tool và 4 component workspace.
   - Xong khi: 5 câu ví dụ ở bảng tool trả lời đúng số; hỏi doanh thu thì AI nói chưa có dữ liệu.
7. **Chạy thử + demo.**
   - Xong khi: một người không biết code làm trọn luồng vào ca → ra ca → hỏi AI → xuất lương mà không cần hướng dẫn.

**Bước 8 (sau khi 7 bước lõi chạy ổn): AI nhắc ngày lễ**

- Mỗi sáng, code kiểm tra bảng `ngay_le`; còn 4 ngày tới lễ thì tạo lời nhắc. AI chỉ soạn lời, không tự đoán ngày.
- Lời nhắc hiện ở Dashboard: nêu ngày lễ, mức tối thiểu 300%, và cho chủ quán chọn phương án: đóng cửa nghỉ lễ, mở cửa giảm người, hoặc mở cửa đủ người; nếu mở cửa thì nhập hệ số lương lễ theo thỏa thuận của quán, gợi ý sẵn 300% theo luật, có thể đặt riêng từng nhân viên.
- AI đề xuất hệ số → chủ quán bấm Xác nhận → code lưu `he_so_le`; mức dưới 300% hiện cảnh báo và chỉ lưu khi chủ quán tick xác nhận đã hiểu rủi ro.
- AI soạn thông báo cho nhân viên → chủ quán bấm Gửi → nhân viên thấy ở màn hình quầy.
- Bảng lương nhân hệ số cho ca rơi vào ngày lễ; thêm tool đọc `ngay_le_sap_toi`.
- Xong khi: đặt ngày giả cách 4 ngày, lời nhắc hiện; nhập 200% thì hiện cảnh báo và chỉ lưu khi tick xác nhận, nhập 50% bị chặn; xác nhận 300% thì ca ngày đó tính đúng gấp 3; thông báo hiện khi nhân viên nhập PIN; có test pytest cho lương ngày lễ.

Ước tính chi phí và doanh thu của từng phương án cần dữ liệu bán hàng, nên để sau v1.

Mỗi bước: giao agent (Codex hoặc Claude Code) viết, chạy thử, tự giải thích lại và tự sửa một chỗ, ghi `nhat-ky.md`; chỉ commit khi Hùng cho phép.

## Rủi ro và việc để sau

Rủi ro lớn nhất là mở rộng phạm vi giữa chừng; mọi ý mới ghi vào danh sách "để sau", không làm ngay.

| Rủi ro | Cách xử lý ở v1 |
| --- | --- |
| Chấm công hộ bằng PIN của người khác | Chấp nhận ở demo; sau này thêm selfie, giới hạn WiFi quán, hoặc máy vân tay |
| Qwen 8B gọi sai tool hoặc bịa số | Tool chỉ đọc, số lấy từ kết quả tool, workspace hiện dữ liệu gốc để đối chiếu |
| AI chạy local chỉ demo được trên laptop | Giữ `llm.py` tách riêng để sau này đổi sang LLM cloud |
| Dữ liệu lương là thông tin nhạy cảm | Chỉ chủ quán xem; API key và mật khẩu để trong `.env`, không commit |

**Để sau v1:** nhập file chấm công từ USB, kết nối máy ZKTeco K20 qua mạng LAN (thư viện pyzk), ca làm cố định và đi trễ, tăng ca, bảo hiểm và thuế, nhiều chi nhánh, đưa lên internet.
