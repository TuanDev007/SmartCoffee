r"""
Tự kiểm tra xin off (off.py). Chạy (trong thư mục backend): .venv\Scripts\python -m pytest tests\test_off.py  (hoặc: .venv\Scripts\python -m tests.test_off)
"""

import sqlite3

from core.db import SCHEMA
from models.lich import thoi_diem
from models.off import LoiOff, da_duyet_off, duyet_don, gui_don, huy_don, tu_choi_don

LUC = thoi_diem("2026-12-01", "08:00")  # hôm nay 01/12, xin sớm nhất 04/12
NGUONG = {"so_ngay_off_thang": 2, "ngay_bao_truoc_off": 3}


def tao_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    conn.execute("INSERT INTO nhan_vien (id, ho_ten, vi_tri, pin_hash, trang_thai, ngay_vao) "
                 "VALUES (1, 'Lan', 'phuc_vu', 'x', 'dang_lam', '2026-01-01')")
    conn.execute("INSERT INTO ca_mau (id, ten, gio_bat_dau, gio_ket_thuc, can_phuc_vu) VALUES (1, 'Sáng', '06:00', '12:00', 1)")
    return conn


def gui(conn, ngay, ly_do="Việc nhà"):
    return gui_don(conn, 1, "Lan", ngay, ly_do, LUC, NGUONG)


def bi_chan(ham, *args):
    try:
        ham(*args)
    except LoiOff as loi:
        return str(loi)
    assert False, "phải bị chặn"


def test_phai_xin_truoc_3_ngay():
    conn = tao_db()
    assert "trước ít nhất 3 ngày" in bi_chan(gui, conn, "2026-12-03")
    gui(conn, "2026-12-04")


def test_mot_ngay_mot_don_con_hieu_luc():
    conn = tao_db()
    don = gui(conn, "2026-12-10")
    assert "đã xin off ngày này" in bi_chan(gui, conn, "2026-12-10")
    tu_choi_don(conn, don, "Thiếu người", LUC)
    gui(conn, "2026-12-10")  # bị từ chối thì được xin lại


def test_toi_da_2_ngay_moi_thang_theo_thang_cua_ngay_off():
    conn = tao_db()
    gui(conn, "2026-12-10")
    don = gui(conn, "2026-12-11")
    assert "dùng hết 2 ngày" in bi_chan(gui, conn, "2026-12-12")
    gui(conn, "2027-01-05")  # tháng sau vẫn còn lượt
    huy_don(conn, 1, "Lan", don, LUC)  # tự hủy thì trả lại lượt
    gui(conn, "2026-12-12")


def test_duyet_thi_go_ca_va_chan_xep_lai():
    conn = tao_db()
    conn.execute("INSERT INTO lich_ca (ngay, ca_mau_id, nhan_vien_id) VALUES ('2026-12-10', 1, 1)")
    don = gui(conn, "2026-12-10")
    assert duyet_don(conn, don, LUC) == ["Sáng 06:00–12:00"]
    assert conn.execute("SELECT COUNT(*) FROM lich_ca").fetchone()[0] == 0
    assert da_duyet_off(conn, 1, "2026-12-10")
    assert "không còn chờ duyệt" in bi_chan(duyet_don, conn, don, LUC)



def test_tu_choi_bat_buoc_ly_do_va_co_thanh_xanh():
    conn = tao_db()
    don = gui(conn, "2026-12-10")
    assert "Lý do" in bi_chan(tu_choi_don, conn, don, "  ", LUC)
    assert conn.execute("SELECT loai FROM thong_bao").fetchone()["loai"] == "don_off"


def duyet_ngay_10(conn):
    conn.execute("INSERT INTO lich_ca (ngay, ca_mau_id, nhan_vien_id) VALUES ('2026-12-10', 1, 1)")
    don = gui(conn, "2026-12-10")
    duyet_don(conn, don, LUC)
    return don


def test_huy_don_da_duyet_con_thieu_nguoi_thi_xep_lai():
    conn = tao_db()
    don = duyet_ngay_10(conn)
    tb = huy_don(conn, 1, "Lan", don, LUC)
    assert "được xếp lại ca Sáng" in tb
    assert conn.execute("SELECT nhan_vien_id FROM lich_ca WHERE ngay = '2026-12-10'").fetchall()[0][0] == 1
    assert not da_duyet_off(conn, 1, "2026-12-10")
    gui(conn, "2026-12-11")
    gui(conn, "2026-12-12")  # đơn đã hủy trả lại lượt
    canh_bao = conn.execute("SELECT noi_dung FROM thong_bao WHERE noi_dung LIKE '%hủy off%'").fetchone()
    assert "Đã tự xếp lại ca Sáng" in canh_bao[0]


def test_huy_don_da_duyet_da_co_nguoi_thay():
    conn = tao_db()
    don = duyet_ngay_10(conn)
    conn.execute("INSERT INTO nhan_vien (id, ho_ten, vi_tri, pin_hash, trang_thai, ngay_vao) "
                 "VALUES (2, 'Minh', 'phuc_vu', 'y', 'dang_lam', '2026-01-01')")
    conn.execute("INSERT INTO lich_ca (ngay, ca_mau_id, nhan_vien_id) VALUES ('2026-12-10', 1, 2)")
    tb = huy_don(conn, 1, "Lan", don, LUC)
    assert "đã có người thay" in tb
    assert conn.execute("SELECT COUNT(*) FROM lich_ca WHERE nhan_vien_id = 1").fetchone()[0] == 0
    assert "cần xếp lịch mới" in conn.execute(
        "SELECT noi_dung FROM thong_bao WHERE noi_dung LIKE '%hủy off%'").fetchone()[0]


def test_khong_huy_don_da_duyet_tu_ngay_off():
    conn = tao_db()
    don = duyet_ngay_10(conn)
    assert "trước ngày off" in bi_chan(huy_don, conn, 1, "Lan", don, thoi_diem("2026-12-10", "05:00"))


def test_khong_huy_don_cua_nguoi_khac():
    conn = tao_db()
    don = gui(conn, "2026-12-10")
    assert "Không tìm thấy" in bi_chan(huy_don, conn, 2, "Lan", don, LUC)


if __name__ == "__main__":
    cac_test = [f for ten, f in list(globals().items()) if ten.startswith("test_")]
    for f in cac_test:
        f()
    print(f"OK: {len(cac_test)} bài kiểm tra xin off đều đạt")
