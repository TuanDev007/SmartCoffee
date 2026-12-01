export const THU = ["CN", "T2", "T3", "T4", "T5", "T6", "T7"];

export const ngayNgan = (ngay) => {
  const [y, m, d] = ngay.split("-").map(Number);
  return `${THU[new Date(y, m - 1, d).getDay()]} ${String(d).padStart(2, "0")}/${String(m).padStart(2, "0")}`;
};

// Gọi API quầy. Lỗi trả về { thong_diep, so_giay } để hiện đếm ngược khi bị khóa.
export async function goiQuay(duongDan, duLieu) {
  const res = await fetch(duongDan, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(duLieu),
  });
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const d = data?.detail;
    const loi = new Error(
      typeof d === "string" ? d : d?.thong_diep || `Lỗi ${res.status}`,
    );
    loi.ma = res.status;
    loi.soGiay = d?.so_giay || 0;
    throw loi;
  }
  return data;
}

// Ngày dạng "YYYY-MM-DD" (theo lịch, không lệch múi giờ)
export const chuoiNgay = (y, m, d) =>
  `${y}-${String(m).padStart(2, "0")}-${String(d).padStart(2, "0")}`;

// Gọi API quầy cho các nút nhỏ (hủy đơn, đổi ca...): trả về câu thông báo hoặc lỗi.
// Lỗi máy bị thu hồi / màn hình khóa thì chuyển cho màn hình chính xử lý.
export function dungNutQuay(pin, onDoi, onLoiMay, setLoi, setKetQua) {
  return async (duongDan, duLieu = {}) => {
    setLoi(null);
    setKetQua(null);
    try {
      const kq = await goiQuay(duongDan, { pin, ...duLieu });
      if (kq?.thong_diep) setKetQua(kq.thong_diep);
      await onDoi();
      return true;
    } catch (err) {
      if (err.ma === 403 || err.ma === 429) onLoiMay(err);
      else setLoi(err.message);
      return false;
    }
  };
}
