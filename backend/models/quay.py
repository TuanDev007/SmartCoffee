"""
Màn hình quầy: chấm công bằng PIN (SPEC mục 2, bước 4).

- PIN là mã định danh: không trùng giữa các nhân viên đang làm, nhập PIN là biết ai.
- Sai PIN 5 lần liên tiếp (bất kể ai nhập) thì khóa màn hình quầy 5 phút.
  Trạng thái khóa lưu trong bảng cai_dat nên tắt/mở backend vẫn còn.
- Chỉ Vào ca được khi có ca trong lịch hôm nay và đang trong khoảng
  [giờ bắt đầu ca - số phút cho phép đến sớm, giờ kết thúc ca).
- Ca đang mở (chưa Ra ca) quá giờ kết thúc ca + N giờ thì coi là quên Ra ca.

Các hàm nhận `bay_gio` từ ngoài (đồng hồ máy chủ) để test được.
"""

import hashlib
import secrets
from datetime import datetime, timedelta

from services.auth import verify_value
from services.bao_mat import tao_thong_bao
from models.lich import ca_khop, chuoi_ca_lien, khoang_ca

SO_LAN_SAI_TOI_DA = 5
PHUT_KHOA = 5


class LoiQuay(Exception):
    """Lỗi trả về cho màn hình quầy. ma: mã HTTP, so_giay: số giây còn khóa (nếu có)."""

    def __init__(self, ma: int, thong_diep: str, so_giay: int = 0):
        super().__init__(thong_diep)
        self.ma = ma
        self.thong_diep = thong_diep
        self.so_giay = so_giay


# ---------- Khóa khi sai PIN ----------


def _doc(conn, khoa: str) -> int:
    row = conn.execute("SELECT gia_tri FROM cai_dat WHERE khoa = ?", (khoa,)).fetchone()
    return row["gia_tri"] if row else 0


def _ghi(conn, khoa: str, gia_tri: int) -> None:
    conn.execute("INSERT OR REPLACE INTO cai_dat (khoa, gia_tri) VALUES (?, ?)", (khoa, gia_tri))


def so_giay_con_khoa(conn, bay_gio: datetime) -> int:
    """0 = đang không khóa. pin_khoa_den lưu dạng số giây (timestamp)."""
    return max(0, _doc(conn, "pin_khoa_den") - int(bay_gio.timestamp()))


def mo_khoa(conn) -> None:
    _ghi(conn, "pin_khoa_den", 0)
    _ghi(conn, "pin_sai_lien_tiep", 0)


def xac_thuc_pin(conn, pin: str, bay_gio: datetime) -> dict:
    """Trả về nhân viên đang làm có PIN này, hoặc báo LoiQuay (sai PIN / đang khóa).
    Hàm tự commit bộ đếm sai để lần sai vẫn được ghi dù bước sau lỗi."""
    con_khoa = so_giay_con_khoa(conn, bay_gio)
    if con_khoa:
        raise LoiQuay(429, f"Nhập sai quá {SO_LAN_SAI_TOI_DA} lần. Thử lại sau {con_khoa} giây.", con_khoa)
    if not (len(pin) == 4 and pin.isdigit()):
        raise LoiQuay(400, "PIN gồm 4 chữ số")

    for nv in conn.execute(
        "SELECT id, ho_ten, pin_hash FROM nhan_vien WHERE trang_thai = 'dang_lam'"
    ).fetchall():
        if verify_value(pin, nv["pin_hash"]):
            _ghi(conn, "pin_sai_lien_tiep", 0)
            conn.commit()
            return {"id": nv["id"], "ho_ten": nv["ho_ten"]}

    so_lan = _doc(conn, "pin_sai_lien_tiep") + 1
    if so_lan >= SO_LAN_SAI_TOI_DA:
        _ghi(conn, "pin_khoa_den", int(bay_gio.timestamp()) + PHUT_KHOA * 60)
        _ghi(conn, "pin_sai_lien_tiep", 0)
        conn.commit()
        raise LoiQuay(429, f"Nhập sai {SO_LAN_SAI_TOI_DA} lần. Màn hình bị khóa {PHUT_KHOA} phút.",
                      PHUT_KHOA * 60)
    _ghi(conn, "pin_sai_lien_tiep", so_lan)
    conn.commit()
    raise LoiQuay(401, f"Sai PIN (còn {SO_LAN_SAI_TOI_DA - so_lan} lần thử)")


# ---------- Quy tắc Vào ca / Ra ca (hàm thuần) ----------


def ca_vao_duoc(lich_nv: list, ca_mau: dict, bay_gio: datetime, phut_som: int):
    """Ca hôm nay mà nhân viên được bấm Vào ca lúc `bay_gio`.
    Trả về (mục lịch, None) nếu được, hoặc (None, lý do) nếu không."""
    hom_nay = bay_gio.date().isoformat()
    ca_hom_nay = []
    for muc in lich_nv:
        if muc["ngay"] == hom_nay:
            ca_hom_nay.append((muc, *khoang_ca(muc["ngay"], ca_mau[muc["ca_mau_id"]])))
    if not ca_hom_nay:
        return None, "Bạn không có ca hôm nay"
    ca_hom_nay.sort(key=lambda x: x[1])

    # Không mở sớm qua nửa đêm hôm trước, để giờ vào luôn cùng ngày với ca (khớp lịch khi tính công)
    nua_dem = datetime.combine(bay_gio.date(), datetime.min.time(), tzinfo=bay_gio.tzinfo)
    for muc, bat_dau, ket_thuc in ca_hom_nay:
        if max(bat_dau - timedelta(minutes=phut_som), nua_dem) <= bay_gio < ket_thuc:
            return muc, None
    for muc, bat_dau, _ in ca_hom_nay:
        if bat_dau - timedelta(minutes=phut_som) > bay_gio:
            mo = max(bat_dau - timedelta(minutes=phut_som), nua_dem)
            ten = ca_mau[muc["ca_mau_id"]]["ten"]
            return None, f"Chưa tới giờ ca: ca {ten} bắt đầu {bat_dau:%H:%M}, vào được từ {mo:%H:%M}"
    return None, "Ca hôm nay đã kết thúc"


def ca_dang_mo(cham_cong_mo: list, lich_nv: list, ca_mau: dict, bay_gio: datetime, gio_qua_han: int):
    """Lần chấm công đang mở (chưa Ra ca) còn bấm Ra ca được: (chấm công, mục lịch ca đầu, kết thúc ca cuối chuỗi).
    lich_nv nên gồm cả ngày mai, để ca qua đêm nối được với ca sáng hôm sau.
    None nếu không có, hoặc ca mới nhất đã quá giờ kết thúc + gio_qua_han (coi là quên Ra ca),
    hoặc không khớp ca nào trong lịch (dữ liệu cũ)."""
    if not cham_cong_mo:
        return None
    c = max(cham_cong_mo, key=lambda x: x["gio_vao"])
    khop = ca_khop(c, lich_nv, ca_mau)
    if khop is None:
        return None
    muc = khop[0]
    # Làm liền nhiều ca (vd 06–12 + 12–18, hay Khuya 22–06 + Sáng 06–12 hôm sau) bằng một lần Vào:
    # Ra ca được tới hết ca liền cuối + gio_qua_han; hỏi "ra sớm" theo giờ hết ca cuối của chuỗi.
    het_chuoi = chuoi_ca_lien(khop, lich_nv, ca_mau)[-1][2]
    if bay_gio > het_chuoi + timedelta(hours=gio_qua_han):
        return None
    return c, muc, het_chuoi


# ---------- Máy quầy (chỉ máy đã được chủ quán kích hoạt mới chấm công được) ----------

NGAY_GIU_MAY = 400  # trình duyệt (Chrome) không giữ cookie quá 400 ngày


def _bam_the(the: str) -> str:
    """Hash thẻ máy quầy. Thẻ là chuỗi ngẫu nhiên dài nên sha256 (không cần salt) là đủ
    và tra cứu được trực tiếp trong database."""
    return hashlib.sha256(the.encode("utf-8")).hexdigest()


def han_may(lan_dung_cuoi: str) -> datetime:
    """Máy hết hạn sau 400 ngày không dùng (cookie trên máy hết hạn)."""
    return datetime.fromisoformat(lan_dung_cuoi) + timedelta(days=NGAY_GIU_MAY)


def kich_hoat_may(conn, ten_may: str, bay_gio: datetime) -> str:
    """Tạo thẻ cho máy mới, trả về thẻ (để đặt vào cookie). DB chỉ lưu hash."""
    the = secrets.token_hex(32)
    conn.execute(
        "INSERT INTO may_quay (ten_may, ma_the_hash, kich_hoat_luc, lan_dung_cuoi) VALUES (?, ?, ?, ?)",
        (ten_may, _bam_the(the), bay_gio.isoformat(), bay_gio.isoformat()),
    )
    conn.commit()
    return the


def kiem_tra_may(conn, the: str | None, bay_gio: datetime) -> dict | None:
    """Thẻ hợp lệ thì ghi lần dùng cuối (gia hạn thêm 400 ngày) và trả về máy; không thì None."""
    if not the:
        return None
    row = conn.execute("SELECT * FROM may_quay WHERE ma_the_hash = ?", (_bam_the(the),)).fetchone()
    if row is None or han_may(row["lan_dung_cuoi"]) < bay_gio:
        return None
    conn.execute("UPDATE may_quay SET lan_dung_cuoi = ?, da_bao_het_han = 0 WHERE id = ?",
                 (bay_gio.isoformat(), row["id"]))
    conn.commit()
    return dict(row)


def bao_may_sap_het_han(conn, bay_gio: datetime, so_ngay: int) -> None:
    """Máy còn <= so_ngay là hết hạn mà chưa báo thì tạo thông báo (mỗi máy 1 lần)."""
    for m in conn.execute("SELECT * FROM may_quay WHERE da_bao_het_han = 0").fetchall():
        han = han_may(m["lan_dung_cuoi"])
        if han - bay_gio <= timedelta(days=so_ngay):
            tao_thong_bao(
                conn, "may_het_han",
                f"Máy quầy \"{m['ten_may']}\" sẽ hết hạn ngày {han:%d/%m/%Y}. "
                "Hãy mở trang /quay trên máy đó để gia hạn.",
                bay_gio,
            )
            conn.execute("UPDATE may_quay SET da_bao_het_han = 1 WHERE id = ?", (m["id"],))
    conn.commit()
