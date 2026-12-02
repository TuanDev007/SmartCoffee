"""
8 tool CHỈ ĐỌC của trợ lý Moki (SPEC mục AI Dashboard).

- Tool không truy vấn thẳng database: chỉ gọi các hàm backend mà các trang web cũng dùng
  (ho_so.ds_nhan_vien, sua_cong.ca_trong_thang / ca_thieu_ra / ca_chua_vao, lich.gio_cong_nhan_vien_dang_lam,
  luong.bang_luong_thang, lich.kiem_tra_tuan, lich.di_tre_khoang).
- Mỗi tool trả {"component", "data", "cho_ai"}:
    component + data -> frontend vẽ ở workspace (chỉ component trong DANH_MUC_COMPONENT)
    cho_ai           -> bản tóm gọn gửi lại cho model, để model đọc số mà không tốn quá nhiều chữ
- Tham số sai -> LoiTool; vòng lặp gửi lời báo lỗi lại cho model để nó tự hỏi lại / sửa.
"""

import calendar
import inspect
import unicodedata
from datetime import date, datetime, timedelta

from models import sua_cong
from core.db import VI_TRI, get_connection
from models.ho_so import LOAI_FILE, ds_nhan_vien
from models.lich import VN_TZ, di_tre_khoang, doc_nguong, gio_cong_nhan_vien_dang_lam, kiem_tra_tuan
from models.luong import bang_luong_thang

DANH_MUC_COMPONENT = {"EmployeeTable", "ShiftTable", "HoursChart", "PayrollTable", "ScheduleCheck"}
SO_NGAY_CHAM_CONG_TOI_DA = 93  # tránh hỏi cả năm làm model ngập dữ liệu
SO_DONG_CHO_AI = 40  # danh sách dài thì model chỉ đọc chừng này dòng đầu (workspace vẫn đủ)


class LoiTool(Exception):
    """Tham số tool không hợp lệ; thông điệp gửi lại cho model."""


# ---------- Khai báo tool cho model (định dạng tool của Ollama) ----------


def _tool(ten, mo_ta, thuoc_tinh=None, bat_buoc=None):
    return {
        "type": "function",
        "function": {
            "name": ten,
            "description": mo_ta,
            "parameters": {"type": "object", "properties": thuoc_tinh or {}, "required": bat_buoc or []},
        },
    }


THANG = {"type": "string", "description": "Tháng dạng YYYY-MM, vd 2026-11"}

KHAI_BAO_TOOL = [
    _tool("danh_sach_nhan_vien", "Danh sách nhân viên của quán: họ tên, vị trí, trạng thái, ngày vào làm, "
                                 "đơn giá giờ, hồ sơ còn thiếu mục nào, số file hồ sơ (CCCD công chứng, hợp đồng lao động). Hỏi về MỘT người thì truyền nhan_vien. "
                                 "Chỉ truyền vi_tri khi câu hỏi nhắc tới vị trí (pha chế / phục vụ / thu ngân).",
          {"trang_thai": {"type": "string", "enum": ["dang_lam", "nghi", "tat_ca"],
                          "description": "dang_lam = đang làm (mặc định), nghi = đã nghỉ việc, tat_ca = tất cả"},
           "vi_tri": {"type": "string", "enum": ["pha_che", "phuc_vu", "thu_ngan"],
                      "description": "Chỉ lấy một vị trí. Câu hỏi không nhắc vị trí thì KHÔNG truyền"},
           "nhan_vien": {"type": "string", "description": "Tên một nhân viên, vd Lan. Bỏ trống = mọi người"}}),
    _tool("cham_cong", "Các ca chấm công (giờ vào, giờ ra, số giờ) trong một khoảng ngày, "
                       "lọc theo một nhân viên nếu cần. Dùng cho câu hỏi ai làm ca nào, ngày nào, mấy ca.",
          {"nhan_vien": {"type": "string", "description": "Tên nhân viên, bỏ trống = mọi người"},
           "tu_ngay": {"type": "string", "description": "Ngày bắt đầu YYYY-MM-DD"},
           "den_ngay": {"type": "string", "description": "Ngày kết thúc YYYY-MM-DD"}},
          ["tu_ngay", "den_ngay"]),
    _tool("tong_gio_cong", "Tổng giờ đã làm thật và giờ theo lịch của từng nhân viên đang làm trong một tháng.",
          {"thang": THANG}, ["thang"]),
    _tool("ca_chua_ra", "Các ca ĐÃ bấm Vào ca nhưng chưa bấm Ra ca (quên ra ca hoặc đang trong ca). "
                        "Không gồm ca có lịch mà chưa bấm Vào (việc đó dùng ca_chua_vao). "
                        "CHỈ truyền tu_ngay, den_ngay khi câu hỏi nêu rõ tháng / tuần / khoảng ngày. "
                        "Câu hỏi không nêu thời gian (vd 'có ai quên ra ca không?') thì KHÔNG truyền gì: "
                        "trả mọi ca chưa Ra ca.",
          {"tu_ngay": {"type": "string", "description": "Ngày vào ca từ YYYY-MM-DD (tuỳ chọn)"},
           "den_ngay": {"type": "string", "description": "Ngày vào ca đến YYYY-MM-DD (tuỳ chọn)"}}),
    _tool("ca_chua_vao", "Các ca có trong LỊCH, đã kết thúc, mà nhân viên CHƯA bấm Vào ca (không có chấm công nào). "
                         "Khác ca_chua_ra (đã Vào nhưng chưa Ra). Ca chưa kết thúc không tính. "
                         "Hỏi một ngày (vd hôm qua) thì truyền tu_ngay = den_ngay = ngày đó. "
                         "Câu hỏi không nêu thời gian thì KHÔNG truyền gì: trả mọi ca chưa Vào.",
          {"tu_ngay": {"type": "string", "description": "Ngày bắt đầu ca từ YYYY-MM-DD (tuỳ chọn)"},
           "den_ngay": {"type": "string", "description": "Ngày bắt đầu ca đến YYYY-MM-DD (tuỳ chọn)"}}),
    _tool("bang_luong", "Bảng lương một tháng: giờ công, phụ cấp đêm, số tiền từng người và tổng tiền.",
          {"thang": THANG}, ["thang"]),
    _tool("kiem_tra_lich", "Tìm LỖI của lịch ca một tuần: lệch giờ, trùng giờ, quá giờ, thiếu vị trí, "
                           "đi trễ, về sớm, vắng mặt, lương ước tính. Không dùng để xem ai làm ca nào "
                           "(việc đó dùng cham_cong).",
          {"tuan": {"type": "string", "description": "tuan_nay, tuan_truoc, hoặc một ngày YYYY-MM-DD "
                                                     "nằm trong tuần cần kiểm tra"}},
          ["tuan"]),
    _tool("di_tre", "Các ca đi trễ (vào ca trễ quá số phút cho phép) trong một khoảng ngày bất kỳ: "
                    "ai trễ, ngày nào, trễ bao nhiêu phút. Dùng cho câu hỏi đi trễ theo tháng hoặc nhiều tuần.",
          {"tu_ngay": {"type": "string", "description": "Ngày bắt đầu YYYY-MM-DD"},
           "den_ngay": {"type": "string", "description": "Ngày kết thúc YYYY-MM-DD"}},
          ["tu_ngay", "den_ngay"]),
]


# ---------- Đọc tham số ----------


def _ngay(gia_tri, ten) -> date:
    try:
        return date.fromisoformat(str(gia_tri))
    except ValueError:
        raise LoiTool(f"{ten} phải có dạng YYYY-MM-DD")


def _khoang_thang(thang) -> tuple:
    try:
        dau = date.fromisoformat(f"{thang}-01")
    except ValueError:
        raise LoiTool("thang phải có dạng YYYY-MM")
    cuoi = dau.replace(day=calendar.monthrange(dau.year, dau.month)[1])
    return dau.isoformat(), cuoi.isoformat()


def _bo_dau(chu: str) -> str:
    """'Yến' -> 'yen' để so tên không phân biệt dấu, hoa thường."""
    chu = unicodedata.normalize("NFD", chu.lower()).replace("đ", "d")
    return "".join(c for c in chu if unicodedata.category(c) != "Mn").strip()


def _tim_nhan_vien(conn, ten: str) -> dict:
    ds = ds_nhan_vien(conn)
    khop = [nv for nv in ds if _bo_dau(nv["ho_ten"]) == _bo_dau(ten)] or \
           [nv for nv in ds if _bo_dau(ten) in _bo_dau(nv["ho_ten"])]
    if not khop:
        raise LoiTool(f"Không có nhân viên tên '{ten}'. Có: {', '.join(nv['ho_ten'] for nv in ds)}")
    if len(khop) > 1:
        raise LoiTool(f"Có nhiều nhân viên khớp '{ten}': {', '.join(nv['ho_ten'] for nv in khop)}")
    return khop[0]


# ---------- Tóm tắt tính sẵn cho Moki ----------
# Model 8B hay cộng / xếp hạng sai, nên code tính sẵn; Moki chỉ đọc lại (luật "không tự tính số mới").


def _top(ds, khoa, n=3) -> list:
    """n người có `khoa` lớn nhất (bỏ người bằng 0), vd top 3 giờ đã làm."""
    co = sorted((x for x in ds if x[khoa] > 0), key=lambda x: -x[khoa])
    return [{"ho_ten": x["ho_ten"], khoa: x[khoa]} for x in co[:n]]


def _co(ds, khoa) -> list:
    """Mọi người có `khoa` > 0, nhiều nhất lên trước, vd ai thiếu Vào ca bao nhiêu lần."""
    return _top(ds, khoa, n=len(ds))


# ---------- 8 tool ----------


def _doc_vi_tri(gia_tri):
    """'thu_ngan' / 'Thu ngân' / 'thu ngan' -> 'thu_ngan'. Không nhận ra thì trả None."""
    ma = _bo_dau(str(gia_tri)).replace(" ", "_")
    return ma if ma in VI_TRI else None


def _danh_sach_nhan_vien(conn, trang_thai="dang_lam", vi_tri=None, nhan_vien=None):
    if trang_thai not in ("dang_lam", "nghi", "tat_ca"):
        raise LoiTool("trang_thai chỉ nhận dang_lam / nghi / tat_ca")
    luu_y = None
    if vi_tri is not None and _doc_vi_tri(vi_tri) is None:
        # Lần chạy thật: model điền vi_tri cả khi câu hỏi không nhắc vị trí. Báo lỗi thì model bỏ cuộc,
        # nên lấy mọi vị trí (danh sách đủ hơn, không sai) và báo lại cho model.
        luu_y = f"vi_tri '{vi_tri}' không hợp lệ nên đã lấy MỌI vị trí"
    vi_tri = _doc_vi_tri(vi_tri) if vi_tri is not None else None
    # Lần chạy thật: hỏi "Thu ngân đơn giá bao nhiêu?" model gửi nhan_vien="Thu ngân" (là vị trí, không phải tên).
    # Vẫn ưu tiên tìm theo tên; chỉ khi KHÔNG ai có tên khớp thì mới hiểu là lọc theo vị trí và báo lại cho model.
    vi_tri_trong_ten = _doc_vi_tri(nhan_vien) if nhan_vien else None
    if (vi_tri_trong_ten and vi_tri in (None, vi_tri_trong_ten)
            and not any(_bo_dau(nhan_vien) in _bo_dau(nv["ho_ten"]) for nv in ds_nhan_vien(conn))):
        vi_tri, nhan_vien = vi_tri_trong_ten, None
        luu_y = "; ".join(filter(None, [luu_y, f"'{VI_TRI[vi_tri]}' là vị trí, không phải tên nhân viên, "
                                                f"nên đã lọc theo vị trí {VI_TRI[vi_tri]}"]))
    ten = _tim_nhan_vien(conn, nhan_vien)["ho_ten"] if nhan_vien else None
    if ten:
        trang_thai = "tat_ca"  # hỏi một người cụ thể thì lấy cả khi đã nghỉ
    ds = [nv for nv in ds_nhan_vien(conn)
          if (trang_thai == "tat_ca" or nv["trang_thai"] == trang_thai) and vi_tri in (None, nv["vi_tri"])
          and ten in (None, nv["ho_ten"])]
    # Hồ sơ: chỉ đưa TÊN mục còn thiếu (vd "Số CCCD"), không đưa SĐT, CCCD, địa chỉ, số tài khoản cho AI
    data = [{"ho_ten": nv["ho_ten"], "vi_tri": VI_TRI.get(nv["vi_tri"], nv["vi_tri"]),
             "trang_thai": "Đang làm" if nv["trang_thai"] == "dang_lam" else "Đã nghỉ",
             "ngay_vao": nv["ngay_vao"], "gia_gio": nv["gia_gio"], "ho_so_thieu": nv["truong_thieu"],
             # File hồ sơ: chỉ đưa SỐ file từng loại, không đưa tên hay nội dung file
             "file_ho_so": {LOAI_FILE[k]: n for k, n in nv["so_file"].items()}} for nv in ds]
    theo_vi_tri = {}
    for x in data:
        theo_vi_tri.setdefault(x["vi_tri"], []).append(x["ho_ten"])
    co_gia = [x for x in data if x["gia_gio"]]
    cao = max((x["gia_gio"] for x in co_gia), default=None)
    thap = min((x["gia_gio"] for x in co_gia), default=None)
    moi_nhat = max((x["ngay_vao"] for x in data), default=None)
    som_nhat = min((x["ngay_vao"] for x in data), default=None)
    tom_tat = {
        "so_nguoi": len(data),
        "so_nguoi_theo_vi_tri": {k: len(v) for k, v in theo_vi_tri.items()},
        "ten_theo_vi_tri": theo_vi_tri,
        "don_gia_cao_nhat": {"gia_gio": cao, "ai": [x["ho_ten"] for x in co_gia if x["gia_gio"] == cao]},
        "don_gia_thap_nhat": {"gia_gio": thap, "ai": [x["ho_ten"] for x in co_gia if x["gia_gio"] == thap]},
        # "Ai làm lâu nhất" = vào làm sớm nhất; code tìm sẵn (lần chạy thật: Moki tự so 7 ngày, bỏ sót 4 người)
        "lam_lau_nhat_vao_som_nhat": {"ngay_vao": som_nhat, "ai": [x["ho_ten"] for x in data if x["ngay_vao"] == som_nhat]},
        "vao_lam_moi_nhat": {"ngay": moi_nhat, "ai": [x["ho_ten"] for x in data if x["ngay_vao"] == moi_nhat]},
        "ho_so_du": [x["ho_ten"] for x in data if not x["ho_so_thieu"]],
        "ho_so_chua_du": [{"ho_ten": x["ho_ten"], "thieu": x["ho_so_thieu"]} for x in data if x["ho_so_thieu"]],
        # Ô Số CCCD: chỉ tên người đã nhập / chưa nhập, không có số (lần chạy thật: Moki tự suy thì bỏ sót người)
        "da_nhap_so_cccd": [x["ho_ten"] for x in data if "Số CCCD" not in x["ho_so_thieu"]],
        "chua_nhap_so_cccd": [x["ho_ten"] for x in data if "Số CCCD" in x["ho_so_thieu"]],
        # File hồ sơ (không bắt buộc) gom riêng một nhóm, để Moki không lẫn với các mục chữ còn thiếu ở trên
        "file_ho_so_pdf_anh": {
            "tong_so_file_theo_loai": {loai: sum(x["file_ho_so"][loai] for x in data) for loai in LOAI_FILE.values()},
            "chua_co_file_cccd_cong_chung": [x["ho_ten"] for x in data if not x["file_ho_so"]["CCCD công chứng"]],
            "chua_co_file_hop_dong_lao_dong": [x["ho_ten"] for x in data if not x["file_ho_so"]["Hợp đồng lao động"]],
        },
    }
    cho_ai = {"tom_tat": tom_tat, "nhan_vien": data}
    return "EmployeeTable", data, ({"luu_y": luu_y, **cho_ai} if luu_y else cho_ai)


def _ds_ca(ds) -> list:
    return [{"ho_ten": c["ho_ten"], "gio_vao": c["gio_vao"], "gio_ra": c["gio_ra"], "so_gio": c["so_gio"],
             "ca_lich": c["ca_lich"], "trang_thai": "Đã hủy" if c["trang_thai"] == "da_huy" else
             ("Đang trong ca" if c["dang_trong_ca"] else ("Thiếu Ra ca" if not c["gio_ra"] else "Đủ"))}
            for c in ds]


def _khoang_ngay(tu_ngay, den_ngay) -> tuple:
    tu, den = _ngay(tu_ngay, "tu_ngay"), _ngay(den_ngay, "den_ngay")
    if den < tu:
        raise LoiTool("den_ngay phải sau hoặc bằng tu_ngay")
    if (den - tu).days >= SO_NGAY_CHAM_CONG_TOI_DA:
        raise LoiTool(f"Khoảng ngày tối đa {SO_NGAY_CHAM_CONG_TOI_DA} ngày")
    return tu, den


def _cham_cong(conn, tu_ngay, den_ngay, nhan_vien=None):
    tu, den = _khoang_ngay(tu_ngay, den_ngay)
    nv_id = _tim_nhan_vien(conn, nhan_vien)["id"] if nhan_vien else None
    ds = sua_cong.ca_trong_thang(conn, tu.isoformat(), den.isoformat(), datetime.now(VN_TZ),
                                 doc_nguong(conn)["gio_qua_han_ra_ca"], nv_id)
    data = _ds_ca(ds)
    hop_le = [c for c in data if c["trang_thai"] != "Đã hủy"]
    cho_ai = {"so_ca": len(hop_le), "tong_gio_cac_ca_du_vao_ra": round(sum(c["so_gio"] or 0 for c in hop_le), 2),
              "ca": hop_le[:SO_DONG_CHO_AI], "con_nua": max(0, len(hop_le) - SO_DONG_CHO_AI)}
    return "ShiftTable", data, cho_ai


def _tong_gio_cong(conn, thang):
    tu, den = _khoang_thang(thang)
    data = [{"ho_ten": x["ho_ten"], "vi_tri": VI_TRI.get(x["vi_tri"], x["vi_tri"]),
             "gio_da_lam": x["gio_da_lam"], "gio_theo_lich": x["gio_theo_lich"],
             "thieu_ra_ca": x["thieu_ra_ca"], "thieu_vao_ca": x["thieu_vao_ca"], "ngoai_lich": x["ngoai_lich"]}
            for x in gio_cong_nhan_vien_dang_lam(conn, tu, den)]
    tom_tat = {
        "tong_gio_da_lam": round(sum(x["gio_da_lam"] for x in data), 1),
        "tong_gio_theo_lich_ca_thang": round(sum(x["gio_theo_lich"] for x in data), 1),
        "top3_da_lam": _top(data, "gio_da_lam"),
        "top3_theo_lich": _top(data, "gio_theo_lich"),
        "tong_ca_khong_bam_vao_ca": sum(x["thieu_vao_ca"] for x in data),
        "tong_ca_chua_bam_ra_ca": sum(x["thieu_ra_ca"] for x in data),
        "co_ca_ma_khong_bam_vao_ca": _co(data, "thieu_vao_ca"),
        "chua_bam_ra_ca": _co(data, "thieu_ra_ca"),
        "cham_cong_ngoai_lich": _co(data, "ngoai_lich"),
    }
    return "HoursChart", {"thang": thang, "nhan_vien": data}, {"thang": thang, "tom_tat": tom_tat, "nhan_vien": data}


def _khoang_ngay_tuy_chon(tu_ngay, den_ngay) -> tuple:
    """(tu, den) dạng "YYYY-MM-DD" khi lọc theo ngày; (None, None) khi không lọc."""
    if not (tu_ngay or den_ngay):
        return None, None
    if not (tu_ngay and den_ngay):
        raise LoiTool("Lọc theo ngày thì cần cả tu_ngay và den_ngay")
    tu, den = _ngay(tu_ngay, "tu_ngay").isoformat(), _ngay(den_ngay, "den_ngay").isoformat()
    if den < tu:
        raise LoiTool("den_ngay phải sau hoặc bằng tu_ngay")
    return tu, den


def _theo_nguoi(data) -> dict:
    dem = {}
    for c in data:
        dem[c["ho_ten"]] = dem.get(c["ho_ten"], 0) + 1
    return dem


def _ca_chua_ra(conn, tu_ngay=None, den_ngay=None):
    ds = sua_cong.ca_thieu_ra(conn, datetime.now(VN_TZ), doc_nguong(conn)["gio_qua_han_ra_ca"])
    tu, den = _khoang_ngay_tuy_chon(tu_ngay, den_ngay)
    cho_ai = {}
    if tu:
        ds = [c for c in ds if tu <= c["gio_vao"][:10] <= den]  # lọc theo ngày vào ca
        cho_ai = {"tu_ngay": tu, "den_ngay": den}
    data = _ds_ca(ds)
    theo_nguoi = _theo_nguoi(data)
    return "ShiftTable", data, {**cho_ai, "so_ca": len(data), "so_nguoi": len(theo_nguoi),
                                "so_ca_theo_nguoi": theo_nguoi, "ca": data[:SO_DONG_CHO_AI]}


def _ca_chua_vao(conn, tu_ngay=None, den_ngay=None):
    tu, den = _khoang_ngay_tuy_chon(tu_ngay, den_ngay)
    ds = sua_cong.ca_chua_vao(conn, datetime.now(VN_TZ), tu, den)
    # Dạng ShiftTable (danh mục chỉ 5 component); chưa có giờ vào nên ghi ngày vào cột Ca theo lịch
    data = [{"ho_ten": c["ho_ten"], "ngay": c["ngay"], "gio_vao": None, "gio_ra": None, "so_gio": None,
             "ca_lich": f"{c['ngay'][8:10]}/{c['ngay'][5:7]} {c['ca_lich']}", "trang_thai": "Chưa Vào ca"}
            for c in ds]
    theo_nguoi = _theo_nguoi(data)
    cho_ai = {"tu_ngay": tu, "den_ngay": den} if tu else {}
    return "ShiftTable", data, {**cho_ai, "so_ca": len(data), "so_nguoi": len(theo_nguoi),
                                "so_ca_theo_nguoi": theo_nguoi, "ca": data[:SO_DONG_CHO_AI],
                                "con_nua": max(0, len(data) - SO_DONG_CHO_AI)}


def _bang_luong(conn, thang, tai_khoan_id):
    # SPEC: tool bang_luong tự kiểm tra quyền chủ quán trong code, không dựa vào lời dặn model
    if tai_khoan_id is None or conn.execute(
            "SELECT 1 FROM tai_khoan WHERE id = ?", (tai_khoan_id,)).fetchone() is None:
        raise PermissionError("Chỉ chủ quán đã đăng nhập mới xem được bảng lương")
    bang = bang_luong_thang(conn, *_khoang_thang(thang))
    nv = bang["nhan_vien"]
    cho_ai = {"thang": bang["thang"], "tong_tien": bang["tong_tien"], "tong_gio": bang["tong_gio"],
              "phu_cap_dem_phan_tram": bang["phu_cap_dem"],
              "tom_tat": {"top3_so_tien": _top(nv, "so_tien"),
                          "tong_so_lan_tre": sum(x["so_lan_tre"] for x in nv),
                          "tong_ca_chua_bam_ra_ca": sum(x["thieu_ra_ca"] for x in nv),
                          "di_tre": _co(nv, "so_lan_tre"),
                          "chua_bam_ra_ca": _co(nv, "thieu_ra_ca")},
              "nhan_vien": [{"ho_ten": x["ho_ten"], "so_ca": x["so_ca"], "gio_cong": x["gio_cong"],
                             "phu_cap_dem": x["phu_cap_dem"], "so_tien": x["so_tien"],
                             "so_lan_tre": x["so_lan_tre"], "thieu_ra_ca": x["thieu_ra_ca"]}
                            for x in bang["nhan_vien"]]}
    return "PayrollTable", bang, cho_ai


def _kiem_tra_lich(conn, tuan):
    # Thử với qwen3:8b: hỏi "tuần trước" mà model hay truyền ngày của tuần này,
    # nên cho chọn tuan_nay / tuan_truoc và để code tự tính ngày.
    hom_nay = datetime.now(VN_TZ).date()
    d = {"tuan_nay": hom_nay, "tuan_truoc": hom_nay - timedelta(days=7)}.get(tuan) or _ngay(tuan, "tuan")
    kq = kiem_tra_tuan(conn, d - timedelta(days=d.weekday()))
    loai = ["lech_gio", "trung_gio", "qua_gio", "thieu_vi_tri", "di_tre", "ve_som", "vang"]
    ten_loai = {"lech_gio": "lệch giờ giữa người cùng vị trí", "trung_gio": "trùng giờ", "qua_gio": "quá giờ trong ngày",
                "thieu_vi_tri": "ca thiếu người", "di_tre": "đi trễ", "ve_som": "về sớm", "vang": "vắng mặt"}
    theo_nguoi = {}  # {"đi trễ": {"Yến": 1, ...}, ...} code đếm sẵn, model không phải tự đếm
    for k in ["di_tre", "ve_som", "vang", "qua_gio"]:
        dem = {}
        for x in kq[k]:
            dem[x["ten"]] = dem.get(x["ten"], 0) + 1
        if dem:
            theo_nguoi[ten_loai[k]] = dict(sorted(dem.items(), key=lambda x: -x[1]))
    cho_ai = {"tu_ngay": kq["tu_ngay"], "den_ngay": kq["den_ngay"],
              "tom_tat": {"tong_so_loi": sum(len(kq[k]) for k in loai),
                          "so_loi_tung_loai": {ten_loai[k]: len(kq[k]) for k in loai if kq[k]},
                          "so_lan_theo_nguoi": theo_nguoi,
                          "luong_uoc_tinh_tong": kq["luong_uoc_tinh"]["tong"]},
              # chỉ vài dòng đầu mỗi loại để model nêu ví dụ; KHÔNG dùng để đếm
              "vi_du_vai_dong_dau": {ten_loai[k]: kq[k][:3] for k in loai if kq[k]}}
    if kq["lech_gio"]:  # viết sẵn thành câu có đơn vị: model từng đọc "chenh: 44" thành 44 phút
        cho_ai["vi_du_vai_dong_dau"][ten_loai["lech_gio"]] = [
            f"{x['vi_tri']}: {x['nhieu_nhat']} {x['gio_nhieu']:g} giờ, {x['it_nhat']} {x['gio_it']:g} giờ, "
            f"chênh {x['chenh']:g} giờ trong tuần" for x in kq["lech_gio"][:3]]
    return "ScheduleCheck", kq, cho_ai


def _di_tre(conn, tu_ngay, den_ngay):
    tu, den = _khoang_ngay(tu_ngay, den_ngay)
    ds = di_tre_khoang(conn, tu.isoformat(), den.isoformat())
    # Dữ liệu dạng ShiftTable (danh mục component chỉ có 5 loại); cột Trạng thái ghi số phút trễ
    data = []
    for m in ds:
        c = m["cham_cong"]
        data.append({"ho_ten": m["ho_ten"], "gio_vao": c["gio_vao"].isoformat(),
                     "gio_ra": c["gio_ra"].isoformat() if c["gio_ra"] else None,
                     "so_gio": round((c["gio_ra"] - c["gio_vao"]).total_seconds() / 3600, 2) if c["gio_ra"] else None,
                     "ca_lich": m["ten_ca"], "trang_thai": f"Trễ {m['phut_tre']} phút"})
    theo_nguoi = {}
    for m in ds:
        theo_nguoi[m["ho_ten"]] = theo_nguoi.get(m["ho_ten"], 0) + 1
    cho_ai = {"tu_ngay": tu.isoformat(), "den_ngay": den.isoformat(), "so_lan_tre": len(ds),
              "so_nguoi_tre": len(theo_nguoi),
              "so_lan_theo_nguoi": dict(sorted(theo_nguoi.items(), key=lambda x: -x[1]))}
    return "ShiftTable", data, cho_ai


CAC_TOOL = {
    "danh_sach_nhan_vien": _danh_sach_nhan_vien,
    "cham_cong": _cham_cong,
    "tong_gio_cong": _tong_gio_cong,
    "ca_chua_ra": _ca_chua_ra,
    "ca_chua_vao": _ca_chua_vao,
    "bang_luong": _bang_luong,
    "kiem_tra_lich": _kiem_tra_lich,
    "di_tre": _di_tre,
}


def chay_tool(ten: str, tham_so: dict, tai_khoan_id: int | None) -> dict:
    """Chạy một tool, tự mở/đóng kết nối DB.
    Trả {"component", "data", "cho_ai", "tham_so"}; tham_so = các tham số THẬT SỰ đã dùng."""
    ham = CAC_TOOL.get(ten)
    if ham is None:
        raise LoiTool(f"Không có tool '{ten}'")
    # Model đôi khi gửi thừa tham số lạ hoặc giá trị rỗng: chỉ giữ tham số hàm nhận.
    # Tham số lạ bị bỏ qua thì phải báo lại cho model (xem bo_qua bên dưới), vì model tưởng kết quả
    # đã lọc theo đó: hỏi "tháng 12" mà ca_chua_ra (lúc chưa có ngày) trả mọi ca, model nói sai.
    cac_tham_so = list(inspect.signature(ham).parameters.values())[1:]  # bỏ conn
    nhan = {p.name for p in cac_tham_so} - {"tai_khoan_id"}
    gui = {k: v for k, v in (tham_so or {}).items() if v not in (None, "")}
    tham_so = {k: v for k, v in gui.items() if k in nhan}
    bo_qua = sorted(k for k in gui if k not in nhan)
    thieu = [p.name for p in cac_tham_so
             if p.default is p.empty and p.name != "tai_khoan_id" and p.name not in tham_so]
    if thieu:
        raise LoiTool(f"Tool {ten} thiếu tham số: {', '.join(thieu)}")
    if ten == "bang_luong":
        tham_so["tai_khoan_id"] = tai_khoan_id
    conn = get_connection()
    try:
        component, data, cho_ai = ham(conn, **tham_so)
    finally:
        conn.close()
    assert component in DANH_MUC_COMPONENT  # tool chỉ được trả component trong danh mục
    if bo_qua:
        cho_ai = {"luu_y": f"Tool {ten} KHÔNG nhận tham số {', '.join(bo_qua)}: kết quả KHÔNG lọc theo "
                           f"các tham số này, đừng nói như đã lọc.", **cho_ai}
    tham_so.pop("tai_khoan_id", None)
    return {"component": component, "data": data, "cho_ai": cho_ai, "tham_so": tham_so}
