import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { goiApi } from "../api.js";
import { VI_TRI } from "../viTri.js";

const RONG = {
  ho_ten: "",
  sdt: "",
  vi_tri: "",
  gia_gio: "",
  so_cccd: "",
  dia_chi: "",
  ngan_hang: "",
  so_tai_khoan: "",
};

// 4 trường hồ sơ, gửi kèm mỗi lần thêm/sửa để không bị xóa trắng
const TRUONG_HO_SO = ["so_cccd", "dia_chi", "ngan_hang", "so_tai_khoan"];
const layHoSo = (nv) =>
  Object.fromEntries(TRUONG_HO_SO.map((k) => [k, nv[k] || ""]));

export default function NhanVien() {
  const [danhSach, setDanhSach] = useState([]);
  const [loi, setLoi] = useState(null);
  const [dangMoModal, setDangMoModal] = useState(false);
  const [dangSuaId, setDangSuaId] = useState(null); // null = đang thêm mới
  const [form, setForm] = useState(RONG);
  // PIN vừa sinh, chỉ hiện một lần: { ten, pin } hoặc null
  const [pinMoi, setPinMoi] = useState(null);
  // id nhân viên đang mở popup hồ sơ, null = đóng
  const [xemHoSoId, setXemHoSoId] = useState(null);
  const navigate = useNavigate();

  async function taiDanhSach() {
    try {
      const data = await goiApi("/api/nhan-vien");
      setDanhSach(data);
    } catch (err) {
      if (err.message.includes("401") || err.message.includes("đăng nhập")) {
        navigate("/dang-nhap");
      } else {
        setLoi(err.message);
      }
    }
  }

  useEffect(() => {
    taiDanhSach();
  }, []);

  function moModalThem() {
    setDangSuaId(null);
    setForm(RONG);
    setDangMoModal(true);
  }

  function moModalSua(nv) {
    setDangSuaId(nv.id);
    setForm({
      ho_ten: nv.ho_ten,
      sdt: nv.sdt || "",
      vi_tri: nv.vi_tri,
      gia_gio: nv.gia_gio ?? "",
      trang_thai: nv.trang_thai,
      ...layHoSo(nv),
    });
    setDangMoModal(true);
  }

  async function luuForm(e) {
    e.preventDefault();
    setLoi(null);
    try {
      if (dangSuaId === null) {
        const kq = await goiApi("/api/nhan-vien", {
          method: "POST",
          body: JSON.stringify({
            ho_ten: form.ho_ten,
            sdt: form.sdt,
            vi_tri: form.vi_tri,
            gia_gio: Number(form.gia_gio),
            ...layHoSo(form),
          }),
        });
        setPinMoi({ ten: form.ho_ten, pin: kq.pin });
      } else {
        await goiApi(`/api/nhan-vien/${dangSuaId}`, {
          method: "PUT",
          body: JSON.stringify({
            ho_ten: form.ho_ten,
            sdt: form.sdt,
            vi_tri: form.vi_tri,
            trang_thai: form.trang_thai,
            ...layHoSo(form),
          }),
        });
        // Đơn giá sửa riêng, chỉ gửi khi thật sự đổi (tránh thêm dòng lịch sử giá trùng)
        const nvCu = danhSach.find((nv) => nv.id === dangSuaId);
        if (form.gia_gio && Number(form.gia_gio) !== nvCu?.gia_gio) {
          await goiApi(`/api/nhan-vien/${dangSuaId}/don-gia`, {
            method: "POST",
            body: JSON.stringify({ gia_gio: Number(form.gia_gio) }),
          });
        }
      }
      setDangMoModal(false);
      await taiDanhSach();
    } catch (err) {
      setLoi(err.message);
    }
  }

  async function choNghiViec(nv) {
    try {
      await goiApi(`/api/nhan-vien/${nv.id}`, {
        method: "PUT",
        body: JSON.stringify({
          ho_ten: nv.ho_ten,
          sdt: nv.sdt,
          vi_tri: nv.vi_tri,
          trang_thai: "nghi",
          ...layHoSo(nv),
        }),
      });
      await taiDanhSach();
    } catch (err) {
      setLoi(err.message);
    }
  }

  async function xoaNhanVien(nv) {
    if (
      !window.confirm(
        `Xóa hẳn ${nv.ho_ten}? File hồ sơ cũng bị xóa. Không thể hoàn tác.`,
      )
    )
      return;
    try {
      await goiApi(`/api/nhan-vien/${nv.id}`, { method: "DELETE" });
      await taiDanhSach();
    } catch (err) {
      setLoi(err.message);
    }
  }

  const soDangLam = danhSach.filter(
    (nv) => nv.trang_thai === "dang_lam",
  ).length;

  // Bấm nút trong dòng thì không mở popup hồ sơ
  const chiNut = (ham) => (e) => {
    e.stopPropagation();
    ham();
  };

  // Modal phải nằm NGOÀI .card: backdrop-filter của card làm position:fixed bị kẹt trong card
  return (
    <>
      <div className="card">
        <div className="card-dau">
          <div>
            <h2>Danh sách nhân viên</h2>
            <p className="chu-phu">
              {danhSach.length} nhân viên · {soDangLam} đang làm · bấm vào một
              dòng để xem hồ sơ
            </p>
          </div>
          <button className="nut nut-chinh" onClick={moModalThem}>
            + Thêm nhân viên
          </button>
        </div>

        {loi && !dangMoModal && <p className="thong-bao-loi">{loi}</p>}

        <div className="bang-cuon">
          <table className="bang">
            <thead>
              <tr>
                <th>Họ tên</th>
                <th>Vị trí</th>
                <th>SĐT</th>
                <th className="so">Đơn giá/giờ</th>
                <th>Hồ sơ</th>
                <th>Trạng thái</th>
                <th className="so">Thao tác</th>
              </tr>
            </thead>
            <tbody>
              {danhSach.map((nv) => (
                <tr
                  key={nv.id}
                  className="dong-bam"
                  onClick={() => setXemHoSoId(nv.id)}
                >
                  <td>
                    <strong>{nv.ho_ten}</strong>
                  </td>
                  <td>{VI_TRI[nv.vi_tri]}</td>
                  <td>{nv.sdt}</td>
                  <td className="so">{nv.gia_gio?.toLocaleString("vi-VN")}đ</td>
                  <td>
                    <TagHoSo truongThieu={nv.truong_thieu} />
                  </td>
                  <td>
                    {nv.trang_thai === "dang_lam" ? (
                      <span className="nhan-tt dang-lam">Đang làm</span>
                    ) : (
                      <span className="nhan-tt nghi">Nghỉ</span>
                    )}
                  </td>
                  <td>
                    <div className="thao-tac">
                      <button
                        className="nut nut-nho"
                        onClick={chiNut(() => moModalSua(nv))}
                      >
                        Sửa
                      </button>
                      {nv.trang_thai === "dang_lam" && (
                        <button
                          className="nut nut-nho"
                          onClick={chiNut(() => choNghiViec(nv))}
                        >
                          Cho nghỉ
                        </button>
                      )}
                      {nv.co_the_xoa && (
                        <button
                          className="nut nut-nho nut-xoa"
                          onClick={chiNut(() => xoaNhanVien(nv))}
                        >
                          Xóa
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {xemHoSoId !== null && (
        <HoSoNhanVien
          id={xemHoSoId}
          onDong={() => {
            setXemHoSoId(null);
            taiDanhSach(); // tình trạng hồ sơ có thể đã đổi
          }}
          onSua={(nv) => {
            setXemHoSoId(null);
            moModalSua(nv);
          }}
        />
      )}

      {dangMoModal && (
        <div className="nen-modal">
          <form className="card modal" onSubmit={luuForm}>
            <h3>{dangSuaId === null ? "Thêm nhân viên" : "Sửa nhân viên"}</h3>
            <label className="o-nhap">
              Họ tên
              <input
                required
                value={form.ho_ten}
                onChange={(e) => setForm({ ...form, ho_ten: e.target.value })}
              />
            </label>
            <label className="o-nhap">
              SĐT
              <input
                value={form.sdt}
                onChange={(e) => setForm({ ...form, sdt: e.target.value })}
              />
            </label>
            <label className="o-nhap">
              Vị trí
              <select
                required
                value={form.vi_tri}
                onChange={(e) => setForm({ ...form, vi_tri: e.target.value })}
              >
                <option value="">— Chọn vị trí —</option>
                {Object.entries(VI_TRI).map(([ma, ten]) => (
                  <option key={ma} value={ma}>
                    {ten}
                  </option>
                ))}
              </select>
            </label>
            <label className="o-nhap">
              Đơn giá/giờ (VNĐ)
              <input
                required
                type="number"
                value={form.gia_gio}
                onChange={(e) => setForm({ ...form, gia_gio: e.target.value })}
              />
            </label>
            <label className="o-nhap">
              Số CCCD (12 số)
              <input
                inputMode="numeric"
                maxLength={12}
                value={form.so_cccd}
                onChange={(e) => setForm({ ...form, so_cccd: e.target.value })}
              />
            </label>
            <label className="o-nhap">
              Địa chỉ
              <input
                value={form.dia_chi}
                onChange={(e) => setForm({ ...form, dia_chi: e.target.value })}
              />
            </label>
            <div className="hang-o">
              <label className="o-nhap">
                Ngân hàng
                <input
                  value={form.ngan_hang}
                  onChange={(e) =>
                    setForm({ ...form, ngan_hang: e.target.value })
                  }
                />
              </label>
              <label className="o-nhap">
                Số tài khoản
                <input
                  inputMode="numeric"
                  value={form.so_tai_khoan}
                  onChange={(e) =>
                    setForm({ ...form, so_tai_khoan: e.target.value })
                  }
                />
              </label>
            </div>
            {dangSuaId === null && (
              <p className="chu-phu">
                Mã PIN 4 số sẽ được hệ thống tự sinh sau khi lưu.
              </p>
            )}
            {loi && <p className="thong-bao-loi">{loi}</p>}
            <div className="hang-nut">
              <button
                type="button"
                className="nut"
                onClick={() => {
                  setDangMoModal(false);
                  setLoi(null);
                }}
              >
                Hủy
              </button>
              <button type="submit" className="nut nut-chinh">
                Lưu
              </button>
            </div>
          </form>
        </div>
      )}

      {pinMoi && (
        <HopThoaiPin
          ten={pinMoi.ten}
          pin={pinMoi.pin}
          onDong={() => setPinMoi(null)}
        />
      )}
    </>
  );
}

function TagHoSo({ truongThieu }) {
  if (!truongThieu) return null;
  return truongThieu.length === 0 ? (
    <span className="nhan-tt dang-lam">Hoàn thành</span>
  ) : (
    <span className="nhan-tt loi">Chưa hoàn thành</span>
  );
}

const LOAI_FILE = {
  cccd: "CCCD công chứng",
  hop_dong: "Hợp đồng lao động",
  khac: "Khác",
};
const THU = ["CN", "T2", "T3", "T4", "T5", "T6", "T7"];
const ngayNgan = (ngay) => {
  const [y, m, d] = ngay.split("-");
  return `${THU[new Date(ngay).getDay()]} ${d}/${m}`;
};
const ngayVN = (ngay) => ngay.slice(0, 10).split("-").reverse().join("/");

// Popup hồ sơ nhân sự: tự tải chi tiết theo id, tải lại sau khi thêm/xóa file
function HoSoNhanVien({ id, onDong, onSua }) {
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

// Hộp thoại hiện PIN vừa sinh. DB chỉ lưu hash nên đóng lại là không xem lại được.
export function HopThoaiPin({ ten, pin, onDong }) {
  return (
    <div className="nen-modal">
      <div className="card modal">
        <h3>Mã PIN của {ten}</h3>
        <p className="so-pin">{pin}</p>
        <p className="chu-phu">
          Hãy ghi lại và đưa cho nhân viên. Đóng hộp thoại này là không xem lại
          được nữa.
        </p>
        <div className="hang-nut">
          <button type="button" className="nut nut-chinh" onClick={onDong}>
            Đã ghi lại
          </button>
        </div>
      </div>
    </div>
  );
}

// Ghi chú nhỏ màu đỏ khi có ca thiếu Ra ca / thiếu Vào ca / ngoài lịch (không cộng vào giờ công)
export function GhiChuThieuCa({ thieuRa, thieuVao, ngoaiLich }) {
  const phan = [];
  if (thieuRa > 0) phan.push(`${thieuRa} thiếu Ra ca`);
  if (thieuVao > 0) phan.push(`${thieuVao} thiếu Vào ca`);
  if (ngoaiLich > 0) phan.push(`${ngoaiLich} ca ngoài lịch`);
  if (phan.length === 0) return null;
  return <div className="ghi-chu-thieu">{phan.join(" · ")}</div>;
}
