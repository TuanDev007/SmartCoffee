// So giao diện trước/sau khi sửa CSS (visual regression).
//   Lần đầu / muốn lấy ảnh mốc mới: npx playwright test --update-snapshots
//   Sau khi sửa CSS:                npx playwright test   (ảnh khác mốc -> test đỏ, xem: npx playwright show-report)
import { test, expect } from "@playwright/test";

const nut = (page, chu) => page.getByRole("button", { name: chu }).first();

// [tên, đường dẫn, thao tác sau khi trang tải xong]
const TRANG_THAI = [
  ["dashboard", "/dashboard"],
  ["nhan-vien", "/nhan-vien"],
  ["ho-so", "/nhan-vien", (p) => p.locator("tbody tr").first().click()],
  ["them-nv", "/nhan-vien", (p) => nut(p, "+ Thêm nhân viên").click()],
  ["xep-ca", "/xep-ca"],
  ["kiem-tra-lich", "/xep-ca", (p) => nut(p, "Kiểm tra lịch").click()],
  ["sua-cong", "/xep-ca", (p) => nut(p, "Sửa công").click()],
  ["bang-luong", "/xep-ca", (p) => nut(p, "Bảng lương").click()],
  ["cai-dat", "/cai-dat"],
  ["ca-mau", "/cai-dat", (p) => nut(p, "+ Thêm ca").click()],
  ["cai-dat-quay", "/cai-dat", (p) => p.getByRole("tab", { name: "Màn hình quầy" }).click()],
  ["cai-dat-bao-mat", "/cai-dat", (p) => p.getByRole("tab", { name: "Tài khoản & bảo mật" }).click()],
  ["menu", "/dashboard", async (p) => { if (await p.locator(".nut-mo-menu").isVisible()) await p.locator(".nut-mo-menu").click(); }],
  ["quay", "/quay"],
  ["dang-nhap", "/dang-nhap"],
  // trạng thái tương tác
  ["hover-nut", "/nhan-vien", (p) => p.locator(".nut").first().hover()],
  ["hover-nut-chinh", "/nhan-vien", (p) => p.locator(".nut-chinh").first().hover()],
  ["hover-dong-bang", "/nhan-vien", (p) => p.locator("tbody tr").first().hover()],
  ["focus-o-nhap", "/nhan-vien", async (p) => { await nut(p, "+ Thêm nhân viên").click(); await p.locator(".o-nhap input").first().focus(); }],
  ["focus-ban-phim", "/cai-dat", (p) => p.keyboard.press("Tab")],
];

for (const [ten, url, lam] of TRANG_THAI) {
  test(ten, async ({ page }) => {
    await page.goto(url);
    await page.waitForLoadState("networkidle");
    if (lam) {
      await lam(page);
      await page.waitForTimeout(500);
    }
    await expect(page).toHaveScreenshot(ten + ".png", {
      fullPage: true,
      mask: [page.locator(".dong-ho-quay")], // đồng hồ quầy đổi theo phút
    });
  });
}
