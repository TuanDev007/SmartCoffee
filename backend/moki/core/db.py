"""
Tạo và kết nối database SQLite cho Smart Cafe mini.

File database nằm ở backend/cafe.db. Đây là database demo (dữ liệu giả) PM cho phép đưa lên Git, xem SPEC
"Mô hình dữ liệu"; các database khác và file backup không commit (xem .gitignore).
Có các bảng theo SPEC.md mục "Mô hình dữ liệu".
"""

import sqlite3
from pathlib import Path

# Đường dẫn file database, luôn nằm cạnh file này (không phụ thuộc nơi chạy lệnh)
DB_PATH = Path(__file__).parent.parent / "cafe.db"


def get_connection() -> sqlite3.Connection:
    """Mở kết nối tới database, trả về theo dạng dict thay vì tuple."""
    conn = sqlite3.connect("file:moki?mode=memory&cache=shared", uri=True)
    conn.row_factory = sqlite3.Row  # cho phép lấy cột theo tên, vd row["ho_ten"]
    conn.execute("PRAGMA foreign_keys = ON")  # bật kiểm tra khóa ngoại
    return conn


# Câu lệnh tạo bảng. Dùng "IF NOT EXISTS" để chạy lại không bị lỗi.
SCHEMA = """
CREATE TABLE IF NOT EXISTS tai_khoan (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ten_dang_nhap TEXT NOT NULL UNIQUE,
    mat_khau_hash TEXT NOT NULL,
    sai_lien_tiep INTEGER NOT NULL DEFAULT 0,  -- số lần sai mật khẩu liên tiếp
    khoa_den INTEGER NOT NULL DEFAULT 0  -- khóa đăng nhập tới thời điểm này (timestamp giây), 0 = không khóa
);

CREATE TABLE IF NOT EXISTS nhan_vien (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ho_ten TEXT NOT NULL,
    sdt TEXT,
    vi_tri TEXT NOT NULL CHECK (vi_tri IN ('pha_che', 'phuc_vu', 'thu_ngan')),
    pin_hash TEXT NOT NULL,
    trang_thai TEXT NOT NULL CHECK (trang_thai IN ('dang_lam', 'nghi')),
    ngay_vao TEXT NOT NULL,
    ngay_lam_cuoi TEXT,  -- "YYYY-MM-DD", chủ quán nhập khi cho nghỉ việc; NULL khi đang làm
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
    trang_thai TEXT NOT NULL DEFAULT 'hop_le' CHECK (trang_thai IN ('hop_le', 'da_huy')),
    -- Xác nhận giờ Ra vượt ca lịch / phủ qua khoảng nghỉ: lưu đúng giờ Ra đã được xác nhận;
    -- giờ Ra đổi khác giá trị này thì coi như chưa xác nhận
    ra_xac_nhan TEXT,
    nguoi_xac_nhan_ra TEXT,
    thoi_diem_xac_nhan_ra TEXT,
    ly_do_xac_nhan_ra TEXT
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
    da_xem INTEGER NOT NULL DEFAULT 0,
    loai TEXT  -- 'xam_nhap' (thanh đỏ) / 'may_het_han' (thanh vàng)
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
    ('phu_cap_dem', 30),  -- % phụ cấp giờ làm 22h–6h, sàn 30% theo Điều 98 BLLĐ 2019
    ('phut_vao_som', 15),  -- được bấm Vào ca sớm tối đa bao nhiêu phút trước giờ ca
    ('gio_qua_han_ra_ca', 4),  -- hết ca quá bao nhiêu giờ mà chưa Ra ca thì coi là quên Ra ca
    ('phut_mien_xac_nhan_ra', 0),  -- ra trễ trong bấy nhiêu phút đầu thì tự tính, không cần xác nhận; 0 = tắt
    ('pin_sai_lien_tiep', 0),  -- màn hình quầy: số lần sai PIN liên tiếp
    ('pin_khoa_den', 0),  -- màn hình quầy: khóa tới thời điểm này (timestamp giây), 0 = không khóa
    ('ngay_bao_het_han_may', 30),  -- báo chủ quán trước bao nhiêu ngày khi máy quầy sắp hết hạn
    ('email_canh_bao', ''),  -- email nhận cảnh báo (SQLite cho phép lưu chữ trong cột INTEGER)
    ('so_ngay_off_thang', 2),  -- mỗi tháng nhân viên được xin off tối đa bao nhiêu ngày
    ('ngay_bao_truoc_off', 3);  -- phải xin off trước ít nhất bao nhiêu ngày

-- Lịch sử giá trị ngưỡng (hiện chỉ có phut_mien_xac_nhan_ra): mỗi lần đổi giá trị thêm 1 dòng, không sửa / xóa.
-- Mỗi lượt chấm công dùng giá trị có hiệu lực tại giờ Vào của nó, nên đổi ngưỡng không làm đổi lương lượt cũ.
CREATE TABLE IF NOT EXISTS lich_su_nguong (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    khoa TEXT NOT NULL,
    gia_tri INTEGER NOT NULL,
    hieu_luc_tu TEXT NOT NULL  -- thời điểm lưu (ISO, giờ Việt Nam)
);

-- Đơn xin off của nhân viên (gửi ở màn hình quầy, chủ quán duyệt ở trang Xếp ca)
CREATE TABLE IF NOT EXISTS don_off (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nhan_vien_id INTEGER NOT NULL REFERENCES nhan_vien(id),
    ngay TEXT NOT NULL,
    ly_do TEXT NOT NULL,
    trang_thai TEXT NOT NULL CHECK (trang_thai IN ('cho_duyet', 'da_duyet', 'tu_choi', 'da_huy')),
    ly_do_tu_choi TEXT,
    tao_luc TEXT NOT NULL,
    xu_ly_luc TEXT,
    ca_da_go TEXT,  -- tên các ca bị gỡ khỏi lịch khi duyệt
    ca_da_go_id TEXT  -- mã ca mẫu đã gỡ, cách nhau dấu phẩy (để xếp lại khi nhân viên hủy đơn)
);

-- Đề nghị đổi ca: A (gửi) đổi ca của mình lấy ca của B (nhận); B nhập PIN để đồng ý
CREATE TABLE IF NOT EXISTS doi_ca (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nguoi_gui_id INTEGER NOT NULL REFERENCES nhan_vien(id),
    lich_ca_gui_id INTEGER NOT NULL,  -- ca của A (dòng lich_ca)
    nguoi_nhan_id INTEGER NOT NULL REFERENCES nhan_vien(id),
    lich_ca_nhan_id INTEGER NOT NULL,  -- ca của B
    mo_ta TEXT NOT NULL,  -- "Sáng T5 10/12 ↔ Chiều T6 11/12", giữ lại kể cả khi lịch đổi
    trang_thai TEXT NOT NULL CHECK (trang_thai IN ('cho_tra_loi', 'dong_y', 'tu_choi', 'da_huy', 'het_hieu_luc')),
    tao_luc TEXT NOT NULL,
    xu_ly_luc TEXT
);

-- Máy quầy đã được chủ quán kích hoạt. Chỉ lưu hash của thẻ (cookie), không lưu thẻ thật.
CREATE TABLE IF NOT EXISTS may_quay (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ten_may TEXT NOT NULL,
    ma_the_hash TEXT NOT NULL UNIQUE,
    kich_hoat_luc TEXT NOT NULL,
    lan_dung_cuoi TEXT NOT NULL,
    da_bao_het_han INTEGER NOT NULL DEFAULT 0  -- 1 = đã báo sắp hết hạn, dùng lại máy thì về 0
);

-- Mỗi lần chủ quán đặt phụ cấp đêm dưới 30% và tick "hiểu rủi ro pháp lý" thì ghi một dòng
CREATE TABLE IF NOT EXISTS xac_nhan_phu_cap_dem (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    muc INTEGER NOT NULL,
    nguoi_xac_nhan TEXT NOT NULL,
    thoi_diem TEXT NOT NULL
);

-- Hội thoại chung giữa chủ quán và trợ lý Moki. workspace (chỉ ở tin assistant) là JSON
-- {"tool", "tham_so", "component"}: không lưu số liệu, F5 thì gọi lại tool để lấy số mới.
CREATE TABLE IF NOT EXISTS tin_nhan_ai (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    vai_tro TEXT NOT NULL CHECK (vai_tro IN ('user', 'assistant')),
    noi_dung TEXT NOT NULL,
    workspace TEXT,
    tao_luc TEXT NOT NULL,
    hoi_lai INTEGER NOT NULL DEFAULT 0  -- 1 = tin này là câu Moki hỏi lại (câu sau của chủ quán là câu đáp)
);
"""

# Vị trí cố định: mã lưu trong DB -> tên hiện trên giao diện
VI_TRI = {"pha_che": "Pha chế", "phuc_vu": "Phục vụ", "thu_ngan": "Thu ngân"}


# Cột thêm sau khi database đã có dữ liệu: (bảng, cột, kiểu). CREATE TABLE IF NOT EXISTS
# không thêm cột vào bảng đã có, nên phải ALTER TABLE riêng.
COT_THEM_SAU = [
    ("tai_khoan", "sai_lien_tiep", "INTEGER NOT NULL DEFAULT 0"),
    ("tai_khoan", "khoa_den", "INTEGER NOT NULL DEFAULT 0"),
    ("thong_bao", "loai", "TEXT"),
    ("don_off", "ca_da_go_id", "TEXT"),
    ("tin_nhan_ai", "hoi_lai", "INTEGER NOT NULL DEFAULT 0"),
    ("ca_lam", "ra_xac_nhan", "TEXT"),
    ("ca_lam", "nguoi_xac_nhan_ra", "TEXT"),
    ("ca_lam", "thoi_diem_xac_nhan_ra", "TEXT"),
    ("ca_lam", "ly_do_xac_nhan_ra", "TEXT"),
    ("nhan_vien", "ngay_lam_cuoi", "TEXT"),
]


def init_db() -> None:
    """Tạo đủ các bảng nếu chưa có, kèm ngưỡng mặc định; thêm cột mới vào bảng cũ."""
    conn = get_connection()
    try:
        conn.executescript(SCHEMA)
        for bang, cot, kieu in COT_THEM_SAU:
            da_co = [r["name"] for r in conn.execute(f"PRAGMA table_info({bang})")]
            if cot not in da_co:
                conn.execute(f"ALTER TABLE {bang} ADD COLUMN {cot} {kieu}")
        conn.commit()
    finally:
        conn.close()


if __name__ == "__main__":
    init_db()
    print(f"Đã tạo database tại {DB_PATH}")
