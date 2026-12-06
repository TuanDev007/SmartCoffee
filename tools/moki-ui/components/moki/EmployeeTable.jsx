import KhungBang from "./KhungBang.jsx";
import { tien } from "./tienIch.js";

export default function EmployeeTable({ data }) {
  return (
    <KhungBang tieuDe="Nhân viên" phu={`${data.length} người`}>
      <table className="bang">
        <thead>
          <tr>
            <th>Họ tên</th>
            <th>Vị trí</th>
            <th>Trạng thái</th>
            <th>Ngày vào</th>
            <th className="so">Đơn giá/giờ</th>
            <th>Hồ sơ</th>
          </tr>
        </thead>
        <tbody>
          {data.map((nv) => (
            <tr key={nv.ho_ten}>
              <td>
                <strong>{nv.ho_ten}</strong>
              </td>
              <td>{nv.vi_tri}</td>
              <td>{nv.trang_thai}</td>
              <td>{nv.ngay_vao}</td>
              <td className="so">{nv.gia_gio ? tien(nv.gia_gio) : "—"}</td>
              <td>
                {/* ho_so_thieu không có ở kết quả cũ đã lưu trước bản này */}
                {nv.ho_so_thieu?.length ? (
                  <span className="thong-bao-loi-chu">
                    Thiếu: {nv.ho_so_thieu.join(", ")}
                  </span>
                ) : (
                  "Đủ"
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </KhungBang>
  );
}
