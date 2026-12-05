// Hàm xử lý tháng dạng "YYYY-MM", dùng chung cho bộ chọn tháng và các trang.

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
