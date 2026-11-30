"""
Backend FastAPI cho Smart Cafe mini — bước 2 (đăng nhập + quản lý nhân viên).
"""

import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional

from fastapi import Cookie, Depends, FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from auth import (
    TEN_COOKIE,
    hash_value,
    kiem_tra_phien,
    tao_phien,
    verify_value,
    xoa_phien,
)
from db import get_connection

VN_TZ = timezone(timedelta(hours=7))

app = FastAPI(title="Smart Cafe mini API")

# Cho phép frontend (chạy ở cổng khác, vd 5173) gọi được API này khi phát triển.
# allow_credentials=True để trình duyệt gửi kèm cookie phiên đăng nhập.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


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


class DoiMatKhauInput(BaseModel):
    mat_khau_cu: str
    mat_khau_moi: str


@app.post("/api/dang-nhap")
def dang_nhap(data: DangNhapInput, response: Response):
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT id, mat_khau_hash FROM tai_khoan WHERE ten_dang_nhap = ?",
            (data.ten_dang_nhap,),
        ).fetchone()
        if row is None or not verify_value(data.mat_khau, row["mat_khau_hash"]):
            raise HTTPException(status_code=401, detail="Sai tài khoản hoặc mật khẩu")
        token = tao_phien(conn, row["id"])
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


@app.post("/api/dang-xuat")
def dang_xuat(response: Response, phien: Optional[str] = Cookie(default=None, alias=TEN_COOKIE)):
    if phien:
        conn = get_connection()
        try:
            xoa_phien(conn, phien)
        finally:
            conn.close()
    response.delete_cookie(TEN_COOKIE)
    return {"ok": True}


@app.put("/api/tai-khoan/mat-khau")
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


# ---------- Quản lý nhân viên ----------


class NhanVienInput(BaseModel):
    ho_ten: str
    sdt: str = ""
    vi_tri: str
    gia_gio: int
    # Không có ô PIN: hệ thống tự sinh PIN khi thêm mới


class SuaNhanVienInput(BaseModel):
    ho_ten: str
    sdt: str = ""
    vi_tri: str
    trang_thai: str  # 'dang_lam' hoặc 'nghi'
    # Đổi PIN không làm ở đây mà qua API cấp PIN mới (trang Cài đặt)


def _pin_da_ton_tai(conn, pin: str) -> bool:
    """Kiểm tra PIN đã có nhân viên đang làm nào dùng chưa."""
    rows = conn.execute(
        "SELECT id, pin_hash FROM nhan_vien WHERE trang_thai = 'dang_lam'"
    ).fetchall()
    for row in rows:
        if verify_value(pin, row["pin_hash"]):
            return True
    return False


SO_LAN_THU_SINH_PIN = 50


def _sinh_pin_moi(conn) -> str:
    """Bốc ngẫu nhiên PIN 4 số, không trùng với nhân viên đang làm.
    Dùng `secrets` (ngẫu nhiên an toàn, khó đoán) thay vì `random`."""
    for _ in range(SO_LAN_THU_SINH_PIN):
        pin = f"{secrets.randbelow(10000):04d}"  # 0000..9999, giữ số 0 ở đầu
        if not _pin_da_ton_tai(conn, pin):
            return pin
    raise HTTPException(status_code=500, detail="Không sinh được PIN không trùng, hãy thử lại")


@app.get("/api/nhan-vien")
def danh_sach_nhan_vien(_: int = Depends(yeu_cau_dang_nhap)):
    """Trả danh sách nhân viên kèm đơn giá giờ đang áp dụng, không gồm pin_hash."""
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT id, ho_ten, sdt, vi_tri, trang_thai, ngay_vao FROM nhan_vien ORDER BY id"
        ).fetchall()
        ket_qua = []
        for row in rows:
            nv = dict(row)
            gia = conn.execute(
                "SELECT gia_gio FROM don_gia WHERE nhan_vien_id = ? "
                "ORDER BY ap_dung_tu DESC LIMIT 1",
                (row["id"],),
            ).fetchone()
            nv["gia_gio"] = gia["gia_gio"] if gia else None
            co_cong = conn.execute(
                "SELECT COUNT(*) FROM ca_lam WHERE nhan_vien_id = ?", (row["id"],)
            ).fetchone()[0]
            nv["co_the_xoa"] = co_cong == 0
            ket_qua.append(nv)
        return ket_qua
    finally:
        conn.close()


@app.post("/api/nhan-vien")
def them_nhan_vien(data: NhanVienInput, _: int = Depends(yeu_cau_dang_nhap)):
    conn = get_connection()
    try:
        pin = _sinh_pin_moi(conn)
        hom_nay = datetime.now(VN_TZ).strftime("%Y-%m-%d")
        cur = conn.execute(
            "INSERT INTO nhan_vien (ho_ten, sdt, vi_tri, pin_hash, trang_thai, ngay_vao) "
            "VALUES (?, ?, ?, ?, 'dang_lam', ?)",
            (data.ho_ten, data.sdt, data.vi_tri, hash_value(pin), hom_nay),
        )
        nhan_vien_id = cur.lastrowid
        conn.execute(
            "INSERT INTO don_gia (nhan_vien_id, gia_gio, ap_dung_tu) VALUES (?, ?, ?)",
            (nhan_vien_id, data.gia_gio, hom_nay),
        )
        conn.commit()
        # PIN chữ thường chỉ trả về đúng lần này; DB chỉ giữ hash nên không xem lại được
        return {"id": nhan_vien_id, "pin": pin}
    finally:
        conn.close()


@app.put("/api/nhan-vien/{nhan_vien_id}")
def sua_nhan_vien(nhan_vien_id: int, data: SuaNhanVienInput, _: int = Depends(yeu_cau_dang_nhap)):
    if data.trang_thai not in ("dang_lam", "nghi"):
        raise HTTPException(status_code=400, detail="Trạng thái không hợp lệ")

    conn = get_connection()
    try:
        ton_tai = conn.execute(
            "SELECT id FROM nhan_vien WHERE id = ?", (nhan_vien_id,)
        ).fetchone()
        if ton_tai is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")

        conn.execute(
            "UPDATE nhan_vien SET ho_ten=?, sdt=?, vi_tri=?, trang_thai=? WHERE id=?",
            (data.ho_ten, data.sdt, data.vi_tri, data.trang_thai, nhan_vien_id),
        )
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


@app.post("/api/nhan-vien/{nhan_vien_id}/cap-pin-moi")
def cap_pin_moi(nhan_vien_id: int, _: int = Depends(yeu_cau_dang_nhap)):
    """Sinh PIN mới cho nhân viên đang làm (vd quên PIN). PIN trả về một lần."""
    conn = get_connection()
    try:
        row = conn.execute(
            "SELECT trang_thai FROM nhan_vien WHERE id = ?", (nhan_vien_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")
        if row["trang_thai"] != "dang_lam":
            raise HTTPException(status_code=400, detail="Chỉ cấp PIN cho nhân viên đang làm")
        pin = _sinh_pin_moi(conn)  # không bỏ qua chính họ → PIN mới luôn khác PIN cũ
        conn.execute(
            "UPDATE nhan_vien SET pin_hash = ? WHERE id = ?", (hash_value(pin), nhan_vien_id)
        )
        conn.commit()
        return {"pin": pin}
    finally:
        conn.close()


@app.delete("/api/nhan-vien/{nhan_vien_id}")
def xoa_nhan_vien(nhan_vien_id: int, _: int = Depends(yeu_cau_dang_nhap)):
    conn = get_connection()
    try:
        co_cong = conn.execute(
            "SELECT COUNT(*) FROM ca_lam WHERE nhan_vien_id = ?", (nhan_vien_id,)
        ).fetchone()[0]
        if co_cong > 0:
            raise HTTPException(
                status_code=400,
                detail="Nhân viên đã có công, không xóa được — chỉ có thể đánh dấu nghỉ việc",
            )
        conn.execute("DELETE FROM don_gia WHERE nhan_vien_id = ?", (nhan_vien_id,))
        cur = conn.execute("DELETE FROM nhan_vien WHERE id = ?", (nhan_vien_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


# ---------- Đơn giá giờ ----------


class DonGiaInput(BaseModel):
    gia_gio: int


@app.post("/api/nhan-vien/{nhan_vien_id}/don-gia")
def doi_don_gia(nhan_vien_id: int, data: DonGiaInput, _: int = Depends(yeu_cau_dang_nhap)):
    if data.gia_gio <= 0:
        raise HTTPException(status_code=400, detail="Đơn giá giờ phải lớn hơn 0")

    conn = get_connection()
    try:
        ton_tai = conn.execute(
            "SELECT id FROM nhan_vien WHERE id = ?", (nhan_vien_id,)
        ).fetchone()
        if ton_tai is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")
        hom_nay = datetime.now(VN_TZ).strftime("%Y-%m-%d")
        conn.execute(
            "INSERT INTO don_gia (nhan_vien_id, gia_gio, ap_dung_tu) VALUES (?, ?, ?)",
            (nhan_vien_id, data.gia_gio, hom_nay),
        )
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()
