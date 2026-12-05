import { hienThang } from "../../thang.js";
import KhungBang from "./KhungBang.jsx";
import { gio, tien } from "./tienIch.js";

export default function PayrollTable({ data }) {
  return (
    <KhungBang
      tieuDe={`Bảng lương ${hienThang(data.thang)}`}
      phu={`Tổng ${gio(data.tong_gio)} giờ · ${tien(data.tong_tien)} · phụ cấp đêm ${data.phu_cap_dem}%`}
      nut={
        // Link tải thẳng file; cookie đăng nhập được gửi kèm vì cùng địa chỉ
        <a
          className="nut nut-chinh"
          href={`/api/bang-luong/excel?thang=${data.thang}`}
          download
        >
          Xuất Excel
        </a>
      }
    >
      {data.nhan_vien.length === 0 ? (
        <p className="chu-phu">Tháng này chưa có ai có công.</p>
      ) : (
        <table className="bang">
          <thead>
            <tr>
              <th>Mã NV</th>
              <th>Họ tên</th>
              <th className="so">Số ca</th>
              <th className="so">Giờ công</th>
              <th className="so">Phụ cấp đêm</th>
              <th className="so">Số tiền</th>
              <th className="so">Thiếu Ra ca</th>
            </tr>
          </thead>
          <tbody>
            {data.nhan_vien.map((x) => (
              <tr key={x.id}>
                <td>{x.ma_nv}</td>
                <td>
                  <strong>{x.ho_ten}</strong>
                </td>
                <td className="so">{x.so_ca}</td>
                <td className="so">{gio(x.gio_cong)}</td>
                <td className="so">{tien(x.phu_cap_dem)}</td>
                <td className="so">
                  <strong>{tien(x.so_tien)}</strong>
                </td>
                <td className="so">{x.thieu_ra_ca}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </KhungBang>
  );
}
