r"""
Tự kiểm tra tính lương (luong.py). Chạy (trong thư mục backend): .venv\Scripts\python -m pytest tests\test_luong.py  (hoặc: .venv\Scripts\python -m tests.test_luong)
Không đụng tới database thật: dữ liệu nhỏ dựng trong code, phần đọc DB dùng DB tạm trong RAM.
"""

import sqlite3

from core.db import SCHEMA
from models.lich import thoi_diem
from models.luong import bang_luong_thang, doc_lai_excel, gio_dem_theo_ngay, tao_file_excel, tinh_bang_luong

TU, DEN = "2026-11-01", "2026-11-30"
NV = {
    1: {"ho_ten": "Lan", "so_cccd": "001200000001", "ngan_hang": "VCB", "so_tai_khoan": "0011"},
    2: {"ho_ten": "Minh", "so_cccd": "", "ngan_hang": "", "so_tai_khoan": ""},
}
GIA = {1: [("2026-01-01", 20000)], 2: [("2026-01-01", 30000)]}
SANG, CHIEU, KHUYA = 1, 2, 3
CA = {
    SANG: {"ten": "Sáng", "gio_bat_dau": "06:00", "gio_ket_thuc": "12:00"},
    CHIEU: {"ten": "Chiều", "gio_bat_dau": "12:00", "gio_ket_thuc": "18:00"},
    KHUYA: {"ten": "Khuya", "gio_bat_dau": "22:00", "gio_ket_thuc": "06:00"},
}


def xep(nv_id, ngay, ca_id):
    return {"ngay": ngay, "ca_mau_id": ca_id, "nhan_vien_id": nv_id}


def ca(nv_id, ngay_vao, gio_vao, ngay_ra, gio_ra):
    return {"nhan_vien_id": nv_id, "gio_vao": thoi_diem(ngay_vao, gio_vao),
            "gio_ra": thoi_diem(ngay_ra, gio_ra) if gio_ra else None}


def tinh(lich, cham_cong, gia=GIA, phu_cap=30, tre=None, tu=TU, den=DEN):
    bang = tinh_bang_luong(NV, CA, lich, cham_cong, gia, phu_cap, tre or {}, tu, den)
    return bang, {d["id"]: d for d in bang["nhan_vien"]}


def test_hai_nhan_vien_khop_tinh_tay():
    lich = [xep(1, "2026-11-02", SANG), xep(1, "2026-11-03", CHIEU), xep(2, "2026-11-02", CHIEU)]
    cham_cong = [
        ca(1, "2026-11-02", "06:00", "2026-11-02", "12:00"),  # Lan 6 giờ
        ca(1, "2026-11-03", "12:00", "2026-11-03", "17:30"),  # Lan 5,5 giờ (về sớm)
        ca(2, "2026-11-02", "12:00", "2026-11-02", "18:00"),  # Minh 6 giờ
    ]
    bang, d = tinh(lich, cham_cong, tre={1: 2})
    assert d[1]["gio_cong"] == 11.5 and d[1]["so_tien"] == 11.5 * 20000 and d[1]["so_ca"] == 2
    assert d[2]["so_tien"] == 6 * 30000
    assert d[1]["so_lan_tre"] == 2 and d[2]["so_lan_tre"] == 0
    assert bang["tong_tien"] == 230000 + 180000
    assert d[1]["ma_nv"] == "NV01" and d[1]["gio_dem"] == 0 and d[1]["phu_cap_dem"] == 0


def test_den_som_khong_tinh_ve_tre_chi_tinh_khi_xac_nhan():
    lich = [xep(1, "2026-11-02", SANG), xep(1, "2026-11-03", SANG)]
    cham_cong = [ca(1, "2026-11-02", "05:50", "2026-11-02", "12:30"),  # sớm 10 phút, ra trễ 30 phút
                 ca(1, "2026-11-03", "06:20", "2026-11-03", "12:00")]  # vào trễ 20 phút
    _, d = tinh(lich, cham_cong)
    # Giờ Ra 12:30 chưa xác nhận: 06:00-12:00 = 6 giờ; 06:20-12:00 = 5 giờ 40 phút
    assert d[1]["gio_cong"] == round(6 + 340 / 60, 2)
    cham_cong[0]["ra_da_xac_nhan"] = True  # đã xác nhận: 06:00-12:30 = 6,5 giờ
    _, d = tinh(lich, cham_cong)
    assert d[1]["gio_cong"] == round(6.5 + 340 / 60, 2)
    assert d[1]["gio_dem"] == 0  # 10 phút trước 6:00 bị cắt nên không có phụ cấp đêm


TOI = {"ten": "Tối", "gio_bat_dau": "18:00", "gio_ket_thuc": "22:00"}


def test_th1_hai_ca_lien_nhau_mot_luot_cham_tinh_ca_hai_khong_trung():
    """Ca 06–12 + 12–18, chấm 06:00–18:00: xác nhận cả 2 ca, 12 giờ, không tính trùng, không chờ xác nhận."""
    lich = [xep(1, "2026-11-02", SANG), xep(1, "2026-11-02", CHIEU)]
    _, d = tinh(lich, [ca(1, "2026-11-02", "06:00", "2026-11-02", "18:00")])
    assert (d[1]["so_ca"], d[1]["gio_cong"], d[1]["so_tien"], d[1]["thieu_ra_ca"]) == (2, 12, 12 * 20000, 0)


def test_th2_khoang_nghi_giua_ca_khong_tu_duyet():
    """Ca 06–12 + 18–22, chấm 06:00–22:00: chưa xác nhận thì chỉ ca 06–12 (6 giờ, 1 ca), 12–18 không tính.
    Đã xác nhận giờ Ra: nhận cả 2 ca nhưng chỉ giờ trong ca (6 + 4 = 10 giờ), khoảng nghỉ 12–18 vẫn không tính."""
    ca_mau = {**CA, 4: TOI}
    lich = [xep(1, "2026-11-02", SANG), xep(1, "2026-11-02", 4)]
    luot = ca(1, "2026-11-02", "06:00", "2026-11-02", "22:00")
    d = {x["id"]: x for x in tinh_bang_luong(NV, ca_mau, lich, [luot], GIA, 30, {}, TU, DEN)["nhan_vien"]}
    assert (d[1]["so_ca"], d[1]["gio_cong"]) == (1, 6)
    luot["ra_da_xac_nhan"] = True
    d = {x["id"]: x for x in tinh_bang_luong(NV, ca_mau, lich, [luot], GIA, 30, {}, TU, DEN)["nhan_vien"]}
    assert (d[1]["so_ca"], d[1]["gio_cong"], d[1]["so_tien"], d[1]["gio_dem"]) == (2, 10, 10 * 20000, 0)


def test_th3_ra_vuot_ca_cuoi_chua_xac_nhan_chua_tinh():
    """Ca 06–12 + 12–18, chấm 06:00–18:15: nhận 2 ca; 15 phút vượt chỉ tính sau khi xác nhận."""
    lich = [xep(1, "2026-11-02", SANG), xep(1, "2026-11-02", CHIEU)]
    luot = ca(1, "2026-11-02", "06:00", "2026-11-02", "18:15")
    _, d = tinh(lich, [luot])
    assert (d[1]["so_ca"], d[1]["gio_cong"], d[1]["so_tien"]) == (2, 12, 12 * 20000)
    luot["ra_da_xac_nhan"] = True
    _, d = tinh(lich, [luot])
    assert (d[1]["so_ca"], d[1]["gio_cong"], d[1]["so_tien"]) == (2, 12.25, 12.25 * 20000)


def test_ra_trong_khoang_nghi_06_14_cho_xac_nhan_lam_them():
    """Ca 06–12 + 18–22, chấm 06:00–14:00. Trước xác nhận: 6 giờ, 1 ca (12–14 chờ).
    Xác nhận 12–14 là làm thêm: 8 giờ, vẫn 1 ca (ca 18–22 chưa được tính vì giờ Ra trước 18:00)."""
    ca_mau = {**CA, 4: TOI}
    lich = [xep(1, "2026-11-02", SANG), xep(1, "2026-11-02", 4)]
    luot = ca(1, "2026-11-02", "06:00", "2026-11-02", "14:00")
    d = {x["id"]: x for x in tinh_bang_luong(NV, ca_mau, lich, [luot], GIA, 30, {}, TU, DEN)["nhan_vien"]}
    assert (d[1]["so_ca"], d[1]["gio_cong"], d[1]["so_tien"]) == (1, 6, 6 * 20000)
    luot["ra_da_xac_nhan"] = True
    d = {x["id"]: x for x in tinh_bang_luong(NV, ca_mau, lich, [luot], GIA, 30, {}, TU, DEN)["nhan_vien"]}
    assert (d[1]["so_ca"], d[1]["gio_cong"], d[1]["so_tien"]) == (1, 8, 8 * 20000)


def test_ra_giua_ca_lien_sau_van_khop_hai_ca_ve_som():
    """Ca 06–12 + 12–18, chấm 06:00–15:00: khớp cả 2 ca (ca sau về sớm), 9 giờ, không chờ xác nhận."""
    lich = [xep(1, "2026-11-02", SANG), xep(1, "2026-11-02", CHIEU)]
    _, d = tinh(lich, [ca(1, "2026-11-02", "06:00", "2026-11-02", "15:00")])
    assert (d[1]["so_ca"], d[1]["gio_cong"]) == (2, 9)


def test_ca_khuya_ra_tre_cho_xac_nhan_phu_cap_dem_tinh_phan_duoc_duyet():
    """Ca qua đêm 22–06, ra 06:30: chưa xác nhận chỉ tính 8 giờ đêm; xác nhận thì thêm 30 phút (ngoài khung đêm)."""
    lich = [xep(1, "2026-11-02", KHUYA)]
    luot = ca(1, "2026-11-02", "22:00", "2026-11-03", "06:30")
    _, d = tinh(lich, [luot])
    assert (d[1]["gio_cong"], d[1]["gio_dem"]) == (8, 8)
    luot["ra_da_xac_nhan"] = True
    _, d = tinh(lich, [luot])
    assert (d[1]["gio_cong"], d[1]["gio_dem"]) == (8.5, 8)


def test_cham_cong_ngoai_lich_khong_tinh():
    lich = [xep(1, "2026-11-02", SANG)]
    cham_cong = [ca(1, "2026-11-02", "06:00", "2026-11-02", "12:00"),
                 ca(1, "2026-11-04", "06:00", "2026-11-04", "12:00")]  # ngày 4 không có lịch
    _, d = tinh(lich, cham_cong)
    assert d[1]["gio_cong"] == 6 and d[1]["so_ca"] == 1 and d[1]["ngoai_lich"] == 1
    # Chỉ có chấm công ngoài lịch: vẫn có dòng để chủ quán thấy, nhưng 0 đồng
    _, d = tinh([], cham_cong[:1])
    assert d[1]["so_tien"] == 0 and d[1]["ngoai_lich"] == 1


def test_thieu_ra_ca_khong_tinh_tien():
    lich = [xep(1, "2026-11-02", SANG), xep(1, "2026-11-03", SANG)]
    _, d = tinh(lich, [ca(1, "2026-11-02", "06:00", None, None),
                       ca(1, "2026-11-03", "06:00", "2026-11-03", "12:00")])
    assert d[1]["thieu_ra_ca"] == 1 and d[1]["so_ca"] == 1 and d[1]["so_tien"] == 6 * 20000


def test_gio_dem_22h_den_6h():
    # 20:00 -> 07:00: chỉ 22h-6h là giờ đêm = 2 giờ ngày 2 + 6 giờ ngày 3
    assert gio_dem_theo_ngay(thoi_diem("2026-11-02", "20:00"), thoi_diem("2026-11-03", "07:00")) == \
        {"2026-11-02": 2, "2026-11-03": 6}
    # 04:00 -> 08:00: 2 giờ đêm (04-06)
    assert gio_dem_theo_ngay(thoi_diem("2026-11-02", "04:00"), thoi_diem("2026-11-02", "08:00")) == \
        {"2026-11-02": 2}
    assert gio_dem_theo_ngay(thoi_diem("2026-11-02", "06:00"), thoi_diem("2026-11-02", "22:00")) == {}


def test_ca_dem_cong_30_phan_tram():
    lich = [xep(1, "2026-11-02", KHUYA)]
    cham_cong = [ca(1, "2026-11-02", "21:50", "2026-11-03", "06:00")]  # đến sớm 10 phút: không tính
    _, d = tinh(lich, cham_cong)
    assert d[1]["gio_cong"] == 8 and d[1]["gio_dem"] == 8
    assert d[1]["phu_cap_dem"] == 8 * 20000 * 30 // 100
    assert d[1]["so_tien"] == 8 * 20000 + 48000
    # Mức chủ quán chỉnh thấp hơn (đã xác nhận rủi ro) thì tính theo mức đó
    assert tinh(lich, cham_cong, phu_cap=20)[1][1]["phu_cap_dem"] == 32000


def test_ca_dem_cuoi_thang_chia_2_thang():
    # 30/11 22:00 -> 01/12 06:00: tháng 11 chỉ được 2 giờ (đều là giờ đêm)
    lich = [xep(1, "2026-11-30", KHUYA)]
    cham_cong = [ca(1, "2026-11-30", "22:00", "2026-12-01", "06:00")]
    _, d = tinh(lich, cham_cong)
    assert d[1]["gio_cong"] == 2 and d[1]["gio_dem"] == 2 and d[1]["so_ca"] == 1
    assert d[1]["so_tien"] == 2 * 20000 + 12000
    # Tháng 12 nhận 6 giờ còn lại nhưng không đếm thêm ca
    _, d12 = tinh(lich, cham_cong, tu="2026-12-01", den="2026-12-31")
    assert d12[1]["gio_cong"] == 6 and d12[1]["so_ca"] == 0


def test_doi_gia_giua_thang_va_giua_ca_dem():
    gia = {1: [("2026-01-01", 20000), ("2026-11-16", 25000)]}
    lich = [xep(1, "2026-11-10", SANG), xep(1, "2026-11-15", KHUYA)]
    cham_cong = [ca(1, "2026-11-10", "06:00", "2026-11-10", "12:00"),  # giá cũ
                 ca(1, "2026-11-15", "22:00", "2026-11-16", "06:00")]  # 2 giờ giá cũ + 6 giờ giá mới
    _, d = tinh(lich, cham_cong, gia=gia)
    assert d[1]["don_gia_dau"] == 20000 and d[1]["don_gia_cuoi"] == 25000
    tien_thuong = 6 * 20000 + 2 * 20000 + 6 * 25000
    phu_cap = (2 * 20000 + 6 * 25000) * 30 // 100
    assert d[1]["so_tien"] == tien_thuong + phu_cap


def test_ca_da_huy_khong_tinh_khi_doc_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    conn.execute("INSERT INTO nhan_vien (id, ho_ten, sdt, vi_tri, pin_hash, trang_thai, ngay_vao) "
                 "VALUES (1, 'Lan', '', 'pha_che', 'x', 'nghi', '2026-01-01')")  # đã nghỉ vẫn có trong bảng
    conn.execute("INSERT INTO don_gia (nhan_vien_id, gia_gio, ap_dung_tu) VALUES (1, 20000, '2026-01-01')")
    conn.execute("INSERT INTO ca_mau (id, ten, gio_bat_dau, gio_ket_thuc) VALUES (1, 'Sáng', '06:00', '12:00'), "
                 "(2, 'Chiều', '12:00', '18:00')")
    conn.execute("INSERT INTO lich_ca (ngay, ca_mau_id, nhan_vien_id) VALUES ('2026-11-02', 1, 1), ('2026-11-02', 2, 1)")
    for gio_vao, gio_ra, trang_thai in (("06:00", "12:00", "hop_le"), ("13:00", "17:00", "da_huy")):
        conn.execute(
            "INSERT INTO ca_lam (nhan_vien_id, gio_vao, gio_ra, nguon, trang_thai) VALUES (1, ?, ?, 'pin', ?)",
            (thoi_diem("2026-11-02", gio_vao).isoformat(), thoi_diem("2026-11-02", gio_ra).isoformat(), trang_thai),
        )
    bang = bang_luong_thang(conn, TU, DEN)
    assert [(d["ho_ten"], d["gio_cong"], d["so_tien"]) for d in bang["nhan_vien"]] == [("Lan", 6, 120000)]


def test_file_excel_mo_lai_duoc():
    lich = [xep(1, "2026-11-02", SANG), xep(2, "2026-11-02", CHIEU)]
    bang, _ = tinh(lich, [ca(1, "2026-11-02", "06:00", "2026-11-02", "12:00"),
                          ca(2, "2026-11-02", "12:00", "2026-11-02", "18:00")])
    dong = doc_lai_excel(tao_file_excel(bang))
    assert dong[0][0] == "BẢNG LƯƠNG THÁNG 11/2026"
    tieu_de = dong[3]
    lan = dict(zip(tieu_de, dong[4]))
    assert lan["Mã NV"] == "NV01" and lan["Số CCCD"] == "001200000001"  # giữ số 0 ở đầu
    assert lan["Số tiền"] == 120000 and lan["Đơn giá/giờ"] == "20.000" and lan["Ngoài lịch"] == 0
    assert dict(zip(tieu_de, dong[-1]))["Số tiền"] == 120000 + 180000  # dòng tổng


if __name__ == "__main__":
    cac_test = [f for ten, f in list(globals().items()) if ten.startswith("test_")]
    for f in cac_test:
        f()
    print(f"OK: {len(cac_test)} bài kiểm tra lương đều đạt")
