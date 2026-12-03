// Nhận diện ONE POINT (SPEC "Nhận diện ONE POINT"): đo thật font, màu, cấp chữ, không chỉ so ảnh.
// Chạy trên cả máy tính (1024px) và điện thoại (375px); chỉ đọc dữ liệu, lệnh ghi bị chan-ghi.js chặn.
import { test, expect } from "./chan-ghi.js"; // chặn mọi lệnh ghi tới backend thật

// Cỡ / chiều cao dòng (px) mong đợi; hai cấp tiêu đề nhỏ lại trên màn hẹp (<= 900px)
const CO = {
  "may-tinh": { h1: [40, 50], h2: [24, 30] },
  "dien-thoai": { h1: [28, 35], h2: [20, 25] },
};

// Đọc kiểu chữ / màu đã tính của phần tử đầu tiên khớp selector
const kieu = (page, sel) =>
  page.locator(sel).first().evaluate((el) => {
    const cs = getComputedStyle(el);
    return {
      co: parseFloat(cs.fontSize),
      dong: parseFloat(cs.lineHeight),
      dam: cs.fontWeight,
      gian: cs.letterSpacing,
      font: cs.fontFamily,
      mau: cs.color,
      nen: cs.backgroundColor,
    };
  });

test("branding-font-tieng-viet", async ({ page }) => {
  await page.goto("/dang-nhap");
  await page.evaluate(() => document.fonts.ready);
  const kq = await page.evaluate(async () => {
    const cau = "Đăng nhập tài khoản chủ quán ữ ỹ ặ ơ ư";
    // ép trình duyệt tải Be Vietnam Pro Medium (tiêu đề) và Light (chú thích) rồi xem đã tải xong chưa
    await document.fonts.load('500 16px "Be Vietnam Pro"', cau);
    await document.fonts.load('300 12px "Be Vietnam Pro"', cau);
    const daTai = (ten) =>
      [...document.fonts]
        .filter((f) => f.family.replace(/"/g, "") === ten && f.status === "loaded")
        .map((f) => f.weight);
    return {
      fontThan: getComputedStyle(document.body).fontFamily,
      fontH1: getComputedStyle(document.querySelector("h1")).fontFamily,
      khongPhaiBeVietnam: [...document.fonts].filter((f) => f.family.replace(/"/g, "") !== "Be Vietnam Pro").length,
      beVietnam: daTai("Be Vietnam Pro"),
      coTheVe: document.fonts.check('500 16px "Be Vietnam Pro"', cau),
    };
  });
  expect(kq.fontThan.startsWith('"Be Vietnam Pro"')).toBe(true); // chữ thân: Be Vietnam Pro
  expect(kq.fontH1.startsWith('"Be Vietnam Pro"')).toBe(true); // tiêu đề cũng Be Vietnam Pro
  expect(kq.khongPhaiBeVietnam).toBe(0); // không còn khai báo font nào khác (Gustavo đã bỏ)
  expect(kq.beVietnam).toEqual(expect.arrayContaining(["300", "500"]));
  expect(kq.coTheVe).toBe(true);
});

test("branding-mau-va-cap-chu", async ({ page }, testInfo) => {
  const co = CO[testInfo.project.name];
  await page.goto("/dang-nhap");
  await page.evaluate(() => document.fonts.ready);

  // Nền trang Warm White, chữ tiêu đề One Point Black
  expect((await kieu(page, "body")).nen).toBe("rgb(241, 238, 231)");
  const h1 = await kieu(page, "h1");
  expect([h1.co, h1.dong]).toEqual(co.h1);
  expect(h1.font.startsWith('"Be Vietnam Pro"')).toBe(true);
  expect(h1.dam).toBe("500"); // Be Vietnam Pro Medium
  expect(h1.mau).toBe("rgb(0, 0, 0)");
  expect(parseFloat(h1.gian)).toBeCloseTo(-0.02 * co.h1[0], 2); // giãn chữ -0.02em

  // Nút chính: kính tối One Point Black hơi trong, chữ Pure White
  const nut = await kieu(page, ".nut-chinh");
  expect(await page.locator(".nut-chinh").first().evaluate((el) => getComputedStyle(el).backgroundImage)).toContain(
    "rgba(0, 0, 0, 0.88)",
  );
  expect(nut.mau).toBe("rgb(250, 250, 250)");

  // Chú thích (CAPTION): Be Vietnam Pro 12/20, Light, giãn 0.06em
  const chuThich = await kieu(page, ".chu-phu");
  expect(chuThich.font.startsWith('"Be Vietnam Pro"')).toBe(true);
  expect([chuThich.co, chuThich.dong, chuThich.dam]).toEqual([12, 20, "300"]);
  expect(parseFloat(chuThich.gian)).toBeCloseTo(0.06 * 12, 2); // giãn chữ 0.06em

  // Dashboard (dữ liệu giả): tiêu đề "Moki" là H2, tin nhắn là BODY 16/26, tin của chủ quán Coffee Brown
  await page.route("**/api/ai/lich-su", (r) =>
    r.request().method() === "GET"
      ? r.fulfill({
          json: [
            { id: 1, vai_tro: "user", noi_dung: "Tuần này ai làm nhiều giờ nhất?" },
            { id: 2, vai_tro: "assistant", noi_dung: "Dạ, Huy làm nhiều nhất ạ." },
          ],
        })
      : r.abort(),
  );
  await page.goto("/dashboard");
  await expect(page.locator(".tin.assistant")).toBeVisible();
  const h2 = await kieu(page, ".dau-chat h2");
  expect([h2.co, h2.dong, h2.dam]).toEqual([...co.h2, "500"]);
  expect(h2.font.startsWith('"Be Vietnam Pro"')).toBe(true);
  const tin = await kieu(page, ".tin.assistant");
  expect([tin.co, tin.dong]).toEqual([16, 26]);
  // Tin chủ quán: chữ tối Ink Blue Black trên nền Coffee Brown nhạt, trong suốt (SPEC "Giao diện chat")
  expect((await kieu(page, ".tin.user")).mau).toBe("rgb(35, 46, 48)");
  const nenTin = await page
    .locator(".tin.user")
    .first()
    .evaluate((el) => getComputedStyle(el).backgroundImage);
  const doDucTin = [...nenTin.matchAll(/rgba\(97, 69, 55, ([\d.]+)\)/g)].map((m) => +m[1]);
  expect(doDucTin.length).toBeGreaterThan(0);
  expect(Math.max(...doDucTin)).toBeLessThan(0.5);

  // Chữ bảng / nút / ô nhập dùng body nhỏ 14/22
  const thanTrang = await kieu(page, "body");
  expect([thanTrang.co, thanTrang.dong]).toEqual([14, 22]);
  expect(tin.font.startsWith('"Be Vietnam Pro"')).toBe(true); // tin chat dùng Be Vietnam Pro
});

// Card nội dung là kính trong + có bóng nổi (kể cả từng card con trong Cài đặt); popup vẫn nền đục
// và nằm trên cùng (che các card khác và nút ☰). Chỉ mở popup, không bấm Lưu.
for (const trang of ["/cai-dat", "/xep-ca"]) {
  test(`branding-card-kinh-noi ${trang}`, async ({ page }) => {
    await page.goto(trang);
    await page.waitForLoadState("networkidle");
    // (hàm chạy trong trình duyệt nên phải viết ngay tại đây)
    const cacCard = await page.locator(".card:not(.modal)").evaluateAll((ds) =>
      ds.map((el) => {
        const kinh = getComputedStyle(el, "::before"); // lớp kính nằm ở ::before
        // độ đục của các màu rgba trong nền kính (gradient): < 1 là còn trong
        const doDuc = [...kinh.backgroundImage.matchAll(/rgba\([^)]*,\s*([\d.]+)\)/g)].map(
          (m) => +m[1],
        );
        return {
          bong: getComputedStyle(el).boxShadow,
          lopKinh: kinh.display,
          mo: kinh.backdropFilter,
          trongNhat: Math.max(...doDuc),
        };
      }),
    );
    expect(cacCard.length).toBeGreaterThan(1);
    for (const c of cacCard) {
      expect(c.bong).not.toBe("none");
      expect(c.lopKinh).not.toBe("none");
      expect(c.mo).toContain("blur");
      expect(c.trongNhat).toBeLessThan(1); // nền kính trong, không đục
    }
  });
}

test("branding-popup-duc-tren-cung", async ({ page }) => {
  await page.goto("/cai-dat");
  await page.waitForLoadState("networkidle");
  await page.getByRole("button", { name: "+ Thêm ca" }).first().click();
  const modal = page.locator(".nen-modal .modal");
  await expect(modal).toBeVisible();
  expect(await modal.evaluate((el) => getComputedStyle(el).backgroundColor)).toBe(
    "rgb(250, 250, 250)",
  ); // Pure White đục

  // Điểm ở giữa card con cuối cùng (nằm sau popup trong trang) và nút ☰ (nếu đang hiện) đều bị lớp nền tối của popup che
  const biChe = await page.evaluate(() => {
    const kiem = (el) => {
      if (!el || el.getClientRects().length === 0) return true; // không hiện thì bỏ qua
      const r = el.getBoundingClientRect();
      const x = r.left + r.width / 2;
      const y = Math.min(Math.max(r.top + r.height / 2, 1), innerHeight - 1);
      return Boolean(document.elementFromPoint(x, y)?.closest(".nen-modal"));
    };
    const cards = [...document.querySelectorAll(".nhom-cai-dat > .card")];
    return { cardKhac: kiem(cards.at(-1)), nutMenu: kiem(document.querySelector(".nut-mo-menu")) };
  });
  expect(biChe).toEqual({ cardKhac: true, nutMenu: true });
});

// Nút bấm (SPEC "Cách dùng màu"): mọi nút chức năng là kính nổi, kể cả Sửa / Xóa theo dòng bảng
// và nút trong popup. Chỉ mở popup / rê chuột, không bấm Lưu.
const kieuNut = (loc) =>
  loc.evaluate((el) => {
    const cs = getComputedStyle(el);
    const doDuc = [...cs.backgroundImage.matchAll(/rgba\([^)]*,\s*([\d.]+)\)/g)].map((m) => +m[1]);
    return {
      bong: cs.boxShadow,
      mo: cs.backdropFilter,
      nen: cs.backgroundColor,
      trongNhat: doDuc.length ? Math.max(...doDuc) : 1,
    };
  });

const laKinh = (k) => {
  expect(k.bong).not.toBe("none");
  expect(k.mo).toContain("blur");
  expect(k.trongNhat).toBeLessThan(1);
};

test("branding-nut-kinh-noi", async ({ page }) => {
  // Nút chức năng trên card: nút chính và nút phụ đều là kính
  await page.goto("/xep-ca");
  await page.waitForLoadState("networkidle");
  const kiemTra = page.getByRole("button", { name: "Kiểm tra lịch" });
  const tuanTruoc = page.getByRole("button", { name: /Tuần trước/ });
  laKinh(await kieuNut(kiemTra));
  laKinh(await kieuNut(tuanTruoc));

  // Rê chuột: chỉ đổi màu, bóng giữ nguyên
  const bongTruoc = (await kieuNut(tuanTruoc)).bong;
  await tuanTruoc.hover();
  const khiRe = await kieuNut(tuanTruoc);
  expect(khiRe.bong).toBe(bongTruoc);
  expect(khiRe.nen).toBe("rgb(97, 69, 55)"); // nền Coffee Brown khi rê chuột như cũ

  // Nhân sự: Sửa / Xóa / Cho nghỉ trong dòng đều là kính
  await page.goto("/nhan-vien");
  await page.waitForLoadState("networkidle");
  const dong = page.locator(".bang tbody tr").first();
  laKinh(await kieuNut(dong.getByRole("button", { name: "Sửa" })));
  const choNghi = page.locator(".bang tbody").getByRole("button", { name: "Cho nghỉ" }).first();
  if (await choNghi.count()) laKinh(await kieuNut(choNghi));
  const xoa = page.locator(".bang tbody").getByRole("button", { name: "Xóa" }).first();
  if (await xoa.count()) laKinh(await kieuNut(xoa));

  // Cài đặt: Sửa / Xóa ca mẫu và nút Lưu / Hủy trong popup đều là kính
  await page.goto("/cai-dat");
  await page.waitForLoadState("networkidle");
  const dongCa = page.locator(".bang tbody tr").first();
  laKinh(await kieuNut(dongCa.getByRole("button", { name: "Sửa" })));
  laKinh(await kieuNut(dongCa.getByRole("button", { name: "Xóa" })));
  await page.getByRole("button", { name: "+ Thêm ca" }).first().click();
  const modal = page.locator(".nen-modal .modal");
  await expect(modal).toBeVisible();
  laKinh(await kieuNut(modal.getByRole("button", { name: "Lưu" })));
  laKinh(await kieuNut(modal.getByRole("button", { name: "Hủy" })));
});

// Tag vị trí trang Xếp ca (SPEC "Cách dùng màu"): 3 kiểu khác nhau, đều tách rõ khỏi nền card.
// Đo trên dòng chú thích (luôn có đủ 3 tag, không phụ thuộc dữ liệu lịch). Chỉ xem, không bấm gì.
test("branding-tag-vi-tri", async ({ page }) => {
  await page.goto("/xep-ca");
  await page.waitForLoadState("networkidle");
  const tag = (vt) =>
    page.locator(`.chu-thich .the-nguoi.${vt}`).evaluate((el) => {
      const cs = getComputedStyle(el);
      return {
        nen: cs.backgroundColor,
        vien: cs.borderTopWidth === "0px" ? "none" : `${cs.borderTopWidth} ${cs.borderTopColor}`,
        chu: cs.color,
        cao: el.getBoundingClientRect().height,
      };
    });
  const phaChe = await tag("pha_che");
  const phucVu = await tag("phuc_vu");
  const thuNgan = await tag("thu_ngan");
  expect(phaChe).toMatchObject({ nen: "rgb(97, 69, 55)", vien: "none", chu: "rgb(250, 250, 250)" });
  expect(phucVu).toMatchObject({ nen: "rgb(250, 250, 250)", vien: "1px rgb(35, 46, 48)", chu: "rgb(35, 46, 48)" });
  expect(thuNgan).toMatchObject({ nen: "rgb(212, 191, 172)", vien: "1px rgb(97, 69, 55)", chu: "rgb(35, 46, 48)" });
  // Viền không làm tag cao hơn: 3 tag cao bằng nhau
  expect(phucVu.cao).toBeCloseTo(phaChe.cao, 1);
  expect(thuNgan.cao).toBeCloseTo(phaChe.cao, 1);
});
