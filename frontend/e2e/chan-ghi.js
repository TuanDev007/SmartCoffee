// Lớp chặn ghi cho mọi test giao diện: test chạy trên backend + cafe.db THẬT, nên không được để
// trình duyệt test gửi lệnh ghi nào tới backend (xóa chat, hỏi Moki, đăng xuất, sửa dữ liệu...).
// Dùng: import { test, expect } from "./chan-ghi.js"; (thay cho "@playwright/test")
//
// Gắn vào context (cả phiên trình duyệt) nên phủ luôn tab mới và popup mở ra từ trang.
// Dữ liệu giả riêng của từng test (page.route) vẫn được xử lý TRƯỚC lớp này (Playwright ưu tiên route của page).
// Lưu ý: không chặn được page.request / context.request (gửi thẳng, không qua trình duyệt); các test không dùng chúng.
import { test as testGoc, expect } from "@playwright/test";

// API dạng GET nhưng có thể ghi database -> trả dữ liệu giả, không cho tới backend
const GET_GIA = {
  // tạo thông báo + cập nhật may_quay khi có máy quầy sắp hết hạn
  "/api/thong-bao/canh-bao": [],
  // cập nhật lần dùng cuối của máy quầy khi có cookie máy hợp lệ
  "/api/quay/trang-thai": { da_kich_hoat: false },
};

// Lệnh không phải GET duy nhất được cho qua: chỉ gọi lại công cụ ĐỌC của Moki để vẽ lại bảng (như F5)
const DUOC_GHI = ["POST /api/ai/workspace"];

export const test = testGoc.extend({
  context: async ({ context }, use) => {
    await context.route("**/api/**", (route) => {
      const req = route.request();
      const duongDan = new URL(req.url()).pathname;
      if (!duongDan.startsWith("/api/")) return route.fallback(); // file khác có chữ "api" trong đường dẫn
      if (req.method() === "GET") {
        if (duongDan in GET_GIA) return route.fulfill({ json: GET_GIA[duongDan] });
        return route.fallback();
      }
      if (DUOC_GHI.includes(`${req.method()} ${duongDan}`)) return route.fallback();
      return route.abort("blockedbyclient");
    });
    await use(context);
  },
});

export { expect };
