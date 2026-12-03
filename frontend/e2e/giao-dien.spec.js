// So giao diện trước/sau khi sửa CSS (visual regression).
//   Lần đầu / muốn lấy ảnh mốc mới: npx playwright test --update-snapshots
//   Sau khi sửa CSS:                npx playwright test   (ảnh khác mốc -> test đỏ, xem: npx playwright show-report)
import { test, expect } from "./chan-ghi.js"; // chặn mọi lệnh ghi tới backend thật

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
  [
    "cai-dat-quay",
    "/cai-dat",
    (p) => p.getByRole("tab", { name: "Màn hình quầy" }).click(),
  ],
  [
    "cai-dat-bao-mat",
    "/cai-dat",
    (p) => p.getByRole("tab", { name: "Tài khoản & bảo mật" }).click(),
  ],
  [
    "menu",
    "/dashboard",
    async (p) => {
      if (await p.locator(".nut-mo-menu").isVisible())
        await p.locator(".nut-mo-menu").click();
    },
  ],
  ["quay", "/quay"],
  ["dang-nhap", "/dang-nhap"],
  // trạng thái tương tác
  ["hover-nut", "/nhan-vien", (p) => p.locator(".nut").first().hover()],
  [
    "hover-nut-chinh",
    "/nhan-vien",
    (p) => p.locator(".nut-chinh").first().hover(),
  ],
  [
    "hover-dong-bang",
    "/nhan-vien",
    (p) => p.locator("tbody tr").first().hover(),
  ],
  [
    "focus-o-nhap",
    "/nhan-vien",
    async (p) => {
      await nut(p, "+ Thêm nhân viên").click();
      await p.locator(".o-nhap input").first().focus();
    },
  ],
  ["focus-ban-phim", "/cai-dat", (p) => p.keyboard.press("Tab")],
];

for (const [ten, url, lam] of TRANG_THAI) {
  test(ten, async ({ page }) => {
    await page.goto(url);
    await page.waitForLoadState("networkidle");
    await page.evaluate(() => document.fonts.ready); // font Gustavo tải xong mới chụp (đổi font làm xô chữ)
    if (lam) {
      await lam(page);
      await page.waitForTimeout(500);
    }
    // Dashboard: card "Kết quả kiểm tra" tự cuộn mượt lên đầu workspace khi hiện (KetQuaKiemTra.jsx),
    // lúc nhanh lúc chậm -> ảnh lệch ~60px tùy lần. Chờ tới khi card đã nằm ở đầu khung (hoặc khung hết chỗ cuộn).
    if (url === "/dashboard")
      await page.waitForFunction(() => {
        const ws = document.querySelector(".khung-workspace");
        if (!ws || !ws.textContent.includes("Kết quả kiểm tra")) return true;
        const card = ws.querySelector(".card");
        const dich =
          card.getBoundingClientRect().top - ws.getBoundingClientRect().top + ws.scrollTop;
        const toiDa = ws.scrollHeight - ws.clientHeight;
        return Math.abs(ws.scrollTop - Math.min(dich, toiDa)) < 1;
      });
    await expect(page).toHaveScreenshot(ten + ".png", {
      fullPage: true,
      mask: [page.locator(".dong-ho-quay")], // đồng hồ quầy đổi theo phút
    });
  });
}

// Dashboard có bảng của Moki: dùng dữ liệu giả ngay trong trình duyệt test (page.route),
// không gọi backend, không ghi gì vào database. Request khác GET bị chặn để không thể xóa chat thật.
const TIN_GIA = [
  { id: 1, vai_tro: "user", noi_dung: "Quán đang có mấy nhân viên?" },
  {
    id: 2,
    vai_tro: "assistant",
    noi_dung: "Dạ, quán đang có 2 nhân viên ạ.",
    workspace: {
      tool: "ds_nhan_vien",
      tham_so: {},
      component: "EmployeeTable",
    },
  },
];
const BANG_GIA = {
  tool: "ds_nhan_vien",
  tham_so: {},
  component: "EmployeeTable",
  data: [
    {
      ho_ten: "Nhân viên A",
      vi_tri: "pha_che",
      trang_thai: "dang_lam",
      ngay_vao: "2026-01-01",
      gia_gio: 25000,
      ho_so_thieu: [],
    },
    {
      ho_ten: "Nhân viên B",
      vi_tri: "phuc_vu",
      trang_thai: "dang_lam",
      ngay_vao: "2026-02-01",
      gia_gio: 22000,
      ho_so_thieu: [],
    },
  ],
};

async function dungDuLieuGia(page) {
  await page.route("**/api/ai/lich-su", (r) =>
    r.request().method() === "GET" ? r.fulfill({ json: TIN_GIA }) : r.abort(),
  );
  await page.route("**/api/ai/workspace", (r) => r.fulfill({ json: BANG_GIA }));
}

// Tải trang (F5) thì workspace bắt đầu thu gọn (SPEC): ảnh "thu gọn" chụp ngay, ảnh "có bảng" bấm mở trước
const moWs = (p) => p.getByRole("button", { name: "Hiện bảng / biểu đồ" }).click();

for (const [ten, lam] of [
  ["dashboard-co-bang", moWs],
  ["dashboard-thu-gon", null],
]) {
  test(ten, async ({ page }) => {
    await dungDuLieuGia(page);
    await page.goto("/dashboard");
    await page.waitForLoadState("networkidle");
    if (lam) await lam(page);
    await page.waitForTimeout(500); // chờ hiệu ứng trượt vào xong
    await expect(page).toHaveScreenshot(ten + ".png", { fullPage: true });
  });
}

// Đo thật (không chỉ so ảnh): sau khi bấm "Thu gọn", khung chat phải chiếm hết chiều rộng
// khả dụng của vùng nội dung (sau sidebar, trừ khoảng đệm), rồi nút "Hiện bảng / biểu đồ" mở lại được.
test("thu-gon-chat-rong-het", async ({ page }) => {
  await dungDuLieuGia(page);
  await page.goto("/dashboard");
  await page.waitForLoadState("networkidle");
  const doRong = () =>
    page.evaluate(() => {
      const nd = document.querySelector(".noi-dung");
      const cs = getComputedStyle(nd);
      return {
        khaDung:
          nd.clientWidth -
          parseFloat(cs.paddingLeft) -
          parseFloat(cs.paddingRight),
        chat: document.querySelector(".khung-chat").getBoundingClientRect()
          .width,
      };
    });

  // Vừa tải trang: workspace thu gọn sẵn, chat rộng hết
  await expect(page.locator(".khung-workspace")).toHaveCount(0);
  const r = await doRong();
  expect(Math.abs(r.chat - r.khaDung)).toBeLessThanOrEqual(1);

  await moWs(page);
  await expect(page.locator(".khung-workspace")).toBeVisible();
  // Lịch sử giả có 1 kết quả -> đúng 1 card (dev chạy khôi phục 2 lần, không được nhân đôi)
  await expect(page.locator(".the-ket-qua")).toHaveCount(1);

  // exact: không nhầm với nút "Thu gọn menu" ở sidebar
  await page.getByRole("button", { name: "Thu gọn ›", exact: true }).click();
  await expect(page.locator(".khung-workspace")).toHaveCount(0);
});

// Máy bật "giảm chuyển động": workspace hiện ra không có animation, ở cả máy tính lẫn điện thoại
// (màn hẹp dùng animation riêng ws-hien, trước đây ghi đè mất quy tắc tắt animation)
test("workspace-giam-chuyen-dong", async ({ page }) => {
  await dungDuLieuGia(page);
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("/dashboard");
  await moWs(page);
  const ws = page.locator(".khung-workspace");
  await expect(ws).toBeVisible();
  expect(await ws.evaluate((el) => getComputedStyle(el).animationName)).toBe(
    "none",
  );
});

// Lớp chặn ghi (chan-ghi.js) phải phủ cả trang đang mở, tab mới và popup mở từ trang.
// Thử bằng đường dẫn API KHÔNG tồn tại: nếu lớp chặn hỏng thì backend chỉ trả 404, không ghi/xóa được gì.
test("chan-ghi-moi-tab", async ({ page, context }) => {
  const thuGhi = (p) =>
    p.evaluate(() =>
      fetch("/api/thu-chan-ghi-khong-ton-tai", { method: "DELETE" }).then(
        () => "tới backend",
        () => "bị chặn",
      ),
    );
  await page.goto("/dang-nhap");
  expect(await thuGhi(page)).toBe("bị chặn");

  const tabMoi = await context.newPage();
  await tabMoi.goto("/dang-nhap");
  expect(await thuGhi(tabMoi)).toBe("bị chặn");

  const [popup] = await Promise.all([
    context.waitForEvent("page"),
    page.evaluate(() => window.open("/dang-nhap")),
  ]);
  await popup.waitForLoadState();
  expect(await thuGhi(popup)).toBe("bị chặn");
});
