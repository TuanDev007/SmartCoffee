// Bộ chọn tháng dùng chung (trang Nhân sự và Xếp ca). Tháng dạng "YYYY-MM".

// Tháng hiện tại theo giờ máy, vd "2026-12"
export function thangHienTai() {
  const d = new Date();
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
}

// Cộng/trừ số tháng, vd congThang("2026-12", 1) = "2027-01"
export function congThang(thang, soThang) {
  const [nam, t] = thang.split("-").map(Number);
  const d = new Date(nam, t - 1 + soThang, 1);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}`;
}

// "2026-11" -> "11/2026"
export function hienThang(thang) {
  return `${thang.slice(5)}/${thang.slice(0, 4)}`;
}

// 3 nút: tháng trước / tháng này / tháng sau
export function NutChonThang({ thang, doiThang }) {
  return (
    <div className="thao-tac">
      <button className="nut" onClick={() => doiThang(congThang(thang, -1))}>
        ← Tháng trước
      </button>
      <button className="nut" onClick={() => doiThang(thangHienTai())}>
        Tháng này
      </button>
      <button className="nut" onClick={() => doiThang(congThang(thang, 1))}>
        Tháng sau →
      </button>
    </div>
  );
}
