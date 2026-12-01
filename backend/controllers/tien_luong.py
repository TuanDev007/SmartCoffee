"""
API tiền lương: phụ cấp đêm, bảng lương tháng, xuất Excel.
"""

from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel
from core.db import get_connection
from core.phu_thuoc import VN_TZ, _khoang_thang, yeu_cau_dang_nhap
from models.luong import PHU_CAP_DEM_TOI_THIEU, bang_luong_thang, doc_phu_cap_dem, tao_file_excel

router = APIRouter()


class PhuCapDemInput(BaseModel):
    muc: int  # %
    hieu_rui_ro: bool = False  # bắt buộc True nếu muc < 30


@router.get("/api/cai-dat/phu-cap-dem")
def xem_phu_cap_dem(_: int = Depends(yeu_cau_dang_nhap)):
    conn = get_connection()
    try:
        lan_cuoi = conn.execute(
            "SELECT muc, nguoi_xac_nhan, thoi_diem FROM xac_nhan_phu_cap_dem ORDER BY id DESC LIMIT 1"
        ).fetchone()
        return {
            "muc": doc_phu_cap_dem(conn),
            "toi_thieu": PHU_CAP_DEM_TOI_THIEU,
            "xac_nhan_cuoi": dict(lan_cuoi) if lan_cuoi else None,
        }
    finally:
        conn.close()


@router.put("/api/cai-dat/phu-cap-dem")
def sua_phu_cap_dem(data: PhuCapDemInput, tai_khoan_id: int = Depends(yeu_cau_dang_nhap)):
    if data.muc < 0:
        raise HTTPException(status_code=400, detail="Phụ cấp đêm không được âm")
    duoi_luat = data.muc < PHU_CAP_DEM_TOI_THIEU
    if duoi_luat and not data.hieu_rui_ro:
        raise HTTPException(
            status_code=400,
            detail=f"Mức dưới {PHU_CAP_DEM_TOI_THIEU}% phải tick xác nhận đã hiểu rủi ro pháp lý",
        )
    conn = get_connection()
    try:
        conn.execute("UPDATE cai_dat SET gia_tri = ? WHERE khoa = 'phu_cap_dem'", (data.muc,))
        if duoi_luat:
            ten = conn.execute(
                "SELECT ten_dang_nhap FROM tai_khoan WHERE id = ?", (tai_khoan_id,)
            ).fetchone()["ten_dang_nhap"]
            conn.execute(
                "INSERT INTO xac_nhan_phu_cap_dem (muc, nguoi_xac_nhan, thoi_diem) VALUES (?, ?, ?)",
                (data.muc, ten, datetime.now(VN_TZ).isoformat(timespec="seconds")),
            )
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


# ---------- Bảng lương ----------


@router.get("/api/bang-luong")
def xem_bang_luong(thang: str, _: int = Depends(yeu_cau_dang_nhap)):
    """Bảng lương tháng "YYYY-MM": mọi nhân viên có công trong tháng (kể cả đã nghỉ)."""
    conn = get_connection()
    try:
        return bang_luong_thang(conn, *_khoang_thang(thang))
    finally:
        conn.close()


@router.get("/api/bang-luong/excel")
def xuat_bang_luong_excel(thang: str, _: int = Depends(yeu_cau_dang_nhap)):
    conn = get_connection()
    try:
        bang = bang_luong_thang(conn, *_khoang_thang(thang))
    finally:
        conn.close()
    return Response(
        content=tao_file_excel(bang),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="bang-luong-{thang}.xlsx"'},
    )
