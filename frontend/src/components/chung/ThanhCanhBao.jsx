import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { goiApi } from "../../api.js";
import "./ThanhCanhBao.css";

// Cảnh báo chưa xem cho chủ quán, tự hỏi lại mỗi 1 phút.
// Đỏ: có người đoán mật khẩu (tài khoản bị khóa). Vàng: máy quầy sắp hết hạn.
// Vàng "cong_ton": 3 ngày cuối tháng còn công chưa xử lý; không có "Đã xem", xử lý hết thì backend tự bỏ.
export default function ThanhCanhBao() {
  const [ds, setDs] = useState([]);
  const navigate = useNavigate();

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
    <div key={tb.id ?? tb.loai} className={`thanh-canh-bao ${tb.loai}`} role="alert">
      <p>{tb.noi_dung}</p>
      {tb.loai === "cong_ton" ? (
        // Sang trang Xếp ca và mở popup Sửa công có sẵn (BieuDoGioLam đọc state này)
        <button
          className="nut nut-nho"
          onClick={() => navigate("/xep-ca", { state: { moSuaCong: Date.now() } })}
        >
          Mở Sửa công
        </button>
      ) : (
        <button className="nut nut-nho" onClick={() => daXem(tb.id)}>
          Đã xem
        </button>
      )}
    </div>
  ));
}
