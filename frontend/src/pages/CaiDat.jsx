import { useEffect, useState } from "react";
import { goiApi } from "../api.js";
import { HopThoaiPin } from "./NhanVien.jsx";
import { VI_TRI } from "../viTri.js";
import { CaMau, NguongKiemTra } from "./CaiDatLich.jsx";
import { PhuCapDem } from "./BangLuong.jsx";

export default function CaiDat() {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      <DoiMatKhau />
      <CapPinMoi />
      <CaMau />
      <NguongKiemTra />
      <PhuCapDem />
    </div>
  );
}

// Cấp PIN mới cho nhân viên đang làm (vd nhân viên quên PIN)
function CapPinMoi() {
  const [dangLam, setDangLam] = useState([]);
  const [chonId, setChonId] = useState("");
  const [loi, setLoi] = useState(null);
  const [pinMoi, setPinMoi] = useState(null);

  useEffect(() => {
    goiApi("/api/nhan-vien")
      .then((ds) => setDangLam(ds.filter((nv) => nv.trang_thai === "dang_lam")))
      .catch((err) => setLoi(err.message));
  }, []);

  async function capPin(e) {
    e.preventDefault();
    setLoi(null);
    const nv = dangLam.find((x) => x.id === Number(chonId));
    if (
      !window.confirm(
        `Cấp PIN mới cho ${nv.ho_ten}? PIN cũ sẽ không dùng được nữa.`,
      )
    )
      return;
    try {
      const kq = await goiApi(`/api/nhan-vien/${nv.id}/cap-pin-moi`, {
        method: "POST",
      });
      setPinMoi({ ten: nv.ho_ten, pin: kq.pin });
      setChonId("");
    } catch (err) {
      setLoi(err.message);
    }
  }

  return (
    <>
      <div className="card" style={{ maxWidth: 440 }}>
        <div className="card-dau">
          <div>
            <h2>Cấp PIN mới</h2>
            <p className="chu-phu">
              Dùng khi nhân viên quên PIN. Hệ thống tự sinh PIN 4 số không
              trùng.
            </p>
          </div>
        </div>
        <form onSubmit={capPin}>
          <label className="o-nhap">
            Nhân viên
            <select
              required
              value={chonId}
              onChange={(e) => setChonId(e.target.value)}
            >
              <option value="">— Chọn nhân viên đang làm —</option>
              {dangLam.map((nv) => (
                <option key={nv.id} value={nv.id}>
                  {nv.ho_ten} ({VI_TRI[nv.vi_tri]})
                </option>
              ))}
            </select>
          </label>
          {loi && <p className="thong-bao-loi">{loi}</p>}
          <div className="hang-nut">
            <button type="submit" className="nut nut-chinh">
              Cấp PIN mới
            </button>
          </div>
        </form>
      </div>
      {/* Hộp thoại nằm ngoài .card để phủ cả màn hình */}
      {pinMoi && (
        <HopThoaiPin
          ten={pinMoi.ten}
          pin={pinMoi.pin}
          onDong={() => setPinMoi(null)}
        />
      )}
    </>
  );
}

function DoiMatKhau() {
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
    <div className="card" style={{ maxWidth: 440 }}>
      <div className="card-dau">
        <div>
          <h2>Đổi mật khẩu</h2>
          <p className="chu-phu">Mật khẩu đăng nhập của tài khoản chủ quán</p>
        </div>
      </div>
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
    </div>
  );
}
