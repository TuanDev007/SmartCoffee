"""
API nhân sự: danh sách, thêm / sửa / xóa nhân viên, cấp PIN, hồ sơ và file hồ sơ, đơn giá giờ.
"""

import secrets
import sqlite3
from datetime import datetime
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import Literal
from services.auth import hash_value, verify_value
from core.db import get_connection
from core.phu_thuoc import VN_TZ, _lich_tuan_nay, yeu_cau_dang_nhap
from models.ho_so import (
    COT_NHAN_VIEN,
    DUNG_LUONG_TOI_DA,
    LOAI_FILE,
    THU_MUC_FILE,
    ds_nhan_vien,
    kiem_tra_file,
    kiem_tra_ngay_lam_cuoi,
    ngay_lam_cuoi,
    kiem_tra_thong_tin,
    ten_file_luu,
    truong_thieu,
)

router = APIRouter()


# ---------- Quản lý nhân viên ----------


class ThongTinHoSo(BaseModel):
    """Các trường hồ sơ, được để trống (thiếu thì hồ sơ "Chưa hoàn thành")."""
    so_cccd: str = ""
    dia_chi: str = ""
    ngan_hang: str = ""
    so_tai_khoan: str = ""


class NhanVienInput(ThongTinHoSo):
    ho_ten: str
    sdt: str = ""
    vi_tri: Literal["pha_che", "phuc_vu", "thu_ngan"]  # vị trí cố định theo SPEC
    gia_gio: int


class SuaNhanVienInput(ThongTinHoSo):
    ho_ten: str
    sdt: str = ""
    vi_tri: Literal["pha_che", "phuc_vu", "thu_ngan"]
    trang_thai: str  # 'dang_lam' hoặc 'nghi'
    ngay_lam_cuoi: str | None = None  # "YYYY-MM-DD", bắt buộc khi trang_thai = 'nghi'


def _ho_so_sach(data: ThongTinHoSo) -> tuple:
    """Bỏ khoảng trắng thừa, kiểm tra CCCD / số tài khoản, trả 4 giá trị theo thứ tự cột."""
    gia_tri = tuple(v.strip() for v in (data.so_cccd, data.dia_chi, data.ngan_hang, data.so_tai_khoan))
    try:
        kiem_tra_thong_tin(gia_tri[0], gia_tri[3])
    except ValueError as loi:
        raise HTTPException(status_code=400, detail=str(loi))
    return gia_tri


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


@router.get("/api/nhan-vien")
def danh_sach_nhan_vien(_: int = Depends(yeu_cau_dang_nhap)):
    """Trả danh sách nhân viên kèm đơn giá giờ đang áp dụng và tình trạng hồ sơ."""
    conn = get_connection()
    try:
        return ds_nhan_vien(conn)
    finally:
        conn.close()


@router.post("/api/nhan-vien")
def them_nhan_vien(data: NhanVienInput, _: int = Depends(yeu_cau_dang_nhap)):
    ho_so = _ho_so_sach(data)
    conn = get_connection()
    try:
        pin = _sinh_pin_moi(conn)
        hom_nay = datetime.now(VN_TZ).strftime("%Y-%m-%d")
        cur = conn.execute(
            "INSERT INTO nhan_vien (ho_ten, sdt, vi_tri, pin_hash, trang_thai, ngay_vao, "
            "so_cccd, dia_chi, ngan_hang, so_tai_khoan) VALUES (?, ?, ?, ?, 'dang_lam', ?, ?, ?, ?, ?)",
            (data.ho_ten, data.sdt, data.vi_tri, hash_value(pin), hom_nay, *ho_so),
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


@router.put("/api/nhan-vien/{nhan_vien_id}")
def sua_nhan_vien(nhan_vien_id: int, data: SuaNhanVienInput, _: int = Depends(yeu_cau_dang_nhap)):
    if data.trang_thai not in ("dang_lam", "nghi"):
        raise HTTPException(status_code=400, detail="Trạng thái không hợp lệ")
    ho_so = _ho_so_sach(data)

    conn = get_connection()
    try:
        ton_tai = conn.execute(
            "SELECT id, ngay_vao FROM nhan_vien WHERE id = ?", (nhan_vien_id,)
        ).fetchone()
        if ton_tai is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")

        # Nghỉ việc: bắt buộc ngày làm cuối (dùng để biết tháng làm cuối); quay lại làm thì xóa ngày đó
        ngay_cuoi = None
        if data.trang_thai == "nghi":
            ca_cuoi = conn.execute(
                # ngày của giờ Ra thực tế (lượt chưa Ra thì ngày Vào), giờ lưu theo giờ Việt Nam
                "SELECT MAX(substr(COALESCE(gio_ra, gio_vao), 1, 10)) FROM ca_lam "
                "WHERE nhan_vien_id = ? AND trang_thai = 'hop_le'",
                (nhan_vien_id,)).fetchone()[0]
            try:
                ngay_cuoi = kiem_tra_ngay_lam_cuoi(data.ngay_lam_cuoi, ton_tai["ngay_vao"], ca_cuoi,
                                                   datetime.now(VN_TZ).date())
            except ValueError as loi:
                raise HTTPException(status_code=400, detail=str(loi))

        gia_tri = (data.ho_ten, data.sdt, data.vi_tri, data.trang_thai, *ho_so)
        try:
            conn.execute(
                "UPDATE nhan_vien SET ho_ten=?, sdt=?, vi_tri=?, trang_thai=?, "
                "so_cccd=?, dia_chi=?, ngan_hang=?, so_tai_khoan=?, ngay_lam_cuoi=? WHERE id=?",
                (*gia_tri, ngay_cuoi, nhan_vien_id),
            )
        except sqlite3.OperationalError as loi:
            # Database cũ chưa có cột ngay_lam_cuoi: vẫn sửa được người đang làm; cho nghỉ việc thì phải cập nhật DB
            if "no such column" not in str(loi):
                raise
            if data.trang_thai == "nghi":
                raise HTTPException(status_code=400,
                                    detail="Database cần cập nhật (chạy python -m core.db) trước khi cho nghỉ việc")
            conn.execute(
                "UPDATE nhan_vien SET ho_ten=?, sdt=?, vi_tri=?, trang_thai=?, "
                "so_cccd=?, dia_chi=?, ngan_hang=?, so_tai_khoan=? WHERE id=?",
                (*gia_tri, nhan_vien_id),
            )
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


@router.post("/api/nhan-vien/{nhan_vien_id}/cap-pin-moi")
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


@router.delete("/api/nhan-vien/{nhan_vien_id}")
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
        cac_file = [r["ten_luu"] for r in conn.execute(
            "SELECT ten_luu FROM ho_so_file WHERE nhan_vien_id = ?", (nhan_vien_id,))]
        conn.execute("DELETE FROM ho_so_file WHERE nhan_vien_id = ?", (nhan_vien_id,))
        conn.execute("DELETE FROM lich_ca WHERE nhan_vien_id = ?", (nhan_vien_id,))
        conn.execute("DELETE FROM don_off WHERE nhan_vien_id = ?", (nhan_vien_id,))
        conn.execute("DELETE FROM doi_ca WHERE ? IN (nguoi_gui_id, nguoi_nhan_id)", (nhan_vien_id,))
        conn.execute("DELETE FROM don_gia WHERE nhan_vien_id = ?", (nhan_vien_id,))
        cur = conn.execute("DELETE FROM nhan_vien WHERE id = ?", (nhan_vien_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")
        conn.commit()
        # Xóa file trên ổ đĩa SAU khi DB đã lưu, để lỗi DB không làm mất file
        for ten in cac_file:
            (THU_MUC_FILE / ten).unlink(missing_ok=True)
        return {"ok": True}
    finally:
        conn.close()


@router.get("/api/nhan-vien/{nhan_vien_id}")
def ho_so_nhan_vien(nhan_vien_id: int, _: int = Depends(yeu_cau_dang_nhap)):
    """Hồ sơ chi tiết: thông tin, trường còn thiếu, lịch sử đơn giá, lịch ca tuần này, file."""
    conn = get_connection()
    try:
        row = conn.execute(
            f"SELECT {COT_NHAN_VIEN} FROM nhan_vien WHERE id = ?", (nhan_vien_id,)
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")
        nv = dict(row)
        nv["ngay_lam_cuoi"] = ngay_lam_cuoi(conn, nhan_vien_id)
        nv["lich_su_don_gia"] = [dict(r) for r in conn.execute(
            "SELECT gia_gio, ap_dung_tu FROM don_gia WHERE nhan_vien_id = ? "
            "ORDER BY ap_dung_tu DESC, id DESC", (nhan_vien_id,))]
        nv["gia_gio"] = nv["lich_su_don_gia"][0]["gia_gio"] if nv["lich_su_don_gia"] else None
        nv["truong_thieu"] = truong_thieu(nv)

        nv["lich_tuan_nay"] = _lich_tuan_nay(conn, nhan_vien_id)
        nv["cac_file"] = [dict(r) for r in conn.execute(
            "SELECT id, loai, ten_goc, ten_luu, ngay_tai_len FROM ho_so_file "
            "WHERE nhan_vien_id = ? ORDER BY id DESC", (nhan_vien_id,))]
        return nv
    finally:
        conn.close()


@router.post("/api/nhan-vien/{nhan_vien_id}/ho-so-file")
async def tai_file_ho_so(
    nhan_vien_id: int,
    loai: str = Form(...),
    file: UploadFile = File(...),
    _: int = Depends(yeu_cau_dang_nhap),
):
    """Tải lên một file hồ sơ (JPG, PNG, PDF, tối đa 10MB)."""
    if loai not in LOAI_FILE:
        raise HTTPException(status_code=400, detail="Loại file không hợp lệ")
    # Đọc dư 1 byte: đọc được hơn 10MB nghĩa là file quá lớn, khỏi đọc hết
    noi_dung = await file.read(DUNG_LUONG_TOI_DA + 1)
    try:
        duoi = kiem_tra_file(file.filename or "", noi_dung)
    except ValueError as loi:
        raise HTTPException(status_code=400, detail=str(loi))

    conn = get_connection()
    try:
        nv = conn.execute("SELECT ho_ten FROM nhan_vien WHERE id = ?", (nhan_vien_id,)).fetchone()
        if nv is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")
        bay_gio = datetime.now(VN_TZ)
        ten_luu = ten_file_luu(nhan_vien_id, nv["ho_ten"], loai, duoi, bay_gio)
        so = 2
        while (THU_MUC_FILE / ten_luu).exists():  # tải 2 file trong cùng 1 giây
            ten_luu = ten_file_luu(nhan_vien_id, nv["ho_ten"], loai, f"-{so}{duoi}", bay_gio)
            so += 1
        THU_MUC_FILE.mkdir(exist_ok=True)
        (THU_MUC_FILE / ten_luu).write_bytes(noi_dung)
        cur = conn.execute(
            "INSERT INTO ho_so_file (nhan_vien_id, loai, ten_goc, ten_luu, ngay_tai_len) "
            "VALUES (?, ?, ?, ?, ?)",
            (nhan_vien_id, loai, file.filename, ten_luu, bay_gio.isoformat(timespec="seconds")),
        )
        conn.commit()
        return {"id": cur.lastrowid, "ten_luu": ten_luu}
    finally:
        conn.close()


def _doc_file_ho_so(conn, file_id: int):
    row = conn.execute("SELECT * FROM ho_so_file WHERE id = ?", (file_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy file")
    return row


@router.get("/api/ho-so-file/{file_id}")
def xem_file_ho_so(file_id: int, _: int = Depends(yeu_cau_dang_nhap)):
    """Xem file: phải đăng nhập (file chứa dữ liệu cá nhân nên không để công khai)."""
    conn = get_connection()
    try:
        row = _doc_file_ho_so(conn, file_id)
    finally:
        conn.close()
    duong_dan = THU_MUC_FILE / row["ten_luu"]
    if not duong_dan.exists():
        raise HTTPException(status_code=404, detail="File không còn trên máy chủ")
    # inline: trình duyệt mở xem luôn (ảnh, PDF) thay vì tải về
    return FileResponse(duong_dan, filename=row["ten_luu"], content_disposition_type="inline")


@router.delete("/api/ho-so-file/{file_id}")
def xoa_file_ho_so(file_id: int, _: int = Depends(yeu_cau_dang_nhap)):
    conn = get_connection()
    try:
        row = _doc_file_ho_so(conn, file_id)
        conn.execute("DELETE FROM ho_so_file WHERE id = ?", (file_id,))
        conn.commit()
    finally:
        conn.close()
    (THU_MUC_FILE / row["ten_luu"]).unlink(missing_ok=True)
    return {"ok": True}


# ---------- Đơn giá giờ ----------


class DonGiaInput(BaseModel):
    gia_gio: int


@router.post("/api/nhan-vien/{nhan_vien_id}/don-gia")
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
