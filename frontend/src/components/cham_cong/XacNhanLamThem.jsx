import { useEffect, useState } from "react";
import { goiApi } from "../../api.js";
import { hienThang } from "../../thang.js";
import { VI_TRI } from "../../viTri.js";
import NhanTrangThai from "./NhanTrangThai.jsx";
import NutCa from "./NutCa.jsx";
import { hienGio, hienNgay, khoaCa } from "./tienIch.js";

// Card "Xác nhận giờ làm thêm": lượt Ra trễ (vượt ca lịch hoặc vào khoảng nghỉ giữa ca) quá ngưỡng miễn xác nhận,
// chủ quán chưa xác nhận. Xác nhận xong thì lượt đó rời card (vẫn còn trong Lịch sử ca).
export default function XacNhanLamThem({ lanTai, moHopThoai }) {
  const [ds, setDs] = useState([]);
  const [loi, setLoi] = useState(null);

  useEffect(() => {
    goiApi("/api/sua-cong/cho-xac-nhan")
      .then(setDs)
      .catch((err) => setLoi(err.message));
  }, [lanTai]);

  // Lọc theo tháng của ngày bắt đầu ca, giống card Ca thiếu check in-out; "" = tất cả tháng
  const [thang, setThang] = useState("");
  const cacThang = [...new Set(ds.map((ca) => ca.ngay.slice(0, 7)))].sort();
  const thangLoc = cacThang.includes(thang) ? thang : "";
  const hien = thangLoc ? ds.filter((ca) => ca.ngay.startsWith(thangLoc)) : ds;

  return (
    <section className="phan-sua-cong">
      <div className="card-dau">
        <div>
          <h2>Xác nhận giờ làm thêm {ds.length > 0 && `(${ds.length})`}</h2>
          <p className="chu-phu">
            Nhân viên Ra trễ quá số phút được tự tính (chỉnh trong Cài đặt).
            Phần chờ xác nhận chưa được tính lương. Hỏi lại nhân viên rồi xác
            nhận, hoặc sửa giờ Ra nếu bấm nhầm.
          </p>
        </div>
      </div>
      <label className="o-nhap" style={{ maxWidth: 220 }}>
        Tháng
        <select value={thangLoc} onChange={(e) => setThang(e.target.value)}>
          <option value="">Tất cả tháng</option>
          {cacThang.map((t) => (
            <option key={t} value={t}>
              {hienThang(t)} ({ds.filter((ca) => ca.ngay.startsWith(t)).length})
            </option>
          ))}
        </select>
      </label>
      {loi && <p className="thong-bao-loi">{loi}</p>}
      {hien.length === 0 ? (
        <p className="chu-phu">Không có lượt nào chờ xác nhận.</p>
      ) : (
        <div className="bang-cuon">
          <table className="bang">
            <thead>
              <tr>
                <th>Nhân viên</th>
                <th>Ca theo lịch</th>
                <th>Giờ vào</th>
                <th>Giờ ra</th>
                <th>Trạng thái</th>
                <th className="so">Thao tác</th>
              </tr>
            </thead>
            <tbody>
              {hien.map((ca) => (
                <tr key={khoaCa(ca)}>
                  <td>
                    <strong>{ca.ho_ten}</strong>
                    <div className="chu-phu">{VI_TRI[ca.vi_tri]}</div>
                  </td>
                  <td>
                    {hienNgay(ca.ngay)} · {ca.ca_lich}
                  </td>
                  <td>{hienGio(ca.gio_vao)}</td>
                  <td>{hienGio(ca.gio_ra)}</td>
                  <td>
                    <NhanTrangThai ca={ca} />
                  </td>
                  <td className="so">
                    <NutCa ca={ca} moHopThoai={moHopThoai} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}
