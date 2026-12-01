import { useEffect, useState } from "react";
import { goiApi } from "../../api.js";
import { VI_TRI } from "../../viTri.js";
import TagHoSo from "./TagHoSo.jsx";
import "./HoSoNhanVien.css";

export const LOAI_FILE = {
  cccd: "CCCD công chứng",
  hop_dong: "Hợp đồng lao động",
  khac: "Khác",
};

export const THU = ["CN", "T2", "T3", "T4", "T5", "T6", "T7"];

export const ngayNgan = (ngay) => {
  const [y, m, d] = ngay.split("-");
  return `${THU[new Date(ngay).getDay()]} ${d}/${m}`;
};

export const ngayVN = (ngay) => ngay.slice(0, 10).split("-").reverse().join("/");

// Popup hồ sơ nhân sự: tự tải chi tiết theo id, tải lại sau khi thêm/xóa file
export default function HoSoNhanVien({ id, onDong, onSua }) {
  const [nv, setNv] = useState(null);
  const [loi, setLoi] = useState(null);
  const [loaiFile, setLoaiFile] = useState("cccd");
  const [dangTai, setDangTai] = useState(false);

  async function taiHoSo() {
    try {
      setNv(await goiApi(`/api/nhan-vien/${id}`));
    } catch (err) {
      setLoi(err.message);
    }
  }

  useEffect(() => {
    taiHoSo();
  }, [id]);

  async function taiFileLen(e) {
    const file = e.target.files[0];
    e.target.value = ""; // cho phép chọn lại cùng file
    if (!file) return;
    if (file.size > 10 * 1024 * 1024) {
      setLoi("File quá 10MB");
      return;
    }
    const duLieu = new FormData();
    duLieu.append("loai", loaiFile);
    duLieu.append("file", file);
    setDangTai(true);
    setLoi(null);
    try {
      // Không đặt Content-Type: trình duyệt tự đặt multipart/form-data kèm boundary
      const res = await fetch(`/api/nhan-vien/${id}/ho-so-file`, {
        method: "POST",
        credentials: "include",
        body: duLieu,
      });
      if (!res.ok) {
        const data = await res.json().catch(() => null);
        throw new Error(data?.detail || `Lỗi ${res.status}`);
      }
      await taiHoSo();
    } catch (err) {
      setLoi(err.message);
    } finally {
      setDangTai(false);
    }
  }

  async function xoaFile(f) {
    if (!window.confirm(`Xóa file "${f.ten_goc}"? Không thể hoàn tác.`)) return;
    try {
      await goiApi(`/api/ho-so-file/${f.id}`, { method: "DELETE" });
      await taiHoSo();
    } catch (err) {
      setLoi(err.message);
    }
  }

  return (
    <div className="nen-modal" onClick={onDong}>
      <div
        className="card modal modal-rong"
        onClick={(e) => e.stopPropagation()}
      >
        {!nv ? (
          <p>{loi || "Đang tải..."}</p>
        ) : (
          <>
            <div className="card-dau">
              <div>
                <h3>Hồ sơ: {nv.ho_ten}</h3>
                <p className="chu-phu">
                  {VI_TRI[nv.vi_tri]} · vào làm {ngayVN(nv.ngay_vao)} ·{" "}
                  {nv.trang_thai === "dang_lam" ? "Đang làm" : "Nghỉ"}
                </p>
              </div>
              <TagHoSo truongThieu={nv.truong_thieu} />
            </div>

            {nv.truong_thieu.length > 0 && (
              <p className="thong-bao-loi">
                Còn thiếu: {nv.truong_thieu.join(", ")}
              </p>
            )}

            <h4>Thông tin cá nhân</h4>
            <dl className="bang-thong-tin">
              <dt>SĐT</dt>
              <dd>{nv.sdt || "—"}</dd>
              <dt>Số CCCD</dt>
              <dd>{nv.so_cccd || "—"}</dd>
              <dt>Địa chỉ</dt>
              <dd>{nv.dia_chi || "—"}</dd>
              <dt>Ngân hàng</dt>
              <dd>{nv.ngan_hang || "—"}</dd>
              <dt>Số tài khoản</dt>
              <dd>{nv.so_tai_khoan || "—"}</dd>
            </dl>

            <h4>Lịch sử đơn giá</h4>
            <ul className="danh-sach-gon">
              {nv.lich_su_don_gia.map((g, i) => (
                <li key={i}>
                  {g.gia_gio.toLocaleString("vi-VN")}đ/giờ · từ{" "}
                  {ngayVN(g.ap_dung_tu)}
                  {i === 0 && " (đang áp dụng)"}
                </li>
              ))}
            </ul>

            <h4>Lịch ca tuần này</h4>
            {nv.lich_tuan_nay.length === 0 ? (
              <p className="chu-phu">Chưa được xếp ca nào.</p>
            ) : (
              <ul className="danh-sach-gon">
                {nv.lich_tuan_nay.map((c, i) => (
                  <li key={i}>
                    {ngayNgan(c.ngay)} · {c.ten} {c.gio_bat_dau}–
                    {c.gio_ket_thuc}
                    {c.gio_ket_thuc <= c.gio_bat_dau && " (hôm sau)"}
                  </li>
                ))}
              </ul>
            )}

            <h4>File hồ sơ</h4>
            {nv.cac_file.length === 0 ? (
              <p className="chu-phu">Chưa có file nào.</p>
            ) : (
              <ul className="danh-sach-gon">
                {nv.cac_file.map((f) => (
                  <li key={f.id} className="dong-file">
                    <span>
                      <strong>{LOAI_FILE[f.loai]}</strong> ·{" "}
                      <a
                        href={`/api/ho-so-file/${f.id}`}
                        target="_blank"
                        rel="noreferrer"
                      >
                        {f.ten_goc}
                      </a>{" "}
                      <span className="chu-phu">
                        ({ngayVN(f.ngay_tai_len)})
                      </span>
                    </span>
                    <button
                      className="nut-bo"
                      title="Xóa file"
                      onClick={() => xoaFile(f)}
                    >
                      ×
                    </button>
                  </li>
                ))}
              </ul>
            )}
            <div className="hang-tai-file">
              <select
                value={loaiFile}
                onChange={(e) => setLoaiFile(e.target.value)}
              >
                {Object.entries(LOAI_FILE).map(([ma, ten]) => (
                  <option key={ma} value={ma}>
                    {ten}
                  </option>
                ))}
              </select>
              <label className="nut nut-nho">
                {dangTai ? "Đang tải lên..." : "+ Tải file lên"}
                <input
                  type="file"
                  accept=".jpg,.jpeg,.png,.pdf"
                  hidden
                  disabled={dangTai}
                  onChange={taiFileLen}
                />
              </label>
              <span className="chu-phu">JPG, PNG, PDF · tối đa 10MB</span>
            </div>

            {loi && <p className="thong-bao-loi">{loi}</p>}

            <div className="hang-nut">
              <button type="button" className="nut" onClick={onDong}>
                Đóng
              </button>
              <button
                type="button"
                className="nut nut-chinh"
                onClick={() => onSua(nv)}
              >
                Sửa
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}
