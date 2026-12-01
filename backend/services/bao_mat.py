"""
Chặn đoán mật khẩu chủ quán và cảnh báo cho chủ quán.

- Sai mật khẩu 5 lần liên tiếp thì tài khoản bị khóa 15 phút (áp dụng cho trang
  đăng nhập và form kích hoạt máy quầy). Trong lúc khóa, nhập đúng cũng bị từ chối.
  Máy đã đăng nhập từ trước (phiên còn hạn) vẫn dùng bình thường.
- Lúc bị khóa thì tạo cảnh báo xâm nhập (thanh đỏ ở trang quản lý) và "gửi email".
- Email CHƯA gửi thật: chỉ ghi ra log server, sau này thay bằng gửi thật.

Các hàm nhận `bay_gio` từ ngoài (đồng hồ máy chủ) để test được.
"""

import logging
from datetime import datetime

from services.auth import verify_value

SO_LAN_SAI_TOI_DA = 5
PHUT_KHOA = 15

# Log của uvicorn, hiện ngay trong cửa sổ chạy backend
log = logging.getLogger("uvicorn.error")


class TaiKhoanBiKhoa(Exception):
    """Tài khoản đang bị khóa đăng nhập. so_giay: số giây còn khóa."""

    def __init__(self, so_giay: int):
        super().__init__(f"Tài khoản tạm khóa, còn {so_giay} giây")
        self.so_giay = so_giay


def ghi_email(conn, noi_dung: str) -> None:
    """Chỗ gửi email cho chủ quán. Hiện chỉ ghi ra log (chưa gửi thật)."""
    row = conn.execute("SELECT gia_tri FROM cai_dat WHERE khoa = 'email_canh_bao'").fetchone()
    email = row["gia_tri"] if row and row["gia_tri"] else "(chưa cài email)"
    log.warning("EMAIL tới %s: %s", email, noi_dung)


def tao_thong_bao(conn, loai: str, noi_dung: str, bay_gio: datetime) -> None:
    """Thông báo cho chủ quán: hiện trên trang quản lý + ghi email. Không tự commit."""
    conn.execute(
        "INSERT INTO thong_bao (noi_dung, gui_cho, tao_luc, da_xem, loai) VALUES (?, 'chu_quan', ?, 0, ?)",
        (noi_dung, bay_gio.isoformat(), loai),
    )
    ghi_email(conn, noi_dung)


def kiem_tra_mat_khau(conn, ten_dang_nhap: str, mat_khau: str, bay_gio: datetime,
                      ip: str, nguon: str) -> int | None:
    """Trả về id tài khoản nếu đúng, None nếu sai tài khoản hoặc mật khẩu.
    Đang khóa (hoặc vừa sai đủ 5 lần) thì báo TaiKhoanBiKhoa.
    `nguon`: "đăng nhập" / "kích hoạt máy quầy", ghi vào cảnh báo."""
    row = conn.execute(
        "SELECT id, mat_khau_hash, sai_lien_tiep, khoa_den FROM tai_khoan WHERE ten_dang_nhap = ?",
        (ten_dang_nhap,),
    ).fetchone()
    if row is None:
        # Tên không tồn tại: không có gì để khóa; báo lỗi giống sai mật khẩu để không lộ tên thật
        return None

    giay = int(bay_gio.timestamp())
    if row["khoa_den"] > giay:
        raise TaiKhoanBiKhoa(row["khoa_den"] - giay)

    if verify_value(mat_khau, row["mat_khau_hash"]):
        conn.execute("UPDATE tai_khoan SET sai_lien_tiep = 0, khoa_den = 0 WHERE id = ?", (row["id"],))
        conn.commit()
        return row["id"]

    so_lan = row["sai_lien_tiep"] + 1
    if so_lan >= SO_LAN_SAI_TOI_DA:
        conn.execute("UPDATE tai_khoan SET sai_lien_tiep = 0, khoa_den = ? WHERE id = ?",
                     (giay + PHUT_KHOA * 60, row["id"]))
        tao_thong_bao(
            conn, "xam_nhap",
            f"Cảnh báo xâm nhập: tài khoản {ten_dang_nhap} bị nhập sai mật khẩu {SO_LAN_SAI_TOI_DA} lần "
            f"liên tiếp khi {nguon} (IP {ip}) lúc {bay_gio:%H:%M %d/%m/%Y}. "
            f"Tài khoản tạm khóa {PHUT_KHOA} phút. Nếu không phải bạn, hãy đổi mật khẩu.",
            bay_gio,
        )
        conn.commit()
        raise TaiKhoanBiKhoa(PHUT_KHOA * 60)

    conn.execute("UPDATE tai_khoan SET sai_lien_tiep = ? WHERE id = ?", (so_lan, row["id"]))
    conn.commit()
    return None
