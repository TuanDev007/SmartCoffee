"""
Bảng lương theo tháng (SPEC bước 6) và xuất file Excel.

Cách tính:
- Chỉ ca làm hợp lệ có cả giờ vào và giờ ra, khớp ca trong lịch; ca thiếu Ra ca và
  chấm công ngoài lịch chỉ đếm, không tính tiền.
- Một lần chấm công có thể xác nhận nhiều ca liền nhau (lich.cac_ca_khop). Giờ công là phần giờ nằm
  trong các ca đó: đến sớm không tính, vào trễ tính từ giờ vào thật, khoảng nghỉ giữa ca không tính.
  Phần giờ Ra vượt ca cuối chỉ tính khi chủ quán đã xác nhận giờ Ra (lich.phan_loai_cham_cong).
  Chia theo từng ngày thật (ca qua đêm cuối tháng chia sang tháng sau).
- Tiền = giờ từng ngày × đơn giá của đúng ngày đó.
- Phụ cấp đêm = phần giờ làm trong khoảng 22h–6h × đơn giá ngày đó × mức % đêm.

tinh_bang_luong() là hàm "thuần" (không đọc DB) để dễ test; bang_luong_thang() đọc DB rồi gọi nó.
"""

from datetime import datetime, timedelta
from io import BytesIO

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill

from models.lich import (
    VN_TZ,
    _doc_lich_va_cham_cong,
    chia_theo_ngay,
    cac_ca_khop,
    dem_di_tre,
    doc_nguong,
    gia_tai_ngay,
    phan_loai_cham_cong,
)

GIO_DEM_BAT_DAU = 22
GIO_DEM_KET_THUC = 6
PHU_CAP_DEM_TOI_THIEU = 30  # % theo Điều 98 BLLĐ 2019


def ma_nhan_vien(nhan_vien_id: int) -> str:
    return f"NV{nhan_vien_id:02d}"


def gio_dem_theo_ngay(bat_dau: datetime, ket_thuc: datetime) -> dict:
    """Phần giờ nằm trong 22h–6h của khoảng [bat_dau, ket_thuc], chia theo ngày thật."""
    ket_qua = {}
    ngay = bat_dau.date() - timedelta(days=1)  # khung đêm hôm trước có thể kéo tới 6h sáng nay
    while ngay <= ket_thuc.date():
        dem_tu = datetime.combine(ngay, datetime.min.time(), tzinfo=bat_dau.tzinfo) + timedelta(hours=GIO_DEM_BAT_DAU)
        dem_den = dem_tu + timedelta(hours=24 - GIO_DEM_BAT_DAU + GIO_DEM_KET_THUC)
        tu, den = max(bat_dau, dem_tu), min(ket_thuc, dem_den)
        if tu < den:
            for d, gio in chia_theo_ngay(tu, den).items():
                ket_qua[d] = ket_qua.get(d, 0) + gio
        ngay += timedelta(days=1)
    return ket_qua


def tinh_bang_luong(nhan_vien: dict, ca_mau: dict, lich: list, cham_cong: list, don_gia: dict,
                    phu_cap_dem: int, so_lan_tre: dict, tu: str, den: str) -> dict:
    """
    nhan_vien: {id: {ho_ten, so_cccd, ngan_hang, so_tai_khoan}}
    ca_mau, lich: để ghép mỗi lần chấm công với ca đã xếp (lich nên gồm cả 1 ngày trước `tu`)
    cham_cong: [{nhan_vien_id, gio_vao, gio_ra | None, ra_da_xac_nhan}] chỉ ca hợp lệ, nên gồm cả 1 ngày trước `tu`
    don_gia: {id: [(ap_dung_tu, gia_gio), ...]}; phu_cap_dem: % (vd 30)
    so_lan_tre: {id: số lần}; tu, den: ngày đầu và cuối tháng "YYYY-MM-DD"
    """
    trong_thang = lambda ngay: tu <= ngay <= den
    dong = {}

    def lay_dong(nv_id):
        if nv_id not in dong:
            dong[nv_id] = {"so_ca": 0, "thieu_ra_ca": 0, "ngoai_lich": 0, "gio_cong": 0.0, "gio_dem": 0.0,
                           "tien_thuong": 0.0, "phu_cap": 0.0}
        return dong[nv_id]

    for c in cham_cong:
        nv_id = c["nhan_vien_id"]
        if nv_id not in nhan_vien:
            continue
        vao_trong_thang = trong_thang(c["gio_vao"].date().isoformat())
        loai, khoang = phan_loai_cham_cong(c, lich, ca_mau)
        if loai != "tinh_cong":  # thiếu Ra ca / ngoài lịch: chỉ đếm, không tính tiền
            if vao_trong_thang:
                lay_dong(nv_id)[loai] += 1
            continue
        gio_ngay, gio_dem = {}, {}  # cộng các khoảng tính công (nhiều ca, phần vượt đã xác nhận)
        for tu_den in khoang:
            for n, g in chia_theo_ngay(*tu_den).items():
                gio_ngay[n] = gio_ngay.get(n, 0) + g
            for n, g in gio_dem_theo_ngay(*tu_den).items():
                gio_dem[n] = gio_dem.get(n, 0) + g
        gio_ngay = {n: g for n, g in gio_ngay.items() if trong_thang(n)}
        if not gio_ngay and not vao_trong_thang:
            continue  # ca của ngày trước tháng, kết thúc trước nửa đêm
        d = lay_dong(nv_id)
        # mỗi ca lịch được xác nhận đếm 1 lần, vào tháng của ngày bắt đầu ca đó (ca qua đêm nối sang ngày 1 tháng sau)
        d["so_ca"] += sum(1 for m, _, _ in cac_ca_khop(c, lich, ca_mau) if trong_thang(m["ngay"]))
        for ngay, gio in gio_ngay.items():
            d["gio_cong"] += gio
            d["tien_thuong"] += gio * gia_tai_ngay(don_gia.get(nv_id, []), ngay)
        for ngay, gio in gio_dem.items():
            if trong_thang(ngay):
                d["gio_dem"] += gio
                d["phu_cap"] += gio * gia_tai_ngay(don_gia.get(nv_id, []), ngay) * phu_cap_dem / 100

    cac_dong = []
    for nv_id, d in dong.items():
        nv = nhan_vien[nv_id]
        gia = don_gia.get(nv_id, [])
        phu_cap = round(d["phu_cap"])
        cac_dong.append({
            "id": nv_id,
            "ma_nv": ma_nhan_vien(nv_id),
            "ho_ten": nv["ho_ten"],
            "so_cccd": nv["so_cccd"],
            "ngan_hang": nv["ngan_hang"],
            "so_tai_khoan": nv["so_tai_khoan"],
            "so_ca": d["so_ca"],
            "don_gia_dau": gia_tai_ngay(gia, tu),
            "don_gia_cuoi": gia_tai_ngay(gia, den),
            "gio_cong": round(d["gio_cong"], 2),
            "gio_dem": round(d["gio_dem"], 2),
            "phu_cap_dem": phu_cap,
            "so_tien": round(d["tien_thuong"]) + phu_cap,
            "so_lan_tre": so_lan_tre.get(nv_id, 0),
            "thieu_ra_ca": d["thieu_ra_ca"],
            "ngoai_lich": d["ngoai_lich"],
        })
    cac_dong.sort(key=lambda x: x["id"])
    return {
        "thang": tu[:7],
        "phu_cap_dem": phu_cap_dem,
        "nhan_vien": cac_dong,
        "tong_tien": sum(x["so_tien"] for x in cac_dong),
        "tong_gio": round(sum(x["gio_cong"] for x in cac_dong), 2),
    }


def bang_luong_thang(conn, tu: str, den: str) -> dict:
    """Đọc DB rồi tính bảng lương tháng [tu, den]."""
    ca_mau, lich, cham_cong = _doc_lich_va_cham_cong(conn, tu, den)
    nhan_vien = {r["id"]: dict(r) for r in conn.execute(
        "SELECT id, ho_ten, so_cccd, ngan_hang, so_tai_khoan FROM nhan_vien")}
    don_gia = {}
    for r in conn.execute("SELECT nhan_vien_id, ap_dung_tu, gia_gio FROM don_gia"):
        don_gia.setdefault(r["nhan_vien_id"], []).append((r["ap_dung_tu"], r["gia_gio"]))
    tre = dem_di_tre(ca_mau, lich, cham_cong, doc_nguong(conn)["phut_tre_cho_phep"],
                     datetime.now(VN_TZ), tu, den)
    return tinh_bang_luong(nhan_vien, ca_mau, lich, cham_cong, don_gia, doc_phu_cap_dem(conn), tre, tu, den)


def doc_phu_cap_dem(conn) -> int:
    row = conn.execute("SELECT gia_tri FROM cai_dat WHERE khoa = 'phu_cap_dem'").fetchone()
    return row["gia_tri"] if row else PHU_CAP_DEM_TOI_THIEU


# ---------- Xuất Excel ----------

COT_EXCEL = [
    # (tiêu đề, khóa, độ rộng, định dạng số hoặc None = chữ)
    ("Mã NV", "ma_nv", 8, None),
    ("Họ tên", "ho_ten", 22, None),
    ("Số CCCD", "so_cccd", 15, None),  # để dạng chữ, không mất số 0 ở đầu
    ("Ngân hàng", "ngan_hang", 14, None),
    ("Số tài khoản", "so_tai_khoan", 18, None),
    ("Số ca", "so_ca", 7, "0"),
    ("Đơn giá/giờ", "don_gia", 16, None),
    ("Giờ công", "gio_cong", 10, "0.00"),
    ("Giờ đêm", "gio_dem", 9, "0.00"),
    ("Phụ cấp đêm", "phu_cap_dem", 13, "#,##0"),
    ("Số tiền", "so_tien", 14, "#,##0"),
    ("Số lần trễ", "so_lan_tre", 10, "0"),
    ("Thiếu Ra ca", "thieu_ra_ca", 11, "0"),
    ("Ngoài lịch", "ngoai_lich", 11, "0"),
]


def chu_don_gia(dong: dict) -> str:
    """ "22.000" hoặc "22.000 → 25.000" nếu giữa tháng đổi giá."""
    so = lambda x: f"{x:,}".replace(",", ".")
    if dong["don_gia_dau"] == dong["don_gia_cuoi"]:
        return so(dong["don_gia_cuoi"])
    return f"{so(dong['don_gia_dau'])} → {so(dong['don_gia_cuoi'])}"


def tao_file_excel(bang: dict) -> bytes:
    wb = Workbook()
    ws = wb.active
    nam, thang = bang["thang"].split("-")
    ws.title = f"Luong {thang}-{nam}"

    ws.append([f"BẢNG LƯƠNG THÁNG {thang}/{nam}"])
    ws["A1"].font = Font(bold=True, size=14)
    ws.append([f"Phụ cấp làm đêm (22h–6h): {bang['phu_cap_dem']}%. Ca thiếu Ra ca hoặc ngoài lịch chưa được tính tiền; đến sớm không tính công."])
    ws.append([])
    ws.append([tieu_de for tieu_de, *_ in COT_EXCEL])
    dong_tieu_de = ws.max_row
    for o in ws[dong_tieu_de]:
        o.font = Font(bold=True, color="FFFFFF")
        o.fill = PatternFill("solid", fgColor="355872")
        o.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for nv in bang["nhan_vien"]:
        ws.append([chu_don_gia(nv) if khoa == "don_gia" else nv[khoa] for _, khoa, *_ in COT_EXCEL])

    # Dòng tổng
    ws.append(["", "TỔNG"] + [""] * 5 + [bang["tong_gio"], "",
              sum(x["phu_cap_dem"] for x in bang["nhan_vien"]), bang["tong_tien"], "", ""])
    for o in ws[ws.max_row]:
        o.font = Font(bold=True)

    for i, (_, _, rong, dinh_dang) in enumerate(COT_EXCEL, start=1):
        cot = ws.cell(row=dong_tieu_de, column=i).column_letter
        ws.column_dimensions[cot].width = rong
        for hang in range(dong_tieu_de + 1, ws.max_row + 1):
            o = ws.cell(row=hang, column=i)
            if dinh_dang:
                o.number_format = dinh_dang
            else:
                o.number_format = "@"  # dạng chữ
    ws.freeze_panes = ws.cell(row=dong_tieu_de + 1, column=3)

    luu = BytesIO()
    wb.save(luu)
    return luu.getvalue()


def doc_lai_excel(noi_dung: bytes) -> list:
    """Đọc lại file Excel thành danh sách dòng (dùng trong test)."""
    ws = load_workbook(BytesIO(noi_dung)).active
    return [list(r) for r in ws.iter_rows(values_only=True)]
