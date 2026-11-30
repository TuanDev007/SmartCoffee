import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { goiApi } from "../api.js";

export default function Login() {
  const [tenDangNhap, setTenDangNhap] = useState("");
  const [matKhau, setMatKhau] = useState("");
  const [loi, setLoi] = useState(null);
  const navigate = useNavigate();

  async function xuLyDangNhap(e) {
    e.preventDefault();
    setLoi(null);
    try {
      await goiApi("/api/dang-nhap", {
        method: "POST",
        body: JSON.stringify({ ten_dang_nhap: tenDangNhap, mat_khau: matKhau }),
      });
      navigate("/nhan-vien");
    } catch (err) {
      setLoi(err.message);
    }
  }

  return (
    <div style={{ fontFamily: "sans-serif", padding: 24, maxWidth: 320 }}>
      <h1>Smart Cafe mini</h1>
      <h2>Đăng nhập</h2>
      <form onSubmit={xuLyDangNhap}>
        <div style={{ marginBottom: 12 }}>
          <label>Tài khoản</label>
          <br />
          <input
            value={tenDangNhap}
            onChange={(e) => setTenDangNhap(e.target.value)}
            style={{ width: "100%" }}
          />
        </div>
        <div style={{ marginBottom: 12 }}>
          <label>Mật khẩu</label>
          <br />
          <input
            type="password"
            value={matKhau}
            onChange={(e) => setMatKhau(e.target.value)}
            style={{ width: "100%" }}
          />
        </div>
        {loi && <p style={{ color: "red" }}>{loi}</p>}
        <button type="submit">Đăng nhập</button>
      </form>
    </div>
  );
}
