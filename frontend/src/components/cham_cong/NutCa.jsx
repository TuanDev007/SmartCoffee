// Nút thao tác của một ca. Nhân viên đã nghỉ thì không sửa / hủy được, chỉ xem lịch sử.
export default function NutCa({ ca, moHopThoai }) {
  const suaDuoc = ca.trang_thai === "hop_le" && ca.trang_thai_nv === "dang_lam";
  return (
    <div className="hang-nut">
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
