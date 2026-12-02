import { trangThaiThieu } from "./tienIch.js";

// Nhãn trạng thái của ca chưa có giờ công: "Đang trong ca" (vàng), "Chưa Vào ca" / "Thiếu Ra ca" (chữ đỏ).
export default function NhanTrangThai({ ca }) {
  const tt = trangThaiThieu(ca);
  if (!tt) return null;
  return tt === "Đang trong ca" ? (
    <span className="trang-thai-don cho_duyet">{tt}</span>
  ) : (
    <span className="thong-bao-loi-chu">{tt}</span>
  );
}
