r"""
Tự kiểm tra sửa công (sua_cong.py). Chạy (trong thư mục backend): .venv\Scripts\python -m tests.test_sua_cong
"""

import sqlite3

from core.db import SCHEMA
from models.lich import thoi_diem
from models.sua_cong import LoiSuaCong, ca_thieu_ra, ca_trong_thang, huy_ca, lich_su, sua_ca, them_ca

LUC = thoi_diem("2026-12-05", "20:00")  # "bây giờ" khi sửa


def tao_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    conn.execute("INSERT INTO nhan_vien (id, ho_ten, vi_tri, pin_hash, trang_thai, ngay_vao) "
                 "VALUES (1, 'Lan', 'pha_che', 'x', 'dang_lam', '2026-01-01')")
    conn.execute("INSERT INTO nhan_vien (id, ho_ten, vi_tri, pin_hash, trang_thai, ngay_vao) "
                 "VALUES (2, 'Cũ', 'pha_che', 'y', 'nghi', '2026-01-01')")
    conn.execute("INSERT INTO ca_mau (id, ten, gio_bat_dau, gio_ket_thuc) VALUES (1, 'Sáng', '06:00', '12:00')")
    return conn


def vao_ca(conn, nv, vao, ra=None):
    return conn.execute(
        "INSERT INTO ca_lam (nhan_vien_id, gio_vao, gio_ra, nguon, trang_thai) VALUES (?, ?, ?, 'pin', 'hop_le')",
        (nv, vao, ra)).lastrowid


def bi_chan(ham, *args):
    try:
        ham(*args)
    except LoiSuaCong as loi:
        return str(loi)
    assert False, "phải bị chặn"


def test_sua_gio_ra_ghi_lich_su_day_du():
    conn = tao_db()
    ca = vao_ca(conn, 1, "2026-12-03T06:00:00+07:00")
    assert len(ca_thieu_ra(conn, LUC, 4)) == 1
    sua_ca(conn, ca, "2026-12-03T06:00", "2026-12-03T12:05", "Quên bấm Ra ca", "admin01", LUC)
    assert ca_thieu_ra(conn, LUC, 4) == []
    ls = lich_su(conn, ca)[0]
    assert ls["gia_tri_cu"] == "vào 06:00 03/12/2026 · ra (trống)"
    assert ls["gia_tri_moi"] == "vào 06:00 03/12/2026 · ra 12:05 03/12/2026"
    assert ls["nguoi_sua"] == "admin01" and ls["ly_do"] == "Quên bấm Ra ca" and ls["thoi_diem"]


def test_bat_buoc_ly_do_va_gio_hop_le():
    conn = tao_db()
    ca = vao_ca(conn, 1, "2026-12-03T06:00:00+07:00")
    assert "Lý do" in bi_chan(sua_ca, conn, ca, "2026-12-03T06:00", "2026-12-03T12:00", "  ", "a", LUC)
    assert "sau giờ vào" in bi_chan(sua_ca, conn, ca, "2026-12-03T06:00", "2026-12-03T05:00", "x", "a", LUC)
    assert "24 giờ" in bi_chan(sua_ca, conn, ca, "2026-12-03T06:00", "2026-12-04T07:00", "x", "a", LUC)
    assert "tương lai" in bi_chan(sua_ca, conn, ca, "2026-12-03T06:00", "2026-12-06T07:00", "x", "a", LUC)


def test_khong_trung_gio_ca_khac():
    conn = tao_db()
    vao_ca(conn, 1, "2026-12-03T06:00:00+07:00", "2026-12-03T12:00:00+07:00")
    assert "Trùng giờ" in bi_chan(them_ca, conn, 1, "2026-12-03T11:00", "2026-12-03T15:00", "x", "a", LUC)
    them_ca(conn, 1, "2026-12-03T12:00", "2026-12-03T18:00", "Máy quầy hỏng", "a", LUC)  # nối tiếp thì được


def test_them_ca_tay_va_huy_ca():
    conn = tao_db()
    ca = them_ca(conn, 1, "2026-12-04T06:00", "2026-12-04T12:00", "Máy quầy hỏng", "admin01", LUC)
    assert conn.execute("SELECT nguon FROM ca_lam WHERE id = ?", (ca,)).fetchone()[0] == "sua_tay"
    assert lich_su(conn, ca)[0]["gia_tri_cu"] == "(chưa có)"
    huy_ca(conn, ca, "Nhập nhầm ngày", "admin01", LUC)
    assert lich_su(conn, ca)[0]["gia_tri_moi"] == "Đã hủy"
    assert "đã hủy" in bi_chan(sua_ca, conn, ca, "2026-12-04T06:00", "2026-12-04T11:00", "x", "a", LUC)
    # Ca đã hủy không còn tính trùng giờ
    them_ca(conn, 1, "2026-12-04T06:00", "2026-12-04T12:00", "Nhập lại", "admin01", LUC)


def test_nhan_vien_da_nghi_khong_sua_duoc():
    conn = tao_db()
    ca = vao_ca(conn, 2, "2026-12-03T06:00:00+07:00")
    assert "nghỉ việc" in bi_chan(sua_ca, conn, ca, "2026-12-03T06:00", "2026-12-03T12:00", "x", "a", LUC)
    assert "nghỉ việc" in bi_chan(huy_ca, conn, ca, "x", "a", LUC)
    assert "nghỉ việc" in bi_chan(them_ca, conn, 2, "2026-12-04T06:00", "2026-12-04T12:00", "x", "a", LUC)


def test_dang_trong_ca_duoc_danh_dau():
    conn = tao_db()
    conn.execute("INSERT INTO lich_ca (ngay, ca_mau_id, nhan_vien_id) VALUES ('2026-12-05', 1, 1)")
    vao_ca(conn, 1, "2026-12-05T06:00:00+07:00")
    assert ca_thieu_ra(conn, thoi_diem("2026-12-05", "15:00"), 4)[0]["dang_trong_ca"] is True
    assert ca_thieu_ra(conn, thoi_diem("2026-12-05", "16:30"), 4)[0]["dang_trong_ca"] is False


def test_ca_khong_cham_gio_lich_thi_la_ngoai_lich():
    conn = tao_db()
    conn.execute("INSERT INTO lich_ca (ngay, ca_mau_id, nhan_vien_id) VALUES ('2026-11-29', 1, 1)")
    vao_ca(conn, 1, "2026-11-29T19:00:00+07:00")  # tối, lịch là ca Sáng
    vao_ca(conn, 1, "2026-11-29T05:50:00+07:00", "2026-11-29T12:00:00+07:00")
    ds = ca_trong_thang(conn, "2026-11-01", "2026-11-30", LUC, 4)
    assert [d["ca_lich"] for d in ds] == ["Sáng 06:00–12:00", None]


if __name__ == "__main__":
    cac_test = [f for ten, f in list(globals().items()) if ten.startswith("test_")]
    for f in cac_test:
        f()
    print(f"OK: {len(cac_test)} bài kiểm tra sửa công đều đạt")
