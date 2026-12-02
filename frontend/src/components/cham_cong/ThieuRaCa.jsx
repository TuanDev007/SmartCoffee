import { useEffect, useState } from "react";
import { goiApi } from "../../api.js";
import { hienThang } from "../../thang.js";
import { VI_TRI } from "../../viTri.js";
import NhanTrangThai from "./NhanTrangThai.jsx";
import NutCa from "./NutCa.jsx";
import { hienGio, hienNgay, khoaCa } from "./tienIch.js";

// Ca thiếu check in-out: ca theo lịch đã kết thúc mà chưa Vào + ca đã Vào mà chưa Ra.
export default function ThieuRaCa({ lanTai, moHopThoai, thongBao }) {
  const [ds, setDs] = useState([]);
  const [loi, setLoi] = useState(null);

  useEffect(() => {
    goiApi("/api/sua-cong/ca-thieu")
      .then(setDs)
      .catch((err) => setLoi(err.message));
  }, [lanTai]);

  // Lọc theo tháng của NGÀY BẮT ĐẦU CA (ca.ngay); "" = tất cả tháng. Danh sách tháng lấy từ chính các ca đang thiếu.
  const [thang, setThang] = useState("");
  const cacThang = [...new Set(ds.map((ca) => ca.ngay.slice(0, 7)))].sort();
  // Tháng đang chọn hết ca thiếu (đã sửa xong) thì quay về "Tất cả tháng"
  const thangLoc = cacThang.includes(thang) ? thang : "";
  const hien = thangLoc ? ds.filter((ca) => ca.ngay.startsWith(thangLoc)) : ds;

  return (
    <section className="phan-sua-cong">
      <div className="card-dau">
        <div>
          <h2>Ca thiếu check in-out {ds.length > 0 && `(${ds.length})`}</h2>
          <p className="chu-phu">
            Ca có lịch đã kết thúc mà chưa bấm Vào, và ca đã Vào mà chưa bấm
            Ra, đều chưa được tính lương. Nhập giờ thực tế cho đúng, hoặc hủy
            nếu chấm nhầm.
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
                <th>Ca theo lịch</th>
                <th>Giờ vào</th>
                <th>Trạng thái</th>
                <th className="so">Thao tác</th>
              </tr>
            </thead>
            <tbody>
              {hien.map((ca) => (
                <tr key={khoaCa(ca)}>
                  <td>
                    <strong>{ca.ho_ten}</strong>
                    <div className="chu-phu">
                      {VI_TRI[ca.vi_tri]}
                      {ca.trang_thai_nv !== "dang_lam" && " · đã nghỉ"}
                    </div>
                  </td>
                  <td>
                    {ca.ca_lich ? (
                      <>
                        {hienNgay(ca.ngay)} · {ca.ca_lich}
                      </>
                    ) : (
                      <span className="chu-phu">Ngoài lịch</span>
                    )}
                  </td>
                  <td>{hienGio(ca.gio_vao)}</td>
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
