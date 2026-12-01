import { useState } from "react";
import { chuoiNgay, dungNutQuay, ngayNgan } from "./tienIch.js";

export const TRANG_THAI_DON = {
  cho_duyet: "Chờ duyệt",
  da_duyet: "Đã duyệt",
  tu_choi: "Từ chối",
  da_huy: "Đã hủy",
};

// Hôm nay dạng "YYYY-MM-DD" theo giờ máy (backend vẫn kiểm tra lại theo giờ máy chủ)
export function homNay() {
  const d = new Date();
  return chuoiNgay(d.getFullYear(), d.getMonth() + 1, d.getDate());
}

// Đơn xin off của nhân viên: trạng thái, lý do từ chối.
// Hủy được đơn Chờ duyệt, hoặc đơn Đã duyệt khi ngày off chưa tới.
export default function DanhSachDon({ don, pin, onDoi, onLoiMay }) {
  const [loi, setLoi] = useState(null);
  const [ketQua, setKetQua] = useState(null);
  const goi = dungNutQuay(pin, onDoi, onLoiMay, setLoi, setKetQua);

  function huy(d) {
    const cauHoi =
      d.trang_thai === "da_duyet"
        ? `Hủy off ngày ${ngayNgan(d.ngay)} (đã được duyệt)? Nếu ca của bạn đã có người thay thì chủ quán sẽ xếp lịch mới.`
        : `Hủy đơn xin off ngày ${ngayNgan(d.ngay)}?`;
    if (window.confirm(cauHoi)) goi(`/api/quay/off/${d.id}/huy`);
  }

  const huyDuoc = (d) =>
    d.trang_thai === "cho_duyet" ||
    (d.trang_thai === "da_duyet" && d.ngay > homNay());

  return (
    <>
      {ketQua && <p className="thong-bao-ok">{ketQua}</p>}
      {don.length === 0 && <p className="chu-phu">Chưa có đơn xin off nào.</p>}
      <ul className="lich-quay">
        {don.map((d) => (
          <li key={d.id}>
            <span>
              {ngayNgan(d.ngay)}
              <span className="chu-phu"> · {d.ly_do}</span>
              {d.ly_do_tu_choi && (
                <span className="chu-phu"> · Chủ quán: {d.ly_do_tu_choi}</span>
              )}
            </span>
            <span>
              <span className={`trang-thai-don ${d.trang_thai}`}>
                {TRANG_THAI_DON[d.trang_thai]}
              </span>
              {huyDuoc(d) && (
                <button className="nut nut-nho" onClick={() => huy(d)}>
                  Hủy
                </button>
              )}
            </span>
          </li>
        ))}
      </ul>
      {loi && <p className="thong-bao-loi">{loi}</p>}
    </>
  );
}
