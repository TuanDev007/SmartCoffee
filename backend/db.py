"""
Tạo và kết nối database SQLite cho Smart Cafe mini.

File database nằm ở backend/cafe.db (không commit, xem .gitignore).
Có 8 bảng theo SPEC.md mục "Mô hình dữ liệu".
"""

import sqlite3
from pathlib import Path

# Đường dẫn file database, luôn nằm cạnh file này (không phụ thuộc nơi chạy lệnh)
DB_PATH = Path(__file__).parent / "cafe.db"


def get_connection() -> sqlite3.Connection:
    """Mở kết nối tới database, trả về theo dạng dict thay vì tuple."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row  # cho phép lấy cột theo tên, vd row["ho_ten"]
    conn.execute("PRAGMA foreign_keys = ON")  # bật kiểm tra khóa ngoại
    return conn


# Câu lệnh tạo bảng. Dùng "IF NOT EXISTS" để chạy lại không bị lỗi.
SCHEMA = """
CREATE TABLE IF NOT EXISTS tai_khoan (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ten_dang_nhap TEXT NOT NULL UNIQUE,
    mat_khau_hash TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS nhan_vien (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ho_ten TEXT NOT NULL,
    sdt TEXT,
    vi_tri TEXT NOT NULL,
    pin_hash TEXT NOT NULL,
    trang_thai TEXT NOT NULL CHECK (trang_thai IN ('dang_lam', 'nghi')),
    ngay_vao TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS don_gia (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nhan_vien_id INTEGER NOT NULL REFERENCES nhan_vien(id),
    gia_gio INTEGER NOT NULL,
    ap_dung_tu TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ca_lam (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nhan_vien_id INTEGER NOT NULL REFERENCES nhan_vien(id),
    gio_vao TEXT NOT NULL,
    gio_ra TEXT,
    nguon TEXT NOT NULL CHECK (nguon IN ('pin', 'sua_tay', 'file', 'may')),
    trang_thai TEXT NOT NULL DEFAULT 'hop_le' CHECK (trang_thai IN ('hop_le', 'da_huy'))
);

CREATE TABLE IF NOT EXISTS lich_su_sua (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ca_lam_id INTEGER NOT NULL REFERENCES ca_lam(id),
    gia_tri_cu TEXT,
    gia_tri_moi TEXT,
    nguoi_sua TEXT NOT NULL,
    thoi_diem TEXT NOT NULL,
    ly_do TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS ngay_le (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ngay TEXT NOT NULL,
    ten_le TEXT NOT NULL,
    nam INTEGER NOT NULL
);

CREATE TABLE IF NOT EXISTS he_so_le (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ngay TEXT NOT NULL,
    nhan_vien_id INTEGER REFERENCES nhan_vien(id),
    he_so INTEGER NOT NULL CHECK (he_so >= 100),
    xac_nhan_rui_ro INTEGER NOT NULL DEFAULT 0,
    nguoi_xac_nhan TEXT,
    thoi_diem TEXT
);

CREATE TABLE IF NOT EXISTS phien_dang_nhap (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    token TEXT NOT NULL UNIQUE,
    tai_khoan_id INTEGER NOT NULL REFERENCES tai_khoan(id),
    tao_luc TEXT NOT NULL,
    het_han TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS thong_bao (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    noi_dung TEXT NOT NULL,
    gui_cho TEXT NOT NULL CHECK (gui_cho IN ('chu_quan', 'nhan_vien')),
    tao_luc TEXT NOT NULL,
    da_xem INTEGER NOT NULL DEFAULT 0
);
"""


def init_db() -> None:
    """Tạo đủ 8 bảng nếu chưa có."""
    conn = get_connection()
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    print(f"Đã tạo database tại {DB_PATH}")
