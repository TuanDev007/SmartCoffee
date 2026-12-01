import { useEffect, useState } from "react";
import { goiApi } from "../../api.js";
import { VI_TRI } from "../../viTri.js";
import { hienGio } from "./tienIch.js";

// Hộp thoại Sửa giờ / Thêm ca tay / Hủy ca. Lý do luôn bắt buộc.
export default function HopThoaiSuaCa({ kieu, ca, onDong, onXong }) {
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
