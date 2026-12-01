"""
Đổi ca (hoán đổi): nhân viên A chọn 1 ca của mình và 1 ca của B, gửi đề nghị ở màn hình quầy.
Lần sau B nhập PIN thấy đề nghị, bấm Đồng ý thì lịch đổi luôn (A nhận ca của B, B nhận ca của A).

Luật (kiểm tra cả lúc gửi lẫn lúc B đồng ý, vì lịch có thể đã thay đổi ở giữa):
- Hai người cùng vị trí, đều đang làm.
- Cả 2 ca bắt đầu từ ngày mai trở đi.
- Không nhận ca vào ngày mình đã được duyệt off.
- Sau khi đổi, ca mới không trùng giờ với ca khác của mỗi người.
- Mỗi ca chỉ có 1 đề nghị đang chờ; A tự hủy được khi B chưa trả lời.
Đổi thành công thì báo chủ quán (thanh xanh + email).
Các hàm không tự commit.
"""

from datetime import date, datetime, timedelta

from services.bao_mat import tao_thong_bao
from models.lich import khoang_ca

THU = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]
SO_NGAY_HIEN = 14  # màn hình quầy chỉ cho chọn ca trong 14 ngày tới


class LoiDoiCa(Exception):
    """Lỗi nghiệp vụ đổi ca, thông điệp hiện thẳng cho nhân viên."""


def _ten_ca(r) -> str:
    """'Sáng 06:00–12:00 T5 10/12'"""
    d = date.fromisoformat(r["ngay"])
    return f"{r['ten']} {r['gio_bat_dau']}–{r['gio_ket_thuc']} {THU[d.weekday()]} {d:%d/%m}"


def _doc_ca(conn, lich_ca_id: int):
    return conn.execute(
        "SELECT lc.id, lc.ngay, lc.ca_mau_id, lc.nhan_vien_id, cm.ten, cm.gio_bat_dau, cm.gio_ket_thuc, "
        "nv.ho_ten, nv.vi_tri, nv.trang_thai FROM lich_ca lc "
        "JOIN ca_mau cm ON cm.id = lc.ca_mau_id JOIN nhan_vien nv ON nv.id = lc.nhan_vien_id "
        "WHERE lc.id = ?", (lich_ca_id,)).fetchone()


def _trung_gio(conn, nhan_vien_id: int, bo_qua_id: int, ca_moi) -> bool:
    """Ca mới có trùng giờ với ca khác của nhân viên không (bỏ qua ca sắp đưa đi)."""
    bat_dau, ket_thuc = khoang_ca(ca_moi["ngay"], ca_moi)
    ngay = date.fromisoformat(ca_moi["ngay"])
    cac_ca = conn.execute(
        "SELECT lc.ngay, cm.gio_bat_dau, cm.gio_ket_thuc FROM lich_ca lc JOIN ca_mau cm ON cm.id = lc.ca_mau_id "
        "WHERE lc.nhan_vien_id = ? AND lc.id <> ? AND lc.ngay BETWEEN ? AND ?",
        (nhan_vien_id, bo_qua_id, (ngay - timedelta(days=1)).isoformat(), (ngay + timedelta(days=1)).isoformat()))
    for c in cac_ca:
        bd, kt = khoang_ca(c["ngay"], c)
        if bd < ket_thuc and bat_dau < kt:
            return True
    return False


def kiem_tra(conn, ca_gui_id: int, ca_nhan_id: int, nguoi_gui_id: int, nguoi_nhan_id: int,
             bay_gio: datetime) -> tuple:
    """Kiểm tra đổi được không. Trả về (ca của A, ca của B); sai luật thì báo LoiDoiCa."""
    a = _doc_ca(conn, ca_gui_id)
    b = _doc_ca(conn, ca_nhan_id)
    if a is None or b is None or a["nhan_vien_id"] != nguoi_gui_id or b["nhan_vien_id"] != nguoi_nhan_id:
        raise LoiDoiCa("Lịch đã thay đổi, ca này không còn để đổi")
    if nguoi_gui_id == nguoi_nhan_id:
        raise LoiDoiCa("Không đổi ca với chính mình")
    if a["vi_tri"] != b["vi_tri"]:
        raise LoiDoiCa("Chỉ đổi ca với người cùng vị trí")
    if a["trang_thai"] != "dang_lam" or b["trang_thai"] != "dang_lam":
        raise LoiDoiCa("Chỉ đổi ca giữa nhân viên đang làm")
    ngay_mai = (bay_gio.date() + timedelta(days=1)).isoformat()
    if a["ngay"] < ngay_mai or b["ngay"] < ngay_mai:
        raise LoiDoiCa("Chỉ đổi ca từ ngày mai trở đi")
    for nguoi, ca_nhan_ve in ((a, b), (b, a)):
        if conn.execute("SELECT 1 FROM don_off WHERE nhan_vien_id = ? AND ngay = ? AND trang_thai = 'da_duyet'",
                        (nguoi["nhan_vien_id"], ca_nhan_ve["ngay"])).fetchone():
            raise LoiDoiCa(f"{nguoi['ho_ten']} đã được duyệt off ngày {ca_nhan_ve['ngay'][8:]}/{ca_nhan_ve['ngay'][5:7]}")
        if _trung_gio(conn, nguoi["nhan_vien_id"], nguoi["id"], ca_nhan_ve):
            raise LoiDoiCa(f"{nguoi['ho_ten']} đã có ca trùng giờ với ca {_ten_ca(ca_nhan_ve)}")
    return a, b


def gui_de_nghi(conn, nguoi_gui_id: int, ca_gui_id: int, ca_nhan_id: int, bay_gio: datetime) -> int:
    b = _doc_ca(conn, ca_nhan_id)
    if b is None:
        raise LoiDoiCa("Lịch đã thay đổi, ca này không còn để đổi")
    a, b = kiem_tra(conn, ca_gui_id, ca_nhan_id, nguoi_gui_id, b["nhan_vien_id"], bay_gio)
    dang_cho = conn.execute(
        "SELECT 1 FROM doi_ca WHERE trang_thai = 'cho_tra_loi' AND "
        "(lich_ca_gui_id IN (?, ?) OR lich_ca_nhan_id IN (?, ?))",
        (a["id"], b["id"], a["id"], b["id"])).fetchone()
    if dang_cho:
        raise LoiDoiCa("Một trong hai ca đang có đề nghị đổi chờ trả lời")
    cur = conn.execute(
        "INSERT INTO doi_ca (nguoi_gui_id, lich_ca_gui_id, nguoi_nhan_id, lich_ca_nhan_id, mo_ta, trang_thai, tao_luc) "
        "VALUES (?, ?, ?, ?, ?, 'cho_tra_loi', ?)",
        (a["nhan_vien_id"], a["id"], b["nhan_vien_id"], b["id"], f"{_ten_ca(a)} ↔ {_ten_ca(b)}", bay_gio.isoformat()))
    return cur.lastrowid


def _lay_de_nghi(conn, doi_ca_id: int, nhan_vien_id: int, vai: str):
    """vai = 'nguoi_gui' / 'nguoi_nhan': chỉ đúng người đó thao tác được."""
    dn = conn.execute("SELECT * FROM doi_ca WHERE id = ?", (doi_ca_id,)).fetchone()
    if dn is None or dn[f"{vai}_id"] != nhan_vien_id:
        raise LoiDoiCa("Không tìm thấy đề nghị đổi ca")
    if dn["trang_thai"] != "cho_tra_loi":
        raise LoiDoiCa("Đề nghị này đã được xử lý")
    return dn


def huy_de_nghi(conn, nguoi_gui_id: int, doi_ca_id: int, bay_gio: datetime) -> None:
    _lay_de_nghi(conn, doi_ca_id, nguoi_gui_id, "nguoi_gui")
    conn.execute("UPDATE doi_ca SET trang_thai = 'da_huy', xu_ly_luc = ? WHERE id = ?",
                 (bay_gio.isoformat(), doi_ca_id))


def tra_loi(conn, nguoi_nhan_id: int, doi_ca_id: int, dong_y: bool, bay_gio: datetime) -> str:
    """B trả lời. Đồng ý thì kiểm tra lại luật rồi hoán đổi; lịch đã đổi thì đề nghị hết hiệu lực.
    Trả về câu báo cho nhân viên (không báo lỗi để vẫn lưu được trạng thái hết hiệu lực)."""
    dn = _lay_de_nghi(conn, doi_ca_id, nguoi_nhan_id, "nguoi_nhan")
    if not dong_y:
        conn.execute("UPDATE doi_ca SET trang_thai = 'tu_choi', xu_ly_luc = ? WHERE id = ?",
                     (bay_gio.isoformat(), doi_ca_id))
        return "Đã từ chối đổi ca"
    try:
        a, b = kiem_tra(conn, dn["lich_ca_gui_id"], dn["lich_ca_nhan_id"], dn["nguoi_gui_id"],
                        dn["nguoi_nhan_id"], bay_gio)
    except LoiDoiCa as loi:
        conn.execute("UPDATE doi_ca SET trang_thai = 'het_hieu_luc', xu_ly_luc = ? WHERE id = ?",
                     (bay_gio.isoformat(), doi_ca_id))
        return f"Không đổi được: {loi}. Đề nghị đã hết hiệu lực."
    # Hoán đổi người của 2 dòng lịch
    conn.execute("UPDATE lich_ca SET nhan_vien_id = ? WHERE id = ?", (b["nhan_vien_id"], a["id"]))
    conn.execute("UPDATE lich_ca SET nhan_vien_id = ? WHERE id = ?", (a["nhan_vien_id"], b["id"]))
    conn.execute("UPDATE doi_ca SET trang_thai = 'dong_y', xu_ly_luc = ? WHERE id = ?",
                 (bay_gio.isoformat(), doi_ca_id))
    tao_thong_bao(conn, "doi_ca",
                  f"{a['ho_ten']} và {b['ho_ten']} đã đổi ca: {a['ho_ten']} nhận {_ten_ca(b)}, "
                  f"{b['ho_ten']} nhận {_ten_ca(a)}.", bay_gio)
    return f"Đã đổi ca. Bạn nhận ca {_ten_ca(a)}."


def lua_chon(conn, nhan_vien_id: int, bay_gio: datetime) -> dict:
    """Ca của mình và ca của đồng nghiệp cùng vị trí trong 14 ngày tới (từ ngày mai)."""
    tu = (bay_gio.date() + timedelta(days=1)).isoformat()
    den = (bay_gio.date() + timedelta(days=SO_NGAY_HIEN)).isoformat()
    vi_tri = conn.execute("SELECT vi_tri FROM nhan_vien WHERE id = ?", (nhan_vien_id,)).fetchone()["vi_tri"]
    rows = conn.execute(
        "SELECT lc.id, lc.ngay, lc.nhan_vien_id, cm.ten, cm.gio_bat_dau, cm.gio_ket_thuc, nv.ho_ten "
        "FROM lich_ca lc JOIN ca_mau cm ON cm.id = lc.ca_mau_id JOIN nhan_vien nv ON nv.id = lc.nhan_vien_id "
        "WHERE lc.ngay BETWEEN ? AND ? AND nv.vi_tri = ? AND nv.trang_thai = 'dang_lam' "
        "ORDER BY lc.ngay, cm.gio_bat_dau, nv.ho_ten", (tu, den, vi_tri)).fetchall()
    ca = [{"id": r["id"], "ho_ten": r["ho_ten"], "ten": _ten_ca(r), "cua_toi": r["nhan_vien_id"] == nhan_vien_id}
          for r in rows]
    return {"ca_cua_toi": [c for c in ca if c["cua_toi"]], "ca_dong_nghiep": [c for c in ca if not c["cua_toi"]]}


def de_nghi_cua(conn, nhan_vien_id: int, bay_gio: datetime) -> list:
    """Đề nghị đổi ca A đã gửi / B nhận được: đang chờ, hoặc xử lý trong 7 ngày qua."""
    tu = (bay_gio - timedelta(days=7)).isoformat()
    return [dict(r) for r in conn.execute(
        "SELECT d.id, d.mo_ta, d.trang_thai, d.nguoi_gui_id = ? AS la_nguoi_gui, "
        "g.ho_ten AS ten_nguoi_gui, n.ho_ten AS ten_nguoi_nhan FROM doi_ca d "
        "JOIN nhan_vien g ON g.id = d.nguoi_gui_id JOIN nhan_vien n ON n.id = d.nguoi_nhan_id "
        "WHERE (d.nguoi_gui_id = ? OR d.nguoi_nhan_id = ?) AND (d.trang_thai = 'cho_tra_loi' OR d.xu_ly_luc >= ?) "
        "ORDER BY d.id DESC", (nhan_vien_id, nhan_vien_id, nhan_vien_id, tu))]
