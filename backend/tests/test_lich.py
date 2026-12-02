r"""
Tự kiểm tra logic kiểm tra lịch (lich.py). Chạy (trong thư mục backend): .venv\Scripts\python -m pytest tests\test_lich.py  (hoặc: .venv\Scripts\python -m tests.test_lich)
Không đụng tới database: tự dựng dữ liệu nhỏ trong code.
"""

import sqlite3
from datetime import datetime

from core.db import SCHEMA
from models.lich import VN_TZ, cac_ca_khop, chia_theo_ngay, phut_cho_xac_nhan_ra, dem_di_tre, gio_cong_khoang, khoang_ca, kiem_tra_lich, so_gio_ca, thoi_diem, tinh_gio_cong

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
    assert kq["trung_gio"] == [{"ten": "Minh", "ngay": TUAN[0], "ca_1": "Sáng",
                                  "ngay_2": TUAN[0], "ca_2": "Giữa"}]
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


def test_dem_di_tre_khop_kiem_tra_lich():
    lich, cham_cong = lich_khong_loi()
    cham_cong[0]["gio_vao"] = thoi_diem(TUAN[0], "06:11")  # Minh trễ thứ Hai
    cham_cong[4]["gio_vao"] = thoi_diem(TUAN[2], "06:30")  # Minh trễ thứ Tư
    cham_cong[1]["gio_vao"] = thoi_diem(TUAN[0], "12:05")  # Trang 5 phút, chưa quá ngưỡng
    assert dem_di_tre(CA, lich, cham_cong, 10, SAU_TUAN, TUAN[0], TUAN[-1]) == {1: 2}
    assert len(chay(lich, cham_cong)["di_tre"]) == 2


def test_hai_ca_mot_ngay_lan_vao_chua_ra_chi_thuoc_mot_ca():
    """F-01: Minh có ca Sáng và Chiều cùng ngày, Vào Sáng quên Ra, Chiều không bấm gì.
    Lần chấm công chỉ thuộc ca Sáng -> Sáng thiếu Ra, Chiều vắng / thiếu Vào; không cộng giờ nào."""
    lich = [{"ngay": TUAN[0], "ca_mau_id": 1, "nhan_vien_id": 1}, {"ngay": TUAN[0], "ca_mau_id": 2, "nhan_vien_id": 1}]
    cham_cong = [{"nhan_vien_id": 1, "gio_vao": thoi_diem(TUAN[0], "06:00"), "gio_ra": None}]
    assert chay(lich, cham_cong)["vang"] == [{"ten": "Minh", "ngay": TUAN[0], "ca": "Chiều"}]
    kq = tinh_gio_cong(CA, lich, cham_cong, [1], SAU_TUAN, TUAN[0], TUAN[-1])[1]
    assert (kq["thieu_ra_ca"], kq["thieu_vao_ca"], kq["gio_da_lam"]) == (1, 1, 0)
    # Đủ Vào/Ra cả hai ca thì không ca nào vắng, không đi trễ
    cham_cong = [{"nhan_vien_id": 1, "gio_vao": thoi_diem(TUAN[0], "06:00"), "gio_ra": thoi_diem(TUAN[0], "11:55")},
                 {"nhan_vien_id": 1, "gio_vao": thoi_diem(TUAN[0], "12:00"), "gio_ra": thoi_diem(TUAN[0], "18:00")}]
    kq = chay(lich, cham_cong)
    assert kq["vang"] == [] and kq["di_tre"] == []
    assert tinh_gio_cong(CA, lich, cham_cong, [1], SAU_TUAN, TUAN[0], TUAN[-1])[1]["thieu_vao_ca"] == 0


def test_mot_luot_hai_ca_lien_nhau_khong_vang_khong_cho_xac_nhan():
    """TH1: Sáng 06–12 + Chiều 12–18, chấm 06:00–18:00: cả 2 ca có công, không vắng, 12 giờ, không phút chờ."""
    lich = [{"ngay": TUAN[0], "ca_mau_id": 1, "nhan_vien_id": 1}, {"ngay": TUAN[0], "ca_mau_id": 2, "nhan_vien_id": 1}]
    c = {"nhan_vien_id": 1, "gio_vao": thoi_diem(TUAN[0], "06:00"), "gio_ra": thoi_diem(TUAN[0], "18:00")}
    assert [m["ca_mau_id"] for m, _, _ in cac_ca_khop(c, lich, CA)] == [1, 2]
    assert phut_cho_xac_nhan_ra(c, lich, CA) == 0
    kq = chay(lich, [c])
    assert kq["vang"] == [] and kq["di_tre"] == [] and kq["ve_som"] == []
    gio = tinh_gio_cong(CA, lich, [c], [1], SAU_TUAN, TUAN[0], TUAN[-1])[1]
    assert (gio["gio_da_lam"], gio["thieu_vao_ca"], gio["thieu_ra_ca"]) == (12, 0, 0)
    c["gio_ra"] = thoi_diem(TUAN[0], "18:15")  # TH3: vượt 15 phút -> chờ xác nhận, chưa tính
    assert phut_cho_xac_nhan_ra(c, lich, CA) == 15
    assert tinh_gio_cong(CA, lich, [c], [1], SAU_TUAN, TUAN[0], TUAN[-1])[1]["gio_da_lam"] == 12


def test_mot_luot_phu_khoang_nghi_can_xac_nhan():
    """TH2: Sáng 06–12 + Tối 18–22, chấm 06:00–22:00. Chưa xác nhận: chỉ ca Sáng, ca Tối vắng / thiếu Vào,
    600 phút (12:00–22:00) chờ xác nhận. Đã xác nhận: nhận cả 2 ca, chỉ tính giờ trong ca (10 giờ)."""
    ca_mau = {**CA, 4: {"ten": "Tối", "gio_bat_dau": "18:00", "gio_ket_thuc": "22:00", "can_pha_che": 0,
                        "can_phuc_vu": 0, "can_thu_ngan": 0}}
    lich = [{"ngay": TUAN[0], "ca_mau_id": 1, "nhan_vien_id": 1}, {"ngay": TUAN[0], "ca_mau_id": 4, "nhan_vien_id": 1}]
    c = {"nhan_vien_id": 1, "gio_vao": thoi_diem(TUAN[0], "06:00"), "gio_ra": thoi_diem(TUAN[0], "22:00")}
    assert [m["ca_mau_id"] for m, _, _ in cac_ca_khop(c, lich, ca_mau)] == [1]
    assert phut_cho_xac_nhan_ra(c, lich, ca_mau) == 600
    kq = kiem_tra_lich(TUAN, ca_mau, lich, NV, [c], GIA, NGUONG, SAU_TUAN)
    assert kq["vang"] == [{"ten": "Minh", "ngay": TUAN[0], "ca": "Tối"}]
    gio = tinh_gio_cong(ca_mau, lich, [c], [1], SAU_TUAN, TUAN[0], TUAN[-1])[1]
    assert (gio["gio_da_lam"], gio["thieu_vao_ca"]) == (6, 1)
    c["ra_da_xac_nhan"] = True
    assert [m["ca_mau_id"] for m, _, _ in cac_ca_khop(c, lich, ca_mau)] == [1, 4]
    assert kiem_tra_lich(TUAN, ca_mau, lich, NV, [c], GIA, NGUONG, SAU_TUAN)["vang"] == []
    gio = tinh_gio_cong(ca_mau, lich, [c], [1], SAU_TUAN, TUAN[0], TUAN[-1])[1]
    assert (gio["gio_da_lam"], gio["thieu_vao_ca"]) == (10, 0)


def test_ra_trong_khoang_nghi_06_14_ca_sau_van_vang():
    """Ca 06–12 + 18–22, chấm 06:00–14:00: 120 phút chờ xác nhận; trước và sau xác nhận ca Tối vẫn vắng / thiếu Vào."""
    ca_mau = {**CA, 4: {"ten": "Tối", "gio_bat_dau": "18:00", "gio_ket_thuc": "22:00", "can_pha_che": 0,
                        "can_phuc_vu": 0, "can_thu_ngan": 0}}
    lich = [{"ngay": TUAN[0], "ca_mau_id": 1, "nhan_vien_id": 1}, {"ngay": TUAN[0], "ca_mau_id": 4, "nhan_vien_id": 1}]
    c = {"nhan_vien_id": 1, "gio_vao": thoi_diem(TUAN[0], "06:00"), "gio_ra": thoi_diem(TUAN[0], "14:00")}
    assert phut_cho_xac_nhan_ra(c, lich, ca_mau) == 120
    for da_xac_nhan, gio in ((False, 6), (True, 8)):
        c["ra_da_xac_nhan"] = da_xac_nhan
        assert [m["ca_mau_id"] for m, _, _ in cac_ca_khop(c, lich, ca_mau)] == [1]
        assert kiem_tra_lich(TUAN, ca_mau, lich, NV, [c], GIA, NGUONG, SAU_TUAN)["vang"] == [
            {"ten": "Minh", "ngay": TUAN[0], "ca": "Tối"}]
        kq = tinh_gio_cong(ca_mau, lich, [c], [1], SAU_TUAN, TUAN[0], TUAN[-1])[1]
        assert (kq["gio_da_lam"], kq["thieu_vao_ca"]) == (gio, 1)


def test_ra_giua_ca_lien_sau_06_15_khop_hai_ca_ve_som_khong_cho_xac_nhan():
    """Ca 06–12 + 12–18 liền nhau, chấm 06:00–15:00: khớp 2 ca, 9 giờ, ca Chiều ghi về sớm, không cần xác nhận."""
    lich = [{"ngay": TUAN[0], "ca_mau_id": 1, "nhan_vien_id": 1}, {"ngay": TUAN[0], "ca_mau_id": 2, "nhan_vien_id": 1}]
    c = {"nhan_vien_id": 1, "gio_vao": thoi_diem(TUAN[0], "06:00"), "gio_ra": thoi_diem(TUAN[0], "15:00")}
    assert [m["ca_mau_id"] for m, _, _ in cac_ca_khop(c, lich, CA)] == [1, 2]
    assert phut_cho_xac_nhan_ra(c, lich, CA) == 0
    kq = chay(lich, [c])
    assert kq["vang"] == [] and kq["ve_som"] == [{"ten": "Minh", "ngay": TUAN[0], "ca": "Chiều", "so_phut": 180}]
    assert tinh_gio_cong(CA, lich, [c], [1], SAU_TUAN, TUAN[0], TUAN[-1])[1]["gio_da_lam"] == 9


def gio_mien(lich, c, ca_mau=CA):
    return tinh_gio_cong(ca_mau, lich, [c], [1], SAU_TUAN, TUAN[0], TUAN[-1])[1]["gio_da_lam"]


def test_nguong_mien_ra_tre_trong_nguong_tu_tinh():
    """Ngưỡng 18 phút, ca Sáng 06–12, Ra 12:12: tự tính 12 phút, không cần xác nhận. Ngưỡng 0: như cũ, chờ 12 phút."""
    lich = [{"ngay": TUAN[0], "ca_mau_id": 1, "nhan_vien_id": 1}]
    c = {"nhan_vien_id": 1, "gio_vao": thoi_diem(TUAN[0], "06:00"), "gio_ra": thoi_diem(TUAN[0], "12:12"),
         "phut_mien_ra": 18}
    assert phut_cho_xac_nhan_ra(c, lich, CA) == 0
    assert gio_mien(lich, c) == 6.2
    c["phut_mien_ra"] = 0
    assert phut_cho_xac_nhan_ra(c, lich, CA) == 12
    assert gio_mien(lich, c) == 6


def test_nguong_mien_ra_tre_vuot_nguong_chi_phan_vuot_cho():
    """Ngưỡng 18 phút, Ra 12:42 (trễ 42 phút): trước xác nhận tính 18 phút, chờ 24 phút; sau xác nhận tính đủ 42 phút."""
    lich = [{"ngay": TUAN[0], "ca_mau_id": 1, "nhan_vien_id": 1}]
    c = {"nhan_vien_id": 1, "gio_vao": thoi_diem(TUAN[0], "06:00"), "gio_ra": thoi_diem(TUAN[0], "12:42"),
         "phut_mien_ra": 18}
    assert phut_cho_xac_nhan_ra(c, lich, CA) == 24
    assert gio_mien(lich, c) == 6.3
    c["ra_da_xac_nhan"] = True
    assert gio_mien(lich, c) == 6.7


def test_nguong_mien_ra_trong_khoang_nghi():
    """Ca 06–12 + 18–22, ngưỡng 18 phút. Ra 12:12: miễn hết. Ra 14:00: tính 18 phút, chờ 102 phút, ca Tối vẫn vắng;
    xác nhận xong tính đủ 8 giờ."""
    ca_mau = {**CA, 4: {"ten": "Tối", "gio_bat_dau": "18:00", "gio_ket_thuc": "22:00", "can_pha_che": 0,
                        "can_phuc_vu": 0, "can_thu_ngan": 0}}
    lich = [{"ngay": TUAN[0], "ca_mau_id": 1, "nhan_vien_id": 1}, {"ngay": TUAN[0], "ca_mau_id": 4, "nhan_vien_id": 1}]
    c = {"nhan_vien_id": 1, "gio_vao": thoi_diem(TUAN[0], "06:00"), "gio_ra": thoi_diem(TUAN[0], "12:12"),
         "phut_mien_ra": 18}
    assert (phut_cho_xac_nhan_ra(c, lich, ca_mau), gio_mien(lich, c, ca_mau)) == (0, 6.2)
    c["gio_ra"] = thoi_diem(TUAN[0], "14:00")
    assert (phut_cho_xac_nhan_ra(c, lich, ca_mau), gio_mien(lich, c, ca_mau)) == (102, 6.3)
    assert kiem_tra_lich(TUAN, ca_mau, lich, NV, [c], GIA, NGUONG, SAU_TUAN)["vang"] == [
        {"ten": "Minh", "ngay": TUAN[0], "ca": "Tối"}]
    c["ra_da_xac_nhan"] = True
    assert gio_mien(lich, c, ca_mau) == 8


def test_nguong_mien_khong_ap_dung_khi_ra_qua_gio_bat_dau_ca_sau():
    """Ra đã qua giờ bắt đầu ca sau khoảng nghỉ thì không miễn phút nào, khoảng nghỉ không tự tính:
    ca 06–12 + 18–22 chấm 06–22, ngưỡng 15: chờ 600 phút, chỉ tính 6 giờ. Khoảng nghỉ ngắn (ca sau 12:10)
    Ra 12:12 vẫn phải xác nhận dù 12 phút < ngưỡng."""
    ca_mau = {**CA, 4: {"ten": "Tối", "gio_bat_dau": "18:00", "gio_ket_thuc": "22:00", "can_pha_che": 0,
                        "can_phuc_vu": 0, "can_thu_ngan": 0},
              5: {"ten": "Trưa", "gio_bat_dau": "12:10", "gio_ket_thuc": "18:00", "can_pha_che": 0,
                  "can_phuc_vu": 0, "can_thu_ngan": 0}}
    lich = [{"ngay": TUAN[0], "ca_mau_id": 1, "nhan_vien_id": 1}, {"ngay": TUAN[0], "ca_mau_id": 4, "nhan_vien_id": 1}]
    c = {"nhan_vien_id": 1, "gio_vao": thoi_diem(TUAN[0], "06:00"), "gio_ra": thoi_diem(TUAN[0], "22:00"),
         "phut_mien_ra": 15}
    assert (phut_cho_xac_nhan_ra(c, lich, ca_mau), gio_mien(lich, c, ca_mau)) == (600, 6)
    lich = [{"ngay": TUAN[0], "ca_mau_id": 1, "nhan_vien_id": 1}, {"ngay": TUAN[0], "ca_mau_id": 5, "nhan_vien_id": 1}]
    c["gio_ra"] = thoi_diem(TUAN[0], "12:12")
    assert (phut_cho_xac_nhan_ra(c, lich, ca_mau), gio_mien(lich, c, ca_mau)) == (12, 6)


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


def test_gio_cong_thieu_ra_va_thieu_vao():
    lich, cham_cong = lich_khong_loi()
    cham_cong[0]["gio_ra"] = None  # Minh thứ Hai quên Ra ca -> không cộng 6 giờ, đếm 1 thiếu Ra ca
    del cham_cong[2]  # Minh thứ Ba không bấm PIN -> thiếu Vào ca
    kq = tinh_gio_cong(CA, lich, cham_cong, [1, 2], SAU_TUAN, TUAN[0], TUAN[-1])
    assert kq[1] == {"gio_da_lam": 5 * 6.0, "thieu_ra_ca": 1, "thieu_vao_ca": 1, "ngoai_lich": 0,
                     "gio_theo_lich": 42.0}
    assert kq[2] == {"gio_da_lam": 42.0, "thieu_ra_ca": 0, "thieu_vao_ca": 0, "ngoai_lich": 0,
                     "gio_theo_lich": 42.0}
    # Thiếu Vào ca phải khớp với mục "vắng" của Kiểm tra lịch
    assert len(chay(lich, cham_cong)["vang"]) == kq[1]["thieu_vao_ca"] + kq[2]["thieu_vao_ca"]


def test_gio_cong_tinh_theo_phut_le():
    cham_cong = [{"nhan_vien_id": 1, "gio_vao": thoi_diem(TUAN[0], "06:05"),
                  "gio_ra": thoi_diem(TUAN[0], "11:50")}]
    lich = [{"ngay": TUAN[0], "ca_mau_id": 1, "nhan_vien_id": 1}]
    assert tinh_gio_cong(CA, lich, cham_cong, [1], SAU_TUAN, TUAN[0], TUAN[-1])[1]["gio_da_lam"] == 5.8  # 5 giờ 45 phút


def test_gio_cong_cat_den_som_va_ngoai_lich():
    lich = [{"ngay": TUAN[0], "ca_mau_id": 1, "nhan_vien_id": 1}]
    cham_cong = [{"nhan_vien_id": 1, "gio_vao": thoi_diem(TUAN[0], "05:50"),  # sớm 10 phút: không tính
                  "gio_ra": thoi_diem(TUAN[0], "12:15")},  # ra trễ 15 phút: chưa xác nhận thì chưa tính
                 {"nhan_vien_id": 1, "gio_vao": thoi_diem(TUAN[1], "06:00"),  # thứ Ba không có lịch
                  "gio_ra": thoi_diem(TUAN[1], "12:00")}]
    kq = tinh_gio_cong(CA, lich, cham_cong, [1], SAU_TUAN, TUAN[0], TUAN[-1])[1]
    assert kq["gio_da_lam"] == 6.0 and kq["ngoai_lich"] == 1
    cham_cong[0]["ra_da_xac_nhan"] = True  # chủ quán đã xác nhận giờ Ra 12:15
    assert tinh_gio_cong(CA, lich, cham_cong, [1], SAU_TUAN, TUAN[0], TUAN[-1])[1]["gio_da_lam"] == 6.2  # 6 giờ 15 phút


def test_gio_cong_bo_ca_da_huy_khi_doc_db():
    # Dùng DB tạm trong RAM với đúng cấu trúc thật, kiểm tra câu SQL lọc ca đã hủy
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    conn.execute("INSERT INTO nhan_vien (id, ho_ten, sdt, vi_tri, pin_hash, trang_thai, ngay_vao) "
                 "VALUES (1, 'Minh', '', 'phuc_vu', 'x', 'dang_lam', '2026-01-01')")
    conn.execute("INSERT INTO ca_mau (id, ten, gio_bat_dau, gio_ket_thuc) VALUES (1, 'Sáng', '06:00', '12:00'), "
                 "(2, 'Chiều', '12:00', '18:00')")
    conn.execute("INSERT INTO lich_ca (ngay, ca_mau_id, nhan_vien_id) VALUES (?, 1, 1), (?, 2, 1)", (TUAN[0], TUAN[0]))
    for gio_vao, gio_ra, trang_thai in (("06:00", "12:00", "hop_le"), ("13:00", "17:00", "da_huy")):
        conn.execute(
            "INSERT INTO ca_lam (nhan_vien_id, gio_vao, gio_ra, nguon, trang_thai) VALUES (1, ?, ?, 'pin', ?)",
            (thoi_diem(TUAN[0], gio_vao).isoformat(), thoi_diem(TUAN[0], gio_ra).isoformat(), trang_thai),
        )
    kq = gio_cong_khoang(conn, TUAN[0], TUAN[-1])
    assert kq[1]["gio_da_lam"] == 6.0


# ---------- Ca qua đêm ----------
# Khuya 22:00 -> 06:00 sáng hôm sau; Sớm 04:00 -> 08:00 (để thử chồng giờ với Khuya). Không cần người.
CA_DEM = {**CA,
          4: {"ten": "Khuya", "gio_bat_dau": "22:00", "gio_ket_thuc": "06:00", "can_pha_che": 0, "can_phuc_vu": 0, "can_thu_ngan": 0},
          5: {"ten": "Sớm", "gio_bat_dau": "04:00", "gio_ket_thuc": "08:00", "can_pha_che": 0, "can_phuc_vu": 0, "can_thu_ngan": 0}}


def chay_dem(lich, cham_cong, gia=GIA, bay_gio=SAU_TUAN):
    return kiem_tra_lich(TUAN, CA_DEM, lich, NV, cham_cong, gia, NGUONG, bay_gio)


def test_ca_dem_8_gio_chia_2_ngay():
    assert so_gio_ca(CA_DEM[4]) == 8
    bat_dau, ket_thuc = khoang_ca(TUAN[0], CA_DEM[4])
    assert chia_theo_ngay(bat_dau, ket_thuc) == {TUAN[0]: 2, TUAN[1]: 6}


def test_ca_dem_cuoi_thang_chia_sang_thang_sau():
    # Khuya 30/11 -> 2 giờ thuộc tháng 11, 6 giờ thuộc tháng 12 (cả lịch lẫn chấm công)
    lich = [{"ngay": "2026-11-30", "ca_mau_id": 4, "nhan_vien_id": 1}]
    cham_cong = [{"nhan_vien_id": 1, "gio_vao": thoi_diem("2026-11-30", "22:00"),
                  "gio_ra": thoi_diem("2026-12-01", "06:00")}]
    xong = thoi_diem("2026-12-02", "00:00")
    thang_11 = tinh_gio_cong(CA_DEM, lich, cham_cong, [1], xong, "2026-11-01", "2026-11-30")[1]
    thang_12 = tinh_gio_cong(CA_DEM, lich, cham_cong, [1], xong, "2026-12-01", "2026-12-31")[1]
    assert (thang_11["gio_theo_lich"], thang_11["gio_da_lam"]) == (2.0, 2.0)
    assert (thang_12["gio_theo_lich"], thang_12["gio_da_lam"]) == (6.0, 6.0)
    # Ca thuộc ngày bắt đầu: thiếu Vào ca (nếu có) chỉ đếm ở tháng 11
    assert thang_11["thieu_vao_ca"] == 0 and thang_12["thieu_vao_ca"] == 0


def test_ca_dem_qua_gio_tinh_theo_tung_ngay():
    # Thứ Hai: Chiều 6 giờ + Khuya 2 giờ = 8 (không quá). Thứ Ba: 6 giờ Khuya + Sáng 6 giờ = 12 (quá)
    lich = [{"ngay": TUAN[0], "ca_mau_id": 2, "nhan_vien_id": 1},
            {"ngay": TUAN[0], "ca_mau_id": 4, "nhan_vien_id": 1},
            {"ngay": TUAN[1], "ca_mau_id": 1, "nhan_vien_id": 1}]
    kq = chay_dem(lich, [])
    assert kq["qua_gio"] == [{"ten": "Minh", "ngay": TUAN[1], "so_gio": 12.0}]
    assert kq["trung_gio"] == []  # Khuya hết 06:00, Sáng bắt đầu 06:00: liền nhau


def test_ca_dem_trung_gio_voi_ca_hom_sau():
    lich = [{"ngay": TUAN[0], "ca_mau_id": 4, "nhan_vien_id": 1},
            {"ngay": TUAN[1], "ca_mau_id": 5, "nhan_vien_id": 1}]  # Sớm 04:00 thứ Ba chồng Khuya
    kq = chay_dem(lich, [])
    assert kq["trung_gio"] == [{"ten": "Minh", "ngay": TUAN[0], "ca_1": "Khuya",
                                "ngay_2": TUAN[1], "ca_2": "Sớm"}]


def test_ca_dem_luong_doi_gia_hom_sau_va_bien_tuan():
    # Giá đổi từ thứ Ba: 2 giờ thứ Hai giá cũ, 6 giờ thứ Ba giá mới
    gia = {1: [("2026-01-01", 20000), (TUAN[1], 25000)]}
    kq = chay_dem([{"ngay": TUAN[0], "ca_mau_id": 4, "nhan_vien_id": 1}], [], gia=gia)
    assert kq["luong_uoc_tinh"]["tong"] == 2 * 20000 + 6 * 25000
    # Khuya Chủ nhật tuần trước: 6 giờ rơi vào thứ Hai tuần này. Khuya Chủ nhật tuần này: chỉ 2 giờ trong tuần
    lich = [{"ngay": "2026-11-22", "ca_mau_id": 4, "nhan_vien_id": 1},
            {"ngay": TUAN[-1], "ca_mau_id": 4, "nhan_vien_id": 1}]
    kq = chay_dem(lich, [])
    assert kq["luong_uoc_tinh"]["theo_nhan_vien"][0]["so_gio"] == 8.0
    assert kq["vang"] == [{"ten": "Minh", "ngay": TUAN[-1], "ca": "Khuya"}]  # ca tuần trước không xét


def test_ca_dem_di_tre_va_chua_ket_thuc():
    lich = [{"ngay": TUAN[0], "ca_mau_id": 4, "nhan_vien_id": 1}]
    cham_cong = [{"nhan_vien_id": 1, "gio_vao": thoi_diem(TUAN[0], "22:15"),
                  "gio_ra": thoi_diem(TUAN[1], "06:00")}]
    kq = chay_dem(lich, cham_cong)
    assert kq["di_tre"] == [{"ten": "Minh", "ngay": TUAN[0], "ca": "Khuya", "so_phut": 15}]
    assert kq["ve_som"] == [] and kq["vang"] == []
    # 23:00 thứ Hai ca chưa kết thúc thì chưa tính vắng
    assert chay_dem(lich, [], bay_gio=thoi_diem(TUAN[0], "23:00"))["vang"] == []


if __name__ == "__main__":
    cac_test = [f for ten, f in list(globals().items()) if ten.startswith("test_")]
    for f in cac_test:
        f()
    print(f"OK: {len(cac_test)} bài kiểm tra lịch đều đạt")
