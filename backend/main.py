r"""
Backend FastAPI cho Smart Cafe mini, chia theo mô hình MVC:
  models/       Model: dữ liệu + quy tắc nghiệp vụ (đọc/ghi cafe.db, tính lịch, tính lương...)
  controllers/  Controller: nhận yêu cầu, kiểm tra quyền, gọi model, trả JSON
  services/     dịch vụ dùng chung: đăng nhập/mã hóa (auth, bao_mat), trợ lý Moki (ai/)
  core/         nền tảng: kết nối database (db), phần dùng chung cho các controller (phu_thuoc)
  View là frontend React (thư mục frontend/), backend không vẽ giao diện.
File này chỉ tạo app và ghép các controller.
Chạy: .venv\Scripts\python -m uvicorn main:app --port 8000
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from controllers import ai, cham_cong, dang_nhap, lich_ca, nhan_vien, tien_luong

app = FastAPI(title="Smart Cafe mini API")


# Cho phép frontend (chạy ở cổng khác, vd 5173) gọi được API này khi phát triển.
# allow_credentials=True để trình duyệt gửi kèm cookie phiên đăng nhập.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Ghép các controller
app.include_router(dang_nhap.router)
app.include_router(nhan_vien.router)
app.include_router(lich_ca.router)
app.include_router(tien_luong.router)
app.include_router(cham_cong.router)
app.include_router(ai.router)
