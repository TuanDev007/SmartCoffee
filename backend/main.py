"""
Backend FastAPI cho Smart Cafe mini: đăng nhập, nhân sự, xếp ca, chấm công, sửa công, bảng lương, trợ lý Moki.
"""

import calendar
import json
import secrets
from datetime import datetime, timedelta, timezone
from datetime import date
from typing import Literal, Optional

from fastapi import Cookie, Depends, FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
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
from bao_mat import TaiKhoanBiKhoa, kiem_tra_mat_khau
from db import get_connection
from ho_so import (
    COT_NHAN_VIEN,
    DUNG_LUONG_TOI_DA,
    ds_nhan_vien,
    LOAI_FILE,
    THU_MUC_FILE,
    kiem_tra_file,
    kiem_tra_thong_tin,
    ten_file_luu,
    truong_thieu,
)
from lich import doc_nguong, gio_cong_nhan_vien_dang_lam, kiem_tra_tuan
from luong import PHU_CAP_DEM_TOI_THIEU, bang_luong_thang, doc_phu_cap_dem, tao_file_excel
import doi_ca
import off
import sua_cong
import tro_ly_ai
from cong_cu_ai import LoiTool, chay_tool
from ket_noi_llm import LoiLLM
from quay import (
    NGAY_GIU_MAY,
    LoiQuay,
    bao_may_sap_het_han,
    ca_dang_mo,
    ca_vao_duoc,
    han_may,
    kich_hoat_may,
    kiem_tra_may,
    mo_khoa,
    so_giay_con_khoa,
    xac_thuc_pin,
)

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


@app.post("/api/dang-nhap")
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
    # Không có ô PIN: hệ thống tự sinh PIN khi thêm mới


class SuaNhanVienInput(ThongTinHoSo):
    ho_ten: str
    sdt: str = ""
    vi_tri: Literal["pha_che", "phuc_vu", "thu_ngan"]
    trang_thai: str  # 'dang_lam' hoặc 'nghi'
    # Đổi PIN không làm ở đây mà qua API cấp PIN mới (trang Cài đặt)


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


def _khoang_thang(thang: str):
    """ "YYYY-MM" -> (ngày đầu tháng, ngày cuối tháng) dạng "YYYY-MM-DD"."""
    try:
        ngay_dau = date.fromisoformat(f"{thang}-01")
    except ValueError:
        raise HTTPException(status_code=400, detail="Tháng phải có dạng YYYY-MM")
    ngay_cuoi = ngay_dau.replace(day=calendar.monthrange(ngay_dau.year, ngay_dau.month)[1])
    return ngay_dau.isoformat(), ngay_cuoi.isoformat()


@app.get("/api/nhan-vien")
def danh_sach_nhan_vien(_: int = Depends(yeu_cau_dang_nhap)):
    """Trả danh sách nhân viên kèm đơn giá giờ đang áp dụng và tình trạng hồ sơ."""
    conn = get_connection()
    try:
        return ds_nhan_vien(conn)
    finally:
        conn.close()


@app.post("/api/nhan-vien")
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


@app.put("/api/nhan-vien/{nhan_vien_id}")
def sua_nhan_vien(nhan_vien_id: int, data: SuaNhanVienInput, _: int = Depends(yeu_cau_dang_nhap)):
    if data.trang_thai not in ("dang_lam", "nghi"):
        raise HTTPException(status_code=400, detail="Trạng thái không hợp lệ")
    ho_so = _ho_so_sach(data)

    conn = get_connection()
    try:
        ton_tai = conn.execute(
            "SELECT id FROM nhan_vien WHERE id = ?", (nhan_vien_id,)
        ).fetchone()
        if ton_tai is None:
            raise HTTPException(status_code=404, detail="Không tìm thấy nhân viên")

        conn.execute(
            "UPDATE nhan_vien SET ho_ten=?, sdt=?, vi_tri=?, trang_thai=?, "
            "so_cccd=?, dia_chi=?, ngan_hang=?, so_tai_khoan=? WHERE id=?",
            (data.ho_ten, data.sdt, data.vi_tri, data.trang_thai, *ho_so, nhan_vien_id),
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


# ---------- Hồ sơ nhân viên ----------


def _lich_tuan_nay(conn, nhan_vien_id: int) -> list:
    """Các ca được xếp trong tuần hiện tại (thứ Hai -> Chủ nhật) của một nhân viên."""
    thu_hai = _thu_hai(datetime.now(VN_TZ).date().isoformat())
    return [dict(r) for r in conn.execute(
        "SELECT l.ngay, c.ten, c.gio_bat_dau, c.gio_ket_thuc FROM lich_ca l "
        "JOIN ca_mau c ON c.id = l.ca_mau_id "
        "WHERE l.nhan_vien_id = ? AND l.ngay BETWEEN ? AND ? ORDER BY l.ngay, c.gio_bat_dau",
        (nhan_vien_id, thu_hai.isoformat(), (thu_hai + timedelta(days=6)).isoformat()))]


@app.get("/api/nhan-vien/{nhan_vien_id}")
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


@app.post("/api/nhan-vien/{nhan_vien_id}/ho-so-file")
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


@app.get("/api/ho-so-file/{file_id}")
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


@app.delete("/api/ho-so-file/{file_id}")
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


@app.get("/api/ca-mau")
def danh_sach_ca_mau(_: int = Depends(yeu_cau_dang_nhap)):
    conn = get_connection()
    try:
        return [dict(r) for r in conn.execute("SELECT * FROM ca_mau ORDER BY gio_bat_dau")]
    finally:
        conn.close()


@app.post("/api/ca-mau")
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


@app.put("/api/ca-mau/{ca_mau_id}")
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


@app.delete("/api/ca-mau/{ca_mau_id}")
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


@app.get("/api/cai-dat/nguong")
def xem_nguong(_: int = Depends(yeu_cau_dang_nhap)):
    conn = get_connection()
    try:
        return doc_nguong(conn)
    finally:
        conn.close()


@app.put("/api/cai-dat/nguong")
def sua_nguong(data: NguongInput, _: int = Depends(yeu_cau_dang_nhap)):
    gia_tri = data.model_dump()
    if data.phut_vao_som < 0:  # 0 = chỉ được vào đúng giờ ca
        raise HTTPException(status_code=400, detail="Số phút vào sớm không được âm")
    if min(v for k, v in gia_tri.items() if k != "phut_vao_som") <= 0:
        raise HTTPException(status_code=400, detail="Các ngưỡng phải lớn hơn 0")
    if data.ngay_bao_het_han_may >= NGAY_GIU_MAY:
        raise HTTPException(status_code=400, detail=f"Số ngày báo trước phải nhỏ hơn {NGAY_GIU_MAY}")
    conn = get_connection()
    try:
        for khoa, so in gia_tri.items():
            conn.execute("UPDATE cai_dat SET gia_tri = ? WHERE khoa = ?", (so, khoa))
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


class PhuCapDemInput(BaseModel):
    muc: int  # %
    hieu_rui_ro: bool = False  # bắt buộc True nếu muc < 30


@app.get("/api/cai-dat/phu-cap-dem")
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


@app.put("/api/cai-dat/phu-cap-dem")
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


@app.get("/api/bang-luong")
def xem_bang_luong(thang: str, _: int = Depends(yeu_cau_dang_nhap)):
    """Bảng lương tháng "YYYY-MM": mọi nhân viên có công trong tháng (kể cả đã nghỉ)."""
    conn = get_connection()
    try:
        return bang_luong_thang(conn, *_khoang_thang(thang))
    finally:
        conn.close()


@app.get("/api/bang-luong/excel")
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


# ---------- Lịch ca ----------


def _thu_hai(ngay_bat_ky: str) -> date:
    """Nhận một ngày "YYYY-MM-DD", trả về thứ Hai của tuần chứa ngày đó."""
    try:
        ngay = date.fromisoformat(ngay_bat_ky)
    except ValueError:
        raise HTTPException(status_code=400, detail="Ngày phải có dạng YYYY-MM-DD")
    return ngay - timedelta(days=ngay.weekday())


@app.get("/api/lich-ca")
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


@app.post("/api/lich-ca")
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


@app.delete("/api/lich-ca/{lich_ca_id}")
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


@app.get("/api/lich-ca/kiem-tra")
def kiem_tra_lich_tuan(tu: str, _: int = Depends(yeu_cau_dang_nhap)):
    """Chạy 5 mục kiểm tra cho tuần chứa ngày `tu`."""
    conn = get_connection()
    try:
        return kiem_tra_tuan(conn, _thu_hai(tu))
    finally:
        conn.close()


@app.get("/api/lich-ca/gio-cong")
def gio_cong_thang(thang: str, _: int = Depends(yeu_cau_dang_nhap)):
    """Giờ đã làm thật và giờ theo lịch (cả tháng) của nhân viên đang làm, tháng dạng "YYYY-MM"."""
    tu, den = _khoang_thang(thang)
    conn = get_connection()
    try:
        return gio_cong_nhan_vien_dang_lam(conn, tu, den)
    finally:
        conn.close()


# ---------- Màn hình quầy (chấm công bằng PIN) ----------
# Các API này KHÔNG cần đăng nhập chủ quán: mỗi lần gọi đều gửi kèm PIN và kiểm tra lại PIN.


class PinInput(BaseModel):
    pin: str


class RaCaInput(PinInput):
    xac_nhan_som: bool = False  # Ra ca trước giờ kết thúc ca phải xác nhận lại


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
    # Lịch từ ngày của ca mở cũ nhất (để ghép) tới hôm nay
    tu = min([c["gio_vao"].date() for c in cham_cong_mo] + [bay_gio.date()]).isoformat()
    lich_nv = [dict(r) for r in conn.execute(
        "SELECT ngay, ca_mau_id, nhan_vien_id FROM lich_ca WHERE nhan_vien_id = ? AND ngay BETWEEN ? AND ?",
        (nhan_vien_id, tu, bay_gio.date().isoformat()))]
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


@app.post("/api/quay/pin")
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


@app.post("/api/quay/vao-ca")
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


@app.post("/api/quay/ra-ca")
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


# ---------- Xin off ----------


class GuiOffInput(PinInput):
    ngay: str
    ly_do: str


class LyDoInput(BaseModel):
    ly_do: str


def _loi_off(loi: off.LoiOff):
    return HTTPException(status_code=400, detail=str(loi))


@app.post("/api/quay/off")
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


@app.post("/api/quay/off/{don_id}/huy")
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


# ---------- Sửa công (chủ quán) ----------


class SuaCaInput(BaseModel):
    gio_vao: str  # "YYYY-MM-DDTHH:MM"
    gio_ra: Optional[str] = None
    ly_do: str


class ThemCaInput(SuaCaInput):
    nhan_vien_id: int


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


@app.get("/api/sua-cong/thieu-ra-ca")
def ds_thieu_ra_ca(_: int = Depends(yeu_cau_dang_nhap)):
    conn = get_connection()
    try:
        return sua_cong.ca_thieu_ra(conn, _bay_gio(), doc_nguong(conn)["gio_qua_han_ra_ca"])
    finally:
        conn.close()


@app.get("/api/sua-cong/thang")
def ds_ca_trong_thang(thang: str, nhan_vien_id: Optional[int] = None, _: int = Depends(yeu_cau_dang_nhap)):
    tu, den = _khoang_thang(thang)
    conn = get_connection()
    try:
        return sua_cong.ca_trong_thang(conn, tu, den, _bay_gio(), doc_nguong(conn)["gio_qua_han_ra_ca"],
                                       nhan_vien_id)
    finally:
        conn.close()


@app.put("/api/sua-cong/{ca_id}")
def sua_ca_lam(ca_id: int, data: SuaCaInput, tai_khoan_id: int = Depends(yeu_cau_dang_nhap)):
    def ham(conn, ten, bay_gio):
        sua_cong.sua_ca(conn, ca_id, data.gio_vao, data.gio_ra, data.ly_do, ten, bay_gio)
        return {"ok": True}
    return _thao_tac_sua_cong(tai_khoan_id, ham)


@app.post("/api/sua-cong")
def them_ca_lam(data: ThemCaInput, tai_khoan_id: int = Depends(yeu_cau_dang_nhap)):
    return _thao_tac_sua_cong(tai_khoan_id, lambda conn, ten, bg: {
        "id": sua_cong.them_ca(conn, data.nhan_vien_id, data.gio_vao, data.gio_ra, data.ly_do, ten, bg)})


@app.post("/api/sua-cong/{ca_id}/huy")
def huy_ca_lam(ca_id: int, data: LyDoInput, tai_khoan_id: int = Depends(yeu_cau_dang_nhap)):
    def ham(conn, ten, bay_gio):
        sua_cong.huy_ca(conn, ca_id, data.ly_do, ten, bay_gio)
        return {"ok": True}
    return _thao_tac_sua_cong(tai_khoan_id, ham)


@app.get("/api/sua-cong/{ca_id}/lich-su")
def xem_lich_su_sua(ca_id: int, _: int = Depends(yeu_cau_dang_nhap)):
    conn = get_connection()
    try:
        return sua_cong.lich_su(conn, ca_id)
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


@app.post("/api/quay/doi-ca/lua-chon")
def quay_lua_chon_doi_ca(data: PinInput, _may: dict = Depends(yeu_cau_may_quay)):
    return _thao_tac_doi_ca(data.pin, lambda conn, nv, bg: doi_ca.lua_chon(conn, nv["id"], bg))


@app.post("/api/quay/doi-ca")
def quay_gui_doi_ca(data: DoiCaInput, _may: dict = Depends(yeu_cau_may_quay)):
    def ham(conn, nv, bg):
        doi_ca.gui_de_nghi(conn, nv["id"], data.ca_cua_toi, data.ca_doi_lay, bg)
        return {"thong_diep": "Đã gửi đề nghị đổi ca, chờ người kia đồng ý"}
    return _thao_tac_doi_ca(data.pin, ham)


@app.post("/api/quay/doi-ca/{doi_ca_id}/tra-loi")
def quay_tra_loi_doi_ca(doi_ca_id: int, data: TraLoiDoiCaInput, _may: dict = Depends(yeu_cau_may_quay)):
    return _thao_tac_doi_ca(data.pin, lambda conn, nv, bg: {
        "thong_diep": doi_ca.tra_loi(conn, nv["id"], doi_ca_id, data.dong_y, bg)})


@app.post("/api/quay/doi-ca/{doi_ca_id}/huy")
def quay_huy_doi_ca(doi_ca_id: int, data: PinInput, _may: dict = Depends(yeu_cau_may_quay)):
    def ham(conn, nv, bg):
        doi_ca.huy_de_nghi(conn, nv["id"], doi_ca_id, bg)
        return {"thong_diep": "Đã hủy đề nghị đổi ca"}
    return _thao_tac_doi_ca(data.pin, ham)


@app.get("/api/don-off")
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


@app.post("/api/don-off/{don_id}/duyet")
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


@app.post("/api/don-off/{don_id}/tu-choi")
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


@app.get("/api/cai-dat/khoa-quay")
def xem_khoa_quay(_: int = Depends(yeu_cau_dang_nhap)):
    conn = get_connection()
    try:
        return {"so_giay_con_khoa": so_giay_con_khoa(conn, _bay_gio())}
    finally:
        conn.close()


@app.post("/api/cai-dat/khoa-quay/mo")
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


@app.get("/api/quay/trang-thai")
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


@app.post("/api/quay/kich-hoat")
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


@app.get("/api/cai-dat/may-quay")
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


@app.delete("/api/cai-dat/may-quay/{may_id}")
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


# ---------- Cảnh báo cho chủ quán (thanh đỏ / vàng ở trang quản lý) ----------


@app.get("/api/thong-bao/canh-bao")
def xem_canh_bao(_: int = Depends(yeu_cau_dang_nhap)):
    """Trang quản lý gọi mỗi 1 phút. Tiện thể kiểm tra máy quầy sắp hết hạn."""
    conn = get_connection()
    try:
        bao_may_sap_het_han(conn, _bay_gio(), doc_nguong(conn)["ngay_bao_het_han_may"])
        return [
            dict(r) for r in conn.execute(
                "SELECT id, loai, noi_dung, tao_luc FROM thong_bao WHERE gui_cho = 'chu_quan' "
                "AND da_xem = 0 AND loai IN ('xam_nhap', 'may_het_han', 'don_off', 'doi_ca') ORDER BY id")
        ]
    finally:
        conn.close()


@app.post("/api/thong-bao/{thong_bao_id}/da-xem")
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


@app.get("/api/cai-dat/email-canh-bao")
def xem_email_canh_bao(_: int = Depends(yeu_cau_dang_nhap)):
    conn = get_connection()
    try:
        row = conn.execute("SELECT gia_tri FROM cai_dat WHERE khoa = 'email_canh_bao'").fetchone()
        return {"email": row["gia_tri"] if row else ""}
    finally:
        conn.close()


@app.put("/api/cai-dat/email-canh-bao")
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


# ---------- Trợ lý Moki (AI Dashboard) ----------
# Một hội thoại chung lưu ở bảng tin_nhan_ai. Câu trả lời gửi dần về trình duyệt dạng NDJSON
# (mỗi dòng một JSON), xem các loại sự kiện ở đầu tro_ly_ai.py.


class CauHoiInput(BaseModel):
    cau_hoi: str


class WorkspaceInput(BaseModel):
    tool: str
    tham_so: dict = {}


def _dong_tin_nhan(r) -> dict:
    return {"id": r["id"], "vai_tro": r["vai_tro"], "noi_dung": r["noi_dung"],
            "workspace": json.loads(r["workspace"]) if r["workspace"] else None, "tao_luc": r["tao_luc"]}


@app.get("/api/ai/lich-su")
def lich_su_ai(_: int = Depends(yeu_cau_dang_nhap)):
    conn = get_connection()
    try:
        return [_dong_tin_nhan(r) for r in conn.execute("SELECT * FROM tin_nhan_ai ORDER BY id")]
    finally:
        conn.close()


@app.delete("/api/ai/lich-su")
def xoa_lich_su_ai(_: int = Depends(yeu_cau_dang_nhap)):
    conn = get_connection()
    try:
        conn.execute("DELETE FROM tin_nhan_ai")
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


@app.post("/api/ai/chat")
def hoi_moki(data: CauHoiInput, tai_khoan_id: int = Depends(yeu_cau_dang_nhap)):
    cau_hoi = data.cau_hoi.strip()
    if not cau_hoi or len(cau_hoi) > 1000:
        raise HTTPException(status_code=400, detail="Câu hỏi từ 1 đến 1000 ký tự")
    bay_gio = _bay_gio()
    conn = get_connection()
    try:
        conn.execute("INSERT INTO tin_nhan_ai (vai_tro, noi_dung, tao_luc) VALUES ('user', ?, ?)",
                     (cau_hoi, bay_gio.isoformat()))
        conn.commit()
        gan_day = conn.execute(
            "SELECT vai_tro, noi_dung, hoi_lai FROM tin_nhan_ai ORDER BY id DESC LIMIT ?", (tro_ly_ai.SO_TIN_GUI,)
        ).fetchall()
    finally:
        conn.close()
    lich_su = [{"role": r["vai_tro"], "content": r["noi_dung"], "hoi_lai": bool(r["hoi_lai"])}
               for r in reversed(gan_day)]

    def gui_dan():
        # Generator chạy ở luồng khác: mỗi lần cần DB thì mở kết nối riêng rồi đóng ngay
        try:
            for su_kien in tro_ly_ai.tra_loi(lich_su, tai_khoan_id, bay_gio):
                if su_kien["loai"] == "xong":
                    ws = su_kien["workspace"]
                    c = get_connection()
                    try:
                        c.execute("INSERT INTO tin_nhan_ai (vai_tro, noi_dung, workspace, tao_luc, hoi_lai) "
                                  "VALUES ('assistant', ?, ?, ?, ?)",
                                  (su_kien["noi_dung"], json.dumps(ws, ensure_ascii=False) if ws else None,
                                   _bay_gio().isoformat(), int(su_kien.get("hoi_lai", False))))
                        c.commit()
                    finally:
                        c.close()
                yield json.dumps(su_kien, ensure_ascii=False, default=str) + "\n"
        except LoiLLM as loi:
            yield json.dumps({"loai": "loi", "noi_dung": str(loi)}, ensure_ascii=False) + "\n"

    return StreamingResponse(gui_dan(), media_type="application/x-ndjson")


@app.post("/api/ai/workspace")
def chay_lai_workspace(data: WorkspaceInput, tai_khoan_id: int = Depends(yeu_cau_dang_nhap)):
    """F5 trang Dashboard: gọi lại tool của kết quả cuối để lấy số mới (không dùng số đã lưu)."""
    try:
        kq = chay_tool(data.tool, data.tham_so, tai_khoan_id)
    except LoiTool as loi:
        raise HTTPException(status_code=400, detail=str(loi))
    return {"tool": data.tool, "tham_so": kq["tham_so"], "component": kq["component"], "data": kq["data"]}
