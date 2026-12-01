import { useEffect, useState } from "react";
import { goiApi } from "../../api.js";
import Card from "../chung/Card.jsx";

export const ngayGio = (iso) =>
  new Date(iso).toLocaleString("vi-VN", {
    dateStyle: "short",
    timeStyle: "short",
  });

// Máy quầy đã kích hoạt. Thu hồi = xóa hẳn, máy đó phải kích hoạt lại mới chấm công được.
export default function MayQuay() {
  const [ds, setDs] = useState([]);
  const [loi, setLoi] = useState(null);

  function tai() {
    goiApi("/api/cai-dat/may-quay")
      .then(setDs)
      .catch((err) => setLoi(err.message));
  }

  useEffect(tai, []);

  async function thuHoi(may) {
    if (
      !window.confirm(
        `Thu hồi máy "${may.ten_may}"? Máy này sẽ không chấm công được nữa.`,
      )
    )
      return;
    try {
      await goiApi(`/api/cai-dat/may-quay/${may.id}`, { method: "DELETE" });
      tai();
    } catch (err) {
      setLoi(err.message);
    }
  }

  return (
    <Card
      tieuDe="Máy quầy"
      phu="Chỉ các máy này chấm công được. Kích hoạt máy mới bằng cách mở trang /quay trên máy đó. Máy không dùng 400 ngày thì tự hết hạn."
      style={{ maxWidth: 640 }}
    >
      {loi && <p className="thong-bao-loi">{loi}</p>}
      {ds.length === 0 ? (
        <p className="chu-phu">Chưa có máy quầy nào.</p>
      ) : (
        <div className="bang-cuon">
          <table className="bang">
            <thead>
              <tr>
                <th>Tên máy</th>
                <th>Kích hoạt</th>
                <th>Dùng lần cuối</th>
                <th>Hết hạn ngày</th>
                <th className="so">Thao tác</th>
              </tr>
            </thead>
            <tbody>
              {ds.map((m) => (
                <tr key={m.id}>
                  <td>
                    <strong>{m.ten_may}</strong>
                  </td>
                  <td>{ngayGio(m.kich_hoat_luc)}</td>
                  <td>{ngayGio(m.lan_dung_cuoi)}</td>
                  <td>{new Date(m.het_han).toLocaleDateString("vi-VN")}</td>
                  <td className="so">
                    <button
                      className="nut nut-nho nut-xoa"
                      onClick={() => thuHoi(m)}
                    >
                      Thu hồi
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}
