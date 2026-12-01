"""
Phần dùng chung cho các controller: múi giờ, giờ hiện tại, kiểm tra đăng nhập chủ quán,
kiểm tra máy quầy, các kiểu dữ liệu nhập dùng ở nhiều chức năng.
"""

import calendar
from datetime import date, datetime, timedelta, timezone
from fastapi import Cookie, HTTPException, Request, Response
from pydantic import BaseModel
from typing import Optional
from models.quay import LoiQuay, NGAY_GIU_MAY, kiem_tra_may, xac_thuc_pin
from services.auth import TEN_COOKIE, kiem_tra_phien
from services.bao_mat import TaiKhoanBiKhoa, kiem_tra_mat_khau
from core.db import get_connection


VN_TZ = timezone(timedelta(hours=7))


def yeu_cau_dang_nhap(phien: Optional[str] = Cookie(default=None, alias=TEN_COOKIE)) -> int:
    """Dependency dùng cho mọi API quản lý: chưa đăng nhập thì chặn ngay (401)."""
    conn = get_connection()
    try:
        tai_khoan_id = kiem_tra_phien(conn, phien)
    finally:
        conn.close()
    if tai_khoan_id is None:
        raise HTTPException(status_code=401, detail="Chưa đăng nhập hoặc phiên đã hết hạn")
    return tai_khoan_id


# ---------- Đăng nhập / đăng xuất ----------


class DangNhapInput(BaseModel):
    ten_dang_nhap: str
    mat_khau: str


def _xac_thuc_chu_quan(conn, data: DangNhapInput, request: Request, nguon: str) -> int:
    """Kiểm tra tài khoản chủ quán, có đếm sai và khóa 15 phút (bao_mat.py)."""
    try:
        tai_khoan_id = kiem_tra_mat_khau(
            conn, data.ten_dang_nhap, data.mat_khau, _bay_gio(),
            request.client.host if request.client else "không rõ", nguon,
        )
    except TaiKhoanBiKhoa as loi:
        phut = -(-loi.so_giay // 60)  # làm tròn lên
        raise HTTPException(
            status_code=429,
            detail=f"Tài khoản tạm khóa do nhập sai mật khẩu nhiều lần. Thử lại sau {phut} phút.",
        )
    if tai_khoan_id is None:
        raise HTTPException(status_code=401, detail="Sai tài khoản hoặc mật khẩu")
    return tai_khoan_id


def _khoang_thang(thang: str):
    """ "YYYY-MM" -> (ngày đầu tháng, ngày cuối tháng) dạng "YYYY-MM-DD"."""
    try:
        ngay_dau = date.fromisoformat(f"{thang}-01")
    except ValueError:
        raise HTTPException(status_code=400, detail="Tháng phải có dạng YYYY-MM")
    ngay_cuoi = ngay_dau.replace(day=calendar.monthrange(ngay_dau.year, ngay_dau.month)[1])
    return ngay_dau.isoformat(), ngay_cuoi.isoformat()


# ---------- Hồ sơ nhân viên ----------


def _lich_tuan_nay(conn, nhan_vien_id: int) -> list:
    """Các ca được xếp trong tuần hiện tại (thứ Hai -> Chủ nhật) của một nhân viên."""
    thu_hai = _thu_hai(datetime.now(VN_TZ).date().isoformat())
    return [dict(r) for r in conn.execute(
        "SELECT l.ngay, c.ten, c.gio_bat_dau, c.gio_ket_thuc FROM lich_ca l "
        "JOIN ca_mau c ON c.id = l.ca_mau_id "
        "WHERE l.nhan_vien_id = ? AND l.ngay BETWEEN ? AND ? ORDER BY l.ngay, c.gio_bat_dau",
        (nhan_vien_id, thu_hai.isoformat(), (thu_hai + timedelta(days=6)).isoformat()))]


# ---------- Lịch ca ----------


def _thu_hai(ngay_bat_ky: str) -> date:
    """Nhận một ngày "YYYY-MM-DD", trả về thứ Hai của tuần chứa ngày đó."""
    try:
        ngay = date.fromisoformat(ngay_bat_ky)
    except ValueError:
        raise HTTPException(status_code=400, detail="Ngày phải có dạng YYYY-MM-DD")
    return ngay - timedelta(days=ngay.weekday())


# ---------- Màn hình quầy (chấm công bằng PIN) ----------
# Các API này KHÔNG cần đăng nhập chủ quán: mỗi lần gọi đều gửi kèm PIN và kiểm tra lại PIN.


class PinInput(BaseModel):
    pin: str


TEN_COOKIE_MAY = "may_quay"


def _dat_cookie_may(response: Response, the: str) -> None:
    """Cookie thẻ máy quầy, gia hạn 400 ngày mỗi lần máy được dùng."""
    response.set_cookie(key=TEN_COOKIE_MAY, value=the, httponly=True, samesite="lax",
                        max_age=NGAY_GIU_MAY * 24 * 3600)


def yeu_cau_may_quay(response: Response,
                     the: Optional[str] = Cookie(default=None, alias=TEN_COOKIE_MAY)) -> dict:
    """Dependency cho API chấm công: chỉ máy quầy đã kích hoạt mới gọi được (403 nếu không)."""
    conn = get_connection()
    try:
        may = kiem_tra_may(conn, the, _bay_gio())
    finally:
        conn.close()
    if may is None:
        raise HTTPException(status_code=403, detail={"thong_diep": "Máy chưa được kích hoạt", "so_giay": 0})
    _dat_cookie_may(response, the)
    return may


def _bay_gio() -> datetime:
    """Giờ theo đồng hồ máy chủ (không theo thiết bị của nhân viên), bỏ phần lẻ micro giây."""
    return datetime.now(VN_TZ).replace(microsecond=0)


def _xac_thuc_quay(conn, pin: str, bay_gio: datetime) -> dict:
    try:
        return xac_thuc_pin(conn, pin, bay_gio)
    except LoiQuay as loi:
        raise HTTPException(status_code=loi.ma, detail={"thong_diep": loi.thong_diep, "so_giay": loi.so_giay})


class LyDoInput(BaseModel):
    ly_do: str
