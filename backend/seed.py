"""
Tạo dữ liệu giả cho Smart Cafe mini: 1 tài khoản chủ quán, 7 nhân viên
(6 người có 30 ngày ca làm gần nhất, 1 người mới chưa có ca làm nào —
để luôn có sẵn người xóa hẳn được), và đơn giá giờ của từng người.

Chạy lại file này sẽ xóa sạch dữ liệu cũ trong các bảng liên quan rồi tạo lại,
để luôn có một bộ dữ liệu giả sạch, không bị trùng lặp.

Cách chạy: backend\\.venv\\Scripts\\python backend\\seed.py
"""

import random
import sys
from datetime import datetime, timedelta, timezone

from auth import hash_value
from db import get_connection, init_db

# Console Windows mặc định dùng bảng mã cp1258, không in được hết tiếng Việt có dấu.
# Ép stdout/stderr sang UTF-8 để in ra không bị lỗi.
sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

# Giờ Việt Nam UTC+7, dùng cho mọi mốc thời gian lưu vào DB
VN_TZ = timezone(timedelta(hours=7))

# 6 nhân viên giả, có ca làm: (họ tên, sđt, vị trí, đơn giá/giờ VNĐ, PIN 4 số)
NHAN_VIEN_GIA = [
    ("Lan", "0901111222", "Pha chế", 25_000, "1111"),
    ("Minh", "0902222333", "Phục vụ", 22_000, "2222"),
    ("Huy", "0903333444", "Pha chế", 26_000, "3333"),
    ("Trang", "0904444555", "Phục vụ", 22_000, "4444"),
    ("Nam", "0905555666", "Thu ngân", 24_000, "5555"),
    ("Yến", "0906666777", "Phục vụ", 22_000, "6666"),
]

# Nhân viên mới, cố ý KHÔNG tạo ca làm nào cho người này, để luôn có sẵn
# một người xóa hẳn được (nút Xóa chỉ hiện khi nhân viên chưa có công).
NHAN_VIEN_MOI_CHUA_CO_CA = ("Việt", "0907777888", "Phục vụ", 22_000, "7777")

# Tài khoản chủ quán demo. CHỈ dùng để chạy thử, không dùng khi triển khai thật.
TAI_KHOAN_DEMO = ("admin01", "123456")

SO_NGAY_CA_LAM = 30
# Index (0-based) của các ca cố ý để thiếu gio_ra, để bước 4 có sẵn dữ liệu thử
CA_THIEU_RA_CA = {3, 10, 22}


def xoa_du_lieu_cu(conn) -> None:
    """Xóa dữ liệu cũ của các bảng mà seed.py này tạo, giữ nguyên các bảng khác.

    Xóa phien_dang_nhap trước vì bảng này tham chiếu tai_khoan (khóa ngoại).
    """
    conn.execute("DELETE FROM phien_dang_nhap")
    conn.execute("DELETE FROM ca_lam")
    conn.execute("DELETE FROM don_gia")
    conn.execute("DELETE FROM nhan_vien")
    conn.execute("DELETE FROM tai_khoan")
    # Reset bộ đếm id để lần seed nào cũng ra id giống nhau, dễ kiểm tra
    conn.execute(
        "DELETE FROM sqlite_sequence WHERE name IN "
        "('ca_lam', 'don_gia', 'nhan_vien', 'tai_khoan', 'phien_dang_nhap')"
    )


def tao_tai_khoan_demo(conn) -> None:
    ten_dang_nhap, mat_khau = TAI_KHOAN_DEMO
    conn.execute(
        "INSERT INTO tai_khoan (ten_dang_nhap, mat_khau_hash) VALUES (?, ?)",
        (ten_dang_nhap, hash_value(mat_khau)),
    )


def _them_nhan_vien(conn, ho_ten, sdt, vi_tri, gia_gio, pin, ngay_vao) -> int:
    cur = conn.execute(
        "INSERT INTO nhan_vien (ho_ten, sdt, vi_tri, pin_hash, trang_thai, ngay_vao) "
        "VALUES (?, ?, ?, ?, 'dang_lam', ?)",
        (ho_ten, sdt, vi_tri, hash_value(pin), ngay_vao),
    )
    nhan_vien_id = cur.lastrowid
    conn.execute(
        "INSERT INTO don_gia (nhan_vien_id, gia_gio, ap_dung_tu) VALUES (?, ?, ?)",
        (nhan_vien_id, gia_gio, ngay_vao),
    )
    return nhan_vien_id


def tao_nhan_vien_va_don_gia(conn) -> list[int]:
    """Tạo 6 nhân viên có ca làm và đơn giá giờ ban đầu. Trả về danh sách id.

    ngay_vao và ap_dung_tu phải sớm hơn ca làm giả sớm nhất (cách đây
    SO_NGAY_CA_LAM ngày), nếu không bước tính lương sau này sẽ không tìm
    thấy đơn giá áp dụng cho các ca làm cũ.
    """
    ngay_vao = (
        datetime.now(VN_TZ) - timedelta(days=SO_NGAY_CA_LAM + 5)
    ).strftime("%Y-%m-%d")
    ids = [
        _them_nhan_vien(conn, ho_ten, sdt, vi_tri, gia_gio, pin, ngay_vao)
        for ho_ten, sdt, vi_tri, gia_gio, pin in NHAN_VIEN_GIA
    ]
    return ids


def tao_nhan_vien_chua_co_ca(conn) -> None:
    """Tạo nhân viên mới nhất, chưa có ca làm nào — để sẵn một người xóa được."""
    hom_nay = datetime.now(VN_TZ).strftime("%Y-%m-%d")
    ho_ten, sdt, vi_tri, gia_gio, pin = NHAN_VIEN_MOI_CHUA_CO_CA
    _them_nhan_vien(conn, ho_ten, sdt, vi_tri, gia_gio, pin, hom_nay)


def tao_ca_lam_gia(conn, nhan_vien_ids: list[int]) -> None:
    """Tạo ca làm cho mỗi ngày trong 30 ngày gần nhất.

    Mỗi ngày, mỗi nhân viên có khoảng 70% cơ hội có một ca (để dữ liệu
    không đều tăm tắp, giống thực tế hơn). Một vài ca cố ý thiếu gio_ra.
    """
    random.seed(42)  # cố định để chạy lại ra cùng một bộ dữ liệu
    hom_nay = datetime.now(VN_TZ).replace(hour=0, minute=0, second=0, microsecond=0)
    so_ca_da_tao = 0

    for so_ngay_truoc in range(SO_NGAY_CA_LAM, 0, -1):
        ngay = hom_nay - timedelta(days=so_ngay_truoc)
        for nhan_vien_id in nhan_vien_ids:
            if random.random() > 0.7:
                continue  # ngày này người này không làm

            gio_bat_dau = random.choice([7, 13])  # ca sáng hoặc ca chiều
            phut_lech = random.randint(-10, 15)  # đi sớm/trễ vài phút, đúng SPEC
            gio_vao = ngay.replace(hour=gio_bat_dau) + timedelta(minutes=phut_lech)
            so_gio_lam = random.uniform(4, 6)
            gio_ra = gio_vao + timedelta(hours=so_gio_lam)

            thieu_ra_ca = so_ca_da_tao in CA_THIEU_RA_CA
            gio_ra_luu = None if thieu_ra_ca else gio_ra.isoformat()

            conn.execute(
                "INSERT INTO ca_lam (nhan_vien_id, gio_vao, gio_ra, nguon, trang_thai) "
                "VALUES (?, ?, ?, 'pin', 'hop_le')",
                (nhan_vien_id, gio_vao.isoformat(), gio_ra_luu),
            )
            so_ca_da_tao += 1


def kiem_tra(conn) -> None:
    """Tự kiểm tra dữ liệu giả vừa tạo, dừng chương trình nếu sai."""
    so_nhan_vien = conn.execute("SELECT COUNT(*) FROM nhan_vien").fetchone()[0]
    assert so_nhan_vien == 7, f"Phải có đúng 7 nhân viên, hiện có {so_nhan_vien}"

    so_nv_chua_co_ca = conn.execute(
        "SELECT COUNT(*) FROM nhan_vien nv WHERE NOT EXISTS "
        "(SELECT 1 FROM ca_lam WHERE ca_lam.nhan_vien_id = nv.id)"
    ).fetchone()[0]
    assert so_nv_chua_co_ca == 1, (
        f"Phải có đúng 1 nhân viên chưa có ca làm, hiện có {so_nv_chua_co_ca}"
    )

    so_ca = conn.execute("SELECT COUNT(*) FROM ca_lam").fetchone()[0]
    assert so_ca > 0, "Phải có ít nhất 1 ca làm"

    so_ca_sai = conn.execute(
        "SELECT COUNT(*) FROM ca_lam WHERE gio_ra IS NOT NULL AND gio_ra < gio_vao"
    ).fetchone()[0]
    assert so_ca_sai == 0, f"Có {so_ca_sai} ca có gio_ra trước gio_vao"

    so_ca_thieu_ra = conn.execute(
        "SELECT COUNT(*) FROM ca_lam WHERE gio_ra IS NULL"
    ).fetchone()[0]
    assert so_ca_thieu_ra == len(CA_THIEU_RA_CA), (
        f"Phải có {len(CA_THIEU_RA_CA)} ca thiếu Ra ca, hiện có {so_ca_thieu_ra}"
    )

    print(f"Kiểm tra OK: {so_nhan_vien} nhân viên ({so_nv_chua_co_ca} chưa có ca làm), "
          f"{so_ca} ca làm, {so_ca_thieu_ra} ca thiếu Ra ca.")


def main() -> None:
    init_db()
    conn = get_connection()
    try:
        xoa_du_lieu_cu(conn)
        tao_tai_khoan_demo(conn)
        nhan_vien_ids = tao_nhan_vien_va_don_gia(conn)
        tao_ca_lam_gia(conn, nhan_vien_ids)
        tao_nhan_vien_chua_co_ca(conn)
        conn.commit()
        kiem_tra(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
