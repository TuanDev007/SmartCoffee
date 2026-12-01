// Cấu hình Playwright: chụp ảnh giao diện để so trước/sau khi sửa CSS.
// Cần chạy sẵn backend (cổng 8000) và frontend (npm run dev, cổng 5173) trước khi test.
import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./e2e",
  workers: 1, // chạy lần lượt, tránh đăng nhập dồn dập bị backend chặn
  use: { baseURL: "http://localhost:5173" },
  expect: {
    // so từng điểm ảnh, chỉ cho lệch rất ít do khử răng cưa của chữ
    toHaveScreenshot: { maxDiffPixels: 20, animations: "disabled" },
  },
  projects: [
    // đăng nhập 1 lần bằng tài khoản demo, lưu cookie cho các test sau
    { name: "dang-nhap", testMatch: /dang-nhap\.setup\.js/ },
    {
      name: "may-tinh",
      dependencies: ["dang-nhap"],
      use: { viewport: { width: 1024, height: 768 }, storageState: "e2e/.cookie.json" },
    },
    {
      name: "dien-thoai",
      dependencies: ["dang-nhap"],
      use: { viewport: { width: 375, height: 812 }, storageState: "e2e/.cookie.json" },
    },
  ],
});
