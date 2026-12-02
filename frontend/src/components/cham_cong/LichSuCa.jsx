import { useEffect, useState } from "react";
import { goiApi } from "../../api.js";
import { hienThang } from "../../thang.js";
import NutChonThang from "../chung/NutChonThang.jsx";
import NhanTrangThai from "./NhanTrangThai.jsx";
import NutCa from "./NutCa.jsx";
import { hienGio, hienNgay, khoaCa } from "./tienIch.js";
import "./LichSuCa.css";

export const NGUON = { pin: "PIN", sua_tay: "Thêm tay" };

// Ca trong tháng đang chọn: mọi bản ghi chấm công (kể cả đã hủy - gạch mờ, ngoài lịch)
// + ca theo lịch đã kết thúc mà chưa có bản ghi (trạng thái "Chưa Vào ca", bấm "Nhập giờ" để nhập công).
export default function LichSuCa({ thangDau, lanTai, moHopThoai }) {
  const [thang, setThang] = useState(thangDau);
  const [ngay, setNgay] = useState(""); // "YYYY-MM-DD"; "" = tất cả ngày trong tháng
  const [ds, setDs] = useState([]);
  const [loi, setLoi] = useState(null);

  useEffect(() => {
    setLoi(null);
    goiApi(`/api/sua-cong/thang?thang=${thang}`)
      .then(setDs)
      .catch((err) => setLoi(err.message));
  }, [thang, lanTai]);

  // Ô ngày chỉ cho chọn trong tháng đang xem; đổi tháng thì về "Tất cả"
  const [nam, t] = thang.split("-").map(Number);
  const ngayCuoi = `${thang}-${String(new Date(nam, t, 0).getDate()).padStart(2, "0")}`;
  function doiThang(moi) {
    setThang(moi);
    setNgay("");
  }
  // Lọc theo ngày bắt đầu ca (ca.ngay), có cả với ca chưa có giờ vào
  const hien = ngay ? ds.filter((ca) => ca.ngay === ngay) : ds;

  return (
    <section className="phan-sua-cong">
      <div className="card-dau">
        <h2>
          Lịch sử ca{" "}
          {ngay
            ? `ngày ${ngay.slice(8)}/${hienThang(thang)}`
            : `tháng ${hienThang(thang)}`}
        </h2>
      </div>
      {/* Một hàng lọc: tháng + ngày + Tất cả, cùng chiều cao; điện thoại tự xuống dòng */}
      <div className="hang-loc">
        <NutChonThang thang={thang} doiThang={doiThang} />
        <label className="o-ngay">
          Ngày
          <input
            type="date"
            value={ngay}
            min={`${thang}-01`}
            max={ngayCuoi}
            onChange={(e) => setNgay(e.target.value)}
          />
        </label>
        <button
          className={ngay ? "nut" : "nut nut-chinh"}
          onClick={() => setNgay("")}
        >
          Tất cả ({ds.length})
        </button>
      </div>
      {loi && <p className="thong-bao-loi">{loi}</p>}
      {hien.length === 0 ? (
        <p className="chu-phu">
          {ngay ? "Ngày này chưa có ca nào." : "Tháng này chưa có ca nào."}
        </p>
      ) : (
        <div className="bang-cuon">
          <table className="bang">
            <thead>
              <tr>
                <th>Nhân viên</th>
                <th>Giờ vào</th>
                <th>Giờ ra</th>
                <th>Nguồn</th>
                <th className="so">Số giờ</th>
                <th>Trạng thái</th>
                <th className="so">Thao tác</th>
              </tr>
            </thead>
            <tbody>
              {hien.map((ca) => (
                <tr
                  key={khoaCa(ca)}
                  className={ca.trang_thai === "da_huy" ? "dong-da-huy" : ""}
                >
                  <td>
                    <strong>{ca.ho_ten}</strong>
                    <div className="chu-phu">
                      {ca.gio_vao ? "" : `${hienNgay(ca.ngay)} · `}
                      {ca.ca_lich || "Ngoài lịch"}
                      {ca.trang_thai === "da_huy" && " · đã hủy"}
                    </div>
                  </td>
                  <td>{hienGio(ca.gio_vao)}</td>
                  <td>{hienGio(ca.gio_ra)}</td>
                  <td>{ca.nguon ? NGUON[ca.nguon] || ca.nguon : "—"}</td>
                  <td className="so">{ca.so_gio ?? "—"}</td>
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
