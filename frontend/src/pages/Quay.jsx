import { useEffect, useRef, useState } from "react";

// Màn hình quầy: nhân viên nhập PIN để Vào ca / Ra ca.
// Trang riêng, không cần đăng nhập chủ quán, không có link qua trang quản lý.

const GIAY_TU_THOAT = 30; // không thao tác 30 giây thì quay về bàn phím
const GIAY_THONG_BAO = 5; // sau khi Vào/Ra ca, hiện thông báo 5 giây

const THU = ["CN", "T2", "T3", "T4", "T5", "T6", "T7"];
const ngayNgan = (ngay) => {
  const [y, m, d] = ngay.split("-").map(Number);
  return `${THU[new Date(y, m - 1, d).getDay()]} ${String(d).padStart(2, "0")}/${String(m).padStart(2, "0")}`;
};
const tien = (so) => `${so.toLocaleString("vi-VN")}đ`;

// Gọi API quầy. Lỗi trả về { thong_diep, so_giay } để hiện đếm ngược khi bị khóa.
async function goiQuay(duongDan, duLieu) {
  const res = await fetch(duongDan, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(duLieu),
  });
  const data = await res.json().catch(() => null);
  if (!res.ok) {
    const d = data?.detail;
    const loi = new Error(
      typeof d === "string" ? d : d?.thong_diep || `Lỗi ${res.status}`,
    );
    loi.ma = res.status;
    loi.soGiay = d?.so_giay || 0;
    throw loi;
  }
  return data;
}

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

const TRANG_THAI_DON = {
  cho_duyet: "Chờ duyệt",
  da_duyet: "Đã duyệt",
  tu_choi: "Từ chối",
  da_huy: "Đã hủy",
};

// Ngày dạng "YYYY-MM-DD" (theo lịch, không lệch múi giờ)
const chuoiNgay = (y, m, d) =>
  `${y}-${String(m).padStart(2, "0")}-${String(d).padStart(2, "0")}`;

// Hôm nay dạng "YYYY-MM-DD" theo giờ máy (backend vẫn kiểm tra lại theo giờ máy chủ)
function homNay() {
  const d = new Date();
  return chuoiNgay(d.getFullYear(), d.getMonth() + 1, d.getDate());
}

// Gọi API quầy cho các nút nhỏ (hủy đơn, đổi ca...): trả về câu thông báo hoặc lỗi.
// Lỗi máy bị thu hồi / màn hình khóa thì chuyển cho màn hình chính xử lý.
function dungNutQuay(pin, onDoi, onLoiMay, setLoi, setKetQua) {
  return async (duongDan, duLieu = {}) => {
    setLoi(null);
    setKetQua(null);
    try {
      const kq = await goiQuay(duongDan, { pin, ...duLieu });
      if (kq?.thong_diep) setKetQua(kq.thong_diep);
      await onDoi();
      return true;
    } catch (err) {
      if (err.ma === 403 || err.ma === 429) onLoiMay(err);
      else setLoi(err.message);
      return false;
    }
  };
}

// Đơn xin off của nhân viên: trạng thái, lý do từ chối.
// Hủy được đơn Chờ duyệt, hoặc đơn Đã duyệt khi ngày off chưa tới.
function DanhSachDon({ don, pin, onDoi, onLoiMay }) {
  const [loi, setLoi] = useState(null);
  const [ketQua, setKetQua] = useState(null);
  const goi = dungNutQuay(pin, onDoi, onLoiMay, setLoi, setKetQua);

  function huy(d) {
    const cauHoi =
      d.trang_thai === "da_duyet"
        ? `Hủy off ngày ${ngayNgan(d.ngay)} (đã được duyệt)? Nếu ca của bạn đã có người thay thì chủ quán sẽ xếp lịch mới.`
        : `Hủy đơn xin off ngày ${ngayNgan(d.ngay)}?`;
    if (window.confirm(cauHoi)) goi(`/api/quay/off/${d.id}/huy`);
  }

  const huyDuoc = (d) =>
    d.trang_thai === "cho_duyet" ||
    (d.trang_thai === "da_duyet" && d.ngay > homNay());

  return (
    <>
      {ketQua && <p className="thong-bao-ok">{ketQua}</p>}
      {don.length === 0 && <p className="chu-phu">Chưa có đơn xin off nào.</p>}
      <ul className="lich-quay">
        {don.map((d) => (
          <li key={d.id}>
            <span>
              {ngayNgan(d.ngay)}
              <span className="chu-phu"> · {d.ly_do}</span>
              {d.ly_do_tu_choi && (
                <span className="chu-phu"> · Chủ quán: {d.ly_do_tu_choi}</span>
              )}
            </span>
            <span>
              <span className={`trang-thai-don ${d.trang_thai}`}>
                {TRANG_THAI_DON[d.trang_thai]}
              </span>
              {huyDuoc(d) && (
                <button className="nut nut-nho" onClick={() => huy(d)}>
                  Hủy
                </button>
              )}
            </span>
          </li>
        ))}
      </ul>
      {loi && <p className="thong-bao-loi">{loi}</p>}
    </>
  );
}

const TRANG_THAI_DOI_CA = {
  cho_tra_loi: "Chờ trả lời",
  dong_y: "Đã đổi",
  tu_choi: "Từ chối",
  da_huy: "Đã hủy",
  het_hieu_luc: "Hết hiệu lực",
};

// Đổi ca: đề nghị đã gửi / nhận được, và form gửi đề nghị mới
function DoiCa({ thongTin, pin, onDoi, onLoiMay }) {
  const [loi, setLoi] = useState(null);
  const [ketQua, setKetQua] = useState(null);
  const [luaChon, setLuaChon] = useState(null); // null = form đang đóng
  const [caCuaToi, setCaCuaToi] = useState("");
  const [caDoiLay, setCaDoiLay] = useState("");
  const goi = dungNutQuay(pin, onDoi, onLoiMay, setLoi, setKetQua);

  async function moForm() {
    setLoi(null);
    setKetQua(null);
    try {
      setLuaChon(await goiQuay("/api/quay/doi-ca/lua-chon", { pin }));
    } catch (err) {
      if (err.ma === 403 || err.ma === 429) onLoiMay(err);
      else setLoi(err.message);
    }
  }

  async function gui(e) {
    e.preventDefault();
    const xong = await goi("/api/quay/doi-ca", {
      ca_cua_toi: Number(caCuaToi),
      ca_doi_lay: Number(caDoiLay),
    });
    if (!xong) return; // lỗi thì giữ form để chọn lại
    setLuaChon(null);
    setCaCuaToi("");
    setCaDoiLay("");
  }

  return (
    <>
      {ketQua && <p className="thong-bao-ok">{ketQua}</p>}
      {thongTin.doi_ca.length > 0 && (
        <ul className="lich-quay">
          {thongTin.doi_ca.map((d) => (
            <li key={d.id}>
              <span>
                {d.la_nguoi_gui
                  ? `Bạn đề nghị ${d.ten_nguoi_nhan}`
                  : `${d.ten_nguoi_gui} đề nghị bạn`}
                <div className="chu-phu">{d.mo_ta}</div>
              </span>
              <span>
                <span className={`trang-thai-don ${d.trang_thai}`}>
                  {TRANG_THAI_DOI_CA[d.trang_thai]}
                </span>
                {d.trang_thai === "cho_tra_loi" &&
                  (d.la_nguoi_gui ? (
                    <button
                      className="nut nut-nho"
                      onClick={() => goi(`/api/quay/doi-ca/${d.id}/huy`)}
                    >
                      Hủy
                    </button>
                  ) : (
                    <>
                      <button
                        className="nut nut-nho"
                        onClick={() =>
                          goi(`/api/quay/doi-ca/${d.id}/tra-loi`, {
                            dong_y: false,
                          })
                        }
                      >
                        Từ chối
                      </button>
                      <button
                        className="nut nut-nho nut-chinh"
                        onClick={() =>
                          goi(`/api/quay/doi-ca/${d.id}/tra-loi`, {
                            dong_y: true,
                          })
                        }
                      >
                        Đồng ý
                      </button>
                    </>
                  ))}
              </span>
            </li>
          ))}
        </ul>
      )}

      {luaChon ? (
        <form className="xin-off" onSubmit={gui}>
          <p className="chu-phu">
            Đổi ca với người cùng vị trí, trong 14 ngày tới (từ ngày mai). Người
            kia nhập PIN và đồng ý thì lịch đổi luôn.
          </p>
          <label className="o-nhap">
            Ca của bạn
            <select
              required
              value={caCuaToi}
              onChange={(e) => setCaCuaToi(e.target.value)}
            >
              <option value="">— Chọn ca muốn đổi đi —</option>
              {luaChon.ca_cua_toi.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.ten}
                </option>
              ))}
            </select>
          </label>
          <label className="o-nhap">
            Đổi lấy ca của
            <select
              required
              value={caDoiLay}
              onChange={(e) => setCaDoiLay(e.target.value)}
            >
              <option value="">— Chọn ca của đồng nghiệp —</option>
              {luaChon.ca_dong_nghiep.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.ho_ten} · {c.ten}
                </option>
              ))}
            </select>
          </label>
          {loi && <p className="thong-bao-loi">{loi}</p>}
          <div className="hang-nut">
            <button
              type="button"
              className="nut"
              onClick={() => setLuaChon(null)}
            >
              Đóng
            </button>
            <button type="submit" className="nut nut-chinh">
              Gửi đề nghị
            </button>
          </div>
        </form>
      ) : (
        <>
          {loi && <p className="thong-bao-loi">{loi}</p>}
          <button className="nut" onClick={moForm}>
            + Đổi ca
          </button>
        </>
      )}
    </>
  );
}

// Form xin off: chọn ngày trên lịch tháng + nhập lý do. Backend kiểm tra lại mọi luật.
function XinOff({ thongTin, pin, onDoi, onLoiMay, onDong }) {
  const tuNgay = thongTin.off_tu_ngay; // sớm nhất được xin (đã cộng số ngày báo trước)
  const [thang, setThang] = useState(tuNgay.slice(0, 7)); // "YYYY-MM"
  const [ngay, setNgay] = useState(null);
  const [lyDo, setLyDo] = useState("");
  const [loi, setLoi] = useState(null);
  const [dangGui, setDangGui] = useState(false);

  const [y, m] = thang.split("-").map(Number);
  const soNgay = new Date(y, m, 0).getDate();
  const oTrong = (new Date(y, m - 1, 1).getDay() + 6) % 7; // tuần bắt đầu từ thứ Hai
  const conHieuLuc = thongTin.don_off.filter(
    (d) => d.trang_thai === "cho_duyet" || d.trang_thai === "da_duyet",
  );
  const daDung = conHieuLuc.filter((d) => d.ngay.startsWith(thang)).length;

  function doiThang(buoc) {
    const d = new Date(y, m - 1 + buoc, 1);
    setThang(chuoiNgay(d.getFullYear(), d.getMonth() + 1, 1).slice(0, 7));
  }

  async function gui(e) {
    e.preventDefault();
    setLoi(null);
    setDangGui(true);
    try {
      await goiQuay("/api/quay/off", { pin, ngay, ly_do: lyDo });
      await onDoi();
      onDong();
    } catch (err) {
      if (err.ma === 403 || err.ma === 429) onLoiMay(err);
      else setLoi(err.message);
    } finally {
      setDangGui(false);
    }
  }

  return (
    <form className="xin-off" onSubmit={gui}>
      <div className="dau-lich-off">
        <button
          type="button"
          className="nut nut-nho"
          onClick={() => doiThang(-1)}
          disabled={thang <= tuNgay.slice(0, 7)}
          aria-label="Tháng trước"
        >
          ←
        </button>
        <strong>
          Tháng {m}/{y}
        </strong>
        <button
          type="button"
          className="nut nut-nho"
          onClick={() => doiThang(1)}
          aria-label="Tháng sau"
        >
          →
        </button>
      </div>
      <p className="chu-phu">
        Đã dùng {daDung}/{thongTin.so_ngay_off_thang} ngày off tháng này. Xin
        sớm nhất ngày {ngayNgan(tuNgay)}.
      </p>
      <div className="lich-off">
        {["T2", "T3", "T4", "T5", "T6", "T7", "CN"].map((t) => (
          <span key={t} className="thu">
            {t}
          </span>
        ))}
        {Array.from({ length: oTrong }, (_, i) => (
          <span key={"trong" + i} />
        ))}
        {Array.from({ length: soNgay }, (_, i) => {
          const n = chuoiNgay(y, m, i + 1);
          const daXin = conHieuLuc.some((d) => d.ngay === n);
          return (
            <button
              key={n}
              type="button"
              className={n === ngay ? "chon" : daXin ? "da-xin" : ""}
              disabled={n < tuNgay || daXin}
              onClick={() => setNgay(n)}
            >
              {i + 1}
            </button>
          );
        })}
      </div>
      <label className="o-nhap">
        Lý do {ngay && `(ngày ${ngayNgan(ngay)})`}
        <textarea
          required
          maxLength={200}
          rows={2}
          value={lyDo}
          onChange={(e) => setLyDo(e.target.value)}
        />
      </label>
      {loi && <p className="thong-bao-loi">{loi}</p>}
      <div className="hang-nut">
        <button type="button" className="nut" onClick={onDong}>
          Đóng
        </button>
        <button
          type="submit"
          className="nut nut-chinh"
          disabled={!ngay || dangGui}
        >
          Gửi đơn
        </button>
      </div>
    </form>
  );
}

// Máy chưa kích hoạt: chủ quán nhập tài khoản + mật khẩu + tên máy một lần.
// Sai mật khẩu 5 lần thì tài khoản chủ quán bị khóa 15 phút (backend xử lý).
function KichHoatMay({ onXong }) {
  const [form, setForm] = useState({
    ten_dang_nhap: "",
    mat_khau: "",
    ten_may: "",
  });
  const [loi, setLoi] = useState(null);
  const [dangGui, setDangGui] = useState(false);
  const doi = (truong) => (e) => setForm({ ...form, [truong]: e.target.value });

  async function gui(e) {
    e.preventDefault();
    setLoi(null);
    setDangGui(true);
    try {
      await goiQuay("/api/quay/kich-hoat", form);
      onXong();
    } catch (err) {
      setLoi(err.message);
    } finally {
      setDangGui(false);
    }
  }

  return (
    <form className="form-kich-hoat" onSubmit={gui}>
      <h1>Máy chưa được kích hoạt</h1>
      <p className="chu-phu">
        Chỉ máy quầy đã kích hoạt mới chấm công được. Chủ quán nhập tài khoản để
        kích hoạt máy này.
      </p>
      <label className="o-nhap">
        Tài khoản chủ quán
        <input
          required
          autoComplete="username"
          value={form.ten_dang_nhap}
          onChange={doi("ten_dang_nhap")}
        />
      </label>
      <label className="o-nhap">
        Mật khẩu
        <input
          required
          type="password"
          autoComplete="current-password"
          value={form.mat_khau}
          onChange={doi("mat_khau")}
        />
      </label>
      <label className="o-nhap">
        Tên máy (vd: iPad quầy)
        <input
          required
          maxLength={50}
          value={form.ten_may}
          onChange={doi("ten_may")}
        />
      </label>
      {loi && <p className="thong-bao-loi">{loi}</p>}
      <button type="submit" className="nut nut-chinh" disabled={dangGui}>
        Kích hoạt máy này
      </button>
    </form>
  );
}
