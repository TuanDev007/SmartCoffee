import { useEffect, useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { goiApi } from "../api.js";

// Icon vẽ bằng SVG ngay trong code, không cần cài thêm thư viện icon.
function Icon({ duongVe }) {
  return (
    <svg
      width="20"
      height="20"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="2"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      style={{ flexShrink: 0 }}
    >
      {duongVe}
    </svg>
  );
}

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

// Khung chung cho các trang sau khi đăng nhập: sidebar bên trái + nội dung bên phải.
// Sidebar thu gọn được: khi thu gọn chỉ hiện icon, rê chuột vào icon thấy tên mục.
export default function Layout() {
  // Lưu trạng thái thu gọn vào localStorage của trình duyệt để F5 vẫn nhớ
  const [thuGon, setThuGon] = useState(
    () => localStorage.getItem("sidebarThuGon") === "1",
  );

  function doiThuGon() {
    const moi = !thuGon;
    setThuGon(moi);
    localStorage.setItem("sidebarThuGon", moi ? "1" : "0");
  }
  const navigate = useNavigate();

  async function dangXuat() {
    await goiApi("/api/dang-xuat", { method: "POST" });
    navigate("/dang-nhap");
  }

  return (
    <div className="khung">
      <nav className={thuGon ? "sidebar thu-gon" : "sidebar"}>
        <div className="sidebar-dau">
          {!thuGon && <span className="sidebar-ten">Smart Cafe mini</span>}
          <button
            className="nut-icon"
            onClick={doiThuGon}
            aria-label={thuGon ? "Mở rộng menu" : "Thu gọn menu"}
            title={thuGon ? "Mở rộng menu" : "Thu gọn menu"}
          >
            <Icon duongVe={ICON_MENU} />
          </button>
        </div>

        {MUC_MENU.map((muc) => (
          <NavLink
            key={muc.den}
            to={muc.den}
            className="muc-menu"
            title={thuGon ? muc.ten : undefined}
            aria-label={muc.ten}
          >
            <Icon duongVe={muc.icon} />
            {!thuGon && muc.ten}
          </NavLink>
        ))}

        <button
          className="muc-menu cuoi"
          onClick={dangXuat}
          title={thuGon ? "Đăng xuất" : undefined}
          aria-label="Đăng xuất"
        >
          <Icon duongVe={ICON_DANG_XUAT} />
          {!thuGon && "Đăng xuất"}
        </button>
      </nav>
      <main className="noi-dung">
        <ThanhCanhBao />
        <Outlet />
      </main>
    </div>
  );
}

// Cảnh báo chưa xem cho chủ quán, tự hỏi lại mỗi 1 phút.
// Đỏ: có người đoán mật khẩu (tài khoản bị khóa). Vàng: máy quầy sắp hết hạn.
function ThanhCanhBao() {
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
