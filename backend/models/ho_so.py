"""
Hồ sơ nhân viên: xét hồ sơ đủ hay thiếu, kiểm tra thông tin nhập và file tải lên.
Phần đầu là hàm "thuần" (không đọc DB) để dễ test, xem test_ho_so.py; cuối file có ds_nhan_vien đọc DB.
"""

import sqlite3
import unicodedata
from datetime import date, datetime
from pathlib import Path

THU_MUC_FILE = Path(__file__).parent.parent / "uploads"
DUNG_LUONG_TOI_DA = 10 * 1024 * 1024  # 10MB

LOAI_FILE = {"cccd": "CCCD công chứng", "hop_dong": "Hợp đồng lao động", "khac": "Khác"}

# Trường phải có để hồ sơ "Hoàn thành": tên cột -> tên hiện trên giao diện
TRUONG_BAT_BUOC = {
    "ho_ten": "Họ tên",
    "sdt": "SĐT",
    "gia_gio": "Đơn giá",
    "so_cccd": "Số CCCD",
    "dia_chi": "Địa chỉ",
    "ngan_hang": "Ngân hàng",
    "so_tai_khoan": "Số tài khoản",
}

# Đuôi file cho phép -> vài byte đầu file thật phải có (chống đổi đuôi file khác thành .jpg)
DAU_FILE = {
    ".jpg": b"\xff\xd8\xff",
    ".jpeg": b"\xff\xd8\xff",
    ".png": b"\x89PNG",
    ".pdf": b"%PDF",
}


def truong_thieu(nv: dict) -> list:
    """Danh sách tên các trường còn trống. Rỗng = hồ sơ hoàn thành."""
    return [ten for khoa, ten in TRUONG_BAT_BUOC.items() if not str(nv.get(khoa) or "").strip()]


def kiem_tra_thong_tin(so_cccd: str, so_tai_khoan: str) -> None:
    """Được để trống; nếu nhập thì CCCD phải đúng 12 chữ số, số tài khoản chỉ gồm chữ số."""
    if so_cccd and not (len(so_cccd) == 12 and so_cccd.isdigit()):
        raise ValueError("Số CCCD phải gồm đúng 12 chữ số")
    if so_tai_khoan and not so_tai_khoan.isdigit():
        raise ValueError("Số tài khoản chỉ gồm chữ số")


def kiem_tra_file(ten_goc: str, noi_dung: bytes) -> str:
    """Trả về đuôi file (vd ".pdf") nếu hợp lệ, sai thì báo ValueError."""
    duoi = Path(ten_goc).suffix.lower()
    if duoi not in DAU_FILE:
        raise ValueError("Chỉ nhận file ảnh JPG, PNG hoặc PDF")
    if len(noi_dung) > DUNG_LUONG_TOI_DA:
        raise ValueError("File quá 10MB")
    if not noi_dung.startswith(DAU_FILE[duoi]):
        raise ValueError("Nội dung file không đúng định dạng " + duoi)
    return duoi


def khong_dau(chu: str) -> str:
    """ "Nguyễn Văn Lan" -> "nguyen-van-lan" (dùng làm tên file an toàn)."""
    chu = chu.replace("đ", "d").replace("Đ", "D")
    chu = unicodedata.normalize("NFD", chu)
    chu = "".join(c for c in chu if unicodedata.category(c) != "Mn")  # bỏ dấu
    chu = "".join(c if c.isalnum() else "-" for c in chu.lower())
    return "-".join(p for p in chu.split("-") if p) or "nv"


def ten_file_luu(nhan_vien_id: int, ho_ten: str, loai: str, duoi: str, luc: datetime) -> str:
    """Tên file lưu trên ổ đĩa: mã nhân viên + tên + loại + thời điểm.
    vd nv07_nguyen-van-lan_cccd_20261201-013012.jpg"""
    return f"nv{nhan_vien_id:02d}_{khong_dau(ho_ten)}_{loai}_{luc:%Y%m%d-%H%M%S}{duoi}"


# ---------- Đọc DB (dùng chung cho trang Nhân sự và tool danh_sach_nhan_vien của Moki) ----------

# Các cột trả ra ngoài; KHÔNG gồm pin_hash
COT_NHAN_VIEN = "id, ho_ten, sdt, vi_tri, trang_thai, ngay_vao, so_cccd, dia_chi, ngan_hang, so_tai_khoan"


def hien_ngay(ngay: str) -> str:
    """'2026-11-20' -> '20/11/2026'."""
    return f"{ngay[8:10]}/{ngay[5:7]}/{ngay[:4]}"


def kiem_tra_ngay_lam_cuoi(ngay: str | None, ngay_vao: str, ngay_ca_cuoi: str | None, hom_nay: date) -> str:
    """Ngày làm cuối khi cho nghỉ việc: bắt buộc, không trước ngày vào làm, không ở tương lai,
    không trước ngay_ca_cuoi = ngày của giờ Ra thực tế của lượt hợp lệ cuối cùng (lượt chưa Ra: ngày Vào),
    vd lượt 31/12 → 01/01 thì ngày làm cuối từ 01/01 trở đi.
    Trả "YYYY-MM-DD"; sai thì ValueError."""
    if not ngay:
        raise ValueError("Cho nghỉ việc phải nhập ngày làm cuối")
    try:
        ngay = date.fromisoformat(ngay[:10]).isoformat()
    except ValueError:
        raise ValueError("Ngày làm cuối không hợp lệ")
    if ngay < ngay_vao[:10]:
        raise ValueError(f"Ngày làm cuối không được trước ngày vào làm ({hien_ngay(ngay_vao[:10])})")
    if ngay > hom_nay.isoformat():
        raise ValueError("Ngày làm cuối không được ở tương lai")
    if ngay_ca_cuoi and ngay < ngay_ca_cuoi:
        raise ValueError(f"Nhân viên có lượt chấm công Ra ngày {hien_ngay(ngay_ca_cuoi)}: "
                         "ngày làm cuối không được trước ngày đó")
    return ngay


def ngay_lam_cuoi(conn, nhan_vien_id: int) -> str | None:
    """Ngày làm cuối chủ quán đã nhập ("YYYY-MM-DD"); None nếu chưa nhập
    hoặc database cũ chưa có cột ngay_lam_cuoi (chưa chạy core.db)."""
    try:
        row = conn.execute("SELECT ngay_lam_cuoi FROM nhan_vien WHERE id = ?", (nhan_vien_id,)).fetchone()
    except sqlite3.OperationalError as loi:
        if "no such column" in str(loi):
            return None
        raise
    return row["ngay_lam_cuoi"] if row else None


def ds_nhan_vien(conn) -> list:
    """Danh sách nhân viên kèm đơn giá giờ đang áp dụng và tình trạng hồ sơ."""
    ket_qua = []
    for row in conn.execute(f"SELECT {COT_NHAN_VIEN} FROM nhan_vien ORDER BY id").fetchall():
        nv = dict(row)
        gia = conn.execute(
            "SELECT gia_gio FROM don_gia WHERE nhan_vien_id = ? ORDER BY ap_dung_tu DESC LIMIT 1",
            (row["id"],),
        ).fetchone()
        nv["gia_gio"] = gia["gia_gio"] if gia else None
        co_cong = conn.execute("SELECT COUNT(*) FROM ca_lam WHERE nhan_vien_id = ?", (row["id"],)).fetchone()[0]
        nv["co_the_xoa"] = co_cong == 0
        nv["ngay_lam_cuoi"] = ngay_lam_cuoi(conn, row["id"])
        nv["truong_thieu"] = truong_thieu(nv)
        # Số file hồ sơ theo loại (cccd / hop_dong / khac); file không bắt buộc nên không tính vào truong_thieu
        dem = dict(conn.execute("SELECT loai, COUNT(*) FROM ho_so_file WHERE nhan_vien_id = ? GROUP BY loai",
                                (row["id"],)).fetchall())
        nv["so_file"] = {loai: dem.get(loai, 0) for loai in LOAI_FILE}
        ket_qua.append(nv)
    return ket_qua
