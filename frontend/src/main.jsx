import React from "react";
import ReactDOM from "react-dom/client";
// Font Be Vietnam Pro đóng gói cùng app (gói @fontsource), không cần mạng; chỉ nạp các độ đậm app dùng
import "@fontsource/be-vietnam-pro/300.css"; // Light cho chữ chú thích (.chu-phu)
import "@fontsource/be-vietnam-pro/400.css";
import "@fontsource/be-vietnam-pro/500.css";
import "@fontsource/be-vietnam-pro/600.css";
import "@fontsource/be-vietnam-pro/700.css";
// CSS dùng chung nạp trước, CSS riêng của từng component nạp sau (đè được phần chung)
import "./styles/tokens.css";
import "./styles/reset.css";
import "./styles/global.css";
import App from "./App.jsx";

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>,
);
