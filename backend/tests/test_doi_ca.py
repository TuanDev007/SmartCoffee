r"""
Tự kiểm tra đổi ca (doi_ca.py). Chạy (trong thư mục backend): .venv\Scripts\python -m pytest tests\test_doi_ca.py  (hoặc: .venv\Scripts\python -m tests.test_doi_ca)
"""

import sqlite3

from core.db import SCHEMA
from models.doi_ca import LoiDoiCa, gui_de_nghi, huy_de_nghi, tra_loi
from models.lich import thoi_diem

LUC = thoi_diem("2026-12-01", "08:00")  # hôm nay 01/12


def tao_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    for id_, ten, vi_tri in ((1, "Lan", "phuc_vu"), (2, "Minh", "phuc_vu"), (3, "Huy", "pha_che")):
        conn.execute("INSERT INTO nhan_vien (id, ho_ten, vi_tri, pin_hash, trang_thai, ngay_vao) "
                     "VALUES (?, ?, ?, 'x', 'dang_lam', '2026-01-01')", (id_, ten, vi_tri))
    conn.execute("INSERT INTO ca_mau (id, ten, gio_bat_dau, gio_ket_thuc) VALUES (1, 'Sáng', '06:00', '12:00')")
    conn.execute("INSERT INTO ca_mau (id, ten, gio_bat_dau, gio_ket_thuc) VALUES (2, 'Chiều', '12:00', '18:00')")
    conn.execute("INSERT INTO ca_mau (id, ten, gio_bat_dau, gio_ket_thuc) VALUES (3, 'Ca dài', '10:00', '16:00')")
    return conn


def xep(conn, ngay, ca_mau_id, nhan_vien_id):
    return conn.execute("INSERT INTO lich_ca (ngay, ca_mau_id, nhan_vien_id) VALUES (?, ?, ?)",
                        (ngay, ca_mau_id, nhan_vien_id)).lastrowid


def nguoi_cua(conn, lich_ca_id):
    return conn.execute("SELECT nhan_vien_id FROM lich_ca WHERE id = ?", (lich_ca_id,)).fetchone()[0]


def bi_chan(ham, *args):
    try:
        ham(*args)
    except LoiDoiCa as loi:
        return str(loi)
    assert False, "phải bị chặn"


def test_dong_y_thi_hoan_doi_va_bao_chu_quan():
    conn = tao_db()
    ca_lan, ca_minh = xep(conn, "2026-12-03", 1, 1), xep(conn, "2026-12-04", 2, 2)
    dn = gui_de_nghi(conn, 1, ca_lan, ca_minh, LUC)
    assert "Đã đổi ca" in tra_loi(conn, 2, dn, True, LUC)
    assert nguoi_cua(conn, ca_lan) == 2 and nguoi_cua(conn, ca_minh) == 1
    assert conn.execute("SELECT loai FROM thong_bao").fetchone()["loai"] == "doi_ca"


def test_tu_choi_va_huy_khong_doi_lich():
    conn = tao_db()
    ca_lan, ca_minh = xep(conn, "2026-12-03", 1, 1), xep(conn, "2026-12-04", 2, 2)
    dn = gui_de_nghi(conn, 1, ca_lan, ca_minh, LUC)
    assert "Không tìm thấy" in bi_chan(tra_loi, conn, 1, dn, True, LUC)  # người gửi không tự đồng ý được
    tra_loi(conn, 2, dn, False, LUC)
    dn2 = gui_de_nghi(conn, 1, ca_lan, ca_minh, LUC)
    huy_de_nghi(conn, 1, dn2, LUC)
    assert nguoi_cua(conn, ca_lan) == 1 and nguoi_cua(conn, ca_minh) == 2


def test_chi_cung_vi_tri_va_tu_ngay_mai():
    conn = tao_db()
    ca_lan = xep(conn, "2026-12-03", 1, 1)
    ca_huy = xep(conn, "2026-12-04", 2, 3)
    assert "cùng vị trí" in bi_chan(gui_de_nghi, conn, 1, ca_lan, ca_huy, LUC)
    ca_minh_hom_nay = xep(conn, "2026-12-01", 2, 2)
    assert "ngày mai" in bi_chan(gui_de_nghi, conn, 1, ca_lan, ca_minh_hom_nay, LUC)


def test_khong_trung_gio():
    conn = tao_db()
    ca_lan = xep(conn, "2026-12-03", 1, 1)
    xep(conn, "2026-12-04", 1, 1)  # Lan đã có ca Sáng 04/12
    ca_minh = xep(conn, "2026-12-04", 3, 2)  # Ca dài 10:00–16:00 trùng giờ ca Sáng
    assert "trùng giờ" in bi_chan(gui_de_nghi, conn, 1, ca_lan, ca_minh, LUC)


def test_khong_nhan_ca_ngay_da_off():
    conn = tao_db()
    ca_lan, ca_minh = xep(conn, "2026-12-03", 1, 1), xep(conn, "2026-12-04", 2, 2)
    conn.execute("INSERT INTO don_off (nhan_vien_id, ngay, ly_do, trang_thai, tao_luc) "
                 "VALUES (1, '2026-12-04', 'x', 'da_duyet', '')")
    assert "duyệt off" in bi_chan(gui_de_nghi, conn, 1, ca_lan, ca_minh, LUC)


def test_lich_doi_truoc_khi_dong_y_thi_het_hieu_luc():
    conn = tao_db()
    ca_lan, ca_minh = xep(conn, "2026-12-03", 1, 1), xep(conn, "2026-12-04", 2, 2)
    dn = gui_de_nghi(conn, 1, ca_lan, ca_minh, LUC)
    assert "đang có đề nghị" in bi_chan(gui_de_nghi, conn, 1, ca_lan, ca_minh, LUC)
    conn.execute("DELETE FROM lich_ca WHERE id = ?", (ca_minh,))  # chủ quán gỡ ca của Minh
    assert "hết hiệu lực" in tra_loi(conn, 2, dn, True, LUC)
    assert conn.execute("SELECT trang_thai FROM doi_ca").fetchone()[0] == "het_hieu_luc"


if __name__ == "__main__":
    cac_test = [f for ten, f in list(globals().items()) if ten.startswith("test_")]
    for f in cac_test:
        f()
    print(f"OK: {len(cac_test)} bài kiểm tra đổi ca đều đạt")
