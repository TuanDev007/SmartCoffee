r"""
Tự kiểm tra các quyết định PM R-01..R-06, R-08 và nhắc công tồn cuối tháng (chỉ dùng database tạm).
Chạy (trong thư mục backend): .venv\Scripts\python -m pytest tests\test_quyet_dinh_pm.py
"""

import tempfile
from datetime import date
from pathlib import Path

import pytest
from fastapi import HTTPException

import core.db as db
from models.ho_so import kiem_tra_ngay_lam_cuoi
from models.lich import lich_su_mien_ra, luu_mien_ra, thoi_diem
from models.luong import bang_luong_thang
from models.sua_cong import (ca_chua_vao, dem_cong_ton, huy_ca, lich_su, lich_su_ca, nhap_cong_ca_lich, sua_ca,
                             trong_ba_ngay_cuoi_thang, xac_nhan_ra)
from tests.test_sua_cong import LUC, bi_chan, dat_nguong_mien, db_hai_ca, tao_db, vao_ca, xep


def luong(conn, thang, nv=1):
    """(số ca, giờ công) của nhân viên trong tháng "YYYY-MM"."""
    nam, t = map(int, thang.split("-"))
    cuoi = date(nam + t // 12, t % 12 + 1, 1).toordinal() - 1
    kq = bang_luong_thang(conn, f"{thang}-01", date.fromordinal(cuoi).isoformat())["nhan_vien"]
    d = [x for x in kq if x["id"] == nv]
    return (d[0]["so_ca"], d[0]["gio_cong"]) if d else (0, 0)


def db_khuya_sang(ngay_khuya, ngay_sang, gio_sang=("06:00", "12:00")):
    """Lan có ca Khuya 22–06 ngày ngay_khuya và ca Sáng ngày ngay_sang, đơn giá 20.000đ/giờ."""
    conn = tao_db()
    conn.execute("UPDATE ca_mau SET gio_bat_dau = ?, gio_ket_thuc = ? WHERE id = 1", gio_sang)
    conn.execute("INSERT INTO ca_mau (id, ten, gio_bat_dau, gio_ket_thuc) VALUES (3, 'Khuya', '22:00', '06:00')")
    conn.execute("INSERT INTO don_gia (nhan_vien_id, gia_gio, ap_dung_tu) VALUES (1, 20000, '2026-01-01')")
    xep(conn, ngay_khuya, ca_mau=3)
    xep(conn, ngay_sang)
    return conn


# ---------- R-01: ca qua đêm nối liền ca sáng hôm sau ----------

def test_r01_khuya_noi_sang_hom_sau():
    conn = db_khuya_sang("2026-11-02", "2026-11-03")
    ca = vao_ca(conn, 1, "2026-11-02T22:00:00+07:00", "2026-11-03T12:00:00+07:00")
    d = [x for x in lich_su_ca(conn, "2026-11-01", "2026-11-30", LUC, 4) if x["id"] == ca][0]
    assert d["ca_lich"] == "Khuya 22:00–06:00 + Sáng 06:00–12:00"
    assert (d["can_xac_nhan_ra"], d["phut_vuot_lich"]) == (False, 0)
    assert ca_chua_vao(conn, LUC) == []                     # ca Sáng không còn "Chưa Vào"
    assert luong(conn, "2026-11") == (2, 14)


def test_r01_chuoi_qua_cuoi_thang_chia_dung_thang():
    conn = db_khuya_sang("2026-10-31", "2026-11-01")
    vao_ca(conn, 1, "2026-10-31T22:00:00+07:00", "2026-11-01T12:00:00+07:00")
    assert ca_chua_vao(conn, LUC, "2026-11-01", "2026-11-30") == []
    assert luong(conn, "2026-10") == (1, 2)                 # Khuya 31/10: 22:00–24:00
    assert luong(conn, "2026-11") == (1, 12)                # 00:00–06:00 của Khuya + ca Sáng 01/11


def test_r01_ca_hom_sau_sau_khoang_nghi_khong_noi():
    """⚠️ Ca hôm sau có khoảng nghỉ (Khuya hết 06:00, ca sau bắt đầu 08:00) thì không nối, kể cả đã xác nhận giờ Ra."""
    conn = db_khuya_sang("2026-11-02", "2026-11-03", ("08:00", "12:00"))
    ca = vao_ca(conn, 1, "2026-11-02T22:00:00+07:00", "2026-11-03T12:00:00+07:00")
    xac_nhan_ra(conn, ca, "Đã hỏi lại", "a", LUC)
    assert [x["ca_lich"] for x in ca_chua_vao(conn, LUC)] == ["Sáng 08:00–12:00"]


# ---------- R-03: ngưỡng ra trễ áp dụng theo giờ Vào ----------

def test_r03_doi_nguong_khong_doi_luong_luot_cu():
    conn = tao_db()
    conn.execute("INSERT INTO don_gia (nhan_vien_id, gia_gio, ap_dung_tu) VALUES (1, 20000, '2026-01-01')")
    for ngay in ("2026-12-03", "2026-12-04"):
        xep(conn, ngay)
    vao_ca(conn, 1, "2026-12-03T06:00:00+07:00", "2026-12-03T12:10:00+07:00")
    assert luong(conn, "2026-12") == (1, 6)                 # chưa đặt ngưỡng = 0: 10 phút chờ xác nhận
    luu_mien_ra(conn, 15, thoi_diem("2026-12-03", "20:00"))
    assert luong(conn, "2026-12") == (1, 6)                 # lượt cũ (Vào trước khi đổi) giữ nguyên
    vao_ca(conn, 1, "2026-12-04T06:00:00+07:00", "2026-12-04T12:10:00+07:00")
    assert luong(conn, "2026-12") == (2, 12.17)             # lượt mới được tự tính 10 phút
    luu_mien_ra(conn, 5, thoi_diem("2026-12-04", "20:00"))
    assert luong(conn, "2026-12") == (2, 12.17)             # đổi tiếp: cả hai lượt vẫn giữ kết quả
    luu_mien_ra(conn, 5, thoi_diem("2026-12-05", "08:00"))  # lưu lại cùng giá trị: không thêm dòng
    assert [g for _, g in lich_su_mien_ra(conn)] == [15, 5]
    assert conn.execute("SELECT gia_tri FROM cai_dat WHERE khoa = 'phut_mien_xac_nhan_ra'").fetchone()[0] == 5


def test_r03_database_cu_chua_co_bang_lich_su():
    conn = tao_db()
    conn.execute("DROP TABLE lich_su_nguong")
    xep(conn, "2026-12-03")
    vao_ca(conn, 1, "2026-12-03T06:00:00+07:00", "2026-12-03T12:10:00+07:00")
    assert lich_su_mien_ra(conn) == []
    assert luong(conn, "2026-12") == (1, 6)                 # đọc vẫn chạy, coi ngưỡng = 0
    with pytest.raises(ValueError, match="cần cập nhật"):
        luu_mien_ra(conn, 15, LUC)


@pytest.fixture
def db_file(monkeypatch):
    """Database file tạm đã init_db, cho các test gọi thẳng API (get_connection)."""
    with tempfile.TemporaryDirectory() as thu_muc:
        monkeypatch.setattr(db, "DB_PATH", Path(thu_muc) / "thu.db")
        db.init_db()
        yield


def test_r08_khong_gui_nguong_thi_giu_gia_tri_cu(db_file):
    from controllers.lich_ca import NguongInput, sua_nguong, xem_nguong
    vao = dict(lech_gio_tuan=8, gio_toi_da_ngay=8, phut_tre_cho_phep=10)
    sua_nguong(NguongInput(**vao, phut_mien_xac_nhan_ra=15), 1)
    sua_nguong(NguongInput(**vao), 1)                       # không gửi trường: giữ 15
    assert xem_nguong(1)["phut_mien_xac_nhan_ra"] == 15
    sua_nguong(NguongInput(**vao, phut_mien_xac_nhan_ra=0), 1)
    assert xem_nguong(1)["phut_mien_xac_nhan_ra"] == 0
    with pytest.raises(HTTPException):
        sua_nguong(NguongInput(**vao, phut_mien_xac_nhan_ra=-1), 1)
    conn = db.get_connection()
    assert [g for _, g in lich_su_mien_ra(conn)] == [15, 0]
    conn.execute("DROP TABLE lich_su_nguong")               # giả database thật chưa chạy core.db
    conn.commit()
    conn.close()
    with pytest.raises(HTTPException) as loi:
        sua_nguong(NguongInput(**vao, phut_mien_xac_nhan_ra=10), 1)
    assert loi.value.status_code == 400 and "cập nhật" in loi.value.detail
    assert xem_nguong(1)["phut_mien_xac_nhan_ra"] == 0      # không lưu nửa vời


# ---------- R-04: sửa giờ Vào giữ xác nhận giờ Ra ----------

def test_r04_sua_gio_vao_giu_xac_nhan_sua_gio_ra_thi_mat():
    conn = db_hai_ca(("Tối", "18:00", "22:00"))
    ca = vao_ca(conn, 1, "2026-12-03T06:00:00+07:00", "2026-12-03T12:45:00+07:00")
    xac_nhan_ra(conn, ca, "Ở lại dọn quầy", "a", LUC)
    sua_ca(conn, ca, "2026-12-03T06:05", "2026-12-03T12:45", "Bấm Vào trễ", "a", LUC)
    d = [x for x in lich_su_ca(conn, "2026-12-01", "2026-12-31", LUC, 4) if x["id"] == ca][0]
    assert d["da_xac_nhan_ra"] and not d["can_xac_nhan_ra"]
    assert lich_su(conn, ca)[0]["gia_tri_moi"].startswith("vào 06:05")   # vẫn ghi lịch sử sửa
    sua_ca(conn, ca, "2026-12-03T06:05", "2026-12-03T12:50", "Sửa giờ Ra", "a", LUC)
    d = [x for x in lich_su_ca(conn, "2026-12-01", "2026-12-31", LUC, 4) if x["id"] == ca][0]
    assert d["can_xac_nhan_ra"] and not d["da_xac_nhan_ra"]


# ---------- R-05: ca "Chưa Vào" bị lượt chờ xác nhận phủ giờ ----------

def test_r05_huong_dan_toi_luot_dang_phu():
    conn = db_hai_ca(("Tối", "18:00", "22:00"))
    vao_ca(conn, 1, "2026-12-03T06:00:00+07:00", "2026-12-03T22:00:00+07:00")
    toi = ca_chua_vao(conn, LUC)[0]
    assert toi["ca_lich"] == "Tối 18:00–22:00"
    assert toi["phu_boi"] == ("Lượt 06:00 03/12 → 22:00 03/12 đang phủ giờ ca này và chờ xác nhận giờ Ra: "
                              "xác nhận ở card Xác nhận giờ làm thêm")
    assert "Xác nhận giờ làm thêm" in bi_chan(nhap_cong_ca_lich, conn, toi["lich_ca_id"], "2026-12-03T18:00",
                                              "2026-12-03T22:00", "x", "a", LUC)


# ---------- R-06: nhân viên đã nghỉ, tháng làm cuối theo ngày làm cuối ----------

def db_nv_nghi():
    """Nhân viên 2 (đã nghỉ) có lượt Ra trễ chờ xác nhận ở tháng 11 và tháng 12."""
    conn = db_hai_ca()
    for ngay in ("2026-11-20", "2026-12-03"):
        xep(conn, ngay, nv=2)
    cu = vao_ca(conn, 2, "2026-11-20T06:00:00+07:00", "2026-11-20T12:30:00+07:00")
    moi = vao_ca(conn, 2, "2026-12-03T06:00:00+07:00", "2026-12-03T12:30:00+07:00")
    return conn, cu, moi


def test_r06_chua_co_ngay_lam_cuoi_thi_chan():
    conn, _, moi = db_nv_nghi()
    assert "chưa có ngày làm cuối" in bi_chan(xac_nhan_ra, conn, moi, "Đã hỏi", "a", LUC)
    d = [x for x in lich_su_ca(conn, "2026-12-01", "2026-12-31", LUC, 4) if x["id"] == moi][0]
    assert d["can_xac_nhan_ra"] and not d["xac_nhan_duoc"]


def test_r06_chi_xac_nhan_trong_thang_lam_cuoi():
    conn, cu, moi = db_nv_nghi()
    conn.execute("UPDATE nhan_vien SET ngay_lam_cuoi = '2026-12-03' WHERE id = 2")
    assert "tháng làm cuối (12/2026)" in bi_chan(xac_nhan_ra, conn, cu, "Đã hỏi", "a", LUC)
    xac_nhan_ra(conn, moi, "Đã hỏi", "a", LUC)
    assert luong(conn, "2026-12", nv=2) == (1, 6.5)
    # Không thêm quyền sửa / hủy / nhập công cho người đã nghỉ
    assert "đã nghỉ việc" in bi_chan(sua_ca, conn, moi, "2026-12-03T06:00", "2026-12-03T12:00", "x", "a", LUC)
    assert "đã nghỉ việc" in bi_chan(huy_ca, conn, moi, "x", "a", LUC)


def test_r06_kiem_tra_ngay_lam_cuoi():
    hom_nay = date(2026, 12, 5)
    assert kiem_tra_ngay_lam_cuoi("2026-12-03", "2026-01-01", "2026-12-03", hom_nay) == "2026-12-03"
    for ngay, ca_cuoi, loi in [(None, None, "phải nhập"), ("abc", None, "không hợp lệ"),
                               ("2025-12-31", None, "trước ngày vào làm"), ("2026-12-06", None, "tương lai"),
                               ("2026-12-02", "2026-12-03", "03/12/2026")]:
        with pytest.raises(ValueError, match=loi):
            kiem_tra_ngay_lam_cuoi(ngay, "2026-01-01", ca_cuoi, hom_nay)


def test_r06_api_luu_va_xoa_ngay_lam_cuoi(db_file):
    from controllers.nhan_vien import SuaNhanVienInput, sua_nhan_vien
    from models.ho_so import ds_nhan_vien
    conn = db.get_connection()
    conn.execute("INSERT INTO nhan_vien (id, ho_ten, vi_tri, pin_hash, trang_thai, ngay_vao) "
                 "VALUES (1, 'Lan', 'pha_che', 'x', 'dang_lam', '2026-01-01')")
    conn.commit()
    conn.close()
    nv = dict(ho_ten="Lan", vi_tri="pha_che")
    with pytest.raises(HTTPException) as loi:
        sua_nhan_vien(1, SuaNhanVienInput(**nv, trang_thai="nghi"), 1)
    assert "ngày làm cuối" in loi.value.detail
    sua_nhan_vien(1, SuaNhanVienInput(**nv, trang_thai="nghi", ngay_lam_cuoi="2026-11-20"), 1)
    conn = db.get_connection()
    assert ds_nhan_vien(conn)[0]["ngay_lam_cuoi"] == "2026-11-20"
    conn.close()
    sua_nhan_vien(1, SuaNhanVienInput(**nv, trang_thai="dang_lam", ngay_lam_cuoi="2026-11-20"), 1)
    conn = db.get_connection()
    assert ds_nhan_vien(conn)[0]["ngay_lam_cuoi"] is None    # quay lại làm: xóa ngày làm cuối
    conn.close()


# ---------- Nhắc công tồn: đúng 3 ngày cuối của từng tháng theo lịch ----------

@pytest.mark.parametrize("ngay, hien", [
    ("2026-11-27", False), ("2026-11-28", True), ("2026-11-30", True),   # tháng 30 ngày
    ("2026-12-28", False), ("2026-12-29", True), ("2026-12-31", True),   # tháng 31 ngày
    ("2027-02-25", False), ("2027-02-26", True), ("2027-02-28", True),   # tháng 2 thường
    ("2028-02-26", False), ("2028-02-27", True), ("2028-02-29", True),   # tháng 2 năm nhuận
    ("2026-12-01", False),
])
def test_nhac_ba_ngay_cuoi_thang(ngay, hien):
    assert trong_ba_ngay_cuoi_thang(date.fromisoformat(ngay)) is hien


def test_dem_cong_ton_chi_dem_luot_xu_ly_duoc():
    conn, cu, moi = db_nv_nghi()                             # Lan: Sáng + Chiều 03/12 chưa Vào
    vao_ca(conn, 1, "2026-11-10T06:00:00+07:00")             # Lan thiếu Ra từ tháng trước
    xep(conn, "2026-12-05", ca_mau=2)
    vao_ca(conn, 1, "2026-12-05T12:00:00+07:00")             # đang trong ca (Chiều 12–18, + 4 giờ): không phải tồn
    xep(conn, "2026-11-25", nv=2)                            # người đã nghỉ chưa Vào: không xử lý được
    assert dem_cong_ton(conn, LUC, 4) == 3
    conn.execute("UPDATE nhan_vien SET ngay_lam_cuoi = '2026-12-03' WHERE id = 2")
    assert dem_cong_ton(conn, LUC, 4) == 4                   # thêm lượt chờ xác nhận tháng làm cuối
    xac_nhan_ra(conn, moi, "Đã hỏi", "a", LUC)
    assert dem_cong_ton(conn, LUC, 4) == 3


def test_api_canh_bao_cong_ton(db_file, monkeypatch):
    import controllers.dang_nhap as dn
    conn = db.get_connection()
    conn.execute("INSERT INTO nhan_vien (id, ho_ten, vi_tri, pin_hash, trang_thai, ngay_vao) "
                 "VALUES (1, 'Lan', 'pha_che', 'x', 'dang_lam', '2026-01-01')")
    conn.execute("INSERT INTO ca_mau (id, ten, gio_bat_dau, gio_ket_thuc) VALUES (1, 'Sáng', '06:00', '12:00')")
    conn.execute("INSERT INTO lich_ca (ngay, ca_mau_id, nhan_vien_id) VALUES ('2026-12-10', 1, 1)")
    conn.commit()
    conn.close()
    cong_ton = lambda: [x for x in dn.xem_canh_bao(1) if x["loai"] == "cong_ton"]
    monkeypatch.setattr(dn, "_bay_gio", lambda: thoi_diem("2026-12-28", "09:00"))
    assert cong_ton() == []                                  # chưa tới 3 ngày cuối tháng 12
    monkeypatch.setattr(dn, "_bay_gio", lambda: thoi_diem("2026-12-29", "09:00"))
    assert "còn 1 lượt" in cong_ton()[0]["noi_dung"]
    conn = db.get_connection()
    nhap_cong_ca_lich(conn, 1, "2026-12-10T06:00", "2026-12-10T12:00", "Đã hỏi", "a", thoi_diem("2026-12-29", "09:00"))
    conn.commit()
    conn.close()
    assert cong_ton() == []                                  # hết tồn thì tự mất


# ---------- R-06: tháng cuối và ngày làm cuối theo NGÀY CỦA GIỜ RA thực tế (ca qua tháng / qua năm) ----------

def db_nv_nghi_qua_dem(ngay_khuya, vao, ra):
    """Nhân viên 2 (đã nghỉ) có ca Khuya 22–06 ngày ngay_khuya và một lượt Ra trễ chờ xác nhận; đơn giá 20.000đ/giờ."""
    conn = tao_db()
    conn.execute("INSERT INTO ca_mau (id, ten, gio_bat_dau, gio_ket_thuc) VALUES (3, 'Khuya', '22:00', '06:00')")
    conn.execute("INSERT INTO don_gia (nhan_vien_id, gia_gio, ap_dung_tu) VALUES (2, 20000, '2026-01-01')")
    xep(conn, ngay_khuya, nv=2, ca_mau=3)
    return conn, vao_ca(conn, 2, vao, ra)


@pytest.mark.parametrize("ngay_khuya, vao, ra, ngay_cuoi, thang_vao, thang_ra, bay_gio", [
    # qua tháng: Vào 30/11, Ra 01/12
    ("2026-11-30", "2026-11-30T22:00:00+07:00", "2026-12-01T06:30:00+07:00", "2026-12-01",
     "2026-11", "2026-12", thoi_diem("2026-12-05", "20:00")),
    # qua năm: Vào 31/12/2026, Ra 01/01/2027
    ("2026-12-31", "2026-12-31T22:00:00+07:00", "2027-01-01T06:30:00+07:00", "2027-01-01",
     "2026-12", "2027-01", thoi_diem("2027-01-05", "20:00")),
])
def test_r06_ca_qua_dem_thuoc_thang_cua_ngay_ra(ngay_khuya, vao, ra, ngay_cuoi, thang_vao, thang_ra, bay_gio):
    conn, ca = db_nv_nghi_qua_dem(ngay_khuya, vao, ra)
    conn.execute("UPDATE nhan_vien SET ngay_lam_cuoi = ? WHERE id = 2", (ngay_cuoi,))
    d = [x for x in lich_su_ca(conn, f"{thang_vao}-01", f"{thang_vao}-31", bay_gio, 4) if x["id"] == ca][0]
    assert d["can_xac_nhan_ra"] and d["xac_nhan_duoc"]
    assert dem_cong_ton(conn, bay_gio, 4) == 1
    # Không cắt giờ: lương chia theo ngày (22:00–24:00 tháng Vào, phần sau nửa đêm tháng Ra)
    assert luong(conn, thang_vao, nv=2) == (1, 2)
    assert luong(conn, thang_ra, nv=2) == (0, 6)             # 30 phút Ra trễ chờ xác nhận
    xac_nhan_ra(conn, ca, "Đã hỏi lại", "a", bay_gio)
    assert luong(conn, thang_vao, nv=2) == (1, 2)
    assert luong(conn, thang_ra, nv=2) == (0, 6.5)
    assert dem_cong_ton(conn, bay_gio, 4) == 0


def test_r06_ngay_lam_cuoi_truoc_ngay_ra_cua_ca_qua_dem_thi_chan():
    """Tháng cuối là tháng của ngày làm cuối; lượt Ra ở tháng khác thì không xác nhận được."""
    conn, ca = db_nv_nghi_qua_dem("2026-12-31", "2026-12-31T22:00:00+07:00", "2027-01-01T06:30:00+07:00")
    conn.execute("UPDATE nhan_vien SET ngay_lam_cuoi = '2026-12-31' WHERE id = 2")
    assert "tháng làm cuối (12/2026)" in bi_chan(xac_nhan_ra, conn, ca, "x", "a", thoi_diem("2027-01-05", "20:00"))


@pytest.mark.parametrize("ngay_ra, sai, dung", [
    ("2026-12-01", "2026-11-30", "2026-12-01"),   # ca 30/11 → 01/12
    ("2027-01-01", "2026-12-31", "2027-01-01"),   # ca 31/12 → 01/01
])
def test_r06_ngay_lam_cuoi_khong_truoc_ngay_ra(ngay_ra, sai, dung):
    hom_nay = date(2027, 1, 5)
    with pytest.raises(ValueError, match="Ra ngày"):
        kiem_tra_ngay_lam_cuoi(sai, "2026-01-01", ngay_ra, hom_nay)
    assert kiem_tra_ngay_lam_cuoi(dung, "2026-01-01", ngay_ra, hom_nay) == dung


def test_r06_api_ngay_lam_cuoi_theo_ngay_ra(db_file):
    """API lấy ngày Ra thực tế của lượt hợp lệ cuối (lượt chưa Ra dùng ngày Vào)."""
    from controllers.nhan_vien import SuaNhanVienInput, sua_nhan_vien
    conn = db.get_connection()
    conn.execute("INSERT INTO nhan_vien (id, ho_ten, vi_tri, pin_hash, trang_thai, ngay_vao) "
                 "VALUES (1, 'Lan', 'pha_che', 'x', 'dang_lam', '2026-01-01')")
    vao_ca(conn, 1, "2026-11-30T22:00:00+07:00", "2026-12-01T06:00:00+07:00")
    conn.commit()
    conn.close()
    nv = dict(ho_ten="Lan", vi_tri="pha_che", trang_thai="nghi")
    with pytest.raises(HTTPException) as loi:
        sua_nhan_vien(1, SuaNhanVienInput(**nv, ngay_lam_cuoi="2026-11-30"), 1)
    assert "Ra ngày 01/12/2026" in loi.value.detail
    sua_nhan_vien(1, SuaNhanVienInput(**nv, ngay_lam_cuoi="2026-12-01"), 1)
    conn = db.get_connection()
    vao_ca(conn, 1, "2026-12-02T06:00:00+07:00")             # lượt chưa Ra: dùng ngày Vào (02/12)
    conn.commit()
    conn.close()
    with pytest.raises(HTTPException) as loi:
        sua_nhan_vien(1, SuaNhanVienInput(**nv, ngay_lam_cuoi="2026-12-01"), 1)
    assert "02/12/2026" in loi.value.detail
    sua_nhan_vien(1, SuaNhanVienInput(**nv, ngay_lam_cuoi="2026-12-02"), 1)
