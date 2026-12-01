import { useEffect, useState } from "react";
import { goiApi } from "../api.js";
import { HopThoaiPin } from "./NhanVien.jsx";
import { VI_TRI } from "../viTri.js";
import { CaMau, NguongKiemTra } from "./CaiDatLich.jsx";
import { PhuCapDem } from "./BangLuong.jsx";

// 8 mục cài đặt gom thành 3 nhóm, mỗi lần hiện 1 nhóm theo tab
const NHOM = [
  {
    ma: "ca",
    ten: "Ca làm & lương",
    noiDung: (
      <>
        <CaMau />
        <NguongKiemTra />
        <PhuCapDem />
      </>
    ),
  },
  {
    ma: "quay",
    ten: "Màn hình quầy",
    noiDung: (
      <>
        <MayQuay />
        <KhoaManHinhQuay />
        <CapPinMoi />
      </>
    ),
  },
  {
    ma: "tai_khoan",
    ten: "Tài khoản & bảo mật",
    noiDung: (
      <>
        <DoiMatKhau />
        <EmailCanhBao />
      </>
    ),
  },
];

export default function CaiDat() {
  const [tab, setTab] = useState(NHOM[0].ma);
  const nhom = NHOM.find((n) => n.ma === tab);

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      <div className="hang-tab" role="tablist">
        {NHOM.map((n) => (
          <button
            key={n.ma}
            role="tab"
            aria-selected={n.ma === tab}
            className={n.ma === tab ? "nut nut-chinh" : "nut"}
            onClick={() => setTab(n.ma)}
          >
            {n.ten}
          </button>
        ))}
      </div>
      {/* Các mục bên trong vẫn là .card, CSS .nhom-cai-dat làm phẳng thành các phần ngăn bằng đường kẻ */}
      <div className="nhom-cai-dat" role="tabpanel">
        {nhom.noiDung}
      </div>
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

// Màn hình quầy bị khóa 5 phút khi nhập sai PIN 5 lần liên tiếp; chủ quán có thể mở khóa sớm
function KhoaManHinhQuay() {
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
    <div className="card" style={{ maxWidth: 440 }}>
      <div className="card-dau">
        <div>
          <h2>Màn hình quầy</h2>
          <p className="chu-phu">
            Nhập sai PIN 5 lần liên tiếp thì màn hình quầy bị khóa 5 phút.
          </p>
        </div>
      </div>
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
    </div>
  );
}

const ngayGio = (iso) =>
  new Date(iso).toLocaleString("vi-VN", {
    dateStyle: "short",
    timeStyle: "short",
  });

// Máy quầy đã kích hoạt. Thu hồi = xóa hẳn, máy đó phải kích hoạt lại mới chấm công được.
function MayQuay() {
  const [ds, setDs] = useState([]);
  const [loi, setLoi] = useState(null);

  function tai() {
    goiApi("/api/cai-dat/may-quay")
      .then(setDs)
      .catch((err) => setLoi(err.message));
  }

  useEffect(tai, []);

  async function thuHoi(may) {
    if (
      !window.confirm(
        `Thu hồi máy "${may.ten_may}"? Máy này sẽ không chấm công được nữa.`,
      )
    )
      return;
    try {
      await goiApi(`/api/cai-dat/may-quay/${may.id}`, { method: "DELETE" });
      tai();
    } catch (err) {
      setLoi(err.message);
    }
  }

  return (
    <div className="card" style={{ maxWidth: 640 }}>
      <div className="card-dau">
        <div>
          <h2>Máy quầy</h2>
          <p className="chu-phu">
            Chỉ các máy này chấm công được. Kích hoạt máy mới bằng cách mở trang
            /quay trên máy đó. Máy không dùng 400 ngày thì tự hết hạn.
          </p>
        </div>
      </div>
      {loi && <p className="thong-bao-loi">{loi}</p>}
      {ds.length === 0 ? (
        <p className="chu-phu">Chưa có máy quầy nào.</p>
      ) : (
        <div className="bang-cuon">
          <table className="bang">
            <thead>
              <tr>
                <th>Tên máy</th>
                <th>Kích hoạt</th>
                <th>Dùng lần cuối</th>
                <th>Hết hạn ngày</th>
                <th className="so">Thao tác</th>
              </tr>
            </thead>
            <tbody>
              {ds.map((m) => (
                <tr key={m.id}>
                  <td>
                    <strong>{m.ten_may}</strong>
                  </td>
                  <td>{ngayGio(m.kich_hoat_luc)}</td>
                  <td>{ngayGio(m.lan_dung_cuoi)}</td>
                  <td>{new Date(m.het_han).toLocaleDateString("vi-VN")}</td>
                  <td className="so">
                    <button
                      className="nut nut-nho nut-xoa"
                      onClick={() => thuHoi(m)}
                    >
                      Thu hồi
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

// Email nhận cảnh báo (xâm nhập, máy quầy sắp hết hạn). Hiện chưa gửi thật, chỉ ghi log server.
function EmailCanhBao() {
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
    <div className="card" style={{ maxWidth: 440 }}>
      <div className="card-dau">
        <div>
          <h2>Email cảnh báo</h2>
          <p className="chu-phu">
            Nhận cảnh báo xâm nhập và máy quầy sắp hết hạn. (Hiện chưa gửi email
            thật.)
          </p>
        </div>
      </div>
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
    </div>
  );
}
