"""
Trợ lý Moki: lời dặn (system prompt) + vòng lặp gọi tool.

Một lượt hỏi:
  1. Gửi lời dặn + 20 tin gần nhất cho model (kèm danh sách tool).
  2. Model muốn gọi tool -> chạy tool, gửi kết quả (bản tóm gọn) lại cho model, lặp lại.
     Tối đa SO_VONG_TOOL vòng; vòng cuối không gửi danh sách tool để buộc model trả lời bằng chữ.
  3. Model trả lời bằng chữ -> xong.
Chống bịa (bắt bằng code, không chỉ dựa lời dặn): model chưa gọi tool mà đã trả lời -> giữ lại
không gửi, nhắc model 1 lần; lần sau vẫn không gọi tool mà có con số không nằm trong câu hỏi
-> thay bằng CAU_AN_TOAN.
Moki chỉ có tool đọc: câu trả lời có "em đã thêm / đã được sửa..." -> thay bằng CAU_CHUA_LAM_DUOC.

`tra_loi` là generator: yield từng "sự kiện" để main.py gửi dần về trình duyệt:
  {"loai": "chu", "noi_dung": "..."}                 một đoạn chữ của Moki
  {"loai": "thay_chu", "noi_dung": "..."}            thay cả câu trả lời đã hiện (chặn câu "em đã thêm...")
  {"loai": "dang_goi", "ten": "...", "mo_ta": "..."}  đang chạy tool (hiện "Đang xem ...")
  {"loai": "workspace", "workspace": {...}}          kết quả tool để vẽ ở workspace
  {"loai": "xong", "noi_dung": "...", "workspace": {tool, tham_so, component} | None}
"""

import json
import re
from datetime import datetime, timedelta

from cong_cu_ai import KHAI_BAO_TOOL, LoiTool, chay_tool
from ket_noi_llm import chat_dan_dan

SO_VONG_TOOL = 3  # số vòng gọi tool tối đa trong một lượt hỏi, tránh lặp vô hạn
SO_TIN_GUI = 20  # chỉ gửi cho model 20 tin gần nhất

THU = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ nhật"]

MO_TA_DANG_GOI = {
    "danh_sach_nhan_vien": "Đang xem danh sách nhân viên...",
    "cham_cong": "Đang xem chấm công...",
    "tong_gio_cong": "Đang tính giờ công...",
    "ca_chua_ra": "Đang tìm ca chưa Ra ca...",
    "bang_luong": "Đang xem bảng lương...",
    "kiem_tra_lich": "Đang kiểm tra lịch...",
    "di_tre": "Đang tìm ca đi trễ...",
}


def loi_dan(bay_gio: datetime) -> str:
    """Lời dặn cho Moki. Ghi sẵn hôm nay để model hiểu 'tuần này', 'tháng trước'."""
    hom_nay = bay_gio.date()
    thu_hai = hom_nay - timedelta(days=hom_nay.weekday())
    tuan_truoc = thu_hai - timedelta(days=7)
    cuoi_thang_truoc = hom_nay.replace(day=1) - timedelta(days=1)
    thang_truoc = cuoi_thang_truoc.strftime("%Y-%m")
    # Ghi rõ ngày đầu/cuối: chỉ ghi "tháng trước là 2026-11" thì qwen3 hay lấy nhầm ngày của tuần trước
    cuoi_thang_nay = (hom_nay.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
    return f"""Bạn là Moki, trợ lý quản lý của một quán cà phê nhỏ. Xưng "em", gọi người dùng là "anh/chị".
Hôm nay là {THU[hom_nay.weekday()]} {hom_nay.isoformat()}.
Tuần này: từ {thu_hai.isoformat()} đến {(thu_hai + timedelta(days=6)).isoformat()}. Tuần trước: từ {tuan_truoc.isoformat()} đến {(tuan_truoc + timedelta(days=6)).isoformat()}.
Tháng này là {hom_nay.strftime("%Y-%m")}: từ {hom_nay.replace(day=1).isoformat()} đến {cuoi_thang_nay.isoformat()}.
Tháng trước là {thang_truoc}: từ {cuoi_thang_truoc.replace(day=1).isoformat()} đến {cuoi_thang_truoc.isoformat()}.

Luật bắt buộc:
- Mọi con số (giờ, tiền, số người, số ca, số lỗi) phải lấy từ kết quả tool trong lượt này. Không tự đoán, không tự tính thêm số mới.
- Cần dữ liệu thì gọi tool ngay, không nói "em sẽ kiểm tra" rồi dừng.
- Em CHỈ XEM được dữ liệu, không thêm, sửa, xóa được gì. Được nhờ thêm/sửa/xóa (nhân viên, ca, lịch, lương) thì nói rõ em chưa làm được và chỉ trang để anh/chị tự làm. Tuyệt đối không nói "em đã thêm / đã sửa / đã cập nhật".
- Câu hỏi không nêu thời gian (vd "có ai quên bấm ra ca không?") thì gọi tool KHÔNG kèm ngày, không tự chọn tuần hay tháng.
- kiem_tra_lich chỉ xem 1 tuần. Hỏi đi trễ theo tháng hoặc khoảng ngày dài thì dùng di_tre với đúng từ ngày, đến ngày.
- Tool trả về "loi" thì nói ngắn gọn lỗi đó, không bịa kết quả.
- Nhân viên (vị trí, đơn giá, ngày vào làm, hồ sơ còn thiếu mục nào), chấm công, giờ công, LƯƠNG, lịch ca, đi trễ, ca chưa ra: CÓ dữ liệu, luôn gọi tool (lương dùng bang_luong).
- Số điện thoại, CCCD, địa chỉ, số tài khoản của nhân viên: em không được xem; nói anh/chị xem ở trang Nhân viên.
- Chỉ doanh thu, bán hàng, kho, thuế, bảo hiểm là chưa có dữ liệu: nói rõ điều đó, không gọi tool.
- Tiền viết dạng 1.234.000 đ. Trả lời bằng tiếng Việt.

Cách trả lời:
- Câu hỏi đơn giản (mấy nhân viên, chào hỏi, ngoài phạm vi): trả lời ngắn 1–2 câu.
- Hỏi về giờ công, lương, lịch tuần, đi trễ, quên ra ca: viết báo cáo tối đa khoảng 10 dòng, đúng 3 phần
  (không viết tiêu đề cho phần đầu, không đánh số phần):
  1. Một câu kết luận trả lời thẳng câu hỏi. Tháng mới bắt đầu, chưa ai có giờ làm thật thì nói vậy rồi dựa vào giờ dự kiến theo lịch.
  2. **Số liệu chính:** đã làm và dự kiến theo lịch, top 3 người; với lịch tuần thì tổng số lỗi và số lỗi từng loại. Lấy NGUYÊN số trong "tom_tat" của tool (kể cả các con số tổng), không tự cộng, không tự đếm, không tự xếp hạng.
  3. **Cần chú ý:** mỗi vấn đề một dòng bắt đầu bằng "- ", ghi tên người và số lần: có ca mà không bấm Vào ca, chưa bấm Ra ca, đi trễ, chấm công ngoài lịch. Không chép lại y nguyên phần Số liệu chính. Không có vấn đề nào thì bỏ phần này.
- Bảng hoặc biểu đồ đã tự hiện ở khung bên phải, không cần chép lại cả bảng."""


NHAC_GOI_TOOL = ("Bạn vừa trả lời mà chưa gọi tool nào trong lượt này. Nếu câu hỏi cần dữ liệu của quán "
                 "(nhân viên, chấm công, giờ công, ca chưa ra, lương, lịch) thì PHẢI gọi tool, không dùng số "
                 "hay kết luận tự nghĩ ra hoặc lấy từ câu trả lời cũ. Nếu không cần dữ liệu (chào hỏi, "
                 "ngoài phạm vi như doanh thu, kho, thuế) thì trả lời lại ngắn gọn, không có con số.")
CAU_AN_TOAN = ("Dạ, em chưa lấy được số liệu cho câu này. Anh/chị hỏi lại rõ hơn giúp em "
               "(vd tháng nào, tuần nào, nhân viên nào) nhé.")


CAU_CHUA_LAM_DUOC = ("Dạ, em chỉ xem được dữ liệu, chưa thêm, sửa hay xóa được gì. Anh/chị làm việc này "
                     "ở trang tương ứng giúp em nhé (vd thêm nhân viên ở trang Nhân viên).")
# Moki chỉ có tool đọc, nên câu "em đã / sẽ / xin thêm, đã được sửa..." chắc chắn là nói sai.
# Chỉ bắt "em ..." và "đã được ...", không bắt "ca đã hủy" (trạng thái có thật trong dữ liệu).
MAU_NOI_DA_LAM = re.compile(
    r"\bem (đã|vừa|sẽ|xin) (thêm|sửa|xóa|xoá|cập nhật|đổi|tạo|lưu|duyệt|hủy|huỷ|ghi)"
    r"|đã được (thêm|sửa|xóa|xoá|cập nhật|tạo|lưu)", re.IGNORECASE)


def _so_la(cau_tra_loi: str, cau_hoi: str) -> bool:
    """Câu trả lời có con số KHÔNG xuất hiện trong câu hỏi không (vd '12.340.000' khi hỏi 'tháng 11')."""
    # Bỏ dấu ngăn cách hàng nghìn trước khi so: hỏi "25000" mà trả lời "25.000" là cùng một số
    cac_so = lambda chu: re.findall(r"\d+", re.sub(r"(?<=\d)[.,](?=\d)", "", chu))
    so_trong_cau_hoi = set(cac_so(cau_hoi))
    return any(so not in so_trong_cau_hoi for so in cac_so(cau_tra_loi))


def _tin_gui(lich_su: list) -> str:
    """Gộp ngữ cảnh 20 tin gần nhất thành MỘT tin gửi model: các câu hỏi cũ (chỉ để hiểu ngữ cảnh)
    + câu hỏi hiện tại. Thử với qwen3:8b:
      - gửi kèm câu trả lời cũ -> model bắt chước trả lời luôn, không gọi tool (1/4 lần đúng)
      - gửi câu hỏi cũ thành tin riêng -> model trả lời lại cả các câu cũ
    nên không gửi câu trả lời cũ, và ghi rõ câu cũ không cần trả lời lại."""
    gan_day = lich_su[-SO_TIN_GUI:]
    cau_hoi_cu = [m["content"] for m in gan_day[:-1] if m["role"] == "user"]
    hien_tai = gan_day[-1]["content"] if gan_day else ""
    if not cau_hoi_cu:
        return hien_tai
    return ("Các câu anh/chị đã hỏi trước đó (chỉ để hiểu ngữ cảnh, KHÔNG trả lời lại):\n"
            + "\n".join(f"- {c}" for c in cau_hoi_cu)
            + f"\n\nCâu hỏi hiện tại (chỉ trả lời câu này): {hien_tai}")


def _doc_tham_so(goi: dict) -> dict:
    tham_so = goi.get("function", {}).get("arguments") or {}
    if isinstance(tham_so, str):  # vài model gửi arguments dạng chuỗi JSON
        try:
            tham_so = json.loads(tham_so)
        except ValueError:
            tham_so = {}
    return tham_so if isinstance(tham_so, dict) else {}


def tra_loi(lich_su: list, tai_khoan_id: int, bay_gio: datetime,
            goi_llm=chat_dan_dan, chay=chay_tool):
    """lich_su: các tin {"role": "user"/"assistant", "content"} cũ -> mới, tin cuối là câu hỏi mới.
    goi_llm / chay truyền vào được để test bằng model giả."""
    messages = [{"role": "system", "content": loi_dan(bay_gio)}, {"role": "user", "content": _tin_gui(lich_su)}]
    cau_hoi = lich_su[-1]["content"] if lich_su else ""
    toan_bo_chu = ""
    workspace = None
    da_goi_tool = False  # lượt này đã gọi tool nào chưa
    da_nhac = False  # đã nhắc model gọi tool (chỉ nhắc 1 lần)

    for vong in range(SO_VONG_TOOL + 1):
        duoc_goi_tool = vong < SO_VONG_TOOL
        # Chống bịa số: khi chưa gọi tool nào thì GIỮ chữ lại, chưa gửi cho chủ quán,
        # để còn kiểm tra trước. Đã có kết quả tool thì chữ gửi dần như bình thường.
        giu_lai = not da_goi_tool
        chu, cac_lenh = "", []
        for manh in goi_llm(messages, KHAI_BAO_TOOL if duoc_goi_tool else None):
            if manh.get("content"):
                chu += manh["content"]
                if not giu_lai:
                    yield {"loai": "chu", "noi_dung": manh["content"]}
            cac_lenh += manh.get("tool_calls") or []

        tin = {"role": "assistant", "content": chu}
        if cac_lenh:
            tin["tool_calls"] = cac_lenh
        messages.append(tin)

        if not cac_lenh:
            # Chưa gọi tool mà đã trả lời: nhắc 1 lần (cả khi không có số, vd "không ai quên ra ca")
            if giu_lai and not da_nhac and duoc_goi_tool:
                da_nhac = True
                messages.append({"role": "system", "content": NHAC_GOI_TOOL})
                continue  # câu vừa rồi không gửi đi
            if giu_lai and _so_la(chu, cau_hoi):
                chu = CAU_AN_TOAN
            if MAU_NOI_DA_LAM.search(chu):
                chu, toan_bo_chu = CAU_CHUA_LAM_DUOC, ""
                if not giu_lai:  # chữ sai đã hiện dần trên màn hình -> báo trình duyệt thay cả câu
                    yield {"loai": "thay_chu", "noi_dung": chu}
            if giu_lai and chu:
                yield {"loai": "chu", "noi_dung": chu}
            toan_bo_chu += chu
            break

        da_goi_tool = True
        toan_bo_chu += chu
        if giu_lai and chu:  # chữ đi kèm lệnh gọi tool (hiếm) thì gửi luôn
            yield {"loai": "chu", "noi_dung": chu}

        for goi in cac_lenh:
            ten = goi.get("function", {}).get("name", "")
            tham_so = _doc_tham_so(goi)
            yield {"loai": "dang_goi", "ten": ten, "mo_ta": MO_TA_DANG_GOI.get(ten, "Đang xem dữ liệu...")}
            try:
                kq = chay(ten, tham_so, tai_khoan_id)
                workspace = {"tool": ten, "tham_so": kq["tham_so"], "component": kq["component"]}
                yield {"loai": "workspace", "workspace": {**workspace, "data": kq["data"]}}
                ket_qua = kq["cho_ai"]
            except (LoiTool, PermissionError) as loi:
                ket_qua = {"loi": str(loi)}
            messages.append({"role": "tool", "tool_name": ten,
                             "content": json.dumps(ket_qua, ensure_ascii=False, default=str)})

    if not toan_bo_chu.strip():
        toan_bo_chu = "Dạ, em chưa trả lời được câu này, anh/chị hỏi lại giúp em nhé."
        yield {"loai": "chu", "noi_dung": toan_bo_chu}
    yield {"loai": "xong", "noi_dung": toan_bo_chu.strip(), "workspace": workspace}
