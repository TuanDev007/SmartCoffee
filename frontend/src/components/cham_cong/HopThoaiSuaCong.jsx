import { useState } from "react";
import HopThoaiLichSu from "./HopThoaiLichSu.jsx";
import HopThoaiSuaCa from "./HopThoaiSuaCa.jsx";
import LichSuCa from "./LichSuCa.jsx";
import ThieuRaCa from "./ThieuRaCa.jsx";
import XacNhanLamThem from "./XacNhanLamThem.jsx";

// Popup Sửa công (SPEC bước 5), mở từ nút "Sửa công" ở card Giờ làm trong tháng (trang Xếp ca):
// ca thiếu check in-out (chưa Vào + thiếu Ra, lọc tháng), Xác nhận giờ làm thêm (Ra trễ quá ngưỡng), và Lịch sử ca: ca trong một tháng (kể cả đã hủy,
// ca theo lịch chưa Vào). Mọi lần sửa / nhập giờ / hủy đều bắt buộc lý do và được ghi vào lịch sử sửa.
// thang: tháng card Giờ làm đang xem (Lịch sử ca mở lên theo tháng này).
// onDoi: gọi sau mỗi lần sửa / nhập giờ / hủy để biểu đồ giờ làm tải lại.
export default function HopThoaiSuaCong({ thang, onDong, onDoi }) {
  const [lanTai, setLanTai] = useState(0); // tăng lên thì bảng tải lại
  const [hopThoai, setHopThoai] = useState(null); // { kieu: "sua" | "nhap" | "huy" | "xac_nhan_ra" | "lich_su", ca }
  // Ca vừa nhập / sửa đủ giờ thì biến khỏi bảng thiếu: báo bằng một dòng xanh
  const [thongBao, setThongBao] = useState(null);
  const taiLai = () => {
    setLanTai((n) => n + 1);
    onDoi();
  };

  return (
    // Chỉ đóng khi bấm đúng nền tối của popup này; bấm nền của hộp thoại con (Sửa / Hủy)
    // thì chỉ hộp con đóng. Hộp con đặt ngoài .card để nền tối của nó không nằm trong lớp xếp chồng của card.
    <div
      className="nen-modal"
      onClick={(e) => e.target === e.currentTarget && onDong()}
    >
      <div className="card modal modal-bang-luong">
        <div className="card-dau">
          <h3>Sửa công</h3>
          <button className="nut" onClick={onDong}>
            Đóng
          </button>
        </div>
        <ThieuRaCa
          lanTai={lanTai}
          moHopThoai={setHopThoai}
          thongBao={thongBao}
        />
        <XacNhanLamThem lanTai={lanTai} moHopThoai={setHopThoai} />
        <LichSuCa thangDau={thang} lanTai={lanTai} moHopThoai={setHopThoai} />
      </div>
      {hopThoai?.kieu === "lich_su" && (
        <HopThoaiLichSu ca={hopThoai.ca} onDong={() => setHopThoai(null)} />
      )}
      {hopThoai && hopThoai.kieu !== "lich_su" && (
        <HopThoaiSuaCa
          kieu={hopThoai.kieu}
          ca={hopThoai.ca}
          onDong={() => setHopThoai(null)}
          onXong={(cauBao) => {
            setHopThoai(null);
            setThongBao(cauBao);
            taiLai();
          }}
        />
      )}
    </div>
  );
}
