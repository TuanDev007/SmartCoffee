export const THU = ["CN", "T2", "T3", "T4", "T5", "T6", "T7"];

// "2026-12-03T06:00:00+07:00" -> "T5 03/12 06:00"
export function hienGio(iso) {
  if (!iso) return "—";
  const [ngay, gio] = iso.split("T");
  const [y, m, d] = ngay.split("-").map(Number);
  return `${THU[new Date(y, m - 1, d).getDay()]} ${String(d).padStart(2, "0")}/${String(m).padStart(2, "0")} ${gio.slice(0, 5)}`;
}

// "2026-12-03" -> "T5 03/12"
export function hienNgay(ngay) {
  return hienGio(`${ngay}T00:00`).slice(0, -6);
}

// 15 -> "15 phút", 600 -> "10 giờ", 75 -> "1 giờ 15 phút"
export function hienPhut(phut) {
  const gio = Math.floor(phut / 60);
  const le = phut % 60;
  return [gio && `${gio} giờ`, le && `${le} phút`].filter(Boolean).join(" ") || "0 phút";
}

// Trạng thái của ca chưa có giờ công (hoặc giờ Ra chờ xác nhận); null nếu ca đã đủ (hoặc đã hủy).
// "chua_vao" = ca theo lịch đã kết thúc mà chưa có bản ghi Vào (backend trả id = null, có lich_ca_id).
// ca.chua_vao = dòng đã hủy trong Lịch sử ca mà ca lịch của nó vẫn chưa Vào (backend gắn thêm lich_ca_id).
export function trangThaiThieu(ca) {
  if (ca.trang_thai === "chua_vao" || ca.chua_vao) return "Chưa Vào ca";
  if (ca.trang_thai === "hop_le" && !ca.gio_ra)
    return ca.dang_trong_ca ? "Đang trong ca" : "Thiếu Ra ca";
  // Giờ Ra vượt ca lịch cuối / phủ qua khoảng nghỉ: phần vượt chưa tính lương cho tới khi xác nhận
  if (ca.can_xac_nhan_ra)
    return `Cần xác nhận giờ Ra (+${hienPhut(ca.phut_vuot_lich)})`;
  return null;
}

// Khóa React cho một dòng: bản ghi chấm công dùng id, ca chưa Vào dùng id của lịch
export const khoaCa = (ca) => (ca.id != null ? `cc-${ca.id}` : `lich-${ca.lich_ca_id}`);
