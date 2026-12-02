"""
API chấm công: màn hình quầy (PIN, vào ca, ra ca), sửa công, khóa quầy, máy quầy.
"""

from datetime import datetime, timedelta
from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response
from pydantic import BaseModel
from typing import Optional
from models.quay import (
    ca_dang_mo,
    ca_vao_duoc,
    han_may,
    kich_hoat_may,
    kiem_tra_may,
    mo_khoa,
    so_giay_con_khoa,
)
from core.db import get_connection
from core.phu_thuoc import (
    DangNhapInput,
    LyDoInput,
    PinInput,
    TEN_COOKIE_MAY,
    _bay_gio,
    _dat_cookie_may,
    _khoang_thang,
    _lich_tuan_nay,
    _xac_thuc_chu_quan,
    _xac_thuc_quay,
    yeu_cau_dang_nhap,
    yeu_cau_may_quay,
)
from models.lich import doc_nguong
from models.luong import bang_luong_thang
from models import sua_cong
from models import doi_ca
from models import off

router = APIRouter()


class RaCaInput(PinInput):
    xac_nhan_som: bool = False  # Ra ca trước giờ kết thúc ca phải xác nhận lại


def _tinh_hinh_ca(conn, nhan_vien_id: int, bay_gio: datetime) -> dict:
    """Đọc lịch + chấm công đang mở của nhân viên, xét ca đang mở và ca vào được."""
    nguong = doc_nguong(conn)
    ca_mau = {r["id"]: dict(r) for r in conn.execute("SELECT * FROM ca_mau")}
    cham_cong_mo = [
        {"id": r["id"], "nhan_vien_id": nhan_vien_id,
         "gio_vao": datetime.fromisoformat(r["gio_vao"]), "gio_ra": None}
        for r in conn.execute(
            "SELECT id, gio_vao FROM ca_lam WHERE nhan_vien_id = ? AND gio_ra IS NULL "
            "AND trang_thai = 'hop_le'", (nhan_vien_id,))
    ]
    # Lịch từ ngày của ca mở cũ nhất (để ghép) tới ngày mai (ca qua đêm nối ca sáng hôm sau)
    tu = min([c["gio_vao"].date() for c in cham_cong_mo] + [bay_gio.date()]).isoformat()
    lich_nv = [dict(r) for r in conn.execute(
        "SELECT ngay, ca_mau_id, nhan_vien_id FROM lich_ca WHERE nhan_vien_id = ? AND ngay BETWEEN ? AND ?",
        (nhan_vien_id, tu, (bay_gio.date() + timedelta(days=1)).isoformat()))]
    dang_mo = ca_dang_mo(cham_cong_mo, lich_nv, ca_mau, bay_gio, nguong["gio_qua_han_ra_ca"])
    muc_vao, ly_do = ca_vao_duoc(lich_nv, ca_mau, bay_gio, nguong["phut_vao_som"])
    hom_nay = bay_gio.date().isoformat()
    return {
        "ca_mau": ca_mau,
        "dang_mo": dang_mo,
        "muc_vao": muc_vao,
        "ly_do_khong_vao": ly_do,
        "ca_hom_nay": sorted(
            ({"ten": ca_mau[m["ca_mau_id"]]["ten"], "gio_bat_dau": ca_mau[m["ca_mau_id"]]["gio_bat_dau"],
              "gio_ket_thuc": ca_mau[m["ca_mau_id"]]["gio_ket_thuc"]}
             for m in lich_nv if m["ngay"] == hom_nay),
            key=lambda x: x["gio_bat_dau"]),
    }


@router.post("/api/quay/pin")
def quay_nhap_pin(data: PinInput, _may: dict = Depends(yeu_cau_may_quay)):
    """Nhập PIN: trả thông tin để màn hình quầy hiện nút Vào ca / Ra ca."""
    bay_gio = _bay_gio()
    conn = get_connection()
    try:
        nv = _xac_thuc_quay(conn, data.pin, bay_gio)
        th = _tinh_hinh_ca(conn, nv["id"], bay_gio)
        nguong = doc_nguong(conn)
        luong = bang_luong_thang(conn, *_khoang_thang(bay_gio.strftime("%Y-%m")))
        cua_toi = next((d for d in luong["nhan_vien"] if d["id"] == nv["id"]), None)
        dang_mo = None
        if th["dang_mo"]:
            c, muc, ket_thuc = th["dang_mo"]
            dang_mo = {"ca": th["ca_mau"][muc["ca_mau_id"]]["ten"], "gio_vao": c["gio_vao"].strftime("%H:%M"),
                       "ket_thuc": ket_thuc.isoformat(), "ra_som": bay_gio < ket_thuc}
        return {
            "ho_ten": nv["ho_ten"],
            "nut": "ra_ca" if dang_mo else "vao_ca",
            "dang_mo": dang_mo,
            "vao_duoc": th["muc_vao"] is not None,
            "ly_do_khong_vao": th["ly_do_khong_vao"],
            "ca_hom_nay": th["ca_hom_nay"],
            "gio_cong_thang": cua_toi["gio_cong"] if cua_toi else 0,
            "tien_tam_tinh": cua_toi["so_tien"] if cua_toi else 0,
            "lich_tuan_nay": _lich_tuan_nay(conn, nv["id"]),
            "don_off": off.don_cua_nhan_vien(conn, nv["id"], bay_gio.date()),
            "off_tu_ngay": off.ngay_xin_som_nhat(bay_gio.date(), nguong["ngay_bao_truoc_off"]).isoformat(),
            "so_ngay_off_thang": nguong["so_ngay_off_thang"],
            "doi_ca": doi_ca.de_nghi_cua(conn, nv["id"], bay_gio),
        }
    finally:
        conn.close()


@router.post("/api/quay/vao-ca")
def quay_vao_ca(data: PinInput, _may: dict = Depends(yeu_cau_may_quay)):
    bay_gio = _bay_gio()
    conn = get_connection()
    try:
        nv = _xac_thuc_quay(conn, data.pin, bay_gio)
        th = _tinh_hinh_ca(conn, nv["id"], bay_gio)
        if th["dang_mo"]:
            raise HTTPException(status_code=400, detail="Bạn đang trong ca, hãy bấm Ra ca")
        if th["muc_vao"] is None:
            raise HTTPException(status_code=400, detail=th["ly_do_khong_vao"])
        conn.execute(
            "INSERT INTO ca_lam (nhan_vien_id, gio_vao, gio_ra, nguon, trang_thai) "
            "VALUES (?, ?, NULL, 'pin', 'hop_le')",
            (nv["id"], bay_gio.isoformat()),
        )
        conn.commit()
        ten_ca = th["ca_mau"][th["muc_vao"]["ca_mau_id"]]["ten"]
        return {"thong_diep": f"{nv['ho_ten']} đã vào ca {ten_ca} lúc {bay_gio:%H:%M}"}
    finally:
        conn.close()


@router.post("/api/quay/ra-ca")
def quay_ra_ca(data: RaCaInput, _may: dict = Depends(yeu_cau_may_quay)):
    bay_gio = _bay_gio()
    conn = get_connection()
    try:
        nv = _xac_thuc_quay(conn, data.pin, bay_gio)
        th = _tinh_hinh_ca(conn, nv["id"], bay_gio)
        if not th["dang_mo"]:
            raise HTTPException(status_code=400, detail="Bạn chưa vào ca nào đang mở")
        c, muc, ket_thuc = th["dang_mo"]
        if bay_gio < ket_thuc and not data.xac_nhan_som:
            raise HTTPException(
                status_code=409,
                detail=f"Ca kết thúc lúc {ket_thuc:%H:%M}. Bạn ra ca sớm, chắc chưa?",
            )
        conn.execute("UPDATE ca_lam SET gio_ra = ? WHERE id = ?", (bay_gio.isoformat(), c["id"]))
        conn.commit()
        return {"thong_diep": f"{nv['ho_ten']} đã ra ca lúc {bay_gio:%H:%M}"}
    finally:
        conn.close()


# ---------- Sửa công (chủ quán) ----------


class SuaCaInput(BaseModel):
    gio_vao: str  # "YYYY-MM-DDTHH:MM"
    gio_ra: Optional[str] = None
    ly_do: str



def _ten_chu_quan(conn, tai_khoan_id: int) -> str:
    return conn.execute("SELECT ten_dang_nhap FROM tai_khoan WHERE id = ?", (tai_khoan_id,)).fetchone()[0]


def _thao_tac_sua_cong(tai_khoan_id: int, ham):
    """Khung chung: chạy `ham(conn, ten_chu_quan, bay_gio)`, lỗi nghiệp vụ -> 400, rồi commit."""
    conn = get_connection()
    try:
        try:
            ket_qua = ham(conn, _ten_chu_quan(conn, tai_khoan_id), _bay_gio())
        except sua_cong.LoiSuaCong as loi:
            raise HTTPException(status_code=400, detail=str(loi))
        conn.commit()
        return ket_qua
    finally:
        conn.close()


@router.get("/api/sua-cong/ca-thieu")
def ds_ca_thieu(_: int = Depends(yeu_cau_dang_nhap)):
    """Ca theo lịch đã kết thúc chưa Vào + ca đã Vào chưa Ra (card "Ca thiếu check in-out")."""
    conn = get_connection()
    try:
        return sua_cong.ca_thieu_check(conn, _bay_gio(), doc_nguong(conn)["gio_qua_han_ra_ca"])
    finally:
        conn.close()


@router.get("/api/sua-cong/cho-xac-nhan")
def ds_cho_xac_nhan(_: int = Depends(yeu_cau_dang_nhap)):
    """Lượt chấm công có giờ Ra vượt ca chờ chủ quán xác nhận (card "Xác nhận giờ làm thêm")."""
    conn = get_connection()
    try:
        return sua_cong.ca_cho_xac_nhan_ra(conn, _bay_gio(), doc_nguong(conn)["gio_qua_han_ra_ca"])
    finally:
        conn.close()


@router.get("/api/sua-cong/thang")
def ds_ca_trong_thang(thang: str, _: int = Depends(yeu_cau_dang_nhap)):
    tu, den = _khoang_thang(thang)
    conn = get_connection()
    try:
        return sua_cong.lich_su_ca(conn, tu, den, _bay_gio(), doc_nguong(conn)["gio_qua_han_ra_ca"])
    finally:
        conn.close()


@router.put("/api/sua-cong/{ca_id}")
def sua_ca_lam(ca_id: int, data: SuaCaInput, tai_khoan_id: int = Depends(yeu_cau_dang_nhap)):
    def ham(conn, ten, bay_gio):
        sua_cong.sua_ca(conn, ca_id, data.gio_vao, data.gio_ra, data.ly_do, ten, bay_gio)
        return {"ok": True}
    return _thao_tac_sua_cong(tai_khoan_id, ham)


@router.post("/api/sua-cong/lich/{lich_ca_id}")
def nhap_cong_ca_lich(lich_ca_id: int, data: SuaCaInput, tai_khoan_id: int = Depends(yeu_cau_dang_nhap)):
    """Ca theo lịch chưa có chấm công: tạo bản ghi công từ giờ chủ quán nhập."""
    return _thao_tac_sua_cong(tai_khoan_id, lambda conn, ten, bg: {
        "id": sua_cong.nhap_cong_ca_lich(conn, lich_ca_id, data.gio_vao, data.gio_ra, data.ly_do, ten, bg)})


@router.post("/api/sua-cong/{ca_id}/huy")
def huy_ca_lam(ca_id: int, data: LyDoInput, tai_khoan_id: int = Depends(yeu_cau_dang_nhap)):
    def ham(conn, ten, bay_gio):
        sua_cong.huy_ca(conn, ca_id, data.ly_do, ten, bay_gio)
        return {"ok": True}
    return _thao_tac_sua_cong(tai_khoan_id, ham)


@router.post("/api/sua-cong/{ca_id}/xac-nhan-ra")
def xac_nhan_gio_ra(ca_id: int, data: LyDoInput, tai_khoan_id: int = Depends(yeu_cau_dang_nhap)):
    """Chủ quán xác nhận giờ Ra vượt ca lịch / phủ qua khoảng nghỉ (đã hỏi lại nhân viên)."""
    def ham(conn, ten, bay_gio):
        sua_cong.xac_nhan_ra(conn, ca_id, data.ly_do, ten, bay_gio)
        return {"ok": True}
    return _thao_tac_sua_cong(tai_khoan_id, ham)


@router.get("/api/sua-cong/{ca_id}/lich-su")
def xem_lich_su_sua(ca_id: int, _: int = Depends(yeu_cau_dang_nhap)):
    conn = get_connection()
    try:
        return sua_cong.lich_su(conn, ca_id)
    finally:
        conn.close()


@router.get("/api/cai-dat/khoa-quay")
def xem_khoa_quay(_: int = Depends(yeu_cau_dang_nhap)):
    conn = get_connection()
    try:
        return {"so_giay_con_khoa": so_giay_con_khoa(conn, _bay_gio())}
    finally:
        conn.close()


@router.post("/api/cai-dat/khoa-quay/mo")
def mo_khoa_quay(_: int = Depends(yeu_cau_dang_nhap)):
    conn = get_connection()
    try:
        mo_khoa(conn)
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


# ---------- Máy quầy: kích hoạt (công khai) và quản lý (chủ quán) ----------


class KichHoatInput(DangNhapInput):
    ten_may: str


@router.get("/api/quay/trang-thai")
def trang_thai_may(response: Response, the: Optional[str] = Cookie(default=None, alias=TEN_COOKIE_MAY)):
    """Trang /quay hỏi: máy này đã được kích hoạt chưa."""
    conn = get_connection()
    try:
        may = kiem_tra_may(conn, the, _bay_gio())
    finally:
        conn.close()
    if may is None:
        return {"da_kich_hoat": False}
    _dat_cookie_may(response, the)
    return {"da_kich_hoat": True, "ten_may": may["ten_may"]}


@router.post("/api/quay/kich-hoat")
def kich_hoat_may_quay(data: KichHoatInput, request: Request, response: Response):
    ten_may = data.ten_may.strip()
    if not ten_may or len(ten_may) > 50:
        raise HTTPException(status_code=400, detail="Tên máy từ 1 đến 50 ký tự")
    conn = get_connection()
    try:
        _xac_thuc_chu_quan(conn, data, request, "kích hoạt máy quầy")
        the = kich_hoat_may(conn, ten_may, _bay_gio())
    finally:
        conn.close()
    _dat_cookie_may(response, the)
    return {"da_kich_hoat": True, "ten_may": ten_may}


@router.get("/api/cai-dat/may-quay")
def danh_sach_may_quay(_: int = Depends(yeu_cau_dang_nhap)):
    conn = get_connection()
    try:
        return [
            {"id": m["id"], "ten_may": m["ten_may"], "kich_hoat_luc": m["kich_hoat_luc"],
             "lan_dung_cuoi": m["lan_dung_cuoi"], "het_han": han_may(m["lan_dung_cuoi"]).isoformat()}
            for m in conn.execute("SELECT * FROM may_quay ORDER BY id")
        ]
    finally:
        conn.close()


@router.delete("/api/cai-dat/may-quay/{may_id}")
def thu_hoi_may_quay(may_id: int, _: int = Depends(yeu_cau_dang_nhap)):
    """Thu hồi = xóa hẳn; máy đó mở /quay sẽ phải kích hoạt lại."""
    conn = get_connection()
    try:
        if conn.execute("DELETE FROM may_quay WHERE id = ?", (may_id,)).rowcount == 0:
            raise HTTPException(status_code=404, detail="Không tìm thấy máy quầy")
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()
