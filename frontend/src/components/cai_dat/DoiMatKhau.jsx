import { useState } from "react";
import { goiApi } from "../../api.js";
import Card from "../chung/Card.jsx";

export default function DoiMatKhau() {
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
        body: JSON.stringify({
          mat_khau_cu: matKhauCu,
          mat_khau_moi: matKhauMoi,
        }),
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
    <Card
      tieuDe="Đổi mật khẩu"
      phu="Mật khẩu đăng nhập của tài khoản chủ quán"
      style={{ maxWidth: 440 }}
    >
      <form onSubmit={xuLyDoiMatKhau}>
        <label className="o-nhap">
          Mật khẩu hiện tại
          <input
            type="password"
            required
            value={matKhauCu}
            onChange={(e) => setMatKhauCu(e.target.value)}
          />
        </label>
        <label className="o-nhap">
          Mật khẩu mới (từ 6 ký tự)
          <input
            type="password"
            required
            value={matKhauMoi}
            onChange={(e) => setMatKhauMoi(e.target.value)}
          />
        </label>
        <label className="o-nhap">
          Xác nhận mật khẩu mới
          <input
            type="password"
            required
            value={xacNhan}
            onChange={(e) => setXacNhan(e.target.value)}
          />
        </label>
        {loi && <p className="thong-bao-loi">{loi}</p>}
        {thanhCong && <p className="thong-bao-ok">Đổi mật khẩu thành công.</p>}
        <div className="hang-nut">
          <button type="submit" className="nut nut-chinh">
            Đổi mật khẩu
          </button>
        </div>
      </form>
    </Card>
  );
}
