import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Proxy /api sang backend FastAPI (cổng 8000), để frontend gọi /api/... như cùng domain
export default defineConfig({
  plugins: [react()],
  server: {
    // host: true để điện thoại cùng WiFi mở được màn hình quầy: http://<IP máy>:5173/quay
    host: true,
    proxy: {
      "/api": "http://127.0.0.1:8000",
    },
  },
});
