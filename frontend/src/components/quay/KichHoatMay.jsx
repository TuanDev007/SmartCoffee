import { useState } from "react";
import { goiQuay } from "./tienIch.js";
import "./KichHoatMay.css";

// Máy chưa kích hoạt: chủ quán nhập tài khoản + mật khẩu + tên máy một lần.
// Sai mật khẩu 5 lần thì tài khoản chủ quán bị khóa 15 phút (backend xử lý).
export default function KichHoatMay({ onXong }) {
  const [form, setForm] = useState({
    ten_dang_nhap: "",
    mat_khau: "",
    ten_may: "",
  });
  const [loi, setLoi] = useState(null);
  const [dangGui, setDangGui] = useState(false);
  const doi = (truong) => (e) => setForm({ ...form, [truong]: e.target.value });

  async function gui(e) {
    e.preventDefault();
    setLoi(null);
    setDangGui(true);
    try {
      await goiQuay("/api/quay/kich-hoat", form);
      onXong();
    } catch (err) {
      setLoi(err.message);
    } finally {
      setDangGui(false);
    }
  }

  return (
    <form className="form-kich-hoat" onSubmit={gui}>
      <h1>Máy chưa được kích hoạt</h1>
      <p className="chu-phu">
        Chỉ máy quầy đã kích hoạt mới chấm công được. Chủ quán nhập tài khoản để
        kích hoạt máy này.
      </p>
      <label className="o-nhap">
        Tài khoản chủ quán
        <input
          required
          autoComplete="username"
          value={form.ten_dang_nhap}
          onChange={doi("ten_dang_nhap")}
        />
      </label>
      <label className="o-nhap">
        Mật khẩu
        <input
          required
          type="password"
          autoComplete="current-password"
          value={form.mat_khau}
          onChange={doi("mat_khau")}
        />
      </label>
      <label className="o-nhap">
        Tên máy (vd: iPad quầy)
        <input
          required
          maxLength={50}
          value={form.ten_may}
          onChange={doi("ten_may")}
        />
      </label>
      {loi && <p className="thong-bao-loi">{loi}</p>}
      <button type="submit" className="nut nut-chinh" disabled={dangGui}>
        Kích hoạt máy này
      </button>
    </form>
  );
}
