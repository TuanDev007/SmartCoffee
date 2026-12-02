// Nút thao tác của một ca. Nhân viên đã nghỉ thì không sửa / hủy được, chỉ xem lịch sử;
// riêng "Xác nhận Ra" theo cờ xac_nhan_duoc của backend (người đã nghỉ: chỉ ca trong tháng làm cuối).
// Ca theo lịch chưa Vào (chưa có bản ghi chấm công): chỉ có nút "Nhập giờ" để tạo bản ghi công.
// Nếu một lượt khác đang phủ giờ ca đó (phu_boi), nhập giờ sẽ bị trùng: hiện hướng dẫn thay cho nút.
export default function NutCa({ ca, moHopThoai }) {
  const nvDangLam = ca.trang_thai_nv === "dang_lam";
  if (ca.trang_thai === "chua_vao") {
    if (ca.phu_boi) return <p className="chu-phu">{ca.phu_boi}</p>;
    return nvDangLam ? (
      <div className="hang-nut">
        <button
          className="nut nut-nho"
          onClick={() => moHopThoai({ kieu: "nhap", ca })}
        >
          Nhập giờ
        </button>
      </div>
    ) : null;
  }
  const suaDuoc = ca.trang_thai === "hop_le" && nvDangLam;
  return (
    <div className="hang-nut">
      {/* Dòng đã hủy mà ca lịch của nó vẫn chưa Vào: nhập giờ thực tế từ chính dòng này */}
      {ca.chua_vao && ca.phu_boi && <p className="chu-phu">{ca.phu_boi}</p>}
      {ca.chua_vao && nvDangLam && !ca.phu_boi && (
        <button
          className="nut nut-nho"
          onClick={() => moHopThoai({ kieu: "nhap", ca })}
        >
          Nhập giờ
        </button>
      )}
      {ca.trang_thai === "hop_le" && ca.xac_nhan_duoc && (
        <button
          className="nut nut-nho"
          onClick={() => moHopThoai({ kieu: "xac_nhan_ra", ca })}
        >
          Xác nhận Ra
        </button>
      )}
      {suaDuoc && (
        <>
          <button
            className="nut nut-nho"
            onClick={() => moHopThoai({ kieu: "sua", ca })}
          >
            Sửa
          </button>
          <button
            className="nut nut-nho nut-xoa"
            onClick={() => moHopThoai({ kieu: "huy", ca })}
          >
            Hủy
          </button>
        </>
      )}
      {ca.so_lan_sua > 0 && (
        <button
          className="nut nut-nho"
          onClick={() => moHopThoai({ kieu: "lich_su", ca })}
        >
          Lịch sử ({ca.so_lan_sua})
        </button>
      )}
    </div>
  );
}
