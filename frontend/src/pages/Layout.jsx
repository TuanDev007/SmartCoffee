import { useState } from "react";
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

const ICON_MENU = <path d="M3 6h18M3 12h18M3 18h18" />;

const MUC_MENU = [
  { den: "/nhan-vien", ten: "Nhân sự", icon: ICON_NHAN_SU },
  { den: "/cai-dat", ten: "Cài đặt", icon: ICON_CAI_DAT },
];

// Khung chung cho các trang sau khi đăng nhập: sidebar bên trái + nội dung bên phải.
// Sidebar thu gọn được: khi thu gọn chỉ hiện icon, rê chuột vào icon thấy tên mục.
export default function Layout() {
  // Lưu trạng thái thu gọn vào localStorage của trình duyệt để F5 vẫn nhớ
  const [thuGon, setThuGon] = useState(() => localStorage.getItem("sidebarThuGon") === "1");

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

  const kieuMuc = (dangChon) => ({
    display: "flex",
    alignItems: "center",
    gap: 12,
    padding: "10px 12px",
    color: "#333",
    textDecoration: "none",
    borderRadius: 6,
    whiteSpace: "nowrap",
    justifyContent: thuGon ? "center" : "flex-start",
    background: dangChon ? "#e8e8e8" : "transparent",
    fontWeight: dangChon ? "bold" : "normal",
  });

  return (
    <div style={{ display: "flex", minHeight: "100vh", fontFamily: "sans-serif" }}>
      <nav
        style={{
          width: thuGon ? 64 : 200,
          transition: "width 0.2s",
          overflow: "hidden",
          borderRight: "1px solid #ddd",
          padding: 12,
          boxSizing: "border-box",
          display: "flex",
          flexDirection: "column",
          gap: 4,
        }}
      >
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: thuGon ? "center" : "space-between",
            marginBottom: 12,
          }}
        >
          {!thuGon && <strong style={{ whiteSpace: "nowrap" }}>Smart Cafe mini</strong>}
          <button
            onClick={doiThuGon}
            aria-label={thuGon ? "Mở rộng menu" : "Thu gọn menu"}
            title={thuGon ? "Mở rộng menu" : "Thu gọn menu"}
            style={{ background: "none", border: "none", cursor: "pointer", padding: 4 }}
          >
            <Icon duongVe={ICON_MENU} />
          </button>
        </div>

        {MUC_MENU.map((muc) => (
          <NavLink
            key={muc.den}
            to={muc.den}
            title={thuGon ? muc.ten : undefined}
            aria-label={muc.ten}
            style={({ isActive }) => kieuMuc(isActive)}
          >
            <Icon duongVe={muc.icon} />
            {!thuGon && muc.ten}
          </NavLink>
        ))}

        <button
          onClick={dangXuat}
          title={thuGon ? "Đăng xuất" : undefined}
          aria-label="Đăng xuất"
          style={{
            ...kieuMuc(false),
            marginTop: "auto",
            border: "1px solid #ddd",
            cursor: "pointer",
            fontSize: "inherit",
          }}
        >
          <Icon duongVe={ICON_DANG_XUAT} />
          {!thuGon && "Đăng xuất"}
        </button>
      </nav>
      <main style={{ flex: 1, padding: 24 }}>
        <Outlet />
      </main>
    </div>
  );
}
