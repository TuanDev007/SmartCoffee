# Đặc tả v1 — Smart Cafe mini

Nov 27, 2026 · @Sơn Hùng

## Mục tiêu và phạm vi

v1 cho chủ quán cà phê nhỏ quản lý nhân viên, chấm công bằng mã PIN và xuất bảng lương theo giờ, kèm một dashboard để hỏi AI về các dữ liệu đó. Demo chạy với dữ liệu giả, trên máy của Hùng.

**Làm ở v1**

- Đăng nhập chủ quán bằng tài khoản + mật khẩu
- Quản lý nhân viên
- Chấm công bằng mã PIN trên thiết bị ở quầy
- Chủ quán xếp lịch ca theo tuần; hệ thống kiểm tra lịch, AI giải thích lỗi và gợi ý cách sửa
- Bảng lương theo tháng, xuất Excel
- Dashboard: chat với AI bên trái, workspace hiển thị dữ liệu bên phải

**Không làm ở v1**

- Bán hàng, kho, doanh thu
- Kết nối máy vân tay (ZKTeco K20) và nhập file chấm công
- AI tự sửa dữ liệu mà không qua xác nhận (bước 9 chỉ cho AI đề xuất, người bấm xác nhận)
- Nhiều chi nhánh, tăng ca
- Hệ thống tự xếp lịch ca (chủ quán tự xếp, hệ thống chỉ kiểm tra)
- Bảo hiểm, thuế TNCN
- Đưa lên internet cho khách thật

## Quyết định nghiệp vụ đã chốt

Lương bằng số phút làm thực tế nhân đơn giá giờ. Hùng chốt ngày 27/11/2026.

| Chủ đề | Quyết định v1 |
| --- | --- |
| Cách tính lương | Theo giờ: tổng phút làm ÷ 60 × đơn giá giờ của từng nhân viên. Phút làm tính từ giờ bắt đầu ca đã xếp (đến sớm không tính; vào trễ tính từ giờ vào thật) tới giờ bấm Ra ca (ra trễ vẫn tính). Chấm công không khớp ca nào trong lịch thì không tính công (chốt 01/12/2026) |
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

Có bốn màn hình nghiệp vụ, đều do chủ quán dùng, trừ màn hình chấm công ở quầy.

**1. Quản lý nhân viên**

- Thêm, sửa, ngưng làm việc: họ tên, SĐT, vị trí, đơn giá giờ, số CCCD, địa chỉ, ngân hàng, số tài khoản. 4 trường sau được để trống; nếu nhập thì CCCD phải đúng 12 chữ số, số tài khoản chỉ gồm chữ số.
- Vị trí chọn từ danh sách cố định: Pha chế / Phục vụ / Thu ngân.
- Danh sách nhân viên có cột **Hồ sơ**: tag "Hoàn thành" khi đủ họ tên, SĐT, đơn giá, CCCD, địa chỉ, ngân hàng, số tài khoản; thiếu trường nào thì "Chưa hoàn thành". File không bắt buộc.
- Bấm vào một dòng thì mở popup **Hồ sơ nhân sự**: thông tin cá nhân, các trường còn thiếu, lịch sử đơn giá, lịch ca tuần này, file hồ sơ, nút Sửa.
- **File hồ sơ** (ảnh CCCD công chứng, hợp đồng lao động, khác): JPG, PNG, PDF, tối đa 10MB, kiểm tra cả nội dung file chứ không chỉ đuôi. Lưu ở `backend/uploads/` (không commit), tên file theo mã nhân viên + tên + loại + thời điểm, vd `nv07_nguyen-van-lan_cccd_20261201-013012.jpg`. Chỉ chủ quán đã đăng nhập mới xem được. Được xóa từng file; xóa hẳn nhân viên thì xóa luôn file của họ.
- Giờ công theo tháng xem ở biểu đồ "Giờ làm trong tháng" của trang Xếp ca (không còn cột ở danh sách nhân viên).
- Mã PIN 4 số do hệ thống tự sinh ngẫu nhiên khi thêm nhân viên, hiện cho chủ quán đúng một lần. Nhân viên quên PIN thì chủ quán cấp PIN mới ở trang Cài đặt.
- Nhân viên chưa có công thì được xóa hẳn. Nhân viên đã có công thì không xóa, chỉ đánh dấu nghỉ việc, để bảng lương cũ còn đúng.
- Mã PIN không trùng giữa hai nhân viên đang làm; lưu dạng mã hóa (hash), không lưu chữ thường.
- Đổi đơn giá giờ chỉ áp dụng từ ngày đổi trở đi.

**2. Chấm công bằng PIN (màn hình ở quầy)**

1. Nhân viên nhập PIN 4 số.
2. App hiện tên và một nút: **Vào ca** nếu đang ngoài ca, **Ra ca** nếu đang trong ca.
3. Bấm nút, app ghi giờ theo đồng hồ máy chủ, không theo điện thoại.
4. Sau khi nhập đúng PIN, nhân viên xem được tổng giờ công tháng này và lịch ca tuần này của mình.
5. Nhập sai PIN 5 lần liên tiếp thì khóa 1 phút.
6. Chỉ bấm **Vào ca** được khi hôm đó nhân viên có ca trong lịch và đã tới giờ bắt đầu ca trừ số phút cho phép đến sớm (mặc định 15 phút, chỉnh trong Cài đặt). Sớm hơn thì báo "Chưa tới giờ ca"; không có ca hôm đó thì báo "Bạn không có ca hôm nay". Phần phút đến sớm không được tính công.

**3. Sửa công và bảng lương (chủ quán)**

- Danh sách ca chưa bấm Ra ca được nêu riêng để chủ quán sửa.
- Mọi lần sửa ghi lại: giờ cũ, giờ mới, ai sửa, lúc nào, lý do.
- Ca làm không xóa, chỉ hủy: chuyển trạng thái sang `da_huy`, bắt buộc nhập lý do, ghi vào `lich_su_sua`. Ca đã hủy không tính vào bảng lương, tổng giờ và danh sách ca thiếu Ra ca.
- Bảng lương theo tháng: không có trang riêng; mở bằng nút **Bảng lương** ở card "Giờ làm trong tháng" (trang Xếp ca), hiện dạng popup cho đúng tháng đang chọn, có nút **Xuất Excel** (`bang-luong-YYYY-MM.xlsx`, có dòng tổng).
  - Gồm mọi nhân viên có công trong tháng (kể cả đã nghỉ). Mỗi người một dòng: Mã NV (dạng `NV07`), họ tên, số CCCD, ngân hàng, số tài khoản, số ca, đơn giá, giờ công, giờ đêm, phụ cấp đêm, số tiền, số lần đi trễ, số ca thiếu Ra ca.
  - Chỉ ca hợp lệ có cả giờ vào và giờ ra, khớp một ca trong lịch (cùng người, cùng ngày bắt đầu ca, có thời gian chạm vào ca; nhiều ca khớp thì lấy ca bắt đầu gần giờ vào nhất). Ca thiếu Ra ca và chấm công ngoài lịch chỉ đếm (cột "Thiếu Ra ca", "Ngoài lịch"), chưa tính tiền. Số ca = số ca khớp lịch, đủ vào/ra, có giờ vào trong tháng.
  - Giờ tính công bắt đầu từ giờ bắt đầu ca nếu đến sớm (vd vào 05:50 ca 06:00 thì tính từ 06:00); ra trễ vẫn tính. Giờ đêm và phụ cấp đêm cũng tính trên phần giờ này.
  - Giờ công chia theo từng ngày thật (ca qua đêm cuối tháng chia sang tháng sau); tiền = giờ từng ngày × đơn giá của đúng ngày đó. Giữa tháng đổi giá thì cột đơn giá ghi "cũ → mới".
  - **Phụ cấp làm đêm:** phần giờ thật sự làm trong 22h–6h × đơn giá × mức % đêm. Mức chỉnh ở Cài đặt, mặc định 30% (sàn theo Điều 98 BLLĐ 2019); nhập dưới 30% vẫn lưu được nhưng phải hiện khuyến cáo, chủ quán tick xác nhận đã hiểu rủi ro pháp lý, hệ thống ghi lại người và thời điểm xác nhận; không cho số âm. Popup bảng lương hiện cảnh báo khi mức đang dưới 30%.
  - Số lần đi trễ: dùng cùng cách so lịch với chấm công và ngưỡng phút như Kiểm tra lịch, trên cả tháng.
- Tháng còn ca chưa đóng thì báo trước khi xuất.
- Nút **Xuất Excel** tải file .xlsx đúng nội dung bảng.

**4. Xếp ca (chủ quán)**

- **Ca mẫu:** chủ quán khai trong Cài đặt: tên ca, giờ bắt đầu, giờ kết thúc, số người cần cho từng vị trí (Pha chế / Phục vụ / Thu ngân). Ví dụ: Sáng 6h–12h, Chiều 12h–18h, Tối 18h–22h.
- **Ca qua đêm:** giờ kết thúc nhỏ hơn giờ bắt đầu nghĩa là kết thúc sáng hôm sau (vd Khuya 22h–6h); giờ kết thúc trùng giờ bắt đầu bị từ chối. Ca nằm ở ô ngày bắt đầu; thiếu vị trí, trễ, về sớm, vắng xét theo ngày bắt đầu. Số giờ chia theo từng ngày thật (Khuya 30/11 = 2 giờ ngày 30/11 + 6 giờ ngày 01/12) khi tính giờ công tháng, giờ tối đa/ngày, lệch giờ tuần và lương ước tính (đơn giá của đúng ngày đó). Trùng giờ xét cả ca của ngày hôm sau.
- **Lịch tuần:** chủ quán chọn ngày + ca mẫu + nhân viên đang làm. Hệ thống không tự xếp.
- **Kiểm tra lịch:** chạy khi chủ quán bấm nút **Kiểm tra lịch**. Mọi con số do code tính, không do AI:
  1. Lệch giờ: hai nhân viên cùng vị trí lệch nhau quá X giờ trong tuần.
  2. Trùng giờ / quá giờ: một người bị xếp hai ca chồng giờ, hoặc quá Y giờ trong một ngày.
  3. Ca thiếu vị trí: ca không đủ số người cần cho một vị trí.
  4. So với chấm công: đi trễ hoặc về sớm quá Z phút, vắng mặt (có lịch nhưng không vào ca). Chỉ ghi nhận, không trừ tiền (theo quyết định "Đi trễ, về sớm").
  5. Tổng lương ước tính của lịch tuần: giờ theo lịch × đơn giá đang áp dụng. Chỉ hiện, không cảnh báo.
- **Giờ làm trong tháng:** biểu đồ ngang, chọn tháng riêng (mặc định tháng hiện tại), mỗi nhân viên đang làm một thanh: phần đậm là giờ đã làm thật, phần nhạt là giờ theo lịch cả tháng; kèm ghi chú thiếu Vào ca / thiếu Ra ca / ca ngoài lịch. Giờ đã làm tính giống bảng lương (đến sớm không tính, ngoài lịch không tính).
- **Ngưỡng:** chủ quán chỉnh trong Cài đặt. Mặc định X = 8 giờ/tuần, Y = 8 giờ/ngày, Z = 10 phút.
- **AI:** đọc kết quả kiểm tra qua tool `kiem_tra_lich`, giải thích lỗi và gợi ý cách sửa. AI chỉ đề xuất, chủ quán tự sửa lịch.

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
| `kiem_tra_lich` | tuần | Danh sách lỗi lịch + tổng lương ước tính | Lịch tuần này có vấn đề gì? |

**Cách AI trả về workspace:** tool trả JSON dạng `{component, data}`; frontend chỉ vẽ component có trong danh mục (`EmployeeTable`, `ShiftTable`, `HoursChart`, `PayrollTable`, `ScheduleCheck`). Tên lạ thì hiện lỗi, không vẽ gì.

**Luật chống bịa**

- Mọi con số trong câu trả lời phải lấy từ kết quả tool của lượt đó.
- Câu hỏi ngoài phạm vi (doanh thu, kho, thuế) thì nói rõ v1 chưa có dữ liệu này.
- Không nói "em sẽ kiểm tra" rồi dừng; cần dữ liệu thì gọi tool ngay trong lượt.
- Tool `bang_luong` kiểm tra quyền chủ quán trong code backend, không dựa vào lời dặn.

## Mô hình dữ liệu

Mười một bảng đủ cho v1; bảng lương được tính từ ca làm, không lưu riêng.

| Bảng | Trường chính | Ghi chú |
| --- | --- | --- |
| `tai_khoan` | id, ten_dang_nhap, mat_khau_hash | Tài khoản chủ quán; mật khẩu lưu hash. Dữ liệu giả tạo sẵn `admin01` / `123456`: chỉ dùng cho demo, dùng thật phải đổi mật khẩu |
| `nhan_vien` | id, ho_ten, sdt, vi_tri (pha_che / phuc_vu / thu_ngan), pin_hash, trang_thai (dang_lam / nghi), ngay_vao, so_cccd, dia_chi, ngan_hang, so_tai_khoan | PIN lưu dạng hash; 4 trường hồ sơ được để trống |
| `ho_so_file` | id, nhan_vien_id, loai (cccd / hop_dong / khac), ten_goc, ten_luu, ngay_tai_len | File thật nằm ở `backend/uploads/<ten_luu>` |
| `don_gia` | id, nhan_vien_id, gia_gio (VNĐ), ap_dung_tu | Giữ lịch sử đổi giá; ca tính theo giá đang áp dụng ngày đó |
| `ca_lam` | id, nhan_vien_id, gio_vao, gio_ra (có thể trống), nguon (pin / sua_tay / file / may), trang_thai (hop_le / da_huy) | `nguon` để sau này thêm file và máy K20 mà không đổi bảng |
| `lich_su_sua` | id, ca_lam_id, gia_tri_cu, gia_tri_moi, nguoi_sua, thoi_diem, ly_do | Ghi mọi lần sửa công |
| ngay_le | id, ngay, ten_le, nam | Cập nhật mỗi năm theo lịch Nhà nước công bố; không viết cứng trong code |
| he_so_le | id, ngay, nhan_vien_id (tuỳ chọn), he_so (%), xac_nhan_rui_ro, nguoi_xac_nhan, thoi_diem | he_so >= 100; dưới 300 bắt buộc xac_nhan_rui_ro = true; chỉ lưu sau khi chủ quán bấm Xác nhận |
| thong_bao | id, noi_dung, gui_cho (chu_quan / nhan_vien), tao_luc, da_xem | Nhân viên thấy khi nhập PIN ở màn hình quầy |
| `ca_mau` | id, ten, gio_bat_dau, gio_ket_thuc, can_pha_che, can_phuc_vu, can_thu_ngan | Ca mẫu chủ quán khai trong Cài đặt |
| `lich_ca` | id, ngay, ca_mau_id, nhan_vien_id | Một dòng = một người được xếp vào một ca của một ngày |
| `cai_dat` | khoa, gia_tri | Lưu ngưỡng kiểm tra lịch (X, Y, Z) và mức phụ cấp đêm (`phu_cap_dem`, %) |
| `xac_nhan_phu_cap_dem` | id, muc, nguoi_xac_nhan, thoi_diem | Ghi lại mỗi lần đặt phụ cấp đêm dưới 30% |

Thời gian lưu theo múi giờ Việt Nam (UTC+7). Tiền lưu số nguyên VNĐ, làm tròn đến đồng khi tính thành tiền.

## Kiến trúc kỹ thuật

Backend Python (FastAPI) là trung tâm: giao diện React gọi API, lõi AI chỉ đọc dữ liệu qua tool, SQLite lưu trữ, Ollama chạy model trên laptop (qwen3:8b, tắt thinking).

```
[Màn hình quầy: nhập PIN]   [Trang chủ quán: Nhân sự · Xếp ca (kèm popup Bảng lương) · Sửa công · Dashboard AI]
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

Tám bước lõi cộng bước 9 nhắc ngày lễ, làm tuần tự; xong tiêu chí của bước này mới qua bước sau. Ước lượng thô 5–7 tuần với 1–2 giờ mỗi ngày.

1. **Dựng khung + dữ liệu giả.** FastAPI + SQLite + React (Vite); script tạo 6 nhân viên, 30 ngày ca làm và tài khoản chủ quán demo `admin01`.
   - Xong khi: mở trang thấy danh sách nhân viên lấy từ API.
2. **Đăng nhập chủ quán + quản lý nhân viên + đơn giá.** Làm màn hình đăng nhập trước.
   - Xong khi: đăng nhập bằng `admin01` được, sai mật khẩu bị từ chối; chưa đăng nhập thì API quản lý trả lỗi; thêm, sửa, cho nghỉ việc và đổi đơn giá qua giao diện; PIN trùng bị chặn.
3. **Xếp ca + kiểm tra lịch.** Vị trí cố định, ca mẫu và ngưỡng trong Cài đặt, trang lịch tuần, nút Kiểm tra lịch với 5 mục kiểm tra. Dữ liệu giả thêm lịch ca 30 ngày để thử phần so với chấm công.
   - Xong khi: xếp được lịch tuần; cố tình tạo đủ 5 loại lỗi thì mỗi loại đều được báo; tổng lương ước tính khớp cách tính tay.
4. **Chấm công PIN.**
   - Xong khi: trên điện thoại cùng WiFi, nhập PIN vào ca rồi ra ca, giờ ghi đúng; sai 5 lần bị khóa 1 phút; nhân viên thấy lịch ca tuần này của mình; không có ca hôm đó hoặc chưa tới giờ ca (trừ số phút cho phép đến sớm) thì không vào ca được.
5. **Sửa công + lịch sử sửa.**
   - Xong khi: ca thiếu Ra ca hiện ra; sửa xong thì lịch sử có đủ giờ cũ, giờ mới, người sửa, lý do.
6. **Bảng lương + xuất Excel.** Giờ làm trong khoảng 22h–6h được trả thêm phụ cấp đêm (mặc định 30%, Điều 98 BLLĐ 2019). Làm trước bước 4–5 theo yêu cầu của Hùng (01/12/2026); dữ liệu chấm công tạm lấy từ dữ liệu giả.
   - Xong khi: tổng lương của 2 nhân viên khớp với cách tính tay; file .xlsx mở được; có test pytest cho ca đêm (phần giờ 22h–6h cộng 30%).
7. **AI Dashboard.** Tham khảo `llm.py` và vòng lặp tool của Cloudy ở `D:\Claudeapp\butler` rồi viết lại trong project này (không import trực tiếp), thêm 6 tool và 5 component workspace.
   - Xong khi: 6 câu ví dụ ở bảng tool trả lời đúng số; hỏi "lịch tuần này có vấn đề gì?" thì AI nêu đúng các lỗi; hỏi doanh thu thì AI nói chưa có dữ liệu.
8. **Chạy thử + demo.**
   - Xong khi: một người không biết code làm trọn luồng xếp ca → vào ca → ra ca → hỏi AI → xuất lương mà không cần hướng dẫn.

**Bước 9 (sau khi 8 bước lõi chạy ổn): AI nhắc ngày lễ**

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
