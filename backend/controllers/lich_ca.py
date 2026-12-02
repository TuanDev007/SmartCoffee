"""
API lịch ca: ca mẫu, ngưỡng kiểm tra, xếp lịch tuần, giờ công, xin off, đổi ca, duyệt đơn off.
"""

from datetime import datetime, timedelta
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import Optional
from models.quay import NGAY_GIU_MAY
from core.db import get_connection
from core.phu_thuoc import (
    LyDoInput,
    PinInput,
    _bay_gio,
    _khoang_thang,
    _thu_hai,
    _xac_thuc_quay,
    yeu_cau_dang_nhap,
    yeu_cau_may_quay,
)
from models.lich import doc_nguong, gio_cong_nhan_vien_dang_lam, kiem_tra_tuan, luu_mien_ra
from models import doi_ca
from models import off

router = APIRouter()


# ---------- Ca mẫu ----------


class CaMauInput(BaseModel):
    ten: str
    gio_bat_dau: str  # "HH:MM"
    gio_ket_thuc: str
    can_pha_che: int = 0
    can_phuc_vu: int = 0
    can_thu_ngan: int = 0


def _kiem_tra_ca_mau(data: CaMauInput) -> None:
    if not data.ten.strip():
        raise HTTPException(status_code=400, detail="Tên ca không được trống")
    for gio in (data.gio_bat_dau, data.gio_ket_thuc):
        try:
            datetime.strptime(gio, "%H:%M")
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Giờ '{gio}' không đúng dạng HH:MM")
    # Kết thúc nhỏ hơn bắt đầu = ca qua đêm (kết thúc hôm sau); bằng nhau thì vô nghĩa
    if data.gio_ket_thuc == data.gio_bat_dau:
        raise HTTPException(status_code=400, detail="Giờ kết thúc không được trùng giờ bắt đầu")
    if min(data.can_pha_che, data.can_phuc_vu, data.can_thu_ngan) < 0:
        raise HTTPException(status_code=400, detail="Số người cần không được âm")


@router.get("/api/ca-mau")
def danh_sach_ca_mau(_: int = Depends(yeu_cau_dang_nhap)):
    conn = get_connection()
    try:
        return [dict(r) for r in conn.execute("SELECT * FROM ca_mau ORDER BY gio_bat_dau")]
    finally:
        conn.close()


@router.post("/api/ca-mau")
def them_ca_mau(data: CaMauInput, _: int = Depends(yeu_cau_dang_nhap)):
    _kiem_tra_ca_mau(data)
    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO ca_mau (ten, gio_bat_dau, gio_ket_thuc, can_pha_che, can_phuc_vu, can_thu_ngan) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (data.ten.strip(), data.gio_bat_dau, data.gio_ket_thuc,
             data.can_pha_che, data.can_phuc_vu, data.can_thu_ngan),
        )
        conn.commit()
        return {"id": cur.lastrowid}
    finally:
        conn.close()


@router.put("/api/ca-mau/{ca_mau_id}")
def sua_ca_mau(ca_mau_id: int, data: CaMauInput, _: int = Depends(yeu_cau_dang_nhap)):
    _kiem_tra_ca_mau(data)
    conn = get_connection()
    try:
        cur = conn.execute(
            "UPDATE ca_mau SET ten=?, gio_bat_dau=?, gio_ket_thuc=?, can_pha_che=?, can_phuc_vu=?, "
            "can_thu_ngan=? WHERE id=?",
            (data.ten.strip(), data.gio_bat_dau, data.gio_ket_thuc,
             data.can_pha_che, data.can_phuc_vu, data.can_thu_ngan, ca_mau_id),
        )
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Không tìm thấy ca mẫu")
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


@router.delete("/api/ca-mau/{ca_mau_id}")
def xoa_ca_mau(ca_mau_id: int, _: int = Depends(yeu_cau_dang_nhap)):
    conn = get_connection()
    try:
        dang_dung = conn.execute(
            "SELECT COUNT(*) FROM lich_ca WHERE ca_mau_id = ?", (ca_mau_id,)
        ).fetchone()[0]
        if dang_dung > 0:
            raise HTTPException(status_code=400, detail="Ca mẫu đã có trong lịch, không xóa được")
        cur = conn.execute("DELETE FROM ca_mau WHERE id = ?", (ca_mau_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Không tìm thấy ca mẫu")
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


# ---------- Ngưỡng kiểm tra lịch ----------


class NguongInput(BaseModel):
    lech_gio_tuan: int
    gio_toi_da_ngay: int
    phut_tre_cho_phep: int
    phut_vao_som: int = 15
    gio_qua_han_ra_ca: int = 4
    ngay_bao_het_han_may: int = 30
    so_ngay_off_thang: int = 2
    ngay_bao_truoc_off: int = 3
    # Không gửi = giữ giá trị đang lưu; 0 = tắt (mọi lượt ra trễ đều cần xác nhận)
    phut_mien_xac_nhan_ra: Optional[int] = None


@router.get("/api/cai-dat/nguong")
def xem_nguong(_: int = Depends(yeu_cau_dang_nhap)):
    conn = get_connection()
    try:
        return doc_nguong(conn)
    finally:
        conn.close()


@router.put("/api/cai-dat/nguong")
def sua_nguong(data: NguongInput, _: int = Depends(yeu_cau_dang_nhap)):
    gia_tri = data.model_dump(exclude={"phut_mien_xac_nhan_ra"})
    if data.phut_vao_som < 0:  # 0 = chỉ được vào đúng giờ ca
        raise HTTPException(status_code=400, detail="Số phút vào sớm không được âm")
    if data.phut_mien_xac_nhan_ra is not None and data.phut_mien_xac_nhan_ra < 0:
        raise HTTPException(status_code=400, detail="Số phút ra trễ miễn xác nhận không được âm")
    if min(v for k, v in gia_tri.items() if k != "phut_vao_som") <= 0:
        raise HTTPException(status_code=400, detail="Các ngưỡng phải lớn hơn 0")
    if data.ngay_bao_het_han_may >= NGAY_GIU_MAY:
        raise HTTPException(status_code=400, detail=f"Số ngày báo trước phải nhỏ hơn {NGAY_GIU_MAY}")
    conn = get_connection()
    try:
        for khoa, so in gia_tri.items():
            conn.execute("INSERT INTO cai_dat (khoa, gia_tri) VALUES (?, ?) "
                         "ON CONFLICT(khoa) DO UPDATE SET gia_tri = excluded.gia_tri", (khoa, so))
        if data.phut_mien_xac_nhan_ra is not None:
            # Ngưỡng ra trễ áp dụng theo giờ Vào: ghi thêm lịch sử để lương các lượt cũ không đổi
            try:
                luu_mien_ra(conn, data.phut_mien_xac_nhan_ra, _bay_gio())
            except ValueError as loi:
                raise HTTPException(status_code=400, detail=str(loi))
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


@router.get("/api/lich-ca")
def xem_lich_tuan(tu: str, _: int = Depends(yeu_cau_dang_nhap)):
    """Lịch của tuần chứa ngày `tu` (tuần bắt đầu từ thứ Hai)."""
    thu_hai = _thu_hai(tu)
    chu_nhat = thu_hai + timedelta(days=6)
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT lc.id, lc.ngay, lc.ca_mau_id, lc.nhan_vien_id, nv.ho_ten, nv.vi_tri, nv.trang_thai "
            "FROM lich_ca lc JOIN nhan_vien nv ON nv.id = lc.nhan_vien_id "
            "WHERE lc.ngay BETWEEN ? AND ? ORDER BY lc.ngay, nv.ho_ten",
            (thu_hai.isoformat(), chu_nhat.isoformat()),
        ).fetchall()
        return {"thu_hai": thu_hai.isoformat(), "lich": [dict(r) for r in rows]}
    finally:
        conn.close()


class XepCaInput(BaseModel):
    ngay: str
    ca_mau_id: int
    nhan_vien_id: int


@router.post("/api/lich-ca")
def xep_ca(data: XepCaInput, _: int = Depends(yeu_cau_dang_nhap)):
    _thu_hai(data.ngay)  # chỉ để kiểm tra đúng dạng ngày
    conn = get_connection()
    try:
        nv = conn.execute(
            "SELECT trang_thai FROM nhan_vien WHERE id = ?", (data.nhan_vien_id,)
        ).fetchone()
        if nv is None or nv["trang_thai"] != "dang_lam":
            raise HTTPException(status_code=400, detail="Chỉ xếp ca cho nhân viên đang làm")
        if conn.execute("SELECT 1 FROM ca_mau WHERE id = ?", (data.ca_mau_id,)).fetchone() is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy ca mẫu")
        da_co = conn.execute(
            "SELECT 1 FROM lich_ca WHERE ngay = ? AND ca_mau_id = ? AND nhan_vien_id = ?",
            (data.ngay, data.ca_mau_id, data.nhan_vien_id),
        ).fetchone()
        if da_co:
            raise HTTPException(status_code=400, detail="Nhân viên này đã có trong ca này")
        if off.da_duyet_off(conn, data.nhan_vien_id, data.ngay):
            raise HTTPException(status_code=400, detail="Nhân viên này đã được duyệt off ngày này")
        cur = conn.execute(
            "INSERT INTO lich_ca (ngay, ca_mau_id, nhan_vien_id) VALUES (?, ?, ?)",
            (data.ngay, data.ca_mau_id, data.nhan_vien_id),
        )
        conn.commit()
        return {"id": cur.lastrowid}
    finally:
        conn.close()


@router.delete("/api/lich-ca/{lich_ca_id}")
def bo_khoi_ca(lich_ca_id: int, _: int = Depends(yeu_cau_dang_nhap)):
    conn = get_connection()
    try:
        cur = conn.execute("DELETE FROM lich_ca WHERE id = ?", (lich_ca_id,))
        if cur.rowcount == 0:
            raise HTTPException(status_code=404, detail="Không tìm thấy mục lịch")
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


@router.get("/api/lich-ca/kiem-tra")
def kiem_tra_lich_tuan(tu: str, _: int = Depends(yeu_cau_dang_nhap)):
    """Chạy 5 mục kiểm tra cho tuần chứa ngày `tu`."""
    conn = get_connection()
    try:
        return kiem_tra_tuan(conn, _thu_hai(tu))
    finally:
        conn.close()


@router.get("/api/lich-ca/gio-cong")
def gio_cong_thang(thang: str, _: int = Depends(yeu_cau_dang_nhap)):
    """Giờ đã làm thật và giờ theo lịch (cả tháng) của nhân viên đang làm, tháng dạng "YYYY-MM"."""
    tu, den = _khoang_thang(thang)
    conn = get_connection()
    try:
        return gio_cong_nhan_vien_dang_lam(conn, tu, den)
    finally:
        conn.close()


# ---------- Xin off ----------


class GuiOffInput(PinInput):
    ngay: str
    ly_do: str


def _loi_off(loi: off.LoiOff):
    return HTTPException(status_code=400, detail=str(loi))


@router.post("/api/quay/off")
def quay_gui_off(data: GuiOffInput, _may: dict = Depends(yeu_cau_may_quay)):
    """Nhân viên gửi đơn xin off (màn hình quầy, kèm PIN)."""
    bay_gio = _bay_gio()
    conn = get_connection()
    try:
        nv = _xac_thuc_quay(conn, data.pin, bay_gio)
        try:
            off.gui_don(conn, nv["id"], nv["ho_ten"], data.ngay, data.ly_do, bay_gio, doc_nguong(conn))
        except off.LoiOff as loi:
            raise _loi_off(loi)
        conn.commit()
        return {"thong_diep": "Đã gửi đơn xin off, chờ chủ quán duyệt"}
    finally:
        conn.close()


@router.post("/api/quay/off/{don_id}/huy")
def quay_huy_off(don_id: int, data: PinInput, _may: dict = Depends(yeu_cau_may_quay)):
    bay_gio = _bay_gio()
    conn = get_connection()
    try:
        nv = _xac_thuc_quay(conn, data.pin, bay_gio)
        try:
            thong_diep = off.huy_don(conn, nv["id"], nv["ho_ten"], don_id, bay_gio)
        except off.LoiOff as loi:
            raise _loi_off(loi)
        conn.commit()
        return {"thong_diep": thong_diep}
    finally:
        conn.close()


# ---------- Đổi ca (màn hình quầy) ----------


class DoiCaInput(PinInput):
    ca_cua_toi: int  # id dòng lich_ca của người gửi
    ca_doi_lay: int  # id dòng lich_ca của người kia


class TraLoiDoiCaInput(PinInput):
    dong_y: bool


def _thao_tac_doi_ca(pin: str, ham):
    """Khung chung: xác thực PIN, chạy `ham(conn, nv, bay_gio)`, lỗi nghiệp vụ -> 400, rồi commit."""
    bay_gio = _bay_gio()
    conn = get_connection()
    try:
        nv = _xac_thuc_quay(conn, pin, bay_gio)
        try:
            ket_qua = ham(conn, nv, bay_gio)
        except doi_ca.LoiDoiCa as loi:
            raise HTTPException(status_code=400, detail=str(loi))
        conn.commit()
        return ket_qua
    finally:
        conn.close()


@router.post("/api/quay/doi-ca/lua-chon")
def quay_lua_chon_doi_ca(data: PinInput, _may: dict = Depends(yeu_cau_may_quay)):
    return _thao_tac_doi_ca(data.pin, lambda conn, nv, bg: doi_ca.lua_chon(conn, nv["id"], bg))


@router.post("/api/quay/doi-ca")
def quay_gui_doi_ca(data: DoiCaInput, _may: dict = Depends(yeu_cau_may_quay)):
    def ham(conn, nv, bg):
        doi_ca.gui_de_nghi(conn, nv["id"], data.ca_cua_toi, data.ca_doi_lay, bg)
        return {"thong_diep": "Đã gửi đề nghị đổi ca, chờ người kia đồng ý"}
    return _thao_tac_doi_ca(data.pin, ham)


@router.post("/api/quay/doi-ca/{doi_ca_id}/tra-loi")
def quay_tra_loi_doi_ca(doi_ca_id: int, data: TraLoiDoiCaInput, _may: dict = Depends(yeu_cau_may_quay)):
    return _thao_tac_doi_ca(data.pin, lambda conn, nv, bg: {
        "thong_diep": doi_ca.tra_loi(conn, nv["id"], doi_ca_id, data.dong_y, bg)})


@router.post("/api/quay/doi-ca/{doi_ca_id}/huy")
def quay_huy_doi_ca(doi_ca_id: int, data: PinInput, _may: dict = Depends(yeu_cau_may_quay)):
    def ham(conn, nv, bg):
        doi_ca.huy_de_nghi(conn, nv["id"], doi_ca_id, bg)
        return {"thong_diep": "Đã hủy đề nghị đổi ca"}
    return _thao_tac_doi_ca(data.pin, ham)


@router.get("/api/don-off")
def danh_sach_don_off(_: int = Depends(yeu_cau_dang_nhap)):
    """Đơn chờ duyệt (mọi ngày) + đơn đã xử lý có ngày off từ 30 ngày trước trở đi."""
    tu = (_bay_gio().date() - timedelta(days=30)).isoformat()
    conn = get_connection()
    try:
        return [dict(r) for r in conn.execute(
            "SELECT d.*, nv.ho_ten, nv.vi_tri FROM don_off d JOIN nhan_vien nv ON nv.id = d.nhan_vien_id "
            "WHERE d.trang_thai = 'cho_duyet' OR (d.ngay >= ? AND d.trang_thai <> 'da_huy') "
            "ORDER BY d.trang_thai <> 'cho_duyet', d.ngay, d.id", (tu,))]
    finally:
        conn.close()


@router.post("/api/don-off/{don_id}/duyet")
def duyet_don_off(don_id: int, _: int = Depends(yeu_cau_dang_nhap)):
    conn = get_connection()
    try:
        try:
            ca_go = off.duyet_don(conn, don_id, _bay_gio())
        except off.LoiOff as loi:
            raise _loi_off(loi)
        conn.commit()
        return {"ca_da_go": ca_go}
    finally:
        conn.close()


@router.post("/api/don-off/{don_id}/tu-choi")
def tu_choi_don_off(don_id: int, data: LyDoInput, _: int = Depends(yeu_cau_dang_nhap)):
    conn = get_connection()
    try:
        try:
            off.tu_choi_don(conn, don_id, data.ly_do, _bay_gio())
        except off.LoiOff as loi:
            raise _loi_off(loi)
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()
