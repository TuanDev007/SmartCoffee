import { useEffect, useState } from "react";
import { goiApi } from "../../api.js";
import { VI_TRI } from "../../viTri.js";
import { ngayNgan } from "./tienIch.js";
import Card from "../chung/Card.jsx";

export const TRANG_THAI_DON = {
  cho_duyet: "Chờ duyệt",
  da_duyet: "Đã duyệt",
  tu_choi: "Từ chối",
};

// Đơn xin off của nhân viên: duyệt thì ca ngày đó của người xin tự gỡ khỏi lịch
export default function DonXinOff({ onDoiLich }) {
  const [ds, setDs] = useState([]);
  const [loi, setLoi] = useState(null);

  function tai() {
    goiApi("/api/don-off")
      .then(setDs)
      .catch((err) => setLoi(err.message));
  }

  useEffect(tai, []);

  async function xuLy(don, duyet) {
    setLoi(null);
    try {
      if (duyet) {
        if (
          !window.confirm(
            `Duyệt cho ${don.ho_ten} off ngày ${ngayNgan(don.ngay)}? Ca của ${don.ho_ten} ngày đó sẽ bị gỡ khỏi lịch.`,
          )
        )
          return;
        await goiApi(`/api/don-off/${don.id}/duyet`, { method: "POST" });
        onDoiLich();
      } else {
        const lyDo = window.prompt(`Lý do từ chối đơn của ${don.ho_ten}:`);
        if (lyDo === null) return;
        await goiApi(`/api/don-off/${don.id}/tu-choi`, {
          method: "POST",
          body: JSON.stringify({ ly_do: lyDo }),
        });
      }
      tai();
    } catch (err) {
      setLoi(err.message);
    }
  }

  const soCho = ds.filter((d) => d.trang_thai === "cho_duyet").length;

  return (
    <Card
      tieuDe={<>Đơn xin nghỉ {soCho > 0 && `(${soCho} chờ duyệt)`}</>}
      phu="Nhân viên gửi đơn ở màn hình quầy. Duyệt thì ca của người đó ngày off tự gỡ khỏi lịch."
    >
      {loi && <p className="thong-bao-loi">{loi}</p>}
      {ds.length === 0 ? (
        <p className="chu-phu">Chưa có đơn xin off nào.</p>
      ) : (
        <div className="bang-cuon">
          <table className="bang">
            <thead>
              <tr>
                <th>Nhân viên</th>
                <th>Ngày off</th>
                <th>Lý do</th>
                <th>Trạng thái</th>
                <th className="so">Thao tác</th>
              </tr>
            </thead>
            <tbody>
              {ds.map((d) => (
                <tr key={d.id}>
                  <td>
                    <strong>{d.ho_ten}</strong>
                    <div className="chu-phu">{VI_TRI[d.vi_tri]}</div>
                  </td>
                  <td>{ngayNgan(d.ngay)}</td>
                  <td>{d.ly_do}</td>
                  <td>
                    <span className={`trang-thai-don ${d.trang_thai}`}>
                      {TRANG_THAI_DON[d.trang_thai]}
                    </span>
                    {d.ly_do_tu_choi && (
                      <div className="chu-phu">{d.ly_do_tu_choi}</div>
                    )}
                    {d.ca_da_go && (
                      <div className="chu-phu">Đã gỡ: {d.ca_da_go}</div>
                    )}
                  </td>
                  <td className="so">
                    {d.trang_thai === "cho_duyet" && (
                      <div className="hang-nut">
                        <button
                          className="nut nut-nho"
                          onClick={() => xuLy(d, false)}
                        >
                          Từ chối
                        </button>
                        <button
                          className="nut nut-nho nut-chinh"
                          onClick={() => xuLy(d, true)}
                        >
                          Duyệt
                        </button>
                      </div>
                    )}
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
