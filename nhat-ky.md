# Nhật ký Smart Cafe mini

## Đang làm tới đâu (cập nhật 03/12/2026)
Agent (Claude Code, Codex...) đọc mục này trước; mỗi lần xong việc thì sửa lại cho đúng.

**Các bước trong SPEC ("Kế hoạch các bước"):**
- Bước 1–6: đã làm và đã commit; bước 6 được làm trước bước 4–5.
- Bước 7 (AI Dashboard, Moki): đã làm và đã commit (`317b2c4`, `73e1481`), đã sửa nhiều lỗi trả lời sai. Chưa ghi nhận lần kiểm đầy đủ các tiêu chí "Xong khi" trong SPEC.
- **Bước 8 (Hồ sơ & tài liệu/DMS):** đã đưa bố cục trang vào SPEC theo yêu cầu của PM; chưa triển khai code và SPEC còn cần PM chốt các phần mở rộng.
- Bước 9 (chạy thử + demo): chưa hoàn thành; để một người chưa quen app tự làm trọn luồng xếp ca → vào ca → ra ca → hỏi Moki → xuất lương mà không cần hướng dẫn.
- Bước 10 (AI nhắc ngày lễ): chưa bắt đầu; làm sau khi 9 bước trước ổn.

**Phần đã hoàn thành gần đây:**
- Các quyết định PM về ca nhiều lượt, xác nhận giờ Ra, ngưỡng phút ra trễ, ca qua đêm, nhân viên nghỉ việc và nhắc công tồn đã được triển khai trong commit `576d8c5`.
- Đã chạy migration trên database thật theo cho phép của người dùng. Có bản sao lưu `backend/cafe.backup-truoc-migration-r06-2026-12-02.db`; bản sao lưu không đưa vào Git.
- Báo cáo trước commit ghi nhận 173 test backend đạt và frontend build thành công. Lần cập nhật nhật ký này không chạy lại test.
- Theo yêu cầu PM, DMS được đưa vào Bước 8 trước demo, không để sau demo. SPEC hiện ghi trang lưới nhân viên → lọc theo ID → thư mục số → ba card mặc định Hợp đồng lao động / CCCD / Bảo hiểm xã hội; card tự tạo thuộc nhân viên đang mở. Mỗi card có lịch sử tải/cập nhật mới nhất trước; bấm mục mở popup file, JPG/PNG xem trực tiếp; không có card chung "Tài liệu khác".
- Khi chủ quán thêm nhân sự, card nổi bo góc có icon người dùng, tên và ID tự xuất hiện trên trang Hồ sơ & tài liệu; không tạo thủ công.
- Hướng card nội dung toàn app tham khảo ba ảnh PM gửi: kính mờ xanh xám sáng, bo góc mềm, viền sáng mảnh, bóng nhiều lớp tạo độ nổi; giữ chữ rõ và nhận diện Smart Cafe.
- Sidebar desktop theo ảnh PM gửi: khối kính trong suốt nổi, cách mép trái; cao gần bằng màn hình, chừa 12px trên/dưới. Thu gọn 56px còn icon hoặc mở rộng 180px hiện icon và tên; chữ 13px, icon 18px. Mục đang chọn có khung xanh kính trong và icon nổi nhẹ. Workspace rộng bên phải chiếm phần lớn màn hình, có chỗ hiển thị nhiều card/dữ liệu và tự chừa không gian khi sidebar mở.

**Tài liệu còn thiếu, không chặn triển khai DMS:**
- Chưa có `README.md` hướng dẫn cài/chạy backend và frontend, chạy test, mở app trên điện thoại và sao lưu/cập nhật database.
- Chưa có tài liệu quy trình Claude làm → Codex review thủ công, cách phản hồi finding và mẫu báo cáo PM.
- `TECHNICAL-DEBT.md` chỉ cần nếu muốn tách riêng các việc hoãn lại khỏi nhật ký.

**Git và việc còn lại:**
- Nhật ký trạng thái đã commit tại `e4d39eb`. Trước khi bắt đầu sửa SPEC, nhánh `main` ở `e4d39eb`, working tree sạch; chưa push và chưa cấu hình remote.
- Hiện `SPEC.md` và `nhat-ky.md` có thay đổi chưa commit.
- 03/12/2026: đã làm lại giao diện card kính mờ + font Be Vietnam Pro (chỉ CSS/font, chưa commit). Ảnh mốc Playwright đã chụp lại theo giao diện mới (41 đạt). Chưa thử trên điện thoại thật.
- 03/12/2026: sidebar nổi + workspace rộng trên máy tính, sau đó chỉnh sidebar thành card kính trong; bản hiện tại mở 180px / gọn 56px, chữ 13px, icon 18px, cao gần hết màn hình, mục đang chọn dạng kính nổi (chỉ `Layout.jsx` / `Layout.css`, chưa commit). Ảnh mốc Playwright đã chụp lại theo sidebar mới (41 đạt).
- Theo yêu cầu mới, SPEC đã ghi hướng làm lại giao diện chat Moki: bỏ card bao ngoài, mỗi tin nhắn thành card kính riêng, ô nhập là hộp riêng ở cuối vùng chat; đã làm (chưa commit). Sau đó: workspace chỉ hiện khi có bảng/biểu đồ, trượt vào từ phải, có nút thu gọn / mở lại, card bo tròn không bị cắt bóng; khi không có workspace thì chat giãn hết chiều rộng sau sidebar; hình Moki (component `HinhMoki`, 4 trạng thái) ở đầu chat và màn trống; đã sửa F-01 (giảm chuyển động tắt animation workspace cả trên điện thoại); đã áp dụng nhận diện ONE POINT (màu, font Gustavo bản dùng thử chỉ trên localhost, cấp chữ) cho toàn app; card nội dung trở lại kính trong + bóng nổi, card con trong Cài đặt tách thành card kính riêng (chỉ CSS, chưa commit). Quy tắc font mới: tiêu đề h1/h2 dùng Gustavo Medium 500, chữ còn lại dùng Be Vietnam Pro (chưa commit). Nút chức năng chuyển sang kính nổi, kể cả Sửa/Xóa theo dòng bảng (chưa commit); chữ đỏ nút Xóa/Hủy trên kính sáng chỉ ~4.0–4.24:1, người dùng chọn giữ nguyên màu. Dashboard AI: workspace là card nền lớn chứa tối đa 3 card kết quả, xóa card không xóa chat, F5 thu gọn và khôi phục tối đa 3 card; tin chủ quán nâu nhạt, chữ tối; đã sửa 2 lỗi Codex review (card bị từ chối / xóa trước khi có id hiện lại sau F5). Card đã xóa chỉ nhớ trên trình duyệt (localStorage), chưa đồng bộ giữa máy tính và điện thoại (chưa commit). Tag vị trí trang Xếp ca đổi theo phương án A: Pha chế nâu đặc, Phục vụ trắng viền Ink Blue Black, Thu ngân be viền Coffee Brown (chưa commit). 04/12 (nhánh son-hung): toàn bộ chữ chuyển sang Be Vietnam Pro, bỏ Gustavo và cấu hình Vite đọc thư mục font; thêm `setup.bat` + README; sau đó theo quyết định của người dùng/PM đã đưa nguyên `backend/cafe.db` (database demo, kể cả bảng `phien_dang_nhap`) lên nhánh, hash SHA-256 `30dee60e29f4ddbf3fb60433a7707f871edb7504279689378a3911367f6b4df8`. Playwright lần cuối 76/76 đạt, chạy bằng `npx playwright test --project=may-tinh --project=dien-thoai --no-deps` (dùng cookie đã lưu, không đăng nhập mới; lớp `e2e/chan-ghi.js` chặn mọi lệnh ghi). Cookie hiện hết hạn khoảng 00:25 ngày 04/12/2026; hết hạn thì cần người dùng quyết định cách đăng nhập lại. Thư mục `design-assets/` (font dùng thử, PDF branding) chỉ giữ ở máy, bị `.gitignore` chặn; app không còn dùng font trong đó. Lỗi còn mở: log backend có 2 lần `DELETE /api/ai/lich-su` trong lúc chạy Playwright, chưa rõ nguồn.
- Chưa ghi nhận lỗi code đang mở trong các báo cáo gần nhất. Việc tiếp theo: Claude triển khai giao diện chat Moki theo SPEC, Codex review; phần DMS vẫn chưa bắt đầu code.

## 03/12/2026 (sidebar nổi và workspace rộng)
### Đã làm
- Cập nhật SPEC theo ý PM: sidebar desktop là khối kính trong suốt nổi, cách mép trái, cao gần bằng hai card nội dung xếp dọc thay vì kéo hết màn hình.
- Chốt kích thước rộng 220px / thu gọn 72px; workspace lớn bên phải tự chừa chỗ, không bị che. Giữ các chức năng menu và ngăn kéo điện thoại hiện có.
- Chưa sửa code hoặc chạy test; chờ Claude chỉnh giao diện theo SPEC.

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Vì sao workspace nên tự co khi sidebar mở rộng thay vì để sidebar che nội dung?
2. Vì sao sidebar có chiều cao giới hạn cần cuộn bên trong nếu danh sách menu dài?

### Còn chưa hiểu
-

## 03/12/2026 (giao diện chat Moki bằng card riêng)
### Đã làm
- Bổ sung vào SPEC yêu cầu bỏ khung lớn bao quanh chat; mỗi tin nhắn của chủ quán và mỗi câu trả lời của Moki là card kính nổi riêng.
- Ghi rõ ô nhập là hộp chữ bo góc riêng ở cuối vùng chat, lịch sử cuộn phía trên; giữ nguyên nút gửi, phím tắt và hành vi Moki hiện có.
- Chưa sửa code hoặc chạy test; chuyển Claude triển khai giao diện theo SPEC.

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Vì sao nên để lịch sử chat cuộn riêng phía trên ô nhập?
2. Khi mỗi tin nhắn là một card riêng, cần giữ gì để phân biệt lời chủ quán với lời Moki?

### Còn chưa hiểu
-

## 03/12/2026 (điều chỉnh chiều cao sidebar theo màn hình)
### Đã làm
- Cập nhật SPEC theo quyết định mới của PM: sidebar desktop cao gần bằng màn hình, chừa 12px phía trên và dưới; thay quy tắc trước đó cao gần bằng hai card.
- Kích thước ngang và cỡ chữ/icon được chốt tiếp ở mục nhật ký bên dưới.

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Khi menu cao hơn khoảng trống màn hình, vì sao nên cuộn bên trong sidebar?
2. Sidebar cao theo màn hình khác gì sidebar cao theo nội dung menu?

### Còn chưa hiểu
-

## 03/12/2026 (thu gọn chiều rộng và kích thước menu sidebar)
### Đã làm
- Cập nhật SPEC theo PM: sidebar mở rộng 180px, thu gọn 56px; chữ menu 13px và icon 18px.
- Giữ chiều cao gần hết màn hình, khoảng hở trên/dưới 12px, cùng kiểu card kính trong và workspace tự co.
- Chưa sửa code; chuyển Claude chỉnh giao diện hiện có theo SPEC.

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Khi sidebar thu gọn còn 56px, điều gì giúp người dùng vẫn nhận ra và bấm đúng mục?
2. Vì sao workspace cần co lại khi sidebar được mở rộng?

### Còn chưa hiểu
-

## 03/12/2026 (card kính nổi cho mục sidebar đang chọn)
### Đã làm
- Ghi vào SPEC yêu cầu mục sidebar đang chọn có khung xanh kính trong, viền và bóng nhẹ; icon cũng có điểm nhấn nổi.
- Áp dụng yêu cầu cho cả sidebar mở rộng và thu gọn, giữ phân biệt rõ với mục chưa chọn.
- Chưa sửa code hoặc chạy test; chuyển Claude chỉnh CSS trạng thái đang chọn.

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Vì sao mục đang chọn cần khác biệt nhưng vẫn cùng phong cách kính của sidebar?
2. Khi sidebar chỉ còn icon, điều gì cho biết mục nào đang được chọn?

### Còn chưa hiểu
-

## 02/12/2026 (đồng bộ trạng thái dự án)
### Đã làm
- Đọc lại các bước trong `SPEC.md`, lịch sử commit và trạng thái Git.
- Sửa phần "Đang làm tới đâu" vì nội dung cũ vẫn ghi các thay đổi đã commit là chưa commit.
- Tại thời điểm rà soát, Bước 7 đã triển khai nhưng chưa ghi nhận kiểm đủ tiêu chí; demo chưa làm. Sau đó PM quyết định đưa DMS vào trước demo.
- Ghi lại tài liệu còn thiếu: README hướng dẫn chạy dự án và tài liệu quy trình review thủ công giữa Claude Code với Codex.
- Trước khi sửa, nhánh `main` ở `bac0720`, working tree sạch; lần cập nhật này chưa commit.

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Bước 7 đã có code nhưng vì sao vẫn cần ghi nhận kiểm tra theo tiêu chí "Xong khi"?
2. README và tài liệu AI-WORKFLOW giúp người khác dùng dự án theo hai cách nào?

### Còn chưa hiểu
-

## 02/12/2026 (đặc tả trang Hồ sơ & tài liệu)
### Đã làm
- Theo yêu cầu PM, đưa DMS vào Bước 8 của `SPEC.md`, trước chạy thử/demo; demo chuyển thành Bước 9, AI nhắc ngày lễ thành Bước 10.
- Đặc tả bố cục: lưới icon nhân viên, tên và ID; bấm vào mở thư mục số; trong thư mục mặc định có card Hợp đồng lao động, CCCD, Bảo hiểm xã hội. Chủ quán tạo card mới ngay trong thư mục đang mở; card chỉ thuộc nhân viên đó; không có card chung "Tài liệu khác".
- Ghi rõ trang dùng React, FastAPI, SQLite và đăng nhập hiện tại; chưa viết code.
- Đổi mô hình dự kiến sang bảng `loai_tai_lieu` để lưu loại card do chủ quán tạo; file tham chiếu tới loại card thay vì dùng danh sách loại cố định.
- Thêm bảng `ho_so_cap_nhat` để gom file theo lần tải, sắp xếp lịch sử mới nhất trước và mở đúng file trong popup.
- Sửa/xóa loại card đã có file; chia sẻ; thùng rác; nhật ký truy cập; thống kê dung lượng và tìm kiếm nâng cao chưa chốt.
- `SPEC.md` và mục trạng thái này đang thay đổi, chưa commit.

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Vì sao mỗi nhân viên có một thư mục số trên giao diện, nhưng file vật lý vẫn do backend lưu?
2. Vì sao loại giấy tờ `bao_hiem_xh` cần được ghi thống nhất trong SPEC và dữ liệu backend?

### Còn chưa hiểu
-

## 02/12/2026 (tham chiếu giao diện DMS)
### Đã làm
- Ghi vào `SPEC.md` hướng giao diện tham khảo ba ảnh PM gửi: tông xanh xám sáng, card sáng bo góc, bóng đổ nhẹ, icon đơn giản và bố cục thoáng.
- Chỉ áp dụng hướng thiết kế này cho trang Hồ sơ & tài liệu; không chép các chức năng trong ảnh.
- Không sửa code. `SPEC.md` và `nhat-ky.md` chưa commit.

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Vì sao ảnh tham khảo giúp chốt phong cách mà không có nghĩa là phải chép nguyên chức năng của ứng dụng mẫu?
2. Bóng đổ nhẹ và khoảng cách thoáng giúp card dễ đọc trên điện thoại như thế nào?

### Còn chưa hiểu
-

## 03/12/2026 (icon thư mục tự sinh khi thêm nhân sự)
### Đã làm
- Bổ sung vào `SPEC.md`: thêm nhân sự thì icon/thư mục của người đó tự xuất hiện trên trang Hồ sơ & tài liệu, không cần tạo thủ công.
- Thêm tiêu chí này vào điều kiện nghiệm thu Bước 8.
- Không sửa code hoặc chạy test; SPEC và nhật ký chưa commit.

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Vì sao icon thư mục nên tự tạo từ danh sách nhân viên thay vì tạo thủ công?
2. Tiêu chí nghiệm thu nào xác nhận nhân viên mới xuất hiện đúng trong trang Hồ sơ & tài liệu?

### Còn chưa hiểu
-

## 03/12/2026 (card nhân viên trên trang Hồ sơ & tài liệu)
### Đã làm
- Làm rõ card nhân viên là card nổi bo góc có icon người dùng mặc định; họ tên và mã ID nằm bên dưới icon.
- Ghi rõ card tự xuất hiện ở trang Hồ sơ & tài liệu ngay sau khi thêm nhân sự tại trang Nhân sự; bấm card mở thư mục tài liệu của người đó.
- Cập nhật tiêu chí nghiệm thu Bước 8 cho đúng bố cục và hành vi này.
- Không sửa code, không chạy test; `SPEC.md` và `nhat-ky.md` chưa commit.

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Vì sao card nhân viên được tạo từ bản ghi nhân sự thay vì chủ quán phải tạo hai lần?
2. Tiêu chí nào xác nhận card mở đúng thư mục của đúng nhân viên?

### Còn chưa hiểu
-

## 03/12/2026 (lọc nhân viên theo ID trong DMS)
### Đã làm
- Thêm bộ lọc theo mã ID vào trang Hồ sơ & tài liệu trong SPEC.
- Ghi tiêu chí xóa bộ lọc sẽ hiện lại toàn bộ card nhân viên.
- Không sửa code hoặc chạy test; SPEC và nhật ký chưa commit.

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Vì sao lọc danh sách card ở frontend không tạo hay xóa thư mục nhân viên?
2. Khi xóa điều kiện lọc, dữ liệu nào cần hiện lại trên trang?

### Còn chưa hiểu
-

## 03/12/2026 (hướng card kính mờ cho toàn app)
### Đã làm
- Cập nhật `SPEC.md`: phong cách kính mờ, bo góc mềm và bóng nhiều lớp áp dụng cho card nội dung toàn Smart Cafe, không chỉ trang DMS.
- Đã kiểm tra kiến trúc hiện tại: `Card.jsx` là component dùng chung; kiểu dáng card nằm chủ yếu trong `.card` ở `global.css`. Một số khu vực như nhóm Cài đặt có CSS riêng.
- Chưa sửa CSS/component hoặc chạy test.

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Vì sao đổi `.card` trong CSS chung có thể làm thay đổi giao diện nhiều trang cùng lúc?
2. Vì sao cần kiểm tra các card có CSS riêng sau khi đổi kiểu dùng chung?

### Còn chưa hiểu
-

## 03/12/2026 (giao diện card kính mờ + font Be Vietnam Pro)
### Đã làm
- Chỉ sửa giao diện và font, không đổi nghiệp vụ, API, dữ liệu. Chưa commit.
- Font: cài gói `@fontsource/be-vietnam-pro` (font đóng gói cùng app, không cần mạng), nạp độ đậm 400/500/600/700 trong `src/main.jsx`; `reset.css` đặt font cho cả trang và cho nút / ô nhập.
- `tokens.css`: thêm biến kính mờ (`--kinh-nen`, `--kinh-mo`, `--kinh-vien`, `--bong-card`, `--bo-goc-card` 20px). Giữ màu navy `#3a506b` và xanh ngọc `#5bc0be`.
- `global.css`: `.card` chuyển lớp làm mờ sang `.card::before`, nên popup `position: fixed` nằm trong card không còn bị lệch; viền sáng, bóng 3 lớp, bo 20px; modal vẫn nền trắng đục, có bóng sâu hơn; dòng bảng khi rê chuột sáng lên thay vì xám.
- `CaiDat.css`: nhóm cài đặt giữ kiểu riêng (nền đục, card con phẳng) nhưng đồng bộ viền/bóng/bo góc. Sửa lỗi có từ trước: popup "Thêm ca mẫu" bị luật card con làm mất khoảng đệm và góc bo (`:not(.modal)`).
- `Dashboard.css`: khung chat trên điện thoại dùng `position: relative` (thay `static`) để lớp kính bám đúng card.
- Kiểm tra: `npm run build` được; mở bằng trình duyệt trong app và đo bằng JS các popup Hồ sơ, Thêm nhân viên, Cho nghỉ việc, Bảng lương, Sửa công, Lịch sử sửa và Sửa ca (lồng trong Sửa công), Thêm ca mẫu: lớp nền tối phủ kín màn hình, hộp thoại nằm giữa, popup lồng nằm trên. Playwright: 40 ảnh khác ảnh mốc cũ (đúng dự đoán vì đổi font); đã xem ảnh mới của Dashboard, Nhân sự, Hồ sơ, Sửa công, Thêm ca mẫu ở máy tính / điện thoại, rồi chụp lại ảnh mốc theo giao diện mới; chạy lại `npx playwright test`: 41 đạt.
- Theo review: sửa các chú thích cũ nói `.card` dùng `backdrop-filter` trực tiếp (`global.css`, `CaiDat.css`, `NhanVien.jsx`, `HopThoaiSuaCong.jsx`, chỉ sửa chú thích); gỡ cấu hình chạy thử tạm trong `D:\Claudeapp\.claude\launch.json`.
- Chưa kiểm tra: điện thoại thật (Safari iPhone), popup mã PIN (chỉ hiện sau khi cấp PIN mới, sẽ ghi dữ liệu nên không bấm).

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Vì sao `backdrop-filter` đặt thẳng lên card làm popup `position: fixed` bên trong bị lệch, còn đặt ở `::before` thì không?
2. Font đóng gói bằng `@fontsource` khác gì với tải từ Google Fonts khi máy quầy mất mạng?
3. `isolation: isolate` giúp lớp `::before` có `z-index: -1` nằm dưới chữ nhưng vẫn trong card thế nào?

### Còn chưa hiểu
-

## 03/12/2026 (triển khai giao diện sidebar nổi và workspace rộng)
### Đã làm
- Theo SPEC "Sidebar và workspace": chỉ sửa `frontend/src/pages/Layout.jsx` và `Layout.css`, không đổi nghiệp vụ, API, card kính mờ hay font. Chưa commit.
- Máy tính: sidebar thành khung nổi cách mép trái / trên / dưới 12px, bo góc 20px, có bóng, đứng yên khi cuộn (sticky). Nút ☰ trong sidebar đổi giữa mở rộng (220px, icon + tên mục) và thu gọn (72px, chỉ icon; rê chuột vào icon thấy tên). Trạng thái lưu trong `localStorage` (`sidebarMo`) nên F5 vẫn giữ. Sidebar nằm trong bố cục nên workspace tự co / giãn, không bị che; nút tròn ☰ nổi chỉ còn dùng trên điện thoại.
- Điện thoại (≤ 700px): giữ ngăn kéo như cũ. Lỗi gặp khi làm: `align-self: flex-start` (để sticky chạy trên máy tính) làm ngăn kéo `fixed` chỉ cao 296px; sửa bằng `align-self: stretch` trong phần điện thoại.
- Kiểm tra: đo bằng JS ở 1024px: mở rộng thì sidebar 220px, workspace bắt đầu ở x = 232 (rộng 792px); thu gọn thì 72px, workspace ở x = 84 (rộng 940px); cuộn trang sidebar vẫn ở y = 12. Điện thoại 375px: ngăn kéo cao đủ 812px, có nền tối. Playwright: 20 ảnh điện thoại và ảnh quầy / đăng nhập không đổi; 18 ảnh máy tính có sidebar khác mốc (đúng dự kiến), đã xem ảnh Xếp ca và focus bàn phím. `npm run build` được.
- Chưa kiểm tra: điện thoại thật; Playwright chưa có ảnh riêng cho trạng thái thu gọn.

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Vì sao sidebar nằm trong bố cục flex thì workspace tự co lại, còn sidebar `position: fixed` thì sẽ che nội dung?
2. `position: sticky` cần điều kiện gì để sidebar đứng yên khi cuộn trang?

### Còn chưa hiểu
-

## 03/12/2026 (sidebar thành card kính trong, không kéo hết chiều cao)
### Đã làm
- Theo yêu cầu mới trong SPEC "Sidebar và workspace": chỉ sửa `frontend/src/pages/Layout.css` (không cần sửa `Layout.jsx`). Không đổi nghiệp vụ, API, DMS, font hay card khác. Chưa commit.
- Máy tính (từ 701px): sidebar dùng cùng biến kính với card nội dung (`--kinh-nen`, `--kinh-mo`, `--kinh-vien`, `--bong-card`, `--bo-goc-card`); chữ và icon đổi sang màu tối của card, mục đang chọn vẫn nền xanh ngọc. Vẫn 220px / 72px, cách mép trái và trên 12px, đứng yên khi cuộn.
- Chiều cao: `min(460px, 100vh - 24px)` (⚠️ 460px là mình ước lượng theo "gần bằng hai card xếp dọc" trong ảnh PM); màn thấp hơn thì sidebar co lại và cuộn bên trong (`overflow-y: auto`).
- Điện thoại: không đổi; ngăn kéo navy, chữ sáng, cao hết màn hình như cũ (kiểu kính chỉ nằm trong khối `@media (min-width: 701px)`).
- Kiểm tra bằng trình duyệt trong app: 1024×768 sidebar 220 × 460px (thu gọn 72 × 460px), workspace bắt đầu ở x = 232 / 84, không bị che; cuộn trang sidebar vẫn ở y = 12; màn 1024×220 sidebar cao 194px, cuộn trong sidebar tới được Đăng xuất; điện thoại 375px ngăn kéo cao 812px, nền navy.
- Playwright: so với ảnh mốc cũ có 18 ảnh máy tính đổi (bang-luong, ca-mau, cai-dat, cai-dat-bao-mat, cai-dat-quay, dashboard, focus-ban-phim, focus-o-nhap, ho-so, hover-dong-bang, hover-nut, hover-nut-chinh, kiem-tra-lich, menu, nhan-vien, sua-cong, them-nv, xep-ca); 20 ảnh điện thoại và quầy / đăng nhập máy tính không đổi. Đã chụp lại ảnh mốc, chạy lại 41 đạt; `npm run build` được.
- Chưa kiểm tra: điện thoại thật; Playwright chưa có ảnh trạng thái thu gọn.

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Vì sao đặt kiểu kính của sidebar trong `@media (min-width: 701px)` thì ngăn kéo điện thoại không bị đổi?
2. `min(460px, calc(100vh - 24px))` chọn chiều cao thế nào khi màn hình cao và khi màn hình thấp?
3. Vì sao cần `overflow-y: auto` để menu cuộn bên trong sidebar thay vì bị cắt mất?

### Còn chưa hiểu
-

## 03/12/2026 (sidebar 180px / 56px, chữ 13px, icon 18px)
### Đã làm
- Theo SPEC mới mục "Sidebar và workspace": chỉ sửa `frontend/src/pages/Layout.css` (CSS đủ, không sửa `Layout.jsx`). Không đổi nghiệp vụ, API, DMS, font hay card khác. Chưa commit.
- Máy tính (khối `@media (min-width: 701px)`): mở 180px, thu gọn 56px; chữ menu 13px; icon 18px (CSS đè `width/height="20"` của `Icon.jsx`, chỉ trong sidebar); lề ngang sidebar 8px và mục menu 10px 11px để cột 56px vừa icon nằm giữa. Vẫn kiểu card kính trong; cao `calc(100vh - 24px)` nên cách mép trên / dưới 12px; menu dài thì cuộn bên trong.
- Điện thoại: không đổi (ngăn kéo navy 260px, chữ 14px, icon 20px).
- Lỗi gặp: dev server Vite đọc đúng lúc file `Layout.css` đang được ghi nên nạp bản rỗng, trang mất hết kiểu sidebar; lưu lại file và tải lại trang thì hết.
- Kiểm tra bằng trình duyệt trong app ở 1024×768: mở rộng sidebar 180 × 744px tại (12, 12), workspace từ x = 192 (rộng 817px); thu gọn 56 × 744px, workspace từ x = 68 (rộng 941px), icon nằm giữa cột; chữ 13px, icon 18 × 18; không mục nào tràn chữ; cuộn trang sidebar vẫn ở y = 12. Điện thoại 375px: ngăn kéo cao 812px, nền navy, như cũ.
- Playwright: so với ảnh mốc trước khi sửa có 18 ảnh máy tính đổi (bang-luong, ca-mau, cai-dat, cai-dat-bao-mat, cai-dat-quay, dashboard, focus-ban-phim, focus-o-nhap, ho-so, hover-dong-bang, hover-nut, hover-nut-chinh, kiem-tra-lich, menu, nhan-vien, sua-cong, them-nv, xep-ca); 20 ảnh điện thoại và quầy / đăng nhập máy tính không đổi. Đã chụp lại ảnh mốc, chạy lại 41 đạt; `npm run build` được.
- Chưa kiểm tra: điện thoại thật; Playwright chưa có ảnh trạng thái thu gọn (đã kiểm tra bằng trình duyệt).

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Vì sao CSS `width: 18px` đè được thuộc tính `width="20"` viết trong thẻ `<svg>`?
2. Vì sao phải giảm lề ngang của sidebar thì cột thu gọn 56px mới vừa icon?

### Còn chưa hiểu
-

## 03/12/2026 (mục đang chọn trong sidebar dạng kính nổi)
### Đã làm
- Theo SPEC mục "Sidebar và workspace" (mục đang chọn): chỉ sửa `frontend/src/pages/Layout.css`, trong khối máy tính `@media (min-width: 701px)`. Không đổi điều hướng, chức năng, mục chưa chọn hay card khác. Chưa commit.
- `.muc-menu.active`: nền xanh ngọc chuyển dần `--nhan` → `--nhan-dam` hơi trong, làm mờ nền sau (`backdrop-filter`), viền sáng + vệt sáng phía trên vẽ bằng `box-shadow inset` (không đổi kích thước mục), bóng gần / xa nhẹ, chữ trắng có `text-shadow` cho rõ. Icon trong mục có `drop-shadow` để nổi cùng khung.
- Điện thoại: giữ ngăn kéo cũ, mục đang chọn vẫn nền xanh ngọc đặc như trước.
- Kiểm tra bằng trình duyệt trong app: sidebar mở 180px và thu gọn 56px đều có khung kính; mục đang chọn 162 × 38px (mở) và 38 × 38px (gọn), bằng đúng mục chưa chọn nên menu không xô lệch; mục chưa chọn không có nền / bóng. Điện thoại 375px: mục đang chọn nền `#5bc0be`, không bóng.
- Playwright: so với ảnh mốc trước khi sửa có 12 ảnh máy tính đổi (cai-dat, cai-dat-bao-mat, cai-dat-quay, dashboard, focus-ban-phim, hover-dong-bang, hover-nut, hover-nut-chinh, kiem-tra-lich, menu, nhan-vien, xep-ca). 6 ảnh máy tính có popup phủ nền tối (bang-luong, ca-mau, focus-o-nhap, ho-so, sua-cong, them-nv) vẫn đạt vì nền tối làm phần khác biệt nằm trong ngưỡng so ảnh; 20 ảnh điện thoại và quầy / đăng nhập không đổi. Đã chụp lại ảnh mốc, chạy lại 41 đạt; `npm run build` được.
- Chưa kiểm tra: điện thoại thật; Playwright chưa có ảnh trạng thái thu gọn (đã kiểm tra bằng trình duyệt).

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Vì sao vẽ viền sáng bằng `box-shadow: inset ...` thay vì `border` thì menu không bị xô lệch?
2. `filter: drop-shadow` trên icon SVG khác `box-shadow` thế nào?

### Còn chưa hiểu
-

## 03/12/2026 (mục đang chọn trong sidebar trong hơn)
### Đã làm
- Chỉ sửa `frontend/src/pages/Layout.css`: giảm độ đục nền khung mục đang chọn (máy tính) từ `0.92 → 0.82` xuống `0.78 → 0.66` để thấy rõ chất kính trong. Giữ nguyên kích thước, viền sáng, bóng, `text-shadow` của chữ và `drop-shadow` của icon. Chưa commit.
- Kiểm tra bằng trình duyệt trong app: sidebar mở 180px (mục đang chọn 162 × 38px) và gọn 56px (38 × 38px), đã phóng to xem ảnh cả hai trạng thái: nền trong hơn, chữ và icon trắng vẫn rõ.
- Playwright: so với ảnh mốc trước khi sửa cả 41 ảnh vẫn đạt (thay đổi màu nhỏ, nằm trong ngưỡng so ảnh nên Playwright không bắt được); vẫn chụp lại ảnh mốc theo giao diện mới, chạy lại 41 đạt. `npm run build` được.
- Chưa kiểm tra: điện thoại thật (ngăn kéo điện thoại không bị thay đổi này).

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Số cuối trong `rgba(91, 192, 190, 0.78)` điều khiển điều gì?
2. Vì sao một thay đổi màu nhỏ có thể không làm test so ảnh Playwright bị đỏ?

### Còn chưa hiểu
-

## 03/12/2026 (giao diện chat AI Dashboard: tin nhắn và ô nhập dạng card kính)
### Đã làm
- Theo SPEC "Giao diện chat", người dùng duyệt: đầu chat để trơn, tin của chủ quán dùng card kính xanh ngọc. Chỉ sửa `frontend/src/pages/Dashboard.jsx` (bỏ class `card` của khung chat, thêm chú thích) và `Dashboard.css`. Logic, lịch sử, nút gửi, Enter / Shift+Enter, xóa hội thoại không đổi. Chưa commit.
- `Dashboard.css`: khung chat không nền / viền, giữ khoảng đệm 16px 12px, chữ tối; mỗi tin là card kính (Moki: kính trắng bên trái; chủ quán: kính xanh ngọc bên phải, góc nhọn phía người gửi); ô nhập là hộp kính bo 18px ở cuối vùng chat, bấm vào ô chữ thì viền cả hộp sáng xanh; danh sách tin cuộn phía trên ô nhập. Màn hẹp: khung chat trở lại `position: static`.
- Kiểm tra bằng trình duyệt trong app (1024px): khung chat không còn nền / bóng; ô nhập nằm cuối, trong màn hình; danh sách tin cuộn và nằm trên ô nhập; Shift+Enter xuống dòng (gõ thử rồi xóa, không gửi). `npm run build` được.
- Playwright: so với ảnh mốc trước khi sửa có 4 ảnh đổi (dashboard và menu, máy tính + điện thoại; test `menu` cũng chụp trang Dashboard), 37 ảnh còn lại không đổi.
- Sự cố: trong lúc chạy Playwright, backend ghi một lệnh `DELETE /api/ai/lich-su` (giữa test cài-đặt-bảo-mật và test menu máy tính), nên lịch sử chat trong `cafe.db` hiện 0 tin. Chưa xác định được nguồn: diff `Dashboard.jsx` không đụng logic xóa, test e2e không bấm nút xóa và Playwright tự bấm "Hủy" ở hộp xác nhận; qua proxy Vite mọi máy (kể cả điện thoại trong mạng LAN) đều hiện là 127.0.0.1. Bản sao lưu `cafe.backup-truoc-migration-r06-2026-12-02.db` còn 18 tin (02/12, 08:46–13:57). Chưa khôi phục, chờ người dùng quyết định; vì vậy chưa chụp lại ảnh mốc Dashboard.

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Vì sao bỏ class `card` thì khung chat mất nền kính, còn từng tin nhắn vẫn là card riêng?
2. `:focus-within` khác `:focus` thế nào khi muốn viền cả hộp ô nhập?

### Còn chưa hiểu
-

## 03/12/2026 (workspace bo góc, trượt vào khi có dữ liệu, nút thu gọn)
### Đã làm
- Người dùng xác nhận chính họ đã xóa hội thoại Moki; không khôi phục, không gọi API xóa chat nữa, database giữ nguyên.
- Nguyên nhân card workspace trông vuông: `Card.jsx` và `global.css` vẫn bo 20px; khung bọc `.khung-workspace` có `overflow-y: auto` nên cắt mất bóng mềm của card thành hình chữ nhật. Sửa trong `Dashboard.css`: thêm đệm quanh card đủ cho bóng (24px trên, 20px hai bên, 64px dưới) và lề âm bằng đúng chừng đó, nên card không đổi chỗ. Lần đầu chỉ đệm 12px vẫn thấy mép bóng mờ trong ảnh Playwright, nên đã nới ra.
- `SPEC.md` mục "Giao diện chat": thêm đoạn theo các lựa chọn người dùng duyệt. Chưa có bảng/biểu đồ thì không hiện workspace trống; có dữ liệu thì workspace trượt vào từ phải; nút "Thu gọn ›" thu workspace, nút "Hiện bảng / biểu đồ" ở đầu khung chat mở lại; có kết quả mới thì tự mở; không nhớ trạng thái thu gọn khi F5; chat rộng tối đa ~760px khi không có workspace.
- `Dashboard.jsx`: thêm trạng thái `thuGonWs` và hàm `hienWorkspace` (đặt dữ liệu + mở lại workspace), bỏ card trống "Bảng hoặc biểu đồ Moki tìm được sẽ hiện ở đây.", thêm hai nút trên. `Dashboard.css`: lớp `.dashboard.chi-chat` (một cột tối đa 760px), hiệu ứng trượt vào 0,3s (tắt khi máy bật giảm chuyển động), màn hẹp ≤900px chỉ hiện dần và workspace nằm dưới chat.
- ⚠️ Tự thêm 2 test vào `frontend/e2e/giao-dien.spec.js` (`dashboard-co-bang`, `dashboard-thu-gon`) dùng dữ liệu giả qua `page.route`: chỉ giả lịch sử chat và kết quả bảng nhân viên, chặn mọi lệnh ghi; không hỏi Moki, không đụng `cafe.db`.
- Kiểm tra: trình duyệt trong app (1024px) với dữ liệu thật hiện 0 tin: không có khung workspace, khung chat rộng 760px. Ảnh Playwright có dữ liệu giả: card bo tròn, bóng không còn bị cắt; thu gọn thì chat giãn ra và hiện nút "Hiện bảng / biểu đồ". So với ảnh mốc cũ đổi 4 ảnh (dashboard, menu × máy tính/điện thoại, do bỏ card trống và lịch sử chat đã bị xóa) và thêm 4 ảnh mới; đã chụp lại ảnh mốc, chạy lại 45/45 đạt; `npm run build` được. Chưa commit.

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Vì sao `overflow: auto` trên khung bọc lại làm bóng của card bên trong bị cắt, và đệm + lề âm khắc phục điều đó thế nào?
2. Tại sao trạng thái thu gọn để trong `useState` thì F5 sẽ mất, còn muốn nhớ thì cần lưu ở đâu?
3. `page.route` trong Playwright giúp test giao diện có dữ liệu mà không ghi vào database bằng cách nào?

### Còn chưa hiểu
-

## 03/12/2026 (chat giãn hết chiều rộng khi không có workspace)
### Đã làm
- Theo yêu cầu người dùng: bỏ giới hạn tối đa 760px. `Dashboard.css`: `.dashboard.chi-chat` đổi thành `grid-template-columns: minmax(0, 1fr)`, nên khi workspace thu gọn hoặc chưa có dữ liệu, khung chat giãn hết chiều rộng còn lại sau sidebar. `SPEC.md` mục "Giao diện chat" sửa câu "tối đa khoảng 760px" cho khớp. Bố cục điện thoại không đổi (ảnh điện thoại có bảng / thu gọn vẫn khớp ảnh mốc cũ).
- `frontend/e2e/giao-dien.spec.js`: thêm test `thu-gon-chat-rong-het` dùng dữ liệu giả (không gửi câu hỏi, không xóa chat, không ghi database). Test bấm "Thu gọn ›", kiểm tra không còn workspace, đo bề rộng khung chat bằng bề rộng khả dụng của `.noi-dung` (trừ đệm, lệch ≤ 1px), rồi bấm "Hiện bảng / biểu đồ" và kiểm tra workspace hiện lại. Chạy trên cả máy tính và điện thoại.
- So với ảnh mốc trước khi sửa: ảnh `dashboard-thu-gon` máy tính đổi đúng như mong muốn (chat rộng tới mép phải). Ảnh `dashboard` / `menu` đổi vì database thật lúc này đã có một hội thoại mới về ca của Lan (không phải do agent gửi). Ảnh `dashboard-co-bang` máy tính lệch 118 điểm ảnh ở chữ trong tin của chủ quán, bố cục không đổi. Đã chụp lại ảnh mốc; chạy lại 47/47 đạt; `npm run build` được. Chưa commit.

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. `minmax(0, 1fr)` khác `minmax(0, 760px)` thế nào trong `grid-template-columns`?
2. Vì sao đo bề rộng bằng `getBoundingClientRect()` trong test lại chắc chắn hơn chỉ so ảnh chụp?

### Còn chưa hiểu
-

## 03/12/2026 (hình Moki dạng component React)
### Đã làm
- Người dùng gửi file `blob-animation-v02.html` (linh vật blob xanh, 4 trạng thái) và duyệt kế hoạch: hình 40px ở đầu chat, 160px ở màn trống, cười 2 giây sau câu trả lời thành công. `SPEC.md` mục "Giao diện chat": thêm đoạn "Hình Moki" ghi vị trí, kích thước và cách đổi trạng thái.
- Tạo `frontend/src/components/moki/HinhMoki.jsx`: SVG chỉ viết một lần (bỏ gallery 4 hình), nhận `trangThai` (`idle` / `happy` / `thinking` / `working`) và `co`; đổi thuộc tính SVG sang cách viết JSX (`viewBox`, `linearGradient`, `stopColor`...); mã gradient riêng cho mỗi hình bằng `useId()` để hai hình cùng lúc không lấy nhầm màu; `aria-hidden` vì chữ "Moki" ở ngay cạnh.
- Tạo `HinhMoki.css`: chuyển động lấy từ file gốc, class đổi tiền tố `hm-` và nằm trong `.hinh-moki` để không đụng class khác; `prefers-reduced-motion: reduce` thì tắt animation, hình vẫn đổi theo trạng thái.
- `Dashboard.jsx`: thêm hình ở đầu chat và màn trống. Trạng thái chỉ suy ra từ biến đang có, không đổi API: đang hỏi mà chưa có phản hồi đầu tiên → `thinking`; đang gọi công cụ (`dangLam`) hoặc chữ đang hiện dần → `working`; trả lời xong không lỗi → `happy` 2 giây (hẹn giờ hủy khi hỏi câu mới hoặc rời trang); còn lại `idle`; có sự kiện lỗi hoặc lỗi mạng thì không cười. Sửa luôn chú thích cũ "tối đa ~760px". `Dashboard.css`: thêm `.ten-moki`, `.moki-lon`.
- ⚠️ Tự thêm `frontend/e2e/hinh-moki.spec.js` (4 test, chạy cả máy tính và điện thoại, toàn dữ liệu giả, chặn mọi lệnh ghi): màn trống (2 hình idle, đúng 40/160px, mã gradient khác nhau, ảnh chụp); đổi trạng thái thinking → working → happy (~2 giây) → idle bằng cách giả luồng trả lời trong trang; trả lỗi thì không cười; giảm chuyển động thì tắt animation. Ảnh màn trống trên điện thoại lúc đầu lệch ~2px không đều (danh sách tin cao hơn khung chút nên tự cuộn tùy lúc font tải) → test cuộn về đầu trước khi chụp, chạy lặp 6 lần đều đạt.
- Kiểm tra bằng mắt 4 trạng thái trong trình duyệt của app (gắn tạm rồi gỡ). Máy người dùng đang bật giảm chuyển động của Windows nên trong trình duyệt này hình đứng yên; đó là đúng thiết kế.
- So ảnh mốc: 8 ảnh Dashboard / menu đổi (thêm hình ở đầu chat), thêm ảnh màn trống. Sự cố: trong lần chạy cập nhật ảnh mốc, backend ghi thêm một lệnh `DELETE /api/ai/lich-su` (lần thứ 2 trong log), hội thoại thật về 0 tin. Agent không gọi lệnh này, các test Moki mới chặn mọi lệnh khác GET tới `lich-su`; chưa xác định nguồn, không khôi phục (theo yêu cầu người dùng). Đã chụp lại 4 ảnh dùng dữ liệu thật; chạy lại 55/55 đạt và trong lần chạy đó không có lệnh xóa nào; `npm run build` được. Chưa commit.

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Vì sao cần `useId()` cho mã gradient khi trang có hai hình Moki cùng lúc?
2. Trạng thái `happy` dùng `setTimeout` và `useRef`; nếu không hủy hẹn giờ khi rời trang thì chuyện gì có thể xảy ra?
3. `@media (prefers-reduced-motion: reduce)` lấy thông tin từ đâu, và làm sao bật/tắt nó trên Windows?

### Còn chưa hiểu
-

## 03/12/2026 (sửa F-01: giảm chuyển động trên màn hẹp)
### Đã làm
- Finding F-01 (Low): trong `Dashboard.css`, khối `@media (prefers-reduced-motion: reduce)` (tắt animation workspace) đứng trước khối `@media (max-width: 900px)`. Hai quy tắc cùng độ ưu tiên nên quy tắc viết sau thắng: `animation-name: ws-hien` của màn hẹp bật lại hiệu ứng hiện dần trên điện thoại dù máy đã bật giảm chuyển động.
- Sửa: chuyển khối giảm chuyển động xuống cuối file (sau khối màn hẹp), thêm chú thích vì sao phải để sau. Không đổi gì khác.
- Thêm test `workspace-giam-chuyen-dong` trong `frontend/e2e/giao-dien.spec.js`: dữ liệu giả (dùng lại `dungDuLieuGia`, lệnh ghi tới `lich-su` bị chặn), bật `reducedMotion: "reduce"`, hiện workspace và kiểm `animationName` là `none`. Chạy trước khi sửa: điện thoại trượt, máy tính đạt (đúng lỗi); sau khi sửa: cả hai đạt.
- So ảnh: `dashboard-co-bang` / `dashboard-thu-gon` (máy tính) lệch 118 / 91 điểm ảnh, chỉ ở chữ trong bong bóng tin của chủ quán; đặt lại CSS thứ tự cũ vẫn lệch y hệt → không do F-01. Đã chụp lại các ảnh này; `dashboard-thu-gon` máy tính vẫn lúc đạt lúc lệch 91 điểm (chữ hiển thị chưa ổn định, lỗi có từ trước).
- Toàn bộ Playwright: 46 đạt, 11 lệch ảnh. Các trang dùng dữ liệu thật (dashboard, menu, xếp ca, kiểm tra lịch, sửa công) cao thêm 48px vì `cafe.db` có thêm nhân viên "Việt" và hội thoại thật mới; không chụp lại các ảnh này vì không liên quan F-01. Log backend vẫn 2 lần `DELETE /api/ai/lich-su` (không tăng). `npm run build` được. Chưa commit.

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Khi hai quy tắc CSS có cùng độ ưu tiên (specificity) thì trình duyệt chọn quy tắc nào? `@media` có làm quy tắc mạnh hơn không?
2. `animation: none` và `animation-name: ws-hien` liên quan với nhau thế nào (thuộc tính viết tắt và thuộc tính con)?
3. Vì sao nên chạy test mới trước khi sửa và thấy nó trượt?

### Còn chưa hiểu
-

## 03/12/2026 (áp dụng nhận diện ONE POINT: màu, font, cấp chữ)
### Đã làm
- Đọc PDF "Branding ONE POINT" (Google Drive, sau đó bản trong `design-assets/one-point-branding-preview/`): 7 mã màu (lấy đúng điểm ảnh trong PDF), tỉ lệ dùng màu, font Gustavo / Lucida Bright, cấp chữ H1 60/75, H2 32/40, BODY 16/26, CAPTION 12/20. Kế hoạch được duyệt sau 3 lần chỉnh.
- Kiểm tra font: 6 file Gustavo TTF có đủ các ký tự tiếng Việt phổ biến (đã thử 59 ký tự); bộ `Gustavo_trial-*.otf` chỉ có 66 ký tự Latin, `1-LBRITE.TTF` (Lucida Bright) thiếu 56 ký tự → không dùng. Chưa có Gustavo Bold: chữ đậm do trình duyệt làm đậm từ Medium.
- Font: `frontend/src/styles/fonts.css` (mới) khai báo 6 file TTF, trỏ thẳng vào thư mục branding (không chép, không chuyển đổi); `tokens.css` nạp file này. `frontend/vite.config.js`: Vite chỉ đọc thêm đúng thư mục `design-assets/one-point-branding-preview/`, giữ quyền mặc định của frontend; đã thử: font 200, `SPEC.md` / `AGENTS.md` / `backend/main.py` 403. `.gitignore`: chỉ thêm đúng đường dẫn thư mục branding (font dùng thử, không commit).
- Màu và cấp chữ: `styles/tokens.css` (đổi giá trị biến màu, giữ tên biến; thêm biến cấp chữ, màn ≤ 900px thu nhỏ H1/H2), `reset.css` (font, cỡ mặc định 14/22, h1–h4), `global.css` (nút, bảng, chú thích, form, popup, thanh biểu đồ, tag trạng thái). Bỏ màu navy / xanh ngọc viết thẳng ở `pages/Layout.css`, `Dashboard.css`, `XepCa.css`, `Quay.css`, `NhanVien.css`, `CaiDat.css`, `Login.css` (bỏ ép h1 22px), `components/chung/ThanhCanhBao.css`, `quay/XinOff.css`, `luong/HopThoaiBangLuong.css`, `cham_cong/LichSuCa.css`, `nhan_su/HoSoNhanVien.css`. Giữ màu đỏ/xanh lá/vàng báo hiệu và màu Moki. Không sửa logic `.jsx`, API, backend, database.
- Xem ảnh thấy tag "Pha chế" (nâu nhạt) và "Phục vụ" (xám nhạt) gần như cùng màu → đổi "Pha chế" sang nền Coffee Brown chữ trắng. Độ tương phản các cặp chữ/nền chính đều ≥ 4.5:1 (thấp nhất: chữ phụ 4.9, tin của chủ quán 5.3).
- `SPEC.md`: thêm mục "Nhận diện ONE POINT" (màu, cách dùng, màu giữ ngoài bảng, font, cấp chữ web); sửa câu "tông xanh xám" và "khung xanh" của sidebar.
- Playwright không ghi vào `cafe.db` thật:
  - ⚠️ Tự thêm `frontend/e2e/chan-ghi.js`: gắn vào cả phiên trình duyệt (phủ tab mới, popup); chặn mọi `/api` không phải GET, chỉ cho qua `POST /api/ai/workspace` (đã đọc mã: các tool chỉ đọc); giả lập 2 API GET có thể ghi (`/api/thong-bao/canh-bao` tạo thông báo / cập nhật máy quầy, `/api/quay/trang-thai` cập nhật lần dùng máy). `giao-dien.spec.js`, `hinh-moki.spec.js` đổi import sang file này.
  - Không chạy bước đăng nhập: dùng cookie `e2e/.cookie.json` đã lưu, chạy `npx playwright test --project=may-tinh --project=dien-thoai --no-deps`; trước mỗi lần chạy thử cookie bằng `GET /api/nhan-vien` (200). Chạy thường `npx playwright test` thì bước đăng nhập vẫn chạy như cũ.
  - Test `chan-ghi-moi-tab`: thử gửi lệnh ghi tới một đường dẫn API không tồn tại từ trang, tab mới và popup → cả ba bị chặn (lần đầu định thử bằng chính `DELETE /api/ai/lich-su` nhưng bị hệ thống chặn vì nếu lớp chặn hỏng sẽ xóa chat thật).
  - Log backend trước/sau mọi lần chạy không đổi: `DELETE /api/ai/lich-su` 2, `/api/dang-nhap` 63, `POST /api/ai/chat` 3, tổng lệnh không phải GET (trừ `POST /api/ai/workspace`) 69 — đều là số cũ từ trước.
- ⚠️ Tự thêm `frontend/e2e/branding.spec.js` (máy tính + điện thoại): Gustavo đã tải 3 độ đậm và vẽ được câu tiếng Việt có dấu; nền trang, nút chính, cỡ / chiều cao dòng / độ đậm / giãn chữ của H1, H2, chú thích, tin chat, chữ nhỏ.
- Ảnh `dashboard` (dữ liệu thật) lúc đạt lúc lệch ~60px từ trước khi đổi branding: card "Kết quả kiểm tra" tự cuộn mượt lên đầu workspace (`KetQuaKiemTra.jsx`), ảnh chụp lúc trước lúc sau khi cuộn xong. Không sửa app; test chờ tới khi card đã ở đầu khung, và chờ font tải xong trước khi chụp. Chạy lặp 4 lần đều đạt.
- Chụp ảnh mốc trước khi sửa CSS, so lại sau khi sửa (46 ảnh đổi như dự kiến), xem ảnh từng trang ở 1024px và 375px rồi chụp mốc mới. Lần chạy cuối: 62/62 đạt; `npm run build` được (xóa `dist/` sau khi build vì có chép font dùng thử). Chưa commit.

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. `@font-face` cho cùng tên "Gustavo" nhưng khác `font-weight` / `font-style` giúp trình duyệt chọn file nào khi gặp `font-weight: 700` mà không có file Bold?
2. Vì sao chặn ghi bằng `context.route` (cả phiên trình duyệt) an toàn hơn `page.route` (một trang), và nó vẫn không chặn được `page.request`?
3. Độ tương phản 4.5:1 nghĩa là gì, và vì sao Neutral Grey không dùng được cho chữ phụ trên nền Warm White?

### Còn chưa hiểu
-

## 03/12/2026 (card kính trong và nổi trở lại sau đổi nhận diện)
### Đã làm
- `frontend/src/styles/tokens.css`: nền kính Pure White trong hơn (66% → 38%), bóng card đậm hơn, lớp bóng xa ngả Coffee Brown.
- `frontend/src/styles/reset.css`: nền trang thêm 3 vệt màu (Warm Beige, Ink Blue Black rất nhạt, Coffee Brown) để thấy được kính mờ phía trên.
- `frontend/src/pages/CaiDat.css`: bỏ khung nhóm đục và luật làm phẳng card con; mỗi mục trong Cài đặt là card kính nổi riêng, cách nhau 20px.
- `frontend/e2e/branding.spec.js`: thêm test đo card có bóng, lớp kính mờ và nền trong (Cài đặt, Xếp ca) và test popup nền đục che các card khác lẫn nút ☰.
- Chụp lại ảnh mốc; Playwright 68/68 đạt; `npm run build` thành công. Log backend không thêm lệnh ghi nào trong lúc chạy test. Chưa commit.

### Tôi hiểu được
- 

### Câu hỏi gợi ý
1. Vì sao card kính cần có màu ở nền trang phía sau thì mới thấy được hiệu ứng `backdrop-filter: blur`?
2. Tại sao đặt lớp kính ở `::before` thay vì ngay trên `.card` lại giúp popup `position: fixed` bên trong card không bị lỗi?
3. Khi nền card trong hơn, làm sao kiểm tra chữ phụ vẫn đủ tương phản để đọc?

### Còn chưa hiểu
- 

## 03/12/2026 (tiêu đề Gustavo Medium, chữ còn lại Be Vietnam Pro)
### Đã làm
- `frontend/src/styles/tokens.css`: font chung đổi thành Be Vietnam Pro; thêm biến `--font-tieu-de` (Gustavo).
- `frontend/src/styles/reset.css`: h1, h2 dùng `--font-tieu-de`, độ đậm 500 (trước là 700/600 do trình duyệt làm đậm giả). Cỡ chữ, màu, bố cục giữ nguyên.
- `frontend/src/styles/fonts.css`: chỉ còn khai báo Gustavo Medium; các file font gốc trong `design-assets/one-point-branding-preview/` giữ nguyên.
- `frontend/src/main.jsx`: nạp thêm Be Vietnam Pro 300 cho chữ chú thích Light.
- `frontend/e2e/branding.spec.js`: test đo h1/h2 là Gustavo 500, chữ thân / chú thích / tin chat là Be Vietnam Pro, chỉ tải bản Gustavo Medium.
- `SPEC.md`: cập nhật dòng Font và cấp chữ trong mục Nhận diện ONE POINT.
- Chụp lại ảnh mốc; Playwright 68/68 đạt; `npm run build` thành công. Log backend không thêm lệnh ghi nào. Chưa commit.

### Tôi hiểu được
- 

### Câu hỏi gợi ý
1. Vì sao dùng file font Medium thật (500) lại đẹp hơn để trình duyệt tự làm đậm (700) từ file Medium?
2. Biến CSS `--font-tieu-de` giúp gì khi sau này muốn đổi font tiêu đề cho cả app?
3. Khai báo `@font-face` nhưng không dùng thì trình duyệt có tải file font đó không?

### Còn chưa hiểu
- 

## 03/12/2026 (nút chức năng kính nổi)
### Đã làm
- `SPEC.md`: ghi quy tắc nút mới. Mọi nút chức năng (kể cả Lưu/Gửi/Hủy/Đóng trong popup, Duyệt/Từ chối, Thu hồi, Cho nghỉ, Nhập giờ...) là kính nổi: nút chính kính tối One Point Black, nút phụ kính sáng viền Coffee Brown, rê chuột chỉ đổi màu. Chỉ Sửa/Xóa theo dòng bảng giữ gọn; Vào/Ra ca giữ xanh/đỏ; nút icon giữ nguyên.
- `frontend/src/styles/tokens.css`: thêm `--nut-kinh-sang`, `--nut-kinh-toi`, `--bong-nut`.
- `frontend/src/styles/global.css`: `.nut` và `.nut-chinh` thành kính nổi; thêm class `.nut-dong` (nền đục, không mờ, không bóng).
- `CaMau.jsx`, `NhanVien.jsx`, `NutCa.jsx`: chỉ thêm class `nut-dong` cho 6 nút Sửa/Xóa (Hủy ca) theo dòng, không đổi logic.
- `frontend/src/components/chung/ThanhCanhBao.css`: nút trên thanh cảnh báo màu dùng kính dày hơn (85–92%) để chữ vẫn đọc rõ (kính 45% trên nền nâu chỉ đạt ~3:1).
- `frontend/e2e/branding.spec.js`: test nút kính / nút gọn / popup / rê chuột không đổi bóng; sửa test màu nút chính.
- Chụp lại ảnh mốc; Playwright 70/70 đạt; `npm run build` thành công. Log backend không thêm lệnh ghi nào. Chưa commit.

### Tôi hiểu được
- 

### Câu hỏi gợi ý
1. Vì sao luật `.nut:hover` vẫn đổi được màu nút dù `.nut-dong` đứng sau trong file CSS (gợi ý: độ ưu tiên của selector)?
2. Tại sao cùng một nút kính lại cần nền dày hơn khi đặt trên thanh màu nâu so với trên card sáng?
3. Khi nào nên thêm một class vào JSX thay vì cố viết selector CSS theo vị trí phần tử?

### Còn chưa hiểu
- 

## 03/12/2026 (nút Sửa/Xóa theo dòng cũng là kính nổi)
### Đã làm
- `SPEC.md` (người dùng đã cập nhật): Sửa/Xóa theo dòng ở Ca mẫu, Nhân sự, Sửa/Hủy ca trong bảng chấm công cũng là kính nổi.
- `frontend/src/styles/global.css`: xóa class `.nut-dong`.
- `CaMau.jsx`, `NhanVien.jsx`, `NutCa.jsx`: bỏ class `nut-dong` khỏi 6 nút, không đổi logic.
- `frontend/e2e/branding.spec.js`: bỏ hàm `laGon`; Sửa/Xóa ở Nhân sự và Ca mẫu giờ kiểm tra bằng `laKinh` (có bóng, có lớp mờ, nền hơi trong).
- Playwright: 15 ảnh lệch, đã xem bằng mắt (Nhân sự, Sửa công). Ảnh dashboard/menu điện thoại lệch do dữ liệu thật đổi theo ngày (thêm dòng vắng mặt 03/12), không do nút. Đã chụp lại ảnh mốc, chạy lại 70/70 đạt. `npm run build` được. Chỉ xóa `dist/`, `test-results/` của lượt này. Log ghi backend giữ nguyên.
- Tương phản tính theo độ trong của kính: chữ đỏ `#dc2626` trên nút kính sáng đặt trên card chỉ ~4.0–4.24:1 (trước đây nền đục ~4.63:1), dưới mức 4.5:1 của SPEC. Người dùng chọn giữ nguyên màu đỏ hiện tại.
- Chưa commit.

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Vì sao cùng một màu chữ đỏ, đặt trên nền kính trong thì tương phản lại thấp hơn trên nền trắng đục?
2. Khi bỏ một class CSS, làm sao để chắc không còn file nào dùng tới nó (gợi ý: tìm theo tên class)?

### Còn chưa hiểu
-

## 03/12/2026 (workspace tối đa 3 card, tin chủ quán nâu nhạt)
### Đã làm
- `backend/controllers/ai.py`: sự kiện "xong" của `/api/ai/chat` gửi kèm `id` tin Moki vừa lưu (không đổi bảng, không đổi dữ liệu). Thêm `backend/tests/test_ai_chat.py` (DB tạm, Moki giả). pytest 174/174 đạt. Đã khởi động lại backend.
- `frontend/src/pages/Dashboard.jsx`: workspace giữ danh sách tối đa 3 card, mới nhất ở trên. Đủ 3 card thì không thêm, hiện câu báo "hãy xóa một card trước" ngay dưới câu trả lời của Moki (không lưu lịch sử) và mở workspace. Nút × trên từng card chỉ bỏ card, không gọi API; id tin của card đã xóa lưu trong `localStorage` (`mokiCardDaXoa`). F5: workspace thu gọn, khôi phục tối đa 3 kết quả mới nhất chưa bị xóa, gọi lại `POST /api/ai/workspace` (chỉ đọc) cho từng card. Xóa hội thoại thì xóa luôn card và danh sách đã xóa.
- `frontend/src/pages/Dashboard.css`: `.nen-workspace` là card kính nền lớn; nút × ở góc card; tin chủ quán nền Coffee Brown 16–26%, viền sáng, chữ Ink Blue Black (tương phản từ 5.93:1 trở lên).
- Test: thêm `e2e/workspace.spec.js` (3 card, báo đủ 3, xóa card không có lệnh DELETE, F5 không khôi phục card đã xóa, id nhận lúc Moki trả lời xong); sửa `giao-dien.spec.js` (F5 thu gọn, đúng 1 card) và `branding.spec.js` (màu tin chủ quán). Chụp lại 8 ảnh Dashboard sau khi xem bằng mắt.
- Lỗi đã gặp: chế độ dev (React StrictMode) chạy phần khôi phục 2 lần nên card bị nhân đôi; sửa bằng cách bỏ card đã có, thêm kiểm tra "đúng 1 card".
- Chưa kiểm tra: trên trang thật với Moki thật (trình duyệt trong app chưa đăng nhập, không đăng nhập mới); điện thoại thật. Chưa commit.

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Vì sao lưu "card đã xóa" trong `localStorage` thì F5 vẫn nhớ, nhưng mở trên máy khác thì card lại hiện?
2. Vì sao ở chế độ dev React chạy `useEffect` hai lần, và code cần viết thế nào để chạy hai lần vẫn đúng?
3. Trong `gui()`, vì sao phải đọc số card qua `useRef` thay vì biến state `cards`?

### Còn chưa hiểu
-

## 03/12/2026 (sửa 2 lỗi Codex review: card hiện lại sau F5)
### Đã làm
- Lỗi 1: kết quả thứ tư bị từ chối lúc workspace đủ 3 card vẫn được lưu trong lịch sử, nên F5 khôi phục thành card. Sửa: khi Moki trả lời xong (sự kiện "xong" có id) mà kết quả đã bị từ chối, ghi id đó vào danh sách không hiện lại.
- Lỗi 2: card bị xóa khi Moki chưa trả lời xong (chưa có id) không được ghi nhớ, F5 hiện lại. Sửa: nhớ khóa card đó (`useRef`), khi có id thì ghi id vào danh sách không hiện lại.
- Cả hai trường hợp chỉ bỏ card; tin nhắn vẫn giữ trong lịch sử chat. Danh sách lưu ở `localStorage` (`mokiCardDaXoa`), bỏ id trùng. File: `frontend/src/pages/Dashboard.jsx`.
- Lưu ý: việc xóa card chỉ lưu trên trình duyệt đang dùng, chưa đồng bộ giữa máy tính và điện thoại (xóa trên máy tính thì điện thoại vẫn có thể khôi phục card đó). Muốn đồng bộ thì phải lưu ở backend.
- Test: thêm `workspace-khong-hien-lai-sau-f5` trong `frontend/e2e/workspace.spec.js`, mô phỏng backend thật ngay trong trang (lịch sử lưu ở sessionStorage nên còn sau F5; mỗi lần hỏi lưu câu hỏi + câu trả lời có workspace; "xong" kèm id đến sau 1,5 giây để kịp xóa card khi chưa có id). Đã thử tạm tắt phần sửa: test báo lỗi ("Kết quả 10" quay lại); bật lại thì đạt. Sửa kỳ vọng `localStorage` của test cũ thành `[10, 8]`.
- Kết quả: Playwright 73/74 (ảnh `ho-so` máy tính lệch 25 điểm ảnh, lúc có lúc không, trang không sửa); pytest 174/174; `npm run build` được; log backend không có lệnh ghi (chỉ GET và `POST /api/ai/workspace`). Chỉ xóa `dist/`, `test-results/` của lượt này. Chưa commit.

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Vì sao card chưa có id thì không thể ghi ngay vào danh sách "đã xóa", mà phải chờ sự kiện "xong"?
2. `localStorage` và `sessionStorage` khác nhau thế nào, và vì sao test dùng `sessionStorage` để giả lịch sử còn sau F5?
3. Muốn việc xóa card đồng bộ giữa máy tính và điện thoại thì cần lưu ở đâu, và phải đổi gì ở backend?

### Còn chưa hiểu
-

## 03/12/2026 (tag vị trí trang Xếp ca tách rõ khỏi nền card)
### Đã làm
- Rà màu tag: Phục vụ (Ink Blue Black 10%) chỉ chênh nền card 1.2:1, Thu ngân (Warm Beige) 1.3–1.6:1 nên gần như lẫn vào card; chữ trên tag vẫn đủ đọc.
- Người dùng chọn phương án A. `frontend/src/pages/XepCa.css`: Pha chế giữ nền Coffee Brown, chữ Pure White; Phục vụ nền Pure White, viền 1px và chữ Ink Blue Black; Thu ngân nền Warm Beige, viền 1px Coffee Brown, chữ Ink Blue Black. Tag có viền bớt 1px đệm để giữ kích thước, lưới lịch không xô lệch. Không đổi màu card, nền hay thành phần khác.
- Tương phản: tag so với nền card từ 6.4:1 trở lên (Phục vụ, Thu ngân nhờ viền); chữ trên tag 7.9–13.4:1.
- `SPEC.md` (Cách dùng màu): ghi lại màu 3 tag vị trí.
- `frontend/e2e/branding.spec.js`: thêm test `branding-tag-vi-tri` đo màu nền / viền / chữ 3 tag và kiểm tra 3 tag cao bằng nhau.
- Playwright: 8 ảnh trang Xếp ca lệch đúng dự kiến, đã xem bằng mắt (máy tính, điện thoại) rồi chụp lại mốc riêng 8 ảnh đó; chạy lại 75/76 (ảnh `ho-so` máy tính vẫn lệch 25 điểm ảnh lúc có lúc không, trang không sửa). `npm run build` được; log backend không có lệnh ghi. Chỉ xóa `dist/`, `test-results/` của lượt này. Chưa commit; chưa thử điện thoại thật.

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Vì sao tag nền trắng vẫn tách khỏi card trắng được khi có viền đậm (gợi ý: tương phản của viền với nền)?
2. Vì sao thêm `border: 1px` lại phải bớt 1px `padding` để tag không to ra?

### Còn chưa hiểu
-

## 03/12/2026 (Be Vietnam Pro toàn app, setup.bat, rà database trước khi đưa lên Git)
### Đã làm
- Font: toàn bộ giao diện dùng Be Vietnam Pro, kể cả h1/h2 (giữ độ đậm 500, cỡ, màu, giãn chữ). Xóa `frontend/src/styles/fonts.css` (khai báo Gustavo), biến `--font-tieu-de`, dòng `@import` trong `tokens.css`; bỏ cấu hình `server.fs.allow` trong `frontend/vite.config.js` (chỉ dùng để đọc thư mục font). Gói `@fontsource/be-vietnam-pro` đã nạp đủ 300/400/500/600/700 (đúng các độ đậm app dùng). Tìm toàn project: không còn chỗ khai báo hay trỏ tới file Gustavo; bản build không có file font TTF/OTF.
- `SPEC.md`: dòng Font và cấp chữ đổi sang Be Vietnam Pro; ghi rõ không đưa file font, PDF branding, thư mục `design-assets/` lên Git. `.gitignore`: chặn cả `design-assets/`.
- `setup.bat` (thư mục gốc, CRLF, thêm `.gitattributes` giữ CRLF cho file .bat): tự `cd` về thư mục dự án (`%~dp0`); kiểm tra Python 3.10+ (`py -3` hoặc `python`) và Node.js 20+ / npm (react-router 7 cần Node 20), thiếu thì báo link cài rồi dừng; tạo `backend\.venv`, cài `requirements.txt`; `npm ci`; dùng `backend\cafe.db` có sẵn, không ghi đè, chưa có thì báo và chỉ lệnh `seed.py` (không tự chạy); Ollama/`qwen3:8b` chỉ hướng dẫn, không tự tải; mở backend (8000) và frontend (5173) ở 2 cửa sổ riêng (`cmd /k` nên cửa sổ giữ mở), in URL và tài khoản demo. App không đọc `.env` nên không tạo file `.env`.
- `README.md` mới: cách cài/chạy bằng `setup.bat`, chạy tay, Moki tùy chọn, kiểm tra.
- Thử `setup.bat` trên bản sao tạm (scratchpad, chạy từ thư mục khác để thử `%~dp0`): lần 1 có database, tạo `.venv`, cài thư viện, `npm ci`, mở 2 server; backend `/docs` 200, frontend 200, proxy `/api/nhan-vien` 401 (đúng vì chưa đăng nhập); đã xác nhận 2 server chạy từ bản sao rồi tắt. Lần 2 và 3 bỏ database: báo thiếu database, `.venv` có sẵn thì không tạo lại. Mã băm `cafe.db` gốc và bản sao không đổi.
- Rà `backend/cafe.db` ở chế độ chỉ đọc: nhân viên, lịch, chấm công, chat là dữ liệu demo; mật khẩu, PIN, mã máy quầy lưu dạng hash; email cảnh báo trống. NHƯNG bảng `phien_dang_nhap` lưu token phiên dạng thô (`secrets.token_hex(32)`), 66 phiên còn hạn tới 04/12/2026 02:55. Theo yêu cầu, dừng phần đưa database lên repo public và báo PM; không sửa database, không thêm ngoại lệ `.gitignore` cho `cafe.db`.
- Kiểm tra: pytest 174/174; `npm run build` được; Playwright 42 ảnh lệch do tiêu đề đổi font (đã xem bằng mắt đăng nhập, Xếp ca điện thoại), chụp lại mốc rồi chạy lại 76/76; log backend không có lệnh ghi.

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Vì sao lưu token phiên dạng thô trong database thì không được đưa database lên repo public, còn mật khẩu dạng hash thì ít rủi ro hơn?
2. `%~dp0` trong file .bat là gì, và vì sao cần nó khi người dùng bấm đúp file từ Explorer?
3. `npm ci` khác `npm install` thế nào, và vì sao setup dùng `npm ci`?

### Còn chưa hiểu
-

## 03/12/2026 (đưa database demo backend/cafe.db lên repo)
### Đã làm
- Người dùng/PM quyết định đưa nguyên `backend/cafe.db` hiện tại lên repo, giữ cả các dòng trong `phien_dang_nhap` (đã được báo trước là có token phiên dạng thô còn hạn tới 04/12/2026 02:55); không xóa, sửa hay làm sạch database.
- Xác nhận trước khi stage (chỉ đọc): đúng file `backend/cafe.db`, `PRAGMA integrity_check` = ok, 7 nhân viên demo, tài khoản `admin01`, 148 dòng `phien_dang_nhap`; hash SHA-256 `30dee60e29f4ddbf3fb60433a7707f871edb7504279689378a3911367f6b4df8`, trùng hash lúc rà nội dung trước đó.
- `.gitignore`: ngoại lệ hẹp `!backend/cafe.db`; backup `cafe.backup-*.db` và database khác vẫn bị bỏ qua (đã kiểm tra bằng `git check-ignore`). `.gitattributes`: `*.db binary` để Git không đổi xuống dòng.
- `setup.bat`: đã có `backend\cafe.db` thì dùng nguyên, không ghi đè; chưa có thì lấy lại bản đã commit (`git checkout HEAD -- backend/cafe.db`); không lấy được (thiếu Git) thì báo cách tạo dữ liệu giả.
- `SPEC.md` (Mô hình dữ liệu) và `README.md` (mục Database demo): ghi rõ database đi kèm repo là dữ liệu demo giả, commit nguyên trạng, không dùng làm database thật.
- Thử `setup.bat` trên bản sao tạm có Git riêng (cafe.db được track): (A) có sẵn database: dùng nguyên, hash không đổi; (B) xóa database: tự lấy lại bản đã commit, hash đúng `30dee60e…`; (C) database khác bản commit: giữ nguyên, không ghi đè. Cả 3 lần thoát mã 0, backend `/docs` 200, frontend 200, Vite chạy từ bản sao; đã tắt server thử.
- pytest 174/174; `npm run build` được. Hash `cafe.db` gốc không đổi sau các bước kiểm tra.

### Tôi hiểu được
-

### Câu hỏi gợi ý
1. Vì sao cần dòng `!backend/cafe.db` đứng SAU dòng `*.db` trong `.gitignore`?
2. Đánh dấu `*.db binary` trong `.gitattributes` giúp tránh lỗi gì khi máy bật `core.autocrlf`?
3. Vì sao setup dùng `git checkout HEAD -- backend/cafe.db` chỉ khi file chưa có, thay vì luôn chép đè?

### Còn chưa hiểu
-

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

## 30/11/2026 (làm đẹp giao diện)
### Đã làm
- `frontend/src/index.css` (mới): giao diện chung — nền tối hơi mờ (#1c1d21), nội dung đặt trong card trắng có bo góc và đổ bóng, màu nhấn nâu cà phê, nhãn trạng thái dạng viên thuốc, nút có kiểu chính/phụ/xóa.
- `frontend/src/main.jsx`: nạp `index.css`.
- `frontend/src/pages/NhanVien.jsx`: bảng danh sách nhân viên đặt trong card trắng, có dòng tóm tắt "số nhân viên · số đang làm"; lỗi khi lưu hiện trong modal thay vì sau lưng modal.
- `frontend/src/pages/Layout.jsx`, `CaiDat.jsx`, `Login.jsx`: chuyển từ style inline sang dùng class CSS; trang đăng nhập và cài đặt cũng là card trắng.
- Chạy thử qua trình duyệt ở 1024px và 1280px: không tràn ngang; xem modal Thêm nhân viên, trang Cài đặt, trang Đăng nhập đều đúng.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Biến CSS (`--nhan: #c08552` rồi dùng `var(--nhan)`) có lợi gì so với viết thẳng mã màu ở mỗi chỗ?
2. Vì sao tách CSS ra file `index.css` riêng tốt hơn viết `style={{...}}` ngay trong từng component?
3. `rgba(0,0,0,0.6)` ở nền modal: số 0.6 cuối cùng là gì, đổi thành 1 thì nhìn sẽ khác thế nào?

- ...

### Còn chưa hiểu
- ...

## 30/11/2026 (đổi bảng màu)
### Đã làm
- Đổi bảng màu trong `frontend/src/index.css` theo màu Hùng chọn:
  - Nền trang: `#F7F8F0` (be sáng).
  - Nút chính (Thêm/Lưu/Đăng nhập/Đổi mật khẩu): `#5BC0BE` (xanh ngọc).
  - Nút phụ (Sửa/Cho nghỉ/Hủy): viền `#3A506B` (xanh navy), rê chuột thì nền đổi navy.
  - Chữ chính: `#355872`.
- Sidebar dùng navy `#3A506B`, mục đang chọn tô xanh ngọc; card trắng, bóng nhạt hơn cho hợp nền sáng.
- Chạy thử qua trình duyệt: trang đăng nhập, danh sách nhân viên, modal thêm nhân viên đều đúng màu.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao gom hết màu vào `:root` (biến CSS) giúp việc đổi cả bảng màu chỉ sửa một chỗ?
2. Chữ trắng trên nút xanh ngọc `#5BC0BE` có dễ đọc không, và vì sao màu nền nút sáng thì nên cân nhắc màu chữ?
3. Sidebar navy nhưng mục đang chọn lại tô xanh ngọc — vì sao cần màu khác nhau ở đây?

- ...

### Còn chưa hiểu
- ...

## 30/11/2026 (chỉnh nút Xóa + tiêu đề)
### Đã làm
- `frontend/src/index.css`: nút Xóa khi rê chuột đổi nền đỏ đậm (#b91c1c), chữ trắng.
- Phóng to tiêu đề card (`Danh sách nhân viên`, `Đổi mật khẩu`) từ 18px lên 26px.
- Chạy thử qua trình duyệt: tiêu đề to hơn, rê chuột vào Xóa thấy nền đỏ đậm.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. `:hover` trong CSS nghĩa là gì, và vì sao chỉ đổi màu khi rê chuột vào?
2. Sửa cỡ chữ ở `.card-dau h2` làm cả tiêu đề trang Cài đặt cũng to theo — vì sao, và nếu chỉ muốn to riêng trang Nhân sự thì làm thế nào?

- ...

### Còn chưa hiểu
- ...

## 30/11/2026 (card trong suốt)
### Đã làm
- `frontend/src/index.css`: card trên trang chuyển sang nền trắng mờ `rgba(255,255,255,0.65)` kèm `backdrop-filter: blur(8px)` (hiệu ứng kính mờ). Modal giữ nền trắng đục để không bị xỉn khi nằm trên lớp phủ tối.
- Chạy thử qua trình duyệt: card hơi lộ nền phía sau.
- Lưu ý: nền trang hiện là một màu phẳng (#F7F8F0) nên độ trong suốt ít lộ; muốn thấy rõ hiệu ứng kính cần nền có chuyển sắc hoặc ảnh phía sau.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Số alpha trong `rgba(255,255,255,0.65)` nghĩa là gì?
2. Vì sao nền phẳng một màu thì để card trong suốt gần như không thấy khác biệt?
3. `backdrop-filter: blur()` khác gì so với chỉ giảm độ đục của nền card?

- ...

### Còn chưa hiểu
- ...

## 30/11/2026 (nền chuyển sắc)
### Đã làm
- `frontend/src/index.css`: nền trang thêm 2 vệt chuyển sắc `radial-gradient` (xanh ngọc góc trên trái, navy góc dưới phải) chồng lên màu be #F7F8F0, kèm `background-attachment: fixed` để nền đứng yên khi cuộn.
- Chạy thử qua trình duyệt: card kính mờ giờ lộ được màu nền phía sau.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. `radial-gradient(circle at 20% 15%, màu, transparent 45%)` — từng phần trong đó nghĩa là gì?
2. Vì sao khai báo nhiều lớp nền cách nhau bằng dấu phẩy thì lớp viết trước nằm trên?
3. `background-attachment: fixed` thay đổi gì khi trang dài và phải cuộn?

- ...

### Còn chưa hiểu
- ...

## 30/11/2026 (PIN tự sinh)
### Đã làm
- `backend/main.py`: thêm `_sinh_pin_moi()` bốc PIN 4 số bằng `secrets`, bốc lại nếu trùng nhân viên đang làm (tối đa 50 lần). Thêm nhân viên không cần gửi PIN nữa, API trả PIN về đúng một lần. Bỏ đổi PIN trong API sửa. Thêm API `POST /api/nhan-vien/{id}/cap-pin-moi` (PIN mới luôn khác PIN cũ).
- `backend/test_pin.py`: 4 bài kiểm tra bằng `assert` (bốc trùng thì bốc lại, PIN người đã nghỉ được dùng lại, trùng mãi thì báo lỗi, PIN luôn đủ 4 số). Chạy: `.venv\Scripts\python test_pin.py`.
- `NhanVien.jsx`: bỏ ô nhập PIN; thêm hộp thoại `HopThoaiPin` hiện PIN một lần sau khi thêm.
- `CaiDat.jsx`: thêm card "Cấp PIN mới" (chọn nhân viên đang làm → cấp PIN).
- `index.css`: kiểu chữ số PIN to; ô `select` cùng kiểu với ô nhập.
- Sửa lỗi: hộp thoại bị kẹt trong card (do `backdrop-filter` của card làm `position: fixed` tính theo card). Đưa các hộp thoại ra ngoài card.
- `SPEC.md`: ghi quy tắc PIN tự sinh, cấp lại ở trang Cài đặt.
- Chạy thử qua API và trình duyệt: thêm nhân viên thấy PIN, cấp lại PIN thì PIN cũ hết hiệu lực; nhân viên test đã xóa.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao PIN lưu dạng hash thì chủ quán chỉ xem được một lần, không xem lại được?
2. `secrets.randbelow` khác gì `random.randint`, và vì sao dùng `f"{so:04d}"` thay vì `str(so)`?
3. Vì sao hộp thoại bị kẹt trong card khi card có `backdrop-filter`?

- ...

### Còn chưa hiểu
- ...

## 30/11/2026 (bỏ icon tên phần mềm)
### Đã làm
- `Layout.jsx` (sidebar) và `Login.jsx` (trang đăng nhập): bỏ icon ☕ trước chữ "Smart Cafe mini".
- Xem lại trên trình duyệt: sidebar chỉ còn chữ.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Icon ☕ là một ký tự emoji hay một file ảnh? Làm sao biết?
2. Vì sao phải sửa ở 2 file mới bỏ hết được icon?

- ...

### Còn chưa hiểu
- ...

## 30/11/2026 (đưa xếp ca vào v1)
### Đã làm
- `SPEC.md`: thêm chức năng **4. Xếp ca**: ca mẫu, lịch tuần do chủ quán tự xếp, nút Kiểm tra lịch với 5 mục (lệch giờ, trùng/quá giờ, thiếu vị trí, so với chấm công, tổng lương ước tính), ngưỡng chỉnh trong Cài đặt (mặc định 8 giờ/tuần, 8 giờ/ngày, 10 phút), AI giải thích lỗi và gợi ý sửa. Vị trí nhân viên thành danh sách cố định 3 vị trí. Thêm 3 bảng `ca_mau`, `lich_ca`, `cai_dat`; tool `kiem_tra_lich`; component `ScheduleCheck`. Kế hoạch: xếp ca là bước 3 mới, các bước sau lùi 1 (ngày lễ thành bước 9), ước lượng 5–7 tuần. Bỏ "ca làm cố định" khỏi mục Không làm ở v1.
- `AGENTS.md`: đổi "bước 8" thành "bước 9", thêm `ScheduleCheck` vào danh mục component.
- Chưa viết code; bước 3 sẽ có kế hoạch riêng.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao các con số kiểm tra lịch phải do code tính, còn AI chỉ giải thích?
2. Vì sao vị trí phải đổi từ gõ tự do sang danh sách cố định thì mới kiểm tra được "ca thiếu vị trí"?
3. Bảng `lich_ca` (lịch dự kiến) khác bảng `ca_lam` (chấm công thật) ở chỗ nào?

- ...

### Còn chưa hiểu
- ...

## 30/11/2026 (bước 3: xếp ca + kiểm tra lịch)
### Đã làm
- `backend/db.py`: thêm bảng `ca_mau`, `lich_ca`, `cai_dat` (ngưỡng mặc định 8 giờ/tuần, 8 giờ/ngày, 10 phút); `nhan_vien.vi_tri` chỉ nhận `pha_che` / `phuc_vu` / `thu_ngan`.
- `backend/lich.py` (mới): hàm `kiem_tra_lich()` chạy 5 mục kiểm tra (lệch giờ cùng vị trí, trùng/quá giờ, thiếu vị trí, so với chấm công, tổng lương ước tính) và `kiem_tra_tuan()` đọc dữ liệu tuần từ DB.
- `backend/test_lich.py` (mới): 9 bài kiểm tra bằng `assert`. Chạy: `.venv\Scripts\python test_lich.py`.
- `backend/main.py`: API ca mẫu (xem/thêm/sửa/xóa, chặn xóa ca đã có trong lịch), ngưỡng, lịch tuần (xem/thêm/bỏ người), kiểm tra lịch; xóa nhân viên thì xóa luôn lịch của họ.
- `backend/seed.py`: 3 ca mẫu, lịch xoay vòng 30 ngày + tuần này, chấm công sinh từ lịch (có trễ, về sớm, vắng, thiếu Ra ca); seed tự kiểm tra đủ dữ liệu cho cả 5 mục. Đã xóa `cafe.db` và chạy lại seed (mất nhân viên tự thêm, theo đúng lựa chọn).
- Frontend: trang **Xếp ca** (`XepCa.jsx`, lưới ca × 7 ngày, chuyển tuần, nút Kiểm tra lịch, card kết quả); Cài đặt thêm card **Ca mẫu** và **Ngưỡng kiểm tra** (`CaiDatLich.jsx`); Nhân sự đổi ô Vị trí thành danh sách chọn (`viTri.js`); sidebar thêm mục Xếp ca.
- Lỗi đã sửa:
  - Seed ban đầu chỉ sinh chấm công cho ngày trước hôm nay, nên ca đã kết thúc trong hôm nay bị báo "vắng". Đã sửa sang sinh theo ca đã kết thúc.
  - Card đứng sau (có `backdrop-filter`) vẽ đè lên hộp thoại. Đã thêm `z-index` cho lớp phủ.
- Chạy thử trên trình duyệt: xếp/bỏ người, kiểm tra lịch, sửa ca mẫu, sửa nhân viên. Tổng lương ước tính khớp tính tay (Huy 42 giờ × 26.000 = 1.092.000đ).

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao tách `kiem_tra_lich()` (không đọc DB) khỏi `kiem_tra_tuan()` (đọc DB) thì viết test dễ hơn?
2. Ràng buộc `UNIQUE (ngay, ca_mau_id, nhan_vien_id)` trong bảng `lich_ca` chặn được điều gì?
3. Vì sao chỉ so lịch với chấm công cho những ca đã kết thúc?

- ...

### Còn chưa hiểu
- ...

## 30/11/2026 (giờ công tháng + biểu đồ giờ làm tuần)
### Đã làm
- `backend/lich.py`: tách hàm `cham_cong_khop()` dùng chung; thêm `tinh_gio_cong()` (giờ đã làm, thiếu Ra ca, thiếu Vào ca, giờ theo lịch) và `gio_cong_khoang()` đọc từ DB.
- `backend/test_lich.py`: thêm 3 bài (thiếu Ra/Vào ca khớp với mục "vắng", tính theo phút lẻ, bỏ ca đã hủy khi đọc DB). Tổng 12 bài đạt.
- `backend/main.py`: `GET /api/nhan-vien` trả thêm giờ công tháng này + số ca thiếu; API mới `GET /api/lich-ca/gio-cong`.
- Frontend: cột "Giờ công tháng này" ở Nhân sự (ghi chú đỏ khi thiếu ca); card "Giờ làm trong tuần" ở Xếp ca (thanh đậm = đã làm, nhạt = theo lịch, tự cập nhật khi đổi lịch hoặc đổi tuần).
- `SPEC.md`: ghi 2 chức năng mới.
- Chạy thử trên trình duyệt: số giờ hiện đúng; thêm Việt vào một ca đã qua thì biểu đồ đổi ngay thành 0/4 giờ, 1 thiếu Vào ca; đã bỏ ra lại.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao ca thiếu Ra ca không được cộng giờ vào giờ công?
2. Vì sao "thiếu Vào ca" và "vắng" phải dùng chung một hàm so khớp?
3. Biểu đồ ngang vẽ bằng CSS: chiều dài mỗi thanh được tính thế nào?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (biểu đồ giờ làm theo tháng)
### Đã làm
- `backend/main.py`: API `GET /api/lich-ca/gio-cong` đổi từ tham số tuần (`tu`) sang tháng (`thang=YYYY-MM`), tính từ ngày 1 đến cuối tháng; tháng sai dạng thì báo lỗi.
- `XepCa.jsx`: card đổi thành "Giờ làm trong tháng", có nút tháng trước / tháng này / tháng sau (mặc định tháng hiện tại); phần nhạt là giờ theo lịch cả tháng.
- `SPEC.md`: sửa dòng mô tả card.
- Dọn dữ liệu thử còn sót từ lần trước: một mục lịch Việt ca Tối 30/11 chưa xóa được khi bấm ×, đã xóa thẳng trong DB; lịch về đúng 223 mục của seed.
- Chạy thử trên trình duyệt: tháng 12 hiện 0 giờ đã làm (tháng mới bắt đầu), chuyển sang tháng 11 hiện đủ số liệu.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao card tháng có ô chọn tháng riêng, không đi theo tuần đang xem ở lịch?
2. `calendar.monthrange()` dùng để làm gì khi tính ngày cuối tháng?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (sửa nút Kiểm tra lịch "không hiện gì")
### Đã làm
- Nguyên nhân: nút vẫn gọi API và có kết quả, nhưng card kết quả nằm dưới đáy trang (sau card Giờ làm trong tháng) và trang không tự cuộn tới, nên bấm xong tưởng như không có gì xảy ra.
- `XepCa.jsx`: đưa card Kết quả kiểm tra lên ngay dưới lịch, card Giờ làm trong tháng xuống cuối; có kết quả mới thì trang tự cuộn tới card kết quả (`useRef` + `scrollIntoView`).
- Chạy thử trên trình duyệt: bấm Kiểm tra lịch thì trang cuộn xuống đúng card kết quả.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. `useRef` khác `useState` ở chỗ nào, và vì sao dùng nó để "chỉ" vào một thẻ trên trang?
2. Vì sao đặt `scrollIntoView` trong `useEffect` với `[kq]` thì mỗi lần có kết quả mới mới cuộn?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (lọc giờ công theo tháng + chống trắng trang Nhân sự)
### Đã làm
- `backend/main.py`: `GET /api/nhan-vien` nhận thêm `thang=YYYY-MM` (bỏ trống = tháng hiện tại), tính giờ công cả tháng đó; tách hàm `_khoang_thang()` dùng chung với API biểu đồ tháng.
- `frontend/src/ChonThang.jsx` (mới): hàm xử lý tháng + bộ 3 nút tháng trước / tháng này / tháng sau, dùng chung cho Nhân sự và Xếp ca.
- `NhanVien.jsx`: thêm bộ chọn tháng, tiêu đề cột đổi theo tháng (vd "Giờ công 11/2026"); nếu thiếu số giờ thì hiện "—" thay vì báo lỗi làm trắng cả trang.
- `XepCa.jsx`: card biểu đồ dùng bộ chọn tháng chung.
- `SPEC.md`: sửa dòng mô tả cột giờ công.
- Chạy thử trên trình duyệt: tháng 12 hiện 0 giờ, chuyển tháng 11 hiện đủ số liệu; biểu đồ ở Xếp ca vẫn chuyển tháng đúng.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao gọi `.toLocaleString()` trên `undefined` làm trắng cả trang chứ không chỉ một ô?
2. `nv.gio_cong_thang != null ? ... : "—"` kiểm tra điều gì?
3. Lợi ích của việc gom bộ nút chọn tháng vào một component dùng chung là gì?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (ca qua đêm)
### Đã làm
- `backend/lich.py`: thêm `khoang_ca()` (ca có giờ kết thúc nhỏ hơn giờ bắt đầu thì kết thúc hôm sau) và `chia_theo_ngay()` (chia số giờ theo từng ngày thật). Giờ công tháng, quá giờ/ngày, lệch giờ tuần, lương ước tính đều tính theo giờ đã chia; trùng giờ so mốc thời gian thật nên bắt được ca đêm chồng ca sáng hôm sau; đọc thêm 1 ngày trước khoảng cần tính.
- `backend/main.py`, `db.py`: cho phép ca qua đêm, chỉ chặn giờ kết thúc trùng giờ bắt đầu. Đã xóa `cafe.db` và chạy lại seed.
- `CaiDatLich.jsx`, `XepCa.jsx`: hiện "22:00–06:00 (hôm sau)"; dòng trùng giờ ghi thêm ngày của ca thứ hai nếu khác ngày.
- `test_lich.py`: thêm 6 test ca đêm (18 test đều đạt).
- `SPEC.md`: quy tắc ca qua đêm; bước 6 thêm phụ cấp làm đêm ≥30% (Điều 98 BLLĐ 2019).
- Chạy thử: tạo ca Khuya, xếp 30/11 → tháng 11 +2 giờ, tháng 12 +6 giờ; Kiểm tra lịch báo Lan 01/12 làm 12 giờ. Đã xóa dữ liệu thử.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao ca 22:00–06:00 không thể tính giờ chỉ bằng "giờ kết thúc trừ giờ bắt đầu"?
2. Vì sao khi tính giờ công tháng 12 phải đọc cả lịch ngày 30/11?
3. Vì sao "vắng" xét theo ngày bắt đầu ca, còn "số giờ" lại chia theo từng ngày?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (hồ sơ nhân sự + file hồ sơ)
### Đã làm
- `backend/db.py`: bảng `nhan_vien` thêm 4 cột hồ sơ (CCCD, địa chỉ, ngân hàng, số TK); bảng mới `ho_so_file`. Đã xóa `cafe.db` và chạy lại seed (3 người đủ hồ sơ, 4 người thiếu).
- `backend/ho_so.py` (mới): xét trường còn thiếu, kiểm tra CCCD 12 số / số TK chỉ chữ số, kiểm tra file (đuôi + vài byte đầu file + tối đa 10MB), đặt tên file theo mã nhân viên + tên không dấu.
- `backend/main.py`: danh sách nhân viên bỏ giờ công tháng, thêm `truong_thieu`; API hồ sơ chi tiết `GET /api/nhan-vien/{id}`; tải file lên, xem file (phải đăng nhập), xóa file; xóa hẳn nhân viên thì xóa luôn file.
- Thư viện mới `python-multipart` (để FastAPI nhận file upload), đã thêm vào `requirements.txt`. `backend/uploads/` thêm vào `.gitignore`.
- `NhanVien.jsx`: cột Hồ sơ với tag Hoàn thành / Chưa hoàn thành; bấm dòng mở popup hồ sơ; form thêm/sửa có 4 ô mới; "Cho nghỉ" gửi kèm hồ sơ để không bị xóa trắng; chỉ thêm dòng lịch sử đơn giá khi giá thật sự đổi.
- `test_ho_so.py` (mới): 4 test. Toàn bộ 26 test đều đạt.
- Chạy thử: tải PNG, PDF được; file .exe và file PDF đổi đuôi .jpg bị chặn; CCCD 3 số bị chặn; điền đủ hồ sơ thì tag đổi sang Hoàn thành; xóa nhân viên thì file trong `uploads/` cũng mất.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao chỉ kiểm tra đuôi file (.jpg) là chưa đủ, phải xem thêm vài byte đầu file?
2. Vì sao upload file dùng `FormData` mà không gửi JSON như các API khác?
3. Vì sao file CCCD không để trong thư mục `public` của frontend mà phải đi qua API có kiểm tra đăng nhập?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (bước 6: bảng lương + xuất Excel, làm trước bước 4–5)
### Đã làm
- `backend/luong.py` (mới): tính bảng lương tháng (giờ công chia theo ngày, tiền theo đơn giá từng ngày, phụ cấp đêm cho phần giờ 22h–6h, đếm thiếu Ra ca, số lần trễ) và tạo file `.xlsx` bằng `openpyxl` (thư viện mới, đã thêm vào `requirements.txt`).
- `backend/lich.py`: tách `doi_chieu_cham_cong()` dùng chung cho Kiểm tra lịch và đếm số lần trễ cả tháng (`dem_di_tre()`); `doc_nguong()` chỉ trả 3 ngưỡng.
- `backend/db.py`: cài đặt `phu_cap_dem` (mặc định 30) và bảng `xac_nhan_phu_cap_dem` ghi lại lần đặt dưới 30%.
- `backend/main.py`: API `/api/bang-luong`, `/api/bang-luong/excel`, `/api/cai-dat/phu-cap-dem`.
- `frontend/src/pages/BangLuong.jsx` (mới): popup bảng lương + nút Xuất Excel; card Phụ cấp làm đêm có khuyến cáo pháp lý và ô tick xác nhận khi dưới 30%.
- `XepCa.jsx`: nút "Bảng lương" ở card Giờ làm trong tháng. `CaiDat.jsx`: thêm card Phụ cấp làm đêm.
- Test: `test_luong.py` 8 test (gồm 2 nhân viên khớp tính tay, thiếu Ra ca, ca đã hủy, ca đêm +30%, ca đêm cuối tháng, đổi giá giữa tháng, file Excel đọc lại được); thêm 1 test đếm trễ ở `test_lich.py`. Toàn bộ 35 test đều đạt.
- Chạy thử: tính tay lương tháng 11 của Lan từ DB ra 4.037.833đ, khớp bảng lương; đặt phụ cấp 20% thì nút Lưu bị khóa tới khi tick, đã ghi người xác nhận; đã trả lại 30%.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao ca 20:00–07:00 chỉ có 8 giờ được tính phụ cấp đêm chứ không phải cả 11 giờ?
2. Vì sao CCCD và số tài khoản trong file Excel phải để dạng chữ chứ không để dạng số?
3. Vì sao tiền được tính theo đơn giá của từng ngày thay vì lấy đơn giá cuối tháng nhân tổng giờ?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (không tính giờ đến sớm, chấm công ngoài lịch không tính công)
### Đã làm
- `backend/lich.py`: thêm `bat_dau_ca_khop()` (ghép một lần chấm công với ca đã xếp) và `phan_loai_cham_cong()` (tính công / thiếu Ra ca / ngoài lịch). Giờ tính công bắt đầu từ giờ bắt đầu ca nếu đến sớm; ra trễ vẫn tính. `tinh_gio_cong()` thêm số `ngoai_lich`.
- `backend/luong.py`: bảng lương dùng chung cách tính trên; thêm cột "Ngoài lịch" (popup và Excel). Giờ đêm trước 6:00 do đến sớm không còn được phụ cấp.
- Giao diện: ghi chú "N ca ngoài lịch" ở biểu đồ Xếp ca; cột Ngoài lịch trong popup bảng lương.
- `SPEC.md`: quy tắc tính lương mới; bước 4 thêm quy tắc chỉ được Vào ca khi có ca và đã tới giờ (cho sớm tối đa 15 phút, chỉnh trong Cài đặt), chưa làm code vì bước 4 chưa bắt đầu.
- Test: thêm test đến sớm / vào trễ / ra trễ / ngoài lịch / ca đêm vào 21:50; sửa test cũ cho có lịch ca. Toàn bộ 38 test đều đạt.
- Chạy thử: tính tay lương tháng 11 của Lan (cắt đến sớm) ra 160,18 giờ, 0 giờ đêm, 4.004.583đ, khớp bảng lương.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao phải "ghép" mỗi lần chấm công với một ca trong lịch thì mới cắt được giờ đến sớm?
2. Vì sao Minh, Trang, Yến vẫn còn một chút giờ đêm còn Lan thì về 0?
3. Nếu chủ quán quên xếp lịch mà nhân viên vẫn đi làm (trước khi có bước 4 chặn), bảng lương sẽ hiện ra sao?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (bước 4: chấm công bằng PIN ở quầy)
### Đã làm
- `backend/quay.py` (mới): xác thực PIN (PIN là mã định danh), đếm sai liên tiếp và khóa cả màn hình quầy 5 phút (lưu trong bảng `cai_dat`), kiểm tra được Vào ca hay không (có ca hôm nay, đã tới giờ trừ số phút cho phép sớm), tìm ca đang mở (quá hạn N giờ thì coi là quên Ra ca).
- `backend/main.py`: API công khai `/api/quay/pin`, `/api/quay/vao-ca`, `/api/quay/ra-ca` (ra sớm phải xác nhận); API chủ quán xem / mở khóa màn hình quầy; ngưỡng thêm `phut_vao_som` (15) và `gio_qua_han_ra_ca` (4).
- `backend/db.py`: thêm giá trị mặc định cho các khóa mới trong `cai_dat`.
- `frontend/src/pages/Quay.jsx` (mới): trang `/quay` riêng, bàn phím số, đếm ngược khi bị khóa, nút Vào/Ra ca, giờ công + tiền tạm tính + lịch tuần, tự thoát sau 30 giây.
- Cài đặt: card "Ngưỡng lịch & chấm công" thêm 2 ô; card mới "Màn hình quầy" (xem trạng thái, mở khóa). `vite.config.js` bật `host: true` để điện thoại cùng WiFi mở được.
- `SPEC.md`: cập nhật khóa 5 phút cả màn hình, trang `/quay` riêng, nhân viên xem tiền tạm tính, ra sớm hỏi lại, quên Ra ca, 2 ngưỡng mới.
- Test: `test_quay.py` 8 test (khóa sau 5 lần sai, PIN đúng reset bộ đếm, cửa sổ vào ca, ca quá hạn...). Chạy thử trên trình duyệt: sai PIN, vào ca, ra ca sớm, bị khóa, mở khóa đều đúng.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao bộ đếm sai PIN phải lưu trong database chứ không lưu trong bộ nhớ của server?
2. Vì sao giờ Vào/Ra ca lấy theo đồng hồ máy chủ, không lấy giờ của điện thoại gửi lên?
3. Mã lỗi 409 và 429 khác nhau thế nào, và trang quầy dùng mỗi mã để làm gì?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (bước 4: máy quầy, chặn đoán mật khẩu, cảnh báo)
### Đã làm
- `backend/quay.py`: máy quầy — kích hoạt (tạo thẻ ngẫu nhiên, DB chỉ lưu hash sha256), kiểm tra thẻ (dùng là gia hạn 400 ngày), báo máy sắp hết hạn (mỗi máy 1 lần).
- `backend/bao_mat.py` (mới): sai mật khẩu chủ quán 5 lần liên tiếp thì khóa tài khoản 15 phút, tạo cảnh báo xâm nhập; "email" hiện chỉ ghi ra log server.
- `backend/db.py`: bảng `may_quay`; `tai_khoan` thêm `sai_lien_tiep`, `khoa_den`; `thong_bao` thêm `loai`; `cai_dat` thêm `ngay_bao_het_han_may` (30), `email_canh_bao`. `init_db()` tự thêm cột mới vào database đang có (ALTER TABLE).
- `backend/main.py`: `/api/dang-nhap` dùng khóa 15 phút; 3 API chấm công chỉ cho máy đã kích hoạt (403); API kích hoạt / trạng thái máy, danh sách + thu hồi máy, cảnh báo + đã xem, email cảnh báo.
- Giao diện: form kích hoạt ở `/quay`; Cài đặt thêm card "Máy quầy", "Email cảnh báo", ô "Báo trước bao nhiêu ngày"; trang quản lý có thanh đỏ (xâm nhập) / vàng (máy sắp hết hạn) tự kiểm tra mỗi 1 phút.
- Test: `test_bao_mat.py` (6), `test_may_quay.py` (5); toàn bộ 57 test đạt. Chạy thử trên trình duyệt: kích hoạt sai/đúng, nhập PIN, máy lạ bị chặn, khóa tài khoản + thanh đỏ, thanh vàng, đã xem, thu hồi.
- `SPEC.md`: cập nhật quy tắc máy quầy, khóa đăng nhập, bảng dữ liệu, "Xong khi" bước 4.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao thẻ máy quầy lưu trong cookie `httponly` mà không lưu trong localStorage?
2. Vì sao khóa đăng nhập không làm máy đang đăng nhập bị văng ra?
3. Vì sao "tên đăng nhập không tồn tại" và "sai mật khẩu" phải báo cùng một câu?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (bước 4: xin off)
### Đã làm
- `backend/off.py` (mới): luật xin off — báo trước 3 ngày, tối đa 2 ngày/tháng (theo tháng của ngày off), 1 đơn còn hiệu lực mỗi ngày; tự hủy đơn chờ duyệt; duyệt thì gỡ ca ngày đó khỏi lịch; từ chối bắt buộc lý do.
- `backend/db.py`: bảng `don_off`; `cai_dat` thêm `so_ngay_off_thang` (2), `ngay_bao_truoc_off` (3).
- `backend/main.py`: API quầy gửi / hủy đơn (cần máy đã kích hoạt + PIN), API chủ quán xem / duyệt / từ chối; nhập PIN trả thêm danh sách đơn; chặn xếp ca vào ngày đã duyệt off; thanh xanh khi có đơn mới; xóa nhân viên thì xóa cả đơn off.
- Giao diện: màn hình quầy có mục Xin off (lịch tháng + lý do + danh sách đơn); trang Xếp ca thêm card "Xin off"; Cài đặt thêm 2 ô ngưỡng; thanh xanh ở trang quản lý.
- Test: `test_off.py` (6); toàn bộ 63 test đạt. Chạy thử trên trình duyệt: gửi đơn, các luật chặn, thanh xanh, duyệt (ca tự gỡ), từ chối kèm lý do, chặn xếp lại ca.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao lịch trên màn hình quầy đã làm mờ ngày không được chọn mà backend vẫn phải kiểm tra lại luật?
2. Vì sao đơn bị từ chối chỉ đổi trạng thái chứ không xóa khỏi database?
3. Khi duyệt đơn, vì sao phải ghi lại tên ca đã gỡ vào đơn?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (bước 4: hủy đơn off đã duyệt, đổi ca)
### Đã làm
- `backend/off.py`: nhân viên hủy được đơn đã duyệt trước ngày off; ca đã gỡ còn thiếu người cùng vị trí thì tự xếp lại, đủ rồi thì báo "ca đã có người thay"; báo chủ quán thanh xanh + email. Đơn lưu thêm `ca_da_go_id` (mã ca đã gỡ).
- `backend/doi_ca.py` (mới): đổi ca kiểu hoán đổi — A gửi đề nghị, B nhập PIN đồng ý / từ chối, A tự hủy được; luật cùng vị trí, từ ngày mai, không trùng giờ, không nhận ca ngày đã off; lịch đổi trước khi B trả lời thì đề nghị hết hiệu lực; đổi xong báo chủ quán.
- `backend/db.py`: bảng `doi_ca`, cột `don_off.ca_da_go_id`. `backend/main.py`: API quầy đổi ca (lựa chọn, gửi, trả lời, hủy), nhập PIN trả thêm danh sách đề nghị.
- `frontend/src/pages/Quay.jsx`: nút Hủy cho đơn đã duyệt; mục Đổi ca (danh sách đề nghị, Đồng ý / Từ chối / Hủy, form chọn 2 ca).
- Test: `test_off.py` (9), `test_doi_ca.py` (6); toàn bộ 72 test đạt. Chạy thử trên trình duyệt: hủy đơn đã duyệt (ca được xếp lại), gửi đề nghị đổi ca, người kia nhập PIN đồng ý, lịch đổi, có thanh xanh + email log.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao luật đổi ca phải kiểm tra lại lúc B bấm Đồng ý, dù lúc A gửi đã kiểm tra rồi?
2. Đổi ca bằng cách sửa `nhan_vien_id` của 2 dòng lịch có lợi gì so với xóa rồi thêm dòng mới?
3. Vì sao đề nghị hết hiệu lực vẫn được lưu lại chứ không xóa?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (bước 4: giao diện điện thoại)
### Đã làm
- `frontend/index.html`: thêm thẻ `<meta name="viewport">` — trước đó iPhone hiển thị trang như màn hình máy tính 980px rồi thu nhỏ, chữ và khung bé xíu.
- `frontend/src/index.css`:
  - Màn hình quầy: dòng đơn off / đổi ca giữ trạng thái + nút cùng một cột không chồng chữ, các nút cách nhau, ô nhập chữ 16px (iPhone không tự phóng to khi chạm), khổ ≤ 480px thì bớt lề.
  - Trang quản lý khổ ≤ 700px: sidebar thành thanh menu ngang trên đầu, card co theo màn hình, bảng rộng cuộn ngang bên trong.
- Kiểm tra ở khổ 375px: không phần tử nào tràn ngang ở `/quay`, `/nhan-vien`, `/xep-ca`, `/cai-dat`; khổ máy tính giữ nguyên như cũ.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Thẻ `meta viewport` làm gì, và vì sao thiếu nó thì trang trên điện thoại bị thu nhỏ?
2. `@media (max-width: 700px)` hoạt động thế nào, vì sao khổ máy tính không bị ảnh hưởng?
3. Vì sao iPhone tự phóng to khi chạm vào ô nhập có chữ nhỏ hơn 16px?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (bước 5: sửa công + lịch sử sửa)
### Đã làm
- `backend/sua_cong.py` (mới): sửa giờ vào/ra, thêm ca tay (nguồn `sua_tay`), hủy ca; luật: bắt buộc lý do, chỉ nhân viên đang làm, ca đã hủy không sửa, giờ ra sau giờ vào, ≤ 24 giờ, không ở tương lai, không trùng giờ ca khác; mỗi lần ghi `lich_su_sua` (giờ cũ, giờ mới, người sửa, lúc nào, lý do). Danh sách ca thiếu Ra ca (đánh dấu "Đang trong ca") và chấm công theo tháng, kèm ca theo lịch khớp (giống cách so của bảng lương).
- `backend/main.py`: API chủ quán `/api/sua-cong` (thiếu Ra ca, tháng, sửa, thêm, hủy, lịch sử).
- Giao diện: trang `frontend/src/pages/SuaCong.jsx` + mục "Sửa công" trên menu; popup sửa / thêm / hủy và popup lịch sử.
- Test: `test_sua_cong.py` (7); toàn bộ 73 test đạt. Chạy thử trên trình duyệt: thêm ca tay (trùng giờ bị chặn), sửa giờ ra (bỏ trống lý do bị chặn), hủy ca, xem lịch sử 3 dòng; khổ điện thoại không tràn.
- Lỗi gặp khi thử: ca 19:00–22:30 bị gắn nhầm tên ca "Sáng" chỉ vì cùng ngày → sửa thành phải chạm giờ ca trong lịch mới tính là khớp, thêm test.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao ca làm chỉ "hủy" (đổi trạng thái) chứ không xóa hẳn khỏi database?
2. Vì sao lịch sử sửa lưu giờ cũ / giờ mới dạng chữ thay vì chỉ lưu mã ca?
3. Ô nhập `datetime-local` gửi lên dạng gì, và vì sao backend phải gắn múi giờ Việt Nam vào?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (bước 5: lọc tháng ca thiếu check in-out)
### Đã làm
- `frontend/src/pages/SuaCong.jsx`: card "Ca thiếu Ra ca" đổi tên thành "Ca thiếu check in-out"; thêm ô chọn tháng (mặc định "Tất cả tháng", mỗi tháng ghi số ca thiếu; tháng đã sửa hết thì tự về "Tất cả tháng").
- `SPEC.md`: cập nhật mô tả card.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao danh sách tháng trong ô lọc lấy từ dữ liệu đã tải về, không cần gọi thêm API?
2. `new Set(...)` dùng để làm gì trong đoạn tạo danh sách tháng?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (bước 5: gộp trang Sửa công còn 1 card)
### Đã làm
- `frontend/src/pages/SuaCong.jsx`: bỏ card "Chấm công tháng"; nút "+ Thêm ca tay" chuyển lên card "Ca thiếu check in-out"; sau khi thêm / sửa / hủy hiện một dòng xanh báo kết quả (ca thêm tay đã đủ giờ ra nên không nằm trong bảng thiếu).
- `SPEC.md`: cập nhật mô tả trang Sửa công.
- Thử trên trình duyệt: thêm ca tay hiện dòng báo, trang chỉ còn 1 card; đã xóa ca thử.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao cần dòng báo "Đã lưu ca..." sau khi thêm ca tay?
2. Component cha (`SuaCong`) truyền `thongBao` xuống component con (`ThieuRaCa`) qua props như thế nào?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (bước 5: thêm lại card Lịch sử ca)
### Đã làm
- `frontend/src/pages/SuaCong.jsx`: thêm card "Lịch sử ca tháng MM/YYYY" dưới card "Ca thiếu check in-out"; lọc theo tháng bằng `NutChonThang` (mặc định tháng này); hiện mọi ca trong tháng, ca đã hủy gạch mờ; mỗi ca có Sửa / Hủy / Lịch sử. Dùng lại API `/api/sua-cong/thang` có sẵn, không đổi backend.
- `SPEC.md`: thêm mô tả card Lịch sử ca.
- Thử trên trình duyệt: tháng 12 hiện ca đang làm của Lan, bấm "Tháng trước" hiện 168 ca tháng 11; khung 375px không tràn ngang.
- Chưa commit.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao card Lịch sử ca gọi API lại mỗi khi đổi tháng, còn card Ca thiếu check in-out thì lọc ngay trên dữ liệu đã tải?
2. `lanTai` nằm trong danh sách phụ thuộc của `useEffect` để làm gì khi vừa sửa một ca?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (bước 5: Lịch sử ca lọc theo ngày)
### Đã làm
- `frontend/src/pages/SuaCong.jsx`: card Lịch sử ca thêm ô chọn ngày (lịch của trình duyệt, chỉ chọn được ngày trong tháng đang xem) và nút "Tất cả (số ca)" để xem cả tháng; mặc định Tất cả; đổi tháng thì về Tất cả; tiêu đề đổi theo "ngày dd/mm/yyyy" hoặc "tháng mm/yyyy". Lọc ngay trên dữ liệu tháng đã tải, không đổi backend.
- `SPEC.md`: cập nhật mô tả card Lịch sử ca.
- Thử trên trình duyệt: tháng 11 có 168 ca, chọn 02/11 còn 6 ca đúng ngày; bấm Tất cả về 168; đổi tháng thì ô ngày tự xóa; khung 375px không tràn ngang.
- Chưa commit.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Thuộc tính `min` / `max` của `<input type="date">` giúp gì cho người dùng?
2. Vì sao lọc theo ngày không cần gọi lại API, còn đổi tháng thì có?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (bước 5: căn lại bố cục card Lịch sử ca)
### Đã làm
- `frontend/src/pages/SuaCong.jsx`: gộp nút tháng, ô chọn ngày và nút "Tất cả" thành một hàng lọc dưới tiêu đề; đổi thứ tự cột thành Giờ ra → Nguồn → Số giờ để cột số không dính sát cột chữ.
- `frontend/src/index.css`: thêm `.hang-loc` (flex, tự xuống dòng) và `.o-ngay` (chữ "Ngày" nằm cạnh ô, ô cao bằng nút).
- `SPEC.md`: cập nhật mô tả card.
- Thử trên trình duyệt: máy tính 5 phần tử cùng một hàng, cùng chiều cao; khổ 375px xuống dòng canh trái, trang không tràn ngang.
- Chưa commit.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao nút "Tất cả" trước đây thấp hơn ô ngày (gợi ý: `margin-bottom` của `.o-nhap`)?
2. `flex-wrap: wrap` và `gap` giúp hàng lọc hiển thị trên điện thoại như thế nào?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (bước 4: đổi tên card Xin off)
### Đã làm
- `frontend/src/pages/XepCa.jsx`: tiêu đề card "Xin off" trong trang Xếp ca đổi thành "Đơn xin nghỉ" (vẫn kèm số đơn chờ duyệt).
- `SPEC.md`: đổi tên card tương ứng.
- Chưa commit.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Đoạn `{soCho > 0 && ...}` trong tiêu đề hoạt động thế nào khi không có đơn chờ duyệt?
2. Vì sao đổi tiêu đề card không cần sửa gì ở backend?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (commit bước 4–5)
### Đã làm
- Commit `e623fe7` "Bước 4–5: màn hình quầy, xin nghỉ, đổi ca, sửa công": gồm toàn bộ các mục nhật ký bước 4 và bước 5 ở trên (26 file). Chạy lại đủ 10 file test (79 bài) trước khi commit, đều đạt. Chưa push.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao trước khi commit cần xem `git status` và kiểm tra không có `.env`, `*.db`, `uploads/`?
2. Cảnh báo "LF will be replaced by CRLF" nghĩa là gì?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (giao diện: sidebar kính mờ)
### Đã làm
- `frontend/src/index.css`: sidebar đổi từ navy đặc sang kính navy mờ: nền `rgba(58, 80, 107, 0.72)` (đục ~72%) + `backdrop-filter: blur(14px)` làm mờ nền phía sau, viền phải trắng mờ; thêm `-webkit-backdrop-filter` cho Safari trên iPhone.
- Thử 55% trước thì chữ menu xám nhạt khó đọc, nên tăng lên 72% và đổi chữ menu sang màu sáng hơn; hover trong menu đổi thành trắng mờ.
- Thử trên trình duyệt: máy tính và khổ 375px (thanh menu dính trên cùng, nội dung cuộn bên dưới) đều đọc rõ, không tràn ngang.
- Chưa commit.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Số cuối trong `rgba(…, 0.72)` điều khiển gì, và vì sao càng trong thì chữ càng khó đọc?
2. `backdrop-filter: blur()` khác `filter: blur()` ở chỗ nào?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (bước 5: Sửa công thành popup trong card Giờ làm)
### Đã làm
- `frontend/src/pages/SuaCong.jsx`: trang Sửa công đổi thành popup `HopThoaiSuaCong` (2 phần "Ca thiếu check in-out" và "Lịch sử ca"); Lịch sử ca mở lên theo tháng card Giờ làm đang xem; bấm nền tối chỉ đóng đúng popup đó (hộp Sửa / Hủy con không làm đóng popup lớn).
- `frontend/src/pages/XepCa.jsx`: card "Giờ làm trong tháng" thêm nút "Sửa công (số ca thiếu)" cạnh Bảng lương; sau mỗi lần sửa / thêm / hủy biểu đồ và con số trên nút tự tải lại.
- `frontend/src/App.jsx`, `Layout.jsx`: bỏ đường dẫn `/sua-cong` và mục "Sửa công" trên menu (vào link cũ thì tự về trang Nhân sự).
- `frontend/src/index.css`: `.phan-sua-cong` ngăn 2 phần bằng đường kẻ.
- `SPEC.md`: cập nhật mô tả Sửa công và sơ đồ trang.
- Thử trên trình duyệt: menu còn Nhân sự / Xếp ca / Cài đặt; nút hiện "Sửa công (4)"; card ở tháng 11 mở popup ra Lịch sử ca tháng 11 (168 ca); thêm ca tay thử thì biểu đồ tải lại, đã xóa ca thử; khổ 375px không tràn ngang.
- Chưa commit.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao điều kiện `e.target === e.currentTarget` giúp bấm nền hộp con không đóng luôn popup lớn?
2. Hàm `onDoi` truyền từ card Giờ làm xuống popup để làm gì?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (giao diện: nút Sửa công cùng màu Bảng lương)
### Đã làm
- `frontend/src/pages/XepCa.jsx`: nút "Sửa công" đổi sang kiểu `nut nut-chinh` (xanh ngọc) giống nút Bảng lương.
- Thêm nút làm tiêu đề "Giờ làm trong tháng" bị ép xuống 4 dòng khi màn hình hẹp: cho hàng nút tự xuống dòng (`flexWrap: "wrap"`), tiêu đề giữ 1 dòng trên máy tính, 2 dòng ở khổ 375px, không tràn ngang.
- Chưa commit.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Một nút có 2 class `nut nut-chinh` thì CSS của class nào được áp dụng?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (giao diện: Cài đặt gom 3 tab)
### Đã làm
- `frontend/src/pages/CaiDat.jsx`: 8 card gom thành 3 tab, mỗi lần hiện 1 nhóm trong 1 card: Ca làm & lương (Ca mẫu, Ngưỡng, Phụ cấp đêm) · Màn hình quầy (Máy quầy, Khóa màn hình quầy, Cấp PIN mới) · Tài khoản & bảo mật (Đổi mật khẩu, Email cảnh báo). Không sửa code từng mục.
- `frontend/src/index.css`: `.hang-tab`, `.nhom-cai-dat` (card nhóm không dùng `backdrop-filter` để popup bên trong vẫn phủ đúng màn hình), card con thành phần phẳng ngăn bằng đường kẻ; nội dung giữ tối đa 640px.
- `SPEC.md`: thêm mô tả trang Cài đặt 3 tab.
- Thử trên trình duyệt: 3 tab ra đúng mục; popup "+ Thêm ca" phủ kín màn hình; khổ 375px tab xuống 2 hàng, không tràn ngang.
- Chưa commit.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao `backdrop-filter` ở thẻ cha làm popup `position: fixed` bên trong bị lệch?
2. Mảng `NHOM` giúp thêm hoặc đổi thứ tự tab dễ hơn thế nào?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (bước 7: chuẩn bị — đặt tên trợ lý Moki)
### Đã làm
- `SPEC.md`, `AGENTS.md`: bỏ mọi chỗ nhắc Cloudy / butler; trợ lý AI tên **Moki**, lõi AI viết mới trong project này.
- `SPEC.md` (mục AI Dashboard): ghi các lựa chọn đã chốt: xưng "em" – "anh/chị", chữ hiện dần, mục Dashboard AI ở đầu menu, lịch sử chat lưu database, F5 thì workspace tự gọi lại tool lấy số mới.
- Chưa viết code bước 7, chưa commit.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao chỉ gửi cho AI một số tin nhắn gần nhất thay vì toàn bộ lịch sử?
2. "Workspace là bản chụp" khác "workspace gọi lại tool" ở chỗ nào?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (bước 7: AI Dashboard — trợ lý Moki)
### Đã làm
- Backend mới:
  - `ket_noi_llm.py`: gọi Ollama `qwen3:8b`, nhận chữ chạy dần.
  - `cong_cu_ai.py`: 6 tool chỉ đọc (danh sách nhân viên, chấm công, tổng giờ công, ca chưa ra, bảng lương, kiểm tra lịch).
  - `tro_ly_ai.py`: lời dặn cho Moki, vòng lặp gọi tool (tối đa 3 vòng), chống bịa số bằng code.
- Backend sửa:
  - `main.py`: thêm 4 API `/api/ai/...` (lịch sử, xóa lịch sử, chat dạng stream, gọi lại workspace), đều cần đăng nhập.
  - `db.py`: thêm bảng `tin_nhan_ai`.
  - `ho_so.py`, `lich.py`: nhận 2 hàm chung chuyển từ `main.py` để tool dùng lại.
- Frontend:
  - `Dashboard.jsx` mới: chat bên trái, workspace bên phải với 5 component.
  - `App.jsx`, `Layout.jsx`: mục Dashboard AI ở đầu menu.
  - `index.css`: style cho Dashboard.
- `test_tro_ly_ai.py`: 13 test dùng model giả, không cần Ollama.
- Chạy thật với qwen3:8b: 8 câu hỏi × 3 lần, đúng 24/24.
- Thử trên trình duyệt: chữ chạy dần, bảng lương hiện ở workspace, F5 tự gọi lại tool, khổ 375px không tràn ngang.
- Chưa commit.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. "Tool calling" là gì? Vì sao Moki phải gọi tool chứ không tự nhớ số liệu?
2. Vì sao code phải "giữ lại" câu trả lời khi Moki chưa gọi tool, thay vì chỉ dặn trong lời dặn (prompt)?
3. Stream (NDJSON) khác trả về một lần ở chỗ nào, và vì sao làm chữ hiện dần được?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (bước 7: sửa Moki đếm sai đi trễ và nói "đã thêm" không có thật)
### Đã làm
- Lỗi 1: hỏi đi trễ theo tháng thì Moki dùng `kiem_tra_lich`, mà tool này chỉ xem được 1 tuần, nên ra sai số.
  - Thêm tool thứ 7 `di_tre(tu_ngay, den_ngay)` trong `cong_cu_ai.py`. Workspace hiện bằng ShiftTable, cột Trạng thái ghi "Trễ N phút".
  - `lich.py`: thêm `ds_di_tre`, `cham_cong_gan_nhat`, `di_tre_khoang`. `dem_di_tre` giờ đếm từ `ds_di_tre`.
- Lỗi 2: nhờ thêm nhân viên Tuấn thì Moki trả lời "Em đã thêm", nhưng thật ra không thêm gì (Moki chỉ có tool đọc).
  - Lời dặn: thêm luật "chỉ xem, không thêm/sửa/xóa được".
  - Code: câu trả lời có "em đã thêm / đã được sửa..." thì thay bằng câu báo chưa làm được. Chữ sai đã hiện dần thì gửi sự kiện `thay_chu` để giao diện thay cả câu.
- Lời dặn ghi rõ ngày đầu và ngày cuối của tháng này, tháng trước. Trước đó "tháng trước" bị hiểu thành tuần trước.
- `Dashboard.jsx`: xử lý sự kiện `thay_chu`.
- `SPEC.md`: thêm tool `di_tre` vào bảng tool (thành 7 tool) và thêm luật chặn nói "đã làm".
- `test_tro_ly_ai.py`: thêm 2 test (đi trễ theo khoảng ngày, chặn câu "đã thêm"). Tổng 94 test đều đạt.
- Chạy thật qwen3:8b: 15 câu hỏi × 3 lần, đúng 45/45. Tháng 11 có 6 nhân viên đi trễ, tổng 15 lần.
- Chưa commit.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao AI có thể nói "đã thêm" dù không có tool nào để thêm? Chặn bằng code khác chặn bằng lời dặn ở chỗ nào?
2. Vì sao ghi rõ "từ 2026-11-01 đến 2026-11-30" giúp model đúng hơn chỉ ghi "tháng trước là 2026-11"?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (bước 7: sửa Moki đếm sai ca quên Ra ca theo tháng)
### Đã làm
- Lỗi: hỏi "tháng 12 có ai quên bấm ra ca" thì Moki trả lời 4 người, đúng ra chỉ có Lan.
  - Tool `ca_chua_ra` không có tham số ngày, nên code bỏ qua khoảng ngày Moki gửi mà không báo gì.
  - Moki tưởng kết quả đã lọc theo tháng 12; workspace cũng ghi khoảng ngày Moki gửi.
- `cong_cu_ai.py`:
  - `ca_chua_ra` nhận thêm `tu_ngay`, `den_ngay` (tùy chọn), lọc theo ngày vào ca.
  - Mô tả tool dặn: câu hỏi không nêu thời gian thì không truyền ngày.
  - `chay_tool` báo cho Moki khi có tham số bị bỏ qua ("kết quả KHÔNG lọc theo ..."), và trả về các tham số thật sự đã dùng.
- `tro_ly_ai.py`, `main.py`: workspace lưu và trả về tham số thật sự đã dùng.
- `Dashboard.jsx`: dòng phụ của ShiftTable ghi đúng khoảng ngày đã lọc.
- `SPEC.md`:
  - Dòng `ca_chua_ra` thêm "từ ngày, đến ngày (tùy chọn)".
  - Luật chống bịa thêm ý về tham số bị bỏ qua.
- `test_tro_ly_ai.py`: thêm test lọc ca chưa Ra ca theo ngày, test báo tham số bị bỏ qua. Tổng 95 test đều đạt.
- Chạy thật qwen3:8b 3 lần:
  - Tháng 12 → Lan; tháng 11 → Trang, Minh, Yến; 1/11–3/11 → Trang, Minh; hỏi chung → 4 ca. Đều đúng.
  - Các câu cũ vẫn đúng.
- Chưa commit.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao "lặng lẽ bỏ qua tham số lạ" lại làm AI nói sai, dù code không lỗi?
2. Workspace nên hiện tham số model GỬI hay tham số code thật sự DÙNG? Vì sao?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (bước 7: Moki trả lời dạng báo cáo chi tiết)
### Đã làm
- Hùng muốn Moki trả lời chi tiết hơn: số dự kiến theo lịch, ai làm nhiều nhất, ai có ca mà chưa bấm Vào ca / Ra ca. Đã chốt:
  - áp dụng cho câu hỏi tổng hợp
  - 3 phần gạch đầu dòng
  - code tính sẵn số tổng
- `cong_cu_ai.py`: thêm phần `tom_tat` do code tính sẵn:
  - giờ công: top 3 đã làm, top 3 dự kiến, ai không bấm Vào ca, ai chưa bấm Ra ca, các con số tổng
  - lương: top 3 số tiền, tổng số lần trễ
  - lịch tuần: tổng lỗi, số lỗi từng loại, số lần theo người
  - đi trễ / ca chưa ra: số lần theo người
- `tro_ly_ai.py`:
  - Lời dặn mới: câu đơn giản trả lời 1–2 câu; câu tổng hợp trả lời theo 3 phần (kết luận → Số liệu chính → Cần chú ý).
  - Ghi rõ lương CÓ dữ liệu (có lần model gộp lương vào nhóm "chưa có dữ liệu").
  - Chặn thêm kiểu nói "em xin / em sẽ thêm...".
  - So số bỏ dấu chấm ngăn cách ("25.000" = "25000").
- `SPEC.md`: thêm mục "Cách trả lời".
- `test_tro_ly_ai.py`: thêm test tóm tắt tính sẵn và test so số có dấu chấm. Tổng 96 test đều đạt.
- Chạy thật qwen3:8b: 19 câu × 3 lần, đúng số liệu 57/57 (1 lần câu "Tuần trước Lan" không ghi tổng giờ nhưng liệt kê đủ 7 ca).
- Chưa commit.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao để code tính sẵn top 3 và tổng số, thay vì để AI tự cộng từ bảng?
2. Lời dặn dài hơn làm model 8B dễ hiểu sai luật khác (vd tưởng lương "chưa có dữ liệu"). Vì sao lại như vậy?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (bước 7: Moki trả lời câu hỏi hồ sơ nhân viên)
### Đã làm
- Hỏi thử Moki 12 câu về hồ sơ nhân viên × 3 lần. Lúc đầu đúng 27/33:
  - "bao nhiêu nhân viên phục vụ" → 7 (đúng là 4)
  - "ai làm thu ngân" → Việt (đúng là Nam)
  - Nguyên nhân: Moki phải tự lọc bảng 7 người và lọc sai.
- Hùng chọn: thêm lọc vị trí + tóm tắt tính sẵn; cho Moki biết hồ sơ còn thiếu mục nào (không cho xem SĐT, CCCD, địa chỉ, số tài khoản).
- `cong_cu_ai.py`: tool `danh_sach_nhan_vien`:
  - Nhận thêm `vi_tri` và `nhan_vien` (tùy chọn). Vị trí lạ thì lấy mọi vị trí và báo lại cho Moki, không báo lỗi.
  - Có `tom_tat` tính sẵn: số người theo vị trí, đơn giá cao/thấp nhất, người vào làm mới nhất, ai hồ sơ chưa đủ.
  - Dữ liệu gửi Moki chỉ có TÊN mục hồ sơ còn thiếu.
- `tro_ly_ai.py`: lời dặn thêm "SĐT, CCCD, địa chỉ, số tài khoản: em không được xem, chỉ sang trang Nhân viên".
- `Dashboard.jsx`: bảng nhân viên ở workspace thêm cột "Hồ sơ" (Đủ / Thiếu: ...).
- `SPEC.md`: sửa dòng tool `danh_sach_nhan_vien` và thêm luật về thông tin nhạy cảm.
- `test_tro_ly_ai.py`: thêm kiểm tra lọc vị trí, lọc tên, tóm tắt, không lộ CCCD. Tổng 96 test đều đạt.
- Chạy thật qwen3:8b:
  - Câu hồ sơ: 35/36 (1 lần Moki chỉ nói "xem bảng bên phải", không sai số).
  - Bộ câu cũ: 57/57.
- Lỗi gặp lúc sửa: thêm tham số `vi_tri` thì Moki điền bừa cả khi câu hỏi không nhắc vị trí. Tool báo lỗi khiến Moki bỏ cuộc ("quán có mấy nhân viên" cũng hỏng). Sửa: vị trí lạ thì bỏ qua và báo lại; thêm ô `nhan_vien` để hỏi một người.
- Chưa commit.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao thêm một tham số mới cho tool lại làm hỏng cả câu hỏi cũ ("quán có mấy nhân viên")?
2. Vì sao chỉ gửi cho AI tên mục hồ sơ còn thiếu, mà không gửi số CCCD hay số tài khoản?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (giao diện: sidebar kiểu ngăn kéo như Claude)
### Đã làm
- Hùng muốn sidebar đóng/mở giống app Claude, chọn kiểu ngăn kéo cho cả máy tính lẫn điện thoại.
- `frontend/src/pages/Layout.jsx`:
  - Bỏ kiểu thu gọn thành cột icon.
  - Đóng thì sidebar ẩn hẳn, chỉ còn nút tròn ☰ ở góc trái trên.
  - Máy tính: nhớ đóng/mở qua F5 (localStorage).
  - Điện thoại: luôn bắt đầu đóng; chọn trang, bấm ra nền tối hoặc nhấn Esc thì tự đóng.
- `frontend/src/index.css`:
  - Máy tính: sidebar co về 0px, nội dung giãn ra.
  - Điện thoại (≤700px): bỏ thanh menu ngang cũ, sidebar trượt từ trái ra đè lên nội dung, nền phía sau tối mờ.
  - Thêm style `.nut-mo-menu`, `.nen-ngan-keo`.
- Thử trên trình duyệt:
  - Khổ 1280px: đóng/mở đúng, F5 vẫn nhớ.
  - Khổ 375px: mở ngăn kéo, bấm nền, chọn trang, Esc đều đóng đúng; không tràn ngang.
  - Popup vẫn nằm trên nút ☰.
- Chưa thử trên điện thoại thật. Đã commit 73e1481.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. `window.matchMedia("(max-width: 700px)")` dùng để làm gì, khác gì `@media` trong CSS?
2. Vì sao trên điện thoại sidebar dùng `transform: translateX(-100%)` để ẩn, còn trên máy tính dùng `width: 0`?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (sửa lỗi thấy khi dùng trên điện thoại)
### Đã làm
- Hùng mở trang trên điện thoại qua WiFi (`http://192.168.1.229:5173`) và thấy 2 lỗi.
- Lỗi 1: hỏi "Nhân viên nào làm lâu nhất", Moki lúc thì chỉ nêu Huy và Lan, lúc lại tính cả Việt (vào 01/12).
  - Nguyên nhân: Moki đã có đủ ngày vào làm của 7 người nhưng phải tự so sánh, và model 8B so sánh kém.
  - `backend/cong_cu_ai.py`: phần `tom_tat` của `danh_sach_nhan_vien` thêm `lam_lau_nhat_vao_som_nhat` (ngày vào sớm nhất + mọi người cùng ngày đó), do code tính.
  - Lần đầu đặt tên `vao_lam_som_nhat` thì câu "ai làm lâu nhất" vẫn sai; đổi tên có chữ "lam_lau_nhat" thì 5/5 câu thử với qwen thật đều đúng.
  - `backend/test_tro_ly_ai.py`: thêm kiểm tra 2 người cùng ngày vào sớm nhất đều được nêu. Toàn bộ 96 test đạt.
  - `SPEC.md`: thêm câu hỏi mẫu "Ai làm lâu nhất?" vào dòng `danh_sach_nhan_vien`.
- Lỗi 2: nút ☰ nổi che chữ khi cuộn trang trên điện thoại.
  - `frontend/src/pages/Layout.jsx`: điện thoại có thanh trên cùng (nút ☰ + tên trang đang mở); máy tính giữ nút tròn như cũ.
  - `frontend/src/index.css`: style `.thanh-tren`, nội dung chừa 68px phía trên.
  - Thử khổ 375px: cuộn thì nội dung chạy dưới thanh, không bị che; ngăn kéo mở đè lên thanh. Khổ 1024px không có thanh.
- Chưa thử lại trên điện thoại thật. Đã commit 73e1481.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao chỉ đổi TÊN một mục dữ liệu (`vao_lam_som_nhat` → `lam_lau_nhat_vao_som_nhat`) mà Moki trả lời đúng hơn?
2. `position: fixed` khác `position: sticky` thế nào, và vì sao nội dung phải chừa `padding-top` khi có thanh fixed?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (Moki trả lời câu hỏi về file hồ sơ)
### Đã làm
- Hùng hỏi "Còn hồ sơ hợp đồng lao động và cccd công chứng thì sao", Moki trả lời bằng các mục chữ còn thiếu (Địa chỉ, Ngân hàng...), lạc câu hỏi.
  - Nguyên nhân: tool `danh_sach_nhan_vien` không đọc bảng file hồ sơ (`ho_so_file`), Moki không có dữ liệu về file.
  - Thực tế database: chưa nhân viên nào có file hồ sơ.
- `backend/ho_so.py`: `ds_nhan_vien` thêm `so_file` (số file theo loại cccd / hop_dong / khac). File không bắt buộc nên không tính vào hồ sơ còn thiếu.
- `backend/cong_cu_ai.py`:
  - Mỗi nhân viên có `file_ho_so` (chỉ số file từng loại, không có tên file).
  - Tóm tắt thêm nhóm `file_ho_so_pdf_anh`: tổng số file từng loại, ai chưa có file CCCD công chứng, ai chưa có hợp đồng lao động.
  - Lần đầu để 2 danh sách nằm rời trong tóm tắt thì Moki vẫn lẫn với mục chữ còn thiếu; gom thành một nhóm riêng thì đỡ hơn.
- `backend/tro_ly_ai.py`: lời dặn thêm: file hồ sơ khác với mục còn thiếu; hồ sơ có 3 loại file (JPG/PNG/PDF, tối đa 10MB); quy tắc riêng tư sửa thành "NỘI DUNG số CCCD..." vì chữ "CCCD" làm Moki từ chối luôn câu hỏi về file CCCD công chứng.
- `backend/test_tro_ly_ai.py`: thêm kiểm tra đếm file, danh sách chưa có file, không lộ tên file. Toàn bộ 96 test đạt.
- Thử qwen thật 8 câu × 3 lần (gọi thẳng hàm, không ghi vào hội thoại): các câu về file đều đúng ý; còn lỗi nhỏ: 1 lần nói "7 người, 6 người chưa có" rồi liệt kê 7, 1 lần nhắc tên khoá "file_ho_so_pdf_anh". Câu hồ sơ cũ và câu xin số CCCD vẫn đúng.
- Chưa thử Moki thật khi có người đã tải file lên (database chưa có file nào; chỉ test tự động có). Đã commit 73e1481.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao gom các mục file vào một nhóm riêng (`file_ho_so_pdf_anh`) lại giúp model nhỏ đỡ nhầm với `ho_so_chua_du`?
2. Câu SQL `SELECT loai, COUNT(*) ... GROUP BY loai` trả về gì, và vì sao phải dùng `dem.get(loai, 0)`?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (Moki hỏi lại khi "CCCD" không rõ nghĩa)
### Đã làm
- Hùng hỏi "Vậy là không có ai nộp cccd à", Moki trả lời "Có người nộp CCCD, nhưng chưa ai nộp CCCD công chứng. Em xin kiểm tra danh sách để báo rõ hơn".
  - App có 2 thứ cùng tên CCCD: ô Số CCCD (Lan, Minh, Huy, Trang đã nhập) và file CCCD công chứng (chưa ai có). Moki hiểu là số, Hùng hỏi về file.
  - Hùng chọn: câu không rõ thì Moki hỏi lại; chặn câu hứa suông; không nói "em nhận được".
- `backend/tro_ly_ai.py`:
  - `TU_MO_HO`: câu hỏi có "CCCD" mà không có "số CCCD" / "file" / "công chứng"... thì code trả câu hỏi lại ngay, không gọi model.
  - Chủ quán đáp "số" / "file" / "cả hai" thì code đổi thành câu hỏi rõ (vd "Ai đã nhập, ai chưa nhập số CCCD trong hồ sơ?"). Thử ghép "câu gốc + ý là: số" thì Moki vẫn trả lời về file (chữ "nộp" làm nó nghiêng về file), nên đổi hẳn thành câu rõ.
  - `MAU_HUA_SUONG`: bỏ câu "em xin / sẽ / đang kiểm tra, xem, tìm, báo..." khỏi câu trả lời.
  - Lời dặn: không nói "em nhận được / em chưa nhận" giấy tờ.
- `backend/cong_cu_ai.py`: tóm tắt thêm `da_nhap_so_cccd`, `chua_nhap_so_cccd` (chỉ tên người). Trước đó Moki tự suy từ mục còn thiếu nên bỏ sót Trang.
- `backend/test_tro_ly_ai.py`: thêm test hỏi lại, câu đáp "số" / "file" / câu đáp khác, bỏ câu hứa suông. Toàn bộ 98 test đạt.
- Thử qwen thật 3 lần (gọi thẳng hàm, không ghi vào hội thoại): hỏi lại đúng 6/6; đáp "số", "số cccd", "file", "cả hai" đều đúng 3/3. Câu hỏi thẳng "Ai chưa nhập số CCCD?" còn sai 1/3 (lẫn thêm Trang). Moki vẫn hay gọi "chị".
- Chưa thử trên điện thoại. Đã commit 73e1481.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao việc hỏi lại khi "CCCD" không rõ được làm bằng code (biểu thức chính quy) thay vì dặn model tự hỏi lại?
2. Moki không được gửi câu trả lời cũ của chính nó; vậy khi chủ quán chỉ đáp "số", code làm thế nào để Moki biết "số" là trả lời cho câu nào?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (Moki hỏi lại khi câu hỏi có 2 nghĩa: luật cứng)
### Đã làm
- Hùng muốn Moki đọc câu hỏi so với dữ liệu rồi trả lời hoặc hỏi lại, chọn cách C (luật cứng cho từ đã biết + bước kiểm tra chung).
- Đã làm thử bước kiểm tra chung: sau khi tool lấy dữ liệu, gọi model thêm một lượt "câu hỏi đã rõ chưa?" trả JSON.
  - Đo qwen thật với 12 câu rõ + 5 câu mơ hồ: lời dặn ngắn thì hỏi lại 0/10 câu mơ hồ; thêm ví dụ mẫu thì hỏi thừa 8/24 câu rõ (vd "Lịch tuần này có vấn đề gì?"), có câu hỏi lại vô lý ("lương tháng hay số lần đi trễ?"), chậm thêm ~2 giây.
  - Hùng chọn bỏ bước này, thêm luật cứng.
- `backend/db.py`, `backend/main.py`: bảng `tin_nhan_ai` thêm cột `hoi_lai` (1 = câu Moki hỏi lại); đã chạy `python db.py` để thêm cột vào database đang dùng (sao lưu trước ở scratchpad).
- `backend/tro_ly_ai.py`:
  - `TU_MO_HO` có 4 luật: CCCD, "lương" (đơn giá giờ hay tổng lương tháng), "nghỉ" (nghỉ việc hay vắng ca), "giấy tờ" (mục thông tin hay file).
  - Câu đáp đổi thành câu hỏi rõ; `{goc}` giữ câu gốc để không mất tên người (vd "Lương của Lan bao nhiêu? (ý anh/chị là: đơn giá theo giờ hiện tại)").
  - Đáp "vắng ca" lần đầu thì Moki dùng nhầm dữ liệu "chưa bấm Ra ca"; đổi thành câu "Lịch tuần này có ai vắng mặt không..." thì đúng.
  - Bỏ hẳn code bước kiểm tra chung.
- `backend/test_tro_ly_ai.py`: test 3 luật mới (hỏi lại, câu rõ không bị hỏi, câu đáp), câu đáp cho câu hỏi lại có cờ. Toàn bộ 98 test đạt.
- Đo qwen thật: 12 câu rõ × 2 lần không bị hỏi lại lần nào; các câu đáp (đơn giá, tháng 11, nghỉ việc, vắng ca, file, thông tin) đều đúng.
- Thử qua API thật: "Ai nghỉ?" → hỏi lại, lưu cờ `hoi_lai = 1`; đáp "nghỉ việc" → trả lời đúng (4 tin này nằm trong hội thoại của chủ quán).
- Lỗi khác thấy khi đo, chưa sửa: "Đơn giá giờ cao nhất là ai?" Moki nói Nam 24.000 đ (đúng là Huy 26.000 đ); "Tuần trước Lan làm ca nào?" trả ca ngày 01/12 (tuần này).
- Chưa thử trên điện thoại. Đã commit 73e1481.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao bước "model tự xét câu hỏi rõ chưa" lại kém với qwen3:8b, còn luật cứng bằng code thì luôn đúng? Đổi lại luật cứng thiếu gì?
2. Cột `hoi_lai` trong bảng `tin_nhan_ai` dùng để làm gì ở lượt hỏi tiếp theo?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (sửa lỗi đơn giá cao nhất và "tuần trước")
### Đã làm
- Lỗi 1: "Đơn giá giờ cao nhất là ai?" -> Moki nói Nam 24.000 đ, đúng là Huy 26.000 đ.
  - Soi từng bước: model tự gửi `vi_tri = thu_ngan` dù câu hỏi không nhắc vị trí; tool chỉ xét mỗi Nam nên "cao nhất" trong nhóm 1 người là Nam. Code tính đúng, chỉ sai bộ lọc model tự thêm.
  - `backend/tro_ly_ai.py`: hàm `_bo_loc_doan` bỏ `vi_tri` / `nhan_vien` mà câu hỏi (kể cả câu hỏi trước) không nhắc tới, so không phân biệt dấu.
- Lỗi 2: "Tuần trước Lan làm những ca nào?" -> Moki gọi `kiem_tra_lich` (chỉ tìm lỗi lịch) rồi bịa "Sáng, Chiều, Tối".
  - `backend/tro_ly_ai.py`: lời dặn thêm: hỏi ai làm ca nào, ngày nào, mấy ca thì dùng `cham_cong`; `kiem_tra_lich` chỉ để tìm lỗi.
  - `backend/cong_cu_ai.py`: mô tả tool `cham_cong` và `kiem_tra_lich` ghi rõ việc nào dùng tool nào.
- `backend/test_tro_ly_ai.py`: test bỏ bộ lọc không được hỏi, giữ bộ lọc có nhắc (có dấu / không dấu). Toàn bộ 99 test đạt.
- Thử qwen thật 3 lần: đơn giá cao nhất ra Huy 26.000 đ (3/3); tuần trước Lan ra đủ 7 ca 23/11–29/11, khớp dữ liệu (3/3). Bộ 12 câu cũ vẫn đúng.
- Còn lỗi khác thấy khi đo, chưa sửa: "Thu ngân đơn giá bao nhiêu?" -> model gửi tên nhân viên là "Thu ngân" nên tool báo không có người này.
- `SPEC.md`: thêm luật bỏ bộ lọc model tự thêm. Đã commit 73e1481.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao code "tính sẵn" vẫn cho ra câu trả lời sai, dù phép tính không sai? Lỗi nằm ở bước nào?
2. Khi model chọn nhầm tool (`kiem_tra_lich` thay vì `cham_cong`), mình sửa bằng những cách nào?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (gom file backend theo chức năng)
### Đã làm
- Chia `backend/` thành thư mục theo chức năng, tên file giữ nguyên, chỉ đổi chỗ và sửa import:
  - `chung/` (db, auth, bao_mat), `nhan_su/` (ho_so), `lich_ca/` (lich, off, doi_ca), `cham_cong/` (quay, sua_cong), `tien_luong/` (luong), `ai/` (ket_noi_llm, cong_cu_ai, tro_ly_ai).
  - 11 file test chuyển vào `tests/`, chạy bằng `.venv\Scripts\python -m tests.test_lich` (trong thư mục backend).
- Tách `main.py` (1421 dòng) thành `api.py` của từng thư mục (dùng `APIRouter`); phần dùng chung ở nhiều chức năng (kiểm tra đăng nhập, kiểm tra máy quầy, giờ hiện tại...) đặt ở `chung/phu_thuoc.py`. `main.py` giờ chỉ tạo app, CORS và ghép các router; lệnh chạy `uvicorn main:app` giữ nguyên.
- `chung/db.py` và `nhan_su/ho_so.py`: đường dẫn `cafe.db` và `uploads/` lùi lên một thư mục (`.parent.parent`) để vẫn trỏ đúng chỗ cũ.
- Kiểm tra: so sánh danh sách API trước/sau (49 đường dẫn, cùng tham số và kiểu dữ liệu) giống hệt; không còn tên nào bị thiếu import; 99 test đạt; 19 API đọc trên trình duyệt đều trả 200.
- `AGENTS.md`: thêm sơ đồ thư mục backend. `SPEC.md`: sửa đường dẫn file AI.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. `APIRouter` khác `app` ở chỗ nào, và `app.include_router(...)` làm gì?
2. Vì sao chạy test phải dùng `python -m tests.test_lich` trong thư mục backend, mà không chạy thẳng `python tests/test_lich.py`?
3. Vì sao `Path(__file__).parent` trong `db.py` phải đổi thành `.parent.parent` sau khi chuyển file vào `chung/`?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (đổi cấu trúc backend sang MVC)
### Đã làm
- Theo yêu cầu, đổi từ "thư mục theo chức năng" sang chia theo lớp kiểu MVC (View là frontend React):
  - `models/`: ho_so, lich, off, doi_ca, quay, sua_cong, luong (dữ liệu + quy tắc nghiệp vụ).
  - `controllers/`: dang_nhap, nhan_vien, lich_ca, tien_luong, cham_cong, ai (các route API, trước là `api.py` của từng thư mục).
  - `services/`: auth, bao_mat; `services/ai/`: ket_noi_llm, cong_cu_ai, tro_ly_ai.
  - `core/`: db, phu_thuoc.
- Tên file logic giữ nguyên, chỉ đổi chỗ và sửa import; `main.py` ghép 6 controller; lệnh chạy `uvicorn main:app` không đổi; `cafe.db` và `uploads/` vẫn ở chỗ cũ.
- Kiểm tra: danh sách API (49 đường dẫn, tham số, kiểu dữ liệu) giống hệt trước khi đổi; không thiếu import; 99 test đạt; 19 API đọc và workspace Moki trên trình duyệt đều chạy.
- `AGENTS.md`: sơ đồ thư mục MVC + quy ước controller chỉ gọi model. `SPEC.md`: sửa đường dẫn file AI. Đã commit 2b53f7a.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Trong project này, Model, View, Controller lần lượt nằm ở đâu? Vì sao View không có trong backend?
2. Chia theo lớp (MVC) và chia theo chức năng khác nhau thế nào khi cần sửa phần tính lương?
3. Vì sao Moki (`services/ai/`) không xếp vào `models/` hay `controllers/`?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (menu điện thoại giống máy tính, gọn đầu khung chat Moki)
### Đã làm
- `frontend/src/pages/Layout.jsx`: bỏ thanh xám trên cùng ở điện thoại; điện thoại dùng nút tròn ☰ nổi ở góc trái trên giống máy tính, bấm vào vẫn trượt menu ra như cũ.
- `frontend/src/index.css`: điện thoại chừa 66px phía trên cho nút ☰ (không chừa bên trái như máy tính để nội dung vẫn rộng hết màn hình); bỏ CSS `.thanh-tren`.
- `frontend/src/pages/Dashboard.jsx` + `index.css`: đầu khung chat Moki còn 1 dòng: chữ "Moki" nhỏ lại (18px), nút "Xóa hội thoại" thành icon thùng rác (rê chuột vẫn hiện chữ, đỏ khi rê), bỏ dòng mô tả; có đường kẻ ngăn với phần tin nhắn.
- Kiểm tra trên trình duyệt khổ điện thoại (375px): không còn thanh trên, nút ☰ không đè tiêu đề ở trang Dashboard và Nhân sự, menu mở/đóng đúng; khổ máy tính không đổi.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao nút ☰ dùng `position: fixed`, và vì sao phải chừa `padding` cho nội dung?
2. Nút chỉ có icon thì `aria-label` và `title` giúp gì cho người dùng?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (tách component frontend + Card dùng chung)
### Đã làm
- `frontend/src/pages/` chỉ còn 7 trang có đường dẫn (Login, Layout, Dashboard, NhanVien, XepCa, CaiDat, Quay). Các card / hộp thoại chuyển sang `frontend/src/components/`, mỗi component 1 file, chia theo chức năng:
  - `chung/` (Card, Icon, NutChonThang, ThanhCanhBao), `moki/` (Workspace, KhungBang, ChuMoki, 5 bảng/biểu đồ), `nhan_su/`, `lich_ca/`, `cham_cong/` (Sửa công), `luong/`, `cai_dat/`, `quay/`.
  - Hàm phụ dùng ở nhiều file trong cùng thư mục để ở `tienIch.js` của thư mục đó; hàm tháng chuyển sang `src/thang.js`.
  - Xóa `pages/BangLuong.jsx`, `pages/SuaCong.jsx`, `pages/CaiDatLich.jsx`, `ChonThang.jsx` (nội dung đã chuyển sang components).
- `components/chung/Card.jsx`: card dùng chung (tiêu đề, dòng phụ, nút góc phải, nội dung). 16 card có tiêu đề đã đổi sang `<Card>`; hộp thoại (modal), form đăng nhập và khung chat Moki có bố cục riêng nên giữ nguyên.
- Kiểm tra: `vite build` đạt; không còn import thừa / tên chưa định nghĩa; mở trên trình duyệt: Dashboard (bảng Moki), Nhân sự (+ hộp thoại hồ sơ), Xếp ca (Kiểm tra lịch, Sửa công, Bảng lương), Cài đặt (đủ 8 card ở 3 nhóm, hộp thoại thêm ca mẫu), Quay (màn chưa kích hoạt), Đăng nhập; console không có lỗi mới.
- Chưa mở được bàn phím PIN / đổi ca / xin off ở màn hình quầy (cần máy đã kích hoạt + PIN).
- `AGENTS.md`: sơ đồ thư mục frontend. `SPEC.md`: thêm đường dẫn component Moki.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. `export default` khác `export` (có tên) ở chỗ nào, và vì sao mỗi file component dùng `export default`?
2. Component `Card` nhận `tieuDe`, `phu`, `nut`, `children`: `children` là gì?
3. Vì sao phần nội dung riêng của trang (vd bảng xếp ca) vẫn để trong `pages/` mà không tách ra?

- ...

### Còn chưa hiểu
- ...

## 01/12/2026 (tách index.css theo component)
### Đã làm
- `frontend/src/index.css` (1351 dòng) còn 525 dòng: chỉ giữ phần dùng chung (biến màu, nền trang, card, nút, bảng, form, modal, nhãn trạng thái, biểu đồ giờ làm dùng ở 2 nơi).
- Quy tắc CSS chỉ một trang / component dùng thì chuyển sang file `.css` cùng tên nằm cạnh file `.jsx`, và file `.jsx` import nó (vd `import "./Quay.css";`). 18 file mới: 7 ở `pages/` (Layout, Login, Dashboard, NhanVien, XepCa, CaiDat, Quay), 11 ở `components/`.
- `main.jsx`: nạp `index.css` trước `App.jsx` để CSS chung đứng trước, CSS riêng đứng sau (đúng thứ tự như khi còn một file).
- Đổi các file mới tạo về kiểu xuống dòng `\n` (Python trên Windows ghi ra `\r\n`).
- Kiểm tra: đủ 681 dòng khai báo CSS trước/sau; `vite build` đạt; so kiểu hiển thị (`getComputedStyle`) của mọi phần tử ở 15 trạng thái (các trang, hộp thoại, menu mở, 3 nhóm Cài đặt) ở khổ máy tính 1024px và điện thoại 375px: giống hệt trước khi tách.
- Chưa so được các màn bên trong `/quay` (bàn phím PIN, đổi ca, xin off) vì cần máy đã kích hoạt + PIN; CSS của các màn này chỉ chuyển chỗ, không sửa.
- `AGENTS.md`: thêm quy ước đặt CSS.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao file `.css` riêng của một component vẫn ảnh hưởng toàn trang (CSS không tự "đóng gói" theo component)? Muốn class không đụng nhau thì đặt tên thế nào?
2. Vì sao thứ tự nạp file CSS (`index.css` trước hay sau) lại có thể làm giao diện khác đi?

- ...

### Còn chưa hiểu
- ...

## 02/12/2026 (dọn CSS dùng chung + kiểm thử giao diện bằng Playwright)
### Đã làm
- Commit `589fcfe`: menu điện thoại, tách component + Card, tách index.css (các mục 30/11–01/12 ở trên).
- Audit CSS (chỉ đọc), rồi theo kế hoạch đã duyệt (B0–B3):
  - Cài `@playwright/test` (devDependency) + trình duyệt Chromium. Thêm `frontend/playwright.config.js`, `frontend/e2e/dang-nhap.setup.js` (đăng nhập tài khoản demo), `frontend/e2e/giao-dien.spec.js`: chụp 20 trạng thái (các trang, hộp thoại, menu, hover nút / dòng bảng, focus ô nhập, focus bàn phím) ở khổ 1024px và 375px.
  - Tách `src/index.css` thành `src/styles/tokens.css` (biến màu), `reset.css`, `global.css`; `main.jsx` nạp 3 file theo đúng thứ tự cũ. Không đổi giá trị nào.
  - Gộp 2 khối `.modal` trùng và 2 khối `.lich-quay li` trùng thành 1.
  - Chuyển `.nhan-tt.nghi` (từ `NhanVien.css`) và `.trang-thai-don.cho_tra_loi` (từ `DoiCa.css`, file này bỏ luôn vì hết nội dung) về `global.css` cạnh class gốc.
- Kiểm tra: `vite build` đạt; 41/41 ảnh khớp ảnh mốc chụp trước khi sửa.
  - Lỗi gặp: ảnh "Kiểm tra lịch" lệch 73 điểm ảnh. Chạy lại với CSS cũ cũng lệch y vậy -> do số giờ làm đổi theo thời gian, không phải do CSS. Chụp lại mốc bằng CSS cũ rồi so CSS mới: khớp.
- `.gitignore`: bỏ qua cookie đăng nhập, kết quả test và ảnh mốc (ảnh chứa dữ liệu giả, đổi theo ngày).
- `AGENTS.md`: cập nhật cây thư mục, quy ước CSS, lệnh chạy Playwright.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. "Visual regression test" so sánh cái gì, và vì sao phải chụp ảnh mốc TRƯỚC khi sửa CSS?
2. Vì sao test chụp ảnh có thể đỏ dù CSS không đổi (vd đồng hồ, số giờ làm)? Làm sao phân biệt lỗi thật với lệch do dữ liệu?
3. Design token (`--nhan`, `--bo-goc`...) khác gì so với viết thẳng mã màu `#5bc0be` ở nhiều nơi?

- ...

### Còn chưa hiểu
- ...

## 02/12/2026 (chạy test backend bằng pytest)
### Đã làm
- `backend/requirements-dev.txt` (mới): `-r requirements.txt` + `pytest`, chỉ dùng khi phát triển; `requirements.txt` của app giữ nguyên. Đã cài vào `backend/.venv` (pytest 9.2.0).
- `backend/pytest.ini` (mới): pytest tìm test trong `tests/`, thêm thư mục `backend` vào đường dẫn import.
- `backend/tests/conftest.py` (mới): suốt lượt chạy test, `DB_PATH` và thư mục `uploads/` được trỏ sang thư mục tạm; chạy xong so mã băm `cafe.db` và danh sách file `uploads/` với lúc đầu, khác là báo lỗi.
- `backend/tests/test_tro_ly_ai.py`: phần tạo DB tạm và tráo `get_connection` chuyển vào fixture `db_tam` (dùng `tmp_path` + `monkeypatch`): mỗi test có DB riêng, pytest tự dọn, hết test thì hàm kết nối được trả lại. Các `assert` giữ nguyên. Khối `__main__` tự làm việc của fixture để lệnh cũ vẫn chạy.
- 11 file `test_*.py`: dòng "Chạy" ở đầu file ghi lệnh pytest, kèm lệnh cũ.
- `AGENTS.md`: cây thư mục và lệnh chạy test mới.
- Kiểm tra:
  - `.venv\Scripts\python -m pytest` (trong `backend`): 102 đạt, 0 trượt.
  - Lệnh cũ `.venv\Scripts\python -m tests.test_x` cho cả 11 file trên PowerShell: đều đạt.
  - Mã băm SHA-256 `cafe.db` trước/sau giống nhau; `uploads/` không thêm file.
  - Lỗi gặp: chạy lệnh cũ trong Git Bash bị `UnicodeEncodeError` ở dòng `print` cuối (terminal đó không in được tiếng Việt); test đã chạy xong trước dòng đó. Trên PowerShell không bị.
- Chưa commit.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. pytest tự tìm test bằng cách nào (tên file, tên hàm), và vì sao không cần gọi từng hàm như khối `__main__`?
2. Fixture là gì? `tmp_path` và `monkeypatch` tự "dọn dẹp" sau mỗi test ra sao?
3. Vì sao tách `requirements-dev.txt` riêng thay vì thêm `pytest` vào `requirements.txt`?

- ...

### Còn chưa hiểu
- ...

## 02/12/2026 (sửa lỗi Moki "Thu ngân đơn giá bao nhiêu?")
### Đã làm
- Tái hiện với qwen3:8b thật (3/3 lần lỗi): model gọi `danh_sach_nhan_vien` với `nhan_vien = "Thu ngân"`. Bộ lọc `_bo_loc_doan` giữ lại vì câu hỏi có chữ "thu ngân"; `_tim_nhan_vien` không thấy ai tên vậy nên báo "Không có nhân viên tên 'Thu ngân'".
- `backend/services/ai/cong_cu_ai.py`, hàm `_danh_sach_nhan_vien`: nếu `nhan_vien` là tên một vị trí (có dấu / không dấu) và KHÔNG có nhân viên nào tên khớp thì lọc theo vị trí đó và thêm `luu_y` báo cho model. Có người tên trùng vị trí thì vẫn tìm theo tên như cũ; `vi_tri` đã là vị trí khác thì không đoán, vẫn báo lỗi như cũ. Không đổi tool khác, lời dặn hay cách tính đơn giá.
- `backend/tests/test_tro_ly_ai.py`: thêm 2 test hồi quy: gọi tool với `nhan_vien` = "Pha chế" / "thu ngan" (lọc theo vị trí, có `luu_y`), có người tên "Thu Ngân" thì vẫn tìm theo tên, `vi_tri` khác thì vẫn báo lỗi; vòng lặp Moki với model giả gửi y tham số lần chạy thật thì không còn lỗi.
- Kiểm tra:
  - `.venv\Scripts\python -m pytest` (trong `backend`): 104 đạt, 0 trượt. Lệnh cũ `.venv\Scripts\python -m tests.test_tro_ly_ai`: 25 bài đạt.
  - qwen thật, mỗi câu 3 lần, đối chiếu dữ liệu (Nam thu ngân 24.000; Lan 25.000, Huy 26.000 pha chế; Minh, Trang, Yến, Việt 22.000):
    - "Thu ngân đơn giá bao nhiêu?": 3/3 ra 24.000 đ/giờ (lần 1 nêu tên Nam). Model vẫn gửi `nhan_vien` = "Thu ngân" / "thu ngan", code tự đổi sang lọc vị trí.
    - "Pha chế đơn giá bao nhiêu?": 3/3 Lan 25.000, Huy 26.000.
    - "Đơn giá giờ cao nhất là ai?", "Ai có đơn giá cao nhất?": 6/6 Huy 26.000 đ.
    - "Đơn giá của Lan?": 3/3 25.000 đ.
  - Database: nội dung mọi bảng trong `cafe.db` trước/sau khi thử giống hệt. Riêng mã băm cả file `cafe.db` tự đổi khoảng mỗi 20–40 giây cả khi không chạy gì (nội dung bảng không đổi), nên so theo nội dung bảng mới đúng.
- Chưa commit.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao sửa ở tầng tool (code) chắc chắn hơn là dặn thêm model "Thu ngân là vị trí"?
2. Vì sao phải ưu tiên tìm theo tên trước, chỉ khi không ai khớp mới đổi sang lọc vị trí?
3. Test hồi quy là gì, và vì sao test này dùng model giả thay vì gọi qwen thật?

- ...

### Còn chưa hiểu
- ...

## 02/12/2026 (conftest so nội dung database thay vì cả file)
### Đã làm
- Lý do: mã băm cả file `cafe.db` tự đổi khoảng mỗi 20–40 giây dù dữ liệu không đổi, nên lớp an toàn trong `conftest.py` có thể báo lỗi oan.
- `backend/tests/conftest.py`: thêm hàm `noi_dung_db` mở `cafe.db` chế độ chỉ đọc, lấy mã băm của schema (câu lệnh tạo mọi bảng, index, trigger, view) và mã băm dữ liệu từng bảng (các dòng sắp theo thứ tự cố định). Chạy test xong, khác ở mục nào thì báo lỗi nêu đúng tên mục đó (vd `don_gia`, `(schema)`). Kiểm tra `uploads/` giữ như cũ.
- Tự kiểm tra trên bản sao `cafe.db` trong thư mục tạm (không đụng file thật):
  - Chỉ đổi cách lưu (`VACUUM`, đổi `user_version` ở phần đầu file): file đổi, nội dung không khác -> không báo.
  - Sửa 1 ô `don_gia`, thêm 1 dòng `ca_mau`, xóa 1 dòng `tin_nhan_ai`: báo đúng bảng đó.
  - Thêm cột, thêm index: báo `(schema)`.
- `.venv\Scripts\python -m pytest` (trong `backend`): 104 đạt, 0 trượt. Mã băm file và nội dung `cafe.db` trước/sau giống nhau.
- Chưa commit.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao hai file database có thể khác nhau từng byte mà dữ liệu bên trong vẫn y hệt?
2. Schema là gì, và vì sao phải so cả schema chứ không chỉ dữ liệu từng bảng?

- ...

### Còn chưa hiểu
- ...

## 02/12/2026 (ca chưa Vào, Lịch sử ca, Moki ca_chua_vao)
### Đã làm
- Theo SPEC mới (người dùng sửa, chưa commit). Chưa commit.
- `backend/models/sua_cong.py`: thêm `ca_chua_vao` (ca theo lịch đã kết thúc, kể cả ca qua đêm, mà không có bản ghi chấm công khớp), `ca_thieu_check` (ca chưa Vào + ca thiếu Ra), `lich_su_ca` (ca trong tháng + ca lịch chưa có công, không lặp dòng), `nhap_cong_ca_lich` (nhập giờ thực tế cho ca chưa có bản ghi, nguồn `sua_tay`, ghi `lich_su_sua`).
- `backend/controllers/cham_cong.py`: `GET /api/sua-cong/ca-thieu` (thay `thieu-ra-ca`), `GET /api/sua-cong/thang` trả `lich_su_ca`, thêm `POST /api/sua-cong/lich/{lich_ca_id}`; bỏ `POST /api/sua-cong` (thêm ca tay).
- Moki: tool thứ 8 `ca_chua_vao` (từ ngày, đến ngày tùy chọn) trong `cong_cu_ai.py`; lời dặn trong `tro_ly_ai.py` phân biệt chưa Vào với đã Vào chưa Ra.
- Frontend `components/cham_cong/`: card ca thiếu bỏ nút "+ Thêm ca tay", lọc tháng theo ngày bắt đầu ca, cột Trạng thái (file mới `NhanTrangThai.jsx`); Lịch sử ca có dòng ca chưa Vào và nút "Nhập giờ"; hộp thoại nhập giờ để trống, không lấy giờ lịch. `BieuDoGioLam.jsx`, `moki/ShiftTable.jsx` sửa theo.
- Test: thêm 5 test trong `test_sua_cong.py`, 1 test trong `test_tro_ly_ai.py`. `.venv\Scripts\python -m pytest`: 110 đạt. `npx vite build` chạy được. Thử trên trình duyệt với backend riêng cổng 8010.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao ca qua đêm (vd 22:00–06:00) phải đợi tới 06:00 hôm sau mới tính là "đã kết thúc"?
2. "Ghép" bản ghi chấm công với ca lịch dựa vào những điều kiện nào, và vì sao cần ghép để Lịch sử ca không bị lặp dòng?
3. Vì sao không tự lấy giờ lịch làm giờ công thực tế khi nhân viên quên chấm?

- ...

### Còn chưa hiểu
- ...

## 02/12/2026 (sửa 2 finding Codex review: F-01, F-02)
### Đã làm
- Chưa commit.
- F-01 (ca sau chưa Vào bị mất khi ca đầu thiếu Ra): `backend/models/lich.py` sửa quy tắc ghép chung `cham_cong_khop`: mỗi lần chấm công chỉ thuộc tối đa 1 ca, là ca bắt đầu gần giờ vào nhất (dùng lại `ca_khop`). Hàm nhận thêm `lich`, `ca_mau`; sửa theo `cham_cong_gan_nhat`, `doi_chieu_cham_cong`, `tinh_gio_cong`, `kiem_tra_lich`, `ds_di_tre` (bảng lương, kiểm tra lịch, sửa công dùng cùng một quy tắc).
- `backend/models/sua_cong.py`: thêm `_lich` (đọc mọi ca lịch kèm ca mẫu), đổi `_cham_cong_hop_le` thành `_cham_cong` (chọn trạng thái). `ca_chua_vao` ghép theo quy tắc mới. Nhập giờ cho ca lịch chặn thêm trường hợp giờ vào gần ca khác hơn (bản ghi sẽ thuộc ca khác).
- F-02 (Lịch sử ca lặp dòng với ca đã hủy): `lich_su_ca` ghép bản ghi đã hủy với ca lịch của nó, chỉ hiện 1 dòng (dòng đã hủy, gắn `lich_ca_id` + `chua_vao`). Ca đó vẫn tính là chưa Vào ở card ca thiếu và Moki.
- Frontend (`components/cham_cong/`): dòng đã hủy có `chua_vao` hiện "Chưa Vào ca" và nút "Nhập giờ" (người dùng chọn); hộp thoại nhập giờ luôn để trống.
- Test: thêm 2 test trong `test_sua_cong.py`, 1 test trong `test_lich.py`; đổi lại 1 test cũ (ca Khuya xếp lại cho Lan). `.venv\Scripts\python -m pytest`: 113 đạt. So quy tắc cũ/mới trên dữ liệu thật tháng 11, 12 (chỉ đọc): không ca nào đổi kết quả.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao một lần chấm công chưa có giờ Ra lại có thể "chạm" nhiều ca trong ngày, và quy tắc "ca bắt đầu gần giờ vào nhất" giải quyết thế nào?
2. Vì sao sửa ở hàm ghép dùng chung (lich.py) thay vì chỉ sửa danh sách ca chưa Vào?
3. Vì sao bản ghi đã hủy vẫn hiện trong Lịch sử nhưng không được tính là đã Vào ca?

- ...

### Còn chưa hiểu
- ...

## 02/12/2026 (một lượt chấm công nhiều ca, xác nhận giờ Ra)
### Đã làm
- Theo SPEC mới (cập nhật 02/12/2026). PM đã chọn: khoảng nghỉ chưa xác nhận thì chỉ tính ca đầu; đã xác nhận thì nhận cả 2 ca nhưng chỉ tính giờ trong ca (không tính khoảng nghỉ); ra giữa ca liền sau vẫn khớp cả 2 ca (về sớm). Chưa commit.
- `backend/models/lich.py`: thêm `cac_ca_khop` (một lượt nối các ca liền nhau; qua khoảng nghỉ chỉ khi giờ Ra đã xác nhận), `chuoi_ca_lien`, `phut_cho_xac_nhan_ra`; `phan_loai_cham_cong` trả nhiều khoảng tính công, phần giờ Ra vượt ca cuối chỉ tính khi đã xác nhận; `cham_cong_khop` (vắng, thiếu Vào, ca chưa Vào) dùng cùng quy tắc.
- `backend/models/luong.py`: cộng nhiều khoảng, số ca = số ca lịch được xác nhận. `backend/models/quay.py`: làm liền nhiều ca thì Ra ca được tới hết ca cuối (cảnh báo ra sớm giữ như cũ).
- `backend/core/db.py`: bảng `ca_lam` thêm 4 cột `ra_xac_nhan`, `nguoi_xac_nhan_ra`, `thoi_diem_xac_nhan_ra`, `ly_do_xac_nhan_ra` (thêm vào `COT_THEM_SAU` để database cũ được bổ sung cột).
- `backend/models/sua_cong.py` + `controllers/cham_cong.py`: `xac_nhan_ra` và `POST /api/sua-cong/{id}/xac-nhan-ra` (bắt buộc lý do, ghi `lich_su_sua`); sửa giờ thì hủy xác nhận cũ; dòng Lịch sử ca có `can_xac_nhan_ra`, `phut_vuot_lich`, tên các ca nối bằng " + ".
- Frontend `components/cham_cong/`: trạng thái "Cần xác nhận giờ Ra (+15 phút)", nút "Xác nhận Ra", hộp thoại xác nhận có lý do.
- Test: 13 test mới (5 tình huống PM yêu cầu, ca qua đêm ra trễ, quầy, cập nhật schema database cũ...), sửa 2 test cũ theo quy tắc mới (ra trễ chỉ tính khi đã xác nhận). `.venv\Scripts\python -m pytest`: 126 đạt; `npx vite build` được. Thử giao diện trên bản sao database trong thư mục tạm.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao ca 06–12 và 12–18 được tự nối, còn 06–12 và 18–22 thì phải chờ chủ quán xác nhận?
2. Vì sao lưu đúng "giờ Ra đã được xác nhận" giúp tự biết khi nào phải xác nhận lại sau khi sửa giờ?
3. Thêm cột vào bảng đã có dữ liệu (ALTER TABLE) khác tạo bảng mới thế nào, và vì sao phải chạy lại `core.db`?

- ...

### Còn chưa hiểu
- ...

## 02/12/2026 (đối chiếu quy tắc PM chốt: ra trong khoảng nghỉ 06–14)
### Đã làm
- Đối chiếu `models/lich.py`, `models/luong.py`, `models/sua_cong.py` với SPEC mới (mục khoảng nghỉ giữa ca, ví dụ 06:00–14:00): code đã đúng, không phải sửa logic. Chưa commit.
- Thêm 4 test hồi quy: `test_luong.py` (06–14 trước xác nhận 6 giờ, sau 8 giờ, vẫn 1 ca), `test_lich.py` (06–14 ca Tối vẫn vắng trước và sau xác nhận; 06–15 ca liền nhau khớp 2 ca, 9 giờ, ca Chiều về sớm 180 phút, không chờ xác nhận), `test_sua_cong.py` (06–14 trên DB tạm: chờ 120 phút, ca Tối "Chưa Vào", xác nhận xong 8 giờ, ca Tối vẫn "Chưa Vào").
- `frontend/src/components/cham_cong/HopThoaiSuaCa.jsx`: sửa câu hướng dẫn trong hộp thoại xác nhận giờ Ra cho đúng cả hai trường hợp (ra trước giờ bắt đầu ca sau = làm thêm; ra qua giờ bắt đầu ca sau = nhận ca đó, không tính khoảng nghỉ).
- `.venv\Scripts\python -m pytest`: 130 đạt; `npx vite build` được. Nội dung `cafe.db` thật trước/sau giống nhau, không chạy `core.db`.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao lượt 06–14 xác nhận xong được tính 12–14 (làm thêm), còn lượt 06–22 xác nhận xong vẫn không tính 12–18?
2. Test hồi quy giúp gì khi code đã chạy đúng sẵn?

- ...

### Còn chưa hiểu
- ...

## 02/12/2026 (chạy core.db trên database thật, thử giao diện)
### Đã làm
- Người dùng cho phép: sao lưu `backend/cafe.db` thành `backend/cafe.backup-truoc-core-db-2026-12-02.db`, rồi chạy `.venv\Scripts\python -m core.db`. Bảng `ca_lam` có thêm 4 cột xác nhận giờ Ra, vẫn 169 bản ghi. Khởi động lại backend cổng 8000.
- Mở thử trên trình duyệt (chỉ xem, không lưu gì): Sửa công, Lịch sử ca, hộp thoại Xác nhận Ra, Bảng lương tháng 12 đều tải được, không lỗi console.
- `frontend/src/components/cham_cong/HopThoaiSuaCa.jsx`: câu cũ "Giờ Ra vượt ca được tự duyệt 13 phút" hiểu nhầm là đã duyệt; sửa thành "Giờ Ra vượt ca 13 phút, phần này chưa được tính lương". Chưa commit.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao phải sao lưu database trước khi chạy lệnh thêm cột (ALTER TABLE)?
2. Vì sao cột "Số giờ" trong Lịch sử ca (3,05) khác số giờ trong Bảng lương (2,83) của cùng một lượt chấm?

### Còn chưa hiểu
- ...

## 02/12/2026 (ngưỡng ra trễ miễn xác nhận + card "Xác nhận giờ làm thêm")
### Đã làm
- `SPEC.md` (người dùng cho phép): thêm quy tắc ngưỡng ra trễ miễn xác nhận N phút (`phut_mien_xac_nhan_ra`, mặc định 0 = tắt, riêng với ngưỡng đi trễ Z): N phút đầu tự tính, chỉ phần vượt N chờ xác nhận; áp dụng cả khoảng nghỉ giữa ca, trừ khi giờ Ra đã qua giờ bắt đầu ca sau; thêm card "Xác nhận giờ làm thêm". Chưa commit.
- `backend/models/lich.py`: hàm mới `phut_vuot_ca` (tổng phút vượt + phút được miễn); `phut_cho_xac_nhan_ra` trừ phần miễn; `phan_loai_cham_cong` tự tính phần miễn khi chưa xác nhận; `doc_nguong` có thêm ngưỡng mới (database thiếu dòng thì coi là 0).
- `backend/models/sua_cong.py`: `_c_tinh` nhận ngưỡng; hàm mới `ca_cho_xac_nhan_ra` cho card. `controllers/cham_cong.py`: `GET /api/sua-cong/cho-xac-nhan`. `controllers/lich_ca.py`: lưu ngưỡng mới (cho phép 0, chặn số âm; chưa có dòng thì thêm). `core/db.py`: giá trị mặc định 0.
- Frontend: ô ngưỡng trong `lich_ca/NguongKiemTra.jsx`; card mới `cham_cong/XacNhanLamThem.jsx` gắn vào `HopThoaiSuaCong.jsx`; câu trong `HopThoaiSuaCa.jsx` đổi thành "Còn X phút Ra trễ chưa được tính lương".
- Test: 4 test trong `test_lich.py`, 2 test trong `test_sua_cong.py`. `.venv\Scripts\python -m pytest`: 136 đạt; `npx vite build` được; nội dung `cafe.db` thật trước/sau giống nhau.
- Thử giao diện trên bản sao database (đã xóa): lưu ngưỡng 15, card hiện lượt Ra trễ 45 phút "+30 phút", xác nhận xong rời card, vẫn trong Lịch sử ca, bảng lương 3,58 giờ.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Ngưỡng 15 phút, ra trễ 40 phút: trước và sau khi xác nhận được tính bao nhiêu phút, vì sao?
2. Vì sao khi giờ Ra đã qua giờ bắt đầu ca sau thì không miễn phút nào?
3. `INSERT ... ON CONFLICT DO UPDATE` khác `UPDATE` thế nào khi database cũ chưa có dòng cài đặt?

### Còn chưa hiểu
- ...

## 02/12/2026 (sửa F-01: ca chưa Ra chỉ tính tối đa 24 giờ khi so trùng)
### Đã làm
- `backend/models/sua_cong.py`, hàm `_kiem_tra_gio`: ca hợp lệ chưa có giờ Ra (ca cũ đem so và ca đang sửa để trống giờ Ra) khi so trùng chỉ coi là kéo dài tới bây giờ, tối đa 24 giờ từ giờ Vào. Trước đây coi là kéo dài tới bây giờ nên ca 02/11 chưa Ra của Minh chặn nhập công ngày 01/12. Không tự điền giờ Ra, không đổi cách tính công/lương. Chưa commit.
- `backend/tests/test_sua_cong.py`: 3 test mới (ca 02/11 chưa Ra không chặn nhập công 01/12 và giờ Ra vẫn trống; ca chưa Ra trong 24 giờ vẫn chặn khi trùng, qua 24 giờ thì được; ca đang sửa để trống giờ Ra cũng giới hạn 24 giờ, giờ Ra vẫn trống, trong 24 giờ vẫn chặn).
- `.venv\Scripts\python -m pytest`: 139 đạt; `python -m tests.test_sua_cong`: 25 đạt. Nội dung `cafe.db` thật trước/sau giống nhau.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao coi ca chưa Ra là "kéo dài tới bây giờ" lại chặn nhầm ca của nhiều ngày sau?
2. Giới hạn 24 giờ ở đây khác gì với việc tự điền giờ Ra cho ca đó?

### Còn chưa hiểu
- ...

## 02/12/2026 (quyết định PM: R-01..R-06, R-08, nhắc công tồn cuối tháng)
### Đã làm
- R-01 `models/lich.py`: nối ca liền nhau qua nửa đêm (Khuya 22–06 ngày 02/11 + Sáng 06–12 ngày 03/11, lượt 22:00–12:00 khớp cả hai, Sáng không còn "Chưa Vào"); ca hôm sau có khoảng nghỉ thì không nối. Đọc thêm lịch 1 ngày sau. `models/luong.py`: số ca đếm theo tháng của ngày bắt đầu từng ca.
- R-02 `models/quay.py`, `controllers/cham_cong.py`: hỏi "ra sớm" theo giờ hết ca cuối của chuỗi ca liền nhau (đọc thêm lịch ngày mai).
- R-03/R-08: bảng mới `lich_su_nguong` (`core/db.py`); ngưỡng ra trễ dùng giá trị có hiệu lực tại giờ Vào (`lich_su_mien_ra`, `mien_ra_tai`, `luu_mien_ra` trong `models/lich.py`); `PUT /api/cai-dat/nguong` không gửi trường thì giữ giá trị cũ. Ô ngưỡng trong Cài đặt ghi "áp dụng cho lượt Vào từ lúc lưu".
- R-04 `models/sua_cong.py`: chỉ sửa giờ Vào thì giữ xác nhận giờ Ra.
- R-05: ca "Chưa Vào" bị lượt khác phủ giờ có `phu_boi` (câu hướng dẫn), `NutCa.jsx` hiện câu thay cho nút "Nhập giờ"; API nhập giờ báo lỗi chỉ tới lượt đó.
- R-06: cột mới `nhan_vien.ngay_lam_cuoi`; hộp thoại mới `nhan_su/HopThoaiNghiViec.jsx` (nút "Cho nghỉ" bắt buộc nhập ngày làm cuối), form Sửa của người đã nghỉ có ô này; kiểm tra trong `models/ho_so.py` (bắt buộc, không trước ngày vào, không tương lai, không trước ca hợp lệ cuối). Người đã nghỉ xác nhận giờ Ra được trong tháng làm cuối (cờ `xac_nhan_duoc`).
- Nhắc công tồn: `trong_ba_ngay_cuoi_thang`, `dem_cong_ton` (`models/sua_cong.py`), thêm mục `cong_ton` vào `/api/thong-bao/canh-bao`; `ThanhCanhBao.jsx` có nút "Mở Sửa công" (sang Xếp ca, `BieuDoGioLam.jsx` tự mở popup).
- `SPEC.md`: ghi các quyết định trên, thêm `ngay_lam_cuoi` và bảng `lich_su_nguong` vào mô hình dữ liệu.
- Test: file mới `tests/test_quyet_dinh_pm.py` (27 test, gồm 3 ngày cuối tháng 30 ngày, 31 ngày, tháng 2 và tháng 2 nhuận; lương lượt cũ không đổi khi đổi ngưỡng), thêm 1 test R-02 trong `test_quay.py`; sửa 2 test cũ theo luật mới. `.venv\Scripts\python -m pytest`: 167 đạt; `npx vite build` được.
- Thử giao diện trên bản sao database (đã xóa), giả ngày 29/12: thanh vàng hiện, nút "Mở Sửa công" mở đúng popup; hộp thoại Cho nghỉ báo lỗi khi ngày làm cuối trước ngày vào làm.
- Tự rà lại và sửa: API hồ sơ (`GET /api/nhan-vien/{id}`) thiếu `ngay_lam_cuoi`, mở Sửa từ popup hồ sơ sẽ mất ngày; đã thêm.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao lưu lịch sử ngưỡng (thêm dòng, không sửa) lại giữ được lương các tháng đã qua?
2. `calendar.monthrange` giúp tính "3 ngày cuối tháng" đúng cho tháng 2 năm nhuận thế nào?
3. Vì sao người đã nghỉ chỉ được xác nhận giờ Ra trong tháng của ngày làm cuối?

### Còn chưa hiểu
- ...

## 02/12/2026 (R-06: tháng cuối và ngày làm cuối theo ngày của giờ Ra)
### Đã làm
- Quyết định PM: luôn dùng ngày lịch của giờ Ra thực tế để xác định tháng cuối và ngày làm cuối, kể cả ca qua tháng / qua năm (vd 31/12 → 01/01 thì ngày làm cuối từ 01/01). Không cắt giờ, lương vẫn chia theo ngày. Chưa commit.
- `backend/models/sua_cong.py`: `_loi_xac_nhan_nv` so tháng của ngày Ra (trước đây là ngày Vào); `xac_nhan_ra` và cờ `xac_nhan_duoc` truyền ngày Ra.
- `backend/controllers/nhan_vien.py`: mốc kiểm tra ngày làm cuối là ngày của giờ Ra của lượt hợp lệ cuối (lượt chưa Ra dùng ngày Vào). `models/ho_so.py`: câu báo "Nhân viên có lượt chấm công Ra ngày …".
- `HopThoaiNghiViec.jsx`: câu hướng dẫn ghi rõ tính theo ngày Ra ca. `SPEC.md`: cập nhật quy tắc người đã nghỉ và dòng `ngay_lam_cuoi`.
- Test mới trong `tests/test_quyet_dinh_pm.py`: ca 30/11 → 01/12 và 31/12 → 01/01 (xác nhận được, lương chia đúng tháng/năm trước và sau xác nhận, thanh nhắc đếm đúng); ngày làm cuối 31/12 thì lượt Ra 01/01 bị chặn; kiểm tra ngày làm cuối qua tháng và qua năm; API dùng ngày Ra, lượt chưa Ra dùng ngày Vào. `.venv\Scripts\python -m pytest`: 173 đạt; `npx vite build` được.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao lượt Vào 31/12, Ra 01/01 lại tính là thuộc tháng 01 khi xét người đã nghỉ, nhưng lương vẫn có 2 giờ ở tháng 12?
2. `COALESCE(gio_ra, gio_vao)` trong câu SQL làm gì với lượt chưa có giờ Ra?

### Còn chưa hiểu
- ...

## 02/12/2026 (migration database thật + commit)
### Đã làm
- Người dùng cho phép: sao lưu `backend/cafe.db` thành `backend/cafe.backup-truoc-migration-r06-2026-12-02.db` (nội dung giống bản gốc), rồi chạy `.venv\Scripts\python -m core.db`. Có bảng `lich_su_nguong` (0 dòng, ngưỡng ra trễ vẫn 0) và cột `nhan_vien.ngay_lam_cuoi` (đang trống). Dữ liệu cũ giữ nguyên: 171 ca làm, 216 ca lịch, 3 lịch sử sửa; `cai_dat` chỉ thêm dòng `phut_mien_xac_nhan_ra = 0`.
- `.venv\Scripts\python -m pytest`: 173 đạt; `npx vite build` được. Khởi động lại backend cổng 8000.
- Commit `576d8c5` (45 file, không có file `*.db`, `.venv`, `node_modules`, bí mật). Chưa push. `backend/main.py` chỉ khác ký tự xuống dòng nên không vào commit.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Vì sao phải sao lưu database trước khi chạy migration?
2. `ALTER TABLE ... ADD COLUMN` giữ dữ liệu cũ thế nào?

### Còn chưa hiểu
- ...
