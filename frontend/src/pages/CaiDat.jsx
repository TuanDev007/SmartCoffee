import { useState } from "react";
import CapPinMoi from "../components/cai_dat/CapPinMoi.jsx";
import DoiMatKhau from "../components/cai_dat/DoiMatKhau.jsx";
import EmailCanhBao from "../components/cai_dat/EmailCanhBao.jsx";
import KhoaManHinhQuay from "../components/cai_dat/KhoaManHinhQuay.jsx";
import MayQuay from "../components/cai_dat/MayQuay.jsx";
import CaMau from "../components/lich_ca/CaMau.jsx";
import NguongKiemTra from "../components/lich_ca/NguongKiemTra.jsx";
import PhuCapDem from "../components/luong/PhuCapDem.jsx";
import "./CaiDat.css";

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
