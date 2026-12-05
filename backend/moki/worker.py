import json
import sys
from datetime import datetime
from core.db import get_connection, SCHEMA
from models.lich import VN_TZ
from services.ai.cong_cu_ai import chay_tool, LoiTool
from services.ai.tro_ly_ai import tra_loi
from services.ai.ket_noi_llm import LoiLLM

def send(event):
    print(json.dumps(event, ensure_ascii=False, default=str), flush=True)

def main():
    request = json.load(sys.stdin)
    db = get_connection()
    db.executescript(SCHEMA)
    columns = {
        "nhan_vien":"id,ho_ten,vi_tri,trang_thai,ngay_vao,ngay_lam_cuoi,pin_hash,sdt,so_cccd,dia_chi,ngan_hang,so_tai_khoan",
        "don_gia":"nhan_vien_id,gia_gio,ap_dung_tu",
        "ca_mau":"id,ten,gio_bat_dau,gio_ket_thuc,can_pha_che,can_phuc_vu,can_thu_ngan",
        "lich_ca":"id,ngay,ca_mau_id,nhan_vien_id",
        "ca_lam":"id,nhan_vien_id,gio_vao,gio_ra,nguon,ra_xac_nhan",
        "don_off":"nhan_vien_id,ngay,ly_do,trang_thai,tao_luc",
        "cai_dat":"khoa,gia_tri",
    }
    for table,fields in columns.items():
        marks = ",".join("?" for _ in fields.split(","))
        db.executemany(f"INSERT OR REPLACE INTO {table} ({fields}) VALUES ({marks})",request["snapshot"][table])
    manager = request["manager"]
    db.execute("INSERT INTO tai_khoan(id,ten_dang_nhap,mat_khau_hash) VALUES(?,?,?)",(manager,"manager",""))
    db.commit()
    if request["mode"] == "workspace":
        result = chay_tool(request["tool"],request["args"],manager)
        send({key:result[key] for key in ("component","data","tham_so")} | {"tool":request["tool"]})
    else:
        for event in tra_loi(request["history"],manager,datetime.now(VN_TZ)):
            send(event)

if __name__ == "__main__":
    try:
        main()
    except (LoiTool,LoiLLM,ValueError,TypeError) as error:
        send({"loai":"loi","noi_dung":str(error)})
