import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { goiApi } from "../api.js";
import { VI_TRI } from "../viTri.js";

const THU = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"];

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

// "2026-11-30" -> "T2 30/11"
function ngayNgan(chuoiNgay) {
  const d = new Date(chuoiNgay + "T00:00:00");
  return `${THU[(d.getDay() + 6) % 7]} ${chuoiNgay.slice(8, 10)}/${chuoiNgay.slice(5, 7)}`;
}

const dinhDangTien = (so) => so.toLocaleString("vi-VN") + "đ";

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
      <div className="card">
        <div className="card-dau">
          <div>
            <h2>Xếp ca</h2>
            <p className="chu-phu">
              Tuần {ngayNgan(cacNgay[0])} – {ngayNgan(cacNgay[6])}
            </p>
          </div>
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
        </div>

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
      </div>

      {ketQua && <KetQuaKiemTra kq={ketQua} />}
    </div>
  );
}

// Card kết quả: 5 mục kiểm tra, mỗi lỗi một dòng
function KetQuaKiemTra({ kq }) {
  const cacMuc = [
    {
      ten: "1. Lệch giờ giữa nhân viên cùng vị trí",
      dong: kq.lech_gio.map(
        (x) =>
          `${x.vi_tri}: ${x.nhieu_nhat} ${x.gio_nhieu} giờ, ${x.it_nhat} ${x.gio_it} giờ (lệch ${x.chenh} giờ)`,
      ),
    },
    {
      ten: "2. Trùng giờ / quá giờ trong ngày",
      dong: [
        ...kq.trung_gio.map(
          (x) =>
            `${ngayNgan(x.ngay)} · ${x.ten}: ca ${x.ca_1} chồng giờ ca ${x.ca_2}`,
        ),
        ...kq.qua_gio.map(
          (x) => `${ngayNgan(x.ngay)} · ${x.ten}: làm ${x.so_gio} giờ`,
        ),
      ],
    },
    {
      ten: "3. Ca thiếu vị trí",
      dong: kq.thieu_vi_tri.map(
        (x) =>
          `${ngayNgan(x.ngay)} · ca ${x.ca}: ${x.vi_tri} có ${x.co}/${x.can}`,
      ),
    },
    {
      ten: "4. So với chấm công",
      dong: [
        ...kq.di_tre.map(
          (x) =>
            `${ngayNgan(x.ngay)} · ${x.ten} (ca ${x.ca}): đi trễ ${x.so_phut} phút`,
        ),
        ...kq.ve_som.map(
          (x) =>
            `${ngayNgan(x.ngay)} · ${x.ten} (ca ${x.ca}): về sớm ${x.so_phut} phút`,
        ),
        ...kq.vang.map(
          (x) => `${ngayNgan(x.ngay)} · ${x.ten} (ca ${x.ca}): vắng mặt`,
        ),
      ],
    },
  ];

  return (
    <div className="card">
      <div className="card-dau">
        <div>
          <h2>Kết quả kiểm tra</h2>
          <p className="chu-phu">
            Tuần {ngayNgan(kq.tu_ngay)} – {ngayNgan(kq.den_ngay)}. Chỉ ghi nhận,
            không trừ tiền.
          </p>
        </div>
      </div>

      {cacMuc.map((muc) => (
        <div key={muc.ten} className="muc-kiem-tra">
          <h3>
            {muc.ten}{" "}
            {muc.dong.length === 0 ? (
              <span className="nhan-tt dang-lam">Ổn</span>
            ) : (
              <span className="nhan-tt loi">{muc.dong.length} lỗi</span>
            )}
          </h3>
          {muc.dong.length > 0 && (
            <ul>
              {muc.dong.map((d, i) => (
                <li key={i}>{d}</li>
              ))}
            </ul>
          )}
        </div>
      ))}

      <div className="muc-kiem-tra">
        <h3>5. Tổng lương ước tính: {dinhDangTien(kq.luong_uoc_tinh.tong)}</h3>
        <table className="bang">
          <thead>
            <tr>
              <th>Nhân viên</th>
              <th className="so">Giờ theo lịch</th>
              <th className="so">Ước tính</th>
            </tr>
          </thead>
          <tbody>
            {kq.luong_uoc_tinh.theo_nhan_vien.map((x) => (
              <tr key={x.ten}>
                <td>{x.ten}</td>
                <td className="so">{x.so_gio}</td>
                <td className="so">{dinhDangTien(x.tien)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
