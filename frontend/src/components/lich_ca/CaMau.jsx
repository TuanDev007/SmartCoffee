import { useEffect, useState } from "react";
import { goiApi } from "../../api.js";
import Card from "../chung/Card.jsx";

export const CA_RONG = {
  ten: "",
  gio_bat_dau: "",
  gio_ket_thuc: "",
  can_pha_che: 1,
  can_phuc_vu: 1,
  can_thu_ngan: 1,
};

export default function CaMau() {
  const [danhSach, setDanhSach] = useState([]);
  const [loi, setLoi] = useState(null);
  const [form, setForm] = useState(null); // null = đóng hộp thoại
  const [dangSuaId, setDangSuaId] = useState(null);

  async function tai() {
    try {
      setDanhSach(await goiApi("/api/ca-mau"));
    } catch (err) {
      setLoi(err.message);
    }
  }

  useEffect(() => {
    tai();
  }, []);

  function moForm(ca) {
    setLoi(null);
    setDangSuaId(ca ? ca.id : null);
    setForm(ca ? { ...ca } : CA_RONG);
  }

  async function luu(e) {
    e.preventDefault();
    setLoi(null);
    const body = JSON.stringify({
      ...form,
      can_pha_che: Number(form.can_pha_che),
      can_phuc_vu: Number(form.can_phuc_vu),
      can_thu_ngan: Number(form.can_thu_ngan),
    });
    try {
      if (dangSuaId === null) {
        await goiApi("/api/ca-mau", { method: "POST", body });
      } else {
        await goiApi(`/api/ca-mau/${dangSuaId}`, { method: "PUT", body });
      }
      setForm(null);
      await tai();
    } catch (err) {
      setLoi(err.message);
    }
  }

  async function xoa(ca) {
    if (!window.confirm(`Xóa ca mẫu "${ca.ten}"?`)) return;
    setLoi(null);
    try {
      await goiApi(`/api/ca-mau/${ca.id}`, { method: "DELETE" });
      await tai();
    } catch (err) {
      setLoi(err.message);
    }
  }

  const oSo = (truong, nhan) => (
    <label className="o-nhap">
      {nhan}
      <input
        type="number"
        min="0"
        required
        value={form[truong]}
        onChange={(e) => setForm({ ...form, [truong]: e.target.value })}
      />
    </label>
  );

  return (
    <>
      <Card
        tieuDe="Ca mẫu"
        phu="Các ca dùng để xếp lịch, kèm số người cần cho từng vị trí."
        nut={
          <button className="nut nut-chinh" onClick={() => moForm(null)}>
            + Thêm ca
          </button>
        }
        style={{ maxWidth: 640 }}
      >
        {loi && form === null && <p className="thong-bao-loi">{loi}</p>}
        <div className="bang-cuon">
          <table className="bang">
            <thead>
              <tr>
                <th>Tên ca</th>
                <th>Giờ</th>
                <th className="so">Pha chế</th>
                <th className="so">Phục vụ</th>
                <th className="so">Thu ngân</th>
                <th className="so">Thao tác</th>
              </tr>
            </thead>
            <tbody>
              {danhSach.map((ca) => (
                <tr key={ca.id}>
                  <td>
                    <strong>{ca.ten}</strong>
                  </td>
                  <td>
                    {ca.gio_bat_dau} – {ca.gio_ket_thuc}
                    {ca.gio_ket_thuc <= ca.gio_bat_dau && " (hôm sau)"}
                  </td>
                  <td className="so">{ca.can_pha_che}</td>
                  <td className="so">{ca.can_phuc_vu}</td>
                  <td className="so">{ca.can_thu_ngan}</td>
                  <td>
                    <div className="thao-tac">
                      <button
                        className="nut nut-nho"
                        onClick={() => moForm(ca)}
                      >
                        Sửa
                      </button>
                      <button
                        className="nut nut-nho nut-xoa"
                        onClick={() => xoa(ca)}
                      >
                        Xóa
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      {/* Hộp thoại nằm ngoài .card để phủ cả màn hình */}
      {form && (
        <div className="nen-modal">
          <form className="card modal" onSubmit={luu}>
            <h3>{dangSuaId === null ? "Thêm ca mẫu" : "Sửa ca mẫu"}</h3>
            <label className="o-nhap">
              Tên ca
              <input
                required
                value={form.ten}
                onChange={(e) => setForm({ ...form, ten: e.target.value })}
              />
            </label>
            <div className="hang-o">
              <label className="o-nhap">
                Bắt đầu
                <input
                  type="time"
                  required
                  value={form.gio_bat_dau}
                  onChange={(e) =>
                    setForm({ ...form, gio_bat_dau: e.target.value })
                  }
                />
              </label>
              <label className="o-nhap">
                Kết thúc
                <input
                  type="time"
                  required
                  value={form.gio_ket_thuc}
                  onChange={(e) =>
                    setForm({ ...form, gio_ket_thuc: e.target.value })
                  }
                />
              </label>
            </div>
            <div className="hang-o">
              {oSo("can_pha_che", "Cần pha chế")}
              {oSo("can_phuc_vu", "Cần phục vụ")}
              {oSo("can_thu_ngan", "Cần thu ngân")}
            </div>
            {loi && <p className="thong-bao-loi">{loi}</p>}
            <div className="hang-nut">
              <button
                type="button"
                className="nut"
                onClick={() => setForm(null)}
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
    </>
  );
}
