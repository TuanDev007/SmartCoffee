r"""
Tự kiểm tra hàm sinh PIN. Chạy (trong thư mục backend): .venv\Scripts\python -m pytest tests\test_pin.py  (hoặc: .venv\Scripts\python -m tests.test_pin)
Dùng database tạm trong RAM, không đụng tới cafe.db.
"""

import sqlite3
from unittest.mock import patch

from fastapi import HTTPException

from services.auth import hash_value
from controllers.nhan_vien import _sinh_pin_moi


def _db_tam(cac_pin_dang_dung, pin_nguoi_nghi=None):
    """Tạo bảng nhan_vien tối giản trong RAM với các PIN cho trước."""
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("CREATE TABLE nhan_vien (id INTEGER PRIMARY KEY, pin_hash TEXT, trang_thai TEXT)")
    for pin in cac_pin_dang_dung:
        conn.execute("INSERT INTO nhan_vien (pin_hash, trang_thai) VALUES (?, 'dang_lam')", (hash_value(pin),))
    if pin_nguoi_nghi:
        conn.execute("INSERT INTO nhan_vien (pin_hash, trang_thai) VALUES (?, 'nghi')", (hash_value(pin_nguoi_nghi),))
    return conn


def test_boc_trung_thi_boc_lai():
    # Ép máy bốc lần lượt 1234 (trùng), 5678 (trùng), rồi 42 → phải ra "0042"
    conn = _db_tam(["1234", "5678"])
    with patch("controllers.nhan_vien.secrets.randbelow", side_effect=[1234, 5678, 42]):
        assert _sinh_pin_moi(conn) == "0042"


def test_pin_cua_nguoi_da_nghi_duoc_dung_lai():
    conn = _db_tam([], pin_nguoi_nghi="1111")
    with patch("controllers.nhan_vien.secrets.randbelow", return_value=1111):
        assert _sinh_pin_moi(conn) == "1111"


def test_trung_mai_thi_bao_loi():
    conn = _db_tam(["7777"])
    with patch("controllers.nhan_vien.secrets.randbelow", return_value=7777):
        try:
            _sinh_pin_moi(conn)
            assert False, "phải báo lỗi khi không sinh được PIN"
        except HTTPException as loi:
            assert loi.status_code == 500


def test_pin_luon_4_so():
    conn = _db_tam([])
    for _ in range(200):
        pin = _sinh_pin_moi(conn)
        assert len(pin) == 4 and pin.isdigit()


if __name__ == "__main__":
    test_boc_trung_thi_boc_lai()
    test_pin_cua_nguoi_da_nghi_duoc_dung_lai()
    test_trung_mai_thi_bao_loi()
    test_pin_luon_4_so()
    print("OK: 4 bài kiểm tra sinh PIN đều đạt")
