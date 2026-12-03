import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { goiApi } from "../api.js";
import HoSoNhanVien from "../components/nhan_su/HoSoNhanVien.jsx";
import HopThoaiNghiViec from "../components/nhan_su/HopThoaiNghiViec.jsx";
import HopThoaiPin from "../components/nhan_su/HopThoaiPin.jsx";
import TagHoSo from "../components/nhan_su/TagHoSo.jsx";
import { VI_TRI } from "../viTri.js";
import Card from "../components/chung/Card.jsx";
import "./NhanVien.css";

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
  // nhân viên đang mở hộp thoại "Cho nghỉ việc", null = đóng
  const [nghiViec, setNghiViec] = useState(null);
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
      ngay_lam_cuoi: nv.ngay_lam_cuoi || "",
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
            ngay_lam_cuoi: form.ngay_lam_cuoi || null,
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

  // Gọi từ hộp thoại "Cho nghỉ việc"; lỗi để hộp thoại tự hiện
  async function choNghiViec(nv, ngayLamCuoi) {
    await goiApi(`/api/nhan-vien/${nv.id}`, {
      method: "PUT",
      body: JSON.stringify({
        ho_ten: nv.ho_ten,
        sdt: nv.sdt,
        vi_tri: nv.vi_tri,
        trang_thai: "nghi",
        ngay_lam_cuoi: ngayLamCuoi,
        ...layHoSo(nv),
      }),
    });
    setNghiViec(null);
    await taiDanhSach();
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

  // Modal để NGOÀI .card: card tạo lớp xếp chồng riêng (isolation), modal đặt trong card có thể bị card phía sau che
  return (
    <>
      <Card
        tieuDe="Danh sách nhân viên"
        phu={<>{danhSach.length} nhân viên · {soDangLam} đang làm · bấm vào một dòng để xem hồ sơ</>}
        nut={
          <button className="nut nut-chinh" onClick={moModalThem}>
            + Thêm nhân viên
          </button>
        }
      >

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
                          onClick={chiNut(() => setNghiViec(nv))}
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
      </Card>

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
            {/* Người đã nghỉ: sửa / nhập ngày làm cuối (người nghỉ từ trước khi có ô này) */}
            {dangSuaId !== null && form.trang_thai === "nghi" && (
              <label className="o-nhap">
                Ngày làm cuối
                <input
                  type="date"
                  required
                  value={form.ngay_lam_cuoi}
                  onChange={(e) =>
                    setForm({ ...form, ngay_lam_cuoi: e.target.value })
                  }
                />
              </label>
            )}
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

      {nghiViec && (
        <HopThoaiNghiViec
          nv={nghiViec}
          onDong={() => setNghiViec(null)}
          onLuu={(ngay) => choNghiViec(nghiViec, ngay)}
        />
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
