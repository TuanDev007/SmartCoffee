import { useState } from "react";

// Hộp thoại "Cho nghỉ việc": bắt buộc nhập ngày làm cuối thực tế.
// Ngày này quyết định tháng làm cuối: chỉ lượt có ngày của giờ Ra trong tháng đó còn được xác nhận giờ Ra.
// onLuu(ngay) gọi API; lỗi (vd ngày ở tương lai) hiện ngay trong hộp thoại.
export default function HopThoaiNghiViec({ nv, onDong, onLuu }) {
  const [ngay, setNgay] = useState("");
  const [loi, setLoi] = useState(null);
  const [dangGui, setDangGui] = useState(false);

  async function gui(e) {
    e.preventDefault();
    setLoi(null);
    setDangGui(true);
    try {
      await onLuu(ngay);
    } catch (err) {
      setLoi(err.message);
    } finally {
      setDangGui(false);
    }
  }

  return (
    <div className="nen-modal" onClick={onDong}>
      <form
        className="card modal"
        style={{ maxWidth: 400 }}
        onClick={(e) => e.stopPropagation()}
        onSubmit={gui}
      >
        <h3>Cho nghỉ việc · {nv.ho_ten}</h3>
        <p className="chu-phu">
          Nhập ngày làm việc cuối cùng thực tế, tính theo ngày Ra ca (ca qua
          đêm 31/12 → 01/01 thì ngày làm cuối từ 01/01). Sau khi nghỉ, chỉ các
          lượt có giờ Ra trong tháng của ngày này còn được xác nhận giờ Ra.
        </p>
        <label className="o-nhap">
          Ngày làm cuối
          <input
            type="date"
            required
            value={ngay}
            onChange={(e) => setNgay(e.target.value)}
          />
        </label>
        {loi && <p className="thong-bao-loi">{loi}</p>}
        <div className="hang-nut">
          <button type="button" className="nut" onClick={onDong}>
            Đóng
          </button>
          <button type="submit" className="nut nut-chinh" disabled={dangGui}>
            Cho nghỉ
          </button>
        </div>
      </form>
    </div>
  );
}
