import { useEffect, useState } from "react";
import { goiApi } from "../../api.js";
import Card from "../chung/Card.jsx";

export default function NguongKiemTra() {
  const [nguong, setNguong] = useState(null);
  const [loi, setLoi] = useState(null);
  const [daLuu, setDaLuu] = useState(false);

  useEffect(() => {
    goiApi("/api/cai-dat/nguong")
      .then(setNguong)
      .catch((err) => setLoi(err.message));
  }, []);

  async function luu(e) {
    e.preventDefault();
    setLoi(null);
    setDaLuu(false);
    try {
      await goiApi("/api/cai-dat/nguong", {
        method: "PUT",
        body: JSON.stringify({
          lech_gio_tuan: Number(nguong.lech_gio_tuan),
          gio_toi_da_ngay: Number(nguong.gio_toi_da_ngay),
          phut_tre_cho_phep: Number(nguong.phut_tre_cho_phep),
          phut_vao_som: Number(nguong.phut_vao_som),
          gio_qua_han_ra_ca: Number(nguong.gio_qua_han_ra_ca),
          phut_mien_xac_nhan_ra: Number(nguong.phut_mien_xac_nhan_ra),
          ngay_bao_het_han_may: Number(nguong.ngay_bao_het_han_may),
          so_ngay_off_thang: Number(nguong.so_ngay_off_thang),
          ngay_bao_truoc_off: Number(nguong.ngay_bao_truoc_off),
        }),
      });
      setDaLuu(true);
    } catch (err) {
      setLoi(err.message);
    }
  }

  if (!nguong) return loi ? <p className="thong-bao-loi">{loi}</p> : null;

  const o = (truong, nhan, nhoNhat = "1") => (
    <label className="o-nhap">
      {nhan}
      <input
        type="number"
        min={nhoNhat}
        required
        value={nguong[truong]}
        onChange={(e) => setNguong({ ...nguong, [truong]: e.target.value })}
      />
    </label>
  );

  return (
    <Card
      tieuDe={<>Ngưỡng lịch & chấm công</>}
      phu={<>Dùng khi bấm "Kiểm tra lịch" ở trang Xếp ca và ở màn hình chấm công tại quầy.</>}
      style={{ maxWidth: 440 }}
    >
      <form onSubmit={luu}>
        {o(
          "lech_gio_tuan",
          "Lệch giờ tối đa giữa nhân viên cùng vị trí (giờ/tuần)",
        )}
        {o("gio_toi_da_ngay", "Giờ làm tối đa một ngày")}
        {o("phut_tre_cho_phep", "Đi trễ / về sớm cho phép (phút)")}
        {o("phut_vao_som", "Được bấm Vào ca sớm tối đa (phút)", "0")}
        {o(
          "gio_qua_han_ra_ca",
          "Hết ca quá bao nhiêu giờ mà chưa Ra ca thì coi là quên Ra ca",
        )}
        {o(
          "phut_mien_xac_nhan_ra",
          "Ra trễ được tự tính, không cần xác nhận (phút, 0 = tắt; áp dụng cho lượt Vào từ lúc lưu)",
          "0",
        )}
        {o(
          "ngay_bao_het_han_may",
          "Báo trước bao nhiêu ngày khi máy quầy sắp hết hạn",
        )}
        {o(
          "so_ngay_off_thang",
          "Mỗi tháng nhân viên được xin off tối đa (ngày)",
        )}
        {o("ngay_bao_truoc_off", "Phải xin off trước ít nhất (ngày)")}
        {loi && <p className="thong-bao-loi">{loi}</p>}
        {daLuu && <p className="thong-bao-ok">Đã lưu ngưỡng.</p>}
        <div className="hang-nut">
          <button type="submit" className="nut nut-chinh">
            Lưu ngưỡng
          </button>
        </div>
      </form>
    </Card>
  );
}
