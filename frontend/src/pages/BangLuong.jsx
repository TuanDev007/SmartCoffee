import { useEffect, useState } from "react";
import { goiApi } from "../api.js";
import { hienThang } from "../ChonThang.jsx";

const tien = (so) => `${so.toLocaleString("vi-VN")}đ`;
const gio = (so) => so.toLocaleString("vi-VN", { maximumFractionDigits: 2 });

function DonGia({ dong }) {
  // Giữa tháng đổi giá thì hiện cả 2 mức; tiền vẫn tính theo giá từng ngày
  if (dong.don_gia_dau === dong.don_gia_cuoi) return tien(dong.don_gia_cuoi);
  return `${tien(dong.don_gia_dau)} → ${tien(dong.don_gia_cuoi)}`;
}

// Popup bảng lương của một tháng, có nút xuất Excel
export function HopThoaiBangLuong({ thang, onDong }) {
  const [bang, setBang] = useState(null);
  const [loi, setLoi] = useState(null);

  useEffect(() => {
    goiApi(`/api/bang-luong?thang=${thang}`)
      .then(setBang)
      .catch((err) => setLoi(err.message));
  }, [thang]);

  const tongPhuCap = bang
    ? bang.nhan_vien.reduce((s, x) => s + x.phu_cap_dem, 0)
    : 0;

  return (
    <div className="nen-modal" onClick={onDong}>
      <div
        className="card modal modal-bang-luong"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="card-dau">
          <div>
            <h3>Bảng lương tháng {hienThang(thang)}</h3>
            {bang && (
              <p className="chu-phu">
                Phụ cấp làm đêm (22h–6h): {bang.phu_cap_dem}% · ca thiếu Ra ca
                hoặc ngoài lịch chưa được tính tiền; đến sớm không tính công
              </p>
            )}
          </div>
          {/* Link tải thẳng file; cookie đăng nhập được gửi kèm vì cùng địa chỉ */}
          <a
            className="nut nut-chinh"
            href={`/api/bang-luong/excel?thang=${thang}`}
            download
          >
            Xuất Excel
          </a>
        </div>

        {bang && bang.phu_cap_dem < 30 && (
          <p className="thong-bao-loi">
            Phụ cấp đêm đang dưới mức tối thiểu 30% theo Điều 98 BLLĐ 2019.
          </p>
        )}
        {loi && <p className="thong-bao-loi">{loi}</p>}

        {bang &&
          (bang.nhan_vien.length === 0 ? (
            <p className="chu-phu">Tháng này chưa có ai có công.</p>
          ) : (
            <div className="bang-cuon">
              <table className="bang bang-luong">
                <thead>
                  <tr>
                    <th>Mã NV</th>
                    <th>Họ tên</th>
                    <th>Số CCCD</th>
                    <th>Ngân hàng</th>
                    <th>Số TK</th>
                    <th className="so">Số ca</th>
                    <th className="so">Đơn giá/giờ</th>
                    <th className="so">Giờ công</th>
                    <th className="so">Giờ đêm</th>
                    <th className="so">Phụ cấp đêm</th>
                    <th className="so">Số tiền</th>
                    <th className="so">Số lần trễ</th>
                    <th className="so">Thiếu Ra ca</th>
                    <th className="so">Ngoài lịch</th>
                  </tr>
                </thead>
                <tbody>
                  {bang.nhan_vien.map((x) => (
                    <tr key={x.id}>
                      <td>{x.ma_nv}</td>
                      <td>
                        <strong>{x.ho_ten}</strong>
                      </td>
                      <td>{x.so_cccd || "—"}</td>
                      <td>{x.ngan_hang || "—"}</td>
                      <td>{x.so_tai_khoan || "—"}</td>
                      <td className="so">{x.so_ca}</td>
                      <td className="so">
                        <DonGia dong={x} />
                      </td>
                      <td className="so">{gio(x.gio_cong)}</td>
                      <td className="so">{gio(x.gio_dem)}</td>
                      <td className="so">{tien(x.phu_cap_dem)}</td>
                      <td className="so">
                        <strong>{tien(x.so_tien)}</strong>
                      </td>
                      <td className="so">{x.so_lan_tre}</td>
                      <td className={x.thieu_ra_ca ? "so chu-do" : "so"}>
                        {x.thieu_ra_ca}
                      </td>
                      <td className={x.ngoai_lich ? "so chu-do" : "so"}>
                        {x.ngoai_lich}
                      </td>
                    </tr>
                  ))}
                  <tr className="dong-tong">
                    <td />
                    <td>Tổng</td>
                    <td colSpan={5} />
                    <td className="so">{gio(bang.tong_gio)}</td>
                    <td />
                    <td className="so">{tien(tongPhuCap)}</td>
                    <td className="so">{tien(bang.tong_tien)}</td>
                    <td colSpan={3} />
                  </tr>
                </tbody>
              </table>
            </div>
          ))}

        <div className="hang-nut">
          <button type="button" className="nut" onClick={onDong}>
            Đóng
          </button>
        </div>
      </div>
    </div>
  );
}

// Card Cài đặt: mức phụ cấp làm đêm. Dưới 30% phải tick xác nhận hiểu rủi ro pháp lý.
export function PhuCapDem() {
  const [duLieu, setDuLieu] = useState(null);
  const [muc, setMuc] = useState("");
  const [hieuRuiRo, setHieuRuiRo] = useState(false);
  const [loi, setLoi] = useState(null);
  const [daLuu, setDaLuu] = useState(false);

  function tai() {
    goiApi("/api/cai-dat/phu-cap-dem")
      .then((d) => {
        setDuLieu(d);
        setMuc(d.muc);
      })
      .catch((err) => setLoi(err.message));
  }

  useEffect(tai, []);

  async function luu(e) {
    e.preventDefault();
    setLoi(null);
    setDaLuu(false);
    try {
      await goiApi("/api/cai-dat/phu-cap-dem", {
        method: "PUT",
        body: JSON.stringify({ muc: Number(muc), hieu_rui_ro: hieuRuiRo }),
      });
      setDaLuu(true);
      setHieuRuiRo(false);
      tai();
    } catch (err) {
      setLoi(err.message);
    }
  }

  if (!duLieu) return loi ? <p className="thong-bao-loi">{loi}</p> : null;
  const duoiLuat = muc !== "" && Number(muc) < duLieu.toi_thieu;

  return (
    <div className="card" style={{ maxWidth: 440 }}>
      <div className="card-dau">
        <div>
          <h2>Phụ cấp làm đêm</h2>
          <p className="chu-phu">
            Cộng thêm cho giờ làm trong khoảng 22h–6h, tính vào bảng lương.
          </p>
        </div>
      </div>
      <form onSubmit={luu}>
        <label className="o-nhap">
          Mức phụ cấp (% đơn giá giờ)
          <input
            type="number"
            min="0"
            required
            value={muc}
            onChange={(e) => {
              setMuc(e.target.value);
              setDaLuu(false);
            }}
          />
        </label>
        {duoiLuat && (
          <div className="canh-bao">
            <p>
              Theo Điều 98 Bộ luật Lao động 2019, người làm việc vào ban đêm
              được trả thêm <strong>ít nhất {duLieu.toi_thieu}%</strong>. Đặt
              thấp hơn có thể vi phạm pháp luật lao động.
            </p>
            <label className="o-tick">
              <input
                type="checkbox"
                checked={hieuRuiRo}
                onChange={(e) => setHieuRuiRo(e.target.checked)}
              />
              Tôi đã hiểu rủi ro pháp lý và vẫn muốn dùng mức này
            </label>
          </div>
        )}
        {duLieu.muc < duLieu.toi_thieu && duLieu.xac_nhan_cuoi && (
          <p className="chu-phu">
            Mức {duLieu.xac_nhan_cuoi.muc}% đã được{" "}
            {duLieu.xac_nhan_cuoi.nguoi_xac_nhan} xác nhận lúc{" "}
            {new Date(duLieu.xac_nhan_cuoi.thoi_diem).toLocaleString("vi-VN")}.
          </p>
        )}
        {loi && <p className="thong-bao-loi">{loi}</p>}
        {daLuu && <p className="thong-bao-ok">Đã lưu phụ cấp đêm.</p>}
        <div className="hang-nut">
          <button
            type="submit"
            className="nut nut-chinh"
            disabled={duoiLuat && !hieuRuiRo}
          >
            Lưu
          </button>
        </div>
      </form>
    </div>
  );
}
