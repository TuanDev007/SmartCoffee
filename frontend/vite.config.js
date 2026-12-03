import { defineConfig, searchForWorkspaceRoot } from "vite";
import react from "@vitejs/plugin-react";
import { fileURLToPath } from "node:url";

// Proxy /api sang backend FastAPI (cổng 8000), để frontend gọi /api/... như cùng domain
export default defineConfig({
  plugins: [react()],
  server: {
    // host: true để điện thoại cùng WiFi mở được màn hình quầy: http://<IP máy>:5173/quay
    host: true,
    proxy: {
      "/api": "http://127.0.0.1:8000",
    },
    fs: {
      // Khai báo allow thì Vite bỏ quyền đọc mặc định, nên phải ghi lại thư mục mặc định của frontend,
      // rồi chỉ thêm đúng thư mục font ONE POINT (nằm ngoài frontend/). Không mở cả thư mục gốc project.
      // Font trong đó là bản dùng thử, chỉ thử giao diện trên localhost (xem README trong thư mục đó).
      allow: [
        searchForWorkspaceRoot(process.cwd()),
        fileURLToPath(
          new URL("../design-assets/one-point-branding-preview", import.meta.url),
        ),
      ],
    },
  },
});
