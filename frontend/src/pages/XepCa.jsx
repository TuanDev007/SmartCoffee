import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { goiApi } from "../api.js";
import BieuDoGioLam from "../components/lich_ca/BieuDoGioLam.jsx";
import DonXinOff from "../components/lich_ca/DonXinOff.jsx";
import KetQuaKiemTra from "../components/lich_ca/KetQuaKiemTra.jsx";
import { THU, ngayNgan } from "../components/lich_ca/tienIch.js";
import { VI_TRI } from "../viTri.js";
import Card from "../components/chung/Card.jsx";
import "./XepCa.css";

// Đổi Date sang "YYYY-MM-DD" theo giờ máy (không dùng toISOString vì nó đổi sang UTC)
function sangChuoi(d) {
  const so = (n) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${so(d.getMonth() + 1)}-${so(d.getDate())}`;
}

function congNgay(chuoiNgay, soNgay) {
  const d = new Date(chuoiNgay + "T00:00:00");
  d.setDate(d.getDate() + soNgay);
  return sangChuoi(d);
}

function thuHaiCuaTuan(d) {
  const lui = (d.getDay() + 6) % 7; // getDay(): CN=0, T2=1... -> số ngày lùi về thứ Hai
  const t = new Date(d);
  t.setDate(d.getDate() - lui);
  return sangChuoi(t);
}

export default function XepCa() {
  const [thuHai, setThuHai] = useState(() => thuHaiCuaTuan(new Date()));
  const [caMau, setCaMau] = useState([]);
  const [nhanVien, setNhanVien] = useState([]);
  const [lich, setLich] = useState([]);
  const [ketQua, setKetQua] = useState(null);
  const [loi, setLoi] = useState(null);
  const navigate = useNavigate();

  const cacNgay = THU.map((_, i) => congNgay(thuHai, i));
  const dangLam = nhanVien.filter((nv) => nv.trang_thai === "dang_lam");

  function xuLyLoi(err) {
    if (err.message.includes("đăng nhập")) navigate("/dang-nhap");
    else setLoi(err.message);
  }

  async function taiLich() {
    try {
      const data = await goiApi(`/api/lich-ca?tu=${thuHai}`);
      setLich(data.lich);
    } catch (err) {
      xuLyLoi(err);
    }
  }

  useEffect(() => {
    Promise.all([goiApi("/api/ca-mau"), goiApi("/api/nhan-vien")])
      .then(([ca, nv]) => {
        setCaMau(ca);
        setNhanVien(nv);
      })
      .catch(xuLyLoi);
  }, []);

  useEffect(() => {
    setKetQua(null);
    taiLich();
  }, [thuHai]);

  async function themNguoi(ngay, caMauId, nhanVienId) {
    setLoi(null);
    try {
      await goiApi("/api/lich-ca", {
        method: "POST",
        body: JSON.stringify({
          ngay,
          ca_mau_id: caMauId,
          nhan_vien_id: Number(nhanVienId),
        }),
      });
      setKetQua(null); // lịch đã đổi, kết quả kiểm tra cũ không còn đúng
      await taiLich();
    } catch (err) {
      xuLyLoi(err);
    }
  }

  async function boNguoi(muc) {
    setLoi(null);
    try {
      await goiApi(`/api/lich-ca/${muc.id}`, { method: "DELETE" });
      setKetQua(null);
      await taiLich();
    } catch (err) {
      xuLyLoi(err);
    }
  }

  async function kiemTra() {
    setLoi(null);
    try {
      setKetQua(await goiApi(`/api/lich-ca/kiem-tra?tu=${thuHai}`));
    } catch (err) {
      xuLyLoi(err);
    }
  }

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 20 }}>
      <Card
        tieuDe="Xếp ca"
        phu={<>Tuần {ngayNgan(cacNgay[0])} – {ngayNgan(cacNgay[6])}</>}
        nut={
          <div className="thao-tac">
            <button
              className="nut"
              onClick={() => setThuHai(congNgay(thuHai, -7))}
            >
              ← Tuần trước
            </button>
            <button
              className="nut"
              onClick={() => setThuHai(thuHaiCuaTuan(new Date()))}
            >
              Tuần này
            </button>
            <button
              className="nut"
              onClick={() => setThuHai(congNgay(thuHai, 7))}
            >
              Tuần sau →
            </button>
            <button className="nut nut-chinh" onClick={kiemTra}>
              Kiểm tra lịch
            </button>
          </div>
        }
      >

        {loi && <p className="thong-bao-loi">{loi}</p>}
        {caMau.length === 0 && (
          <p className="chu-phu">
            Chưa có ca mẫu. Vào Cài đặt để thêm ca mẫu trước.
          </p>
        )}

        <div className="bang-cuon">
          <table className="bang luoi-lich">
            <thead>
              <tr>
                <th>Ca</th>
                {cacNgay.map((ngay) => (
                  <th key={ngay}>{ngayNgan(ngay)}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {caMau.map((ca) => (
                <tr key={ca.id}>
                  <td>
                    <strong>{ca.ten}</strong>
                    <div className="chu-phu">
                      {ca.gio_bat_dau}–{ca.gio_ket_thuc}
                      {ca.gio_ket_thuc <= ca.gio_bat_dau && " (hôm sau)"}
                    </div>
                  </td>
                  {cacNgay.map((ngay) => {
                    const trongO = lich.filter(
                      (m) => m.ngay === ngay && m.ca_mau_id === ca.id,
                    );
                    const conLai = dangLam.filter(
                      (nv) => !trongO.some((m) => m.nhan_vien_id === nv.id),
                    );
                    return (
                      <td key={ngay}>
                        {trongO.map((m) => (
                          <span
                            key={m.id}
                            className={"the-nguoi " + m.vi_tri}
                            title={VI_TRI[m.vi_tri]}
                          >
                            {m.ho_ten}
                            <button
                              className="nut-bo"
                              onClick={() => boNguoi(m)}
                              aria-label={`Bỏ ${m.ho_ten} khỏi ca`}
                            >
                              ×
                            </button>
                          </span>
                        ))}
                        <select
                          className="chon-them"
                          value=""
                          onChange={(e) =>
                            themNguoi(ngay, ca.id, e.target.value)
                          }
                          aria-label={`Thêm người vào ca ${ca.ten} ${ngayNgan(ngay)}`}
                        >
                          <option value="">+ Thêm</option>
                          {conLai.map((nv) => (
                            <option key={nv.id} value={nv.id}>
                              {nv.ho_ten} ({VI_TRI[nv.vi_tri]})
                            </option>
                          ))}
                        </select>
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <p className="chu-phu chu-thich">
          <span className="the-nguoi pha_che">Pha chế</span>
          <span className="the-nguoi phuc_vu">Phục vụ</span>
          <span className="the-nguoi thu_ngan">Thu ngân</span>
        </p>
      </Card>

      <DonXinOff onDoiLich={taiLich} />

      {/* Kết quả nằm ngay dưới lịch để bấm Kiểm tra là thấy */}
      {ketQua && <KetQuaKiemTra kq={ketQua} />}

      <BieuDoGioLam lich={lich} />
    </div>
  );
}
