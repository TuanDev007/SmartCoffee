r"""
Tự kiểm tra máy quầy (kích hoạt, kiểm tra thẻ, hết hạn, báo sắp hết hạn).
Chạy (trong thư mục backend): .venv\Scripts\python -m pytest tests\test_may_quay.py  (hoặc: .venv\Scripts\python -m tests.test_may_quay)
"""

import sqlite3
from datetime import timedelta

from core.db import SCHEMA
from models.lich import thoi_diem
from models.quay import bao_may_sap_het_han, kich_hoat_may, kiem_tra_may

LUC = thoi_diem("2026-12-01", "08:00")


def tao_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def thong_bao(conn):
    return conn.execute("SELECT loai, noi_dung FROM thong_bao").fetchall()


def test_chua_kich_hoat_bi_chan():
    conn = tao_db()
    assert kiem_tra_may(conn, None, LUC) is None
    assert kiem_tra_may(conn, "the-gia", LUC) is None


def test_kich_hoat_xong_dung_duoc_va_chi_luu_hash():
    conn = tao_db()
    the = kich_hoat_may(conn, "iPad quầy", LUC)
    assert kiem_tra_may(conn, the, LUC)["ten_may"] == "iPad quầy"
    assert conn.execute("SELECT ma_the_hash FROM may_quay").fetchone()[0] != the


def test_thu_hoi_thi_bi_chan():
    conn = tao_db()
    the = kich_hoat_may(conn, "iPad", LUC)
    conn.execute("DELETE FROM may_quay")
    assert kiem_tra_may(conn, the, LUC) is None


def test_dung_lai_thi_gia_han_400_ngay():
    conn = tao_db()
    the = kich_hoat_may(conn, "iPad", LUC)
    assert kiem_tra_may(conn, the, LUC + timedelta(days=399)) is not None  # gia hạn tới ngày 399 + 400
    assert kiem_tra_may(conn, the, LUC + timedelta(days=799)) is not None
    assert kiem_tra_may(conn, the, LUC + timedelta(days=799 + 401)) is None  # bỏ không quá 400 ngày


def test_bao_sap_het_han_chi_mot_lan():
    conn = tao_db()
    the = kich_hoat_may(conn, "iPad", LUC)
    bao_may_sap_het_han(conn, LUC + timedelta(days=369), 30)  # còn 31 ngày: chưa báo
    assert thong_bao(conn) == []
    bao_may_sap_het_han(conn, LUC + timedelta(days=370), 30)  # còn 30 ngày: báo
    bao_may_sap_het_han(conn, LUC + timedelta(days=371), 30)  # đã báo rồi: không báo lại
    tb = thong_bao(conn)
    assert len(tb) == 1 and tb[0]["loai"] == "may_het_han" and "iPad" in tb[0]["noi_dung"]
    # Dùng lại máy (gia hạn) thì lần sắp hết hạn sau được báo tiếp
    kiem_tra_may(conn, the, LUC + timedelta(days=371))
    bao_may_sap_het_han(conn, LUC + timedelta(days=371 + 370), 30)
    assert len(thong_bao(conn)) == 2


if __name__ == "__main__":
    cac_test = [f for ten, f in list(globals().items()) if ten.startswith("test_")]
    for f in cac_test:
        f()
    print(f"OK: {len(cac_test)} bài kiểm tra máy quầy đều đạt")
