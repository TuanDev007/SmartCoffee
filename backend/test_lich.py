r"""
Tự kiểm tra logic kiểm tra lịch (lich.py). Chạy: .venv\Scripts\python test_lich.py
Không đụng tới database: tự dựng dữ liệu nhỏ trong code.
"""

from datetime import datetime

from lich import VN_TZ, kiem_tra_lich, thoi_diem

TUAN = ["2026-11-23", "2026-11-24", "2026-11-25", "2026-11-26", "2026-11-27", "2026-11-28", "2026-11-29"]
NGUONG = {"lech_gio_tuan": 8, "gio_toi_da_ngay": 8, "phut_tre_cho_phep": 10}
SAU_TUAN = datetime(2026, 12, 1, tzinfo=VN_TZ)  # mọi ca trong tuần đã kết thúc

# Ca mẫu chỉ cần 1 phục vụ, để dễ tạo lịch "không lỗi"
CA = {
    1: {"ten": "Sáng", "gio_bat_dau": "06:00", "gio_ket_thuc": "12:00", "can_pha_che": 0, "can_phuc_vu": 1, "can_thu_ngan": 0},
    2: {"ten": "Chiều", "gio_bat_dau": "12:00", "gio_ket_thuc": "18:00", "can_pha_che": 0, "can_phuc_vu": 1, "can_thu_ngan": 0},
    3: {"ten": "Giữa", "gio_bat_dau": "10:00", "gio_ket_thuc": "14:00", "can_pha_che": 0, "can_phuc_vu": 0, "can_thu_ngan": 0},
}
NV = {
    1: {"ho_ten": "Minh", "vi_tri": "phuc_vu", "trang_thai": "dang_lam"},
    2: {"ho_ten": "Trang", "vi_tri": "phuc_vu", "trang_thai": "dang_lam"},
}
GIA = {1: [("2026-01-01", 20000)], 2: [("2026-01-01", 30000)]}


def lich_khong_loi():
    """Minh làm Sáng, Trang làm Chiều mỗi ngày: đủ người, cân giờ, không trùng."""
    lich, cham_cong = [], []
    for ngay in TUAN:
        for nv_id, ca_id in ((1, 1), (2, 2)):
            lich.append({"ngay": ngay, "ca_mau_id": ca_id, "nhan_vien_id": nv_id})
            ca = CA[ca_id]
            cham_cong.append({"nhan_vien_id": nv_id,
                              "gio_vao": thoi_diem(ngay, ca["gio_bat_dau"]),
                              "gio_ra": thoi_diem(ngay, ca["gio_ket_thuc"])})
    return lich, cham_cong


def chay(lich, cham_cong, bay_gio=SAU_TUAN):
    return kiem_tra_lich(TUAN, CA, lich, NV, cham_cong, GIA, NGUONG, bay_gio)


def test_lich_dung_khong_bao_loi():
    kq = chay(*lich_khong_loi())
    for loai in ("lech_gio", "trung_gio", "qua_gio", "thieu_vi_tri", "di_tre", "ve_som", "vang"):
        assert kq[loai] == [], (loai, kq[loai])
    # 7 ngày × 6 giờ × (20.000 + 30.000)
    assert kq["luong_uoc_tinh"]["tong"] == 7 * 6 * 50000


def test_lech_gio_tinh_ca_nguoi_0_gio():
    lich = [{"ngay": n, "ca_mau_id": 1, "nhan_vien_id": 1} for n in TUAN[:2]]  # Minh 12 giờ, Trang 0 giờ
    kq = chay(lich, [])
    assert len(kq["lech_gio"]) == 1
    assert kq["lech_gio"][0]["it_nhat"] == "Trang" and kq["lech_gio"][0]["chenh"] == 12


def test_trung_gio_va_qua_gio():
    lich, cham_cong = lich_khong_loi()
    lich.append({"ngay": TUAN[0], "ca_mau_id": 3, "nhan_vien_id": 1})  # Minh: Sáng + Giữa (chồng 10h–12h), 10 giờ
    kq = chay(lich, cham_cong)
    assert kq["trung_gio"] == [{"ten": "Minh", "ngay": TUAN[0], "ca_1": "Sáng", "ca_2": "Giữa"}]
    assert kq["qua_gio"] == [{"ten": "Minh", "ngay": TUAN[0], "so_gio": 10.0}]


def test_sang_chieu_lien_nhau_khong_tinh_trung():
    # Sáng kết thúc 12:00, Chiều bắt đầu 12:00: liền nhau, không chồng
    lich = [{"ngay": TUAN[0], "ca_mau_id": 1, "nhan_vien_id": 1},
            {"ngay": TUAN[0], "ca_mau_id": 2, "nhan_vien_id": 1}]
    kq = chay(lich, [])
    assert kq["trung_gio"] == []
    assert kq["qua_gio"][0]["so_gio"] == 12.0


def test_thieu_vi_tri():
    lich, cham_cong = lich_khong_loi()
    lich = [m for m in lich if not (m["ngay"] == TUAN[2] and m["ca_mau_id"] == 2)]  # bỏ ca Chiều thứ Tư
    kq = chay(lich, cham_cong)
    assert kq["thieu_vi_tri"] == [{"ngay": TUAN[2], "ca": "Chiều", "vi_tri": "Phục vụ", "can": 1, "co": 0}]


def test_di_tre_ve_som_vang():
    lich, cham_cong = lich_khong_loi()
    # Thứ Hai: Minh vào trễ 11 phút (quá 10) -> trễ; Trang ra sớm 10 phút (đúng ngưỡng) -> không báo
    cham_cong[0]["gio_vao"] = thoi_diem(TUAN[0], "06:11")
    cham_cong[1]["gio_ra"] = thoi_diem(TUAN[0], "17:50")
    # Thứ Ba: Trang về sớm 30 phút
    cham_cong[3]["gio_ra"] = thoi_diem(TUAN[1], "17:30")
    # Thứ Tư: Minh vắng
    del cham_cong[4]
    kq = chay(lich, cham_cong)
    assert kq["di_tre"] == [{"ten": "Minh", "ngay": TUAN[0], "ca": "Sáng", "so_phut": 11}]
    assert kq["ve_som"] == [{"ten": "Trang", "ngay": TUAN[1], "ca": "Chiều", "so_phut": 30}]
    assert kq["vang"] == [{"ten": "Minh", "ngay": TUAN[2], "ca": "Sáng"}]


def test_ca_chua_ket_thuc_khong_tinh_vang():
    lich, _ = lich_khong_loi()
    kq = chay(lich, [], bay_gio=thoi_diem(TUAN[0], "13:00"))  # mới qua ca Sáng thứ Hai
    assert kq["vang"] == [{"ten": "Minh", "ngay": TUAN[0], "ca": "Sáng"}]


def test_thieu_ra_ca_khong_tinh_ve_som():
    lich, cham_cong = lich_khong_loi()
    cham_cong[0]["gio_ra"] = None
    kq = chay(lich, cham_cong)
    assert kq["ve_som"] == [] and kq["vang"] == []


def test_luong_theo_don_gia_tung_ngay():
    # Minh đổi giá từ thứ Năm: 3 ngày đầu 20.000, 4 ngày sau 25.000
    gia = {1: [("2026-01-01", 20000), ("2026-11-26", 25000)]}
    lich = [{"ngay": n, "ca_mau_id": 1, "nhan_vien_id": 1} for n in TUAN]
    kq = kiem_tra_lich(TUAN, CA, lich, NV, [], gia, NGUONG, SAU_TUAN)
    assert kq["luong_uoc_tinh"]["tong"] == 3 * 6 * 20000 + 4 * 6 * 25000


if __name__ == "__main__":
    cac_test = [f for ten, f in list(globals().items()) if ten.startswith("test_")]
    for f in cac_test:
        f()
    print(f"OK: {len(cac_test)} bài kiểm tra lịch đều đạt")
