# Nghiệm thu ca bán hàng SmartCoffee

Ngày 29/11/2026, ca mẫu `CA2911-01` chạy trên bản sao ứng dụng với PHP dev-router và MariaDB riêng cho lượt thử. Có thể xem lại ca bằng tài khoản mẫu `thungan.01` trong lịch sử ca trên [bản demo cục bộ](http://127.0.0.1:38085/frontend/thu-ngan/) khi tiến trình còn chạy.

## Dựng lại dữ liệu mẫu

1. Dùng một bản sao dự án. Trong bản sao của `database/smartcoffee_v2.sql`, bỏ dòng `DROP DATABASE` và thay tên cơ sở dữ liệu ở hai dòng `CREATE DATABASE` và `USE` bằng cùng một tên mới, chưa tồn tại. Nhập bản SQL này vào MariaDB.
2. Trong bản sao ứng dụng, chép `backend/config/config.example.php` thành `backend/config/config.php`, đặt DSN trỏ đúng tên và cổng MariaDB vừa tạo. Chạy frontend và API cùng origin theo [hướng dẫn backend](../backend/README.md). Mở màn hình đăng nhập và dùng các tài khoản phát triển trong [README](../README.md).
3. Dữ liệu mẫu có sẵn ca, phiên bàn và món đang chờ. Trước khi chạy kịch bản, kết thúc ca mẫu, giải phóng bàn B01 và xử lý hàng chờ trên cơ sở dữ liệu thử. Ghi nhận số liệu trong ca mới mở để đối chiếu riêng.

## Kịch bản đã chạy

| Vai trò | Thao tác qua giao diện | Kết quả quan sát |
|---|---|---|
| Thu ngân | Mở ca với 100.000 đ, bán cà phê đen mang đi giá 28.000 đ, nhận 50.000 đ | Trả lại 22.000 đ, hóa đơn HD-2911-001 |
| Phục vụ | Gọi cà phê sữa và trà đào tại B01, áp voucher CAFE5 | Tổng món 77.000 đ, giảm 5.000 đ, thu tiền mặt 72.000 đ, hóa đơn HD-2911-002 |
| Pha chế và phục vụ | Hoàn tất ba món, giao hai món tại bàn | Hàng chờ pha chế hết món. Sau khi xử lý điều chỉnh, phục vụ trả B01 về trạng thái trống |
| Quản lý | Đổi cà phê sữa sang bạc xỉu, sau đó hủy bạc xỉu | Thu thêm 5.272 đ qua chuyển khoản, hoàn 38.000 đ tiền mặt. Thực thu của đơn còn 39.272 đ |
| Thu ngân | Mở tổng kết ca, xem lại HD-2911-002 và bấm in | Thấy hai hóa đơn. Chi tiết hóa đơn thể hiện điều chỉnh và lượt in tăng từ 0 lên 1 |

## Kết ca và in lại

API tổng kết sau khi kết ca trả về trạng thái `closed`. Tiền mặt dự kiến bằng 100.000 đ đầu ca + 100.000 đ thu tiền mặt − 38.000 đ hoàn = **162.000 đ**. Số tiền nhập để kết ca là **162.000 đ**, chênh lệch **0 đ**. Khoản chuyển khoản 5.272 đ được ghi riêng.

Lượt in đầu tiên thực hiện qua giao diện. Khi tiếp tục nghiệm thu, công cụ trình duyệt không truy cập được phiên cục bộ. Bước kết ca và lượt in lại được thực hiện qua API bằng tài khoản thu ngân trên cùng ca thử. Đọc lại tổng kết xác nhận HD-2911-002 có hai lượt yêu cầu in. Còn cần thao tác kết ca và in lại qua giao diện trình duyệt thông thường, sau đó kiểm tra bản giấy trên máy in nhiệt 80 mm.
