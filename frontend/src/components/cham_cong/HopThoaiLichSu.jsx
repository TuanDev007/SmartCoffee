import { useEffect, useState } from "react";
import { goiApi } from "../../api.js";
import { hienGio } from "./tienIch.js";

// Lịch sử sửa của một ca, mới nhất ở trên
export default function HopThoaiLichSu({ ca, onDong }) {
  const [ds, setDs] = useState([]);
  const [loi, setLoi] = useState(null);

  useEffect(() => {
    goiApi(`/api/sua-cong/${ca.id}/lich-su`)
      .then(setDs)
      .catch((err) => setLoi(err.message));
  }, [ca.id]);

  return (
    <div className="nen-modal" onClick={onDong}>
      <div
        className="card modal"
        style={{ maxWidth: 640 }}
        onClick={(e) => e.stopPropagation()}
      >
        <h3>Lịch sử sửa · {ca.ho_ten}</h3>
        {loi && <p className="thong-bao-loi">{loi}</p>}
        <div className="bang-cuon">
          <table className="bang">
            <thead>
              <tr>
                <th>Lúc sửa</th>
                <th>Giờ cũ → Giờ mới</th>
                <th>Người sửa</th>
                <th>Lý do</th>
              </tr>
            </thead>
            <tbody>
              {ds.map((ls) => (
                <tr key={ls.id}>
                  <td>{hienGio(ls.thoi_diem)}</td>
                  <td>
                    <div className="chu-phu">{ls.gia_tri_cu}</div>
                    <div>→ {ls.gia_tri_moi}</div>
                  </td>
                  <td>{ls.nguoi_sua}</td>
                  <td>{ls.ly_do}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="hang-nut">
          <button className="nut" onClick={onDong}>
            Đóng
          </button>
        </div>
      </div>
    </div>
  );
}
