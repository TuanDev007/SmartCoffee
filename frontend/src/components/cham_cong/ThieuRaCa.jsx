import { useEffect, useState } from "react";
import { goiApi } from "../../api.js";
import { hienThang } from "../../thang.js";
import { VI_TRI } from "../../viTri.js";
import NutCa from "./NutCa.jsx";
import { hienGio } from "./tienIch.js";

export default function ThieuRaCa({ lanTai, moHopThoai, thongBao }) {
  const [ds, setDs] = useState([]);
  const [loi, setLoi] = useState(null);

  useEffect(() => {
    goiApi("/api/sua-cong/thieu-ra-ca")
      .then(setDs)
      .catch((err) => setLoi(err.message));
  }, [lanTai]);

  // Lọc theo tháng của giờ vào; "" = tất cả tháng. Danh sách tháng lấy từ chính các ca đang thiếu.
  const [thang, setThang] = useState("");
  const cacThang = [...new Set(ds.map((ca) => ca.gio_vao.slice(0, 7)))].sort();
  // Tháng đang chọn hết ca thiếu (đã sửa xong) thì quay về "Tất cả tháng"
  const thangLoc = cacThang.includes(thang) ? thang : "";
  const hien = thangLoc
    ? ds.filter((ca) => ca.gio_vao.startsWith(thangLoc))
    : ds;

  return (
    <section className="phan-sua-cong">
      <div className="card-dau">
        <div>
          <h2>Ca thiếu check in-out {ds.length > 0 && `(${ds.length})`}</h2>
          <p className="chu-phu">
            Ca chưa bấm Ra ca chưa được tính lương. Nhập giờ ra cho đúng, hoặc
            hủy nếu chấm nhầm.
          </p>
        </div>
        <button
          className="nut nut-chinh"
          onClick={() => moHopThoai({ kieu: "them", ca: null })}
        >
          + Thêm ca tay
        </button>
      </div>
      <label className="o-nhap" style={{ maxWidth: 220 }}>
        Tháng
        <select value={thangLoc} onChange={(e) => setThang(e.target.value)}>
          <option value="">Tất cả tháng</option>
          {cacThang.map((t) => (
            <option key={t} value={t}>
              {hienThang(t)} (
              {ds.filter((ca) => ca.gio_vao.startsWith(t)).length})
            </option>
          ))}
        </select>
      </label>
      {thongBao && <p className="thong-bao-ok">{thongBao}</p>}
      {loi && <p className="thong-bao-loi">{loi}</p>}
      {hien.length === 0 ? (
        <p className="chu-phu">Không có ca nào thiếu check in-out.</p>
      ) : (
        <div className="bang-cuon">
          <table className="bang">
            <thead>
              <tr>
                <th>Nhân viên</th>
                <th>Giờ vào</th>
                <th>Ca theo lịch</th>
                <th className="so">Thao tác</th>
              </tr>
            </thead>
            <tbody>
              {hien.map((ca) => (
                <tr key={ca.id}>
                  <td>
                    <strong>{ca.ho_ten}</strong>
                    <div className="chu-phu">
                      {VI_TRI[ca.vi_tri]}
                      {ca.trang_thai_nv !== "dang_lam" && " · đã nghỉ"}
                    </div>
                  </td>
                  <td>
                    {hienGio(ca.gio_vao)}
                    {ca.dang_trong_ca && (
                      <div>
                        <span className="trang-thai-don cho_duyet">
                          Đang trong ca
                        </span>
                      </div>
                    )}
                  </td>
                  <td>
                    {ca.ca_lich || <span className="chu-phu">Ngoài lịch</span>}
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
