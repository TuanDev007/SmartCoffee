import { useEffect, useState } from "react";
import { goiApi } from "../../api.js";
import "./ThanhCanhBao.css";

// Cảnh báo chưa xem cho chủ quán, tự hỏi lại mỗi 1 phút.
// Đỏ: có người đoán mật khẩu (tài khoản bị khóa). Vàng: máy quầy sắp hết hạn.
export default function ThanhCanhBao() {
  const [ds, setDs] = useState([]);

  function tai() {
    goiApi("/api/thong-bao/canh-bao")
      .then(setDs)
      .catch(() => {}); // lỗi mạng thì lần sau hỏi lại, không chặn trang
  }

  useEffect(() => {
    tai();
    const t = setInterval(tai, 60 * 1000);
    return () => clearInterval(t);
  }, []);

  async function daXem(id) {
    await goiApi(`/api/thong-bao/${id}/da-xem`, { method: "POST" });
    setDs(ds.filter((tb) => tb.id !== id));
  }

  return ds.map((tb) => (
    <div key={tb.id} className={`thanh-canh-bao ${tb.loai}`} role="alert">
      <p>{tb.noi_dung}</p>
      <button className="nut nut-nho" onClick={() => daXem(tb.id)}>
        Đã xem
      </button>
    </div>
  ));
}
