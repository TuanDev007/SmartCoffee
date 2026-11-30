import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { goiApi } from "../api.js";
import { VI_TRI } from "../viTri.js";
import { NutChonThang, hienThang, thangHienTai } from "../ChonThang.jsx";

const RONG = { ho_ten: "", sdt: "", vi_tri: "", gia_gio: "" };

export default function NhanVien() {
  const [danhSach, setDanhSach] = useState([]);
  const [loi, setLoi] = useState(null);
  const [dangMoModal, setDangMoModal] = useState(false);
  const [dangSuaId, setDangSuaId] = useState(null); // null = đang thêm mới
  const [form, setForm] = useState(RONG);
  // PIN vừa sinh, chỉ hiện một lần: { ten, pin } hoặc null
  const [pinMoi, setPinMoi] = useState(null);
  // Tháng dùng cho cột giờ công, mặc định tháng hiện tại
  const [thang, setThang] = useState(thangHienTai);
  const navigate = useNavigate();

  async function taiDanhSach() {
    try {
      const data = await goiApi(`/api/nhan-vien?thang=${thang}`);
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
  }, [thang]);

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
          }),
        });
        // Đơn giá sửa riêng, chỉ gửi nếu có thay đổi
        if (form.gia_gio) {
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
        }),
      });
      await taiDanhSach();
    } catch (err) {
      setLoi(err.message);
    }
  }

  async function xoaNhanVien(nv) {
    if (!window.confirm(`Xóa hẳn ${nv.ho_ten}? Không thể hoàn tác.`)) return;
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

  // Modal phải nằm NGOÀI .card: backdrop-filter của card làm position:fixed bị kẹt trong card
  return (
    <>
      <div className="card">
        <div className="card-dau">
          <div>
            <h2>Danh sách nhân viên</h2>
            <p className="chu-phu">
              {danhSach.length} nhân viên · {soDangLam} đang làm
            </p>
          </div>
          <div className="thao-tac">
            <NutChonThang thang={thang} doiThang={setThang} />
            <button className="nut nut-chinh" onClick={moModalThem}>
              + Thêm nhân viên
            </button>
          </div>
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
                <th className="so">Giờ công {hienThang(thang)}</th>
                <th>Trạng thái</th>
                <th className="so">Thao tác</th>
              </tr>
            </thead>
            <tbody>
              {danhSach.map((nv) => (
                <tr key={nv.id}>
                  <td>
                    <strong>{nv.ho_ten}</strong>
                  </td>
                  <td>{VI_TRI[nv.vi_tri]}</td>
                  <td>{nv.sdt}</td>
                  <td className="so">{nv.gia_gio?.toLocaleString("vi-VN")}đ</td>
                  <td className="so">
                    {/* Thiếu số liệu thì hiện "—" thay vì làm trắng cả trang */}
                    {nv.gio_cong_thang != null
                      ? `${nv.gio_cong_thang.toLocaleString("vi-VN")} giờ`
                      : "—"}
                    <GhiChuThieuCa
                      thieuRa={nv.thieu_ra_ca}
                      thieuVao={nv.thieu_vao_ca}
                    />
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
                        onClick={() => moModalSua(nv)}
                      >
                        Sửa
                      </button>
                      {nv.trang_thai === "dang_lam" && (
                        <button
                          className="nut nut-nho"
                          onClick={() => choNghiViec(nv)}
                        >
                          Cho nghỉ
                        </button>
                      )}
                      {nv.co_the_xoa && (
                        <button
                          className="nut nut-nho nut-xoa"
                          onClick={() => xoaNhanVien(nv)}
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

// Ghi chú nhỏ màu đỏ khi có ca thiếu Ra ca / thiếu Vào ca (không cộng vào giờ công)
export function GhiChuThieuCa({ thieuRa, thieuVao }) {
  const phan = [];
  if (thieuRa > 0) phan.push(`${thieuRa} thiếu Ra ca`);
  if (thieuVao > 0) phan.push(`${thieuVao} thiếu Vào ca`);
  if (phan.length === 0) return null;
  return <div className="ghi-chu-thieu">{phan.join(" · ")}</div>;
}
