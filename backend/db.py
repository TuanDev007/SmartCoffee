"""
Tạo và kết nối database SQLite cho Smart Cafe mini.

File database nằm ở backend/cafe.db (không commit, xem .gitignore).
Có các bảng theo SPEC.md mục "Mô hình dữ liệu".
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
    vi_tri TEXT NOT NULL CHECK (vi_tri IN ('pha_che', 'phuc_vu', 'thu_ngan')),
    pin_hash TEXT NOT NULL,
    trang_thai TEXT NOT NULL CHECK (trang_thai IN ('dang_lam', 'nghi')),
    ngay_vao TEXT NOT NULL,
    -- Thông tin hồ sơ, được để trống; đủ hết thì hồ sơ "Hoàn thành" (xem ho_so.py)
    so_cccd TEXT NOT NULL DEFAULT '',
    dia_chi TEXT NOT NULL DEFAULT '',
    ngan_hang TEXT NOT NULL DEFAULT '',
    so_tai_khoan TEXT NOT NULL DEFAULT ''
);

-- File hồ sơ (ảnh CCCD, hợp đồng...). File thật nằm ở backend/uploads/<ten_luu>
CREATE TABLE IF NOT EXISTS ho_so_file (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nhan_vien_id INTEGER NOT NULL REFERENCES nhan_vien(id),
    loai TEXT NOT NULL CHECK (loai IN ('cccd', 'hop_dong', 'khac')),
    ten_goc TEXT NOT NULL,
    ten_luu TEXT NOT NULL UNIQUE,
    ngay_tai_len TEXT NOT NULL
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

-- Ca mẫu chủ quán khai trong Cài đặt; giờ dạng "HH:MM", không có ca qua nửa đêm
CREATE TABLE IF NOT EXISTS ca_mau (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ten TEXT NOT NULL,
    gio_bat_dau TEXT NOT NULL,
    gio_ket_thuc TEXT NOT NULL,
    can_pha_che INTEGER NOT NULL DEFAULT 0 CHECK (can_pha_che >= 0),
    can_phuc_vu INTEGER NOT NULL DEFAULT 0 CHECK (can_phuc_vu >= 0),
    can_thu_ngan INTEGER NOT NULL DEFAULT 0 CHECK (can_thu_ngan >= 0),
    CHECK (gio_ket_thuc <> gio_bat_dau)  -- nhỏ hơn = ca qua đêm
);

-- Một dòng = một người được xếp vào một ca của một ngày
CREATE TABLE IF NOT EXISTS lich_ca (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ngay TEXT NOT NULL,
    ca_mau_id INTEGER NOT NULL REFERENCES ca_mau(id),
    nhan_vien_id INTEGER NOT NULL REFERENCES nhan_vien(id),
    UNIQUE (ngay, ca_mau_id, nhan_vien_id)
);

-- Ngưỡng kiểm tra lịch, chủ quán chỉnh trong Cài đặt
CREATE TABLE IF NOT EXISTS cai_dat (
    khoa TEXT PRIMARY KEY,
    gia_tri INTEGER NOT NULL
);

-- Giá trị mặc định theo SPEC; OR IGNORE để không ghi đè khi chủ quán đã sửa
INSERT OR IGNORE INTO cai_dat (khoa, gia_tri) VALUES
    ('lech_gio_tuan', 8),
    ('gio_toi_da_ngay', 8),
    ('phut_tre_cho_phep', 10),
    ('phu_cap_dem', 30);  -- % phụ cấp giờ làm 22h–6h, sàn 30% theo Điều 98 BLLĐ 2019

-- Mỗi lần chủ quán đặt phụ cấp đêm dưới 30% và tick "hiểu rủi ro pháp lý" thì ghi một dòng
CREATE TABLE IF NOT EXISTS xac_nhan_phu_cap_dem (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    muc INTEGER NOT NULL,
    nguoi_xac_nhan TEXT NOT NULL,
    thoi_diem TEXT NOT NULL
);
"""

# Vị trí cố định: mã lưu trong DB -> tên hiện trên giao diện
VI_TRI = {"pha_che": "Pha chế", "phuc_vu": "Phục vụ", "thu_ngan": "Thu ngân"}


def init_db() -> None:
    """Tạo đủ các bảng nếu chưa có, kèm ngưỡng mặc định."""
    conn = get_connection()
    try:
        conn.executescript(SCHEMA)
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    print(f"Đã tạo database tại {DB_PATH}")
