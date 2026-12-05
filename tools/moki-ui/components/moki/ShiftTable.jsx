import KhungBang from "./KhungBang.jsx";

// "2026-11-03T06:00:00+07:00" -> "03/11 06:00"
export function hienGio(iso) {
  if (!iso) return "—";
  return `${iso.slice(8, 10)}/${iso.slice(5, 7)} ${iso.slice(11, 16)}`;
}

// thamSo là tham số backend THẬT SỰ đã dùng để lọc (không phải tham số model gửi)
export default function ShiftTable({ data, thamSo, tool }) {
  const phu = [
    thamSo.nhan_vien,
    thamSo.tu_ngay && `${thamSo.tu_ngay} → ${thamSo.den_ngay}`,
    tool === "ca_chua_ra"
      ? `${data.length} ca chưa bấm Ra ca`
      : tool === "ca_chua_vao"
        ? `${data.length} ca có lịch chưa bấm Vào`
        : `${data.length} ca`,
  ]
    .filter(Boolean)
    .join(" · ");
  return (
    <KhungBang tieuDe="Ca làm" phu={phu}>
      {data.length === 0 ? (
        <p className="chu-phu">Không có ca nào.</p>
      ) : (
        <table className="bang">
          <thead>
            <tr>
              <th>Nhân viên</th>
              <th>Giờ vào</th>
              <th>Giờ ra</th>
              <th className="so">Số giờ</th>
              <th>Ca theo lịch</th>
              <th>Trạng thái</th>
            </tr>
          </thead>
          <tbody>
            {data.map((c, i) => (
              <tr
                key={i}
                className={c.trang_thai === "Đã hủy" ? "dong-da-huy" : ""}
              >
                <td>
                  <strong>{c.ho_ten}</strong>
                </td>
                <td>{hienGio(c.gio_vao)}</td>
                <td>{hienGio(c.gio_ra)}</td>
                <td className="so">{c.so_gio ?? "—"}</td>
                <td>
                  {c.ca_lich || <span className="chu-phu">Ngoài lịch</span>}
                </td>
                <td>
                  {c.trang_thai === "Thiếu Ra ca" || c.trang_thai === "Chưa Vào ca" ? (
                    <span className="thong-bao-loi-chu">{c.trang_thai}</span>
                  ) : (
                    c.trang_thai
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </KhungBang>
  );
}
