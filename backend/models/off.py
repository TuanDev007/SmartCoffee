"""
Xin off: nhân viên gửi đơn ở màn hình quầy, chủ quán duyệt ở trang Xếp ca.

Luật (SPEC bước 4):
- Xin ngày bất kỳ, nhưng phải cách hôm nay ít nhất `ngay_bao_truoc_off` ngày (mặc định 3).
- Mỗi tháng tối đa `so_ngay_off_thang` ngày (mặc định 2), tính theo tháng của ngày off.
  Đơn Chờ duyệt / Đã duyệt thì tính lượt; Từ chối / Đã hủy thì trả lại lượt.
- Một người, một ngày chỉ có 1 đơn còn hiệu lực (Chờ duyệt hoặc Đã duyệt).
- Nhân viên tự hủy được đơn đang Chờ duyệt, hoặc đơn Đã duyệt khi ngày off chưa tới
  (ca đã gỡ còn thiếu người cùng vị trí thì tự xếp lại; báo chủ quán thanh xanh + email).
- Duyệt thì các ca của người đó trong ngày off bị gỡ khỏi lịch (ghi lại tên ca đã gỡ).
- Từ chối bắt buộc ghi lý do.
Các hàm không tự commit; controller commit sau khi gọi.
"""

from datetime import date, datetime, timedelta

from services.bao_mat import tao_thong_bao

CON_HIEU_LUC = ("cho_duyet", "da_duyet")


class LoiOff(Exception):
    """Lỗi nghiệp vụ xin off, thông điệp hiện thẳng cho người dùng."""


def _doc_ngay(ngay: str) -> date:
    try:
        return date.fromisoformat(ngay)
    except ValueError:
        raise LoiOff("Ngày phải có dạng YYYY-MM-DD")


def _lay_ly_do(ly_do: str) -> str:
    ly_do = (ly_do or "").strip()
    if not ly_do or len(ly_do) > 200:
        raise LoiOff("Lý do từ 1 đến 200 ký tự")
    return ly_do


def ngay_xin_som_nhat(hom_nay: date, ngay_bao_truoc: int) -> date:
    return hom_nay + timedelta(days=ngay_bao_truoc)


def gui_don(conn, nhan_vien_id: int, ho_ten: str, ngay: str, ly_do: str, bay_gio: datetime,
            nguong: dict) -> int:
    """Nhân viên gửi đơn xin off. Trả về id đơn."""
    ngay_off = _doc_ngay(ngay)
    ly_do = _lay_ly_do(ly_do)
    som_nhat = ngay_xin_som_nhat(bay_gio.date(), nguong["ngay_bao_truoc_off"])
    if ngay_off < som_nhat:
        raise LoiOff(f"Phải xin trước ít nhất {nguong['ngay_bao_truoc_off']} ngày "
                     f"(sớm nhất ngày {som_nhat:%d/%m/%Y})")
    hieu_luc = [r["ngay"] for r in conn.execute(
        "SELECT ngay FROM don_off WHERE nhan_vien_id = ? AND trang_thai IN (?, ?)",
        (nhan_vien_id, *CON_HIEU_LUC))]
    if ngay_off.isoformat() in hieu_luc:
        raise LoiOff("Bạn đã xin off ngày này rồi")
    thang = ngay_off.isoformat()[:7]
    da_dung = sum(1 for n in hieu_luc if n[:7] == thang)
    if da_dung >= nguong["so_ngay_off_thang"]:
        raise LoiOff(f"Tháng {ngay_off:%m/%Y} bạn đã dùng hết {nguong['so_ngay_off_thang']} ngày off")
    cur = conn.execute(
        "INSERT INTO don_off (nhan_vien_id, ngay, ly_do, trang_thai, tao_luc) VALUES (?, ?, ?, 'cho_duyet', ?)",
        (nhan_vien_id, ngay_off.isoformat(), ly_do, bay_gio.isoformat()))
    # Thanh xanh ở trang quản lý (không gửi email
    conn.execute(
        "INSERT INTO thong_bao (noi_dung, gui_cho, tao_luc, da_xem, loai) VALUES (?, 'chu_quan', ?, 0, 'don_off')",
        (f"{ho_ten} xin off ngày {ngay_off:%d/%m/%Y}: {ly_do}. Duyệt ở trang Xếp ca.", bay_gio.isoformat()))
    return cur.lastrowid


def _lay_don(conn, don_id: int):
    don = conn.execute("SELECT * FROM don_off WHERE id = ?", (don_id,)).fetchone()
    if don is None:
        raise LoiOff("Không tìm thấy đơn xin off")
    return don


def huy_don(conn, nhan_vien_id: int, ho_ten: str, don_id: int, bay_gio: datetime) -> str:
    """Nhân viên tự hủy đơn của mình: đơn Chờ duyệt, hoặc Đã duyệt mà ngày off chưa tới.
    Hủy đơn đã duyệt thì xếp lại ca nếu còn thiếu người và báo chủ quán. Trả về câu báo cho nhân viên."""
    don = _lay_don(conn, don_id)
    if don["nhan_vien_id"] != nhan_vien_id:
        raise LoiOff("Không tìm thấy đơn xin off")
    if don["trang_thai"] == "da_duyet":
        if don["ngay"] <= bay_gio.date().isoformat():
            raise LoiOff("Chỉ hủy được đơn đã duyệt trước ngày off")
    elif don["trang_thai"] != "cho_duyet":
        raise LoiOff("Đơn này đã được xử lý, không hủy được")
    conn.execute("UPDATE don_off SET trang_thai = 'da_huy', xu_ly_luc = ? WHERE id = ?",
                 (bay_gio.isoformat(), don_id))
    if don["trang_thai"] == "cho_duyet":
        return "Đã hủy đơn xin off"

    ngay = date.fromisoformat(don["ngay"])
    xep_lai, co_nguoi_thay = _xep_lai_ca(conn, don)
    cau = [f"Đã hủy off ngày {ngay:%d/%m}."]
    if xep_lai:
        cau.append(f"Bạn được xếp lại ca {', '.join(xep_lai)}.")
    if co_nguoi_thay:
        cau.append(f"Ca {', '.join(co_nguoi_thay)} đã có người thay, chủ quán sẽ xếp lịch mới cho bạn.")
    bao_chu = [f"{ho_ten} hủy off ngày {ngay:%d/%m/%Y} (đơn đã duyệt)."]
    if xep_lai:
        bao_chu.append(f"Đã tự xếp lại ca {', '.join(xep_lai)}.")
    if co_nguoi_thay:
        bao_chu.append(f"Ca {', '.join(co_nguoi_thay)} đã đủ người, cần xếp lịch mới cho {ho_ten}.")
    tao_thong_bao(conn, "don_off", " ".join(bao_chu), bay_gio)
    return " ".join(cau)


def duyet_don(conn, don_id: int, bay_gio: datetime) -> list:
    """Chủ quán duyệt: gỡ các ca của nhân viên trong ngày off. Trả về tên các ca đã gỡ."""
    don = _lay_don(conn, don_id)
    if don["trang_thai"] != "cho_duyet":
        raise LoiOff("Đơn này không còn chờ duyệt")
    ca_go = conn.execute(
        "SELECT lc.id, lc.ca_mau_id, cm.ten, cm.gio_bat_dau, cm.gio_ket_thuc FROM lich_ca lc "
        "JOIN ca_mau cm ON cm.id = lc.ca_mau_id WHERE lc.nhan_vien_id = ? AND lc.ngay = ? "
        "ORDER BY cm.gio_bat_dau", (don["nhan_vien_id"], don["ngay"])).fetchall()
    ten_ca = [f"{c['ten']} {c['gio_bat_dau']}–{c['gio_ket_thuc']}" for c in ca_go]
    conn.executemany("DELETE FROM lich_ca WHERE id = ?", [(c["id"],) for c in ca_go])
    conn.execute(
        "UPDATE don_off SET trang_thai = 'da_duyet', xu_ly_luc = ?, ca_da_go = ?, ca_da_go_id = ? WHERE id = ?",
        (bay_gio.isoformat(), ", ".join(ten_ca), ",".join(str(c["ca_mau_id"]) for c in ca_go), don_id))
    return ten_ca


def _xep_lai_ca(conn, don) -> tuple[list, list]:
    """Hủy đơn đã duyệt: ca nào còn thiếu người cùng vị trí thì xếp lại, đủ rồi thì thôi.
    Trả về (ca đã xếp lại, ca đã có người thay)."""
    vi_tri = conn.execute("SELECT vi_tri FROM nhan_vien WHERE id = ?", (don["nhan_vien_id"],)).fetchone()["vi_tri"]
    xep_lai, co_nguoi_thay = [], []
    for ca_mau_id in filter(None, (don["ca_da_go_id"] or "").split(",")):
        ca = conn.execute("SELECT * FROM ca_mau WHERE id = ?", (ca_mau_id,)).fetchone()
        if ca is None:  # chủ quán đã xóa ca mẫu này
            continue
        ten = f"{ca['ten']} {ca['gio_bat_dau']}–{ca['gio_ket_thuc']}"
        dang_co = conn.execute(
            "SELECT COUNT(*) FROM lich_ca lc JOIN nhan_vien nv ON nv.id = lc.nhan_vien_id "
            "WHERE lc.ngay = ? AND lc.ca_mau_id = ? AND nv.vi_tri = ?",
            (don["ngay"], ca["id"], vi_tri)).fetchone()[0]
        # Ca mẫu cần 0 người ở vị trí này thì coi như đã đủ
        if dang_co < ca[f"can_{vi_tri}"]:
            conn.execute("INSERT OR IGNORE INTO lich_ca (ngay, ca_mau_id, nhan_vien_id) VALUES (?, ?, ?)",
                         (don["ngay"], ca["id"], don["nhan_vien_id"]))
            xep_lai.append(ten)
        else:
            co_nguoi_thay.append(ten)
    return xep_lai, co_nguoi_thay


def tu_choi_don(conn, don_id: int, ly_do: str, bay_gio: datetime) -> None:
    ly_do = _lay_ly_do(ly_do)
    don = _lay_don(conn, don_id)
    if don["trang_thai"] != "cho_duyet":
        raise LoiOff("Đơn này không còn chờ duyệt")
    conn.execute("UPDATE don_off SET trang_thai = 'tu_choi', ly_do_tu_choi = ?, xu_ly_luc = ? WHERE id = ?",
                 (ly_do, bay_gio.isoformat(), don_id))


def da_duyet_off(conn, nhan_vien_id: int, ngay: str) -> bool:
    """Ngày này nhân viên đã được duyệt off chưa (để chặn xếp ca)."""
    return conn.execute(
        "SELECT 1 FROM don_off WHERE nhan_vien_id = ? AND ngay = ? AND trang_thai = 'da_duyet'",
        (nhan_vien_id, ngay)).fetchone() is not None


def don_cua_nhan_vien(conn, nhan_vien_id: int, hom_nay: date) -> list:
    """Đơn của nhân viên từ đầu tháng này trở đi (màn hình quầy)."""
    dau_thang = hom_nay.replace(day=1).isoformat()
    return [dict(r) for r in conn.execute(
        "SELECT id, ngay, ly_do, trang_thai, ly_do_tu_choi FROM don_off "
        "WHERE nhan_vien_id = ? AND ngay >= ? ORDER BY ngay, id", (nhan_vien_id, dau_thang))]
