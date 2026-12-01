import React from "react";
import ReactDOM from "react-dom/client";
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
