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

`tra_loi` là generator: yield từng "sự kiện" để controllers/ai.py gửi dần về trình duyệt:
  {"loai": "chu", "noi_dung": "..."}                 một đoạn chữ của Moki
  {"loai": "thay_chu", "noi_dung": "..."}            thay cả câu trả lời đã hiện (chặn câu "em đã thêm...")
  {"loai": "dang_goi", "ten": "...", "mo_ta": "..."}  đang chạy tool (hiện "Đang xem ...")
  {"loai": "workspace", "workspace": {...}}          kết quả tool để vẽ ở workspace
  {"loai": "xong", "noi_dung": "...", "workspace": {tool, tham_so, component} | None, "hoi_lai": True nếu là câu hỏi lại}
"""

import json
import re
from datetime import datetime, timedelta

from services.ai.cong_cu_ai import KHAI_BAO_TOOL, LoiTool, _bo_dau, chay_tool
from services.ai.ket_noi_llm import chat_dan_dan

SO_VONG_TOOL = 3  # số vòng gọi tool tối đa trong một lượt hỏi, tránh lặp vô hạn
SO_TIN_GUI = 20  # chỉ gửi cho model 20 tin gần nhất

THU = ["Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ nhật"]

MO_TA_DANG_GOI = {
    "danh_sach_nhan_vien": "Đang xem danh sách nhân viên...",
    "cham_cong": "Đang xem chấm công...",
    "tong_gio_cong": "Đang tính giờ công...",
    "ca_chua_ra": "Đang tìm ca chưa Ra ca...",
    "ca_chua_vao": "Đang tìm ca chưa Vào ca...",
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
- Hỏi ai làm ca nào, ngày nào, mấy ca (một người hoặc mọi người) thì dùng cham_cong với đúng từ ngày, đến ngày (tuần trước, tháng 11...). kiem_tra_lich chỉ để tìm LỖI của lịch, không liệt kê ca từng người.
- kiem_tra_lich chỉ xem 1 tuần. Hỏi đi trễ theo tháng hoặc khoảng ngày dài thì dùng di_tre với đúng từ ngày, đến ngày.
- Ca có lịch đã kết thúc mà chưa bấm Vào ca thì dùng ca_chua_vao; ca đã bấm Vào mà chưa bấm Ra ca thì dùng ca_chua_ra. Hai loại này khác nhau, không gộp, không gọi nhầm. Hỏi chung "ai quên chấm công / thiếu check in-out" thì gọi cả hai.
- Tool trả về "loi" thì nói ngắn gọn lỗi đó, không bịa kết quả.
- Nhân viên (vị trí, đơn giá, ngày vào làm, hồ sơ còn thiếu mục nào, file hồ sơ PDF/ảnh: CCCD công chứng, hợp đồng lao động), chấm công, giờ công, LƯƠNG, lịch ca, đi trễ, ca chưa ra, ca chưa vào: CÓ dữ liệu, luôn gọi tool (lương dùng bang_luong).
- NỘI DUNG số điện thoại, số CCCD, địa chỉ, số tài khoản của nhân viên: em không được xem; nói anh/chị xem ở trang Nhân viên. (Còn ai đã có / chưa có file CCCD công chứng, hợp đồng lao động thì em xem được.)
- File hồ sơ (ảnh CCCD công chứng, hợp đồng lao động) KHÁC với "hồ sơ còn thiếu mục nào" (các mục chữ như Số CCCD, Địa chỉ). Hỏi về file, hợp đồng, CCCD công chứng thì gọi danh_sach_nhan_vien rồi CHỈ dựa vào nhóm "file_ho_so_pdf_anh" (và "file_ho_so" của từng người), không lấy "ho_so_chua_du" để trả lời. Không nói "em nhận được / em chưa nhận" (em không thu giấy tờ); nói theo dữ liệu, vd "chưa ai có file CCCD công chứng trong hồ sơ". Hồ sơ có 3 loại file: CCCD công chứng, hợp đồng lao động, khác; mỗi file là ảnh JPG, PNG hoặc PDF, tối đa 10MB. File không bắt buộc, không ảnh hưởng hồ sơ hoàn thành.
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
                 "(nhân viên, chấm công, giờ công, ca chưa ra, ca chưa vào, lương, lịch) thì PHẢI gọi tool, không dùng số "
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


# Từ dễ hiểu 2 nghĩa: code tự hỏi lại, không nhờ model đoán.
#   tu      : từ cần hỏi lại           lam_ro : chữ đã làm rõ nghĩa (có thì không hỏi lại)
#   hoi_lai : câu Moki hỏi lại          nghia  : (câu đáp khớp mẫu -> câu gửi Moki)
#   Trong câu gửi Moki: {goc} = câu hỏi gốc, {dap} = câu chủ quán đáp; không có {goc} thì thay hẳn câu gốc.
# Đã thử bước kiểm tra chung (model tự xét câu hỏi rõ chưa): qwen3:8b hỏi thừa ~1/3 câu rõ
# hoặc bỏ sót câu mơ hồ, nên chỉ dùng danh sách này. Gặp từ mơ hồ mới thì thêm một mục.
TU_MO_HO = [
    # Lần chạy thật "không có ai nộp cccd à" -> Moki hiểu là SỐ CCCD, chủ quán lại hỏi FILE công chứng.
    {"tu": re.compile(r"cccd|căn cước", re.IGNORECASE),
     "lam_ro": re.compile(r"số\s*(cccd|căn cước)|file|tệp|công chứng|ảnh|hình|pdf|png|jpg|scan|bản sao", re.IGNORECASE),
     "hoi_lai": "Anh/chị hỏi **số CCCD** (ô nhập trong hồ sơ) hay **file CCCD công chứng** (ảnh/PDF tải lên) ạ?",
     # Thay hẳn câu gốc: ghép "câu gốc + ý là: số" thì Moki vẫn trả lời về file (chữ "nộp" làm nó nghiêng về file)
     "nghia": [(re.compile(r"cả hai|cả 2|\bhai\b|both", re.IGNORECASE),
                "Ai đã nhập số CCCD trong hồ sơ, và ai đã có file CCCD công chứng?"),
               (re.compile(r"file|tệp|công chứng|ảnh|hình|pdf|scan|bản sao", re.IGNORECASE),
                "Ai đã có, ai chưa có file CCCD công chứng trong hồ sơ?"),
               (re.compile(r"số|nhập", re.IGNORECASE),
                "Ai đã nhập, ai chưa nhập số CCCD trong hồ sơ?")]},
    # Đo thật: "Lương của Lan bao nhiêu?" -> Moki tự chọn lương tháng này (0 đ) thay vì đơn giá giờ
    {"tu": re.compile(r"lương", re.IGNORECASE),
     "lam_ro": re.compile(r"tháng|tổng|bảng|giờ|đơn giá|tuần|năm|\d", re.IGNORECASE),
     "hoi_lai": "Anh/chị hỏi **đơn giá theo giờ** hay **tổng lương tháng** (tháng nào) ạ?",
     "nghia": [(re.compile(r"giờ|đơn giá", re.IGNORECASE),
                "{goc} (ý anh/chị là: đơn giá theo giờ hiện tại)"),
               (re.compile(r"tháng|tổng", re.IGNORECASE),
                "{goc} (ý anh/chị là: tổng lương {dap})")]},
    # "Ai nghỉ?" -> có thể là nghỉ việc hoặc vắng ca (có lịch mà không chấm công)
    {"tu": re.compile(r"\bnghỉ\b", re.IGNORECASE),
     "lam_ro": re.compile(r"nghỉ việc|thôi việc|vắng|off|phép|\bca\b|hôm|ngày|tuần|tháng|lễ|\d", re.IGNORECASE),
     "hoi_lai": "Anh/chị hỏi người **đã nghỉ việc** hay người **vắng ca** (có lịch mà không chấm công) ạ?",
     "nghia": [(re.compile(r"việc|thôi", re.IGNORECASE),
                "Những nhân viên nào đã nghỉ việc?"),
               (re.compile(r"vắng|\bca\b", re.IGNORECASE),
                "Lịch tuần này có ai vắng mặt không (có lịch ca mà không chấm công)?")]},
    # "Lan có đủ giấy tờ chưa?" -> các mục thông tin trong hồ sơ hay file CCCD công chứng / hợp đồng
    {"tu": re.compile(r"giấy tờ", re.IGNORECASE),
     "lam_ro": re.compile(r"file|tệp|công chứng|hợp đồng|ảnh|pdf|mục|thông tin", re.IGNORECASE),
     "hoi_lai": ("Anh/chị hỏi **các mục thông tin** trong hồ sơ (SĐT, số CCCD, địa chỉ, ngân hàng...) "
                 "hay **file giấy tờ** (CCCD công chứng, hợp đồng lao động) ạ?"),
     "nghia": [(re.compile(r"cả hai|cả 2|\bhai\b|both", re.IGNORECASE),
                "{goc} (ý anh/chị là: cả các mục thông tin còn thiếu lẫn file CCCD công chứng, hợp đồng lao động)"),
               (re.compile(r"file|tệp|công chứng|hợp đồng|ảnh|pdf", re.IGNORECASE),
                "{goc} (ý anh/chị là: file giấy tờ: CCCD công chứng, hợp đồng lao động)"),
               (re.compile(r"mục|thông tin|chữ", re.IGNORECASE),
                "{goc} (ý anh/chị là: các mục thông tin chữ trong hồ sơ như SĐT, số CCCD, địa chỉ, ngân hàng, "
                "số tài khoản còn thiếu mục nào; KHÔNG hỏi về file)")]},
]

# Câu hứa suông "em xin kiểm tra... để báo rõ hơn" rồi dừng: code bỏ câu đó đi
MAU_HUA_SUONG = re.compile(r"\bem (xin|sẽ|đang|để em) (kiểm tra|xem|tra|tìm|lấy|báo)", re.IGNORECASE)


def _cau_hoi_lai(lich_su: list):
    """Câu hỏi hiện tại có từ 2 nghĩa (vd 'CCCD') mà chưa nói rõ -> trả câu hỏi lại; rõ rồi thì None."""
    cau = lich_su[-1]["content"] if lich_su else ""
    for muc in TU_MO_HO:
        if muc["tu"].search(cau) and not muc["lam_ro"].search(cau):
            return muc["hoi_lai"]
    return None


def _ghep_cau_tra_loi_hoi_lai(lich_su: list) -> list:
    """Tin trước là câu Moki hỏi lại (cột hoi_lai) -> đổi câu đáp thành câu hỏi rõ,
    vì model không được gửi câu trả lời cũ của Moki nên không biết 'file' đang đáp cho câu nào."""
    if len(lich_su) >= 3 and lich_su[-2]["role"] == "assistant":
        goc, hoi, dap = lich_su[-3]["content"], lich_su[-2]["content"], lich_su[-1]["content"]
        muc = next((m for m in TU_MO_HO if m["hoi_lai"] == hoi), None)
        if muc or lich_su[-2].get("hoi_lai"):
            mau = next((y for mau, y in (muc["nghia"] if muc else []) if mau.search(dap)), None)
            # Đáp không khớp mẫu nào (hoặc câu hỏi lại cũ đã đổi chữ) thì ghép câu gốc + câu hỏi lại + câu đáp
            ghep = (mau.replace("{goc}", goc).replace("{dap}", dap) if mau
                    else f'{goc}\n(Em đã hỏi lại: "{hoi}". Anh/chị đáp: "{dap}")')
            return lich_su[:-3] + [{"role": "user", "content": ghep}], True
    return lich_su, False


def _bo_cau_hua(chu: str) -> str:
    """Bỏ các câu 'em xin kiểm tra... / em sẽ xem...' (Moki không làm thêm gì sau khi trả lời)."""
    cac_cau = re.split(r"(?<=[.!?])[ \t]+", chu)
    return " ".join(c for c in cac_cau if not MAU_HUA_SUONG.search(c)).strip()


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


def _bo_loc_doan(tham_so: dict, ngu_canh: str) -> dict:
    """Bỏ bộ lọc vi_tri / nhan_vien mà câu hỏi (kể cả các câu hỏi trước) không hề nhắc tới.
    Lần chạy thật: hỏi "Đơn giá giờ cao nhất là ai?" model tự điền vi_tri=thu_ngan, tool chỉ xét mỗi Nam
    nên "cao nhất" thành Nam 24.000 đ (đúng là Huy 26.000 đ). Số code tính đúng, chỉ sai bộ lọc."""
    cau = _bo_dau(ngu_canh)
    return {k: v for k, v in tham_so.items()
            if not (k in ("vi_tri", "nhan_vien") and isinstance(v, str) and v.strip()
                    and _bo_dau(v).replace("_", " ") not in cau)}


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
    lich_su, la_cau_dap = _ghep_cau_tra_loi_hoi_lai(lich_su)
    hoi_lai = None if la_cau_dap else _cau_hoi_lai(lich_su)  # đã đáp rồi thì không hỏi lại nữa
    if hoi_lai:
        yield {"loai": "chu", "noi_dung": hoi_lai}
        yield {"loai": "xong", "noi_dung": hoi_lai, "workspace": None, "hoi_lai": True}
        return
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
            if MAU_HUA_SUONG.search(chu):
                chu = _bo_cau_hua(chu) or CAU_AN_TOAN
                if not giu_lai:  # câu hứa đã hiện dần -> thay cả câu (bản đã bỏ câu hứa)
                    yield {"loai": "thay_chu", "noi_dung": toan_bo_chu + chu}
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
            tham_so = _bo_loc_doan(_doc_tham_so(goi), messages[1]["content"])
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
