import { useEffect, useState } from "react";
import { NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { goiApi } from "../api.js";
import Icon from "../components/chung/Icon.jsx";
import ThanhCanhBao from "../components/chung/ThanhCanhBao.jsx";
import "./Layout.css";

const ICON_NHAN_SU = (
  <>
    <circle cx="9" cy="8" r="4" />
    <path d="M2 21v-1a6 6 0 0 1 6-6h2a6 6 0 0 1 6 6v1" />
    <path d="M17 4a4 4 0 0 1 0 8M22 21v-1a6 6 0 0 0-4-5.6" />
  </>
);

const ICON_CAI_DAT = (
  <>
    <circle cx="12" cy="12" r="3" />
    <path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1z" />
  </>
);

const ICON_DANG_XUAT = (
  <>
    <path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4" />
    <path d="M16 17l5-5-5-5M21 12H9" />
  </>
);

const ICON_LICH = (
  <>
    <rect x="3" y="4" width="18" height="18" rx="2" />
    <path d="M16 2v4M8 2v4M3 10h18" />
  </>
);

// Bong bóng chat: Dashboard AI (trợ lý Moki)
const ICON_AI = (
  <>
    <path d="M21 12a8 8 0 0 1-11.6 7.1L4 20l1-4.6A8 8 0 1 1 21 12z" />
    <path d="M8.5 12h.01M12 12h.01M15.5 12h.01" />
  </>
);

const ICON_MENU = <path d="M3 6h18M3 12h18M3 18h18" />;

const MUC_MENU = [
  { den: "/dashboard", ten: "Dashboard AI", icon: ICON_AI },
  { den: "/nhan-vien", ten: "Nhân sự", icon: ICON_NHAN_SU },
  { den: "/xep-ca", ten: "Xếp ca", icon: ICON_LICH },
  { den: "/cai-dat", ten: "Cài đặt", icon: ICON_CAI_DAT },
];

// Khung chung cho các trang sau khi đăng nhập: sidebar nổi bên trái + workspace bên phải.
// Máy tính: sidebar luôn hiện, nút ☰ đổi giữa mở rộng (icon + tên mục) và thu gọn (chỉ icon,
// rê chuột vào icon thấy tên mục). Sidebar nằm trong bố cục nên workspace tự co / giãn, không bị che.
// Màn hình hẹp (điện thoại): sidebar là ngăn kéo trượt ra đè lên nội dung
const MAN_HEP = "(max-width: 700px)";

export default function Layout() {
  const [hep, setHep] = useState(() => window.matchMedia(MAN_HEP).matches);
  // Máy tính: nhớ mở rộng / thu gọn trong localStorage để F5 vẫn giữ. Điện thoại: luôn bắt đầu đóng.
  const [moMayTinh, setMoMayTinh] = useState(
    () => localStorage.getItem("sidebarMo") !== "0",
  );
  const [moDienThoai, setMoDienThoai] = useState(false);
  const mo = hep ? moDienThoai : moMayTinh;
  const an = hep && !mo; // chỉ ngăn kéo điện thoại đang đóng mới thật sự ẩn
  const nhanNut = hep ? "Đóng menu" : mo ? "Thu gọn menu" : "Mở rộng menu";
  const navigate = useNavigate();
  const viTri = useLocation();

  // Theo dõi khi xoay máy / kéo cửa sổ qua mốc 700px
  useEffect(() => {
    const mq = window.matchMedia(MAN_HEP);
    const doi = () => setHep(mq.matches);
    mq.addEventListener("change", doi);
    return () => mq.removeEventListener("change", doi);
  }, []);

  // Điện thoại: chọn trang xong thì tự đóng ngăn kéo
  useEffect(() => setMoDienThoai(false), [viTri.pathname]);

  // Esc để đóng ngăn kéo trên điện thoại
  useEffect(() => {
    if (!(hep && moDienThoai)) return;
    const phim = (e) => e.key === "Escape" && setMoDienThoai(false);
    window.addEventListener("keydown", phim);
    return () => window.removeEventListener("keydown", phim);
  }, [hep, moDienThoai]);

  function datMo(giaTri) {
    if (hep) {
      setMoDienThoai(giaTri);
    } else {
      setMoMayTinh(giaTri);
      localStorage.setItem("sidebarMo", giaTri ? "1" : "0");
    }
  }

  async function dangXuat() {
    await goiApi("/api/dang-xuat", { method: "POST" });
    navigate("/dang-nhap");
  }

  return (
    <div className={mo ? "khung" : "khung menu-dong"}>
      {/* Điện thoại, menu đóng: nút tròn ☰ nổi ở góc trái trên */}
      {hep && !mo && (
        <button
          className="nut-mo-menu"
          onClick={() => datMo(true)}
          aria-label="Mở menu"
          aria-expanded="false"
          title="Mở menu"
        >
          <Icon duongVe={ICON_MENU} />
        </button>
      )}
      {hep && mo && (
        <div className="nen-ngan-keo" onClick={() => datMo(false)} />
      )}

      {/* Ngăn kéo điện thoại đang đóng thì ẩn khỏi trình đọc màn hình và phím Tab;
          sidebar thu gọn trên máy tính vẫn bấm được */}
      <nav className={mo ? "sidebar" : "sidebar dong"} aria-hidden={an}>
        <div className="sidebar-dau">
          <span className="sidebar-ten">Smart Cafe mini</span>
          <button
            className="nut-icon"
            onClick={() => datMo(!mo)}
            aria-label={nhanNut}
            aria-expanded={mo}
            title={nhanNut}
            tabIndex={an ? -1 : 0}
          >
            <Icon duongVe={ICON_MENU} />
          </button>
        </div>

        {MUC_MENU.map((muc) => (
          <NavLink
            key={muc.den}
            to={muc.den}
            className="muc-menu"
            tabIndex={an ? -1 : 0}
            title={mo ? undefined : muc.ten}
            aria-label={muc.ten}
          >
            <Icon duongVe={muc.icon} />
            <span className="muc-ten">{muc.ten}</span>
          </NavLink>
        ))}

        <button
          className="muc-menu cuoi"
          onClick={dangXuat}
          tabIndex={an ? -1 : 0}
          title={mo ? undefined : "Đăng xuất"}
          aria-label="Đăng xuất"
        >
          <Icon duongVe={ICON_DANG_XUAT} />
          <span className="muc-ten">Đăng xuất</span>
        </button>
      </nav>
      <main className="noi-dung">
        <ThanhCanhBao />
        <Outlet />
      </main>
    </div>
  );
}
