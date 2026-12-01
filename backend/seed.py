"""
Tạo dữ liệu giả cho Smart Cafe mini: 1 tài khoản chủ quán, 7 nhân viên
(6 người có lịch ca + chấm công 30 ngày gần nhất, 1 người mới chưa có ca nào —
để luôn có sẵn người xóa hẳn được), đơn giá giờ, 3 ca mẫu và lịch ca.

Chấm công giả được SINH TỪ LỊCH, cố ý có đi trễ, về sớm, vắng mặt và thiếu Ra ca
để thử các mục "Kiểm tra lịch" (SPEC mục 4. Xếp ca).

Chạy lại file này sẽ xóa sạch dữ liệu cũ trong các bảng liên quan rồi tạo lại,
để luôn có một bộ dữ liệu giả sạch, không bị trùng lặp.

Cách chạy: backend\\.venv\\Scripts\\python backend\\seed.py
"""

import random
import sys
from datetime import datetime, timedelta, timezone

from services.auth import hash_value
from models.ho_so import THU_MUC_FILE
from core.db import get_connection, init_db
from models.lich import kiem_tra_tuan

# Console Windows mặc định dùng bảng mã cp1258, không in được hết tiếng Việt có dấu.
# Ép stdout/stderr sang UTF-8 để in ra không bị lỗi.
sys.stdout.reconfigure(encoding="utf-8")
sys.stderr.reconfigure(encoding="utf-8")

# Giờ Việt Nam UTC+7, dùng cho mọi mốc thời gian lưu vào DB
VN_TZ = timezone(timedelta(hours=7))

# 6 nhân viên giả, có ca làm: (họ tên, sđt, vị trí, đơn giá/giờ VNĐ, PIN 4 số)
NHAN_VIEN_GIA = [
    ("Lan", "0901111222", "pha_che", 25_000, "1111"),
    ("Minh", "0902222333", "phuc_vu", 22_000, "2222"),
    ("Huy", "0903333444", "pha_che", 26_000, "3333"),
    ("Trang", "0904444555", "phuc_vu", 22_000, "4444"),
    ("Nam", "0905555666", "thu_ngan", 24_000, "5555"),
    ("Yến", "0906666777", "phuc_vu", 22_000, "6666"),
]

# Nhân viên mới, cố ý KHÔNG tạo ca làm nào cho người này, để luôn có sẵn
# một người xóa hẳn được (nút Xóa chỉ hiện khi nhân viên chưa có công).
NHAN_VIEN_MOI_CHUA_CO_CA = ("Việt", "0907777888", "phuc_vu", 22_000, "7777")

# Tài khoản chủ quán demo. CHỈ dùng để chạy thử, không dùng khi triển khai thật.
TAI_KHOAN_DEMO = ("admin01", "123456")

SO_NGAY_CA_LAM = 30
# Index (0-based) của các ca cố ý để thiếu gio_ra, để bước sửa công có sẵn dữ liệu thử
CA_THIEU_RA_CA = {3, 10, 22}

# 3 ca mẫu: (tên, bắt đầu, kết thúc, cần pha chế, cần phục vụ, cần thu ngân).
# Mỗi ca cần 1 người mỗi vị trí; quán chỉ có 1 thu ngân (Nam) nên lịch sẽ có lỗi "thiếu vị trí".
CA_MAU_GIA = [
    ("Sáng", "06:00", "12:00", 1, 1, 1),
    ("Chiều", "12:00", "18:00", 1, 1, 1),
    ("Tối", "18:00", "22:00", 1, 1, 1),
]


def xoa_du_lieu_cu(conn) -> None:
    """Xóa dữ liệu cũ của các bảng mà seed.py này tạo, giữ nguyên các bảng khác.

    Xóa phien_dang_nhap trước vì bảng này tham chiếu tai_khoan (khóa ngoại).
    """
    conn.execute("DELETE FROM phien_dang_nhap")
    # File hồ sơ: xóa cả file thật trên ổ đĩa, không để file mồ côi
    for (ten_luu,) in conn.execute("SELECT ten_luu FROM ho_so_file").fetchall():
        (THU_MUC_FILE / ten_luu).unlink(missing_ok=True)
    conn.execute("DELETE FROM ho_so_file")
    conn.execute("DELETE FROM lich_ca")
    conn.execute("DELETE FROM ca_mau")
    conn.execute("DELETE FROM ca_lam")
    conn.execute("DELETE FROM don_gia")
    conn.execute("DELETE FROM nhan_vien")
    conn.execute("DELETE FROM tai_khoan")
    # Reset bộ đếm id để lần seed nào cũng ra id giống nhau, dễ kiểm tra
    conn.execute(
        "DELETE FROM sqlite_sequence WHERE name IN "
        "('ca_lam', 'don_gia', 'nhan_vien', 'tai_khoan', 'phien_dang_nhap', 'lich_ca', 'ca_mau')"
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


# Hồ sơ giả: (CCCD, địa chỉ, ngân hàng, số TK). Chỉ 3 người đầu đủ hồ sơ,
# những người còn lại thiếu, để trang Nhân sự có cả 2 loại tag.
HO_SO_GIA = [
    ("079200001111", "12 Lê Lợi, Q1, TP.HCM", "Vietcombank", "0071000111222"),
    ("079200002222", "45 Hai Bà Trưng, Q3, TP.HCM", "Techcombank", "19033344455566"),
    ("079200003333", "8 Nguyễn Trãi, Q5, TP.HCM", "MB Bank", "0901234567"),
    ("079200004444", "", "", ""),  # chỉ có CCCD
]


def dien_ho_so(conn, nhan_vien_ids: list) -> None:
    for nv_id, (cccd, dia_chi, ngan_hang, so_tk) in zip(nhan_vien_ids, HO_SO_GIA):
        conn.execute(
            "UPDATE nhan_vien SET so_cccd=?, dia_chi=?, ngan_hang=?, so_tai_khoan=? WHERE id=?",
            (cccd, dia_chi, ngan_hang, so_tk, nv_id),
        )


def tao_ca_mau(conn) -> list[int]:
    ids = []
    for ten, bat_dau, ket_thuc, pha_che, phuc_vu, thu_ngan in CA_MAU_GIA:
        cur = conn.execute(
            "INSERT INTO ca_mau (ten, gio_bat_dau, gio_ket_thuc, can_pha_che, can_phuc_vu, can_thu_ngan) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (ten, bat_dau, ket_thuc, pha_che, phuc_vu, thu_ngan),
        )
        ids.append(cur.lastrowid)
    return ids


def _xep_trong_ngay(so_thu_tu_ngay: int, nv: dict) -> list[tuple]:
    """Lịch xoay vòng một ngày, trả về [(thứ tự ca 0/1/2, nhan_vien_id)].

    - Pha chế: Lan và Huy luân phiên Sáng/Chiều; ca Tối không có pha chế (cố ý thiếu).
    - Phục vụ: Minh, Trang, Yến xoay vòng qua 3 ca.
    - Thu ngân: chỉ có Nam, làm ca Sáng; Chiều và Tối thiếu thu ngân (cố ý).
    """
    d = so_thu_tu_ngay
    pha_che = [nv["Lan"], nv["Huy"]]
    phuc_vu = [nv["Minh"], nv["Trang"], nv["Yến"]]
    return [
        (0, pha_che[d % 2]), (1, pha_che[(d + 1) % 2]),
        (0, phuc_vu[d % 3]), (1, phuc_vu[(d + 1) % 3]), (2, phuc_vu[(d + 2) % 3]),
        (0, nv["Nam"]),
    ]


def tao_lich_va_cham_cong(conn, nhan_vien_ids: list[int], ca_mau_ids: list[int]) -> None:
    """Tạo lịch ca từ 30 ngày trước tới hết tuần này, rồi sinh chấm công cho các ngày đã qua."""
    random.seed(42)  # cố định để chạy lại ra cùng một bộ dữ liệu
    nv = {ten: nv_id for (ten, *_), nv_id in zip(NHAN_VIEN_GIA, nhan_vien_ids)}
    ca_mau = [dict(conn.execute("SELECT * FROM ca_mau WHERE id = ?", (i,)).fetchone()) for i in ca_mau_ids]

    hom_nay = datetime.now(VN_TZ).date()
    ngay_dau = hom_nay - timedelta(days=SO_NGAY_CA_LAM)
    chu_nhat_tuan_nay = hom_nay + timedelta(days=6 - hom_nay.weekday())

    so_ca_da_tao = 0
    ngay = ngay_dau
    while ngay <= chu_nhat_tuan_nay:
        xep = _xep_trong_ngay((ngay - ngay_dau).days, nv)
        # Thứ Hai tuần này: Minh làm thêm ca Chiều (12 giờ/ngày) để thử lỗi "quá giờ"
        if ngay == hom_nay - timedelta(days=hom_nay.weekday()):
            xep = [(c, n) for c, n in xep if n != nv["Minh"]] + [(0, nv["Minh"]), (1, nv["Minh"])]

        for thu_tu_ca, nhan_vien_id in xep:
            ca = ca_mau[thu_tu_ca]
            conn.execute(
                "INSERT INTO lich_ca (ngay, ca_mau_id, nhan_vien_id) VALUES (?, ?, ?)",
                (ngay.isoformat(), ca["id"], nhan_vien_id),
            )
            bat_dau = datetime.fromisoformat(f"{ngay}T{ca['gio_bat_dau']}:00").replace(tzinfo=VN_TZ)
            ket_thuc = datetime.fromisoformat(f"{ngay}T{ca['gio_ket_thuc']}:00").replace(tzinfo=VN_TZ)
            if ket_thuc > datetime.now(VN_TZ):
                continue  # ca chưa kết thúc thì chưa có chấm công

            # Sinh chấm công từ lịch, có lệch thật như ngoài đời
            r = random.random()
            if r < 0.06:
                continue  # vắng mặt
            if r < 0.14:
                gio_vao = bat_dau + timedelta(minutes=random.randint(11, 25))  # đi trễ
            else:
                gio_vao = bat_dau + timedelta(minutes=random.randint(-10, 8))
            if 0.14 <= r < 0.20:
                gio_ra = ket_thuc - timedelta(minutes=random.randint(15, 40))  # về sớm
            else:
                gio_ra = ket_thuc + timedelta(minutes=random.randint(-5, 15))

            thieu_ra_ca = so_ca_da_tao in CA_THIEU_RA_CA
            conn.execute(
                "INSERT INTO ca_lam (nhan_vien_id, gio_vao, gio_ra, nguon, trang_thai) "
                "VALUES (?, ?, ?, 'pin', 'hop_le')",
                (nhan_vien_id, gio_vao.isoformat(), None if thieu_ra_ca else gio_ra.isoformat()),
            )
            so_ca_da_tao += 1
        ngay += timedelta(days=1)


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

    so_ca_mau = conn.execute("SELECT COUNT(*) FROM ca_mau").fetchone()[0]
    assert so_ca_mau == len(CA_MAU_GIA), f"Phải có {len(CA_MAU_GIA)} ca mẫu, hiện có {so_ca_mau}"
    so_lich = conn.execute("SELECT COUNT(*) FROM lich_ca").fetchone()[0]
    assert so_lich > 0, "Phải có lịch ca"

    # Dữ liệu giả phải đủ để thử cả 5 mục kiểm tra lịch
    hom_nay = datetime.now(VN_TZ).date()
    tuan_nay = kiem_tra_tuan(conn, hom_nay - timedelta(days=hom_nay.weekday()))
    assert tuan_nay["lech_gio"], "Tuần này phải có lỗi lệch giờ (Việt 0 giờ)"
    assert tuan_nay["qua_gio"], "Tuần này phải có lỗi quá giờ (Minh 12 giờ thứ Hai)"
    assert tuan_nay["thieu_vi_tri"], "Tuần này phải có ca thiếu vị trí"
    assert tuan_nay["luong_uoc_tinh"]["tong"] > 0, "Phải có tổng lương ước tính"
    cac_tuan_truoc = [
        kiem_tra_tuan(conn, hom_nay - timedelta(days=hom_nay.weekday() + 7 * k)) for k in range(1, 5)
    ]
    for loai in ("di_tre", "ve_som", "vang"):
        assert any(t[loai] for t in cac_tuan_truoc), f"4 tuần trước phải có ít nhất 1 trường hợp {loai}"

    print(f"Kiểm tra OK: {so_nhan_vien} nhân viên ({so_nv_chua_co_ca} chưa có ca làm), "
          f"{so_ca} ca làm, {so_ca_thieu_ra} ca thiếu Ra ca.")


def main() -> None:
    init_db()
    conn = get_connection()
    try:
        xoa_du_lieu_cu(conn)
        tao_tai_khoan_demo(conn)
        nhan_vien_ids = tao_nhan_vien_va_don_gia(conn)
        ca_mau_ids = tao_ca_mau(conn)
        tao_lich_va_cham_cong(conn, nhan_vien_ids, ca_mau_ids)
        tao_nhan_vien_chua_co_ca(conn)
        dien_ho_so(conn, nhan_vien_ids)
        conn.commit()
        kiem_tra(conn)
    finally:
        conn.close()


if __name__ == "__main__":
    main()
