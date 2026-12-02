r"""
Tự kiểm tra chặn đoán mật khẩu chủ quán (bao_mat.py). Chạy (trong thư mục backend): .venv\Scripts\python -m pytest tests\test_bao_mat.py  (hoặc: .venv\Scripts\python -m tests.test_bao_mat)
"""

import sqlite3
from datetime import timedelta

from services.auth import hash_value, kiem_tra_phien, tao_phien
from services.bao_mat import TaiKhoanBiKhoa, kiem_tra_mat_khau
from core.db import SCHEMA
from models.lich import thoi_diem

LUC = thoi_diem("2026-12-01", "08:00")


def tao_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    conn.execute("INSERT INTO tai_khoan (id, ten_dang_nhap, mat_khau_hash) VALUES (1, 'admin01', ?)",
                 (hash_value("123456"),))
    return conn


def thu(conn, mat_khau, luc=LUC, ten="admin01"):
    return kiem_tra_mat_khau(conn, ten, mat_khau, luc, "1.2.3.4", "đăng nhập")


def sai_5_lan(conn, luc=LUC):
    for _ in range(4):
        assert thu(conn, "sai", luc) is None
    try:
        thu(conn, "sai", luc)
        assert False, "lần sai thứ 5 phải khóa"
    except TaiKhoanBiKhoa as loi:
        assert loi.so_giay == 15 * 60


def canh_bao(conn):
    return conn.execute("SELECT loai, noi_dung FROM thong_bao").fetchall()


def test_dung_mat_khau():
    conn = tao_db()
    assert thu(conn, "123456") == 1


def test_sai_5_lan_thi_khoa_15_phut_va_co_canh_bao():
    conn = tao_db()
    sai_5_lan(conn)
    cb = canh_bao(conn)
    assert len(cb) == 1 and cb[0]["loai"] == "xam_nhap" and "1.2.3.4" in cb[0]["noi_dung"]


def test_dang_khoa_thi_dung_mat_khau_cung_bi_chan():
    conn = tao_db()
    sai_5_lan(conn)
    try:
        thu(conn, "123456", LUC + timedelta(minutes=14))
        assert False
    except TaiKhoanBiKhoa as loi:
        assert loi.so_giay == 60
    # Hết 15 phút thì đăng nhập lại được
    assert thu(conn, "123456", LUC + timedelta(minutes=15)) == 1
    assert len(canh_bao(conn)) == 1  # nhập trong lúc khóa không tạo thêm cảnh báo


def test_dung_mat_khau_reset_bo_dem():
    conn = tao_db()
    for _ in range(4):
        thu(conn, "sai")
    assert thu(conn, "123456") == 1
    for _ in range(4):
        assert thu(conn, "sai") is None  # đếm lại từ 0, chưa bị khóa


def test_phien_cu_van_dung_duoc_khi_khoa():
    conn = tao_db()
    token = tao_phien(conn, 1)
    sai_5_lan(conn)
    assert kiem_tra_phien(conn, token) == 1


def test_ten_khong_ton_tai():
    conn = tao_db()
    for _ in range(10):
        assert thu(conn, "x", ten="khong_co") is None
    assert canh_bao(conn) == []


if __name__ == "__main__":
    cac_test = [f for ten, f in list(globals().items()) if ten.startswith("test_")]
    for f in cac_test:
        f()
    print(f"OK: {len(cac_test)} bài kiểm tra chặn đoán mật khẩu đều đạt")
