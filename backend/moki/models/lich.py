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

import sqlite3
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


def ngay_sau(ngay: str, so_ngay: int = 1) -> str:
    """"YYYY-MM-DD" cộng thêm so_ngay ngày (số âm = lùi lại)."""
    return (date.fromisoformat(ngay) + timedelta(days=so_ngay)).isoformat()


def cham_cong_khop(cham_cong: list, muc: dict, lich: list, ca_mau: dict) -> list:
    """Các lần chấm công xác nhận một mục lịch (xem cac_ca_khop): cùng người, vào ca cùng ngày
    (hoặc ngày hôm trước, khi làm liền từ ca qua đêm sang); mỗi lần chấm công bắt đầu từ ca gần giờ vào nhất,
    chỉ nối sang các ca liền nhau theo lịch (hoặc ca cùng ngày sau khoảng nghỉ khi giờ Ra đã được chủ quán
    xác nhận). Vd lần Vào ca sáng chưa Ra không làm ca tối cùng ngày thành "đã Vào".
    Dùng chung cho "vắng" (kiểm tra lịch), "thiếu Vào ca" (giờ công) và ca chưa Vào (sửa công) để các chỗ luôn khớp nhau.
    lich phải gồm mọi ca của người đó từ ngày hôm trước tới ngày của muc; cham_cong gồm cả ngày hôm trước."""
    ngay_vao_duoc = (muc["ngay"], ngay_sau(muc["ngay"], -1))
    ket_qua = []
    for c in cham_cong:
        if c["nhan_vien_id"] != muc["nhan_vien_id"] or c["gio_vao"].date().isoformat() not in ngay_vao_duoc:
            continue
        # cùng người, cùng ngày, cùng ca mẫu = cùng mục lịch
        if any(m["ngay"] == muc["ngay"] and m["ca_mau_id"] == muc["ca_mau_id"]
               for m, _, _ in cac_ca_khop(c, lich, ca_mau)):
            ket_qua.append(c)
    return ket_qua


def ca_khop(c: dict, lich: list, ca_mau: dict):
    """Ca ĐẦU trong lịch mà lần chấm công `c` thuộc về: (mục lịch, bắt đầu, kết thúc); None nếu không khớp.
    Cùng người, cùng ngày vào ca, có thời gian chạm vào ca; chạm nhiều ca thì lấy ca bắt đầu gần giờ vào nhất."""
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


def _ca_tu_ngay(muc: dict, lich: list, ca_mau: dict) -> list:
    """Mọi ca cùng người với `muc`, ngày bắt đầu là ngày của `muc` hoặc ngày hôm sau (để nối ca qua nửa đêm),
    sắp theo giờ bắt đầu: [(mục lịch, bắt đầu, kết thúc)]."""
    cac_ngay = (muc["ngay"], ngay_sau(muc["ngay"]))
    ds = [(m, *khoang_ca(m["ngay"], ca_mau[m["ca_mau_id"]])) for m in lich
          if m["nhan_vien_id"] == muc["nhan_vien_id"] and m["ngay"] in cac_ngay]
    return sorted(ds, key=lambda x: x[1])


def chuoi_ca_lien(dau: tuple, lich: list, ca_mau: dict) -> list:
    """Ca `dau` (mục lịch, bắt đầu, kết thúc) và các ca liền sau nó theo lịch
    (giờ kết thúc ca trước = giờ bắt đầu ca sau, kể cả ca ngày hôm sau, vd Khuya 22–06 + Sáng 06–12).
    Dùng cho ca đang mở (chưa có giờ Ra)."""
    chuoi = [dau]
    for m, bd, kt in _ca_tu_ngay(dau[0], lich, ca_mau):
        if bd == chuoi[-1][2]:
            chuoi.append((m, bd, kt))
    return chuoi


def cac_ca_khop(c: dict, lich: list, ca_mau: dict) -> list:
    """Các ca lịch mà lần chấm công `c` xác nhận: [(mục lịch, bắt đầu, kết thúc)] theo giờ; [] nếu ngoài lịch.
    - Ca đầu: ca_khop() (ca bắt đầu gần giờ vào nhất).
    - Nối thêm ca liền sau (kết thúc ca trước = bắt đầu ca sau) khi giờ Ra qua giờ bắt đầu ca đó
      (ra giữa ca sau vẫn khớp, chỉ là về sớm). Ca liền sau có thể thuộc ngày hôm sau (ca qua đêm nối ca sáng).
    - Ca cùng ngày sau một khoảng nghỉ chưa xếp lịch: chỉ nối khi giờ Ra đã được chủ quán xác nhận
      (c["ra_da_xac_nhan"]). Ca ngày hôm sau có khoảng nghỉ ở giữa thì không nối.
    - Chưa có giờ Ra: chỉ ca đầu."""
    dau = ca_khop(c, lich, ca_mau)
    if dau is None:
        return []
    ds = [dau]
    if c["gio_ra"] is None:
        return ds
    for m, bd, kt in _ca_tu_ngay(dau[0], lich, ca_mau):
        if bd < ds[-1][2]:
            continue  # ca đầu, ca trước nó, hoặc ca chồng giờ
        if c["gio_ra"] <= bd:
            break
        if bd == ds[-1][2] or (c.get("ra_da_xac_nhan") and m["ngay"] == dau[0]["ngay"]):
            ds.append((m, bd, kt))
        else:
            break  # có khoảng nghỉ, giờ Ra chưa xác nhận: không tự nối
    return ds


def phut_vuot_ca(c: dict, lich: list, ca_mau: dict) -> tuple:
    """(tổng phút giờ Ra vượt ca cuối được TỰ khớp, số phút đầu được miễn xác nhận).
    Miễn tối đa c["phut_mien_ra"] phút (ngưỡng ra trễ miễn xác nhận, mặc định 0 = tắt);
    giờ Ra đã qua giờ bắt đầu một ca sau khoảng nghỉ thì không miễn phút nào. (0, 0) nếu không vượt / ngoài lịch / chưa Ra."""
    ds = cac_ca_khop({**c, "ra_da_xac_nhan": False}, lich, ca_mau)
    if not ds or c["gio_ra"] is None or c["gio_ra"] <= ds[-1][2]:
        return 0, 0
    cuoi = ds[-1][2]
    tong = round((c["gio_ra"] - max(c["gio_vao"], cuoi)).total_seconds() / 60)
    qua_ca_sau = any(cuoi <= bd < c["gio_ra"] for _, bd, _ in _ca_tu_ngay(ds[0][0], lich, ca_mau))
    return tong, 0 if qua_ca_sau else min(tong, c.get("phut_mien_ra", 0))


def phut_cho_xac_nhan_ra(c: dict, lich: list, ca_mau: dict) -> int:
    """Số phút giờ Ra vượt ca cuối được tự khớp (vượt ca lịch, hoặc phủ qua khoảng nghỉ giữa ca), trừ phần được miễn.
    > 0 nghĩa là cần chủ quán xác nhận giờ Ra (dù đã xác nhận hay chưa). 0 nếu không vượt / đã miễn hết / ngoài lịch / chưa Ra."""
    tong, mien = phut_vuot_ca(c, lich, ca_mau)
    return tong - mien


def phan_loai_cham_cong(c: dict, lich: list, ca_mau: dict):
    """Một lần chấm công được tính công thế nào. Trả về (loại, các khoảng tính công):
    - ("ngoai_lich", []): không khớp ca nào trong lịch -> 0 giờ
    - ("thieu_ra_ca", []): chưa bấm Ra ca -> 0 giờ
    - ("tinh_cong", [(tu, den), ...]): phần giờ nằm trong từng ca khớp (cac_ca_khop):
      đến sớm không tính; vào trễ tính từ giờ vào thật; khoảng nghỉ giữa ca không tính.
      Phần giờ Ra vượt ca cuối tính đủ khi giờ Ra đã được xác nhận; chưa xác nhận thì chỉ tính số phút được miễn
      (phut_vuot_ca), phần còn lại chờ xác nhận."""
    ds = cac_ca_khop(c, lich, ca_mau)
    if not ds:
        return "ngoai_lich", []
    if c["gio_ra"] is None:
        return "thieu_ra_ca", []
    khoang = []
    for _, bd, kt in ds:
        tu, den = max(c["gio_vao"], bd), min(c["gio_ra"], kt)
        if tu < den:
            khoang.append((tu, den))
    cuoi = ds[-1][2]
    if c["gio_ra"] > cuoi:
        tu = max(c["gio_vao"], cuoi)
        if c.get("ra_da_xac_nhan"):
            khoang.append((tu, c["gio_ra"]))
        else:
            mien = phut_vuot_ca(c, lich, ca_mau)[1]
            if mien:
                khoang.append((tu, min(c["gio_ra"], tu + timedelta(minutes=mien))))
    return "tinh_cong", khoang


def cham_cong_gan_nhat(cham_cong: list, muc: dict, bat_dau: datetime, lich: list, ca_mau: dict):
    """Lần chấm công thuộc mục lịch, có giờ vào gần giờ bắt đầu ca nhất; None nếu không có."""
    khop = cham_cong_khop(cham_cong, muc, lich, ca_mau)
    return min(khop, key=lambda x: abs((x["gio_vao"] - bat_dau).total_seconds())) if khop else None


def doi_chieu_cham_cong(muc: dict, bat_dau: datetime, ket_thuc: datetime,
                        cham_cong: list, phut_cho_phep: int, lich: list, ca_mau: dict):
    """So một mục lịch (đã kết thúc) với chấm công.
    Trả None nếu vắng; ngược lại (phút trễ, phút về sớm), 0 nếu không quá ngưỡng.
    Dùng chung cho Kiểm tra lịch (theo tuần) và bảng lương (đếm số lần trễ theo tháng)."""
    c = cham_cong_gan_nhat(cham_cong, muc, bat_dau, lich, ca_mau)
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
        kq = doi_chieu_cham_cong(muc, bat_dau, ket_thuc, cham_cong, phut_cho_phep, lich, ca_mau)
        if kq and kq[0]:
            ds.append({**muc, "phut_tre": kq[0],
                       "cham_cong": cham_cong_gan_nhat(cham_cong, muc, bat_dau, lich, ca_mau)})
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
        for tu_den in khoang:
            for ngay, gio in chia_theo_ngay(*tu_den).items():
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
                and not cham_cong_khop(cham_cong, muc, lich, ca_mau)):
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
    cham_cong: list,  # [{nhan_vien_id, gio_vao: datetime, gio_ra: datetime | None, ra_da_xac_nhan}], chỉ ca hợp lệ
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
        kq = doi_chieu_cham_cong(m, m["bat_dau"], m["ket_thuc"], cham_cong, nguong["phut_tre_cho_phep"], lich, ca_mau)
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
              "ngay_bao_het_han_may", "so_ngay_off_thang", "ngay_bao_truoc_off", "phut_mien_xac_nhan_ra")


def doc_nguong(conn) -> dict:
    """Các ngưỡng lịch & chấm công (bảng cai_dat còn chứa cài đặt khác, vd phụ cấp đêm, khóa PIN)."""
    # Database cũ chưa có dòng phut_mien_xac_nhan_ra (chưa chạy core.db): coi như 0 = tắt.
    # Đây là giá trị đang dùng (hiện trong Cài đặt); tính công dùng lich_su_mien_ra theo giờ Vào.
    return {"phut_mien_xac_nhan_ra": 0,
            **{r["khoa"]: r["gia_tri"] for r in conn.execute("SELECT khoa, gia_tri FROM cai_dat")
               if r["khoa"] in CAC_NGUONG}}


KHOA_MIEN_RA = "phut_mien_xac_nhan_ra"


def lich_su_mien_ra(conn) -> list:
    """Các lần đổi ngưỡng ra trễ miễn xác nhận: [(hiệu lực từ: datetime, số phút)] theo thời gian.
    Database cũ chưa có bảng lich_su_nguong (chưa chạy core.db): coi như chưa đổi lần nào (= 0)."""
    try:
        rows = conn.execute("SELECT hieu_luc_tu, gia_tri FROM lich_su_nguong WHERE khoa = ? ORDER BY hieu_luc_tu, id",
                            (KHOA_MIEN_RA,)).fetchall()
    except sqlite3.OperationalError as loi:
        if "no such table" in str(loi):
            return []
        raise
    return [(datetime.fromisoformat(r["hieu_luc_tu"]), int(r["gia_tri"])) for r in rows]


def mien_ra_tai(lich_su: list, gio_vao: datetime) -> int:
    """Ngưỡng ra trễ miễn xác nhận có hiệu lực tại giờ Vào của một lượt chấm công; chưa có lần đổi nào = 0 (tắt)."""
    phut = 0
    for hieu_luc_tu, gia_tri in lich_su:
        if hieu_luc_tu <= gio_vao:
            phut = gia_tri
    return phut


def luu_mien_ra(conn, phut: int, bay_gio: datetime) -> None:
    """Lưu ngưỡng ra trễ miễn xác nhận mới. Chỉ thêm dòng lịch sử khi giá trị đổi (không sửa / xóa dòng cũ);
    cai_dat giữ giá trị đang dùng để hiện trong Cài đặt. Không tự commit.
    Database cũ chưa có bảng lich_su_nguong: báo lỗi ValueError, không tự tạo bảng."""
    lich_su = lich_su_mien_ra(conn)
    if mien_ra_tai(lich_su, bay_gio) != phut:
        try:
            conn.execute("INSERT INTO lich_su_nguong (khoa, gia_tri, hieu_luc_tu) VALUES (?, ?, ?)",
                         (KHOA_MIEN_RA, phut, bay_gio.isoformat()))
        except sqlite3.OperationalError as loi:
            if "no such table" in str(loi):
                raise ValueError("Database cần cập nhật (chạy python -m core.db) trước khi đổi ngưỡng ra trễ")
            raise
    conn.execute("INSERT INTO cai_dat (khoa, gia_tri) VALUES (?, ?) "
                 "ON CONFLICT(khoa) DO UPDATE SET gia_tri = excluded.gia_tri", (KHOA_MIEN_RA, phut))


def _doc_lich_va_cham_cong(conn, tu: str, den: str):
    """Đọc ca mẫu, lịch và chấm công hợp lệ (theo ngày vào ca) trong khoảng [tu, den].
    Lấy thêm 1 ngày trước `tu` (phần sau nửa đêm của ca đêm hôm trước) và lịch 1 ngày sau `den`
    (để ca qua đêm cuối khoảng nối được với ca sáng hôm sau)."""
    tu_som = ngay_sau(tu, -1)
    lich_su_mien = lich_su_mien_ra(conn)
    ca_mau = {r["id"]: dict(r) for r in conn.execute("SELECT * FROM ca_mau")}
    lich = [dict(r) for r in conn.execute(
        "SELECT ngay, ca_mau_id, nhan_vien_id FROM lich_ca WHERE ngay BETWEEN ? AND ?", (tu_som, ngay_sau(den)))]
    cham_cong = [
        {"nhan_vien_id": r["nhan_vien_id"],
         "gio_vao": datetime.fromisoformat(r["gio_vao"]),
         "gio_ra": datetime.fromisoformat(r["gio_ra"]) if r["gio_ra"] else None,
         "ra_da_xac_nhan": bool(r["ra_da_xac_nhan"]),
         "phut_mien_ra": mien_ra_tai(lich_su_mien, datetime.fromisoformat(r["gio_vao"]))}
        for r in conn.execute(
            "SELECT nhan_vien_id, gio_vao, gio_ra, (ra_xac_nhan IS NOT NULL AND ra_xac_nhan = gio_ra) AS ra_da_xac_nhan "
            "FROM ca_lam "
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
