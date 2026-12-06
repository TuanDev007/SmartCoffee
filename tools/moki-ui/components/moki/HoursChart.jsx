import { hienThang } from "../../thang.js";
import GhiChuThieuCa from "../nhan_su/GhiChuThieuCa.jsx";
import { gio } from "./tienIch.js";
import Card from "../chung/Card.jsx";

// Giống biểu đồ "Giờ làm trong tháng" ở trang Xếp ca: đậm = đã làm, nhạt = theo lịch
export default function HoursChart({ data }) {
  const lonNhat = Math.max(
    1,
    ...data.nhan_vien.map((x) => Math.max(x.gio_da_lam, x.gio_theo_lich)),
  );
  const phanTram = (g) => `${(g / lonNhat) * 100}%`;
  return (
    <Card
      tieuDe={<>Giờ làm tháng {hienThang(data.thang)}</>}
      phu={<><span className="o-mau da-lam" /> Đã làm &nbsp; <span className="o-mau theo-lich" /> Theo lịch cả tháng</>}
    >
      <div className="bieu-do">
        {data.nhan_vien.map((x) => (
          <div key={x.ho_ten} className="hang-bieu-do">
            <div className="ten-bieu-do">
              <strong>{x.ho_ten}</strong>
              <div className="chu-phu">{x.vi_tri}</div>
            </div>
            <div className="ray-bieu-do">
              <div
                className="thanh theo-lich"
                style={{ width: phanTram(x.gio_theo_lich) }}
              />
              <div
                className="thanh da-lam"
                style={{ width: phanTram(x.gio_da_lam) }}
              />
            </div>
            <div className="so-bieu-do">
              {gio(x.gio_da_lam)} / {gio(x.gio_theo_lich)} giờ
              <GhiChuThieuCa
                thieuRa={x.thieu_ra_ca}
                thieuVao={x.thieu_vao_ca}
                ngoaiLich={x.ngoai_lich}
              />
            </div>
          </div>
        ))}
      </div>
    </Card>
  );
}
