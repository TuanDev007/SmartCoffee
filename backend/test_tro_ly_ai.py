r"""
Tự kiểm tra trợ lý Moki (cong_cu_ai.py, tro_ly_ai.py). Chạy: .venv\Scripts\python test_tro_ly_ai.py
Không cần Ollama: dùng model giả. Không đụng database thật: dùng file DB tạm.
"""

import json
import os
import sqlite3
import tempfile
from datetime import date, datetime

import cong_cu_ai
from cong_cu_ai import LoiTool, chay_tool
from db import SCHEMA
from lich import VN_TZ
from tro_ly_ai import CAU_CHUA_LAM_DUOC, SO_VONG_TOOL, SO_TIN_GUI, _so_la, tra_loi

DB_TAM = os.path.join(tempfile.mkdtemp(), "thu_moki.db")
LUC = datetime(2026, 12, 1, 9, 0, tzinfo=VN_TZ)


def ket_noi_tam():
    conn = sqlite3.connect(DB_TAM)
    conn.row_factory = sqlite3.Row
    return conn


def tao_du_lieu():
    conn = ket_noi_tam()
    conn.executescript(SCHEMA)
    conn.executescript("""
        INSERT INTO tai_khoan (id, ten_dang_nhap, mat_khau_hash) VALUES (1, 'chu', 'x');
        INSERT INTO nhan_vien (id, ho_ten, vi_tri, pin_hash, trang_thai, ngay_vao)
            VALUES (1, 'Yến', 'pha_che', 'a', 'dang_lam', '2026-01-01'),
                   (2, 'Cũ', 'phuc_vu', 'b', 'nghi', '2026-01-01');
        INSERT INTO don_gia (nhan_vien_id, gia_gio, ap_dung_tu) VALUES (1, 20000, '2026-01-01'), (2, 30000, '2026-01-01');
        INSERT INTO ca_mau (id, ten, gio_bat_dau, gio_ket_thuc) VALUES (1, 'Sáng', '06:00', '12:00');
        INSERT INTO lich_ca (ngay, ca_mau_id, nhan_vien_id) VALUES ('2026-11-03', 1, 1), ('2026-11-10', 1, 1);
        INSERT INTO ca_lam (nhan_vien_id, gio_vao, gio_ra, nguon, trang_thai) VALUES
            (1, '2026-11-03T06:00:00+07:00', '2026-11-03T12:00:00+07:00', 'pin', 'hop_le'),
            (1, '2026-11-04T06:00:00+07:00', NULL, 'pin', 'hop_le'),
            (1, '2026-11-10T06:25:00+07:00', '2026-11-10T12:00:00+07:00', 'pin', 'hop_le');  -- trễ 25 phút
    """)
    conn.commit()
    conn.close()


tao_du_lieu()
cong_cu_ai.get_connection = ket_noi_tam  # tool đọc DB tạm thay vì cafe.db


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
    # Hồ sơ: chỉ tên mục còn thiếu, không có SĐT / CCCD / số tài khoản trong dữ liệu gửi AI
    assert tt["ho_so_chua_du"][0]["thieu"] and "so_cccd" not in json.dumps(tt)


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


def test_model_khong_noi_gi_thi_co_cau_mac_dinh():
    su_kien = chay(ModelGia([{"content": ""}, {"content": ""}]))
    assert su_kien[-1]["noi_dung"].startswith("Dạ, em chưa trả lời được")


if __name__ == "__main__":
    cac_test = [f for ten, f in list(globals().items()) if ten.startswith("test_")]
    for f in cac_test:
        f()
    print(f"OK: {len(cac_test)} bài kiểm tra trợ lý Moki đều đạt")
