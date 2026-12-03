"""
API trợ lý Moki: lịch sử chat, hỏi Moki (trả lời dần dạng NDJSON), chạy lại workspace.
"""

import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from services.ai.cong_cu_ai import LoiTool, chay_tool
from services.ai.ket_noi_llm import LoiLLM
from core.db import get_connection
from core.phu_thuoc import _bay_gio, yeu_cau_dang_nhap
from services.ai import tro_ly_ai

router = APIRouter()


# ---------- Trợ lý Moki (AI Dashboard) ----------
# Một hội thoại chung lưu ở bảng tin_nhan_ai. Câu trả lời gửi dần về trình duyệt dạng NDJSON
# (mỗi dòng một JSON), xem các loại sự kiện ở đầu tro_ly_ai.py.


class CauHoiInput(BaseModel):
    cau_hoi: str


class WorkspaceInput(BaseModel):
    tool: str
    tham_so: dict = {}


def _dong_tin_nhan(r) -> dict:
    return {"id": r["id"], "vai_tro": r["vai_tro"], "noi_dung": r["noi_dung"],
            "workspace": json.loads(r["workspace"]) if r["workspace"] else None, "tao_luc": r["tao_luc"]}


@router.get("/api/ai/lich-su")
def lich_su_ai(_: int = Depends(yeu_cau_dang_nhap)):
    conn = get_connection()
    try:
        return [_dong_tin_nhan(r) for r in conn.execute("SELECT * FROM tin_nhan_ai ORDER BY id")]
    finally:
        conn.close()


@router.delete("/api/ai/lich-su")
def xoa_lich_su_ai(_: int = Depends(yeu_cau_dang_nhap)):
    conn = get_connection()
    try:
        conn.execute("DELETE FROM tin_nhan_ai")
        conn.commit()
        return {"ok": True}
    finally:
        conn.close()


@router.post("/api/ai/chat")
def hoi_moki(data: CauHoiInput, tai_khoan_id: int = Depends(yeu_cau_dang_nhap)):
    cau_hoi = data.cau_hoi.strip()
    if not cau_hoi or len(cau_hoi) > 1000:
        raise HTTPException(status_code=400, detail="Câu hỏi từ 1 đến 1000 ký tự")
    bay_gio = _bay_gio()
    conn = get_connection()
    try:
        conn.execute("INSERT INTO tin_nhan_ai (vai_tro, noi_dung, tao_luc) VALUES ('user', ?, ?)",
                     (cau_hoi, bay_gio.isoformat()))
        conn.commit()
        gan_day = conn.execute(
            "SELECT vai_tro, noi_dung, hoi_lai FROM tin_nhan_ai ORDER BY id DESC LIMIT ?", (tro_ly_ai.SO_TIN_GUI,)
        ).fetchall()
    finally:
        conn.close()
    lich_su = [{"role": r["vai_tro"], "content": r["noi_dung"], "hoi_lai": bool(r["hoi_lai"])}
               for r in reversed(gan_day)]

    def gui_dan():
        # Generator chạy ở luồng khác: mỗi lần cần DB thì mở kết nối riêng rồi đóng ngay
        try:
            for su_kien in tro_ly_ai.tra_loi(lich_su, tai_khoan_id, bay_gio):
                if su_kien["loai"] == "xong":
                    ws = su_kien["workspace"]
                    c = get_connection()
                    try:
                        cur = c.execute("INSERT INTO tin_nhan_ai (vai_tro, noi_dung, workspace, tao_luc, hoi_lai) "
                                        "VALUES ('assistant', ?, ?, ?, ?)",
                                        (su_kien["noi_dung"], json.dumps(ws, ensure_ascii=False) if ws else None,
                                         _bay_gio().isoformat(), int(su_kien.get("hoi_lai", False))))
                        c.commit()
                        # Gửi kèm id tin vừa lưu: frontend dùng id này để nhớ card workspace đã bị xóa
                        su_kien = {**su_kien, "id": cur.lastrowid}
                    finally:
                        c.close()
                yield json.dumps(su_kien, ensure_ascii=False, default=str) + "\n"
        except LoiLLM as loi:
            yield json.dumps({"loai": "loi", "noi_dung": str(loi)}, ensure_ascii=False) + "\n"

    return StreamingResponse(gui_dan(), media_type="application/x-ndjson")


@router.post("/api/ai/workspace")
def chay_lai_workspace(data: WorkspaceInput, tai_khoan_id: int = Depends(yeu_cau_dang_nhap)):
    """F5 trang Dashboard: gọi lại tool của kết quả cuối để lấy số mới (không dùng số đã lưu)."""
    try:
        kq = chay_tool(data.tool, data.tham_so, tai_khoan_id)
    except LoiTool as loi:
        raise HTTPException(status_code=400, detail=str(loi))
    return {"tool": data.tool, "tham_so": kq["tham_so"], "component": kq["component"], "data": kq["data"]}
