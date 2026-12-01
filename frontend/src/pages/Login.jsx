import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { goiApi } from "../api.js";
import "./Login.css";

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
    <div className="trang-dang-nhap">
      <form className="card" onSubmit={xuLyDangNhap}>
        <h1>Smart Cafe mini</h1>
        <p className="chu-phu">Đăng nhập tài khoản chủ quán</p>
        <label className="o-nhap">
          Tài khoản
          <input
            required
            autoComplete="username"
            value={tenDangNhap}
            onChange={(e) => setTenDangNhap(e.target.value)}
          />
        </label>
        <label className="o-nhap">
          Mật khẩu
          <input
            required
            type="password"
            autoComplete="current-password"
            value={matKhau}
            onChange={(e) => setMatKhau(e.target.value)}
          />
        </label>
        {loi && <p className="thong-bao-loi">{loi}</p>}
        <button type="submit" className="nut nut-chinh">
          Đăng nhập
        </button>
      </form>
    </div>
  );
}
