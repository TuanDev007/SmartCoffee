"""
Sửa công (SPEC bước 5): chủ quán sửa giờ vào/ra, nhập công cho ca theo lịch chưa có chấm công, hủy ca.
Mọi lần đều ghi `lich_su_sua`.

Luật:
- Bắt buộc lý do (1–200 ký tự).
- Chỉ nhân viên đang làm: ca của người đã nghỉ không sửa / hủy / thêm được. Riêng xác nhận giờ Ra:
  người đã nghỉ vẫn xác nhận được các ca trong tháng của ngày làm cuối (nhan_vien.ngay_lam_cuoi).
- Ca đã hủy không sửa, không khôi phục.
- Giờ ra sau giờ vào; một ca không dài quá 24 giờ; giờ vào/ra không ở tương lai.
- Không trùng giờ với ca chấm công hợp lệ khác của cùng nhân viên.
Các hàm không tự commit; controller commit sau khi gọi.
"""

import calendar
from datetime import date, datetime, timedelta

from models.ho_so import ngay_lam_cuoi
from models.lich import (VN_TZ, ca_khop, cac_ca_khop, cham_cong_khop, chuoi_ca_lien, khoang_ca, lich_su_mien_ra,
                         mien_ra_tai, ngay_sau, phut_cho_xac_nhan_ra)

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
    # Ca chưa có giờ Ra: khi so trùng chỉ coi là kéo dài tới bây giờ, tối đa 24 giờ từ giờ Vào
    # (chỉ để so trùng, không lưu giờ Ra, không tính công)
    toi_da = timedelta(hours=GIO_TOI_DA_MOT_CA)
    het = ra or min(bay_gio, vao + toi_da)
    for c in conn.execute(
            "SELECT id, gio_vao, gio_ra FROM ca_lam WHERE nhan_vien_id = ? AND trang_thai = 'hop_le' AND id <> ?",
            (nhan_vien_id, bo_qua_ca_id or 0)):
        c_vao = datetime.fromisoformat(c["gio_vao"])
        c_ra = datetime.fromisoformat(c["gio_ra"]) if c["gio_ra"] else min(bay_gio, c_vao + toi_da)
        if c_vao < het and vao < c_ra:
            raise LoiSuaCong(f"Trùng giờ với ca khác của nhân viên ({_mo_ta(c['gio_vao'], c['gio_ra'])})")


def _ghi_lich_su(conn, ca_id: int, cu: str, moi: str, nguoi_sua: str, ly_do: str, bay_gio: datetime) -> None:
    conn.execute(
        "INSERT INTO lich_su_sua (ca_lam_id, gia_tri_cu, gia_tri_moi, nguoi_sua, thoi_diem, ly_do) "
        "VALUES (?, ?, ?, ?, ?, ?)", (ca_id, cu, moi, nguoi_sua, bay_gio.isoformat(), ly_do))


def _lay_ca(conn, ca_id: int, chi_nv_dang_lam: bool = True):
    ca = conn.execute("SELECT * FROM ca_lam WHERE id = ?", (ca_id,)).fetchone()
    if ca is None:
        raise LoiSuaCong("Không tìm thấy ca chấm công")
    if ca["trang_thai"] == "da_huy":
        raise LoiSuaCong("Ca đã hủy, không sửa được")
    if chi_nv_dang_lam:
        _kiem_tra_nhan_vien(conn, ca["nhan_vien_id"])
    return ca


def _loi_xac_nhan_nv(conn, nhan_vien_id: int, trang_thai_nv: str, ngay_ra: str) -> str | None:
    """Lý do không xác nhận giờ Ra được vì nhân viên đã nghỉ; None nếu được.
    Người đã nghỉ chỉ xác nhận được lượt có NGÀY CỦA GIỜ RA thực tế trong tháng của ngày làm cuối
    (ca qua đêm 31/12 → 01/01 thuộc tháng 01). Không cắt giờ: lương vẫn chia theo từng ngày."""
    if trang_thai_nv == "dang_lam":
        return None
    cuoi = ngay_lam_cuoi(conn, nhan_vien_id)
    if not cuoi:
        return "Nhân viên đã nghỉ việc nhưng chưa có ngày làm cuối: nhập ngày làm cuối ở trang Nhân viên trước"
    if ngay_ra[:7] != cuoi[:7]:
        return (f"Nhân viên đã nghỉ việc: chỉ xác nhận được giờ Ra các ca trong tháng làm cuối "
                f"({cuoi[5:7]}/{cuoi[:4]})")
    return None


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
    cu = _mo_ta(ca["gio_vao"], ca["gio_ra"])
    if moi_ra == ca["gio_ra"]:
        # Chỉ sửa giờ Vào: xác nhận giờ Ra (nếu có) giữ nguyên
        conn.execute("UPDATE ca_lam SET gio_vao = ? WHERE id = ?", (moi_vao, ca_id))
    else:
        # Sửa giờ Ra thì xác nhận giờ Ra cũ (nếu có) mất hiệu lực: phần vượt lịch lại chờ xác nhận
        conn.execute("UPDATE ca_lam SET gio_vao = ?, gio_ra = ?, ra_xac_nhan = NULL, nguoi_xac_nhan_ra = NULL, "
                     "thoi_diem_xac_nhan_ra = NULL, ly_do_xac_nhan_ra = NULL WHERE id = ?", (moi_vao, moi_ra, ca_id))
        if ca["ra_xac_nhan"] and ca["ra_xac_nhan"] == ca["gio_ra"]:
            cu += " · giờ Ra đã xác nhận (hủy xác nhận do sửa giờ Ra)"
    _ghi_lich_su(conn, ca_id, cu, _mo_ta(moi_vao, moi_ra), nguoi_sua, ly_do, bay_gio)


def _c_tinh(ca, lich_su_mien: list = ()) -> dict:
    """Bản ghi ca_lam -> dạng dùng cho models.lich (giờ kiểu datetime, cờ giờ Ra đã xác nhận,
    ngưỡng ra trễ miễn xác nhận có hiệu lực tại giờ Vào; lich_su_mien từ lich_su_mien_ra)."""
    vao = datetime.fromisoformat(ca["gio_vao"])
    return {"id": ca["id"], "nhan_vien_id": ca["nhan_vien_id"], "gio_vao": vao,
            "gio_ra": datetime.fromisoformat(ca["gio_ra"]) if ca["gio_ra"] else None,
            "ra_da_xac_nhan": bool(ca["ra_xac_nhan"]) and ca["ra_xac_nhan"] == ca["gio_ra"],
            "phut_mien_ra": mien_ra_tai(lich_su_mien, vao)}


def xac_nhan_ra(conn, ca_id: int, ly_do: str, nguoi_xac_nhan: str, bay_gio: datetime) -> None:
    """Chủ quán xác nhận giờ Ra (đã hỏi lại nhân viên) của lần chấm công có giờ Ra vượt ca lịch cuối
    hoặc phủ qua khoảng nghỉ giữa ca. Sau khi xác nhận, phần vượt mới được tính lương.
    Lưu người, thời điểm, lý do và đúng giờ Ra được xác nhận; ghi thêm vào lich_su_sua."""
    ly_do = _ly_do(ly_do)
    ca = _lay_ca(conn, ca_id, chi_nv_dang_lam=False)
    nv = conn.execute("SELECT trang_thai FROM nhan_vien WHERE id = ?", (ca["nhan_vien_id"],)).fetchone()
    if not ca["gio_ra"]:
        raise LoiSuaCong("Ca chưa có giờ Ra, chưa xác nhận được")
    loi = _loi_xac_nhan_nv(conn, ca["nhan_vien_id"], nv["trang_thai"], ca["gio_ra"][:10])
    if loi:
        raise LoiSuaCong(loi)
    c = _c_tinh(ca, lich_su_mien_ra(conn))
    if c["ra_da_xac_nhan"]:
        raise LoiSuaCong("Giờ Ra của ca này đã được xác nhận")
    lich, ca_mau = _lich(conn, ca["gio_vao"][:10], ngay_sau(ca["gio_vao"][:10]), ca["nhan_vien_id"])
    if phut_cho_xac_nhan_ra(c, lich, ca_mau) <= 0:
        raise LoiSuaCong("Giờ Ra nằm trong ca lịch, không cần xác nhận")
    conn.execute("UPDATE ca_lam SET ra_xac_nhan = gio_ra, nguoi_xac_nhan_ra = ?, thoi_diem_xac_nhan_ra = ?, "
                 "ly_do_xac_nhan_ra = ? WHERE id = ?", (nguoi_xac_nhan, bay_gio.isoformat(), ly_do, ca_id))
    mo_ta = _mo_ta(ca["gio_vao"], ca["gio_ra"])
    _ghi_lich_su(conn, ca_id, f"{mo_ta} · giờ Ra chờ xác nhận", f"{mo_ta} · đã xác nhận giờ Ra",
                 nguoi_xac_nhan, ly_do, bay_gio)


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


def nhap_cong_ca_lich(conn, lich_ca_id: int, gio_vao: str, gio_ra: str | None, ly_do: str,
                      nguoi_sua: str, bay_gio: datetime) -> int:
    """Ca theo lịch đã kết thúc mà chưa có chấm công: tạo bản ghi công từ giờ THỰC TẾ chủ quán nhập
    (không tự lấy giờ lịch), nguồn sua_tay, ghi lịch sử sửa (giờ cũ "(chưa có)")."""
    m = conn.execute(
        "SELECT lc.ngay, lc.nhan_vien_id, lc.ca_mau_id, cm.ten, cm.gio_bat_dau, cm.gio_ket_thuc "
        "FROM lich_ca lc JOIN ca_mau cm ON cm.id = lc.ca_mau_id WHERE lc.id = ?", (lich_ca_id,)).fetchone()
    if m is None:
        raise LoiSuaCong("Không tìm thấy ca trong lịch")
    ly_do = _ly_do(ly_do)
    _kiem_tra_nhan_vien(conn, m["nhan_vien_id"])
    bat_dau, ket_thuc = khoang_ca(m["ngay"], m)
    if ket_thuc > bay_gio:
        raise LoiSuaCong("Ca chưa kết thúc, chưa nhập công được")
    vao, ra = doc_gio(gio_vao), doc_gio(gio_ra)
    if vao is None or ra is None:
        raise LoiSuaCong("Phải nhập cả giờ vào và giờ ra")
    ten_ca = f"{m['ten']} {m['gio_bat_dau']}–{m['gio_ket_thuc']}"
    # mọi ca của người này từ hôm trước tới hôm sau (ca qua đêm hôm trước có thể đã nối sang ca này)
    lich, ca_mau = _lich(conn, ngay_sau(m["ngay"], -1), ngay_sau(m["ngay"]), m["nhan_vien_id"])
    # Bản ghi phải ghép được với chính ca này (cùng ngày, có giờ giao nhau, giờ vào gần ca này nhất), không thì ca vẫn "chưa Vào"
    khop = ca_khop({"nhan_vien_id": m["nhan_vien_id"], "gio_vao": vao, "gio_ra": ra}, lich, ca_mau)
    if not khop or khop[0]["ca_mau_id"] != m["ca_mau_id"]:
        raise LoiSuaCong(f"Giờ vào phải trong ngày {bat_dau.strftime('%d/%m/%Y')} và giờ làm phải giao với ca {ten_ca} "
                         "(nếu cùng ngày có nhiều ca, giờ vào phải gần giờ bắt đầu ca này nhất)")
    cham_cong = _cham_cong(conn, ngay_sau(m["ngay"], -1), m["ngay"], m["nhan_vien_id"])
    if cham_cong_khop(cham_cong, dict(m), lich, ca_mau):
        raise LoiSuaCong("Ca này đã có giờ chấm công, hãy dùng nút Sửa ở dòng chấm công đó")
    # Giờ nhập trùng một lượt đang chờ xác nhận / chưa Ra: chỉ thẳng tới lượt đó thay vì chỉ báo "trùng giờ"
    goi_y = _goi_y_phu(_luot_phu(cham_cong, m["nhan_vien_id"], vao, ra, bay_gio))
    if goi_y:
        raise LoiSuaCong(goi_y)
    return them_ca(conn, m["nhan_vien_id"], gio_vao, gio_ra, ly_do, nguoi_sua, bay_gio)


def huy_ca(conn, ca_id: int, ly_do: str, nguoi_sua: str, bay_gio: datetime) -> None:
    ly_do = _ly_do(ly_do)
    ca = _lay_ca(conn, ca_id)
    conn.execute("UPDATE ca_lam SET trang_thai = 'da_huy' WHERE id = ?", (ca_id,))
    _ghi_lich_su(conn, ca_id, _mo_ta(ca["gio_vao"], ca["gio_ra"]), "Đã hủy", nguoi_sua, ly_do, bay_gio)


def _luot_phu(cham_cong: list, nhan_vien_id: int, tu: datetime, den: datetime, bay_gio: datetime) -> dict | None:
    """Lượt chấm công hợp lệ của nhân viên có giờ giao với [tu, den]; lượt chưa Ra coi như kéo tới bây giờ,
    tối đa 24 giờ (giống kiểm tra trùng giờ). None nếu không có."""
    for c in cham_cong:
        c_ra = c["gio_ra"] or min(bay_gio, c["gio_vao"] + timedelta(hours=GIO_TOI_DA_MOT_CA))
        if c["nhan_vien_id"] == nhan_vien_id and c["gio_vao"] < den and tu < c_ra:
            return c
    return None


def _goi_y_phu(c: dict | None) -> str | None:
    """Câu hướng dẫn khi một ca "chưa Vào" đang bị lượt chấm công khác phủ giờ (nhập giờ sẽ bị trùng):
    xử lý ở chính lượt đó. None nếu không có lượt phủ, hoặc lượt đó đã xác nhận giờ Ra."""
    if c is None or c["ra_da_xac_nhan"]:
        return None
    vao = c["gio_vao"].strftime("%H:%M %d/%m")
    if c["gio_ra"] is None:
        return (f"Lượt vào {vao} chưa Ra đang phủ giờ ca này: nhập giờ Ra cho lượt đó "
                "ở card Ca thiếu check in-out")
    return (f"Lượt {vao} → {c['gio_ra'].strftime('%H:%M %d/%m')} đang phủ giờ ca này và chờ xác nhận giờ Ra: "
            "xác nhận ở card Xác nhận giờ làm thêm")


def _ca_lich_khop(conn, ca) -> dict | None:
    """Các ca trong lịch mà lần chấm công xác nhận (giống bảng lương, xem lich.cac_ca_khop); None nếu ngoài lịch.
    ten: tên các ca nối bằng " + "; ket_thuc: hết ca cuối (ca chưa Ra: hết chuỗi ca liền nhau);
    phut_cho: số phút giờ Ra vượt ca được tự khớp (cần xác nhận)."""
    c = _c_tinh(ca, lich_su_mien_ra(conn))
    lich, ca_mau = _lich(conn, ca["gio_vao"][:10], ngay_sau(ca["gio_vao"][:10]), ca["nhan_vien_id"])
    ds = cac_ca_khop(c, lich, ca_mau)
    if not ds:
        return None
    ten = " + ".join(f"{ca_mau[m['ca_mau_id']]['ten']} {ca_mau[m['ca_mau_id']]['gio_bat_dau']}–"
                     f"{ca_mau[m['ca_mau_id']]['gio_ket_thuc']}" for m, _, _ in ds)
    ket_thuc = ds[-1][2] if c["gio_ra"] else chuoi_ca_lien(ds[0], lich, ca_mau)[-1][2]
    return {"ten": ten, "ket_thuc": ket_thuc, "phut_cho": phut_cho_xac_nhan_ra(c, lich, ca_mau),
            "da_xac_nhan": c["ra_da_xac_nhan"]}


def _dong(conn, ca, bay_gio: datetime, gio_qua_han: int) -> dict:
    d = dict(ca)
    d["ngay"] = ca["gio_vao"][:10]  # ngày bắt đầu ca (bản ghi ghép với ca lịch cùng ngày vào)
    khop = _ca_lich_khop(conn, ca)
    d["ca_lich"] = khop["ten"] if khop else None
    d["so_gio"] = (round((datetime.fromisoformat(ca["gio_ra"]) - datetime.fromisoformat(ca["gio_vao"]))
                         .total_seconds() / 3600, 2) if ca["gio_ra"] else None)
    # Chưa Ra ca nhưng vẫn trong giờ ca (+ số giờ quá hạn cho phép) = đang làm, chưa phải quên
    d["dang_trong_ca"] = bool(not ca["gio_ra"] and khop
                              and bay_gio <= khop["ket_thuc"] + timedelta(hours=gio_qua_han))
    # Giờ Ra vượt ca lịch cuối / phủ qua khoảng nghỉ: số phút cần xác nhận, và đã xác nhận chưa
    d["phut_vuot_lich"] = khop["phut_cho"] if khop and ca["trang_thai"] == "hop_le" else 0
    d["can_xac_nhan_ra"] = bool(d["phut_vuot_lich"] and not khop["da_xac_nhan"])
    d["da_xac_nhan_ra"] = bool(d["phut_vuot_lich"] and khop["da_xac_nhan"])
    # Người đã nghỉ: chỉ xác nhận được ca trong tháng làm cuối (R-06)
    d["xac_nhan_duoc"] = bool(d["can_xac_nhan_ra"] and not _loi_xac_nhan_nv(
        conn, ca["nhan_vien_id"], ca["trang_thai_nv"], ca["gio_ra"][:10]))
    return d


_CHON = ("SELECT cl.*, nv.ho_ten, nv.vi_tri, nv.trang_thai AS trang_thai_nv, "
         "(SELECT COUNT(*) FROM lich_su_sua ls WHERE ls.ca_lam_id = cl.id) AS so_lan_sua "
         "FROM ca_lam cl JOIN nhan_vien nv ON nv.id = cl.nhan_vien_id ")


def _cham_cong(conn, tu: str, den: str, nhan_vien_id: int | None = None, trang_thai: str = "hop_le") -> list:
    """Chấm công (mặc định chỉ hợp lệ) có ngày vào trong [tu, den], dạng dùng được cho models.lich.cham_cong_khop."""
    sql = ("SELECT id, nhan_vien_id, gio_vao, gio_ra, ra_xac_nhan FROM ca_lam "
           "WHERE trang_thai = ? AND substr(gio_vao, 1, 10) BETWEEN ? AND ?")
    tham_so = [trang_thai, tu, den]
    if nhan_vien_id:
        sql += " AND nhan_vien_id = ?"
        tham_so.append(nhan_vien_id)
    return [_c_tinh(r) for r in conn.execute(sql, tham_so)]


def _lich(conn, tu: str, den: str, nhan_vien_id: int | None = None):
    """Mọi ca trong lịch có ngày bắt đầu trong [tu, den] (kể cả ca chưa kết thúc, để ghép đúng ca gần nhất)
    và bảng ca mẫu {id: ca}, dạng dùng được cho models.lich.ca_khop / cham_cong_khop."""
    sql = ("SELECT lc.id AS lich_ca_id, lc.ngay, lc.nhan_vien_id, lc.ca_mau_id, cm.ten, cm.gio_bat_dau, cm.gio_ket_thuc, "
           "nv.ho_ten, nv.vi_tri, nv.trang_thai AS trang_thai_nv "
           "FROM lich_ca lc JOIN ca_mau cm ON cm.id = lc.ca_mau_id JOIN nhan_vien nv ON nv.id = lc.nhan_vien_id "
           "WHERE lc.ngay BETWEEN ? AND ?")
    tham_so = [tu, den]
    if nhan_vien_id:
        sql += " AND lc.nhan_vien_id = ?"
        tham_so.append(nhan_vien_id)
    lich = [dict(r) for r in conn.execute(sql, tham_so)]
    ca_mau = {r["id"]: dict(r) for r in conn.execute("SELECT id, ten, gio_bat_dau, gio_ket_thuc FROM ca_mau")}
    return lich, ca_mau


def ca_chua_vao(conn, bay_gio: datetime, tu: str | None = None, den: str | None = None) -> list:
    """Ca theo lịch ĐÃ KẾT THÚC (tính cả ca qua đêm) mà không có chấm công hợp lệ nào thuộc về ca đó
    (cùng người, cùng ngày bắt đầu ca, có giờ giao nhau; mỗi lần chấm công chỉ thuộc ca bắt đầu gần giờ vào nhất,
    giống mục "vắng" / "thiếu Vào ca"). Chấm công đã hủy không tính là đã Vào.
    tu, den: lọc theo ngày bắt đầu ca "YYYY-MM-DD"; None = không giới hạn. Ca chưa kết thúc không tính."""
    # Đọc thêm lịch + chấm công 1 ngày trước `tu`: ca qua đêm hôm trước có thể đã nối sang ca đầu khoảng
    lich, ca_mau = _lich(conn, ngay_sau(tu, -1) if tu else "0000-01-01",
                         min(den or "9999-12-31", bay_gio.date().isoformat()))
    if not lich:
        return []
    ngay_dau = min(m["ngay"] for m in lich)
    cham_cong = _cham_cong(conn, ngay_sau(ngay_dau, -1), max(m["ngay"] for m in lich))
    ket_qua = []
    for m in lich:
        if tu and m["ngay"] < tu:
            continue
        bat_dau, ket_thuc = khoang_ca(m["ngay"], m)
        if ket_thuc > bay_gio or cham_cong_khop(cham_cong, m, lich, ca_mau):
            continue
        ket_qua.append({
            "id": None, "lich_ca_id": m["lich_ca_id"], "ca_mau_id": m["ca_mau_id"], "nhan_vien_id": m["nhan_vien_id"],
            "ho_ten": m["ho_ten"], "vi_tri": m["vi_tri"], "trang_thai_nv": m["trang_thai_nv"],
            "ngay": m["ngay"], "ca_lich": f"{m['ten']} {m['gio_bat_dau']}–{m['gio_ket_thuc']}",
            "bat_dau_lich": bat_dau.isoformat(), "ket_thuc_lich": ket_thuc.isoformat(),
            "gio_vao": None, "gio_ra": None, "nguon": None, "so_gio": None,
            "trang_thai": "chua_vao", "so_lan_sua": 0, "dang_trong_ca": False,
            # Lượt khác đang phủ giờ ca này (chờ xác nhận / chưa Ra): hướng dẫn xử lý ở lượt đó thay vì Nhập giờ
            "phu_boi": _goi_y_phu(_luot_phu(cham_cong, m["nhan_vien_id"], bat_dau, ket_thuc, bay_gio))})
    return sorted(ket_qua, key=_thu_tu)


def _thu_tu(d: dict):
    """Sắp theo giờ bắt đầu: giờ vào thật, hoặc giờ bắt đầu theo lịch với ca chưa Vào."""
    return d["gio_vao"] or d["bat_dau_lich"], d["ho_ten"]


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


def ca_thieu_check(conn, bay_gio: datetime, gio_qua_han: int) -> list:
    """Card "Ca thiếu check in-out": ca theo lịch đã kết thúc chưa Vào + ca đã Vào chưa Ra, mọi tháng.
    Mỗi dòng có "ngay" (ngày bắt đầu ca) để lọc tháng; trang_thai "chua_vao" phân biệt với ca thiếu Ra."""
    return sorted(ca_thieu_ra(conn, bay_gio, gio_qua_han) + ca_chua_vao(conn, bay_gio), key=_thu_tu)


def ca_cho_xac_nhan_ra(conn, bay_gio: datetime, gio_qua_han: int) -> list:
    """Card "Xác nhận giờ làm thêm": lượt chấm công hợp lệ, mọi tháng, có phần giờ Ra vượt ca
    (sau phần được miễn) chưa được chủ quán xác nhận."""
    rows = conn.execute(_CHON + "WHERE cl.trang_thai = 'hop_le' AND cl.gio_ra IS NOT NULL "
                        "AND (cl.ra_xac_nhan IS NULL OR cl.ra_xac_nhan != cl.gio_ra) ORDER BY cl.gio_vao")
    return [d for d in (_dong(conn, r, bay_gio, gio_qua_han) for r in rows) if d["can_xac_nhan_ra"]]


def lich_su_ca(conn, tu: str, den: str, bay_gio: datetime, gio_qua_han: int) -> list:
    """Phần "Lịch sử ca": mọi bản ghi chấm công có ngày vào trong [tu, den] (kể cả đã hủy, ngoài lịch),
    cộng ca theo lịch đã kết thúc trong [tu, den] chưa có bản ghi hợp lệ nào ghép được. Mỗi bản ghi chỉ hiện 1 lần.
    Ca chưa Vào mà đã có bản ghi ĐÃ HỦY thuộc về ca đó: không thêm dòng riêng, chỉ gắn vào dòng đã hủy
    lich_ca_id + chua_vao=True (vẫn tính là chưa Vào, vẫn nhập giờ được từ dòng đó)."""
    ds = ca_trong_thang(conn, tu, den, bay_gio, gio_qua_han)
    chua_vao = ca_chua_vao(conn, bay_gio, tu, den)
    da_huy = _cham_cong(conn, ngay_sau(tu, -1), den, trang_thai="da_huy")
    if chua_vao and da_huy:
        lich, ca_mau = _lich(conn, ngay_sau(tu, -1), den)
        theo_id = {d["id"]: d for d in ds}
        con_lai = []
        for cv in chua_vao:
            khop = cham_cong_khop(da_huy, cv, lich, ca_mau)
            if khop:
                theo_id[khop[0]["id"]].update(lich_ca_id=cv["lich_ca_id"], chua_vao=True, phu_boi=cv["phu_boi"])
            else:
                con_lai.append(cv)
        chua_vao = con_lai
    return sorted(ds + chua_vao, key=_thu_tu)


def trong_ba_ngay_cuoi_thang(ngay: date) -> bool:
    """Ba ngày cuối của tháng theo lịch (vd 28–30/11, 29–31/12, 26–28/02, năm nhuận 27–29/02)."""
    so_ngay = calendar.monthrange(ngay.year, ngay.month)[1]
    return ngay.day > so_ngay - 3


def dem_cong_ton(conn, bay_gio: datetime, gio_qua_han: int) -> int:
    """Số lượt công còn tồn mà chủ quán xử lý được, mọi tháng, mọi nhân viên (nhắc cuối tháng):
    ca chưa Vào + ca thiếu Ra (không tính ca đang trong ca) của người đang làm, và lượt chờ xác nhận giờ Ra
    xác nhận được (người đã nghỉ: chỉ tháng làm cuối). Ca chưa Vào đang bị lượt chờ xác nhận phủ giờ
    không đếm riêng (xác nhận lượt đó là xong cả hai)."""
    chua_vao = [d for d in ca_chua_vao(conn, bay_gio) if d["trang_thai_nv"] == "dang_lam" and not d["phu_boi"]]
    thieu_ra = [d for d in ca_thieu_ra(conn, bay_gio, gio_qua_han)
                if d["trang_thai_nv"] == "dang_lam" and not d["dang_trong_ca"]]
    cho = [d for d in ca_cho_xac_nhan_ra(conn, bay_gio, gio_qua_han) if d["xac_nhan_duoc"]]
    return len(chua_vao) + len(thieu_ra) + len(cho)


def lich_su(conn, ca_id: int) -> list:
    return [dict(r) for r in conn.execute(
        "SELECT * FROM lich_su_sua WHERE ca_lam_id = ? ORDER BY id DESC", (ca_id,))]
