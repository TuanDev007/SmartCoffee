r"""
Tự kiểm tra phần hồ sơ nhân viên (ho_so.py). Chạy (trong thư mục backend): .venv\Scripts\python -m pytest tests\test_ho_so.py  (hoặc: .venv\Scripts\python -m tests.test_ho_so)
"""

from datetime import datetime

from models.ho_so import DUNG_LUONG_TOI_DA, kiem_tra_file, kiem_tra_thong_tin, khong_dau, ten_file_luu, truong_thieu

DU = {"ho_ten": "Lan", "sdt": "0901", "gia_gio": 25000, "so_cccd": "001234567890",
      "dia_chi": "Q1", "ngan_hang": "VCB", "so_tai_khoan": "0123"}


def loi(ham, *args) -> str:
    """Gọi hàm, trả về câu báo lỗi (ValueError); không lỗi thì test hỏng."""
    try:
        ham(*args)
    except ValueError as e:
        return str(e)
    raise AssertionError("đáng lẽ phải báo lỗi")


def test_ho_so_du_va_thieu():
    assert truong_thieu(DU) == []
    thieu = {**DU, "so_cccd": "", "dia_chi": "   ", "gia_gio": None}
    assert truong_thieu(thieu) == ["Đơn giá", "Số CCCD", "Địa chỉ"]


def test_kiem_tra_cccd_va_so_tai_khoan():
    kiem_tra_thong_tin("", "")  # để trống được
    kiem_tra_thong_tin("001234567890", "0123456")
    assert "12 chữ số" in loi(kiem_tra_thong_tin, "12345", "")
    assert "12 chữ số" in loi(kiem_tra_thong_tin, "00123456789a", "")
    assert "chữ số" in loi(kiem_tra_thong_tin, "", "0123-456")


def test_kiem_tra_file():
    assert kiem_tra_file("cccd.JPG", b"\xff\xd8\xff\xe0abc") == ".jpg"
    assert kiem_tra_file("hd.pdf", b"%PDF-1.7 ...") == ".pdf"
    assert "JPG, PNG hoặc PDF" in loi(kiem_tra_file, "virus.exe", b"MZ")
    assert "không đúng định dạng" in loi(kiem_tra_file, "gia.png", b"%PDF-1.7")  # PDF đổi đuôi .png
    assert "10MB" in loi(kiem_tra_file, "to.pdf", b"%PDF" + b"0" * DUNG_LUONG_TOI_DA)


def test_ten_file_luu():
    assert khong_dau("Đặng Thị  Yến!") == "dang-thi-yen"
    luc = datetime(2026, 12, 1, 1, 30, 12)
    assert ten_file_luu(7, "Nguyễn Văn Lan", "cccd", ".jpg", luc) == "nv07_nguyen-van-lan_cccd_20261201-013012.jpg"


if __name__ == "__main__":
    cac_test = [f for ten, f in list(globals().items()) if ten.startswith("test_")]
    for f in cac_test:
        f()
    print(f"OK: {len(cac_test)} bài kiểm tra hồ sơ đều đạt")
