import { useState } from "react";
import { goiApi } from "../api.js";

export default function CaiDat() {
  const [matKhauCu, setMatKhauCu] = useState("");
  const [matKhauMoi, setMatKhauMoi] = useState("");
  const [xacNhan, setXacNhan] = useState("");
  const [loi, setLoi] = useState(null);
  const [thanhCong, setThanhCong] = useState(false);

  async function xuLyDoiMatKhau(e) {
    e.preventDefault();
    setLoi(null);
    setThanhCong(false);

    if (matKhauMoi !== xacNhan) {
      setLoi("Mật khẩu mới và xác nhận không khớp");
      return;
    }
    try {
      await goiApi("/api/tai-khoan/mat-khau", {
        method: "PUT",
        body: JSON.stringify({ mat_khau_cu: matKhauCu, mat_khau_moi: matKhauMoi }),
      });
      setThanhCong(true);
      setMatKhauCu("");
      setMatKhauMoi("");
      setXacNhan("");
    } catch (err) {
      setLoi(err.message);
    }
  }

  return (
    <div style={{ maxWidth: 320 }}>
      <h2>Cài đặt</h2>
      <h3>Đổi mật khẩu</h3>
      <form onSubmit={xuLyDoiMatKhau}>
        <div style={{ marginBottom: 8 }}>
          <label>Mật khẩu hiện tại</label>
          <br />
          <input
            type="password"
            required
            value={matKhauCu}
            onChange={(e) => setMatKhauCu(e.target.value)}
          />
        </div>
        <div style={{ marginBottom: 8 }}>
          <label>Mật khẩu mới (từ 6 ký tự)</label>
          <br />
          <input
            type="password"
            required
            value={matKhauMoi}
            onChange={(e) => setMatKhauMoi(e.target.value)}
          />
        </div>
        <div style={{ marginBottom: 8 }}>
          <label>Xác nhận mật khẩu mới</label>
          <br />
          <input
            type="password"
            required
            value={xacNhan}
            onChange={(e) => setXacNhan(e.target.value)}
          />
        </div>
        {loi && <p style={{ color: "red" }}>{loi}</p>}
        {thanhCong && <p style={{ color: "green" }}>Đổi mật khẩu thành công.</p>}
        <button type="submit">Đổi mật khẩu</button>
      </form>
    </div>
  );
}
