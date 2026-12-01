import { tien } from "./tienIch.js";

export default function DonGia({ dong }) {
  // Giữa tháng đổi giá thì hiện cả 2 mức; tiền vẫn tính theo giá từng ngày
  if (dong.don_gia_dau === dong.don_gia_cuoi) return tien(dong.don_gia_cuoi);
  return `${tien(dong.don_gia_dau)} → ${tien(dong.don_gia_cuoi)}`;
}
