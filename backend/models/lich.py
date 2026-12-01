"""
Kiểm tra lịch ca và tính giờ công (SPEC mục "4. Xếp ca").

Chia 2 phần:
- kiem_tra_lich(), tinh_gio_cong(): hàm "thuần", chỉ nhận dữ liệu và trả kết quả,
  không đọc DB -> dễ test.
- kiem_tra_tuan(), gio_cong_khoang(): đọc dữ liệu từ DB rồi gọi 2 hàm trên.

Ca qua đêm: giờ kết thúc nhỏ hơn giờ bắt đầu (vd 22:00 -> 06:00) nghĩa là kết thúc
sáng hôm sau. Ca thuộc ô lịch của ngày bắt đầu, nhưng SỐ GIỜ được chia theo từng
ngày thật (22:00-06:00 thứ Hai = 2 giờ thứ Hai + 6 giờ thứ Ba).
"""

from datetime import date, datetime, timedelta, timezone

from core.db import VI_TRI

VN_TZ = timezone(timedelta(hours=7))


def thoi_diem(ngay: str, gio: str) -> datetime:
    """Ghép ngày "YYYY-MM-DD" và giờ "HH:MM" thành mốc thời gian giờ Việt Nam."""
    return datetime.fromisoformat(f"{ngay}T{gio}:00").replace(tzinfo=VN_TZ)


def la_ca_dem(ca: dict) -> bool:
    return ca["gio_ket_thuc"] <= ca["gio_bat_dau"]


def khoang_ca(ngay: str, ca: dict):
    """Mốc bắt đầu và kết thúc thật của một ca xếp vào `ngay` (ca đêm kết thúc hôm sau)."""
    bat_dau = thoi_diem(ngay, ca["gio_bat_dau"])
    ket_thuc = thoi_diem(ngay, ca["gio_ket_thuc"])
    if la_ca_dem(ca):
        ket_thuc += timedelta(days=1)
    return bat_dau, ket_thuc


def so_gio_ca(ca: dict) -> float:
    bat_dau, ket_thuc = khoang_ca("2000-01-01", ca)
    return (ket_thuc - bat_dau).total_seconds() / 3600


def chia_theo_ngay(bat_dau: datetime, ket_thuc: datetime) -> dict:
    """Chia một khoảng thời gian thành số giờ của từng ngày: {"YYYY-MM-DD": số giờ}."""
    ket_qua = {}
    moc = bat_dau
    while moc < ket_thuc:
        nua_dem_sau = datetime.combine(moc.date() + timedelta(days=1), datetime.min.time(), tzinfo=moc.tzinfo)
        het = min(ket_thuc, nua_dem_sau)
        ngay = moc.date().isoformat()
        ket_qua[ngay] = ket_qua.get(ngay, 0) + (het - moc).total_seconds() / 3600
        moc = het
    return ket_qua


def gia_tai_ngay(cac_muc_gia: list, ngay: str) -> int:
    """Đơn giá đang áp dụng vào `ngay`. cac_muc_gia: [(ap_dung_tu, gia_gio), ...]."""
    gia = 0
    for ap_dung_tu, gia_gio in sorted(cac_muc_gia):
        if ap_dung_tu <= ngay:
            gia = gia_gio
    # Chưa có giá nào trước ngày đó thì lấy giá sớm nhất (tránh ước tính ra 0đ)
    if gia == 0 and cac_muc_gia:
        gia = sorted(cac_muc_gia)[0][1]
    return gia


def cham_cong_khop(cham_cong: list, muc: dict, bat_dau: datetime, ket_thuc: datetime) -> list:
    """Các lần chấm công khớp một mục lịch: cùng người, vào ca cùng ngày, có thời gian chạm vào ca.
    Dùng chung cho "vắng" (kiểm tra lịch) và "thiếu Vào ca" (giờ công) để hai chỗ luôn khớp nhau."""
    return [
        c for c in cham_cong
        if c["nhan_vien_id"] == muc["nhan_vien_id"]
        and c["gio_vao"].date().isoformat() == muc["ngay"]
        and c["gio_vao"] < ket_thuc
        and (c["gio_ra"] is None or c["gio_ra"] > bat_dau)
    ]


def ca_khop(c: dict, lich: list, ca_mau: dict):
    """Ca trong lịch mà lần chấm công `c` thuộc về: (mục lịch, bắt đầu, kết thúc); None nếu không khớp.
    Cùng điều kiện với cham_cong_khop(); nhiều ca khớp thì lấy ca bắt đầu gần giờ vào nhất."""
    cac_ca = []
    for muc in lich:
        if muc["nhan_vien_id"] != c["nhan_vien_id"] or muc["ngay"] != c["gio_vao"].date().isoformat():
            continue
        bat_dau, ket_thuc = khoang_ca(muc["ngay"], ca_mau[muc["ca_mau_id"]])
        if c["gio_vao"] < ket_thuc and (c["gio_ra"] is None or c["gio_ra"] > bat_dau):
            cac_ca.append((muc, bat_dau, ket_thuc))
    if not cac_ca:
        return None
    return min(cac_ca, key=lambda x: abs((c["gio_vao"] - x[1]).total_seconds()))


def bat_dau_ca_khop(c: dict, lich: list, ca_mau: dict):
    """Giờ bắt đầu của ca khớp với lần chấm công `c`; None nếu không khớp ca nào."""
    khop = ca_khop(c, lich, ca_mau)
    return khop[1] if khop else None


def phan_loai_cham_cong(c: dict, lich: list, ca_mau: dict):
    """Một lần chấm công được tính công thế nào. Trả về (loại, khoảng tính công):
    - ("ngoai_lich", None): không khớp ca nào trong lịch -> 0 giờ
    - ("thieu_ra_ca", None): chưa bấm Ra ca -> 0 giờ
    - ("tinh_cong", (tu, den)): tính từ max(giờ vào, giờ bắt đầu ca) tới giờ ra.
      Đến sớm không được tính; vào trễ tính từ giờ vào thật; ra trễ vẫn tính."""
    bat_dau = bat_dau_ca_khop(c, lich, ca_mau)
    if bat_dau is None:
        return "ngoai_lich", None
    if c["gio_ra"] is None:
        return "thieu_ra_ca", None
    tu = max(c["gio_vao"], bat_dau)
    return "tinh_cong", (tu, max(tu, c["gio_ra"]))


def cham_cong_gan_nhat(cham_cong: list, muc: dict, bat_dau: datetime, ket_thuc: datetime):
    """Lần chấm công khớp mục lịch, có giờ vào gần giờ bắt đầu ca nhất; None nếu không có."""
    khop = cham_cong_khop(cham_cong, muc, bat_dau, ket_thuc)
    return min(khop, key=lambda x: abs((x["gio_vao"] - bat_dau).total_seconds())) if khop else None


def doi_chieu_cham_cong(muc: dict, bat_dau: datetime, ket_thuc: datetime,
                        cham_cong: list, phut_cho_phep: int):
    """So một mục lịch (đã kết thúc) với chấm công.
    Trả None nếu vắng; ngược lại (phút trễ, phút về sớm), 0 nếu không quá ngưỡng.
    Dùng chung cho Kiểm tra lịch (theo tuần) và bảng lương (đếm số lần trễ theo tháng)."""
    c = cham_cong_gan_nhat(cham_cong, muc, bat_dau, ket_thuc)
    if c is None:
        return None
    phut_tre = (c["gio_vao"] - bat_dau).total_seconds() / 60
    phut_som = 0
    if c["gio_ra"] is not None:  # ca thiếu Ra ca thì không xét về sớm
        phut_som = (ket_thuc - c["gio_ra"]).total_seconds() / 60
    return (round(phut_tre) if phut_tre > phut_cho_phep else 0,
            round(phut_som) if phut_som > phut_cho_phep else 0)


def ds_di_tre(ca_mau: dict, lich: list, cham_cong: list, phut_cho_phep: int,
              bay_gio: datetime, tu: str, den: str) -> list:
    """Từng ca đi trễ (quá phut_cho_phep), các ca có ngày bắt đầu trong [tu, den] và đã kết thúc.
    Mỗi mục: mục lịch + phut_tre + cham_cong (lần chấm công khớp ca đó)."""
    ds = []
    for muc in lich:
        if not tu <= muc["ngay"] <= den:
            continue
        bat_dau, ket_thuc = khoang_ca(muc["ngay"], ca_mau[muc["ca_mau_id"]])
        if ket_thuc > bay_gio:
            continue
        kq = doi_chieu_cham_cong(muc, bat_dau, ket_thuc, cham_cong, phut_cho_phep)
        if kq and kq[0]:
            ds.append({**muc, "phut_tre": kq[0],
                       "cham_cong": cham_cong_gan_nhat(cham_cong, muc, bat_dau, ket_thuc)})
    return ds


def dem_di_tre(ca_mau: dict, lich: list, cham_cong: list, phut_cho_phep: int,
               bay_gio: datetime, tu: str, den: str) -> dict:
    """Số lần đi trễ của từng nhân viên (đếm từ ds_di_tre)."""
    dem = {}
    for muc in ds_di_tre(ca_mau, lich, cham_cong, phut_cho_phep, bay_gio, tu, den):
        dem[muc["nhan_vien_id"]] = dem.get(muc["nhan_vien_id"], 0) + 1
    return dem


def tinh_gio_cong(ca_mau: dict, lich: list, cham_cong: list, nhan_vien_ids: list,
                  bay_gio: datetime, tu: str, den: str) -> dict:
    """Giờ công của từng nhân viên trong khoảng ngày [tu, den].

    lich và cham_cong nên gồm cả 1 ngày trước `tu`, để lấy được phần sau nửa đêm
    của ca đêm hôm trước.
    - gio_da_lam: giờ được tính công (xem phan_loai_cham_cong), chỉ phần rơi vào [tu, den]
    - thieu_ra_ca: số ca vào trong [tu, den] mà chưa có giờ ra (không cộng giờ)
    - ngoai_lich: số lần chấm công không khớp ca nào trong lịch (không cộng giờ)
    - thieu_vao_ca: số ca có lịch (ngày bắt đầu trong [tu, den]), đã kết thúc, không chấm công
    - gio_theo_lich: giờ được xếp trong lịch, chỉ phần rơi vào [tu, den]
    """
    trong_khoang = lambda ngay: tu <= ngay <= den
    kq = {nv_id: {"gio_da_lam": 0.0, "thieu_ra_ca": 0, "thieu_vao_ca": 0, "ngoai_lich": 0,
                  "gio_theo_lich": 0.0}
          for nv_id in nhan_vien_ids}
    for c in cham_cong:
        dong = kq.get(c["nhan_vien_id"])
        if dong is None:
            continue
        loai, khoang = phan_loai_cham_cong(c, lich, ca_mau)
        if loai != "tinh_cong":
            if trong_khoang(c["gio_vao"].date().isoformat()):
                dong[loai] += 1
            continue
        for ngay, gio in chia_theo_ngay(*khoang).items():
            if trong_khoang(ngay):
                dong["gio_da_lam"] += gio
    for muc in lich:
        dong = kq.get(muc["nhan_vien_id"])
        if dong is None:
            continue
        bat_dau, ket_thuc = khoang_ca(muc["ngay"], ca_mau[muc["ca_mau_id"]])
        for ngay, gio in chia_theo_ngay(bat_dau, ket_thuc).items():
            if trong_khoang(ngay):
                dong["gio_theo_lich"] += gio
        if (trong_khoang(muc["ngay"]) and ket_thuc <= bay_gio
                and not cham_cong_khop(cham_cong, muc, bat_dau, ket_thuc)):
            dong["thieu_vao_ca"] += 1
    for dong in kq.values():
        dong["gio_da_lam"] = round(dong["gio_da_lam"], 1)
        dong["gio_theo_lich"] = round(dong["gio_theo_lich"], 1)
    return kq


def kiem_tra_lich(
    cac_ngay: list,  # 7 ngày "YYYY-MM-DD" của tuần, từ thứ Hai
    ca_mau: dict,  # {id: {ten, gio_bat_dau, gio_ket_thuc, can_pha_che, can_phuc_vu, can_thu_ngan}}
    lich: list,  # [{ngay, ca_mau_id, nhan_vien_id}], nên gồm cả ngày trước thứ Hai (ca đêm)
    nhan_vien: dict,  # {id: {ho_ten, vi_tri, trang_thai}}
    cham_cong: list,  # [{nhan_vien_id, gio_vao: datetime, gio_ra: datetime | None}], chỉ ca hợp lệ
    don_gia: dict,  # {nhan_vien_id: [(ap_dung_tu, gia_gio), ...]}
    nguong: dict,  # {lech_gio_tuan, gio_toi_da_ngay, phut_tre_cho_phep}
    bay_gio: datetime,
) -> dict:
    ten = lambda nv_id: nhan_vien[nv_id]["ho_ten"]
    trong_tuan = lambda ngay: cac_ngay[0] <= ngay <= cac_ngay[-1]

    # Mỗi mục lịch kèm mốc bắt đầu/kết thúc thật và số giờ chia theo ngày
    cac_muc = []
    for muc in lich:
        ca = ca_mau[muc["ca_mau_id"]]
        bat_dau, ket_thuc = khoang_ca(muc["ngay"], ca)
        cac_muc.append({**muc, "ca": ca, "bat_dau": bat_dau, "ket_thuc": ket_thuc,
                        "gio_theo_ngay": chia_theo_ngay(bat_dau, ket_thuc)})

    # Giờ theo lịch của từng người từng ngày (chỉ ngày trong tuần)
    gio_nguoi_ngay = {}
    for m in cac_muc:
        for ngay, gio in m["gio_theo_ngay"].items():
            if trong_tuan(ngay):
                khoa = (m["nhan_vien_id"], ngay)
                gio_nguoi_ngay[khoa] = gio_nguoi_ngay.get(khoa, 0) + gio

    # ---- 1. Lệch giờ giữa nhân viên cùng vị trí (tính cả người 0 giờ) ----
    gio_tuan = {nv_id: 0.0 for nv_id, nv in nhan_vien.items() if nv["trang_thai"] == "dang_lam"}
    for (nv_id, _), gio in gio_nguoi_ngay.items():
        if nv_id in gio_tuan:
            gio_tuan[nv_id] += gio

    lech_gio = []
    for ma_vi_tri, ten_vi_tri in VI_TRI.items():
        cung_vi_tri = [nv_id for nv_id in gio_tuan if nhan_vien[nv_id]["vi_tri"] == ma_vi_tri]
        if len(cung_vi_tri) < 2:
            continue
        nhieu = max(cung_vi_tri, key=lambda x: gio_tuan[x])
        it = min(cung_vi_tri, key=lambda x: gio_tuan[x])
        chenh = gio_tuan[nhieu] - gio_tuan[it]
        if chenh > nguong["lech_gio_tuan"]:
            lech_gio.append({
                "vi_tri": ten_vi_tri,
                "nhieu_nhat": ten(nhieu), "gio_nhieu": round(gio_tuan[nhieu], 1),
                "it_nhat": ten(it), "gio_it": round(gio_tuan[it], 1),
                "chenh": round(chenh, 1),
            })

    # ---- 2a. Trùng giờ: so mốc thời gian thật, kể cả ca đêm chồng sang ca hôm sau ----
    trung_gio = []
    theo_nguoi = {}
    for m in cac_muc:
        theo_nguoi.setdefault(m["nhan_vien_id"], []).append(m)
    for nv_id, ds in theo_nguoi.items():
        ds.sort(key=lambda m: m["bat_dau"])
        for i in range(len(ds)):
            for j in range(i + 1, len(ds)):
                a, b = ds[i], ds[j]
                if b["bat_dau"] >= a["ket_thuc"]:
                    break  # đã sắp theo giờ bắt đầu nên các ca sau cũng không chồng với a
                if trong_tuan(a["ngay"]) or trong_tuan(b["ngay"]):
                    trung_gio.append({"ten": ten(nv_id), "ngay": a["ngay"], "ca_1": a["ca"]["ten"],
                                      "ngay_2": b["ngay"], "ca_2": b["ca"]["ten"]})
    trung_gio.sort(key=lambda x: (x["ngay"], x["ten"]))

    # ---- 2b. Quá giờ trong một ngày (giờ ca đêm đã chia theo ngày) ----
    qua_gio = [
        {"ten": ten(nv_id), "ngay": ngay, "so_gio": round(gio, 1)}
        for (nv_id, ngay), gio in sorted(gio_nguoi_ngay.items(), key=lambda x: (x[0][1], x[0][0]))
        if gio > nguong["gio_toi_da_ngay"]
    ]

    # ---- 3. Ca thiếu vị trí (mọi ca mẫu, mọi ngày trong tuần, theo ngày bắt đầu ca) ----
    thieu_vi_tri = []
    for ngay in cac_ngay:
        for ca_id, ca in sorted(ca_mau.items(), key=lambda x: x[1]["gio_bat_dau"]):
            nguoi_trong_ca = [m["nhan_vien_id"] for m in lich if m["ngay"] == ngay and m["ca_mau_id"] == ca_id]
            for ma_vi_tri, ten_vi_tri in VI_TRI.items():
                can = ca[f"can_{ma_vi_tri}"]
                co = sum(1 for nv_id in nguoi_trong_ca if nhan_vien[nv_id]["vi_tri"] == ma_vi_tri)
                if co < can:
                    thieu_vi_tri.append({"ngay": ngay, "ca": ca["ten"], "vi_tri": ten_vi_tri,
                                         "can": can, "co": co})

    # ---- 4. So với chấm công (ca trong tuần, đã kết thúc) ----
    di_tre, ve_som, vang = [], [], []
    for m in sorted(cac_muc, key=lambda m: m["bat_dau"]):
        if not trong_tuan(m["ngay"]) or m["ket_thuc"] > bay_gio:
            continue  # ca ngoài tuần, hoặc chưa kết thúc thì chưa so được
        thong_tin = {"ten": ten(m["nhan_vien_id"]), "ngay": m["ngay"], "ca": m["ca"]["ten"]}
        kq = doi_chieu_cham_cong(m, m["bat_dau"], m["ket_thuc"], cham_cong, nguong["phut_tre_cho_phep"])
        if kq is None:
            vang.append(thong_tin)
            continue
        phut_tre, phut_som = kq
        if phut_tre:
            di_tre.append({**thong_tin, "so_phut": phut_tre})
        if phut_som:
            ve_som.append({**thong_tin, "so_phut": phut_som})

    # ---- 5. Tổng lương ước tính: giờ từng ngày × đơn giá của đúng ngày đó ----
    theo_nv = {}
    for (nv_id, ngay), gio in gio_nguoi_ngay.items():
        gia = gia_tai_ngay(don_gia.get(nv_id, []), ngay)
        dong = theo_nv.setdefault(nv_id, {"ten": ten(nv_id), "so_gio": 0.0, "tien": 0.0})
        dong["so_gio"] += gio
        dong["tien"] += gio * gia
    bang_luong = sorted(
        ({"ten": d["ten"], "so_gio": round(d["so_gio"], 1), "tien": round(d["tien"])} for d in theo_nv.values()),
        key=lambda d: -d["tien"],
    )

    return {
        "tu_ngay": cac_ngay[0],
        "den_ngay": cac_ngay[-1],
        "lech_gio": lech_gio,
        "trung_gio": trung_gio,
        "qua_gio": qua_gio,
        "thieu_vi_tri": thieu_vi_tri,
        "di_tre": di_tre,
        "ve_som": ve_som,
        "vang": vang,
        "luong_uoc_tinh": {"tong": sum(d["tien"] for d in bang_luong), "theo_nhan_vien": bang_luong},
    }


def cac_ngay_trong_tuan(thu_hai: date) -> list:
    return [(thu_hai + timedelta(days=i)).isoformat() for i in range(7)]


CAC_NGUONG = ("lech_gio_tuan", "gio_toi_da_ngay", "phut_tre_cho_phep", "phut_vao_som", "gio_qua_han_ra_ca",
              "ngay_bao_het_han_may", "so_ngay_off_thang", "ngay_bao_truoc_off")


def doc_nguong(conn) -> dict:
    """Các ngưỡng lịch & chấm công (bảng cai_dat còn chứa cài đặt khác, vd phụ cấp đêm, khóa PIN)."""
    return {r["khoa"]: r["gia_tri"] for r in conn.execute("SELECT khoa, gia_tri FROM cai_dat")
            if r["khoa"] in CAC_NGUONG}


def _doc_lich_va_cham_cong(conn, tu: str, den: str):
    """Đọc ca mẫu, lịch và chấm công hợp lệ (theo ngày vào ca) trong khoảng [tu, den],
    lấy thêm 1 ngày trước `tu` để có phần sau nửa đêm của ca đêm hôm trước."""
    tu_som = (date.fromisoformat(tu) - timedelta(days=1)).isoformat()
    ca_mau = {r["id"]: dict(r) for r in conn.execute("SELECT * FROM ca_mau")}
    lich = [dict(r) for r in conn.execute(
        "SELECT ngay, ca_mau_id, nhan_vien_id FROM lich_ca WHERE ngay BETWEEN ? AND ?", (tu_som, den))]
    cham_cong = [
        {"nhan_vien_id": r["nhan_vien_id"],
         "gio_vao": datetime.fromisoformat(r["gio_vao"]),
         "gio_ra": datetime.fromisoformat(r["gio_ra"]) if r["gio_ra"] else None}
        for r in conn.execute(
            "SELECT nhan_vien_id, gio_vao, gio_ra FROM ca_lam "
            "WHERE trang_thai = 'hop_le' AND substr(gio_vao, 1, 10) BETWEEN ? AND ?", (tu_som, den))
    ]
    return ca_mau, lich, cham_cong


def gio_cong_khoang(conn, tu: str, den: str) -> dict:
    """Giờ công của mọi nhân viên trong khoảng ngày [tu, den], dạng {nhan_vien_id: {...}}."""
    ca_mau, lich, cham_cong = _doc_lich_va_cham_cong(conn, tu, den)
    ids = [r["id"] for r in conn.execute("SELECT id FROM nhan_vien")]
    return tinh_gio_cong(ca_mau, lich, cham_cong, ids, datetime.now(VN_TZ), tu, den)


def kiem_tra_tuan(conn, thu_hai: date) -> dict:
    """Đọc dữ liệu tuần bắt đầu từ `thu_hai` trong DB rồi kiểm tra."""
    cac_ngay = cac_ngay_trong_tuan(thu_hai)
    ca_mau, lich, cham_cong = _doc_lich_va_cham_cong(conn, cac_ngay[0], cac_ngay[-1])
    nhan_vien = {r["id"]: dict(r) for r in conn.execute(
        "SELECT id, ho_ten, vi_tri, trang_thai FROM nhan_vien")}
    don_gia = {}
    for r in conn.execute("SELECT nhan_vien_id, ap_dung_tu, gia_gio FROM don_gia"):
        don_gia.setdefault(r["nhan_vien_id"], []).append((r["ap_dung_tu"], r["gia_gio"]))

    return kiem_tra_lich(cac_ngay, ca_mau, lich, nhan_vien, cham_cong, don_gia,
                         doc_nguong(conn), datetime.now(VN_TZ))


def di_tre_khoang(conn, tu: str, den: str) -> list:
    """Đọc DB rồi liệt kê từng ca đi trễ trong [tu, den] (dùng cho tool di_tre của Moki).
    Mỗi mục thêm ho_ten và ten_ca."""
    ca_mau, lich, cham_cong = _doc_lich_va_cham_cong(conn, tu, den)
    ten = {r["id"]: r["ho_ten"] for r in conn.execute("SELECT id, ho_ten FROM nhan_vien")}
    ds = ds_di_tre(ca_mau, lich, cham_cong, doc_nguong(conn)["phut_tre_cho_phep"],
                   datetime.now(VN_TZ), tu, den)
    for muc in ds:
        muc["ho_ten"] = ten.get(muc["nhan_vien_id"], "?")
        muc["ten_ca"] = ca_mau[muc["ca_mau_id"]]["ten"]
    return sorted(ds, key=lambda m: (m["ngay"], m["ho_ten"]))


def gio_cong_nhan_vien_dang_lam(conn, tu: str, den: str) -> list:
    """Giờ đã làm thật + giờ theo lịch của nhân viên đang làm trong [tu, den].
    Dùng chung cho biểu đồ Giờ làm (trang Xếp ca) và tool tong_gio_cong của Moki."""
    gio_cong = gio_cong_khoang(conn, tu, den)
    dang_lam = conn.execute(
        "SELECT id, ho_ten, vi_tri FROM nhan_vien WHERE trang_thai = 'dang_lam'"
    ).fetchall()
    ket_qua = [{**dict(nv), **gio_cong[nv["id"]]} for nv in dang_lam]
    # Người nhiều giờ theo lịch lên trên
    ket_qua.sort(key=lambda x: (-x["gio_theo_lich"], -x["gio_da_lam"], x["ho_ten"]))
    return ket_qua
