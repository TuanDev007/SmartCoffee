"""
Kiểm tra lịch ca theo tuần (SPEC mục "4. Xếp ca").

Chia 2 phần:
- kiem_tra_lich(): hàm "thuần", chỉ nhận dữ liệu và trả kết quả, không đọc DB -> dễ test.
- kiem_tra_tuan(): đọc dữ liệu một tuần từ DB rồi gọi kiem_tra_lich().
"""

from datetime import date, datetime, timedelta, timezone

from db import VI_TRI

VN_TZ = timezone(timedelta(hours=7))


def thoi_diem(ngay: str, gio: str) -> datetime:
    """Ghép ngày "YYYY-MM-DD" và giờ "HH:MM" thành mốc thời gian giờ Việt Nam."""
    return datetime.fromisoformat(f"{ngay}T{gio}:00").replace(tzinfo=VN_TZ)


def so_gio_ca(ca: dict) -> float:
    bat_dau = datetime.strptime(ca["gio_bat_dau"], "%H:%M")
    ket_thuc = datetime.strptime(ca["gio_ket_thuc"], "%H:%M")
    return (ket_thuc - bat_dau).total_seconds() / 3600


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


def kiem_tra_lich(
    cac_ngay: list,  # 7 ngày "YYYY-MM-DD" của tuần, từ thứ Hai
    ca_mau: dict,  # {id: {ten, gio_bat_dau, gio_ket_thuc, can_pha_che, can_phuc_vu, can_thu_ngan}}
    lich: list,  # [{ngay, ca_mau_id, nhan_vien_id}]
    nhan_vien: dict,  # {id: {ho_ten, vi_tri, trang_thai}}
    cham_cong: list,  # [{nhan_vien_id, gio_vao: datetime, gio_ra: datetime | None}], chỉ ca hợp lệ
    don_gia: dict,  # {nhan_vien_id: [(ap_dung_tu, gia_gio), ...]}
    nguong: dict,  # {lech_gio_tuan, gio_toi_da_ngay, phut_tre_cho_phep}
    bay_gio: datetime,
) -> dict:
    ten = lambda nv_id: nhan_vien[nv_id]["ho_ten"]

    # ---- 1. Lệch giờ giữa nhân viên cùng vị trí (tính cả người 0 giờ) ----
    gio_tuan = {nv_id: 0.0 for nv_id, nv in nhan_vien.items() if nv["trang_thai"] == "dang_lam"}
    for muc in lich:
        if muc["nhan_vien_id"] in gio_tuan:
            gio_tuan[muc["nhan_vien_id"]] += so_gio_ca(ca_mau[muc["ca_mau_id"]])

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

    # ---- 2. Trùng giờ / quá giờ trong một ngày ----
    theo_nguoi_ngay = {}
    for muc in lich:
        theo_nguoi_ngay.setdefault((muc["nhan_vien_id"], muc["ngay"]), []).append(ca_mau[muc["ca_mau_id"]])

    trung_gio, qua_gio = [], []
    for (nv_id, ngay), cac_ca in sorted(theo_nguoi_ngay.items(), key=lambda x: (x[0][1], x[0][0])):
        cac_ca = sorted(cac_ca, key=lambda c: c["gio_bat_dau"])
        for i in range(len(cac_ca)):
            for j in range(i + 1, len(cac_ca)):
                # Hai ca chồng giờ: ca sau bắt đầu trước khi ca trước kết thúc
                if cac_ca[j]["gio_bat_dau"] < cac_ca[i]["gio_ket_thuc"]:
                    trung_gio.append({"ten": ten(nv_id), "ngay": ngay,
                                      "ca_1": cac_ca[i]["ten"], "ca_2": cac_ca[j]["ten"]})
        tong = sum(so_gio_ca(c) for c in cac_ca)
        if tong > nguong["gio_toi_da_ngay"]:
            qua_gio.append({"ten": ten(nv_id), "ngay": ngay, "so_gio": round(tong, 1)})

    # ---- 3. Ca thiếu vị trí (mọi ca mẫu, mọi ngày trong tuần) ----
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

    # ---- 4. So với chấm công (chỉ ca đã kết thúc) ----
    di_tre, ve_som, vang = [], [], []
    for muc in sorted(lich, key=lambda m: (m["ngay"], ca_mau[m["ca_mau_id"]]["gio_bat_dau"])):
        ca = ca_mau[muc["ca_mau_id"]]
        bat_dau = thoi_diem(muc["ngay"], ca["gio_bat_dau"])
        ket_thuc = thoi_diem(muc["ngay"], ca["gio_ket_thuc"])
        if ket_thuc > bay_gio:
            continue  # ca chưa kết thúc thì chưa so được
        # Chấm công khớp: cùng người, cùng ngày, có khoảng thời gian chạm vào ca
        khop = [
            c for c in cham_cong
            if c["nhan_vien_id"] == muc["nhan_vien_id"]
            and c["gio_vao"].date().isoformat() == muc["ngay"]
            and c["gio_vao"] < ket_thuc
            and (c["gio_ra"] is None or c["gio_ra"] > bat_dau)
        ]
        thong_tin = {"ten": ten(muc["nhan_vien_id"]), "ngay": muc["ngay"], "ca": ca["ten"]}
        if not khop:
            vang.append(thong_tin)
            continue
        c = min(khop, key=lambda x: abs((x["gio_vao"] - bat_dau).total_seconds()))
        phut_tre = (c["gio_vao"] - bat_dau).total_seconds() / 60
        if phut_tre > nguong["phut_tre_cho_phep"]:
            di_tre.append({**thong_tin, "so_phut": round(phut_tre)})
        if c["gio_ra"] is not None:  # ca thiếu Ra ca thì không xét về sớm
            phut_som = (ket_thuc - c["gio_ra"]).total_seconds() / 60
            if phut_som > nguong["phut_tre_cho_phep"]:
                ve_som.append({**thong_tin, "so_phut": round(phut_som)})

    # ---- 5. Tổng lương ước tính theo lịch ----
    theo_nv = {}
    for muc in lich:
        gio = so_gio_ca(ca_mau[muc["ca_mau_id"]])
        gia = gia_tai_ngay(don_gia.get(muc["nhan_vien_id"], []), muc["ngay"])
        dong = theo_nv.setdefault(muc["nhan_vien_id"], {"ten": ten(muc["nhan_vien_id"]), "so_gio": 0.0, "tien": 0.0})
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


def doc_nguong(conn) -> dict:
    return {r["khoa"]: r["gia_tri"] for r in conn.execute("SELECT khoa, gia_tri FROM cai_dat")}


def kiem_tra_tuan(conn, thu_hai: date) -> dict:
    """Đọc dữ liệu tuần bắt đầu từ `thu_hai` trong DB rồi kiểm tra."""
    cac_ngay = cac_ngay_trong_tuan(thu_hai)
    tu, den = cac_ngay[0], cac_ngay[-1]

    ca_mau = {r["id"]: dict(r) for r in conn.execute("SELECT * FROM ca_mau")}
    lich = [dict(r) for r in conn.execute(
        "SELECT ngay, ca_mau_id, nhan_vien_id FROM lich_ca WHERE ngay BETWEEN ? AND ?", (tu, den))]
    nhan_vien = {r["id"]: dict(r) for r in conn.execute(
        "SELECT id, ho_ten, vi_tri, trang_thai FROM nhan_vien")}
    cham_cong = [
        {"nhan_vien_id": r["nhan_vien_id"],
         "gio_vao": datetime.fromisoformat(r["gio_vao"]),
         "gio_ra": datetime.fromisoformat(r["gio_ra"]) if r["gio_ra"] else None}
        for r in conn.execute(
            "SELECT nhan_vien_id, gio_vao, gio_ra FROM ca_lam "
            "WHERE trang_thai = 'hop_le' AND substr(gio_vao, 1, 10) BETWEEN ? AND ?", (tu, den))
    ]
    don_gia = {}
    for r in conn.execute("SELECT nhan_vien_id, ap_dung_tu, gia_gio FROM don_gia"):
        don_gia.setdefault(r["nhan_vien_id"], []).append((r["ap_dung_tu"], r["gia_gio"]))

    return kiem_tra_lich(cac_ngay, ca_mau, lich, nhan_vien, cham_cong, don_gia,
                         doc_nguong(conn), datetime.now(VN_TZ))
