export const THU = ["CN", "T2", "T3", "T4", "T5", "T6", "T7"];

// "2026-12-03T06:00:00+07:00" -> "T5 03/12 06:00"
export function hienGio(iso) {
  if (!iso) return "—";
  const [ngay, gio] = iso.split("T");
  const [y, m, d] = ngay.split("-").map(Number);
  return `${THU[new Date(y, m - 1, d).getDay()]} ${String(d).padStart(2, "0")}/${String(m).padStart(2, "0")} ${gio.slice(0, 5)}`;
}
