// Workspace tối đa 3 card (SPEC "Bố cục" của AI Dashboard): kiểm tra bằng số card và nội dung, không chỉ so ảnh.
// Toàn bộ dùng dữ liệu giả trong trình duyệt test: không gửi câu hỏi thật cho Moki, không xóa chat,
// không ghi database. Lớp chan-ghi.js vẫn chặn mọi lệnh ghi lọt tới backend thật.
import { test, expect } from "./chan-ghi.js";

// Lịch sử giả: 4 câu trả lời có bảng (id 2, 4, 6, 8). Mỗi bảng ghi số id trong tham số "so"
// để biết card nào là của tin nào.
const wsCua = (so) => ({ tool: "ds_nhan_vien", tham_so: { so }, component: "EmployeeTable" });
const TIN_GIA = [2, 4, 6, 8].flatMap((so) => [
  { id: so - 1, vai_tro: "user", noi_dung: `Câu hỏi ${so}` },
  { id: so, vai_tro: "assistant", noi_dung: `Trả lời ${so}`, workspace: wsCua(so) },
]);
const bangCua = (so) => ({
  ...wsCua(so),
  data: [
    {
      ho_ten: `Kết quả ${so}`,
      vi_tri: "pha_che",
      trang_thai: "dang_lam",
      ngay_vao: "2026-01-01",
      gia_gio: 25000,
      ho_so_thieu: [],
    },
  ],
});

async function dungDuLieuGia(page) {
  await page.route("**/api/ai/lich-su", (r) =>
    r.request().method() === "GET" ? r.fulfill({ json: TIN_GIA }) : r.abort(),
  );
  // Gọi lại tool khi F5: trả bảng theo đúng số trong tham số
  await page.route("**/api/ai/workspace", (r) =>
    r.fulfill({ json: bangCua(r.request().postDataJSON().tham_so.so) }),
  );
}

// Giả /api/ai/chat ngay trong trang (như hinh-moki.spec.js): Moki trả bảng "Kết quả 9", tin lưu id 10
async function giaChat(page) {
  await page.addInitScript((ws) => {
    const suKien = [
      { loai: "workspace", workspace: ws },
      { loai: "chu", noi_dung: "Dạ đây ạ." },
      { loai: "xong", noi_dung: "Dạ đây ạ.", workspace: ws, id: 10 },
    ];
    const fetchGoc = window.fetch;
    window.fetch = (url, opts) => {
      if (!String(url).includes("/api/ai/chat")) return fetchGoc(url, opts);
      const ma = new TextEncoder();
      const dong = new ReadableStream({
        start(ctrl) {
          for (const sk of suKien) ctrl.enqueue(ma.encode(JSON.stringify(sk) + "\n"));
          ctrl.close();
        },
      });
      return Promise.resolve(new Response(dong, { status: 200 }));
    };
  }, bangCua(9));
}

const cards = (page) => page.locator(".the-ket-qua");
const moWs = (page) => page.getByRole("button", { name: "Hiện bảng / biểu đồ" }).click();

async function hoi(page, cau) {
  await page.getByLabel("Câu hỏi cho Moki").fill(cau);
  await page.getByRole("button", { name: "Gửi" }).click();
}

test("workspace-3-card", async ({ page }) => {
  const xoa = []; // mọi request DELETE (phải luôn rỗng: xóa card không xóa lịch sử chat)
  page.on("request", (r) => r.method() === "DELETE" && xoa.push(r.url()));
  await dungDuLieuGia(page);
  await giaChat(page);

  // Tải trang: workspace thu gọn; mở ra có đúng 3 card mới nhất, mới nhất ở trên
  await page.goto("/dashboard");
  await expect(page.getByRole("button", { name: "Hiện bảng / biểu đồ" })).toBeVisible();
  await expect(page.locator(".khung-workspace")).toHaveCount(0);
  await moWs(page);
  await expect(cards(page)).toHaveCount(3);
  await expect(cards(page).nth(0)).toContainText("Kết quả 8");
  await expect(cards(page).nth(1)).toContainText("Kết quả 6");
  await expect(cards(page).nth(2)).toContainText("Kết quả 4");
  await expect(page.locator(".tin")).toHaveCount(8);

  // Đủ 3 card mà Moki trả kết quả mới: không thêm card, báo trong chat ngay dưới câu trả lời
  await hoi(page, "Câu hỏi 9");
  await expect(page.locator(".bao-du-card")).toContainText("hãy xóa một card trước");
  await expect(cards(page)).toHaveCount(3);
  await expect(page.locator(".khung-workspace")).not.toContainText("Kết quả 9");

  // Xóa card "Kết quả 8": còn 2 card, tin nhắn giữ nguyên, không có lệnh xóa nào
  await cards(page).nth(0).getByRole("button", { name: "Xóa card khỏi workspace" }).click();
  await expect(cards(page)).toHaveCount(2);
  await expect(page.locator(".khung-workspace")).not.toContainText("Kết quả 8");
  await expect(page.locator(".tin")).toHaveCount(10);

  // Còn chỗ: kết quả mới thêm lên đầu; Moki trả lời xong thì card nhận id 10, xóa card thì trình duyệt nhớ id
  await hoi(page, "Câu hỏi 9 lần nữa");
  await expect(cards(page)).toHaveCount(3);
  await expect(cards(page).nth(0)).toContainText("Kết quả 9");
  await expect(page.locator(".bao-du-card")).toHaveCount(1); // không báo thêm lần nữa
  await expect(page.getByRole("button", { name: "Gửi" })).toBeDisabled(); // ô trống sau khi gửi
  await cards(page).nth(0).getByRole("button", { name: "Xóa card khỏi workspace" }).click();
  // 10 ghi từ lúc bị từ chối (đủ 3 card), 8 là card vừa xóa; xóa card 10 lần nữa không ghi trùng
  expect(await page.evaluate(() => JSON.parse(localStorage.getItem("mokiCardDaXoa")))).toEqual([10, 8]);

  // F5: thu gọn; khôi phục 3 kết quả mới nhất chưa bị xóa (6, 4, 2), card 8 đã xóa không quay lại
  await page.reload();
  await expect(page.getByRole("button", { name: "Hiện bảng / biểu đồ" })).toBeVisible();
  await expect(page.locator(".khung-workspace")).toHaveCount(0);
  await moWs(page);
  await expect(cards(page)).toHaveCount(3);
  await expect(cards(page).nth(0)).toContainText("Kết quả 6");
  await expect(cards(page).nth(2)).toContainText("Kết quả 2");
  await expect(page.locator(".khung-workspace")).not.toContainText("Kết quả 8");
  // id 10 không còn trong lịch sử giả nên bị dọn khỏi danh sách đã xóa
  expect(await page.evaluate(() => JSON.parse(localStorage.getItem("mokiCardDaXoa")))).toEqual([8]);

  expect(xoa).toEqual([]);
});

// Mô phỏng backend thật ngay trong trang: lịch sử chat lưu ở sessionStorage (còn sau F5); mỗi lần hỏi,
// "backend" lưu câu hỏi + câu trả lời (có workspace tool/tham số như bảng tin_nhan_ai) rồi trả lời dần,
// sự kiện "xong" kèm id đến sau 1,5 giây để kịp xóa card khi chưa có id. Không request nào tới backend thật.
async function giaBackend(page) {
  await page.addInitScript(() => {
    const KHOA = "lichSuGia";
    if (!sessionStorage.getItem(KHOA)) {
      const ds = [2, 4, 6, 8].flatMap((so) => [
        { id: so - 1, vai_tro: "user", noi_dung: `Câu hỏi ${so}` },
        {
          id: so,
          vai_tro: "assistant",
          noi_dung: `Trả lời ${so}`,
          workspace: { tool: "ds_nhan_vien", tham_so: { so }, component: "EmployeeTable" },
        },
      ]);
      sessionStorage.setItem(KHOA, JSON.stringify(ds));
    }
    const docLs = () => JSON.parse(sessionStorage.getItem(KHOA));
    const bang = (ws) => ({
      ...ws,
      data: [
        {
          ho_ten: `Kết quả ${ws.tham_so.so}`,
          vi_tri: "pha_che",
          trang_thai: "dang_lam",
          ngay_vao: "2026-01-01",
          gia_gio: 25000,
          ho_so_thieu: [],
        },
      ],
    });
    const json = (x) => Promise.resolve(new Response(JSON.stringify(x), { status: 200 }));
    const fetchGoc = window.fetch;
    window.fetch = (url, opts = {}) => {
      const u = String(url);
      const kieu = opts.method || "GET";
      if (u.includes("/api/ai/lich-su") && kieu === "GET") return json(docLs());
      if (u.includes("/api/ai/workspace")) return json(bang(JSON.parse(opts.body)));
      if (u.includes("/api/ai/chat")) {
        const ds = docLs();
        const id = ds[ds.length - 1].id + 2; // id tin Moki sắp lưu
        const ws = { tool: "ds_nhan_vien", tham_so: { so: id }, component: "EmployeeTable" };
        ds.push(
          { id: id - 1, vai_tro: "user", noi_dung: JSON.parse(opts.body).cau_hoi },
          { id, vai_tro: "assistant", noi_dung: `Trả lời ${id}`, workspace: ws },
        );
        sessionStorage.setItem(KHOA, JSON.stringify(ds));
        const suKien = [
          [0, { loai: "workspace", workspace: bang(ws) }],
          [100, { loai: "chu", noi_dung: `Trả lời ${id}` }],
          [1500, { loai: "xong", noi_dung: `Trả lời ${id}`, workspace: ws, id }],
        ];
        const ma = new TextEncoder();
        const dong = new ReadableStream({
          start(ctrl) {
            for (const [sau, sk] of suKien)
              setTimeout(() => ctrl.enqueue(ma.encode(JSON.stringify(sk) + "\n")), sau);
            setTimeout(() => ctrl.close(), 1600);
          },
        });
        return Promise.resolve(new Response(dong, { status: 200 }));
      }
      if (kieu !== "GET") return Promise.reject(new Error("chặn ghi trong test"));
      return fetchGoc(url, opts);
    };
  });
}

// Chờ Moki trả lời xong (nút Gửi bật lại khi có chữ trong ô)
async function hoiVaChoXong(page, cau) {
  await hoi(page, cau);
  await page.getByLabel("Câu hỏi cho Moki").fill("chờ");
  await expect(page.getByRole("button", { name: "Gửi" })).toBeEnabled({ timeout: 5000 });
  await page.getByLabel("Câu hỏi cho Moki").fill("");
}

test("workspace-khong-hien-lai-sau-f5", async ({ page }) => {
  await giaBackend(page);
  await page.goto("/dashboard");
  await moWs(page);
  await expect(cards(page)).toHaveCount(3); // 8, 6, 4

  // Lỗi 1: kết quả thứ tư bị từ chối (đủ 3 card) không được thành card sau F5; tin vẫn trong lịch sử
  await hoiVaChoXong(page, "Câu hỏi 10");
  await expect(page.locator(".bao-du-card")).toBeVisible();
  await page.reload();
  await moWs(page);
  await expect(page.locator(".tin.assistant").last()).toContainText("Trả lời 10");
  await expect(cards(page)).toHaveCount(3);
  await expect(cards(page).nth(0)).toContainText("Kết quả 8");
  await expect(page.locator(".khung-workspace")).not.toContainText("Kết quả 10");

  // Lỗi 2: card bị xóa khi Moki chưa trả lời xong (chưa có id) cũng không quay lại sau F5
  await cards(page).nth(0).getByRole("button", { name: "Xóa card khỏi workspace" }).click(); // xóa 8
  await hoi(page, "Câu hỏi 12");
  await expect(cards(page).nth(0)).toContainText("Kết quả 12");
  await cards(page).nth(0).getByRole("button", { name: "Xóa card khỏi workspace" }).click(); // trước "xong"
  await page.getByLabel("Câu hỏi cho Moki").fill("chờ");
  await expect(page.getByRole("button", { name: "Gửi" })).toBeEnabled({ timeout: 5000 });
  expect(await page.evaluate(() => JSON.parse(localStorage.getItem("mokiCardDaXoa")))).toEqual([10, 8, 12]);

  await page.reload();
  await moWs(page);
  await expect(page.locator(".tin.assistant").last()).toContainText("Trả lời 12");
  await expect(page.locator(".tin")).toHaveCount(12); // lịch sử chat giữ đủ
  await expect(cards(page)).toHaveCount(3);
  await expect(cards(page).nth(0)).toContainText("Kết quả 6");
  await expect(cards(page).nth(1)).toContainText("Kết quả 4");
  await expect(cards(page).nth(2)).toContainText("Kết quả 2");
});
