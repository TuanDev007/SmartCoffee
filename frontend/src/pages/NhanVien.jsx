import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { goiApi } from "../api.js";

const RONG = { ho_ten: "", sdt: "", vi_tri: "", gia_gio: "", pin: "" };

export default function NhanVien() {
  const [danhSach, setDanhSach] = useState([]);
  const [loi, setLoi] = useState(null);
  const [dangMoModal, setDangMoModal] = useState(false);
  const [dangSuaId, setDangSuaId] = useState(null); // null = đang thêm mới
  const [form, setForm] = useState(RONG);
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
      pin: "",
      trang_thai: nv.trang_thai,
    });
    setDangMoModal(true);
  }

  async function luuForm(e) {
    e.preventDefault();
    setLoi(null);
    try {
      if (dangSuaId === null) {
        await goiApi("/api/nhan-vien", {
          method: "POST",
          body: JSON.stringify({
            ho_ten: form.ho_ten,
            sdt: form.sdt,
            vi_tri: form.vi_tri,
            gia_gio: Number(form.gia_gio),
            pin: form.pin,
          }),
        });
      } else {
        await goiApi(`/api/nhan-vien/${dangSuaId}`, {
          method: "PUT",
          body: JSON.stringify({
            ho_ten: form.ho_ten,
            sdt: form.sdt,
            vi_tri: form.vi_tri,
            trang_thai: form.trang_thai,
            pin: form.pin || null,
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

  return (
    <div>
      <h2>Danh sách nhân viên</h2>
      {loi && <p style={{ color: "red" }}>Lỗi: {loi}</p>}
      <button onClick={moModalThem} style={{ marginBottom: 12 }}>
        + Thêm nhân viên
      </button>
      <table border="1" cellPadding={8} style={{ borderCollapse: "collapse" }}>
        <thead>
          <tr>
            <th>Họ tên</th>
            <th>Vị trí</th>
            <th>SĐT</th>
            <th>Đơn giá/giờ</th>
            <th>Trạng thái</th>
            <th>Thao tác</th>
          </tr>
        </thead>
        <tbody>
          {danhSach.map((nv) => (
            <tr key={nv.id}>
              <td>{nv.ho_ten}</td>
              <td>{nv.vi_tri}</td>
              <td>{nv.sdt}</td>
              <td>{nv.gia_gio?.toLocaleString("vi-VN")}đ</td>
              <td>{nv.trang_thai === "dang_lam" ? "Đang làm" : "Nghỉ"}</td>
              <td>
                <button onClick={() => moModalSua(nv)}>Sửa</button>{" "}
                {nv.trang_thai === "dang_lam" && (
                  <button onClick={() => choNghiViec(nv)}>Cho nghỉ</button>
                )}{" "}
                {nv.co_the_xoa && <button onClick={() => xoaNhanVien(nv)}>Xóa</button>}
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      {dangMoModal && (
        <div
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(0,0,0,0.4)",
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
          }}
        >
          <form
            onSubmit={luuForm}
            style={{ background: "white", padding: 24, borderRadius: 8, minWidth: 300 }}
          >
            <h3>{dangSuaId === null ? "Thêm nhân viên" : "Sửa nhân viên"}</h3>
            <div style={{ marginBottom: 8 }}>
              <label>Họ tên</label>
              <br />
              <input
                required
                value={form.ho_ten}
                onChange={(e) => setForm({ ...form, ho_ten: e.target.value })}
              />
            </div>
            <div style={{ marginBottom: 8 }}>
              <label>SĐT</label>
              <br />
              <input
                value={form.sdt}
                onChange={(e) => setForm({ ...form, sdt: e.target.value })}
              />
            </div>
            <div style={{ marginBottom: 8 }}>
              <label>Vị trí</label>
              <br />
              <input
                required
                value={form.vi_tri}
                onChange={(e) => setForm({ ...form, vi_tri: e.target.value })}
              />
            </div>
            <div style={{ marginBottom: 8 }}>
              <label>Đơn giá/giờ (VNĐ)</label>
              <br />
              <input
                required
                type="number"
                value={form.gia_gio}
                onChange={(e) => setForm({ ...form, gia_gio: e.target.value })}
              />
            </div>
            <div style={{ marginBottom: 8 }}>
              <label>PIN (4 số){dangSuaId !== null && " — để trống nếu không đổi"}</label>
              <br />
              <input
                required={dangSuaId === null}
                value={form.pin}
                onChange={(e) => setForm({ ...form, pin: e.target.value })}
                maxLength={4}
              />
            </div>
            <button type="submit">Lưu</button>{" "}
            <button type="button" onClick={() => setDangMoModal(false)}>
              Hủy
            </button>
          </form>
        </div>
      )}
    </div>
  );
}
