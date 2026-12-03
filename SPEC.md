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
- Đưa lên internet cho khách thật. Repo GitHub public chỉ để chia sẻ mã nguồn và database demo; app chạy trên máy cá nhân (localhost, điện thoại cùng WiFi mở màn hình quầy qua LAN) bằng `setup.bat`, chưa triển khai phục vụ khách thật.

## Quyết định nghiệp vụ đã chốt

Lương bằng số phút làm được duyệt nhân đơn giá giờ. Quy tắc chấm công nhiều ca và xác nhận phần giờ ngoài lịch được cập nhật ngày 02/12/2026.

| Chủ đề | Quyết định v1 |
| --- | --- |
| Cách tính lương | Theo giờ: tổng phút làm được duyệt ÷ 60 × đơn giá giờ của từng nhân viên. Một lượt chấm công chỉ tự xác nhận nhiều ca trong ngày khi các ca đó liền nhau theo lịch, không có khoảng nghỉ chưa được xác nhận; nếu lượt chấm công phủ qua khoảng nghỉ giữa hai ca thì không tự xác nhận cả hai, phải yêu cầu nhân viên xác nhận giờ Ra/thời gian làm. Phần giờ Ra vượt quá ca lịch cuối cùng cũng cần xác nhận trước khi tính lương, trừ N phút đầu được miễn theo ngưỡng ra trễ miễn xác nhận (xem mục Sửa công). Đến sớm không tính trước giờ bắt đầu; vào trễ tính từ giờ Vào thật. Chấm công không khớp ca nào trong lịch thì không tính công (quy tắc cập nhật 02/12/2026) |
| Nguồn chấm công | Mã PIN 4 số trên thiết bị đặt ở quầy |
| Đi trễ, về sớm | Chỉ ghi nhận, không trừ tiền; ít giờ hơn thì tự ít lương hơn |
| Tăng ca | Chưa có ở v1 |
| Làm tròn giờ | Không làm tròn, tính theo phút thực tế |
| Ai xem bảng lương | Chỉ chủ quán; nhân viên chỉ xem giờ công và số tiền tạm tính tháng này của mình (ở màn hình quầy) |
| Đăng nhập | Chủ quán đăng nhập web bằng tài khoản + mật khẩu (lưu hash). Sai mật khẩu 5 lần liên tiếp thì tài khoản khóa 15 phút (cả trang đăng nhập và form kích hoạt máy quầy; máy đang đăng nhập vẫn dùng được), tạo cảnh báo xâm nhập (thanh đỏ + email; email hiện chỉ ghi log server, chưa gửi thật). Tên đăng nhập không tồn tại chỉ báo "Sai tài khoản hoặc mật khẩu". Nhân viên không đăng nhập web, chỉ dùng PIN ở màn hình quầy |
| Xóa dữ liệu | Nhân viên chưa có công: được xóa hẳn. Nhân viên đã có công: chỉ đánh dấu nghỉ việc. Ca làm: không xóa, chỉ hủy (da_huy), bắt buộc ghi lý do vào `lich_su_sua` |
| Quên bấm Ra ca | Chủ quán sửa tay; hệ thống ghi lại ai sửa, sửa lúc nào, lý do |
| Làm ngày lễ | Nhân hệ số lương lễ do chủ quán xác nhận; gợi ý 300% (sàn theo Điều 98 BLLĐ 2019); nhập dưới 300% vẫn lưu được nhưng phải hiện cảnh báo, chủ quán tick xác nhận đã hiểu rủi ro, hệ thống ghi lại; không cho dưới 100% |

## Chức năng chi tiết

Các màn hình nghiệp vụ do chủ quán dùng, trừ màn hình chấm công ở quầy.

**1. Quản lý nhân viên**

- Thêm, sửa, ngưng làm việc: họ tên, SĐT, vị trí, đơn giá giờ, số CCCD, địa chỉ, ngân hàng, số tài khoản. 4 trường sau được để trống; nếu nhập thì CCCD phải đúng 12 chữ số, số tài khoản chỉ gồm chữ số.
- Vị trí chọn từ danh sách cố định: Pha chế / Phục vụ / Thu ngân.
- Danh sách nhân viên có cột **Hồ sơ**: tag "Hoàn thành" khi đủ họ tên, SĐT, đơn giá, CCCD, địa chỉ, ngân hàng, số tài khoản; thiếu trường nào thì "Chưa hoàn thành". File không bắt buộc.
- Bấm vào một dòng thì mở popup **Hồ sơ nhân sự**: thông tin cá nhân, các trường còn thiếu, lịch sử đơn giá, lịch ca tuần này, file hồ sơ, nút Sửa.
- **File hồ sơ** (CCCD, hợp đồng lao động, bảo hiểm xã hội và các loại do chủ quán tạo): JPG, PNG, PDF, tối đa 10MB, kiểm tra cả nội dung file chứ không chỉ đuôi. Lưu ở `backend/uploads/` (không commit), tên file theo mã nhân viên + tên + loại + thời điểm, vd `nv07_nguyen-van-lan_cccd_20261201-013012.jpg`. Chỉ chủ quán đã đăng nhập mới xem được. Được xóa từng file; xóa hẳn nhân viên thì xóa luôn file của họ.
- Giờ công theo tháng xem ở biểu đồ "Giờ làm trong tháng" của trang Xếp ca (không còn cột ở danh sách nhân viên).
- Mã PIN 4 số do hệ thống tự sinh ngẫu nhiên khi thêm nhân viên, hiện cho chủ quán đúng một lần. Nhân viên quên PIN thì chủ quán cấp PIN mới ở trang Cài đặt.
- Nhân viên chưa có công thì được xóa hẳn. Nhân viên đã có công thì không xóa, chỉ đánh dấu nghỉ việc, để bảng lương cũ còn đúng.
- Mã PIN không trùng giữa hai nhân viên đang làm; lưu dạng mã hóa (hash), không lưu chữ thường.
- Đổi đơn giá giờ chỉ áp dụng từ ngày đổi trở đi.

**2. Chấm công bằng PIN (màn hình ở quầy)**

1. Nhân viên nhập PIN 4 số.
2. App hiện tên và một nút: **Vào ca** nếu đang ngoài ca, **Ra ca** nếu đang trong ca.
3. Bấm nút, app ghi giờ theo đồng hồ máy chủ, không theo điện thoại.
4. Sau khi nhập đúng PIN, nhân viên xem được: ca hôm nay (và giờ đã vào nếu đang trong ca), tổng giờ công tháng này, số tiền tạm tính tháng này, lịch ca tuần này của mình. Không thao tác 30 giây thì tự quay về bàn phím; sau khi Vào/Ra ca, thông báo hiện 5 giây.
5. Nhập sai PIN 5 lần liên tiếp (bất kỳ ai nhập) thì cả màn hình quầy bị khóa 5 phút. Trạng thái khóa lưu trong database; chủ quán mở khóa sớm được ở Cài đặt.
   - PIN là mã định danh: chỉ nhập PIN, không chọn tên; PIN không trùng giữa các nhân viên đang làm.
   - Màn hình quầy là trang riêng `/quay`, không cần đăng nhập chủ quán, không có link qua lại với trang quản lý.
   - Chỉ **máy quầy đã kích hoạt** mới chấm công được (backend kiểm tra). Máy chưa kích hoạt mở `/quay` chỉ thấy form: tài khoản chủ quán + mật khẩu + tên máy. Kích hoạt đúng thì máy nhận thẻ (cookie, backend chỉ lưu hash).
   - Máy giữ quyền đến khi chủ quán thu hồi (Cài đặt → Máy quầy → Thu hồi = xóa hẳn). Mỗi lần máy được dùng thì gia hạn 400 ngày (trình duyệt không giữ cookie lâu hơn); không dùng quá 400 ngày thì phải kích hoạt lại.
   - Máy còn ≤ N ngày là hết hạn (mặc định 30, chỉnh trong Cài đặt) thì báo chủ quán một lần: thanh vàng ở trang quản lý + email.
   - **Xin off:** nhập PIN xong, nhân viên bấm Xin off, chọn ngày bất kỳ trên lịch tháng, nhập lý do, gửi. Luật:
     - Phải xin trước ít nhất 3 ngày; mỗi tháng tối đa 2 ngày, tính theo tháng của ngày off (cả hai chỉnh trong Cài đặt).
     - Đơn Chờ duyệt / Đã duyệt thì tính lượt; Từ chối / Đã hủy thì trả lại lượt. Một người, một ngày chỉ có 1 đơn còn hiệu lực.
     - Nhân viên tự hủy được đơn đang Chờ duyệt; thấy trạng thái các đơn (kèm lý do từ chối) khi nhập PIN.
     - Nhân viên hủy được đơn Đã duyệt trước ngày off. Ca đã gỡ lúc duyệt mà còn thiếu người cùng vị trí (ít hơn số cần của ca mẫu; cần 0 người thì coi là đủ) thì tự xếp lại; đã đủ người thì không xếp lại, nhân viên thấy "ca đã có người thay". Báo chủ quán bằng thanh xanh + email.
     - Chủ quán duyệt ở card "Đơn xin nghỉ" trong trang Xếp ca; có đơn mới thì hiện thanh xanh ở trang quản lý (không gửi email). Từ chối bắt buộc ghi lý do.
     - Duyệt thì ca của người đó trong ngày off tự gỡ khỏi lịch (ghi lại ca đã gỡ trong đơn); sau đó không xếp được người đó vào ngày này nữa.
   - **Đổi ca (hoán đổi):** nhập PIN xong, nhân viên A bấm Đổi ca, chọn 1 ca của mình và 1 ca của B (trong 14 ngày tới), gửi đề nghị. B nhập PIN thấy đề nghị, bấm Đồng ý thì lịch đổi luôn (A nhận ca của B, B nhận ca của A); Từ chối thì thôi. Luật (kiểm tra cả lúc gửi và lúc B đồng ý):
     - Cùng vị trí, đều đang làm; cả 2 ca từ ngày mai trở đi; không nhận ca vào ngày mình đã được duyệt off; sau khi đổi không trùng giờ với ca khác của mỗi người.
     - Mỗi ca chỉ có 1 đề nghị đang chờ; A tự hủy được khi B chưa trả lời. Lịch thay đổi trước khi B đồng ý thì đề nghị hết hiệu lực.
     - Đổi thành công thì báo chủ quán bằng thanh xanh + email.
6. Chỉ bấm **Vào ca** được khi hôm đó nhân viên có ca trong lịch và đã tới giờ bắt đầu ca trừ số phút cho phép đến sớm (mặc định 15 phút, chỉnh trong Cài đặt). Sớm hơn thì báo "Chưa tới giờ ca"; không có ca hôm đó thì báo "Bạn không có ca hôm nay". Phần phút đến sớm không được tính công.
7. Bấm **Ra ca** trước giờ kết thúc ca thì app hỏi lại "ra sớm, chắc chưa?". Làm liền nhiều ca bằng một lần Vào (kể cả ca qua đêm nối ca sáng hôm sau) thì so với giờ kết thúc ca cuối của chuỗi ca liền nhau; giờ Ra thật và trạng thái về sớm vẫn ghi như thường (quyết định PM 02/12/2026).
8. Đang trong ca mà quá giờ kết thúc ca N giờ (mặc định 4, chỉnh trong Cài đặt) vẫn chưa Ra ca thì coi là quên Ra ca: màn hình hiện lại nút **Vào ca**, ca cũ nằm trong danh sách thiếu Ra ca để chủ quán sửa.

**3. Sửa công và bảng lương (chủ quán)**

- **Sửa công** không còn là trang riêng trên menu: card "Giờ làm trong tháng" (trang Xếp ca) có nút "Sửa công (số ca thiếu check in-out)" cạnh nút Bảng lương, bấm mở popup gồm 2 phần dưới đây. Sau mỗi lần sửa / thêm / hủy, biểu đồ giờ làm tự tải lại.
  - Phần "Ca thiếu check in-out": gồm ca theo lịch đã kết thúc nhưng chưa có bản ghi Vào và ca hợp lệ đã có Vào nhưng chưa có Ra; lọc theo tháng của ngày bắt đầu ca (mặc định Tất cả tháng, tiêu đề ghi tổng số ca thiếu). Chỉ coi ca theo lịch là đã diễn ra sau thời điểm kết thúc theo lịch, tính cả ca qua đêm. Ca chưa kết thúc không bị đánh dấu vắng/chưa Vào. Ca đã Vào nhưng còn trong ngưỡng chờ Ra (N giờ sau giờ kết thúc lịch) có nhãn "Đang trong ca". Hai trạng thái chưa Vào và thiếu Ra phải được phân biệt rõ.
  - Phần "Lịch sử ca": mọi ca theo lịch có giờ kết thúc đã qua trong tháng (kể cả khi chưa có giờ Vào/Ra), cùng các bản ghi chấm công hiện có không khớp với ca lịch; ca đã hủy hiện mờ. Ca lịch ghép với bản ghi chấm công theo cùng người, cùng ngày bắt đầu ca và thời gian giao nhau; một bản ghi không được hiển thị lặp lại. Chọn tháng bằng nút tháng trước / tháng này / tháng sau (mở lên theo tháng card Giờ làm đang xem), lọc theo ngày bằng ô chọn ngày trong tháng đó, nút "Tất cả" để xem cả tháng (mặc định Tất cả; đổi tháng thì về Tất cả); nút tháng, ô ngày và nút Tất cả nằm chung một hàng lọc. Các cột gồm nhân viên + ca theo lịch, giờ vào, giờ ra, nguồn, số giờ và trạng thái khi chưa có giờ công.
  - Mỗi ca trong 2 phần có Sửa / Hủy / Lịch sử (Lịch sử chỉ hiện khi ca đã từng được sửa).
  - Không có nút "+ Thêm ca tay" ở phần "Ca thiếu check in-out". Từ dòng ca trong Lịch sử ca, chủ quán nhập hoặc sửa giờ Vào, giờ Ra và lý do. Với ca lịch chưa có bản ghi chấm công, thao tác tạo bản ghi công gắn với nhân viên và thời gian thực tế chủ quán nhập; không tự lấy giờ lịch làm giờ công thực tế. Bản ghi mới dùng nguồn `sua_tay` và ghi lịch sử sửa như quy tắc hiện tại.
  - Một lượt Vào–Ra chỉ tự khớp nhiều ca lịch cùng nhân viên/ngày khi các ca liền nhau theo lịch (giờ kết thúc ca trước trùng giờ bắt đầu ca sau) và khoảng Vào–Ra phủ các ca đó. Ví dụ ca 06:00–12:00 và 12:00–18:00 với lượt chấm công 06:00–18:00 thì tự xác nhận cả hai ca, không tính trùng giờ. Ca liền nhau qua nửa đêm cũng được nối: ca Khuya 22:00–06:00 ngày 02/11 và ca Sáng 06:00–12:00 ngày 03/11, lượt 22:00–12:00 khớp cả hai ca, ca Sáng không bị "Chưa Vào". Ca ngày hôm sau có khoảng nghỉ ở giữa thì không nối, kể cả khi giờ Ra đã được xác nhận. Mỗi ca tính vào tháng của ngày bắt đầu ca đó (quyết định PM 02/12/2026).
  - Nếu lượt Vào–Ra phủ qua khoảng nghỉ chưa được xếp lịch giữa hai ca, không tự xác nhận cả hai ca. Trước khi chủ quán xác nhận: ca đầu được nhận công đến giờ kết thúc theo lịch; giờ làm thêm trong khoảng nghỉ chờ xác nhận; ca sau khoảng nghỉ vẫn hiện "Chưa Vào ca" nếu giờ Ra chưa tới giờ bắt đầu ca đó. Chủ quán xác minh với nhân viên rồi quyết định xác nhận giờ làm thêm và/hoặc ca sau. Ví dụ ca 06:00–12:00 và 18:00–22:00: lượt 06:00–14:00 tự tính ca 06:00–12:00, chờ xác nhận phần 12:00–14:00 là làm thêm; ca 18:00–22:00 vẫn chưa được xác nhận. Lượt 06:00–22:00 chờ xác nhận ca 18:00–22:00, còn khoảng nghỉ 12:00–18:00 không tự tính công.
  - Nếu giờ Ra thực tế vượt quá giờ kết thúc của ca lịch cuối cùng được khớp, hiển thị cảnh báo và yêu cầu xác nhận giờ Ra của ca cuối. Phần vượt lịch chỉ được tính lương sau khi xác nhận; trạng thái xác nhận phải được lưu và có dấu vết người xác nhận, thời điểm, cùng lý do. Trước khi xác nhận, chỉ tính phần giờ nằm trong ca lịch. Sửa giờ Ra sau khi xác nhận phải đưa phần vượt lịch về trạng thái chờ xác nhận lại. Chỉ sửa giờ Vào (giờ Ra giữ nguyên) thì giữ xác nhận giờ Ra, lần sửa vẫn ghi vào lịch sử sửa.
  - Ngưỡng ra trễ miễn xác nhận (N phút, cài đặt riêng `phut_mien_xac_nhan_ra`, chủ quán chỉnh trong Cài đặt, mặc định 0 = tắt; không dùng chung với ngưỡng đi trễ/về sớm Z): phần giờ Ra vượt ca cuối được tự khớp trong N phút đầu được tự tính lương, không cần xác nhận; chỉ phần vượt quá N phút chờ xác nhận, xác nhận xong mới tính. Ví dụ N = 15, ra trễ 10 phút: tự tính 10 phút, không chờ; ra trễ 40 phút: trước xác nhận tính 15 phút, chờ 25 phút; sau xác nhận tính đủ 40 phút. Ngưỡng áp dụng cả khi giờ Ra rơi vào khoảng nghỉ giữa hai ca (vd ca 06:00–12:00 và 18:00–22:00, lượt 06:00–14:00, N = 15: trước xác nhận tính 06:00–12:15, chờ 105 phút). Khi giờ Ra đã qua giờ bắt đầu ca sau khoảng nghỉ thì không áp dụng ngưỡng: vẫn phải xác nhận như trên và khoảng nghỉ không tự tính (lượt 06:00–22:00 trước xác nhận chỉ tính 06:00–12:00).
  - Ngưỡng ra trễ miễn xác nhận áp dụng theo giờ Vào: mỗi lượt chấm công dùng giá trị ngưỡng có hiệu lực tại giờ Vào của nó, nên đổi ngưỡng không làm đổi lương các lượt cũ. Mỗi lần đổi giá trị thì thêm một dòng vào `lich_su_nguong` (không sửa, không xóa dòng cũ); chưa có dòng nào thì ngưỡng là 0. `cai_dat` giữ giá trị đang dùng để hiện trong Cài đặt. API lưu ngưỡng không gửi trường `phut_mien_xac_nhan_ra` thì giữ giá trị đang lưu; gửi 0 là tắt; số âm bị chặn. Database chưa có bảng `lich_su_nguong` thì đọc coi ngưỡng là 0, còn đổi ngưỡng báo lỗi cần cập nhật database (quyết định PM 02/12/2026).
  - Card "Xác nhận giờ làm thêm" (trong popup Sửa công, giữa "Ca thiếu check in-out" và "Lịch sử ca"): các lượt chấm công hợp lệ có phần giờ Ra chờ xác nhận, mọi tháng, lọc theo tháng của ngày bắt đầu ca; mỗi dòng có Xác nhận Ra / Sửa / Hủy / Lịch sử. Xác nhận xong lượt đó rời card, vẫn hiện trong Lịch sử ca. Số trên nút "Sửa công" chỉ đếm ca thiếu check in-out.
  - Ca "Chưa Vào" đang bị một lượt chấm công khác phủ giờ (lượt chờ xác nhận giờ Ra, hoặc lượt chưa Ra) không có nút "Nhập giờ", thay bằng câu hướng dẫn xử lý ở lượt đó (vd "Lượt 06:00 03/12 → 22:00 03/12 đang phủ giờ ca này và chờ xác nhận giờ Ra: xác nhận ở card Xác nhận giờ làm thêm"). Gọi API nhập giờ trùng lượt đó thì câu báo lỗi cũng chỉ tới lượt đó.
  - Nhân viên đã nghỉ việc: vẫn được xác nhận giờ Ra còn chờ của các lượt có ngày lịch của giờ Ra thực tế nằm trong tháng của ngày làm cuối (`nhan_vien.ngay_lam_cuoi`, chủ quán nhập khi cho nghỉ việc), bất kể ca qua tháng hay qua năm: vd Vào 22:00 31/12, Ra 06:00 01/01 thì lượt thuộc tháng 01 và ngày làm cuối phải từ 01/01 trở đi. Không cắt giờ của ca; lương vẫn chia theo từng ngày như quy tắc hiện có. Ca ở tháng trước đó, hoặc người nghỉ chưa có ngày làm cuối, thì bị chặn kèm câu báo rõ. Không thêm quyền sửa, nhập mới hay hủy công cho người đã nghỉ (quyết định PM 02/12/2026).
  - Nhắc công tồn cuối tháng: trong đúng ba ngày cuối của mỗi tháng theo lịch (vd 28–30/11, 29–31/12, 26–28/02, năm nhuận 27–29/02), nếu còn lượt tồn thì trang quản lý hiện thanh vàng ghi số lượt và nút "Mở Sửa công" (sang trang Xếp ca, mở popup Sửa công). Lượt tồn tính cho mọi tháng, mọi nhân viên, chỉ gồm lượt chủ quán xử lý được: ca chưa Vào và ca thiếu Ra (không tính "Đang trong ca") của nhân viên đang làm, và lượt chờ xác nhận giờ Ra xác nhận được; ca chưa Vào đang bị lượt chờ xác nhận phủ giờ không đếm riêng. Thanh tính lại mỗi lần trang hỏi cảnh báo, không có nút "Đã xem", hết lượt tồn thì tự mất. Chỉ là nhắc nhở: không khóa tháng, không chặn thao tác, không có nút "Chốt công" (quyết định PM 02/12/2026).
- Luật sửa / thêm / hủy (backend kiểm tra): bắt buộc lý do; chỉ nhân viên đang làm (ca của người đã nghỉ không sửa, hủy hay thêm được; riêng xác nhận giờ Ra xem quy tắc người đã nghỉ ở trên); ca đã hủy không sửa, không khôi phục; giờ ra sau giờ vào, một ca không quá 24 giờ, không ở tương lai; không trùng giờ với ca hợp lệ khác của cùng nhân viên. Khi kiểm tra trùng, ca hợp lệ chưa có giờ Ra chỉ được coi là kéo dài tối đa 24 giờ tính từ giờ Vào, không kéo dài tới hiện tại nếu đã quá 24 giờ. Quy tắc 24 giờ này chỉ dùng để kiểm tra trùng, không tự suy ra giờ Ra hoặc giờ công/lương.
- Mọi lần sửa ghi lại: giờ cũ, giờ mới, ai sửa (tên đăng nhập chủ quán), lúc nào, lý do. Thêm ca tay ghi giờ cũ "(chưa có)"; hủy ca ghi giờ mới "Đã hủy". Nút Lịch sử mở popup các lần sửa của ca, mới nhất ở trên.
- Ca làm không xóa, chỉ hủy: chuyển trạng thái sang `da_huy`, bắt buộc nhập lý do, ghi vào `lich_su_sua`. Ca đã hủy không tính vào bảng lương, tổng giờ và danh sách ca thiếu Ra ca.
- Bảng lương theo tháng: không có trang riêng; mở bằng nút **Bảng lương** ở card "Giờ làm trong tháng" (trang Xếp ca), hiện dạng popup cho đúng tháng đang chọn, có nút **Xuất Excel** (`bang-luong-YYYY-MM.xlsx`, có dòng tổng).
  - Gồm mọi nhân viên có công trong tháng (kể cả đã nghỉ). Mỗi người một dòng: Mã NV (dạng `NV07`), họ tên, số CCCD, ngân hàng, số tài khoản, số ca, đơn giá, giờ công, giờ đêm, phụ cấp đêm, số tiền, số lần đi trễ, số ca thiếu Ra ca.
  - Chỉ ca hợp lệ có giờ Vào và giờ Ra mới được tính. Một lượt chấm công có thể xác nhận nhiều ca của cùng người, cùng ngày bắt đầu ca (hoặc ca ngày hôm sau nối liền qua nửa đêm) khi các ca liền nhau theo lịch và lượt Vào–Ra phủ các ca đó. Nếu lượt chấm công kết thúc trong khoảng nghỉ giữa ca: ca đầu được tính đến giờ kết thúc lịch; phần sau giờ kết thúc ca đầu chờ chủ quán xác minh với nhân viên và xác nhận là làm thêm mới tính lương; ca sau khoảng nghỉ chưa được tính nếu giờ Ra chưa tới giờ bắt đầu ca đó. Nếu giờ Ra vượt qua giờ bắt đầu ca sau, ca sau vẫn chờ xác nhận; sau khi xác nhận, chỉ giờ giao với ca đó được tính, khoảng nghỉ không tự tính. Ca thiếu Ra và chấm công ngoài lịch chỉ đếm (cột "Thiếu Ra ca", "Ngoài lịch"), chưa tính tiền. Thời gian không được tính trùng. Số ca đếm mỗi ca lịch được xác nhận một lần, đủ điều kiện giờ Vào/Ra và có ngày bắt đầu ca trong tháng.
  - Giờ tính công không gồm thời gian trước giờ bắt đầu ca hoặc khoảng nghỉ chưa được xác nhận. Vào trễ tính từ giờ Vào thật. Phần giờ Ra vượt ngoài giờ kết thúc ca lịch cuối cùng cần được xác nhận mới tính lương; trước xác nhận chỉ tính đến giờ kết thúc lịch. Giờ đêm và phụ cấp đêm tính trên phần thời gian được duyệt.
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

**5. Hồ sơ & tài liệu (chủ quán)**

- Có một trang riêng tên **Hồ sơ & tài liệu**.
- Trang đầu hiển thị nhân viên thành lưới các card nổi, bo góc mềm theo hướng giao diện tham khảo. Mỗi card có icon người dùng mặc định; bên dưới icon là họ tên và mã ID nhân viên đang có trong hệ thống. Chưa yêu cầu ảnh đại diện riêng.
- Có bộ lọc nhân viên theo mã ID; xóa nội dung lọc thì hiện lại toàn bộ nhân viên.
- Khi chủ quán thêm nhân sự ở trang Nhân sự, card của người đó tự xuất hiện trên trang Hồ sơ & tài liệu; không cần tạo card/thư mục thủ công.
- Bấm vào card nhân viên thì mở thư mục số của người đó. Đây là cách sắp xếp trên giao diện; file thật vẫn do backend quản lý trong `backend/uploads/`.
- Mỗi thư mục mặc định có các card tài liệu: **Hợp đồng lao động**, **CCCD**, **Bảo hiểm xã hội**. Không tạo card chung tên "Tài liệu khác".
- Khi đang mở thư mục của một nhân viên, chủ quán có thể tạo thêm card tài liệu và tự đặt tên loại giấy tờ. Card tự tạo thuộc thư mục nhân viên đó; thư mục nhân viên khác không bị thay đổi. Card liệt kê các file được tải vào loại đó.
- Mỗi card hiển thị lịch sử các lần tải/cập nhật, mới nhất ở trên và cũ dần xuống dưới. Mỗi lần tải lên tạo một mục cập nhật riêng, giữ lại file của lần đó; không ghi đè lần trước.
- Bấm một mục cập nhật sẽ mở popup chứa file được tải trong lần đó. Ảnh JPG/PNG được xem trực tiếp trong popup; PDF vẫn có thể tải xuống.
- Mỗi card có thao tác tải lên và xóa file theo quyền hiện có. Nếu một lần tải có nhiều file, chúng cùng nằm trong mục cập nhật đó.
- Tài liệu giữ định dạng JPG, PNG hoặc PDF, tối đa 10MB; backend kiểm tra nội dung file. Chỉ chủ quán đã đăng nhập được xem và thao tác.
- **Hướng giao diện cho card nội dung toàn app:** tham khảo ba ảnh PM gửi ngày 02/12/2026: bề mặt kính mờ trong suốt, bo góc mềm, viền sáng mảnh và bóng đổ nhiều lớp tạo cảm giác card nổi; bố cục thoáng, chữ vẫn rõ. Màu và chữ theo mục "Nhận diện ONE POINT" bên dưới (từ 03/12/2026 thay cho tông xanh xám cũ). Áp dụng cho card dùng để hiển thị nội dung trong toàn app, gồm trang Hồ sơ & tài liệu. Riêng trang Cài đặt, bỏ card lớn bao quanh nhóm; mỗi mục cài đặt hiển thị thành một card kính nổi riêng. Popup giữ nền đục và nổi trên các card. Giữ nguyên chức năng, không sao chép các mục chức năng của ứng dụng trong ảnh.
- **Sidebar và workspace:** tham khảo ảnh PM gửi ngày 03/12/2026. Sidebar là khối kính trong suốt nổi, dùng cùng phong cách card nội dung (nền mờ, viền sáng, bo góc, bóng mềm), có khoảng hở với mép trái. Trên máy tính, sidebar thu gọn rộng 56px chỉ còn icon hoặc mở rộng 180px hiện icon và tên mục; không ẩn hẳn. Chữ menu cỡ 13px, icon cỡ 18px. Mục đang chọn có khung Warm Beige bo góc dạng kính trong, viền sáng và bóng nhẹ tạo độ nổi; icon bên trong cũng có điểm nhấn nổi, nhưng vẫn dễ nhìn và phân biệt với mục chưa chọn. Cách nhấn chọn phải rõ ở cả trạng thái sidebar mở rộng và thu gọn. Chiều cao gần bằng chiều cao màn hình, chừa khoảng hở 12px phía trên và dưới; nếu menu dài hơn chiều cao khả dụng thì cuộn bên trong sidebar. Workspace là vùng nội dung chính rộng bên phải, chiếm phần lớn màn hình và có đủ chỗ để bố trí nhiều card/dữ liệu. Khi sidebar mở rộng, workspace tự co lại để chừa chỗ, không bị sidebar che. Giữ các chức năng điều hướng hiện có và cách dùng ngăn kéo trên điện thoại; không sao chép các mục chức năng trong ảnh.
- **Nhận diện ONE POINT (màu, font, cấp chữ):** theo PDF "Branding ONE POINT" người dùng gửi ngày 03/12/2026 (bản xem thử chỉ giữ ở máy, không đưa lên Git). Áp dụng cho toàn bộ giao diện; giữ bố cục kính mờ và mọi chức năng; không đổi tên app, không thêm logo.
  - **Bảng màu:** One Point Black `#000000`, Pure White `#fafafa`, Warm White `#f1eee7`, Coffee Brown `#614537`, Ink Blue Black `#232e30`, Warm Beige `#d4bfac`, Neutral Grey `#aaa9a5`. Tỉ lệ gợi ý trong PDF: Warm White 60%, Black 20%, Coffee Brown 10%, Ink Blue Black 5%, Warm Beige 3%, Neutral Grey 2%.
  - **Cách dùng màu:** nền trang Warm White; card kính nền Pure White trong suốt, bóng ngả Ink Blue Black; tiêu đề One Point Black; chữ thân Ink Blue Black; chữ phụ Ink Blue Black độ đậm 70% (Neutral Grey trên nền sáng quá nhạt, khó đọc); mọi nút chức năng (trên card, thanh công cụ, hàng lọc, câu hỏi mẫu, trong popup như Lưu / Gửi / Hủy / Đóng, các nút trong dòng như Duyệt / Từ chối, Thu hồi, Cho nghỉ, Nhập giờ, Xác nhận Ra, Hủy đơn / Đồng ý / Từ chối đổi ca ở màn hình quầy, và Sửa / Xóa theo từng dòng bảng ở Ca mẫu, Nhân sự, Sửa / Hủy ca trong bảng chấm công) dùng bề mặt kính trong suốt, viền sáng và bóng nhẹ tạo độ nổi: nút chính là kính tối One Point Black hơi trong, chữ Pure White; nút phụ là kính sáng Pure White trong, viền và chữ Coffee Brown; rê chuột chỉ đổi màu, không thêm hiệu ứng bóng riêng; nút Vào ca / Ra ca ở màn hình quầy giữ màu xanh lá / đỏ; nút icon nhỏ (☰ mở menu, thu gọn sidebar, xóa hội thoại, × bỏ người / bỏ file) giữ kiểu hiện tại; tin nhắn của chủ quán nền Coffee Brown; mục menu đang chọn Warm Beige; ngăn kéo menu điện thoại Ink Blue Black; viền, đường kẻ, nút bị tắt Neutral Grey; biểu đồ giờ: đã làm Coffee Brown, theo lịch Warm Beige; tag vị trí (trang Xếp ca) phải tách rõ khỏi nền card: Pha chế nền Coffee Brown, chữ Pure White; Phục vụ nền Pure White, viền và chữ Ink Blue Black; Thu ngân nền Warm Beige, viền Coffee Brown, chữ Ink Blue Black; thanh thông báo đơn off / đổi ca Coffee Brown. Các cặp chữ/nền chính đạt độ tương phản tối thiểu 4.5:1.
  - **Giữ ngoài bảng màu:** màu báo lỗi (đỏ), thành công (xanh lá), cảnh báo (vàng), nút Vào ca xanh lá / Ra ca đỏ ở màn hình quầy, và màu linh vật Moki.
  - **Font:** toàn bộ giao diện dùng Be Vietnam Pro (gói `@fontsource/be-vietnam-pro`, đóng gói cùng app, không cần mạng), kể cả tiêu đề H1, H2 (độ đậm 500), tiêu đề card, nút, bảng, chat và chú thích. Không dùng Gustavo (bản dùng thử, chưa có giấy phép đưa lên repo) và Lucida Bright (thiếu chữ tiếng Việt); không đưa file font, PDF branding hay thư mục `design-assets/` lên Git.
  - **Cấp chữ (cỡ / chiều cao dòng):** PDF ghi H1 60/75, H2 32/40, BODY 16/26, CAPTION 12/20, không ghi đơn vị. Trên web: H1 (tiêu đề trang đăng nhập, màn hình quầy) 40/50px trên máy tính, 28/35px trên màn hình ≤ 900px, Be Vietnam Pro Medium, giãn chữ −0,02em; H2 (tiêu đề card, "Moki") 24/30px, màn hẹp 20/25px, Be Vietnam Pro Medium; cấp phụ (tiêu đề hộp thoại, mục nhỏ, PDF không có) 16/26px Medium; BODY (tin nhắn chat, đoạn đọc dài) 16/26px Regular; chữ nhỏ (bảng, nút, ô nhập, menu) 14/22px Regular; CAPTION (chú thích, dòng mô tả phụ, đầu cột bảng) 12/20px Light, giãn chữ 0,06em (đầu cột bảng viết hoa dùng Medium cho rõ).
- **Quyền chia sẻ liên nhân viên/phòng ban hoặc link:** chưa đưa vào yêu cầu; mặc định giữ quyền chủ quán đã đăng nhập như quy tắc hiện tại. Cần chốt riêng nếu muốn mở rộng.
- **Chưa chốt trong phần này:** sửa tên hoặc xóa loại card đã tạo; thùng rác/khôi phục file đã xóa; nhật ký xem/tải; thống kê dung lượng; tìm kiếm nâng cao. Chỉ thêm khi chủ quán chốt yêu cầu.

## AI Dashboard

Trợ lý AI tên **Moki**, xưng "em", gọi chủ quán là "anh/chị". Chủ quán hỏi bằng lời; Moki chỉ được lấy số liệu qua tool đọc, rồi trả lời ngắn trong chat (chữ hiện dần) và hiện bảng hay biểu đồ ở workspace.

**Bố cục:** chat bên trái, workspace bên phải; mục "Dashboard AI" nằm đầu menu. Workspace là một card nền lớn; mỗi kết quả bảng hoặc biểu đồ từ Moki hiển thị thành một card dữ liệu riêng bên trong và các card tự xếp gọn trong khung, không kéo thả. Có thể giữ tối đa 3 card dữ liệu cùng lúc. Mỗi card có nút xóa riêng; không tự ghi đè card cũ. Khi đã đủ 3 card, phải xóa một card trước khi thêm kết quả thứ tư; nếu chưa xóa thì báo cần xóa card trước và không thêm card mới. Xóa card chỉ bỏ card khỏi workspace, không xóa tin nhắn trong lịch sử chat. Chưa có bảng hoặc biểu đồ thì không hiện khung workspace trống; khi Moki trả về bảng hoặc biểu đồ, workspace trượt vào từ bên phải. Workspace có nút thu gọn; khi thu gọn hoặc chưa có card nào, khung chat giãn hết chiều rộng còn lại sau sidebar, và đầu khung chat có nút mở lại workspace. Đang thu gọn mà Moki trả về kết quả mới thì workspace tự mở ra. Khi tải lại trang (F5), workspace khởi động ở trạng thái thu gọn; tối đa 3 card trước đó được khôi phục từ kết quả đã lưu trong lịch sử chat, gọi lại tool tương ứng để cập nhật số liệu mới, và có thể mở lại. Màn hình hẹp: workspace nằm dưới chat, không trượt ngang. Lịch sử chat lưu trong database (bảng `tin_nhan_ai`), chỉ một hội thoại chung, có nút Xóa hội thoại; mỗi lần hỏi chỉ lấy 20 tin gần nhất (tin cũ hơn vẫn hiện trên màn hình); trong 20 tin đó chỉ gửi cho Moki các câu hỏi cũ của chủ quán, gộp thành 1 tin ghi rõ "chỉ để hiểu ngữ cảnh, không trả lời lại", kèm câu hỏi hiện tại; không gửi câu trả lời cũ của Moki (thử với qwen3:8b: gửi kèm câu trả lời cũ thì Moki chép số cũ, không gọi tool).

**Giao diện chat:** bỏ card lớn bao quanh toàn bộ khung chat. Giữ vùng hội thoại bên trái; mỗi tin nhắn của chủ quán và mỗi câu trả lời của Moki hiển thị trong một card kính nổi riêng, có phân biệt người gửi và dễ đọc. Card tin nhắn của chủ quán dùng Coffee Brown nhạt và trong suốt hơn để nền phía sau lộ rõ, có viền sáng dễ thấy. Ô nhập là một hộp chữ riêng, bo góc và có hiệu ứng kính nổi, đặt ở cuối vùng chat để luôn dễ dùng; danh sách tin nhắn cuộn phía trên ô nhập. Giữ nút gửi, cách Enter gửi / Shift+Enter xuống dòng, xóa hội thoại, hiệu ứng chữ hiện dần và các hành vi hiện có. Không thêm model selector hay đính kèm.

**Hình Moki:** linh vật blob xanh (thiết kế người dùng gửi, bản animation v0.2), là một component React; hình SVG viết một lần, animation CSS để file riêng. Có 4 trạng thái: nghỉ (idle), cười (happy), suy nghĩ (thinking), làm việc (working). Hình 40px cạnh chữ "Moki" ở đầu khung chat, luôn hiện; khi chưa có tin nhắn thêm hình 160px phía trên "Thử hỏi:" (trạng thái nghỉ). Hình ở đầu chat đổi theo trạng thái đang có của chat, không thêm trạng thái nghiệp vụ hay đổi API: suy nghĩ khi đang chờ phản hồi đầu tiên; làm việc khi Moki đang gọi công cụ hoặc đang hiện dần câu trả lời; cười 2 giây sau khi trả lời thành công (trả lỗi thì không cười); còn lại là nghỉ. Máy bật chế độ giảm chuyển động thì tắt animation, hình vẫn đổi theo trạng thái.

**Câu hỏi mẫu:** khung chat còn trống thì hiện vài nút câu hỏi mẫu (vd "Tổng lương tháng trước bao nhiêu?"), bấm vào là gửi luôn.

**Cách trả lời:** câu hỏi đơn giản (mấy nhân viên, ngoài phạm vi) trả lời ngắn 1–2 câu. Câu hỏi tổng hợp (giờ công, lương, lịch tuần, đi trễ, quên ra ca) trả lời dạng báo cáo khoảng 10 dòng, 3 phần: một câu kết luận → **Số liệu chính** (đã làm / dự kiến theo lịch, top 3; lịch tuần thì tổng lỗi và số lỗi từng loại) → **Cần chú ý** (ai có ca mà không bấm Vào ca, chưa bấm Ra ca, đi trễ...). Các con số tổng, top 3 và danh sách cần chú ý do code tính sẵn trong phần `tom_tat` của tool; Moki chỉ đọc lại, không tự cộng hay xếp hạng.

**File:** `backend/services/ai/ket_noi_llm.py` (gọi Ollama; đổi sang LLM cloud chỉ sửa file này), `backend/services/ai/cong_cu_ai.py` (8 tool chỉ đọc), `backend/services/ai/tro_ly_ai.py` (lời dặn + vòng lặp tool, tối đa 3 lượt), `backend/controllers/ai.py` (các API `/api/ai/*`), `frontend/src/pages/Dashboard.jsx` (khung chat), `frontend/src/components/moki/` (Workspace + 5 component bảng/biểu đồ).

**Tool v1 (chỉ đọc)**

| Tool | Tham số | Workspace hiện | Ví dụ câu hỏi |
| --- | --- | --- | --- |
| `danh_sach_nhan_vien` | trạng thái (đang làm / nghỉ), vị trí, tên nhân viên (đều tuỳ chọn) | Bảng nhân viên + cột Hồ sơ (đủ / thiếu mục nào) | Quán đang có mấy nhân viên? Ai chưa hoàn thành hồ sơ? Ai làm lâu nhất? (code tìm sẵn người vào làm sớm nhất) |
| `cham_cong` | nhân viên (tuỳ chọn), từ ngày, đến ngày | Bảng ca làm | Tuần này Lan làm những ca nào? |
| `tong_gio_cong` | tháng | Biểu đồ cột giờ theo nhân viên | Tháng này ai làm nhiều giờ nhất? |
| `ca_chua_ra` | từ ngày, đến ngày (tuỳ chọn, lọc theo ngày vào ca) | Bảng ca thiếu Ra ca | Có ai quên bấm ra ca không? |
| `ca_chua_vao` | từ ngày, đến ngày (tuỳ chọn, lọc theo ngày bắt đầu ca) | Bảng ca thiếu check-in | Hôm qua có ai có lịch nhưng chưa bấm Vào không? |
| `bang_luong` | tháng | Bảng lương + nút Xuất Excel | Tổng lương tháng 11 bao nhiêu? |
| `kiem_tra_lich` | tuần (chỉ 1 tuần): `tuan_nay`, `tuan_truoc` hoặc một ngày trong tuần; code tự tính thứ Hai – Chủ nhật | Danh sách lỗi lịch + tổng lương ước tính | Lịch tuần này có vấn đề gì? |
| `di_tre` | từ ngày, đến ngày | Bảng ca làm (cột Trạng thái ghi số phút trễ) | Tháng 11 có bao nhiêu nhân viên đi trễ? |

**Cách AI trả về workspace:** tool trả JSON dạng `{component, data}`; frontend chỉ vẽ component có trong danh mục (`EmployeeTable`, `ShiftTable`, `HoursChart`, `PayrollTable`, `ScheduleCheck`). Tên lạ thì hiện lỗi, không vẽ gì.

**Luật chống bịa**

- Mọi con số trong câu trả lời phải lấy từ kết quả tool của lượt đó.
- Code chặn bịa số: Moki trả lời mà chưa gọi tool thì giữ câu đó lại (chủ quán không thấy) và nhắc Moki gọi tool 1 lần; nhắc rồi vẫn không gọi tool mà câu trả lời có con số không nằm trong câu hỏi thì thay bằng câu "em chưa lấy được số liệu, anh/chị hỏi lại rõ hơn".
- Câu hỏi ngoài phạm vi (doanh thu, kho, thuế) thì nói rõ v1 chưa có dữ liệu này.
- Không nói "em sẽ kiểm tra" rồi dừng; cần dữ liệu thì gọi tool ngay trong lượt.
- Tool `bang_luong` kiểm tra quyền chủ quán trong code backend, không dựa vào lời dặn.
- Moki chỉ xem dữ liệu, không thêm, sửa, xóa được. Được nhờ thêm/sửa/xóa thì nói chưa làm được và chỉ trang để chủ quán tự làm. Câu trả lời có "em đã thêm / đã sửa / đã xóa / đã cập nhật..." thì code backend thay bằng câu báo chưa làm được.
- Model gửi tham số mà tool không nhận thì code bỏ qua tham số đó và báo lại cho model "kết quả KHÔNG lọc theo ..."; workspace chỉ ghi các tham số thật sự đã dùng.
- Bộ lọc vị trí / tên nhân viên mà câu hỏi (kể cả các câu hỏi trước trong ngữ cảnh) không hề nhắc tới thì code bỏ đi trước khi chạy tool (vd hỏi "đơn giá cao nhất" mà model tự lọc thu ngân).
- Moki chỉ biết hồ sơ còn thiếu mục nào (vd "Số CCCD"), không được xem số điện thoại, CCCD, địa chỉ, số tài khoản; hỏi thì chỉ sang trang Nhân viên.
- File hồ sơ: Moki chỉ biết SỐ file từng loại của mỗi người (CCCD công chứng, hợp đồng lao động, khác) và danh sách ai chưa có file CCCD công chứng / hợp đồng (code tính sẵn), không biết tên hay nội dung file. File tách riêng với "hồ sơ còn thiếu mục nào" và không ảnh hưởng tag Hoàn thành.
- Từ 2 nghĩa thì code hỏi lại, không nhờ model đoán: câu hỏi có "CCCD" mà không nói rõ "số CCCD" hay "file / công chứng / ảnh / PDF" thì Moki hỏi lại "Anh/chị hỏi số CCCD (ô nhập trong hồ sơ) hay file CCCD công chứng (ảnh/PDF tải lên)?". Chủ quán đáp "số" / "file" / "cả hai" thì code đổi thành câu hỏi rõ rồi mới gửi Moki. Danh sách từ 2 nghĩa nằm trong code (`TU_MO_HO`), hiện có 4 từ: "CCCD" (số hay file công chứng), "lương" khi không nói tháng / giờ (đơn giá theo giờ hay tổng lương tháng), "nghỉ" khi không nói rõ (đã nghỉ việc hay vắng ca), "giấy tờ" (các mục thông tin hay file). Câu hỏi lại được đánh dấu (cột `hoi_lai`); câu chủ quán đáp ngay sau đó được ghép với câu hỏi gốc rồi mới gửi Moki. Không dùng bước để model tự xét câu hỏi rõ chưa: thử với qwen3:8b thì hỏi thừa khoảng 1/3 câu đã rõ hoặc bỏ sót câu mơ hồ. Gặp từ 2 nghĩa mới thì thêm vào danh sách.
- Câu hứa suông kiểu "em xin kiểm tra... / em sẽ xem..." (Moki không làm thêm gì sau khi trả lời) thì code bỏ câu đó khỏi câu trả lời.
- Moki không nói "em nhận được / em chưa nhận" giấy tờ; nói theo dữ liệu, vd "chưa ai có file CCCD công chứng trong hồ sơ".

## Mô hình dữ liệu

Các bảng dưới đây đủ cho v1; bảng lương được tính từ ca làm, không lưu riêng.

**Database đi kèm repo:** `backend/cafe.db` được commit nguyên trạng để người clone có sẵn dữ liệu chạy thử. Toàn bộ là **dữ liệu demo giả** (PM xác nhận ngày 03/12/2026): nhân viên, lịch, chấm công, chat và tài khoản demo `admin01` / `123456`; không có dữ liệu thật của quán. File được đưa lên nguyên trạng, kể cả các dòng trong `phien_dang_nhap` (phiên đăng nhập demo lúc phát triển). Không dùng file này làm database thật; dùng thật phải tạo database mới và đổi mật khẩu. `setup.bat` chỉ lấy lại bản đã commit khi máy chưa có `backend/cafe.db`, không bao giờ ghi đè file đang có. Các file backup và database khác vẫn không commit.

| Bảng | Trường chính | Ghi chú |
| --- | --- | --- |
| `tai_khoan` | id, ten_dang_nhap, mat_khau_hash, sai_lien_tiep, khoa_den | Tài khoản chủ quán; mật khẩu lưu hash. Dữ liệu giả tạo sẵn `admin01` / `123456`: chỉ dùng cho demo, dùng thật phải đổi mật khẩu |
| `nhan_vien` | id, ho_ten, sdt, vi_tri (pha_che / phuc_vu / thu_ngan), pin_hash, trang_thai (dang_lam / nghi), ngay_vao, ngay_lam_cuoi, so_cccd, dia_chi, ngan_hang, so_tai_khoan | PIN lưu dạng hash; 4 trường hồ sơ được để trống; `ngay_lam_cuoi` bắt buộc khi cho nghỉ việc (không trước ngày vào, không ở tương lai, không trước ngày của giờ Ra thực tế của lượt hợp lệ cuối cùng; lượt chưa có giờ Ra thì dùng ngày Vào), xóa khi quay lại đang làm |
| `loai_tai_lieu` | id, nhan_vien_id (trống với loại mặc định), ten, thu_tu | Ba loại mặc định dùng cho mọi nhân viên: Hợp đồng lao động, CCCD, Bảo hiểm xã hội; loại do chủ quán tạo gắn với một nhân viên cụ thể |
| `ho_so_cap_nhat` | id, nhan_vien_id, loai_tai_lieu_id, cap_nhat_luc | Một lần tải lên trong một card; dùng để nhóm file cùng lần và sắp xếp lịch sử mới nhất trước |
| `ho_so_file` | id, ho_so_cap_nhat_id, ten_goc, ten_luu | File thật nằm ở `backend/uploads/<ten_luu>`; mỗi file thuộc một lần cập nhật |
| `don_gia` | id, nhan_vien_id, gia_gio (VNĐ), ap_dung_tu | Giữ lịch sử đổi giá; ca tính theo giá đang áp dụng ngày đó |
| `ca_lam` | id, nhan_vien_id, gio_vao, gio_ra (có thể trống), nguon (pin / sua_tay / file / may), trang_thai (hop_le / da_huy) | `nguon` để sau này thêm file và máy K20 mà không đổi bảng |
| `lich_su_sua` | id, ca_lam_id, gia_tri_cu, gia_tri_moi, nguoi_sua, thoi_diem, ly_do | Ghi mọi lần sửa công |
| ngay_le | id, ngay, ten_le, nam | Cập nhật mỗi năm theo lịch Nhà nước công bố; không viết cứng trong code |
| he_so_le | id, ngay, nhan_vien_id (tuỳ chọn), he_so (%), xac_nhan_rui_ro, nguoi_xac_nhan, thoi_diem | he_so >= 100; dưới 300 bắt buộc xac_nhan_rui_ro = true; chỉ lưu sau khi chủ quán bấm Xác nhận |
| thong_bao | id, noi_dung, gui_cho (chu_quan / nhan_vien), tao_luc, da_xem, loai (xam_nhap / may_het_han / trống) | Nhân viên thấy khi nhập PIN ở màn hình quầy; chủ quán thấy cảnh báo `xam_nhap` (thanh đỏ) và `may_het_han` (thanh vàng) ở trang quản lý |
| `may_quay` | id, ten_may, ma_the_hash, kich_hoat_luc, lan_dung_cuoi, da_bao_het_han | Máy quầy đã kích hoạt; thẻ chỉ lưu hash |
| `don_off` | id, nhan_vien_id, ngay, ly_do, trang_thai (cho_duyet / da_duyet / tu_choi / da_huy), ly_do_tu_choi, tao_luc, xu_ly_luc, ca_da_go, ca_da_go_id | Đơn xin off; thanh xanh ở trang quản lý dùng `thong_bao` loại `don_off` |
| `doi_ca` | id, nguoi_gui_id, lich_ca_gui_id, nguoi_nhan_id, lich_ca_nhan_id, mo_ta, trang_thai (cho_tra_loi / dong_y / tu_choi / da_huy / het_hieu_luc), tao_luc, xu_ly_luc | Đề nghị đổi ca; đổi xong báo chủ quán bằng `thong_bao` loại `doi_ca` |
| `ca_mau` | id, ten, gio_bat_dau, gio_ket_thuc, can_pha_che, can_phuc_vu, can_thu_ngan | Ca mẫu chủ quán khai trong Cài đặt |
| `lich_ca` | id, ngay, ca_mau_id, nhan_vien_id | Một dòng = một người được xếp vào một ca của một ngày |
| `cai_dat` | khoa, gia_tri | Lưu ngưỡng kiểm tra lịch (X, Y, Z), mức phụ cấp đêm (`phu_cap_dem`, %), ngưỡng chấm công (`phut_vao_som`, `gio_qua_han_ra_ca`, `phut_mien_xac_nhan_ra`), trạng thái khóa màn hình quầy (`pin_sai_lien_tiep`, `pin_khoa_den`), số ngày báo máy quầy sắp hết hạn (`ngay_bao_het_han_may`), luật xin off (`so_ngay_off_thang`, `ngay_bao_truoc_off`) và email nhận cảnh báo (`email_canh_bao`) |
| `lich_su_nguong` | id, khoa, gia_tri, hieu_luc_tu | Lịch sử ngưỡng áp dụng theo giờ Vào (hiện có `phut_mien_xac_nhan_ra`); chỉ thêm dòng khi giá trị đổi, không sửa / xóa |
| `xac_nhan_phu_cap_dem` | id, muc, nguoi_xac_nhan, thoi_diem | Ghi lại mỗi lần đặt phụ cấp đêm dưới 30% |
| `tin_nhan_ai` | id, vai_tro (user / assistant), noi_dung, workspace (JSON: tool + tham số + component), tao_luc, hoi_lai (1 = câu Moki hỏi lại) | Hội thoại chung với Moki; F5 thì gọi lại tool đã lưu để lấy số mới |

Thời gian lưu theo múi giờ Việt Nam (UTC+7). Tiền lưu số nguyên VNĐ, làm tròn đến đồng khi tính thành tiền.

## Kiến trúc kỹ thuật

Backend Python (FastAPI) là trung tâm: giao diện React gọi API, lõi AI chỉ đọc dữ liệu qua tool, SQLite lưu trữ, Ollama chạy model trên laptop (qwen3:8b, tắt thinking).

Trang **Cài đặt** chia 3 tab (mặc định tab đầu): **Ca làm & lương** (Ca mẫu, Ngưỡng lịch & chấm công, Phụ cấp làm đêm) · **Màn hình quầy** (Máy quầy, Khóa màn hình quầy, Cấp PIN mới) · **Tài khoản & bảo mật** (Đổi mật khẩu, Email cảnh báo). Mỗi mục cài đặt hiển thị thành card kính nổi riêng, không bọc chung trong một card lớn.

```
[Màn hình quầy: nhập PIN]   [Trang chủ quán: Nhân sự · Xếp ca (kèm popup Bảng lương, popup Sửa công) · Dashboard AI]
        |                              |                         |
        v                              v                         v
+------------------------ Backend Python (FastAPI) ----------------------------+
| [Nguồn chấm công] ---> [API nghiệp vụ (kiểm tra quyền)] <--- [Lõi AI Moki]           |
+--------------------------------------------------------------------------------+
        ^                              |                         |
        :                              v                         v
[Máy ZKTeco K20 (sau)]             [SQLite]            [Ollama · qwen3:8b]
```

Lõi AI gọi các hàm của API nghiệp vụ chứ không truy vấn database, nên quyền xem lương được kiểm tra ở một chỗ. Nguồn chấm công tách riêng, nên thêm nhập file hay máy K20 sau này không đổi bảng `ca_lam` hay cách tính lương.

Stack đề xuất: React (Vite), FastAPI, SQLite, Ollama qwen3:8b (tắt thinking), openpyxl để xuất Excel.

## Kế hoạch các bước

Các bước làm tuần tự; xong tiêu chí của bước này mới qua bước sau. Theo quyết định ngày 02/12/2026, DMS được đưa vào trước chạy thử/demo. Ước lượng cũ 5–7 tuần chưa tính phần DMS mới.

1. **Dựng khung + dữ liệu giả.** FastAPI + SQLite + React (Vite); script tạo 6 nhân viên, 30 ngày ca làm và tài khoản chủ quán demo `admin01`.
   - Xong khi: mở trang thấy danh sách nhân viên lấy từ API.
2. **Đăng nhập chủ quán + quản lý nhân viên + đơn giá.** Làm màn hình đăng nhập trước.
   - Xong khi: đăng nhập bằng `admin01` được, sai mật khẩu bị từ chối; chưa đăng nhập thì API quản lý trả lỗi; thêm, sửa, cho nghỉ việc và đổi đơn giá qua giao diện; PIN trùng bị chặn.
3. **Xếp ca + kiểm tra lịch.** Vị trí cố định, ca mẫu và ngưỡng trong Cài đặt, trang lịch tuần, nút Kiểm tra lịch với 5 mục kiểm tra. Dữ liệu giả thêm lịch ca 30 ngày để thử phần so với chấm công.
   - Xong khi: xếp được lịch tuần; cố tình tạo đủ 5 loại lỗi thì mỗi loại đều được báo; tổng lương ước tính khớp cách tính tay.
4. **Chấm công PIN.**
   - Xong khi: trên điện thoại cùng WiFi, nhập PIN vào ca rồi ra ca, giờ ghi đúng; sai 5 lần thì màn hình quầy bị khóa 5 phút, chủ quán mở khóa được; máy chưa kích hoạt không chấm công được, thu hồi máy thì máy đó bị chặn; chủ quán sai mật khẩu 5 lần thì tài khoản khóa 15 phút và có cảnh báo; nhân viên thấy lịch ca tuần này của mình; nhân viên xin off được đúng luật, chủ quán duyệt thì ca ngày đó tự gỡ, nhân viên hủy đơn đã duyệt thì ca được xếp lại nếu còn thiếu người; hai nhân viên cùng vị trí đổi ca được khi người kia đồng ý; không có ca hôm đó hoặc chưa tới giờ ca (trừ số phút cho phép đến sớm) thì không vào ca được.
5. **Sửa công + lịch sử sửa.**
   - Xong khi: ca thiếu Ra ca hiện ra; sửa xong thì lịch sử có đủ giờ cũ, giờ mới, người sửa, lý do.
6. **Bảng lương + xuất Excel.** Giờ làm trong khoảng 22h–6h được trả thêm phụ cấp đêm (mặc định 30%, Điều 98 BLLĐ 2019). Làm trước bước 4–5 theo yêu cầu của Hùng (01/12/2026); dữ liệu chấm công tạm lấy từ dữ liệu giả.
   - Xong khi: tổng lương của 2 nhân viên khớp với cách tính tay; file .xlsx mở được; có test pytest cho ca đêm (phần giờ 22h–6h cộng 30%).
7. **AI Dashboard (trợ lý Moki).** Viết mới trong project này phần gọi LLM và vòng lặp tool, thêm 8 tool và 5 component workspace.
   - Xong khi: 6 câu ví dụ ở bảng tool trả lời đúng số; hỏi "lịch tuần này có vấn đề gì?" thì AI nêu đúng các lỗi; hỏi doanh thu thì AI nói chưa có dữ liệu.
8. **Hồ sơ & tài liệu (DMS).** Tạo trang riêng hiển thị icon nhân viên, mở thư mục số và quản lý tài liệu bằng card Hợp đồng lao động, CCCD, Bảo hiểm xã hội cùng các loại do chủ quán tự tạo; không có card "Tài liệu khác". Dùng React, FastAPI, SQLite và cách đăng nhập hiện có.
   - Xong khi: chủ quán thấy lưới card nổi bo góc, mỗi card có icon người dùng và tên + ID bên dưới; lọc được nhân viên theo ID và xóa lọc để hiện lại toàn bộ; thêm nhân viên ở trang Nhân sự thì card tự xuất hiện; bấm card mở đúng thư mục của người đó; ba card mặc định hiển thị; chủ quán tạo được card mới trong thư mục đang mở và card chỉ xuất hiện ở nhân viên đó; lịch sử cập nhật xếp mới nhất trước; bấm một mục mở popup đúng file của lần cập nhật đó; ảnh JPG/PNG xem trực tiếp được; PDF tải xuống được; xóa file theo quyền; file của người này không lẫn sang người khác.
9. **Chạy thử + demo.**
   - Xong khi: một người không biết code làm trọn luồng xếp ca → vào ca → ra ca → hỏi AI → xuất lương mà không cần hướng dẫn.

**Bước 10 (sau khi 9 bước lõi chạy ổn): AI nhắc ngày lễ**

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
| AI chạy local chỉ demo được trên laptop | Giữ `ket_noi_llm.py` tách riêng để sau này đổi sang LLM cloud |
| Dữ liệu lương là thông tin nhạy cảm | Chỉ chủ quán xem; API key và mật khẩu để trong `.env`, không commit |

**Để sau v1:** nhập file chấm công từ USB, kết nối máy ZKTeco K20 qua mạng LAN (thư viện pyzk), ca làm cố định và đi trễ, tăng ca, bảo hiểm và thuế, nhiều chi nhánh, đưa lên internet.
