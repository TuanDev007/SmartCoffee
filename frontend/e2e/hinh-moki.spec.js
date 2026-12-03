// Hình Moki trên Dashboard (SPEC "Hình Moki"): kiểm tra trạng thái bằng data-state, không chỉ so ảnh.
// Toàn bộ dùng dữ liệu giả: không gửi câu hỏi thật cho Moki, không xóa chat, không ghi database.
import { test, expect } from "./chan-ghi.js"; // chặn mọi lệnh ghi tới backend thật

// Lịch sử chat trống (màn trống có hình Moki lớn); chặn mọi lệnh ghi khác GET
async function lichSuTrong(page) {
  await page.route("**/api/ai/lich-su", (r) =>
    r.request().method() === "GET" ? r.fulfill({ json: [] }) : r.abort(),
  );
}

// Giả /api/ai/chat ngay trong trang: trả từng sự kiện (mỗi dòng một JSON) theo mốc thời gian,
// để thấy được từng trạng thái như khi Moki trả lời thật. Không có request nào tới backend.
async function giaChat(page, suKien) {
  await page.addInitScript((suKien) => {
    const fetchGoc = window.fetch;
    window.fetch = (url, opts) => {
      if (!String(url).includes("/api/ai/chat")) return fetchGoc(url, opts);
      const ma = new TextEncoder();
      const dong = new ReadableStream({
        start(ctrl) {
          for (const [sau, sk] of suKien)
            setTimeout(
              () => ctrl.enqueue(ma.encode(JSON.stringify(sk) + "\n")),
              sau,
            );
          const cuoi = Math.max(...suKien.map(([sau]) => sau));
          setTimeout(() => ctrl.close(), cuoi + 300);
        },
      });
      return Promise.resolve(new Response(dong, { status: 200 }));
    };
  }, suKien);
}

const hinhNho = (page) => page.locator(".ten-moki .hinh-moki");

test("moki-man-trong", async ({ page }) => {
  await lichSuTrong(page);
  await page.goto("/dashboard");
  await page.waitForLoadState("networkidle");
  const lon = page.locator(".moki-lon .hinh-moki");
  await expect(hinhNho(page)).toHaveAttribute("data-state", "idle");
  await expect(lon).toHaveAttribute("data-state", "idle");
  expect((await hinhNho(page).boundingBox()).width).toBeCloseTo(40, 0);
  expect((await lon.boundingBox()).width).toBeCloseTo(160, 0);
  // Hai hình cùng lúc nhưng mã gradient khác nhau
  const ma = await page
    .locator(".hinh-moki linearGradient:first-of-type")
    .evaluateAll((ds) => ds.map((d) => d.id));
  expect(new Set(ma).size).toBe(2);
  // Điện thoại: màn trống cao hơn khung chat ~2px, tự cuộn xuống cuối tùy lúc font tải xong -> cuộn về đầu cho ảnh ổn định
  await page.locator(".ds-tin").evaluate((el) => (el.scrollTop = 0));
  await expect(page).toHaveScreenshot("moki-man-trong.png", { fullPage: true });
});

test("moki-doi-trang-thai", async ({ page }) => {
  await lichSuTrong(page);
  await giaChat(page, [
    [1200, { loai: "dang_goi", mo_ta: "Đang xem danh sách nhân viên..." }],
    [2400, { loai: "chu", noi_dung: "Dạ, quán đang " }],
    [2600, { loai: "chu", noi_dung: "có 2 nhân viên ạ." }],
  ]);
  await page.goto("/dashboard");
  await page.waitForLoadState("networkidle");
  await expect(hinhNho(page)).toHaveAttribute("data-state", "idle");
  await page
    .getByRole("button", { name: "Quán đang có mấy nhân viên?" })
    .click();
  // chờ phản hồi đầu tiên -> suy nghĩ; gọi công cụ / chữ hiện dần -> làm việc
  await expect(hinhNho(page)).toHaveAttribute("data-state", "thinking");
  await expect(hinhNho(page)).toHaveAttribute("data-state", "working");
  // trả lời xong, thành công -> cười khoảng 2 giây rồi về nghỉ
  await expect(hinhNho(page)).toHaveAttribute("data-state", "happy", {
    timeout: 5000,
  });
  await page.waitForTimeout(1500);
  await expect(hinhNho(page)).toHaveAttribute("data-state", "happy");
  await expect(hinhNho(page)).toHaveAttribute("data-state", "idle", {
    timeout: 2000,
  });
});

test("moki-loi-khong-cuoi", async ({ page }) => {
  await lichSuTrong(page);
  await giaChat(page, [
    [600, { loai: "loi", noi_dung: "Moki đang bận, thử lại sau." }],
  ]);
  await page.goto("/dashboard");
  await page.waitForLoadState("networkidle");
  await page
    .getByRole("button", { name: "Quán đang có mấy nhân viên?" })
    .click();
  await expect(page.locator(".tin.assistant")).toContainText("Moki đang bận");
  // dừng hỏi (nút Gửi mở lại khi có chữ) rồi theo dõi: không lúc nào cười
  await page.getByLabel("Câu hỏi cho Moki").fill("a");
  await expect(page.getByRole("button", { name: "Gửi" })).toBeEnabled({
    timeout: 3000,
  });
  for (let i = 0; i < 5; i++) {
    await expect(hinhNho(page)).toHaveAttribute("data-state", "idle");
    await page.waitForTimeout(200);
  }
  await page.getByLabel("Câu hỏi cho Moki").fill(""); // không gửi câu thử
});

test("moki-giam-chuyen-dong", async ({ page }) => {
  await lichSuTrong(page);
  const tenAnimation = () =>
    hinhNho(page)
      .locator(".hm-than")
      .evaluate((el) => getComputedStyle(el).animationName);
  await page.emulateMedia({ reducedMotion: "no-preference" });
  await page.goto("/dashboard");
  expect(await tenAnimation()).toBe("hm-tho");
  await page.emulateMedia({ reducedMotion: "reduce" });
  expect(await tenAnimation()).toBe("none");
  await expect(hinhNho(page)).toHaveAttribute("data-state", "idle"); // vẫn đổi theo trạng thái
});
