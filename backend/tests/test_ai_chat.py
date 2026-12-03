"""
Test API hỏi Moki (controllers/ai.py): sự kiện "xong" gửi kèm id của tin Moki vừa lưu.
DB là file tạm do conftest.py trỏ sẵn, không đụng cafe.db; Moki được thay bằng hàm giả, không gọi Ollama.
"""

import asyncio
import json

from controllers import ai
from core.db import get_connection, init_db


def tra_loi_gia(lich_su, tai_khoan_id, bay_gio):
    yield {"loai": "chu", "noi_dung": "Có 3 nhân viên."}
    yield {"loai": "xong", "noi_dung": "Có 3 nhân viên.",
           "workspace": {"tool": "danh_sach_nhan_vien", "tham_so": {}, "component": "EmployeeTable"}}


async def doc_het(res):
    return [json.loads(dong) async for dong in res.body_iterator if dong.strip()]


def test_su_kien_xong_co_id_tin_vua_luu(monkeypatch):
    init_db()
    monkeypatch.setattr(ai.tro_ly_ai, "tra_loi", tra_loi_gia)
    res = ai.hoi_moki(ai.CauHoiInput(cau_hoi="Quán có mấy nhân viên?"), tai_khoan_id=1)
    xong = asyncio.run(doc_het(res))[-1]

    conn = get_connection()
    try:
        dong = conn.execute("SELECT id, vai_tro, workspace FROM tin_nhan_ai ORDER BY id DESC LIMIT 1").fetchone()
    finally:
        conn.close()
    assert xong["loai"] == "xong"
    assert xong["id"] == dong[0]
    assert dong[1] == "assistant" and json.loads(dong[2])["component"] == "EmployeeTable"
