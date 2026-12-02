r"""
Tự kiểm tra màn hình quầy (quay.py). Chạy (trong thư mục backend): .venv\Scripts\python -m pytest tests\test_quay.py  (hoặc: .venv\Scripts\python -m tests.test_quay)
"""

import sqlite3
from datetime import timedelta

from services.auth import hash_value
from core.db import SCHEMA
from models.lich import thoi_diem
from models.quay import LoiQuay, ca_dang_mo, ca_vao_duoc, mo_khoa, so_giay_con_khoa, xac_thuc_pin

NGAY = "2026-12-02"
CA = {
    1: {"ten": "Sáng", "gio_bat_dau": "06:00", "gio_ket_thuc": "12:00"},
    2: {"ten": "Chiều", "gio_bat_dau": "12:00", "gio_ket_thuc": "18:00"},
    3: {"ten": "Khuya", "gio_bat_dau": "22:00", "gio_ket_thuc": "06:00"},
}


def xep(ngay, ca_id):
    return {"ngay": ngay, "ca_mau_id": ca_id, "nhan_vien_id": 1}


def luc(gio, ngay=NGAY):
    return thoi_diem(ngay, gio)


def test_vao_ca_som_toi_da_15_phut():
    lich = [xep(NGAY, 1)]
    assert ca_vao_duoc(lich, CA, luc("05:45"), 15)[0] == lich[0]
    muc, ly_do = ca_vao_duoc(lich, CA, luc("05:44"), 15)
    assert muc is None and ly_do == "Chưa tới giờ ca: ca Sáng bắt đầu 06:00, vào được từ 05:45"
    assert ca_vao_duoc(lich, CA, luc("11:59"), 15)[0] == lich[0]  # vào trễ vẫn được (ghi nhận trễ)
    assert ca_vao_duoc(lich, CA, luc("12:00"), 15) == (None, "Ca hôm nay đã kết thúc")


def test_khong_co_ca_hom_nay_bi_chan():
    lich = [xep("2026-12-01", 1)]  # chỉ có ca hôm qua
    assert ca_vao_duoc(lich, CA, luc("06:00"), 15) == (None, "Bạn không có ca hôm nay")


def test_hai_ca_trong_ngay_chon_dung_ca():
    lich = [xep(NGAY, 1), xep(NGAY, 2)]
    assert ca_vao_duoc(lich, CA, luc("11:50"), 15)[0] == lich[0]  # còn trong ca Sáng
    assert ca_vao_duoc(lich, CA, luc("12:10"), 15)[0] == lich[1]


def test_ca_khuya_vao_21h50_ra_6h_hom_sau():
    lich = [xep(NGAY, 3)]
    assert ca_vao_duoc(lich, CA, luc("21:50"), 15)[0] == lich[0]
    c = {"nhan_vien_id": 1, "gio_vao": luc("21:50"), "gio_ra": None}
    # 05:00 sáng hôm sau vẫn đang trong ca Khuya, Ra ca được
    kq = ca_dang_mo([c], lich, CA, luc("05:00", "2026-12-03"), 4)
    assert kq is not None and kq[2] == luc("06:00", "2026-12-03")


def test_ca_mo_qua_han_coi_la_quen_ra_ca():
    lich = [xep(NGAY, 1)]
    c = {"nhan_vien_id": 1, "gio_vao": luc("06:00"), "gio_ra": None}
    assert ca_dang_mo([c], lich, CA, luc("15:59"), 4) is not None  # hết ca 12:00 + 4 giờ
    assert ca_dang_mo([c], lich, CA, luc("16:01"), 4) is None
    # Chấm công mở không khớp lịch nào (dữ liệu cũ) cũng không cho Ra ca
    assert ca_dang_mo([c], [], CA, luc("07:00"), 4) is None


def test_lam_lien_hai_ca_ra_ca_duoc_toi_het_ca_cuoi():
    """Vào 06:00 làm liền Sáng + Chiều: tới 17:00 (quá 12:00 + 4 giờ) vẫn Ra ca được; hết 18:00 + 4 giờ mới coi là quên.
    Mốc "ra sớm" là hết ca cuối của chuỗi (18:00, R-02)."""
    lich = [xep(NGAY, 1), xep(NGAY, 2)]
    c = {"nhan_vien_id": 1, "gio_vao": luc("06:00"), "gio_ra": None}
    kq = ca_dang_mo([c], lich, CA, luc("17:00"), 4)
    assert kq is not None and kq[1] == lich[0] and kq[2] == luc("18:00")
    assert ca_dang_mo([c], lich, CA, luc("21:59"), 4) is not None
    assert ca_dang_mo([c], lich, CA, luc("22:01"), 4) is None


def tao_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    conn.execute("INSERT INTO nhan_vien (id, ho_ten, sdt, vi_tri, pin_hash, trang_thai, ngay_vao) "
                 "VALUES (1, 'Lan', '', 'pha_che', ?, 'dang_lam', '2026-01-01')", (hash_value("1111"),))
    conn.execute("INSERT INTO nhan_vien (id, ho_ten, sdt, vi_tri, pin_hash, trang_thai, ngay_vao) "
                 "VALUES (2, 'Cũ', '', 'pha_che', ?, 'nghi', '2026-01-01')", (hash_value("2222"),))
    return conn


def loi(conn, pin, bay_gio):
    try:
        xac_thuc_pin(conn, pin, bay_gio)
    except LoiQuay as e:
        return e
    raise AssertionError("đáng lẽ phải lỗi")


def test_pin_dung_va_nhan_vien_nghi():
    conn = tao_db()
    assert xac_thuc_pin(conn, "1111", luc("06:00"))["ho_ten"] == "Lan"
    assert loi(conn, "2222", luc("06:00")).ma == 401  # đã nghỉ việc: không chấm công được


def test_sai_5_lan_khoa_5_phut():
    conn = tao_db()
    t = luc("06:00")
    for i in range(4):
        assert loi(conn, "9999", t).ma == 401
    assert xac_thuc_pin(conn, "1111", t)["id"] == 1  # đúng 1 lần thì đếm lại từ đầu
    for i in range(4):
        loi(conn, "9999", t)
    e = loi(conn, "9999", t)  # lần sai thứ 5 liên tiếp
    assert e.ma == 429 and so_giay_con_khoa(conn, t) == 300
    assert loi(conn, "1111", t + timedelta(minutes=4)).ma == 429  # PIN đúng cũng bị chặn khi đang khóa
    assert xac_thuc_pin(conn, "1111", t + timedelta(minutes=5))["id"] == 1  # hết 5 phút thì mở


def test_chu_quan_mo_khoa():
    conn = tao_db()
    t = luc("06:00")
    for i in range(5):
        loi(conn, "9999", t)
    mo_khoa(conn)
    assert so_giay_con_khoa(conn, t) == 0 and xac_thuc_pin(conn, "1111", t)["id"] == 1


if __name__ == "__main__":
    cac_test = [f for ten, f in list(globals().items()) if ten.startswith("test_")]
    for f in cac_test:
        f()
    print(f"OK: {len(cac_test)} bài kiểm tra màn hình quầy đều đạt")


def test_ra_som_theo_het_ca_cuoi_chuoi_qua_nua_dem():
    """R-02: Khuya 22–06 nối Sáng 06–12 hôm sau bằng một lần Vào; bấm Ra 23:00 thì mốc "ra sớm" là 12:00 hôm sau.
    Chuỗi 06–12 + 12–18 bấm Ra 15:00: mốc là 18:00 nên vẫn phải hỏi ra sớm."""
    hom_sau = "2026-12-03"
    lich = [xep(NGAY, 3), xep(hom_sau, 1)]
    c = {"nhan_vien_id": 1, "gio_vao": luc("22:00"), "gio_ra": None}
    kq = ca_dang_mo([c], lich, CA, luc("23:00"), 4)
    assert kq[1] == lich[0] and kq[2] == luc("12:00", hom_sau)
    lich = [xep(NGAY, 1), xep(NGAY, 2)]
    c = {"nhan_vien_id": 1, "gio_vao": luc("06:00"), "gio_ra": None}
    kq = ca_dang_mo([c], lich, CA, luc("15:00"), 4)
    assert luc("15:00") < kq[2] == luc("18:00")
