// Khung card dùng chung: tiêu đề + dòng mô tả nhỏ + nút bên phải, nội dung bên dưới.
//   tieuDe, phu : tiêu đề và dòng chữ phụ (chữ hoặc JSX); không có tiêu đề thì bỏ phần đầu card
//   nut         : nút / nhóm nút ở góc phải phần đầu
//   dauXuongDong: nhiều nút thì cho phần đầu xuống dòng trên màn hình hẹp
//   theRef      : gắn ref vào card (vd để cuộn tới card)
//   style       : vd { maxWidth: 440 } cho card cài đặt hẹp
export default function Card({ tieuDe, phu, nut, dauXuongDong, theRef, style, children }) {
  return (
    <div className="card" ref={theRef} style={style}>
      {tieuDe && (
        <div className="card-dau" style={dauXuongDong ? { flexWrap: "wrap" } : undefined}>
          <div>
            <h2>{tieuDe}</h2>
            {phu && <p className="chu-phu">{phu}</p>}
          </div>
          {nut}
        </div>
      )}
      {children}
    </div>
  );
}
