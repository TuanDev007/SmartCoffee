import { useState } from "react";
import { dungNutQuay, goiQuay } from "./tienIch.js";
import "./DoiCa.css";

export const TRANG_THAI_DOI_CA = {
  cho_tra_loi: "Chờ trả lời",
  dong_y: "Đã đổi",
  tu_choi: "Từ chối",
  da_huy: "Đã hủy",
  het_hieu_luc: "Hết hiệu lực",
};

// Đổi ca: đề nghị đã gửi / nhận được, và form gửi đề nghị mới
export default function DoiCa({ thongTin, pin, onDoi, onLoiMay }) {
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
