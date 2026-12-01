"""
Sửa công (SPEC bước 5): chủ quán sửa giờ vào/ra, thêm ca bằng tay, hủy ca. Mọi lần đều ghi `lich_su_sua`.

Luật:
- Bắt buộc lý do (1–200 ký tự).
- Chỉ nhân viên đang làm: ca của người đã nghỉ không sửa / hủy / thêm được.
- Ca đã hủy không sửa, không khôi phục.
- Giờ ra sau giờ vào; một ca không dài quá 24 giờ; giờ vào/ra không ở tương lai.
- Không trùng giờ với ca chấm công hợp lệ khác của cùng nhân viên.
Các hàm không tự commit; controller commit sau khi gọi.
"""

from datetime import datetime, timedelta

from models.lich import VN_TZ, khoang_ca

GIO_TOI_DA_MOT_CA = 24


class LoiSuaCong(Exception):
    """Lỗi nghiệp vụ, thông điệp hiện thẳng cho chủ quán."""


def doc_gio(chuoi: str | None) -> datetime | None:
    """Nhận "YYYY-MM-DDTHH:MM" (ô nhập ngày giờ của trình duyệt) -> mốc giờ Việt Nam."""
    if not chuoi:
        return None
    try:
        gio = datetime.fromisoformat(chuoi)
    except ValueError:
        raise LoiSuaCong("Ngày giờ không hợp lệ")
    return gio.replace(tzinfo=VN_TZ, second=0, microsecond=0) if gio.tzinfo is None else gio


def hien_gio(gio: str | None) -> str:
    """'2026-12-01T09:10:00+07:00' -> '09:10 01/12/2026'; trống -> '(trống)'."""
    return datetime.fromisoformat(gio).strftime("%H:%M %d/%m/%Y") if gio else "(trống)"


def _mo_ta(gio_vao: str | None, gio_ra: str | None) -> str:
    return f"vào {hien_gio(gio_vao)} · ra {hien_gio(gio_ra)}"


def _ly_do(ly_do: str) -> str:
    ly_do = (ly_do or "").strip()
    if not ly_do or len(ly_do) > 200:
        raise LoiSuaCong("Lý do từ 1 đến 200 ký tự")
    return ly_do


def _kiem_tra_nhan_vien(conn, nhan_vien_id: int) -> None:
    nv = conn.execute("SELECT trang_thai FROM nhan_vien WHERE id = ?", (nhan_vien_id,)).fetchone()
    if nv is None:
        raise LoiSuaCong("Không tìm thấy nhân viên")
    if nv["trang_thai"] != "dang_lam":
        raise LoiSuaCong("Nhân viên đã nghỉ việc, không sửa công được")


def _kiem_tra_gio(conn, nhan_vien_id: int, vao: datetime, ra: datetime | None, bay_gio: datetime,
                  bo_qua_ca_id: int | None) -> None:
    if vao > bay_gio or (ra and ra > bay_gio):
        raise LoiSuaCong("Giờ vào / giờ ra không được ở tương lai")
    if ra is not None:
        if ra <= vao:
            raise LoiSuaCong("Giờ ra phải sau giờ vào")
        if ra - vao > timedelta(hours=GIO_TOI_DA_MOT_CA):
            raise LoiSuaCong(f"Một ca không dài quá {GIO_TOI_DA_MOT_CA} giờ")
    # Ca chưa có giờ ra coi như kéo dài tới bây giờ khi so trùng
    het = ra or bay_gio
    for c in conn.execute(
            "SELECT id, gio_vao, gio_ra FROM ca_lam WHERE nhan_vien_id = ? AND trang_thai = 'hop_le' AND id <> ?",
            (nhan_vien_id, bo_qua_ca_id or 0)):
        c_vao = datetime.fromisoformat(c["gio_vao"])
        c_ra = datetime.fromisoformat(c["gio_ra"]) if c["gio_ra"] else bay_gio
        if c_vao < het and vao < c_ra:
            raise LoiSuaCong(f"Trùng giờ với ca khác của nhân viên ({_mo_ta(c['gio_vao'], c['gio_ra'])})")


def _ghi_lich_su(conn, ca_id: int, cu: str, moi: str, nguoi_sua: str, ly_do: str, bay_gio: datetime) -> None:
    conn.execute(
        "INSERT INTO lich_su_sua (ca_lam_id, gia_tri_cu, gia_tri_moi, nguoi_sua, thoi_diem, ly_do) "
        "VALUES (?, ?, ?, ?, ?, ?)", (ca_id, cu, moi, nguoi_sua, bay_gio.isoformat(), ly_do))


def _lay_ca(conn, ca_id: int):
    ca = conn.execute("SELECT * FROM ca_lam WHERE id = ?", (ca_id,)).fetchone()
    if ca is None:
        raise LoiSuaCong("Không tìm thấy ca chấm công")
    if ca["trang_thai"] == "da_huy":
        raise LoiSuaCong("Ca đã hủy, không sửa được")
    _kiem_tra_nhan_vien(conn, ca["nhan_vien_id"])
    return ca


def sua_ca(conn, ca_id: int, gio_vao: str, gio_ra: str | None, ly_do: str, nguoi_sua: str,
           bay_gio: datetime) -> None:
    ly_do = _ly_do(ly_do)
    ca = _lay_ca(conn, ca_id)
    vao, ra = doc_gio(gio_vao), doc_gio(gio_ra)
    if vao is None:
        raise LoiSuaCong("Phải có giờ vào")
    _kiem_tra_gio(conn, ca["nhan_vien_id"], vao, ra, bay_gio, ca_id)
    moi_vao, moi_ra = vao.isoformat(), ra.isoformat() if ra else None
    if (moi_vao, moi_ra) == (ca["gio_vao"], ca["gio_ra"]):
        raise LoiSuaCong("Giờ vào / giờ ra chưa thay đổi")
    conn.execute("UPDATE ca_lam SET gio_vao = ?, gio_ra = ? WHERE id = ?", (moi_vao, moi_ra, ca_id))
    _ghi_lich_su(conn, ca_id, _mo_ta(ca["gio_vao"], ca["gio_ra"]), _mo_ta(moi_vao, moi_ra),
                 nguoi_sua, ly_do, bay_gio)


def them_ca(conn, nhan_vien_id: int, gio_vao: str, gio_ra: str, ly_do: str, nguoi_sua: str,
            bay_gio: datetime) -> int:
    """Thêm ca bằng tay (nguồn sua_tay), phải có cả giờ vào và giờ ra."""
    ly_do = _ly_do(ly_do)
    _kiem_tra_nhan_vien(conn, nhan_vien_id)
    vao, ra = doc_gio(gio_vao), doc_gio(gio_ra)
    if vao is None or ra is None:
        raise LoiSuaCong("Thêm ca phải có cả giờ vào và giờ ra")
    _kiem_tra_gio(conn, nhan_vien_id, vao, ra, bay_gio, None)
    cur = conn.execute(
        "INSERT INTO ca_lam (nhan_vien_id, gio_vao, gio_ra, nguon, trang_thai) VALUES (?, ?, ?, 'sua_tay', 'hop_le')",
        (nhan_vien_id, vao.isoformat(), ra.isoformat()))
    _ghi_lich_su(conn, cur.lastrowid, "(chưa có)", _mo_ta(vao.isoformat(), ra.isoformat()),
                 nguoi_sua, ly_do, bay_gio)
    return cur.lastrowid


def huy_ca(conn, ca_id: int, ly_do: str, nguoi_sua: str, bay_gio: datetime) -> None:
    ly_do = _ly_do(ly_do)
    ca = _lay_ca(conn, ca_id)
    conn.execute("UPDATE ca_lam SET trang_thai = 'da_huy' WHERE id = ?", (ca_id,))
    _ghi_lich_su(conn, ca_id, _mo_ta(ca["gio_vao"], ca["gio_ra"]), "Đã hủy", nguoi_sua, ly_do, bay_gio)


def _ca_lich_khop(conn, ca) -> dict | None:
    """Ca trong lịch khớp với lần chấm công (giống bảng lương): cùng người, cùng ngày vào ca,
    có thời gian chạm vào ca; nhiều ca khớp thì lấy ca bắt đầu gần giờ vào nhất."""
    vao = datetime.fromisoformat(ca["gio_vao"])
    ra = datetime.fromisoformat(ca["gio_ra"]) if ca["gio_ra"] else None
    ngay = vao.date().isoformat()
    cac = [c for c in conn.execute(
        "SELECT cm.ten, cm.gio_bat_dau, cm.gio_ket_thuc FROM lich_ca lc JOIN ca_mau cm ON cm.id = lc.ca_mau_id "
        "WHERE lc.nhan_vien_id = ? AND lc.ngay = ?", (ca["nhan_vien_id"], ngay))
        if vao < khoang_ca(ngay, c)[1] and (ra is None or ra > khoang_ca(ngay, c)[0])]
    if not cac:
        return None
    gan_nhat = min(cac, key=lambda c: abs((khoang_ca(ngay, c)[0] - vao).total_seconds()))
    bat_dau, ket_thuc = khoang_ca(ngay, gan_nhat)
    return {"ten": f"{gan_nhat['ten']} {gan_nhat['gio_bat_dau']}–{gan_nhat['gio_ket_thuc']}", "ket_thuc": ket_thuc}


def _dong(conn, ca, bay_gio: datetime, gio_qua_han: int) -> dict:
    d = dict(ca)
    khop = _ca_lich_khop(conn, ca)
    d["ca_lich"] = khop["ten"] if khop else None
    d["so_gio"] = (round((datetime.fromisoformat(ca["gio_ra"]) - datetime.fromisoformat(ca["gio_vao"]))
                         .total_seconds() / 3600, 2) if ca["gio_ra"] else None)
    # Chưa Ra ca nhưng vẫn trong giờ ca (+ số giờ quá hạn cho phép) = đang làm, chưa phải quên
    d["dang_trong_ca"] = bool(not ca["gio_ra"] and khop
                              and bay_gio <= khop["ket_thuc"] + timedelta(hours=gio_qua_han))
    return d


_CHON = ("SELECT cl.*, nv.ho_ten, nv.vi_tri, nv.trang_thai AS trang_thai_nv, "
         "(SELECT COUNT(*) FROM lich_su_sua ls WHERE ls.ca_lam_id = cl.id) AS so_lan_sua "
         "FROM ca_lam cl JOIN nhan_vien nv ON nv.id = cl.nhan_vien_id ")


def ca_thieu_ra(conn, bay_gio: datetime, gio_qua_han: int) -> list:
    rows = conn.execute(_CHON + "WHERE cl.trang_thai = 'hop_le' AND cl.gio_ra IS NULL ORDER BY cl.gio_vao")
    return [_dong(conn, r, bay_gio, gio_qua_han) for r in rows]


def ca_trong_thang(conn, tu: str, den: str, bay_gio: datetime, gio_qua_han: int,
                   nhan_vien_id: int | None = None) -> list:
    """Mọi ca (kể cả đã hủy) có giờ vào trong [tu, den] (ngày "YYYY-MM-DD")."""
    sql = _CHON + "WHERE substr(cl.gio_vao, 1, 10) BETWEEN ? AND ?"
    tham_so = [tu, den]
    if nhan_vien_id:
        sql += " AND cl.nhan_vien_id = ?"
        tham_so.append(nhan_vien_id)
    rows = conn.execute(sql + " ORDER BY cl.gio_vao, nv.ho_ten", tham_so)
    return [_dong(conn, r, bay_gio, gio_qua_han) for r in rows]


def lich_su(conn, ca_id: int) -> list:
    return [dict(r) for r in conn.execute(
        "SELECT * FROM lich_su_sua WHERE ca_lam_id = ? ORDER BY id DESC", (ca_id,))]
