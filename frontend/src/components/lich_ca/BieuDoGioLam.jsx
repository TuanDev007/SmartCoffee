import { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";
import { goiApi } from "../../api.js";
import { hienThang, thangHienTai } from "../../thang.js";
import { VI_TRI } from "../../viTri.js";
import HopThoaiSuaCong from "../cham_cong/HopThoaiSuaCong.jsx";
import NutChonThang from "../chung/NutChonThang.jsx";
import HopThoaiBangLuong from "../luong/HopThoaiBangLuong.jsx";
import GhiChuThieuCa from "../nhan_su/GhiChuThieuCa.jsx";
import Card from "../chung/Card.jsx";

// Biểu đồ ngang: mỗi nhân viên một thanh. Phần đậm = giờ đã làm thật (chấm công),
// phần nhạt = giờ theo lịch cả tháng. Tải lại khi đổi tháng hoặc khi lịch thay đổi.
export default function BieuDoGioLam({ lich }) {
  const [thang, setThang] = useState(thangHienTai);
  const [duLieu, setDuLieu] = useState([]);
  const [loi, setLoi] = useState(null);
  const [xemLuong, setXemLuong] = useState(false);
  const [xemSuaCong, setXemSuaCong] = useState(false);
  const [lanSua, setLanSua] = useState(0); // tăng sau mỗi lần sửa công để tải lại biểu đồ
  const [soThieu, setSoThieu] = useState(0); // số ca thiếu check in-out, hiện trên nút
  // Bấm "Mở Sửa công" ở thanh nhắc công tồn: sang trang này kèm state moSuaCong -> mở popup
  const viTri = useLocation();
  useEffect(() => {
    if (viTri.state?.moSuaCong) setXemSuaCong(true);
  }, [viTri.state?.moSuaCong]);

  useEffect(() => {
    goiApi(`/api/lich-ca/gio-cong?thang=${thang}`)
      .then((d) => {
        setDuLieu(d);
        setLoi(null);
      })
      .catch((err) => setLoi(err.message));
  }, [thang, lich, lanSua]);

  useEffect(() => {
    goiApi("/api/sua-cong/ca-thieu")
      .then((ds) => setSoThieu(ds.length))
      .catch(() => {}); // chỉ là con số trên nút, lỗi thì để 0
  }, [lanSua]);

  // Thanh dài nhất ứng với người nhiều giờ nhất trong tháng
  const lonNhat = Math.max(
    1,
    ...duLieu.map((x) => Math.max(x.gio_da_lam, x.gio_theo_lich)),
  );
  const phanTram = (gio) => `${(gio / lonNhat) * 100}%`;
  const so = (gio) => gio.toLocaleString("vi-VN");

  return (
    <>
      <Card
        tieuDe={<>Giờ làm trong tháng {hienThang(thang)}</>}
        phu={<><span className="o-mau da-lam" /> Đã làm (chấm công) &nbsp; <span className="o-mau theo-lich" /> Theo lịch cả tháng</>}
        nut={
          <div className="thao-tac" style={{ flexWrap: "wrap" }}>
            <NutChonThang thang={thang} doiThang={setThang} />
            <button
              className="nut nut-chinh"
              onClick={() => setXemSuaCong(true)}
            >
              Sửa công {soThieu > 0 && `(${soThieu})`}
            </button>
            <button className="nut nut-chinh" onClick={() => setXemLuong(true)}>
              Bảng lương
            </button>
          </div>
        }
        dauXuongDong
      >
        {loi && <p className="thong-bao-loi">{loi}</p>}
        <div className="bieu-do">
          {duLieu.map((x) => (
            <div key={x.id} className="hang-bieu-do">
              <div className="ten-bieu-do">
                <strong>{x.ho_ten}</strong>
                <div className="chu-phu">{VI_TRI[x.vi_tri]}</div>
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
                {so(x.gio_da_lam)} / {so(x.gio_theo_lich)} giờ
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
      {/* Popup nằm ngoài .card để phủ cả màn hình */}
      {xemLuong && (
        <HopThoaiBangLuong thang={thang} onDong={() => setXemLuong(false)} />
      )}
      {xemSuaCong && (
        <HopThoaiSuaCong
          thang={thang}
          onDong={() => setXemSuaCong(false)}
          onDoi={() => setLanSua((n) => n + 1)}
        />
      )}
    </>
  );
}
