export const THU = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"];

// "2026-11-30" -> "T2 30/11"
export function ngayNgan(chuoiNgay) {
  const d = new Date(chuoiNgay + "T00:00:00");
  return `${THU[(d.getDay() + 6) % 7]} ${chuoiNgay.slice(8, 10)}/${chuoiNgay.slice(5, 7)}`;
}
