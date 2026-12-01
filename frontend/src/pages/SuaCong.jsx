import { useEffect, useState } from "react";
import { goiApi } from "../api.js";
import { VI_TRI } from "../viTri.js";
import { hienThang, NutChonThang } from "../ChonThang.jsx";

// Popup Sửa công (SPEC bước 5), mở từ nút "Sửa công" ở card Giờ làm trong tháng (trang Xếp ca):
// ca thiếu check in-out (lọc tháng) + thêm ca tay, và Lịch sử ca: mọi ca trong một tháng (kể cả đã hủy).
// Mọi lần sửa / thêm / hủy đều bắt buộc lý do và được ghi vào lịch sử sửa.

const THU = ["CN", "T2", "T3", "T4", "T5", "T6", "T7"];

// "2026-12-03T06:00:00+07:00" -> "T5 03/12 06:00"
function hienGio(iso) {
  if (!iso) return "—";
  const [ngay, gio] = iso.split("T");
  const [y, m, d] = ngay.split("-").map(Number);
  return `${THU[new Date(y, m - 1, d).getDay()]} ${String(d).padStart(2, "0")}/${String(m).padStart(2, "0")} ${gio.slice(0, 5)}`;
}

// thang: tháng card Giờ làm đang xem (Lịch sử ca mở lên theo tháng này).
// onDoi: gọi sau mỗi lần sửa / thêm / hủy để biểu đồ giờ làm tải lại.
export function HopThoaiSuaCong({ thang, onDong, onDoi }) {
  const [lanTai, setLanTai] = useState(0); // tăng lên thì bảng tải lại
  const [hopThoai, setHopThoai] = useState(null); // { kieu: "sua" | "them" | "huy" | "lich_su", ca }
  // Ca thêm tay đã đủ giờ ra nên không hiện trong bảng thiếu: báo bằng một dòng xanh
  const [thongBao, setThongBao] = useState(null);
  const taiLai = () => {
    setLanTai((n) => n + 1);
    onDoi();
  };

  return (
    // Chỉ đóng khi bấm đúng nền tối của popup này; bấm nền của hộp thoại con (Sửa / Hủy)
    // thì chỉ hộp con đóng. Hộp con không đặt trong .card vì backdrop-filter làm lệch position: fixed.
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

// Nút thao tác của một ca. Nhân viên đã nghỉ thì không sửa / hủy được, chỉ xem lịch sử.
function NutCa({ ca, moHopThoai }) {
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

function ThieuRaCa({ lanTai, moHopThoai, thongBao }) {
  const [ds, setDs] = useState([]);
  const [loi, setLoi] = useState(null);

  useEffect(() => {
    goiApi("/api/sua-cong/thieu-ra-ca")
      .then(setDs)
      .catch((err) => setLoi(err.message));
  }, [lanTai]);

  // Lọc theo tháng của giờ vào; "" = tất cả tháng. Danh sách tháng lấy từ chính các ca đang thiếu.
  const [thang, setThang] = useState("");
  const cacThang = [...new Set(ds.map((ca) => ca.gio_vao.slice(0, 7)))].sort();
  // Tháng đang chọn hết ca thiếu (đã sửa xong) thì quay về "Tất cả tháng"
  const thangLoc = cacThang.includes(thang) ? thang : "";
  const hien = thangLoc
    ? ds.filter((ca) => ca.gio_vao.startsWith(thangLoc))
    : ds;

  return (
    <section className="phan-sua-cong">
      <div className="card-dau">
        <div>
          <h2>Ca thiếu check in-out {ds.length > 0 && `(${ds.length})`}</h2>
          <p className="chu-phu">
            Ca chưa bấm Ra ca chưa được tính lương. Nhập giờ ra cho đúng, hoặc
            hủy nếu chấm nhầm.
          </p>
        </div>
        <button
          className="nut nut-chinh"
          onClick={() => moHopThoai({ kieu: "them", ca: null })}
        >
          + Thêm ca tay
        </button>
      </div>
      <label className="o-nhap" style={{ maxWidth: 220 }}>
        Tháng
        <select value={thangLoc} onChange={(e) => setThang(e.target.value)}>
          <option value="">Tất cả tháng</option>
          {cacThang.map((t) => (
            <option key={t} value={t}>
              {hienThang(t)} (
              {ds.filter((ca) => ca.gio_vao.startsWith(t)).length})
            </option>
          ))}
        </select>
      </label>
      {thongBao && <p className="thong-bao-ok">{thongBao}</p>}
      {loi && <p className="thong-bao-loi">{loi}</p>}
      {hien.length === 0 ? (
        <p className="chu-phu">Không có ca nào thiếu check in-out.</p>
      ) : (
        <div className="bang-cuon">
          <table className="bang">
            <thead>
              <tr>
                <th>Nhân viên</th>
                <th>Giờ vào</th>
                <th>Ca theo lịch</th>
                <th className="so">Thao tác</th>
              </tr>
            </thead>
            <tbody>
              {hien.map((ca) => (
                <tr key={ca.id}>
                  <td>
                    <strong>{ca.ho_ten}</strong>
                    <div className="chu-phu">
                      {VI_TRI[ca.vi_tri]}
                      {ca.trang_thai_nv !== "dang_lam" && " · đã nghỉ"}
                    </div>
                  </td>
                  <td>
                    {hienGio(ca.gio_vao)}
                    {ca.dang_trong_ca && (
                      <div>
                        <span className="trang-thai-don cho_duyet">
                          Đang trong ca
                        </span>
                      </div>
                    )}
                  </td>
                  <td>
                    {ca.ca_lich || <span className="chu-phu">Ngoài lịch</span>}
                  </td>
                  <td className="so">
                    <NutCa ca={ca} moHopThoai={moHopThoai} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

const NGUON = { pin: "PIN", sua_tay: "Thêm tay" };

// Mọi ca có giờ vào trong tháng đang chọn, kể cả ca đã hủy (gạch mờ).
function LichSuCa({ thangDau, lanTai, moHopThoai }) {
  const [thang, setThang] = useState(thangDau);
  const [ngay, setNgay] = useState(""); // "YYYY-MM-DD"; "" = tất cả ngày trong tháng
  const [ds, setDs] = useState([]);
  const [loi, setLoi] = useState(null);

  useEffect(() => {
    setLoi(null);
    goiApi(`/api/sua-cong/thang?thang=${thang}`)
      .then(setDs)
      .catch((err) => setLoi(err.message));
  }, [thang, lanTai]);

  // Ô ngày chỉ cho chọn trong tháng đang xem; đổi tháng thì về "Tất cả"
  const [nam, t] = thang.split("-").map(Number);
  const ngayCuoi = `${thang}-${String(new Date(nam, t, 0).getDate()).padStart(2, "0")}`;
  function doiThang(moi) {
    setThang(moi);
    setNgay("");
  }
  const hien = ngay ? ds.filter((ca) => ca.gio_vao.startsWith(ngay)) : ds;

  return (
    <section className="phan-sua-cong">
      <div className="card-dau">
        <h2>
          Lịch sử ca{" "}
          {ngay
            ? `ngày ${ngay.slice(8)}/${hienThang(thang)}`
            : `tháng ${hienThang(thang)}`}
        </h2>
      </div>
      {/* Một hàng lọc: tháng + ngày + Tất cả, cùng chiều cao; điện thoại tự xuống dòng */}
      <div className="hang-loc">
        <NutChonThang thang={thang} doiThang={doiThang} />
        <label className="o-ngay">
          Ngày
          <input
            type="date"
            value={ngay}
            min={`${thang}-01`}
            max={ngayCuoi}
            onChange={(e) => setNgay(e.target.value)}
          />
        </label>
        <button
          className={ngay ? "nut" : "nut nut-chinh"}
          onClick={() => setNgay("")}
        >
          Tất cả ({ds.length})
        </button>
      </div>
      {loi && <p className="thong-bao-loi">{loi}</p>}
      {hien.length === 0 ? (
        <p className="chu-phu">
          {ngay ? "Ngày này chưa có ca nào." : "Tháng này chưa có ca nào."}
        </p>
      ) : (
        <div className="bang-cuon">
          <table className="bang">
            <thead>
              <tr>
                <th>Nhân viên</th>
                <th>Giờ vào</th>
                <th>Giờ ra</th>
                <th>Nguồn</th>
                <th className="so">Số giờ</th>
                <th className="so">Thao tác</th>
              </tr>
            </thead>
            <tbody>
              {hien.map((ca) => (
                <tr
                  key={ca.id}
                  className={ca.trang_thai === "da_huy" ? "dong-da-huy" : ""}
                >
                  <td>
                    <strong>{ca.ho_ten}</strong>
                    <div className="chu-phu">
                      {ca.ca_lich || "Ngoài lịch"}
                      {ca.trang_thai === "da_huy" && " · đã hủy"}
                    </div>
                  </td>
                  <td>{hienGio(ca.gio_vao)}</td>
                  <td>
                    {ca.gio_ra ? (
                      hienGio(ca.gio_ra)
                    ) : ca.dang_trong_ca ? (
                      "Đang trong ca"
                    ) : (
                      <span className="thong-bao-loi-chu">Thiếu Ra ca</span>
                    )}
                  </td>
                  <td>{NGUON[ca.nguon] || ca.nguon}</td>
                  <td className="so">{ca.so_gio ?? "—"}</td>
                  <td className="so">
                    <NutCa ca={ca} moHopThoai={moHopThoai} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </section>
  );
}

// Hộp thoại Sửa giờ / Thêm ca tay / Hủy ca. Lý do luôn bắt buộc.
function HopThoaiSuaCa({ kieu, ca, onDong, onXong }) {
  const [dangLam, setDangLam] = useState([]);
  const [nhanVienId, setNhanVienId] = useState("");
  // Ô datetime-local nhận dạng "YYYY-MM-DDTHH:MM"
  const [gioVao, setGioVao] = useState(ca?.gio_vao?.slice(0, 16) || "");
  const [gioRa, setGioRa] = useState(ca?.gio_ra?.slice(0, 16) || "");
  const [lyDo, setLyDo] = useState("");
  const [loi, setLoi] = useState(null);
  const [dangGui, setDangGui] = useState(false);

  useEffect(() => {
    if (kieu !== "them") return;
    goiApi("/api/nhan-vien")
      .then((ds) => setDangLam(ds.filter((nv) => nv.trang_thai === "dang_lam")))
      .catch((err) => setLoi(err.message));
  }, [kieu]);

  async function gui(e) {
    e.preventDefault();
    setLoi(null);
    setDangGui(true);
    try {
      if (kieu === "huy") {
        await goiApi(`/api/sua-cong/${ca.id}/huy`, {
          method: "POST",
          body: JSON.stringify({ ly_do: lyDo }),
        });
      } else if (kieu === "sua") {
        await goiApi(`/api/sua-cong/${ca.id}`, {
          method: "PUT",
          body: JSON.stringify({
            gio_vao: gioVao,
            gio_ra: gioRa || null,
            ly_do: lyDo,
          }),
        });
      } else {
        await goiApi("/api/sua-cong", {
          method: "POST",
          body: JSON.stringify({
            nhan_vien_id: Number(nhanVienId),
            gio_vao: gioVao,
            gio_ra: gioRa,
            ly_do: lyDo,
          }),
        });
      }
      const ten =
        ca?.ho_ten ||
        dangLam.find((nv) => nv.id === Number(nhanVienId))?.ho_ten;
      onXong(
        kieu === "huy"
          ? `Đã hủy ca của ${ten}.`
          : `Đã lưu ca của ${ten}: ${hienGio(gioVao)} → ${hienGio(gioRa)}.`,
      );
    } catch (err) {
      setLoi(err.message);
    } finally {
      setDangGui(false);
    }
  }

  const tieuDe = {
    sua: `Sửa công · ${ca?.ho_ten}`,
    them: "Thêm ca tay",
    huy: `Hủy ca · ${ca?.ho_ten}`,
  }[kieu];

  return (
    <div className="nen-modal" onClick={onDong}>
      <form
        className="card modal"
        style={{ maxWidth: 440 }}
        onClick={(e) => e.stopPropagation()}
        onSubmit={gui}
      >
        <h3>{tieuDe}</h3>
        {kieu === "huy" ? (
          <p className="chu-phu">
            Ca {hienGio(ca.gio_vao)} → {hienGio(ca.gio_ra)} sẽ bị hủy, không
            tính lương. Ca đã hủy không khôi phục được.
          </p>
        ) : (
          <>
            {kieu === "them" && (
              <label className="o-nhap">
                Nhân viên
                <select
                  required
                  value={nhanVienId}
                  onChange={(e) => setNhanVienId(e.target.value)}
                >
                  <option value="">— Chọn nhân viên đang làm —</option>
                  {dangLam.map((nv) => (
                    <option key={nv.id} value={nv.id}>
                      {nv.ho_ten} ({VI_TRI[nv.vi_tri]})
                    </option>
                  ))}
                </select>
              </label>
            )}
            <label className="o-nhap">
              Giờ vào
              <input
                type="datetime-local"
                required
                value={gioVao}
                onChange={(e) => setGioVao(e.target.value)}
              />
            </label>
            <label className="o-nhap">
              Giờ ra {kieu === "sua" && "(để trống nếu chưa ra ca)"}
              <input
                type="datetime-local"
                required={kieu === "them"}
                value={gioRa}
                onChange={(e) => setGioRa(e.target.value)}
              />
            </label>
          </>
        )}
        <label className="o-nhap">
          Lý do (bắt buộc)
          <input
            required
            maxLength={200}
            value={lyDo}
            onChange={(e) => setLyDo(e.target.value)}
            placeholder="vd: Quên bấm Ra ca, đã hỏi lại nhân viên"
          />
        </label>
        {loi && <p className="thong-bao-loi">{loi}</p>}
        <div className="hang-nut">
          <button type="button" className="nut" onClick={onDong}>
            Đóng
          </button>
          <button
            type="submit"
            className={kieu === "huy" ? "nut nut-xoa" : "nut nut-chinh"}
            disabled={dangGui}
          >
            {kieu === "huy" ? "Hủy ca" : "Lưu"}
          </button>
        </div>
      </form>
    </div>
  );
}

// Lịch sử sửa của một ca, mới nhất ở trên
function HopThoaiLichSu({ ca, onDong }) {
  const [ds, setDs] = useState([]);
  const [loi, setLoi] = useState(null);

  useEffect(() => {
    goiApi(`/api/sua-cong/${ca.id}/lich-su`)
      .then(setDs)
      .catch((err) => setLoi(err.message));
  }, [ca.id]);

  return (
    <div className="nen-modal" onClick={onDong}>
      <div
        className="card modal"
        style={{ maxWidth: 640 }}
        onClick={(e) => e.stopPropagation()}
      >
        <h3>Lịch sử sửa · {ca.ho_ten}</h3>
        {loi && <p className="thong-bao-loi">{loi}</p>}
        <div className="bang-cuon">
          <table className="bang">
            <thead>
              <tr>
                <th>Lúc sửa</th>
                <th>Giờ cũ → Giờ mới</th>
                <th>Người sửa</th>
                <th>Lý do</th>
              </tr>
            </thead>
            <tbody>
              {ds.map((ls) => (
                <tr key={ls.id}>
                  <td>{hienGio(ls.thoi_diem)}</td>
                  <td>
                    <div className="chu-phu">{ls.gia_tri_cu}</div>
                    <div>→ {ls.gia_tri_moi}</div>
                  </td>
                  <td>{ls.nguoi_sua}</td>
                  <td>{ls.ly_do}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="hang-nut">
          <button className="nut" onClick={onDong}>
            Đóng
          </button>
        </div>
      </div>
    </div>
  );
}
