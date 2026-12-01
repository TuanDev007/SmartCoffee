import { useEffect, useState } from "react";
import { goiApi } from "../../api.js";
import Card from "../chung/Card.jsx";

// Màn hình quầy bị khóa 5 phút khi nhập sai PIN 5 lần liên tiếp; chủ quán có thể mở khóa sớm
export default function KhoaManHinhQuay() {
  const [conKhoa, setConKhoa] = useState(null);
  const [loi, setLoi] = useState(null);

  function tai() {
    goiApi("/api/cai-dat/khoa-quay")
      .then((d) => setConKhoa(d.so_giay_con_khoa))
      .catch((err) => setLoi(err.message));
  }

  useEffect(tai, []);

  async function moKhoa() {
    try {
      await goiApi("/api/cai-dat/khoa-quay/mo", { method: "POST" });
      tai();
    } catch (err) {
      setLoi(err.message);
    }
  }

  return (
    <Card
      tieuDe="Màn hình quầy"
      phu="Nhập sai PIN 5 lần liên tiếp thì màn hình quầy bị khóa 5 phút."
      style={{ maxWidth: 440 }}
    >
      {conKhoa === null ? null : conKhoa > 0 ? (
        <p className="thong-bao-loi">
          Đang khóa, còn {Math.ceil(conKhoa / 60)} phút.
        </p>
      ) : (
        <p className="thong-bao-ok">
          Đang mở, nhân viên chấm công bình thường.
        </p>
      )}
      {loi && <p className="thong-bao-loi">{loi}</p>}
      <div className="hang-nut">
        <button className="nut" onClick={tai}>
          Làm mới
        </button>
        <button className="nut nut-chinh" onClick={moKhoa} disabled={!conKhoa}>
          Mở khóa màn hình quầy
        </button>
      </div>
    </Card>
  );
}
