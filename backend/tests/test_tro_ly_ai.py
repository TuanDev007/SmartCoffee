r"""
Tự kiểm tra trợ lý Moki (cong_cu_ai.py, tro_ly_ai.py). Chạy (trong thư mục backend): .venv\Scripts\python -m pytest tests\test_tro_ly_ai.py  (hoặc: .venv\Scripts\python -m tests.test_tro_ly_ai)
Không cần Ollama: dùng model giả. Không đụng database thật: dùng file DB tạm.
"""

import json
import os
import sqlite3
import tempfile
from datetime import date, datetime

import pytest

from services.ai import cong_cu_ai
from services.ai.cong_cu_ai import LoiTool, chay_tool
from core.db import SCHEMA
from models.lich import VN_TZ
from services.ai.tro_ly_ai import CAU_CHUA_LAM_DUOC, SO_VONG_TOOL, SO_TIN_GUI, TU_MO_HO, _so_la, tra_loi

LUC = datetime(2026, 12, 1, 9, 0, tzinfo=VN_TZ)


def ket_noi(duong_dan):
    conn = sqlite3.connect(duong_dan)
    conn.row_factory = sqlite3.Row
    return conn


def tao_du_lieu(duong_dan):
    conn = ket_noi(duong_dan)
    conn.executescript(SCHEMA)
    conn.executescript("""
        INSERT INTO tai_khoan (id, ten_dang_nhap, mat_khau_hash) VALUES (1, 'chu', 'x');
        INSERT INTO nhan_vien (id, ho_ten, vi_tri, pin_hash, trang_thai, ngay_vao)
            VALUES (1, 'Yến', 'pha_che', 'a', 'dang_lam', '2026-01-01'),
                   (2, 'Cũ', 'phuc_vu', 'b', 'nghi', '2026-01-01');
        INSERT INTO don_gia (nhan_vien_id, gia_gio, ap_dung_tu) VALUES (1, 20000, '2026-01-01'), (2, 30000, '2026-01-01');
        INSERT INTO ho_so_file (nhan_vien_id, loai, ten_goc, ten_luu, ngay_tai_len)
            VALUES (1, 'hop_dong', 'hd.pdf', 'nv01_hd.pdf', '2026-11-01');
        INSERT INTO ca_mau (id, ten, gio_bat_dau, gio_ket_thuc) VALUES (1, 'Sáng', '06:00', '12:00');
        INSERT INTO lich_ca (ngay, ca_mau_id, nhan_vien_id) VALUES ('2026-11-03', 1, 1), ('2026-11-10', 1, 1);
        INSERT INTO ca_lam (nhan_vien_id, gio_vao, gio_ra, nguon, trang_thai) VALUES
            (1, '2026-11-03T06:00:00+07:00', '2026-11-03T12:00:00+07:00', 'pin', 'hop_le'),
            (1, '2026-11-04T06:00:00+07:00', NULL, 'pin', 'hop_le'),
            (1, '2026-11-10T06:25:00+07:00', '2026-11-10T12:00:00+07:00', 'pin', 'hop_le');  -- trễ 25 phút
    """)
    conn.commit()
    conn.close()


@pytest.fixture(autouse=True)
def db_tam(tmp_path, monkeypatch):
    """Mỗi test có DB tạm riêng trong tmp_path (pytest tự dọn); tool đọc DB này thay vì cafe.db.
    Hết test, monkeypatch tự trả lại hàm get_connection cũ."""
    duong_dan = tmp_path / "thu_moki.db"
    tao_du_lieu(duong_dan)
    monkeypatch.setattr(cong_cu_ai, "get_connection", lambda: ket_noi(duong_dan))


def bi_chan(ten, tham_so, tai_khoan_id=1):
    try:
        chay_tool(ten, tham_so, tai_khoan_id)
    except (LoiTool, PermissionError) as loi:
        return str(loi)
    assert False, "phải bị chặn"


# ---------- Tool ----------


def test_cham_cong_theo_ten_khong_dau():
    kq = chay_tool("cham_cong", {"nhan_vien": "yen", "tu_ngay": "2026-11-01", "den_ngay": "2026-11-30"}, 1)
    assert kq["component"] == "ShiftTable"
    assert kq["cho_ai"]["so_ca"] == 3 and kq["cho_ai"]["tong_gio_cac_ca_du_vao_ra"] == 11.58


def test_bang_luong_khop_tinh_tay_va_kiem_tra_quyen():
    kq = chay_tool("bang_luong", {"thang": "2026-11"}, 1)
    assert kq["cho_ai"]["tong_tien"] == round((6 + 335 / 60) * 20000)  # 06:00–12:00 + 06:25–12:00 x 20.000đ
    assert "chủ quán" in bi_chan("bang_luong", {"thang": "2026-11"}, None)
    assert "chủ quán" in bi_chan("bang_luong", {"thang": "2026-11"}, 99)  # tài khoản không tồn tại


def test_ca_chua_ra_va_danh_sach_nhan_vien():
    assert chay_tool("ca_chua_ra", {}, 1)["cho_ai"]["so_ca"] == 1
    so_nguoi = lambda tham_so: chay_tool("danh_sach_nhan_vien", tham_so, 1)["cho_ai"]["tom_tat"]["so_nguoi"]
    assert so_nguoi({}) == 1 and so_nguoi({"trang_thai": "tat_ca"}) == 2
    # Lọc vị trí do code làm (lần chạy thật: Moki tự lọc bảng, nói "Việt làm thu ngân" là sai)
    assert so_nguoi({"vi_tri": "phuc_vu"}) == 0 and so_nguoi({"vi_tri": "pha_che"}) == 1
    # vi_tri lạ (model điền bừa) thì lấy mọi vị trí + báo lại, không bỏ cuộc; nhận cả "Pha chế" có dấu
    kq = chay_tool("danh_sach_nhan_vien", {"vi_tri": "Lan", "trang_thai": "tat_ca"}, 1)["cho_ai"]
    assert kq["tom_tat"]["so_nguoi"] == 2 and "MỌI vị trí" in kq["luu_y"]
    assert so_nguoi({"vi_tri": "Pha chế"}) == 1
    # Hỏi một người: lọc theo tên (không dấu cũng được), lấy cả người đã nghỉ
    assert chay_tool("danh_sach_nhan_vien", {"nhan_vien": "cu"}, 1)["data"][0]["ho_ten"] == "Cũ"
    tt = chay_tool("danh_sach_nhan_vien", {"trang_thai": "tat_ca"}, 1)["cho_ai"]["tom_tat"]
    assert tt["so_nguoi_theo_vi_tri"] == {"Pha chế": 1, "Phục vụ": 1}
    assert tt["don_gia_cao_nhat"] == {"gia_gio": 30000, "ai": ["Cũ"]}
    # Nhiều người cùng ngày vào sớm nhất thì phải nêu đủ cả hai
    assert tt["lam_lau_nhat_vao_som_nhat"] == {"ngay_vao": "2026-01-01", "ai": ["Yến", "Cũ"]}
    # Hồ sơ: chỉ tên mục còn thiếu, không có SĐT / CCCD / số tài khoản trong dữ liệu gửi AI
    assert tt["ho_so_chua_du"][0]["thieu"] and '"so_cccd"' not in json.dumps(tt)
    # File hồ sơ: đếm theo loại, tách riêng với mục chữ còn thiếu; không đưa tên file cho AI
    assert tt["chua_nhap_so_cccd"] == ["Yến", "Cũ"] and tt["da_nhap_so_cccd"] == []  # ô Số CCCD còn trống (chỉ tên người, không có số)
    f = tt["file_ho_so_pdf_anh"]
    assert f["chua_co_file_hop_dong_lao_dong"] == ["Cũ"] and f["chua_co_file_cccd_cong_chung"] == ["Yến", "Cũ"]
    assert f["tong_so_file_theo_loai"] == {"CCCD công chứng": 0, "Hợp đồng lao động": 1, "Khác": 0}
    nv = chay_tool("danh_sach_nhan_vien", {"nhan_vien": "Yến"}, 1)["cho_ai"]["nhan_vien"][0]
    assert nv["file_ho_so"] == {"CCCD công chứng": 0, "Hợp đồng lao động": 1, "Khác": 0} and "hd.pdf" not in json.dumps(nv)


def test_ten_vi_tri_trong_o_nhan_vien_thi_loc_theo_vi_tri():
    # Lần chạy thật: "Thu ngân đơn giá bao nhiêu?" -> model gửi nhan_vien="Thu ngân", tool báo không có người này
    kq = chay_tool("danh_sach_nhan_vien", {"nhan_vien": "Pha chế", "trang_thai": "dang_lam"}, 1)["cho_ai"]
    assert [(x["ho_ten"], x["gia_gio"]) for x in kq["nhan_vien"]] == [("Yến", 20000)]
    assert "là vị trí" in kq["luu_y"] and "Pha chế" in kq["luu_y"]
    kq = chay_tool("danh_sach_nhan_vien", {"nhan_vien": "thu ngan"}, 1)["cho_ai"]  # quán thử chưa có thu ngân
    assert kq["tom_tat"]["so_nguoi"] == 0 and "Thu ngân" in kq["luu_y"]
    # nhan_vien là vị trí nhưng vi_tri lại là vị trí khác: không tự đoán, vẫn báo không có người
    assert "Không có nhân viên" in bi_chan("danh_sach_nhan_vien", {"nhan_vien": "Thu ngân", "vi_tri": "pha_che"})
    # Có người tên trùng vị trí thì vẫn ưu tiên tìm theo tên
    conn = cong_cu_ai.get_connection()
    try:
        conn.execute("INSERT INTO nhan_vien (id, ho_ten, vi_tri, pin_hash, trang_thai, ngay_vao) "
                     "VALUES (9, 'Thu Ngân', 'phuc_vu', 'c', 'dang_lam', '2026-02-01')")
        conn.commit()
        kq = chay_tool("danh_sach_nhan_vien", {"nhan_vien": "Thu ngân"}, 1)["cho_ai"]
        assert [x["ho_ten"] for x in kq["nhan_vien"]] == ["Thu Ngân"] and "luu_y" not in kq
    finally:  # chạy kiểu cũ dùng chung 1 DB nên phải xóa lại
        conn.execute("DELETE FROM nhan_vien WHERE id = 9")
        conn.commit()
        conn.close()


def test_hoi_don_gia_theo_vi_tri_khong_bao_loi():
    # Model gửi y như lần chạy thật; Moki nhận danh sách theo vị trí thay vì lỗi "không có nhân viên"
    for cau, vi_tri, so_nguoi in [("Thu ngân đơn giá bao nhiêu?", "Thu ngân", 0), ("Pha chế đơn giá bao nhiêu?", "Pha chế", 1)]:
        model = ModelGia([goi_tool("danh_sach_nhan_vien", nhan_vien=vi_tri, trang_thai="dang_lam"), {"content": "Dạ."}])
        su_kien = chay(model, cau)
        tin_tool = json.loads(model.da_gui[1][0][-1]["content"])
        assert "loi" not in tin_tool and tin_tool["tom_tat"]["so_nguoi"] == so_nguoi, cau
        assert su_kien[-1]["workspace"]["component"] == "EmployeeTable"


def test_tham_so_sai_va_tool_la_bi_chan():
    assert "YYYY-MM" in bi_chan("tong_gio_cong", {"thang": "tháng 11"})
    assert "thiếu tham số" in bi_chan("cham_cong", {"tu_ngay": "2026-11-01"})
    assert "Không có nhân viên" in bi_chan("cham_cong", {"nhan_vien": "Bảo", "tu_ngay": "2026-11-01",
                                                         "den_ngay": "2026-11-02"})
    assert "Không có tool" in bi_chan("xoa_du_lieu", {})
    # kiem_tra_lich: code tự tính tuần, model chỉ cần nói tuan_nay / tuan_truoc
    tuan_nay = chay_tool("kiem_tra_lich", {"tuan": "tuan_nay"}, 1)["cho_ai"]["tu_ngay"]
    tuan_truoc = chay_tool("kiem_tra_lich", {"tuan": "tuan_truoc"}, 1)["cho_ai"]["tu_ngay"]
    assert (date.fromisoformat(tuan_nay) - date.fromisoformat(tuan_truoc)).days == 7
    assert chay_tool("kiem_tra_lich", {"tuan": "2026-11-05"}, 1)["cho_ai"]["tu_ngay"] == "2026-11-02"
    assert "YYYY-MM-DD" in bi_chan("kiem_tra_lich", {"tuan": "tuần sau nữa"})
    # Tham số lạ model gửi thừa thì bỏ qua, không lỗi, nhưng báo lại cho model và không ghi vào tham_so đã dùng
    kq = chay_tool("tong_gio_cong", {"thang": "2026-11", "la": 1}, 1)
    assert kq["component"] == "HoursChart" and kq["tham_so"] == {"thang": "2026-11"}
    assert "KHÔNG lọc theo" in kq["cho_ai"]["luu_y"] and "la" in kq["cho_ai"]["luu_y"]
    assert "luu_y" not in chay_tool("tong_gio_cong", {"thang": "2026-11"}, 1)["cho_ai"]


def test_tom_tat_tinh_san_cho_moki():
    # Model 8B hay cộng / xếp hạng sai nên code tính sẵn top 3 và danh sách cần chú ý
    tt = chay_tool("tong_gio_cong", {"thang": "2026-11"}, 1)["cho_ai"]["tom_tat"]
    assert tt["top3_theo_lich"] == [{"ho_ten": "Yến", "gio_theo_lich": 12.0}]
    assert tt["top3_da_lam"] == [{"ho_ten": "Yến", "gio_da_lam": 11.6}]
    assert tt["cham_cong_ngoai_lich"] == [{"ho_ten": "Yến", "ngoai_lich": 1}]  # ca 04/11 không có lịch
    assert tt["co_ca_ma_khong_bam_vao_ca"] == []
    tt = chay_tool("bang_luong", {"thang": "2026-11"}, 1)["cho_ai"]["tom_tat"]
    assert tt["di_tre"] == [{"ho_ten": "Yến", "so_lan_tre": 1}]  # ca 10/11 trễ 25 phút
    assert tt["tong_so_lan_tre"] == 1


def test_ca_chua_vao_khac_ca_chua_ra_va_loc_theo_ngay():
    # Yến có lịch Sáng 05/11 mà không chấm công -> chưa Vào; ca 04/11 đã Vào chưa Ra là loại khác
    conn = cong_cu_ai.get_connection()
    try:
        conn.execute("INSERT INTO lich_ca (id, ngay, ca_mau_id, nhan_vien_id) VALUES (99, '2026-11-05', 1, 1)")
        conn.commit()
        kq = chay_tool("ca_chua_vao", {}, 1)
        assert kq["component"] == "ShiftTable" and kq["cho_ai"]["so_ca"] == 1
        assert kq["data"][0]["trang_thai"] == "Chưa Vào ca" and kq["data"][0]["ngay"] == "2026-11-05"
        assert kq["data"][0]["ca_lich"].startswith("05/11 Sáng")
        mot_ngay = lambda ngay: chay_tool("ca_chua_vao", {"tu_ngay": ngay, "den_ngay": ngay}, 1)["cho_ai"]["so_ca"]
        assert mot_ngay("2026-11-05") == 1 and mot_ngay("2026-11-04") == 0
        assert "cần cả" in bi_chan("ca_chua_vao", {"tu_ngay": "2026-11-05"})
        # ca_chua_ra chỉ có ca đã Vào chưa Ra (04/11), không lẫn ca chưa Vào
        ra = chay_tool("ca_chua_ra", {}, 1)
        assert ra["cho_ai"]["so_ca"] == 1 and ra["data"][0]["trang_thai"] == "Thiếu Ra ca"
        # Vòng lặp: model gọi đúng tool theo ngày, không lỗi
        model = ModelGia([goi_tool("ca_chua_vao", tu_ngay="2026-11-05", den_ngay="2026-11-05"), {"content": "Dạ."}])
        su_kien = chay(model, "Ngày 05/11 có ai có lịch mà chưa bấm Vào không?")
        assert "loi" not in json.loads(model.da_gui[1][0][-1]["content"])
        assert su_kien[-1]["workspace"]["tool"] == "ca_chua_vao"
    finally:  # chạy kiểu cũ dùng chung 1 DB nên phải xóa lại
        conn.execute("DELETE FROM lich_ca WHERE id = 99")
        conn.commit()
        conn.close()


def test_ca_chua_ra_loc_theo_ngay():
    # Lần chạy thật: hỏi "tháng 12" mà tool trả cả ca tháng 11 -> Moki nói sai số
    ngay = lambda tu, den: chay_tool("ca_chua_ra", {"tu_ngay": tu, "den_ngay": den}, 1)
    assert ngay("2026-11-01", "2026-11-30")["cho_ai"]["so_ca"] == 1  # ca 04/11 chưa Ra ca
    kq = ngay("2026-12-01", "2026-12-31")
    assert kq["cho_ai"]["so_ca"] == 0 and kq["tham_so"] == {"tu_ngay": "2026-12-01", "den_ngay": "2026-12-31"}
    assert "cần cả" in bi_chan("ca_chua_ra", {"tu_ngay": "2026-12-01"})


def test_di_tre_theo_khoang_ngay():
    # Ca 10/11 vào 06:25, trễ 25 phút (quá 10 phút cho phép); ca 03/11 đúng giờ
    kq = chay_tool("di_tre", {"tu_ngay": "2026-11-01", "den_ngay": "2026-11-30"}, 1)
    assert kq["component"] == "ShiftTable"
    assert kq["cho_ai"]["so_lan_tre"] == 1 and kq["cho_ai"]["so_lan_theo_nguoi"] == {"Yến": 1}
    assert kq["data"][0]["trang_thai"] == "Trễ 25 phút" and kq["data"][0]["ca_lich"] == "Sáng"
    # Khoảng không chứa ngày 10/11 thì không có ai trễ
    assert chay_tool("di_tre", {"tu_ngay": "2026-11-01", "den_ngay": "2026-11-09"}, 1)["cho_ai"]["so_lan_tre"] == 0
    assert "den_ngay phải sau" in bi_chan("di_tre", {"tu_ngay": "2026-11-30", "den_ngay": "2026-11-01"})


# ---------- Vòng lặp tool với model giả ----------


class ModelGia:
    """Trả lần lượt các câu trả lời soạn sẵn; ghi lại những gì được gửi lên."""

    def __init__(self, cac_luot):
        self.cac_luot, self.da_gui = list(cac_luot), []

    def __call__(self, messages, tools):
        self.da_gui.append((list(messages), tools))
        luot = self.cac_luot.pop(0) if self.cac_luot else {"content": "Dạ."}
        yield luot


def goi_tool(ten, **tham_so):
    return {"tool_calls": [{"function": {"name": ten, "arguments": tham_so}}]}


def chay(model, cau_hoi="Tổng lương tháng 11?"):
    return list(tra_loi([{"role": "user", "content": cau_hoi}], 1, LUC, goi_llm=model))


def test_goi_tool_roi_tra_loi_bang_so_cua_tool():
    model = ModelGia([goi_tool("bang_luong", thang="2026-11"), {"content": "Dạ, tổng lương là 120.000 đ."}])
    su_kien = chay(model)
    loai = [s["loai"] for s in su_kien]
    assert loai == ["dang_goi", "workspace", "chu", "xong"]
    assert su_kien[1]["workspace"]["component"] == "PayrollTable"
    xong = su_kien[-1]
    assert xong["workspace"] == {"tool": "bang_luong", "tham_so": {"thang": "2026-11"}, "component": "PayrollTable"}
    # Lần gọi thứ 2, model nhận kết quả tool có đúng con số
    tin_tool = model.da_gui[1][0][-1]
    assert tin_tool["role"] == "tool" and json.loads(tin_tool["content"])["tong_tien"] == round((6 + 335 / 60) * 20000)


def test_dung_sau_so_vong_toi_da():
    model = ModelGia([goi_tool("ca_chua_ra")] * 10)
    chay(model)
    assert len(model.da_gui) == SO_VONG_TOOL + 1
    assert model.da_gui[-1][1] is None  # vòng cuối không gửi tool -> buộc trả lời bằng chữ


def test_tool_loi_thi_bao_lai_model_va_khong_co_workspace():
    model = ModelGia([goi_tool("tong_gio_cong", thang="11/2026"), {"content": "Dạ, tháng chưa đúng."}])
    su_kien = chay(model)
    assert "loi" in json.loads(model.da_gui[1][0][-1]["content"])
    assert su_kien[-1]["workspace"] is None


def test_loi_dan_co_ngay_hom_nay_va_chi_gui_cau_hoi_trong_20_tin():
    model = ModelGia([{"content": "Dạ."}])
    lich_su = [{"role": "user" if i % 2 == 0 else "assistant", "content": f"tin {i}"} for i in range(31)]
    list(tra_loi(lich_su, 1, LUC, goi_llm=model))
    gui = model.da_gui[0][0]
    assert "2026-12-01" in gui[0]["content"] and "Moki" in gui[0]["content"]
    # 20 tin gần nhất là tin 11..30: gộp thành 1 tin gồm 9 câu hỏi cũ (tin chẵn 12..28) + câu hiện tại
    assert len(gui) == 2 and gui[1]["role"] == "user"
    noi = gui[1]["content"]
    assert "- tin 12" in noi and "- tin 10" not in noi and "tin 11" not in noi  # không có câu trả lời cũ
    assert noi.endswith("Câu hỏi hiện tại (chỉ trả lời câu này): tin 30")


def test_bia_so_khong_goi_tool_thi_bi_nhac_va_khong_lo_so_bia():
    # Lần chạy thật: qwen3 trả "12.340.000 đ" mà không gọi tool. Code phải giữ lại, nhắc, rồi gọi tool.
    model = ModelGia([{"content": "Tổng lương tháng 11 là 12.340.000 đ."},
                      goi_tool("bang_luong", thang="2026-11"),
                      {"content": "Dạ, tổng lương tháng 11 là 120.000 đ."}])
    su_kien = chay(model)
    chu = "".join(s["noi_dung"] for s in su_kien if s["loai"] == "chu")
    assert "12.340.000" not in chu and "120.000" in chu
    assert any("chưa gọi tool" in m["content"] for m in model.da_gui[1][0] if m["role"] == "system")


def test_van_bia_sau_khi_nhac_thi_thay_bang_cau_an_toan():
    model = ModelGia([{"content": "Là 5.000.000 đ."}, {"content": "Là 7.000.000 đ."}])
    su_kien = chay(model)
    assert su_kien[-1]["noi_dung"].startswith("Dạ, em chưa lấy được số liệu")
    assert not any("000" in s["noi_dung"] for s in su_kien if s["loai"] == "chu")


def test_so_co_trong_cau_hoi_thi_khong_bi_coi_la_bia():
    tra_loi_ngoai = {"content": "Dạ, phiên bản này chưa có dữ liệu doanh thu tháng 11."}
    model = ModelGia([tra_loi_ngoai, tra_loi_ngoai])
    su_kien = chay(model, "Doanh thu tháng 11 bao nhiêu?")
    assert len(model.da_gui) == 2 and "doanh thu tháng 11" in su_kien[-1]["noi_dung"]
    assert sum(s["loai"] == "chu" for s in su_kien) == 1  # câu đầu bị giữ lại, chỉ gửi 1 lần


def test_so_viet_co_dau_cham_van_khop_cau_hoi():
    # Lần chạy thật: hỏi "25000/giờ", Moki trả lời "25.000 đ" -> trước đây bị coi là số bịa
    assert not _so_la("Đơn giá 25.000 đ/giờ.", "giờ công 25000/giờ")
    assert _so_la("Tổng lương tháng 11 là 12.340.000 đ.", "Tổng lương tháng 11?")


def test_tra_loi_khong_so_ma_chua_goi_tool_cung_bi_nhac():
    # Lần chạy thật: "Không có ai quên bấm ra ca" mà không gọi tool (thật ra có 4 ca)
    model = ModelGia([{"content": "Không có ai quên bấm ra ca."}, goi_tool("ca_chua_ra"),
                      {"content": "Dạ, có 1 ca chưa bấm Ra ca."}])
    su_kien = chay(model, "Có ai quên bấm ra ca không?")
    chu = "".join(s["noi_dung"] for s in su_kien if s["loai"] == "chu")
    assert "Không có ai" not in chu and su_kien[-1]["workspace"]["tool"] == "ca_chua_ra"


def test_noi_da_them_thi_bi_thay_ca_cau():
    # Lần chạy thật: "thêm nhân viên Tuấn" -> Moki gọi danh_sach_nhan_vien rồi nói "Em đã thêm" (không có thật)
    model = ModelGia([goi_tool("danh_sach_nhan_vien"), {"content": "Em đã thêm nhân viên Tuấn vào danh sách."}])
    su_kien = chay(model, "Thêm nhân viên Tuấn cho tôi")
    assert {"loai": "thay_chu", "noi_dung": CAU_CHUA_LAM_DUOC} in su_kien
    assert su_kien[-1]["noi_dung"] == CAU_CHUA_LAM_DUOC  # câu lưu vào lịch sử cũng là câu đã thay
    # Nói về ca "đã hủy" có thật trong dữ liệu thì không bị chặn
    # Lần chạy thật: "Em xin thêm nhân viên tên Tuấn..." (nghe như đã làm) cũng bị thay
    xin_them = {"content": "Em xin thêm nhân viên tên Tuấn, vị trí Phục vụ."}
    su_kien = chay(ModelGia([xin_them, xin_them]), "Thêm Tuấn")  # lần 1 bị giữ lại + nhắc, lần 2 vẫn nói vậy
    assert su_kien[-1]["noi_dung"] == CAU_CHUA_LAM_DUOC
    model = ModelGia([goi_tool("ca_chua_ra"), {"content": "Có 1 ca đã hủy và 1 ca chưa Ra ca."}])
    assert not any(s["loai"] == "thay_chu" for s in chay(model))


def test_cccd_khong_ro_thi_hoi_lai_roi_ghep_cau_dap():
    hoi_lai = TU_MO_HO[0]["hoi_lai"]
    # Lần chạy thật: "không có ai nộp cccd à" -> Moki hiểu là số CCCD. Giờ code hỏi lại, không gọi model
    model = ModelGia([])
    su_kien = chay(model, "Vậy là không có ai nộp cccd à")
    assert su_kien[-1]["noi_dung"] == hoi_lai and model.da_gui == []
    # Nói rõ "số CCCD" hoặc "file / công chứng" thì không hỏi lại
    for cau in ["Ai chưa nhập số CCCD?", "Lan có file CCCD chưa?", "Ai có CCCD công chứng?"]:
        model = ModelGia([goi_tool("danh_sach_nhan_vien"), {"content": "Dạ."}])
        chay(model, cau)
        assert model.da_gui, cau
    # Đáp "file" -> model nhận câu hỏi gốc ghép với câu đáp
    model = ModelGia([goi_tool("danh_sach_nhan_vien"), {"content": "Chưa ai có file CCCD công chứng."}])
    lich_su = [{"role": "user", "content": "ai nộp cccd"}, {"role": "assistant", "content": hoi_lai},
               {"role": "user", "content": "file"}]
    list(tra_loi(lich_su, 1, LUC, goi_llm=model))
    assert model.da_gui[0][0][1]["content"] == "Ai đã có, ai chưa có file CCCD công chứng trong hồ sơ?"
    # Đáp "số" (không có chữ "cccd" đi kèm) cũng không bị hỏi lại lần nữa (lần chạy thật bị hỏi lại)
    model = ModelGia([goi_tool("danh_sach_nhan_vien"), {"content": "Dạ."}])
    lich_su[-1] = {"role": "user", "content": "số"}
    list(tra_loi(lich_su, 1, LUC, goi_llm=model))
    assert model.da_gui[0][0][1]["content"] == "Ai đã nhập, ai chưa nhập số CCCD trong hồ sơ?"
    # Đáp khác thì ghép câu gốc + câu đáp
    model = ModelGia([goi_tool("danh_sach_nhan_vien"), {"content": "Dạ."}])
    lich_su[-1] = {"role": "user", "content": "cái gì cũng được"}
    list(tra_loi(lich_su, 1, LUC, goi_llm=model))
    gui = model.da_gui[0][0][1]["content"]
    assert gui.startswith("ai nộp cccd") and 'Anh/chị đáp: "cái gì cũng được"' in gui


def test_luat_hoi_lai_luong_nghi_giay_to():
    def gui_moki(lich_su):  # câu gửi cho model; None nếu code hỏi lại luôn (không gọi model)
        model = ModelGia([goi_tool("danh_sach_nhan_vien"), {"content": "Dạ."}])
        su_kien = list(tra_loi(lich_su, 1, LUC, goi_llm=model))
        return model.da_gui[0][0][1]["content"] if model.da_gui else su_kien[-1]
    hoi = lambda cau: [{"role": "user", "content": cau}]
    # Câu mơ hồ -> hỏi lại, có cờ hoi_lai để lưu vào database
    for cau, luat in [("Lương của Lan bao nhiêu?", 1), ("Ai nghỉ?", 2), ("Lan có đủ giấy tờ chưa?", 3)]:
        assert gui_moki(hoi(cau)) == {"loai": "xong", "noi_dung": TU_MO_HO[luat]["hoi_lai"],
                                      "workspace": None, "hoi_lai": True}, cau
    # Câu đã rõ -> không hỏi lại (đo thật: các câu này trả lời đúng)
    for cau in ["Tổng lương tháng 11 bao nhiêu?", "Bảng lương tháng này", "Đơn giá giờ cao nhất là ai?",
                "Ai đã nghỉ việc?", "Tuần này ai vắng ca?", "Lan có file hợp đồng chưa?", "Ai chưa hoàn thành hồ sơ?"]:
        assert isinstance(gui_moki(hoi(cau)), str), cau
    # Câu đáp -> câu rõ, giữ tên người trong câu gốc
    dap = lambda goc, luat, tra_loi_: gui_moki([*hoi(goc), {"role": "assistant", "content": TU_MO_HO[luat]["hoi_lai"]},
                                                *hoi(tra_loi_)])
    assert dap("Lương của Lan bao nhiêu?", 1, "đơn giá") == "Lương của Lan bao nhiêu? (ý anh/chị là: đơn giá theo giờ hiện tại)"
    assert dap("Lương của Lan bao nhiêu?", 1, "tháng 11") == "Lương của Lan bao nhiêu? (ý anh/chị là: tổng lương tháng 11)"
    assert dap("Ai nghỉ?", 2, "nghỉ việc") == "Những nhân viên nào đã nghỉ việc?"
    assert dap("Ai nghỉ?", 2, "vắng") == "Lịch tuần này có ai vắng mặt không (có lịch ca mà không chấm công)?"
    assert dap("Lan có đủ giấy tờ chưa?", 3, "file").endswith("(ý anh/chị là: file giấy tờ: CCCD công chứng, hợp đồng lao động)")


def test_bo_loc_vi_tri_nhan_vien_ma_cau_hoi_khong_nhac():
    # Lần chạy thật: "Đơn giá giờ cao nhất là ai?" -> model tự thêm vi_tri=thu_ngan nên "cao nhất" thành Nam
    def tham_so_da_dung(cau, **tham_so):
        da_chay = []
        def chay_gia(ten, ts, tk):
            da_chay.append(ts)
            return chay_tool(ten, ts, tk)
        model = ModelGia([goi_tool("danh_sach_nhan_vien", **tham_so), {"content": "Dạ."}])
        list(tra_loi([{"role": "user", "content": cau}], 1, LUC, goi_llm=model, chay=chay_gia))
        return da_chay[0]
    assert tham_so_da_dung("Đơn giá giờ cao nhất là ai?", trang_thai="dang_lam", vi_tri="thu_ngan") == {"trang_thai": "dang_lam"}
    assert tham_so_da_dung("Ai có đơn giá cao nhất?", nhan_vien="Yến") == {}
    # Câu hỏi có nhắc (có dấu hay không dấu) thì giữ
    assert tham_so_da_dung("Thu ngân đơn giá bao nhiêu?", vi_tri="thu_ngan") == {"vi_tri": "thu_ngan"}
    assert tham_so_da_dung("hồ sơ của yen", nhan_vien="Yến") == {"nhan_vien": "Yến"}


def test_cau_hua_suong_bi_bo():
    # Lần chạy thật: "... Em xin kiểm tra danh sách nhân viên để báo rõ hơn." rồi dừng, không làm gì thêm
    model = ModelGia([goi_tool("danh_sach_nhan_vien"),
                      {"content": "Chưa ai có file CCCD công chứng. Em xin kiểm tra danh sách nhân viên để báo rõ hơn."}])
    su_kien = chay(model, "Ai có file CCCD công chứng?")
    assert su_kien[-1]["noi_dung"] == "Chưa ai có file CCCD công chứng."
    assert {"loai": "thay_chu", "noi_dung": "Chưa ai có file CCCD công chứng."} in su_kien


def test_cau_dap_cho_cau_hoi_lai_co_co_hoi_lai():
    # Tin trước có cờ hoi_lai mà chữ không khớp luật nào (vd luật đã đổi chữ) -> ghép câu gốc + câu hỏi lại + câu đáp
    model = ModelGia([goi_tool("danh_sach_nhan_vien"), {"content": "Dạ."}])
    lich_su = [{"role": "user", "content": "Hồ sơ ai còn thiếu?"},
               {"role": "assistant", "content": "Mục chữ hay file ạ?", "hoi_lai": True},
               {"role": "user", "content": "file"}]
    su_kien = list(tra_loi(lich_su, 1, LUC, goi_llm=model))
    gui = model.da_gui[0][0][1]["content"]
    assert "Hồ sơ ai còn thiếu?" in gui and 'Em đã hỏi lại: "Mục chữ hay file ạ?"' in gui and 'đáp: "file"' in gui
    assert su_kien[-1]["noi_dung"] == "Dạ."


def test_model_khong_noi_gi_thi_co_cau_mac_dinh():
    su_kien = chay(ModelGia([{"content": ""}, {"content": ""}]))
    assert su_kien[-1]["noi_dung"].startswith("Dạ, em chưa trả lời được")


if __name__ == "__main__":
    # Chạy kiểu cũ (không qua pytest): tự làm việc của fixture db_tam, dùng chung 1 DB tạm
    cac_test = [f for ten, f in list(globals().items()) if ten.startswith("test_")]
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as thu_muc:
        duong_dan = os.path.join(thu_muc, "thu_moki.db")
        tao_du_lieu(duong_dan)
        ket_noi_goc = cong_cu_ai.get_connection
        cong_cu_ai.get_connection = lambda: ket_noi(duong_dan)
        try:
            for f in cac_test:
                f()
        finally:
            cong_cu_ai.get_connection = ket_noi_goc
    print(f"OK: {len(cac_test)} bài kiểm tra trợ lý Moki đều đạt")
