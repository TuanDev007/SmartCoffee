import { useState } from "react";
import { chuoiNgay, goiQuay, ngayNgan } from "./tienIch.js";
import "./XinOff.css";

// Form xin off: chọn ngày trên lịch tháng + nhập lý do. Backend kiểm tra lại mọi luật.
export default function XinOff({ thongTin, pin, onDoi, onLoiMay, onDong }) {
  const tuNgay = thongTin.off_tu_ngay; // sớm nhất được xin (đã cộng số ngày báo trước)
  const [thang, setThang] = useState(tuNgay.slice(0, 7)); // "YYYY-MM"
  const [ngay, setNgay] = useState(null);
  const [lyDo, setLyDo] = useState("");
  const [loi, setLoi] = useState(null);
  const [dangGui, setDangGui] = useState(false);

  const [y, m] = thang.split("-").map(Number);
  const soNgay = new Date(y, m, 0).getDate();
  const oTrong = (new Date(y, m - 1, 1).getDay() + 6) % 7; // tuần bắt đầu từ thứ Hai
  const conHieuLuc = thongTin.don_off.filter(
    (d) => d.trang_thai === "cho_duyet" || d.trang_thai === "da_duyet",
  );
  const daDung = conHieuLuc.filter((d) => d.ngay.startsWith(thang)).length;

  function doiThang(buoc) {
    const d = new Date(y, m - 1 + buoc, 1);
    setThang(chuoiNgay(d.getFullYear(), d.getMonth() + 1, 1).slice(0, 7));
  }

  async function gui(e) {
    e.preventDefault();
    setLoi(null);
    setDangGui(true);
    try {
      await goiQuay("/api/quay/off", { pin, ngay, ly_do: lyDo });
      await onDoi();
      onDong();
    } catch (err) {
      if (err.ma === 403 || err.ma === 429) onLoiMay(err);
      else setLoi(err.message);
    } finally {
      setDangGui(false);
    }
  }

  return (
    <form className="xin-off" onSubmit={gui}>
      <div className="dau-lich-off">
        <button
          type="button"
          className="nut nut-nho"
          onClick={() => doiThang(-1)}
          disabled={thang <= tuNgay.slice(0, 7)}
          aria-label="Tháng trước"
        >
          ←
        </button>
        <strong>
          Tháng {m}/{y}
        </strong>
        <button
          type="button"
          className="nut nut-nho"
          onClick={() => doiThang(1)}
          aria-label="Tháng sau"
        >
          →
        </button>
      </div>
      <p className="chu-phu">
        Đã dùng {daDung}/{thongTin.so_ngay_off_thang} ngày off tháng này. Xin
        sớm nhất ngày {ngayNgan(tuNgay)}.
      </p>
      <div className="lich-off">
        {["T2", "T3", "T4", "T5", "T6", "T7", "CN"].map((t) => (
          <span key={t} className="thu">
            {t}
          </span>
        ))}
        {Array.from({ length: oTrong }, (_, i) => (
          <span key={"trong" + i} />
        ))}
        {Array.from({ length: soNgay }, (_, i) => {
          const n = chuoiNgay(y, m, i + 1);
          const daXin = conHieuLuc.some((d) => d.ngay === n);
          return (
            <button
              key={n}
              type="button"
              className={n === ngay ? "chon" : daXin ? "da-xin" : ""}
              disabled={n < tuNgay || daXin}
              onClick={() => setNgay(n)}
            >
              {i + 1}
            </button>
          );
        })}
      </div>
      <label className="o-nhap">
        Lý do {ngay && `(ngày ${ngayNgan(ngay)})`}
        <textarea
          required
          maxLength={200}
          rows={2}
          value={lyDo}
          onChange={(e) => setLyDo(e.target.value)}
        />
      </label>
      {loi && <p className="thong-bao-loi">{loi}</p>}
      <div className="hang-nut">
        <button type="button" className="nut" onClick={onDong}>
          Đóng
        </button>
        <button
          type="submit"
          className="nut nut-chinh"
          disabled={!ngay || dangGui}
        >
          Gửi đơn
        </button>
      </div>
    </form>
  );
}
