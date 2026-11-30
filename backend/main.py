"""
Backend FastAPI cho Smart Cafe mini — bước 2 (đăng nhập + quản lý nhân viên).
"""

import calendar
import secrets
from datetime import datetime, timedelta, timezone
from datetime import date
from typing import Literal, Optional

from fastapi import Cookie, Depends, FastAPI, File, Form, HTTPException, Response, UploadFile
from fastapi.responses import FileResponse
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
from ho_so import (
    DUNG_LUONG_TOI_DA,
    LOAI_FILE,
    THU_MUC_FILE,
    kiem_tra_file,
    kiem_tra_thong_tin,
    ten_file_luu,
    truong_thieu,
)
from lich import doc_nguong, gio_cong_khoang, kiem_tra_tuan
from luong import PHU_CAP_DEM_TOI_THIEU, bang_luong_thang, doc_phu_cap_dem, tao_file_excel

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


# Các cột trả cho giao diện; KHÔNG gồm pin_hash
COT_NHAN_VIEN = "id, ho_ten, sdt, vi_tri, trang_thai, ngay_vao, so_cccd, dia_chi, ngan_hang, so_tai_khoan"


@app.get("/api/nhan-vien")
def danh_sach_nhan_vien(_: int = Depends(yeu_cau_dang_nhap)):
    """Trả danh sách nhân viên kèm đơn giá giờ đang áp dụng và tình trạng hồ sơ."""
    conn = get_connection()
    try:
        rows = conn.execute(f"SELECT {COT_NHAN_VIEN} FROM nhan_vien ORDER BY id").fetchall()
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
            nv["truong_thieu"] = truong_thieu(nv)
            ket_qua.append(nv)
        return ket_qua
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

        thu_hai = _thu_hai(datetime.now(VN_TZ).date().isoformat())
        nv["lich_tuan_nay"] = [dict(r) for r in conn.execute(
            "SELECT l.ngay, c.ten, c.gio_bat_dau, c.gio_ket_thuc FROM lich_ca l "
            "JOIN ca_mau c ON c.id = l.ca_mau_id "
            "WHERE l.nhan_vien_id = ? AND l.ngay BETWEEN ? AND ? ORDER BY l.ngay, c.gio_bat_dau",
            (nhan_vien_id, thu_hai.isoformat(), (thu_hai + timedelta(days=6)).isoformat()))]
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
    if min(gia_tri.values()) <= 0:
        raise HTTPException(status_code=400, detail="Các ngưỡng phải lớn hơn 0")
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
        gio_cong = gio_cong_khoang(conn, tu, den)
        dang_lam = conn.execute(
            "SELECT id, ho_ten, vi_tri FROM nhan_vien WHERE trang_thai = 'dang_lam'"
        ).fetchall()
        ket_qua = [{**dict(nv), **gio_cong[nv["id"]]} for nv in dang_lam]
        # Người nhiều giờ theo lịch lên trên
        ket_qua.sort(key=lambda x: (-x["gio_theo_lich"], -x["gio_da_lam"], x["ho_ten"]))
        return ket_qua
    finally:
        conn.close()
