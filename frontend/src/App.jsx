import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Login from "./pages/Login.jsx";
import Layout from "./pages/Layout.jsx";
import NhanVien from "./pages/NhanVien.jsx";
import CaiDat from "./pages/CaiDat.jsx";
import XepCa from "./pages/XepCa.jsx";
import Quay from "./pages/Quay.jsx";
import Dashboard from "./pages/Dashboard.jsx";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/dang-nhap" element={<Login />} />
        {/* Màn hình quầy: trang riêng, không cần đăng nhập, không nằm trong Layout quản lý */}
        <Route path="/quay" element={<Quay />} />
        <Route element={<Layout />}>
          <Route path="/dashboard" element={<Dashboard />} />
          <Route path="/nhan-vien" element={<NhanVien />} />
          <Route path="/xep-ca" element={<XepCa />} />
          <Route path="/cai-dat" element={<CaiDat />} />
        </Route>
        <Route path="*" element={<Navigate to="/nhan-vien" />} />
      </Routes>
    </BrowserRouter>
  );
}
