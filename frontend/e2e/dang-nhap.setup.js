// Đăng nhập bằng tài khoản demo do seed.py tạo (chỉ dùng trên máy chạy thử), lưu cookie lại.
import { test as setup, expect } from "@playwright/test";

setup("đăng nhập", async ({ page }) => {
  const res = await page.request.post("/api/dang-nhap", {
    data: { ten_dang_nhap: "admin01", mat_khau: "123456" },
  });
  expect(res.ok()).toBeTruthy();
  await page.context().storageState({ path: "e2e/.cookie.json" });
});
