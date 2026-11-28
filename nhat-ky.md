# Nhật ký Smart Cafe mini

## 27/11/2026
### Đã làm
- Chốt `SPEC.md`: thêm đăng nhập chủ quán (bảng `tai_khoan`, tài khoản demo `admin01`), quy tắc xóa nhân viên và hủy ca (`trang_thai = da_huy`), nhân viên xem tổng giờ tháng sau khi nhập PIN, qwen3:8b tắt thinking, tham khảo Cloudy ở `D:\Claudeapp\butler`, đổi "Bốn bảng" thành "Tám bảng".
- Chốt `AGENTS.md`: thêm vào quy trình bước tự giải thích, tự sửa và ghi `nhat-ky.md`; chỉ commit khi được cho phép; agent gọi thẳng `backend\.venv\Scripts\python`; tạo `.claude/launch.json` khi dựng khung; cập nhật quy tắc xóa, đăng nhập, test lương.
- Tạo `CLAUDE.md` chỉ có dòng `@AGENTS.md` để Claude Code tự đọc AGENTS.md mỗi phiên.
- `git init` cho project, tạo `.gitignore` (bỏ qua `.env`, `.venv/`, `node_modules/`, `__pycache__/`, `*.db`).
- Commit đầu tiên `1cdd13d` "Chốt SPEC, AGENTS, CLAUDE cho v1" (4 file: SPEC.md, AGENTS.md, CLAUDE.md, .gitignore). Chưa push.

### Tôi hiểu được
Câu hỏi gợi ý để tự trả lời:
1. Commit khác push ở chỗ nào?
2. Vì sao .gitignore bỏ qua .venv?
3. Vì sao mật khẩu phải lưu dạng hash?

- ...

### Còn chưa hiểu
- ...
