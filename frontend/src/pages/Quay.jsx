import { useEffect, useRef, useState } from "react";
import DanhSachDon from "../components/quay/DanhSachDon.jsx";
import DoiCa from "../components/quay/DoiCa.jsx";
import KichHoatMay from "../components/quay/KichHoatMay.jsx";
import XinOff from "../components/quay/XinOff.jsx";
import { goiQuay, ngayNgan } from "../components/quay/tienIch.js";
import "./Quay.css";

// Màn hình quầy: nhân viên nhập PIN để Vào ca / Ra ca.
// Trang riêng, không cần đăng nhập chủ quán, không có link qua trang quản lý.

const GIAY_TU_THOAT = 30; // không thao tác 30 giây thì quay về bàn phím

const GIAY_THONG_BAO = 5; // sau khi Vào/Ra ca, hiện thông báo 5 giây

const tien = (so) => `${so.toLocaleString("vi-VN")}đ`;

export default function Quay() {
  const [pin, setPin] = useState("");
  const [thongTin, setThongTin] = useState(null); // kết quả sau khi nhập đúng PIN
  const [thongBao, setThongBao] = useState(null); // "Đã vào ca lúc ..."
  const [loi, setLoi] = useState(null);
  const [khoaDen, setKhoaDen] = useState(0); // thời điểm (ms) hết khóa
  const [bayGio, setBayGio] = useState(Date.now());
  const [dangGui, setDangGui] = useState(false);
  const [daKichHoat, setDaKichHoat] = useState(null); // null = đang hỏi backend
  const hanThoat = useRef(0); // thời điểm (ms) tự quay về bàn phím

  // Máy này đã được chủ quán kích hoạt làm máy quầy chưa (thẻ nằm trong cookie)
  useEffect(() => {
    fetch("/api/quay/trang-thai")
      .then((res) => res.json())
      .then((d) => setDaKichHoat(d.da_kich_hoat))
      .catch(() => setLoi("Không kết nối được máy chủ"));
  }, []);

  const [xemOff, setXemOff] = useState(false); // đang mở form xin off

  function veBanPhim() {
    setPin("");
    setXemOff(false);
    setThongTin(null);
    setThongBao(null);
    setLoi(null);
  }

  // Đồng hồ 1 giây: đếm ngược khóa và tự thoát
  useEffect(() => {
    const t = setInterval(() => {
      const nay = Date.now();
      setBayGio(nay);
      if (hanThoat.current && nay > hanThoat.current) {
        hanThoat.current = 0;
        veBanPhim();
      }
    }, 1000);
    return () => clearInterval(t);
  }, []);

  const conKhoa = Math.max(0, Math.ceil((khoaDen - bayGio) / 1000));

  function xuLyLoi(err) {
    if (err.ma === 403) {
      // Máy bị thu hồi: về form kích hoạt
      veBanPhim();
      setDaKichHoat(false);
      return;
    }
    if (err.ma === 429) setKhoaDen(Date.now() + err.soGiay * 1000);
    setLoi(err.message);
  }

  async function guiPin(maPin) {
    setDangGui(true);
    setLoi(null);
    try {
      setThongTin(await goiQuay("/api/quay/pin", { pin: maPin }));
      hanThoat.current = Date.now() + GIAY_TU_THOAT * 1000;
    } catch (err) {
      setPin("");
      xuLyLoi(err);
    } finally {
      setDangGui(false);
    }
  }

  // Sau khi gửi / hủy đơn off: hỏi lại thông tin để danh sách đơn cập nhật
  async function taiLaiThongTin() {
    setThongTin(await goiQuay("/api/quay/pin", { pin }));
  }

  function bamSo(so) {
    if (conKhoa || dangGui || pin.length >= 4) return;
    const moi = pin + so;
    setPin(moi);
    setLoi(null);
    if (moi.length === 4) guiPin(moi); // đủ 4 số thì tự gửi
  }

  // Bàn phím máy tính cũng nhập được (tiện khi thử trên laptop)
  useEffect(() => {
    function phim(e) {
      if (!daKichHoat || thongTin || thongBao) return;
      if (/^[0-9]$/.test(e.key)) bamSo(e.key);
      if (e.key === "Backspace") setPin((p) => p.slice(0, -1));
    }
    window.addEventListener("keydown", phim);
    return () => window.removeEventListener("keydown", phim);
  });

  async function chamCong(xacNhanSom = false) {
    setDangGui(true);
    setLoi(null);
    try {
      const laVao = thongTin.nut === "vao_ca";
      const kq = await goiQuay(laVao ? "/api/quay/vao-ca" : "/api/quay/ra-ca", {
        pin,
        xac_nhan_som: xacNhanSom,
      });
      setThongTin(null);
      setThongBao(kq.thong_diep);
      hanThoat.current = Date.now() + GIAY_THONG_BAO * 1000;
    } catch (err) {
      // Ra ca sớm: hỏi lại, đồng ý thì gửi lại kèm xác nhận
      if (err.ma === 409 && window.confirm(err.message)) {
        setDangGui(false);
        return chamCong(true);
      }
      xuLyLoi(err);
    } finally {
      setDangGui(false);
    }
  }

  // Có thao tác thì gia hạn tự thoát thêm 30 giây
  const giaHan = () => {
    if (thongTin) hanThoat.current = Date.now() + GIAY_TU_THOAT * 1000;
  };

  return (
    <div className="trang-quay" onClick={giaHan} onInput={giaHan}>
      <div className="khung-quay">
        <div className="dong-ho-quay">
          {new Date(bayGio).toLocaleTimeString("vi-VN", {
            hour: "2-digit",
            minute: "2-digit",
          })}
        </div>

        {daKichHoat === false && (
          <KichHoatMay onXong={() => setDaKichHoat(true)} />
        )}

        {daKichHoat && thongBao && (
          <div className="thong-bao-quay">
            <div className="dau-tick">✓</div>
            <p>{thongBao}</p>
          </div>
        )}

        {daKichHoat && !thongBao && !thongTin && (
          <>
            <h1>Chấm công</h1>
            <p className="chu-phu">Nhập mã PIN 4 số</p>
            <div className="o-pin">
              {[0, 1, 2, 3].map((i) => (
                <span
                  key={i}
                  className={i < pin.length ? "cham day" : "cham"}
                />
              ))}
            </div>
            {conKhoa > 0 ? (
              <p className="thong-bao-loi">
                Màn hình đang khóa do nhập sai nhiều lần. Thử lại sau{" "}
                {Math.floor(conKhoa / 60)}:
                {String(conKhoa % 60).padStart(2, "0")}
              </p>
            ) : (
              loi && <p className="thong-bao-loi">{loi}</p>
            )}
            <div className="ban-phim">
              {["1", "2", "3", "4", "5", "6", "7", "8", "9"].map((so) => (
                <button
                  key={so}
                  onClick={() => bamSo(so)}
                  disabled={conKhoa > 0}
                >
                  {so}
                </button>
              ))}
              <button onClick={() => setPin("")} disabled={conKhoa > 0}>
                Xóa
              </button>
              <button onClick={() => bamSo("0")} disabled={conKhoa > 0}>
                0
              </button>
              <button
                onClick={() => setPin((p) => p.slice(0, -1))}
                disabled={conKhoa > 0}
              >
                ←
              </button>
            </div>
          </>
        )}

        {daKichHoat && thongTin && (
          <div className="thong-tin-quay">
            <h1>Xin chào, {thongTin.ho_ten}</h1>

            {thongTin.dang_mo ? (
              <p>
                Đang trong ca <strong>{thongTin.dang_mo.ca}</strong> · vào lúc{" "}
                {thongTin.dang_mo.gio_vao}
              </p>
            ) : (
              <p>
                Ca hôm nay:{" "}
                {thongTin.ca_hom_nay.length === 0
                  ? "không có"
                  : thongTin.ca_hom_nay
                      .map((c) => `${c.ten} ${c.gio_bat_dau}–${c.gio_ket_thuc}`)
                      .join(", ")}
              </p>
            )}

            {thongTin.nut === "ra_ca" ? (
              <button
                className="nut-quay ra"
                onClick={() => chamCong()}
                disabled={dangGui}
              >
                Ra ca
              </button>
            ) : (
              <>
                <button
                  className="nut-quay vao"
                  onClick={() => chamCong()}
                  disabled={dangGui || !thongTin.vao_duoc}
                >
                  Vào ca
                </button>
                {!thongTin.vao_duoc && (
                  <p className="thong-bao-loi">{thongTin.ly_do_khong_vao}</p>
                )}
              </>
            )}
            {loi && <p className="thong-bao-loi">{loi}</p>}

            <div className="o-so-quay">
              <div>
                <span className="chu-phu">Giờ công tháng này</span>
                <strong>
                  {thongTin.gio_cong_thang.toLocaleString("vi-VN")} giờ
                </strong>
              </div>
              <div>
                <span className="chu-phu">Tạm tính</span>
                <strong>{tien(thongTin.tien_tam_tinh)}</strong>
              </div>
            </div>

            <h3>Lịch ca tuần này</h3>
            {thongTin.lich_tuan_nay.length === 0 ? (
              <p className="chu-phu">Chưa được xếp ca nào.</p>
            ) : (
              <ul className="lich-quay">
                {thongTin.lich_tuan_nay.map((c, i) => (
                  <li key={i}>
                    <span>{ngayNgan(c.ngay)}</span>
                    <span>
                      {c.ten} {c.gio_bat_dau}–{c.gio_ket_thuc}
                      {c.gio_ket_thuc <= c.gio_bat_dau && " (hôm sau)"}
                    </span>
                  </li>
                ))}
              </ul>
            )}

            <h3>Xin off</h3>
            {xemOff ? (
              <XinOff
                thongTin={thongTin}
                pin={pin}
                onDoi={taiLaiThongTin}
                onLoiMay={xuLyLoi}
                onDong={() => setXemOff(false)}
              />
            ) : (
              <>
                <DanhSachDon
                  don={thongTin.don_off}
                  pin={pin}
                  onDoi={taiLaiThongTin}
                  onLoiMay={xuLyLoi}
                />
                <button className="nut" onClick={() => setXemOff(true)}>
                  + Xin off
                </button>
              </>
            )}

            <h3>Đổi ca</h3>
            <DoiCa
              thongTin={thongTin}
              pin={pin}
              onDoi={taiLaiThongTin}
              onLoiMay={xuLyLoi}
            />

            <button className="nut" onClick={veBanPhim}>
              Thoát (
              {Math.max(0, Math.ceil((hanThoat.current - bayGio) / 1000))}s)
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
