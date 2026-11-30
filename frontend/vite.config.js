import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Proxy /api sang backend FastAPI (cổng 8000), để frontend gọi /api/... như cùng domain
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      "/api": "http://127.0.0.1:8000",
    },
  },
});
