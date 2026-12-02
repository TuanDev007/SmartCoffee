r"""
Tự kiểm tra sửa công (sua_cong.py). Chạy (trong thư mục backend): .venv\Scripts\python -m pytest tests\test_sua_cong.py  (hoặc: .venv\Scripts\python -m tests.test_sua_cong)
"""

import sqlite3

from core.db import SCHEMA
from models.lich import thoi_diem
from models.luong import bang_luong_thang
from models.sua_cong import (LoiSuaCong, ca_cho_xac_nhan_ra, ca_chua_vao, ca_thieu_check, ca_thieu_ra, ca_trong_thang, huy_ca,
                              lich_su, lich_su_ca, nhap_cong_ca_lich, sua_ca, them_ca, xac_nhan_ra)

LUC = thoi_diem("2026-12-05", "20:00")  # "bây giờ" khi sửa


def tao_db():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    conn.execute("INSERT INTO nhan_vien (id, ho_ten, vi_tri, pin_hash, trang_thai, ngay_vao) "
                 "VALUES (1, 'Lan', 'pha_che', 'x', 'dang_lam', '2026-01-01')")
    conn.execute("INSERT INTO nhan_vien (id, ho_ten, vi_tri, pin_hash, trang_thai, ngay_vao) "
                 "VALUES (2, 'Cũ', 'pha_che', 'y', 'nghi', '2026-01-01')")
    conn.execute("INSERT INTO ca_mau (id, ten, gio_bat_dau, gio_ket_thuc) VALUES (1, 'Sáng', '06:00', '12:00')")
    return conn


def vao_ca(conn, nv, vao, ra=None):
    return conn.execute(
        "INSERT INTO ca_lam (nhan_vien_id, gio_vao, gio_ra, nguon, trang_thai) VALUES (?, ?, ?, 'pin', 'hop_le')",
        (nv, vao, ra)).lastrowid


def bi_chan(ham, *args):
    try:
        ham(*args)
    except LoiSuaCong as loi:
        return str(loi)
    assert False, "phải bị chặn"


def test_sua_gio_ra_ghi_lich_su_day_du():
    conn = tao_db()
    ca = vao_ca(conn, 1, "2026-12-03T06:00:00+07:00")
    assert len(ca_thieu_ra(conn, LUC, 4)) == 1
    sua_ca(conn, ca, "2026-12-03T06:00", "2026-12-03T12:05", "Quên bấm Ra ca", "admin01", LUC)
    assert ca_thieu_ra(conn, LUC, 4) == []
    ls = lich_su(conn, ca)[0]
    assert ls["gia_tri_cu"] == "vào 06:00 03/12/2026 · ra (trống)"
    assert ls["gia_tri_moi"] == "vào 06:00 03/12/2026 · ra 12:05 03/12/2026"
    assert ls["nguoi_sua"] == "admin01" and ls["ly_do"] == "Quên bấm Ra ca" and ls["thoi_diem"]


def test_bat_buoc_ly_do_va_gio_hop_le():
    conn = tao_db()
    ca = vao_ca(conn, 1, "2026-12-03T06:00:00+07:00")
    assert "Lý do" in bi_chan(sua_ca, conn, ca, "2026-12-03T06:00", "2026-12-03T12:00", "  ", "a", LUC)
    assert "sau giờ vào" in bi_chan(sua_ca, conn, ca, "2026-12-03T06:00", "2026-12-03T05:00", "x", "a", LUC)
    assert "24 giờ" in bi_chan(sua_ca, conn, ca, "2026-12-03T06:00", "2026-12-04T07:00", "x", "a", LUC)
    assert "tương lai" in bi_chan(sua_ca, conn, ca, "2026-12-03T06:00", "2026-12-06T07:00", "x", "a", LUC)


def test_khong_trung_gio_ca_khac():
    conn = tao_db()
    vao_ca(conn, 1, "2026-12-03T06:00:00+07:00", "2026-12-03T12:00:00+07:00")
    assert "Trùng giờ" in bi_chan(them_ca, conn, 1, "2026-12-03T11:00", "2026-12-03T15:00", "x", "a", LUC)
    them_ca(conn, 1, "2026-12-03T12:00", "2026-12-03T18:00", "Máy quầy hỏng", "a", LUC)  # nối tiếp thì được


def gio_ra_trong_db(conn, ca_id):
    return conn.execute("SELECT gio_ra FROM ca_lam WHERE id = ?", (ca_id,)).fetchone()[0]


def test_ca_cu_chua_ra_qua_24_gio_khong_chan_nhap_cong_ngay_sau():
    """F-01: ca 02/11 chưa Ra chỉ coi là kéo dài tối đa 24 giờ khi so trùng, không chặn nhập công 01/12;
    không tự điền giờ Ra cho ca cũ."""
    conn = tao_db()
    cu = vao_ca(conn, 1, "2026-11-02T06:00:00+07:00")
    them_ca(conn, 1, "2026-12-01T06:00", "2026-12-01T12:00", "Quên bấm, đã hỏi lại", "a", LUC)
    assert gio_ra_trong_db(conn, cu) is None


def test_ca_cu_chua_ra_trong_24_gio_van_chan_khi_trung():
    """Ca chưa Ra vào 06:00 03/12, lúc này mới 20:00 05/12 nhưng giới hạn 24 giờ vẫn phủ 10:00–12:00 cùng ngày: bị chặn."""
    conn = tao_db()
    vao_ca(conn, 1, "2026-12-03T06:00:00+07:00")
    assert "Trùng giờ" in bi_chan(them_ca, conn, 1, "2026-12-03T10:00", "2026-12-03T12:00", "x", "a", LUC)
    assert "Trùng giờ" in bi_chan(them_ca, conn, 1, "2026-12-04T05:00", "2026-12-04T07:00", "x", "a", LUC)
    them_ca(conn, 1, "2026-12-04T06:00", "2026-12-04T12:00", "Qua 24 giờ thì được", "a", LUC)


def test_ca_dang_sua_de_trong_gio_ra_chi_tinh_toi_da_24_gio():
    """Ca đang sửa để trống giờ Ra cũng chỉ coi là kéo dài tối đa 24 giờ khi so trùng, giờ Ra vẫn để trống."""
    conn = tao_db()
    vao_ca(conn, 1, "2026-12-02T06:00:00+07:00", "2026-12-02T12:00:00+07:00")
    sua = vao_ca(conn, 1, "2026-11-30T06:00:00+07:00", "2026-11-30T12:00:00+07:00")
    sua_ca(conn, sua, "2026-11-30T06:00", None, "Chưa rõ giờ Ra, hỏi lại sau", "a", LUC)  # tới 01/12 06:00, không đụng 02/12
    assert gio_ra_trong_db(conn, sua) is None
    vao_ca(conn, 1, "2026-12-03T14:00:00+07:00", "2026-12-03T18:00:00+07:00")
    sua2 = vao_ca(conn, 1, "2026-12-03T06:00:00+07:00", "2026-12-03T12:00:00+07:00")
    assert "Trùng giờ" in bi_chan(sua_ca, conn, sua2, "2026-12-03T06:00", None, "x", "a", LUC)


def test_them_ca_tay_va_huy_ca():
    conn = tao_db()
    ca = them_ca(conn, 1, "2026-12-04T06:00", "2026-12-04T12:00", "Máy quầy hỏng", "admin01", LUC)
    assert conn.execute("SELECT nguon FROM ca_lam WHERE id = ?", (ca,)).fetchone()[0] == "sua_tay"
    assert lich_su(conn, ca)[0]["gia_tri_cu"] == "(chưa có)"
    huy_ca(conn, ca, "Nhập nhầm ngày", "admin01", LUC)
    assert lich_su(conn, ca)[0]["gia_tri_moi"] == "Đã hủy"
    assert "đã hủy" in bi_chan(sua_ca, conn, ca, "2026-12-04T06:00", "2026-12-04T11:00", "x", "a", LUC)
    # Ca đã hủy không còn tính trùng giờ
    them_ca(conn, 1, "2026-12-04T06:00", "2026-12-04T12:00", "Nhập lại", "admin01", LUC)


def test_nhan_vien_da_nghi_khong_sua_duoc():
    conn = tao_db()
    ca = vao_ca(conn, 2, "2026-12-03T06:00:00+07:00")
    assert "nghỉ việc" in bi_chan(sua_ca, conn, ca, "2026-12-03T06:00", "2026-12-03T12:00", "x", "a", LUC)
    assert "nghỉ việc" in bi_chan(huy_ca, conn, ca, "x", "a", LUC)
    assert "nghỉ việc" in bi_chan(them_ca, conn, 2, "2026-12-04T06:00", "2026-12-04T12:00", "x", "a", LUC)


def test_dang_trong_ca_duoc_danh_dau():
    conn = tao_db()
    conn.execute("INSERT INTO lich_ca (ngay, ca_mau_id, nhan_vien_id) VALUES ('2026-12-05', 1, 1)")
    vao_ca(conn, 1, "2026-12-05T06:00:00+07:00")
    assert ca_thieu_ra(conn, thoi_diem("2026-12-05", "15:00"), 4)[0]["dang_trong_ca"] is True
    assert ca_thieu_ra(conn, thoi_diem("2026-12-05", "16:30"), 4)[0]["dang_trong_ca"] is False


def test_ca_khong_cham_gio_lich_thi_la_ngoai_lich():
    conn = tao_db()
    conn.execute("INSERT INTO lich_ca (ngay, ca_mau_id, nhan_vien_id) VALUES ('2026-11-29', 1, 1)")
    vao_ca(conn, 1, "2026-11-29T19:00:00+07:00")  # tối, lịch là ca Sáng
    vao_ca(conn, 1, "2026-11-29T05:50:00+07:00", "2026-11-29T12:00:00+07:00")
    ds = ca_trong_thang(conn, "2026-11-01", "2026-11-30", LUC, 4)
    assert [d["ca_lich"] for d in ds] == ["Sáng 06:00–12:00", None]



def xep(conn, ngay, nv=1, ca_mau=1):
    return conn.execute("INSERT INTO lich_ca (ngay, ca_mau_id, nhan_vien_id) VALUES (?, ?, ?)",
                        (ngay, ca_mau, nv)).lastrowid


def test_ca_chua_vao_chi_tinh_ca_da_ket_thuc_ke_ca_qua_dem():
    conn = tao_db()
    conn.execute("INSERT INTO ca_mau (id, ten, gio_bat_dau, gio_ket_thuc) VALUES (2, 'Khuya', '22:00', '06:00')")
    xep(conn, "2026-12-04")                 # Sáng đã qua, không chấm công -> chưa Vào
    # Khuya 05/12 22:00 -> 06/12 06:00: lúc LUC (05/12 20:00) chưa kết thúc. Lần Vào ca Sáng 05/12 chưa Ra
    # chỉ thuộc ca Sáng (bắt đầu gần giờ vào nhất), không làm ca Khuya thành "đã Vào"
    xep(conn, "2026-12-05", ca_mau=2)
    xep(conn, "2026-11-30", ca_mau=2)       # Khuya qua đêm sang tháng 12, ngày bắt đầu ca vẫn là 30/11
    xep(conn, "2026-12-05")                 # Sáng 05/12 đã Vào, chưa Ra -> thiếu Ra, không phải chưa Vào
    vao_ca(conn, 1, "2026-12-05T06:00:00+07:00")
    assert [(d["ngay"], d["ca_lich"]) for d in ca_chua_vao(conn, LUC)] == [
        ("2026-11-30", "Khuya 22:00–06:00"), ("2026-12-04", "Sáng 06:00–12:00")]
    assert len(ca_chua_vao(conn, thoi_diem("2026-12-06", "06:00"))) == 3  # ca khuya kết thúc đúng 06:00
    # Lọc theo ngày bắt đầu ca
    assert [d["ngay"] for d in ca_chua_vao(conn, LUC, "2026-11-01", "2026-11-30")] == ["2026-11-30"]
    # Card ca thiếu: gộp 2 loại, phân biệt bằng trang_thai
    the = ca_thieu_check(conn, LUC, 4)
    assert [(d["ngay"], d["trang_thai"]) for d in the] == [
        ("2026-11-30", "chua_vao"), ("2026-12-04", "chua_vao"), ("2026-12-05", "hop_le")]
    assert the[2]["gio_ra"] is None and the[0]["id"] is None and the[0]["lich_ca_id"]


def test_ca_da_vao_hoac_ra_khong_bi_coi_la_chua_vao():
    conn = tao_db()
    xep(conn, "2026-12-03")
    vao_ca(conn, 1, "2026-12-03T06:20:00+07:00", "2026-12-03T11:00:00+07:00")  # trễ, về sớm vẫn là có Vào
    assert ca_chua_vao(conn, LUC) == []
    # Ca đã hủy không tính: lịch lại thành chưa Vào
    huy_ca(conn, 1, "Chấm nhầm", "a", LUC)
    assert len(ca_chua_vao(conn, LUC)) == 1


def test_lich_su_ca_ghep_lich_khong_lap_va_giu_ngoai_lich():
    conn = tao_db()
    xep(conn, "2026-11-28")                                                           # chưa Vào
    xep(conn, "2026-11-29")
    co_ca = vao_ca(conn, 1, "2026-11-29T05:50:00+07:00", "2026-11-29T12:00:00+07:00")  # ghép với ca Sáng 29/11
    ngoai = vao_ca(conn, 1, "2026-11-29T19:00:00+07:00", "2026-11-29T21:00:00+07:00")  # ngoài lịch
    xep(conn, "2026-12-01")                                                           # tháng khác
    ds = lich_su_ca(conn, "2026-11-01", "2026-11-30", LUC, 4)
    assert [(d["ngay"], d["id"], d["trang_thai"], d["ca_lich"]) for d in ds] == [
        ("2026-11-28", None, "chua_vao", "Sáng 06:00–12:00"),
        ("2026-11-29", co_ca, "hop_le", "Sáng 06:00–12:00"),
        ("2026-11-29", ngoai, "hop_le", None)]


def test_hai_ca_mot_ngay_ca_dau_thieu_ra_ca_sau_van_chua_vao():
    """F-01: một lần Vào chưa Ra chỉ ghép với 1 ca (ca bắt đầu gần giờ vào nhất), ca sau vẫn là chưa Vào."""
    conn = tao_db()
    conn.execute("INSERT INTO ca_mau (id, ten, gio_bat_dau, gio_ket_thuc) VALUES (2, 'Tối', '18:00', '22:00')")
    xep(conn, "2026-12-03")
    toi = xep(conn, "2026-12-03", ca_mau=2)
    sang = vao_ca(conn, 1, "2026-12-03T06:00:00+07:00")  # Vào ca Sáng, quên Ra; ca Tối không bấm gì
    the = ca_thieu_check(conn, LUC, 4)
    assert [(d["id"], d["ca_lich"], d["trang_thai"], d["gio_ra"]) for d in the] == [
        (sang, "Sáng 06:00–12:00", "hop_le", None),        # Thiếu Ra
        (None, "Tối 18:00–22:00", "chua_vao", None)]        # Chưa Vào
    assert the[1]["lich_ca_id"] == toi
    # Nhập giờ cho ca Tối: giờ vào gần ca Sáng hơn thì bị chặn (bản ghi sẽ thuộc ca Sáng), đúng giờ ca Tối thì được
    assert "gần giờ bắt đầu ca này" in bi_chan(nhap_cong_ca_lich, conn, toi, "2026-12-03T08:00", "2026-12-03T19:00",
                                               "x", "a", LUC)
    # Ca Sáng chưa Ra vẫn bị coi là kéo dài tới bây giờ (luật không trùng giờ) -> câu báo chỉ tới lượt đó (R-05):
    # nhập giờ Ra cho lượt Sáng trước rồi mới nhập ca Tối
    assert "Lượt vào 06:00 03/12 chưa Ra đang phủ giờ ca này" in bi_chan(
        nhap_cong_ca_lich, conn, toi, "2026-12-03T18:05", "2026-12-03T22:00", "x", "a", LUC)
    sua_ca(conn, sang, "2026-12-03T06:00", "2026-12-03T12:00", "Quên bấm Ra", "a", LUC)
    nhap_cong_ca_lich(conn, toi, "2026-12-03T18:05", "2026-12-03T22:00", "Quên bấm", "a", LUC)
    assert ca_thieu_check(conn, LUC, 4) == []


def test_lich_su_ca_ghep_ban_ghi_da_huy_khong_lap_dong():
    """F-02: ca lịch chỉ có bản ghi đã hủy -> Lịch sử ca hiện 1 dòng (dòng đã hủy, gắn chua_vao),
    còn card ca thiếu vẫn tính là chưa Vào."""
    conn = tao_db()
    lich = xep(conn, "2026-11-28")
    huy = vao_ca(conn, 1, "2026-11-28T06:05:00+07:00", "2026-11-28T12:00:00+07:00")
    huy_ca(conn, huy, "Chấm nhầm người", "a", LUC)
    ds = lich_su_ca(conn, "2026-11-01", "2026-11-30", LUC, 4)
    assert [(d["id"], d["trang_thai"], d["ca_lich"], d.get("chua_vao"), d.get("lich_ca_id")) for d in ds] == [
        (huy, "da_huy", "Sáng 06:00–12:00", True, lich)]
    assert [(d["lich_ca_id"], d["trang_thai"]) for d in ca_thieu_check(conn, LUC, 4)] == [(lich, "chua_vao")]
    # Nhập giờ từ dòng đó: thành bản ghi hợp lệ, dòng đã hủy còn đó nhưng không gắn chua_vao nữa, không lặp dòng
    moi = nhap_cong_ca_lich(conn, lich, "2026-11-28T06:10", "2026-11-28T12:00", "Nhập lại đúng người", "a", LUC)
    ds = lich_su_ca(conn, "2026-11-01", "2026-11-30", LUC, 4)
    assert [(d["id"], d["trang_thai"], d.get("chua_vao")) for d in ds] == [(huy, "da_huy", None), (moi, "hop_le", None)]
    assert ca_thieu_check(conn, LUC, 4) == []


def test_nhap_cong_ca_lich_dung_gio_thuc_te_va_ghi_lich_su():
    conn = tao_db()
    lich = xep(conn, "2026-12-04")
    ca = nhap_cong_ca_lich(conn, lich, "2026-12-04T06:40", "2026-12-04T11:30", "Quên bấm, đã hỏi lại", "admin01", LUC)
    r = conn.execute("SELECT * FROM ca_lam WHERE id = ?", (ca,)).fetchone()
    # Giờ công là giờ nhập vào, không phải giờ lịch 06:00–12:00
    assert (r["gio_vao"], r["gio_ra"], r["nguon"]) == ("2026-12-04T06:40:00+07:00", "2026-12-04T11:30:00+07:00", "sua_tay")
    ls = lich_su(conn, ca)[0]
    assert ls["gia_tri_cu"] == "(chưa có)" and ls["nguoi_sua"] == "admin01" and ls["ly_do"] == "Quên bấm, đã hỏi lại"
    assert ca_chua_vao(conn, LUC) == []
    assert "đã có giờ chấm công" in bi_chan(nhap_cong_ca_lich, conn, lich, "2026-12-04T07:00", "2026-12-04T08:00", "x", "a", LUC)


def test_nhap_cong_ca_lich_bi_chan():
    conn = tao_db()
    lich = xep(conn, "2026-12-04")
    nhap = lambda vao, ra, ly_do="x", luc=LUC, lc=lich: nhap_cong_ca_lich(conn, lc, vao, ra, ly_do, "a", luc)
    assert "Lý do" in bi_chan(nhap, "2026-12-04T06:00", "2026-12-04T12:00", " ")
    assert "cả giờ vào và giờ ra" in bi_chan(nhap, "2026-12-04T06:00", None)
    assert "giao với ca" in bi_chan(nhap, "2026-12-03T06:00", "2026-12-03T12:00")   # khác ngày ca
    assert "giao với ca" in bi_chan(nhap, "2026-12-04T13:00", "2026-12-04T15:00")   # không chạm giờ ca
    assert "chưa kết thúc" in bi_chan(nhap, "2026-12-04T06:00", "2026-12-04T09:00", "x", thoi_diem("2026-12-04", "10:00"))
    assert "Không tìm thấy" in bi_chan(nhap, "2026-12-04T06:00", "2026-12-04T12:00", "x", LUC, 999)
    assert "nghỉ việc" in bi_chan(nhap, "2026-12-04T06:00", "2026-12-04T12:00", "x", LUC, xep(conn, "2026-12-04", nv=2))
    assert conn.execute("SELECT COUNT(*) FROM ca_lam").fetchone()[0] == 0


def db_hai_ca(ca_sau=("Chiều", "12:00", "18:00")):
    """DB tạm: Lan có ca Sáng 06–12 và một ca sau cùng ngày 03/12, đơn giá 20.000đ/giờ."""
    conn = tao_db()
    conn.execute("INSERT INTO ca_mau (id, ten, gio_bat_dau, gio_ket_thuc) VALUES (2, ?, ?, ?)", ca_sau)
    conn.execute("INSERT INTO don_gia (nhan_vien_id, gia_gio, ap_dung_tu) VALUES (1, 20000, '2026-01-01')")
    xep(conn, "2026-12-03")
    xep(conn, "2026-12-03", ca_mau=2)
    return conn


def gio_luong(conn):
    lan = [d for d in bang_luong_thang(conn, "2026-12-01", "2026-12-31")["nhan_vien"] if d["id"] == 1][0]
    return lan["so_ca"], lan["gio_cong"]


def dong(conn, ca_id):
    return [d for d in lich_su_ca(conn, "2026-12-01", "2026-12-31", LUC, 4) if d["id"] == ca_id][0]


def test_th4_xac_nhan_gio_ra_luu_dau_vet_va_tinh_phan_vuot():
    conn = db_hai_ca()
    ca = vao_ca(conn, 1, "2026-12-03T06:00:00+07:00", "2026-12-03T18:15:00+07:00")
    d = dong(conn, ca)
    assert d["ca_lich"] == "Sáng 06:00–12:00 + Chiều 12:00–18:00"
    assert (d["can_xac_nhan_ra"], d["da_xac_nhan_ra"], d["phut_vuot_lich"]) == (True, False, 15)
    assert gio_luong(conn) == (2, 12)                       # 15 phút vượt chưa tính
    assert "Lý do" in bi_chan(xac_nhan_ra, conn, ca, "  ", "a", LUC)
    xac_nhan_ra(conn, ca, "Đã hỏi Lan, dọn quầy tới 18:15", "admin01", LUC)
    r = conn.execute("SELECT * FROM ca_lam WHERE id = ?", (ca,)).fetchone()
    assert (r["ra_xac_nhan"], r["nguoi_xac_nhan_ra"], r["thoi_diem_xac_nhan_ra"], r["ly_do_xac_nhan_ra"]) == (
        "2026-12-03T18:15:00+07:00", "admin01", LUC.isoformat(), "Đã hỏi Lan, dọn quầy tới 18:15")
    ls = lich_su(conn, ca)[0]
    assert ls["gia_tri_moi"].endswith("đã xác nhận giờ Ra") and ls["nguoi_sua"] == "admin01"
    d = dong(conn, ca)
    assert (d["can_xac_nhan_ra"], d["da_xac_nhan_ra"]) == (False, True)
    assert gio_luong(conn) == (2, 12.25)                    # sau xác nhận tính cả 15 phút
    assert "đã được xác nhận" in bi_chan(xac_nhan_ra, conn, ca, "x", "a", LUC)


def test_xac_nhan_gio_ra_bi_chan_khi_khong_can():
    conn = db_hai_ca()
    du = vao_ca(conn, 1, "2026-12-03T06:00:00+07:00", "2026-12-03T18:00:00+07:00")
    assert "không cần xác nhận" in bi_chan(xac_nhan_ra, conn, du, "x", "a", LUC)
    assert dong(conn, du)["can_xac_nhan_ra"] is False
    mo = vao_ca(conn, 1, "2026-12-04T06:00:00+07:00")      # chưa Ra
    assert "chưa có giờ Ra" in bi_chan(xac_nhan_ra, conn, mo, "x", "a", LUC)
    huy_ca(conn, du, "Chấm nhầm", "a", LUC)
    assert "đã hủy" in bi_chan(xac_nhan_ra, conn, du, "x", "a", LUC)


def test_th5_sua_gio_ra_sau_xac_nhan_thi_cho_xac_nhan_lai():
    conn = db_hai_ca()
    ca = vao_ca(conn, 1, "2026-12-03T06:00:00+07:00", "2026-12-03T18:15:00+07:00")
    xac_nhan_ra(conn, ca, "Đã hỏi lại", "admin01", LUC)
    assert gio_luong(conn) == (2, 12.25)
    sua_ca(conn, ca, "2026-12-03T06:00", "2026-12-03T18:30", "Lan báo ra 18:30", "admin01", LUC)
    r = conn.execute("SELECT * FROM ca_lam WHERE id = ?", (ca,)).fetchone()
    assert (r["ra_xac_nhan"], r["nguoi_xac_nhan_ra"], r["thoi_diem_xac_nhan_ra"], r["ly_do_xac_nhan_ra"]) == (None,) * 4
    d = dong(conn, ca)
    assert (d["can_xac_nhan_ra"], d["da_xac_nhan_ra"], d["phut_vuot_lich"]) == (True, False, 30)
    assert gio_luong(conn) == (2, 12)                       # phần vượt lại chờ xác nhận
    assert "hủy xác nhận" in lich_su(conn, ca)[0]["gia_tri_cu"]
    xac_nhan_ra(conn, ca, "Xác nhận lại 18:30", "admin01", LUC)
    assert gio_luong(conn) == (2, 12.5)


def test_th2_khoang_nghi_cho_xac_nhan_ca_sau_chua_vao_den_khi_xac_nhan():
    conn = db_hai_ca(("Tối", "18:00", "22:00"))
    ca = vao_ca(conn, 1, "2026-12-03T06:00:00+07:00", "2026-12-03T22:00:00+07:00")
    d = dong(conn, ca)
    assert (d["ca_lich"], d["can_xac_nhan_ra"], d["phut_vuot_lich"]) == ("Sáng 06:00–12:00", True, 600)
    assert [x["ca_lich"] for x in ca_chua_vao(conn, LUC)] == ["Tối 18:00–22:00"]
    assert gio_luong(conn) == (1, 6)                        # 12–22 chưa tính
    xac_nhan_ra(conn, ca, "Lan làm cả ca Tối, quên bấm Ra/Vào giữa ca", "admin01", LUC)
    d = dong(conn, ca)
    assert (d["ca_lich"], d["can_xac_nhan_ra"]) == ("Sáng 06:00–12:00 + Tối 18:00–22:00", False)
    assert ca_chua_vao(conn, LUC) == []
    assert len(lich_su_ca(conn, "2026-12-01", "2026-12-31", LUC, 4)) == 1  # 1 dòng, không lặp ca Tối
    assert gio_luong(conn) == (2, 10)                       # khoảng nghỉ 12–18 vẫn không tính


def test_06_14_xac_nhan_lam_them_ca_toi_van_chua_vao():
    """Ca 06–12 + 18–22, chấm 06:00–14:00 (DB tạm). Trước xác nhận: 6 giờ, 12–14 chờ (120 phút), ca Tối "Chưa Vào".
    Sau xác nhận: 8 giờ, ca Tối vẫn "Chưa Vào", không còn chờ xác nhận."""
    conn = db_hai_ca(("Tối", "18:00", "22:00"))
    ca = vao_ca(conn, 1, "2026-12-03T06:00:00+07:00", "2026-12-03T14:00:00+07:00")
    d = dong(conn, ca)
    assert (d["ca_lich"], d["can_xac_nhan_ra"], d["phut_vuot_lich"]) == ("Sáng 06:00–12:00", True, 120)
    assert [x["ca_lich"] for x in ca_chua_vao(conn, LUC)] == ["Tối 18:00–22:00"]
    assert gio_luong(conn) == (1, 6)
    xac_nhan_ra(conn, ca, "Đã hỏi Minh, ở lại làm thêm tới 14:00", "admin01", LUC)
    d = dong(conn, ca)
    assert (d["ca_lich"], d["can_xac_nhan_ra"], d["da_xac_nhan_ra"]) == ("Sáng 06:00–12:00", False, True)
    assert [x["ca_lich"] for x in ca_chua_vao(conn, LUC)] == ["Tối 18:00–22:00"]
    assert gio_luong(conn) == (1, 8)


def dat_nguong_mien(conn, phut, tu="2000-01-01T00:00:00+07:00"):
    """Ngưỡng ra trễ miễn xác nhận có hiệu lực từ `tu` (mặc định: từ rất lâu, áp cho mọi lượt)."""
    conn.execute("UPDATE cai_dat SET gia_tri = ? WHERE khoa = 'phut_mien_xac_nhan_ra'", (phut,))
    conn.execute("INSERT INTO lich_su_nguong (khoa, gia_tri, hieu_luc_tu) VALUES ('phut_mien_xac_nhan_ra', ?, ?)",
                 (phut, tu))


def test_nguong_mien_card_xac_nhan_gio_lam_them():
    """Ngưỡng 15 phút (DB tạm), ca Sáng 06–12 + Tối 18–22.
    Ra 12:10: tự tính, không vào card, không xác nhận được. Ra 12:45: tính 15 phút, chờ 30 phút, nằm trong card;
    xác nhận xong tính đủ 45 phút, rời card nhưng vẫn ở Lịch sử ca. Ra 22:00: không miễn, chỉ tính 6 giờ."""
    conn = db_hai_ca(("Tối", "18:00", "22:00"))
    dat_nguong_mien(conn, 15)
    ca = vao_ca(conn, 1, "2026-12-03T06:00:00+07:00", "2026-12-03T12:10:00+07:00")
    d = dong(conn, ca)
    assert (d["can_xac_nhan_ra"], d["phut_vuot_lich"]) == (False, 0)
    assert ca_cho_xac_nhan_ra(conn, LUC, 4) == []
    assert "không cần xác nhận" in bi_chan(xac_nhan_ra, conn, ca, "x", "a", LUC)
    assert gio_luong(conn) == (1, 6.17)

    sua_ca(conn, ca, "2026-12-03T06:00", "2026-12-03T12:45", "Bấm Ra nhầm giờ", "admin01", LUC)
    d = dong(conn, ca)
    assert (d["can_xac_nhan_ra"], d["phut_vuot_lich"]) == (True, 30)
    assert [x["id"] for x in ca_cho_xac_nhan_ra(conn, LUC, 4)] == [ca]
    assert gio_luong(conn) == (1, 6.25)
    xac_nhan_ra(conn, ca, "Đã hỏi Lan, dọn quầy tới 12:45", "admin01", LUC)
    assert ca_cho_xac_nhan_ra(conn, LUC, 4) == []
    assert dong(conn, ca)["da_xac_nhan_ra"] is True  # vẫn hiện trong Lịch sử ca
    assert gio_luong(conn) == (1, 6.75)

    sua_ca(conn, ca, "2026-12-03T06:00", "2026-12-03T22:00", "Làm tới tối", "admin01", LUC)
    assert dong(conn, ca)["phut_vuot_lich"] == 600
    assert gio_luong(conn) == (1, 6)


def test_luu_nguong_mien_xac_nhan_ra():
    """API Cài đặt: lưu được 0 (tắt), chặn số âm; database cũ chưa có dòng cài đặt thì đọc ra 0 và lưu được (DB file tạm)."""
    import tempfile
    from pathlib import Path

    from fastapi import HTTPException

    import core.db as db
    from controllers.lich_ca import NguongInput, sua_nguong, xem_nguong

    cu_path = db.DB_PATH
    with tempfile.TemporaryDirectory() as thu_muc:
        db.DB_PATH = Path(thu_muc) / "thu.db"
        try:
            db.init_db()
            conn = db.get_connection()
            conn.execute("DELETE FROM cai_dat WHERE khoa = 'phut_mien_xac_nhan_ra'")  # giả database cũ
            conn.commit()
            conn.close()
            assert xem_nguong(1)["phut_mien_xac_nhan_ra"] == 0
            vao = dict(lech_gio_tuan=8, gio_toi_da_ngay=8, phut_tre_cho_phep=10)
            sua_nguong(NguongInput(**vao, phut_mien_xac_nhan_ra=15), 1)
            assert xem_nguong(1)["phut_mien_xac_nhan_ra"] == 15
            assert xem_nguong(1)["phut_tre_cho_phep"] == 10  # ngưỡng đi trễ riêng, không đổi theo
            sua_nguong(NguongInput(**vao, phut_mien_xac_nhan_ra=0), 1)
            assert xem_nguong(1)["phut_mien_xac_nhan_ra"] == 0
            try:
                sua_nguong(NguongInput(**vao, phut_mien_xac_nhan_ra=-1), 1)
                assert False, "phải bị chặn"
            except HTTPException as loi:
                assert loi.status_code == 400
        finally:
            db.DB_PATH = cu_path


def test_init_db_them_cot_xac_nhan_vao_database_cu():
    """Database cũ (ca_lam chưa có cột xác nhận giờ Ra) mở bằng init_db thì được thêm cột, giữ dữ liệu.
    Dùng file tạm, trả DB_PATH về như cũ sau khi chạy (chạy được cả kiểu cũ không có fixture)."""
    import tempfile
    from pathlib import Path

    import core.db as db
    cu_path = db.DB_PATH
    with tempfile.TemporaryDirectory() as thu_muc:
        duong_dan = Path(thu_muc) / "cu.db"
        cu = sqlite3.connect(duong_dan)
        cu.executescript("CREATE TABLE ca_lam (id INTEGER PRIMARY KEY AUTOINCREMENT, nhan_vien_id INTEGER NOT NULL, "
                         "gio_vao TEXT NOT NULL, gio_ra TEXT, nguon TEXT NOT NULL, trang_thai TEXT NOT NULL DEFAULT 'hop_le');"
                         "INSERT INTO ca_lam (nhan_vien_id, gio_vao, gio_ra, nguon) "
                         "VALUES (1, '2026-11-02T06:00:00+07:00', NULL, 'pin');")
        cu.commit()
        cu.close()
        db.DB_PATH = duong_dan
        try:
            db.init_db()
            conn = db.get_connection()
            cot = [r["name"] for r in conn.execute("PRAGMA table_info(ca_lam)")]
            so_dong = conn.execute("SELECT COUNT(*) FROM ca_lam").fetchone()[0]
            conn.close()
        finally:
            db.DB_PATH = cu_path
    assert {"ra_xac_nhan", "nguoi_xac_nhan_ra", "thoi_diem_xac_nhan_ra", "ly_do_xac_nhan_ra"} <= set(cot)
    assert so_dong == 1


if __name__ == "__main__":
    cac_test = [f for ten, f in list(globals().items()) if ten.startswith("test_")]
    for f in cac_test:
        f()
    print(f"OK: {len(cac_test)} bài kiểm tra sửa công đều đạt")
