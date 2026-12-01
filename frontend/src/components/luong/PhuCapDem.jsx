import { useEffect, useState } from "react";
import { goiApi } from "../../api.js";
import Card from "../chung/Card.jsx";
import "./PhuCapDem.css";

// Card Cài đặt: mức phụ cấp làm đêm. Dưới 30% phải tick xác nhận hiểu rủi ro pháp lý.
export default function PhuCapDem() {
  const [duLieu, setDuLieu] = useState(null);
  const [muc, setMuc] = useState("");
  const [hieuRuiRo, setHieuRuiRo] = useState(false);
  const [loi, setLoi] = useState(null);
  const [daLuu, setDaLuu] = useState(false);

  function tai() {
    goiApi("/api/cai-dat/phu-cap-dem")
      .then((d) => {
        setDuLieu(d);
        setMuc(d.muc);
      })
      .catch((err) => setLoi(err.message));
  }

  useEffect(tai, []);

  async function luu(e) {
    e.preventDefault();
    setLoi(null);
    setDaLuu(false);
    try {
      await goiApi("/api/cai-dat/phu-cap-dem", {
        method: "PUT",
        body: JSON.stringify({ muc: Number(muc), hieu_rui_ro: hieuRuiRo }),
      });
      setDaLuu(true);
      setHieuRuiRo(false);
      tai();
    } catch (err) {
      setLoi(err.message);
    }
  }

  if (!duLieu) return loi ? <p className="thong-bao-loi">{loi}</p> : null;
  const duoiLuat = muc !== "" && Number(muc) < duLieu.toi_thieu;

  return (
    <Card
      tieuDe="Phụ cấp làm đêm"
      phu="Cộng thêm cho giờ làm trong khoảng 22h–6h, tính vào bảng lương."
      style={{ maxWidth: 440 }}
    >
      <form onSubmit={luu}>
        <label className="o-nhap">
          Mức phụ cấp (% đơn giá giờ)
          <input
            type="number"
            min="0"
            required
            value={muc}
            onChange={(e) => {
              setMuc(e.target.value);
              setDaLuu(false);
            }}
          />
        </label>
        {duoiLuat && (
          <div className="canh-bao">
            <p>
              Theo Điều 98 Bộ luật Lao động 2019, người làm việc vào ban đêm
              được trả thêm <strong>ít nhất {duLieu.toi_thieu}%</strong>. Đặt
              thấp hơn có thể vi phạm pháp luật lao động.
            </p>
            <label className="o-tick">
              <input
                type="checkbox"
                checked={hieuRuiRo}
                onChange={(e) => setHieuRuiRo(e.target.checked)}
              />
              Tôi đã hiểu rủi ro pháp lý và vẫn muốn dùng mức này
            </label>
          </div>
        )}
        {duLieu.muc < duLieu.toi_thieu && duLieu.xac_nhan_cuoi && (
          <p className="chu-phu">
            Mức {duLieu.xac_nhan_cuoi.muc}% đã được{" "}
            {duLieu.xac_nhan_cuoi.nguoi_xac_nhan} xác nhận lúc{" "}
            {new Date(duLieu.xac_nhan_cuoi.thoi_diem).toLocaleString("vi-VN")}.
          </p>
        )}
        {loi && <p className="thong-bao-loi">{loi}</p>}
        {daLuu && <p className="thong-bao-ok">Đã lưu phụ cấp đêm.</p>}
        <div className="hang-nut">
          <button
            type="submit"
            className="nut nut-chinh"
            disabled={duoiLuat && !hieuRuiRo}
          >
            Lưu
          </button>
        </div>
      </form>
    </Card>
  );
}
