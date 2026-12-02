"""
API dùng chung: đăng nhập / đăng xuất, đổi mật khẩu, cảnh báo cho chủ quán, email cảnh báo.
"""

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response
from pydantic import BaseModel
from typing import Optional
from models.quay import bao_may_sap_het_han
from services.auth import TEN_COOKIE, hash_value, tao_phien, verify_value, xoa_phien
from core.db import get_connection
from core.phu_thuoc import DangNhapInput, _bay_gio, _xac_thuc_chu_quan, yeu_cau_dang_nhap
from models.lich import doc_nguong
from models.sua_cong import dem_cong_ton, trong_ba_ngay_cuoi_thang

router = APIRouter()


class DoiMatKhauInput(BaseModel):
    mat_khau_cu: str
    mat_khau_moi: str


@router.post("/api/dang-nhap")
def dang_nhap(data: DangNhapInput, request: Request, response: Response):
    conn = get_connection()
    try:
        tai_khoan_id = _xac_thuc_chu_quan(conn, data, request, "đăng nhập")
        token = tao_phien(conn, tai_khoan_id)
    finally:
        conn.close()

    response.set_cookie(
        key=TEN_COOKIE,
        value=token,
        httponly=True,  # JS của trang không đọc được cookie này
        samesite="lax",
        max_age=12 * 3600,
    )
    return {"ok": True}


@router.post("/api/dang-xuat")
def dang_xuat(response: Response, phien: Optional[str] = Cookie(default=None, alias=TEN_COOKIE)):
    if phien:
        conn = get_connection()
        try:
            xoa_phien(conn, phien)
        finally:
            conn.close()
    response.delete_cookie(TEN_COOKIE)
    return {"ok": True}


@router.put("/api/tai-khoan/mat-khau")
def doi_mat_khau(data: DoiMatKhauInput, tai_khoan_id: int = Depends(yeu_cau_dang_nhap)):
    if len(data.mat_khau_moi) < 6:
        raise HTTPException(status_code=400, detail="Mật khẩu mới phải từ 6 ký tự trở lên")

    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT mat_khau_hash FROM tai_khoan WHERE id = ?", (tai_khoan_id,)
        ).fetchone()
        if row is None or not verify_value(data.mat_khau_cu, row["mat_khau_hash"]):
            raise HTTPException(status_code=400, detail="Mật khẩu hiện tại không đúng")
        conn.execute(
            "UPDATE tai_khoan SET mat_khau_hash = ? WHERE id = ?",
            (hash_value(data.mat_khau_moi), tai_khoan_id),
        )
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


# ---------- Cảnh báo cho chủ quán (thanh đỏ / vàng ở trang quản lý) ----------


@router.get("/api/thong-bao/canh-bao")
def xem_canh_bao(_: int = Depends(yeu_cau_dang_nhap)):
    """Trang quản lý gọi mỗi 1 phút. Tiện thể kiểm tra máy quầy sắp hết hạn."""
    conn = get_connection()
    try:
        bay_gio = _bay_gio()
        nguong = doc_nguong(conn)
        bao_may_sap_het_han(conn, bay_gio, nguong["ngay_bao_het_han_may"])
        ds = [
            dict(r) for r in conn.execute(
                "SELECT id, loai, noi_dung, tao_luc FROM thong_bao WHERE gui_cho = 'chu_quan' "
                "AND da_xem = 0 AND loai IN ('xam_nhap', 'may_het_han', 'don_off', 'doi_ca') ORDER BY id")
        ]
        # Nhắc công tồn: chỉ 3 ngày cuối tháng, tính lại mỗi lần (không lưu, không có "Đã xem"); hết tồn thì tự mất
        if trong_ba_ngay_cuoi_thang(bay_gio.date()):
            so_ton = dem_cong_ton(conn, bay_gio, nguong["gio_qua_han_ra_ca"])
            if so_ton:
                ds.append({"id": None, "loai": "cong_ton", "tao_luc": bay_gio.isoformat(),
                           "noi_dung": f"Sắp sang tháng mới: còn {so_ton} lượt công chưa xử lý "
                                       "(chưa Vào, thiếu Ra hoặc chờ xác nhận giờ Ra)."})
        return ds
    finally:
        conn.close()


@router.post("/api/thong-bao/{thong_bao_id}/da-xem")
def danh_dau_da_xem(thong_bao_id: int, _: int = Depends(yeu_cau_dang_nhap)):
    conn = get_connection()
    try:
        conn.execute("UPDATE thong_bao SET da_xem = 1 WHERE id = ? AND gui_cho = 'chu_quan'", (thong_bao_id,))
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


class EmailInput(BaseModel):
    email: str


@router.get("/api/cai-dat/email-canh-bao")
def xem_email_canh_bao(_: int = Depends(yeu_cau_dang_nhap)):
    conn = get_connection()
    try:
        row = conn.execute("SELECT gia_tri FROM cai_dat WHERE khoa = 'email_canh_bao'").fetchone()
        return {"email": row["gia_tri"] if row else ""}
    finally:
        conn.close()


@router.put("/api/cai-dat/email-canh-bao")
def sua_email_canh_bao(data: EmailInput, _: int = Depends(yeu_cau_dang_nhap)):
    email = data.email.strip()
    # Kiểm tra đơn giản: để trống (tắt) hoặc có dạng ten@mien.xx
    ten, _a, mien = email.partition("@")
    if email and (not ten or "." not in mien or " " in email or len(email) > 100):
        raise HTTPException(status_code=400, detail="Email không hợp lệ")
    conn = get_connection()
    try:
        conn.execute("INSERT OR REPLACE INTO cai_dat (khoa, gia_tri) VALUES ('email_canh_bao', ?)", (email,))
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()
