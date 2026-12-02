import { useState } from "react";
import { goiApi } from "../../api.js";
import { hienGio, hienNgay, hienPhut } from "./tienIch.js";

// Hộp thoại Sửa giờ / Nhập giờ cho ca chưa Vào / Hủy ca. Lý do luôn bắt buộc.
// kieu "nhap": ca theo lịch chưa có bản ghi chấm công -> tạo bản ghi công từ giờ thực tế nhập vào.
//   Ô giờ để trống: không tự điền giờ lịch, vì giờ lịch chưa chắc là giờ làm thật.
export default function HopThoaiSuaCa({ kieu, ca, onDong, onXong }) {
  // Ô datetime-local nhận dạng "YYYY-MM-DDTHH:MM". Nhập giờ luôn để trống (kể cả mở từ dòng đã hủy)
  const [gioVao, setGioVao] = useState(kieu === "nhap" ? "" : ca?.gio_vao?.slice(0, 16) || "");
  const [gioRa, setGioRa] = useState(kieu === "nhap" ? "" : ca?.gio_ra?.slice(0, 16) || "");
  const [lyDo, setLyDo] = useState("");
  const [loi, setLoi] = useState(null);
  const [dangGui, setDangGui] = useState(false);

  async function gui(e) {
    e.preventDefault();
    setLoi(null);
    setDangGui(true);
    try {
      if (kieu === "xac_nhan_ra") {
        await goiApi(`/api/sua-cong/${ca.id}/xac-nhan-ra`, {
          method: "POST",
          body: JSON.stringify({ ly_do: lyDo }),
        });
      } else if (kieu === "huy") {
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
        await goiApi(`/api/sua-cong/lich/${ca.lich_ca_id}`, {
          method: "POST",
          body: JSON.stringify({ gio_vao: gioVao, gio_ra: gioRa, ly_do: lyDo }),
        });
      }
      const ten = ca.ho_ten;
      onXong(
        kieu === "huy"
          ? `Đã hủy ca của ${ten}.`
          : kieu === "xac_nhan_ra"
            ? `Đã xác nhận giờ Ra ${hienGio(ca.gio_ra)} của ${ten}.`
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
    nhap: `Nhập giờ · ${ca?.ho_ten}`,
    huy: `Hủy ca · ${ca?.ho_ten}`,
    xac_nhan_ra: `Xác nhận giờ Ra · ${ca?.ho_ten}`,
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
        {kieu === "xac_nhan_ra" ? (
          <p className="chu-phu">
            Ca {hienGio(ca.gio_vao)} → {hienGio(ca.gio_ra)}, khớp lịch{" "}
            {ca.ca_lich}. Còn {hienPhut(ca.phut_vuot_lich)} Ra trễ chưa được
            tính lương (đã trừ số phút được tự tính). Hỏi lại nhân viên rồi mới xác nhận:
            nếu giờ Ra trước giờ bắt đầu ca sau, phần sau ca được tính là làm
            thêm; nếu giờ Ra qua giờ bắt đầu ca sau, nhận thêm ca đó nhưng chỉ
            tính giờ trong ca, khoảng nghỉ giữa hai ca không tính. Giờ Ra sai
            thì đóng lại và dùng nút Sửa.
          </p>
        ) : kieu === "huy" ? (
          <p className="chu-phu">
            Ca {hienGio(ca.gio_vao)} → {hienGio(ca.gio_ra)} sẽ bị hủy, không
            tính lương. Ca đã hủy không khôi phục được.
          </p>
        ) : (
          <>
            {kieu === "nhap" && (
              <p className="chu-phu">
                Ca theo lịch: {hienNgay(ca.ngay)} · {ca.ca_lich}. Chưa có giờ
                Vào. Nhập giờ vào, giờ ra thực tế (hỏi lại nhân viên), không
                lấy giờ lịch nếu không chắc.
              </p>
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
                required={kieu === "nhap"}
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
            placeholder={
              kieu === "xac_nhan_ra"
                ? "vd: Đã hỏi lại, nhân viên ở lại dọn quầy"
                : "vd: Quên bấm Ra ca, đã hỏi lại nhân viên"
            }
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
            {kieu === "huy" ? "Hủy ca" : kieu === "xac_nhan_ra" ? "Xác nhận" : "Lưu"}
          </button>
        </div>
      </form>
    </div>
  );
}
