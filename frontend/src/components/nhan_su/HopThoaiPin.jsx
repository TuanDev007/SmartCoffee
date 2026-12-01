import "./HopThoaiPin.css";
// Hộp thoại hiện PIN vừa sinh. DB chỉ lưu hash nên đóng lại là không xem lại được.
export default function HopThoaiPin({ ten, pin, onDong }) {
  return (
    <div className="nen-modal">
      <div className="card modal">
        <h3>Mã PIN của {ten}</h3>
        <p className="so-pin">{pin}</p>
        <p className="chu-phu">
          Hãy ghi lại và đưa cho nhân viên. Đóng hộp thoại này là không xem lại
          được nữa.
        </p>
        <div className="hang-nut">
          <button type="button" className="nut nut-chinh" onClick={onDong}>
            Đã ghi lại
          </button>
        </div>
      </div>
    </div>
  );
}
