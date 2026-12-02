"""
Thiết lập chung cho pytest (pytest tự nạp file này, không cần import).

Lớp an toàn: suốt lượt chạy test, database và thư mục file hồ sơ được trỏ sang thư mục tạm,
nên lỡ có test gọi get_connection() cũng không đụng tới backend/cafe.db hay backend/uploads/.
Chạy xong thì kiểm tra lại: schema hoặc dữ liệu trong cafe.db đổi, hoặc uploads/ có file khác, là báo lỗi.
"""

import hashlib
import sqlite3
from pathlib import Path

import pytest

BACKEND = Path(__file__).parent.parent
CAFE_DB = BACKEND / "cafe.db"
UPLOADS = BACKEND / "uploads"


def noi_dung_db(file: Path):
    """Schema + dữ liệu từng bảng của database, dạng {tên: mã băm}. None nếu chưa có file.
    So NỘI DUNG chứ không so mã băm cả file: SQLite có thể ghi lại phần đầu file (bộ đếm thay đổi...)
    dù dữ liệu không đổi; so cả file thì báo lỗi oan."""
    if not file.exists():
        return None
    conn = sqlite3.connect(f"file:{file.as_posix()}?mode=ro", uri=True)  # chỉ đọc
    try:
        ket_qua = {}
        # schema: mọi bảng, index, trigger, view (câu lệnh tạo)
        cac_doi_tuong = conn.execute("SELECT type, name, sql FROM sqlite_master ORDER BY type, name").fetchall()
        ket_qua["(schema)"] = hashlib.sha256(repr(cac_doi_tuong).encode()).hexdigest()
        for loai, ten, _ in cac_doi_tuong:
            if loai == "table":
                # sắp theo repr để không phụ thuộc thứ tự SQLite trả về
                dong = sorted(repr(d) for d in conn.execute(f'SELECT * FROM "{ten}"'))
                ket_qua[ten] = hashlib.sha256("\n".join(dong).encode()).hexdigest()
        return ket_qua
    finally:
        conn.close()


def ds_file(thu_muc: Path):
    return sorted(p.name for p in thu_muc.iterdir()) if thu_muc.exists() else []


@pytest.fixture(scope="session", autouse=True)
def khong_dung_du_lieu_that(tmp_path_factory):
    db_truoc, file_truoc = noi_dung_db(CAFE_DB), ds_file(UPLOADS)
    tam = tmp_path_factory.mktemp("du_lieu")
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr("core.db.DB_PATH", tam / "cafe.db")
        mp.setattr("models.ho_so.THU_MUC_FILE", tam / "uploads")
        # controllers/nhan_vien.py chép sẵn THU_MUC_FILE lúc import nên phải trỏ riêng
        mp.setattr("controllers.nhan_vien.THU_MUC_FILE", tam / "uploads")
        yield
    # Lưu ý: nếu backend đang chạy và có người thao tác (ghi dữ liệu) đúng lúc test chạy thì kiểm tra này cũng báo
    db_sau = noi_dung_db(CAFE_DB)
    if db_truoc is not None and db_sau is not None:
        khac = sorted(k for k in db_truoc.keys() | db_sau.keys() if db_truoc.get(k) != db_sau.get(k))
    else:
        khac = [] if db_truoc == db_sau else ["(file cafe.db)"]
    assert not khac, f"test đã làm thay đổi cafe.db: {', '.join(khac)}"
    assert ds_file(UPLOADS) == file_truoc, "test đã làm thay đổi thư mục uploads/"
