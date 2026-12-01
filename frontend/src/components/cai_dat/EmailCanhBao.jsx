import { useEffect, useState } from "react";
import { goiApi } from "../../api.js";
import Card from "../chung/Card.jsx";

// Email nhận cảnh báo (xâm nhập, máy quầy sắp hết hạn). Hiện chưa gửi thật, chỉ ghi log server.
export default function EmailCanhBao() {
  const [email, setEmail] = useState("");
  const [loi, setLoi] = useState(null);
  const [daLuu, setDaLuu] = useState(false);

  useEffect(() => {
    goiApi("/api/cai-dat/email-canh-bao")
      .then((d) => setEmail(d.email))
      .catch((err) => setLoi(err.message));
  }, []);

  async function luu(e) {
    e.preventDefault();
    setLoi(null);
    setDaLuu(false);
    try {
      await goiApi("/api/cai-dat/email-canh-bao", {
        method: "PUT",
        body: JSON.stringify({ email }),
      });
      setDaLuu(true);
    } catch (err) {
      setLoi(err.message);
    }
  }

  return (
    <Card
      tieuDe="Email cảnh báo"
      phu="Nhận cảnh báo xâm nhập và máy quầy sắp hết hạn. (Hiện chưa gửi email thật.)"
      style={{ maxWidth: 440 }}
    >
      <form onSubmit={luu}>
        <label className="o-nhap">
          Email chủ quán
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
          />
        </label>
        {loi && <p className="thong-bao-loi">{loi}</p>}
        {daLuu && <p className="thong-bao-ok">Đã lưu email.</p>}
        <div className="hang-nut">
          <button type="submit" className="nut nut-chinh">
            Lưu email
          </button>
        </div>
      </form>
    </Card>
  );
}
