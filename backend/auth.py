"""
Hàm băm (hash) dùng chung cho PIN nhân viên và mật khẩu chủ quán.

Dùng PBKDF2 (hashlib có sẵn, không cần cài thêm thư viện).
Mỗi lần băm sinh một "salt" (chuỗi ngẫu nhiên) riêng, trộn vào trước khi băm,
để hai người cùng PIN/mật khẩu không ra chuỗi hash giống nhau.
"""

import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone

VN_TZ = timezone(timedelta(hours=7))
_ITERATIONS = 100_000  # số vòng lặp băm, càng nhiều càng chậm đoán mò
THOI_HAN_PHIEN = timedelta(hours=12)  # phiên đăng nhập hết hạn sau 12 giờ
TEN_COOKIE = "phien"


def hash_value(raw: str) -> str:
    """Băm PIN hoặc mật khẩu, trả về chuỗi "salt_hex:hash_hex" để lưu vào DB."""
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", raw.encode("utf-8"), salt, _ITERATIONS)
    return f"{salt.hex()}:{digest.hex()}"


def verify_value(raw: str, stored: str) -> bool:
    """So sánh PIN/mật khẩu vừa nhập với chuỗi hash đã lưu."""
    salt_hex, digest_hex = stored.split(":")
    salt = bytes.fromhex(salt_hex)
    digest = hashlib.pbkdf2_hmac("sha256", raw.encode("utf-8"), salt, _ITERATIONS)
    return digest.hex() == digest_hex


def tao_phien(conn, tai_khoan_id: int) -> str:
    """Tạo một phiên đăng nhập mới, trả về token để đặt vào cookie."""
    token = secrets.token_hex(32)
    now = datetime.now(VN_TZ)
    het_han = now + THOI_HAN_PHIEN
    conn.execute(
        "INSERT INTO phien_dang_nhap (token, tai_khoan_id, tao_luc, het_han) "
        "VALUES (?, ?, ?, ?)",
        (token, tai_khoan_id, now.isoformat(), het_han.isoformat()),
    )
    conn.commit()
    return token


def kiem_tra_phien(conn, token: str | None) -> int | None:
    """Kiểm tra token có hợp lệ và chưa hết hạn không.

    Trả về tai_khoan_id nếu hợp lệ, None nếu không (thiếu cookie, token sai,
    hoặc phiên đã hết hạn).
    """
    if not token:
        return None
    row = conn.execute(
        "SELECT tai_khoan_id, het_han FROM phien_dang_nhap WHERE token = ?",
        (token,),
    ).fetchone()
    if row is None:
        return None
    het_han = datetime.fromisoformat(row["het_han"])
    if datetime.now(VN_TZ) > het_han:
        return None
    return row["tai_khoan_id"]


def xoa_phien(conn, token: str) -> None:
    """Xóa phiên đăng nhập (dùng khi đăng xuất)."""
    conn.execute("DELETE FROM phien_dang_nhap WHERE token = ?", (token,))
    conn.commit()
