import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { goiApi } from "../api.js";
import { VI_TRI } from "../viTri.js";
import { GhiChuThieuCa } from "./NhanVien.jsx";
import { NutChonThang, hienThang, thangHienTai } from "../ChonThang.jsx";
import { HopThoaiBangLuong } from "./BangLuong.jsx";
import { HopThoaiSuaCong } from "./SuaCong.jsx";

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
      </div>

      <DonXinOff onDoiLich={taiLich} />

      {/* Kết quả nằm ngay dưới lịch để bấm Kiểm tra là thấy */}
      {ketQua && <KetQuaKiemTra kq={ketQua} />}

      <BieuDoGioLam lich={lich} />
    </div>
  );
}

const TRANG_THAI_DON = {
  cho_duyet: "Chờ duyệt",
  da_duyet: "Đã duyệt",
  tu_choi: "Từ chối",
};

// Đơn xin off của nhân viên: duyệt thì ca ngày đó của người xin tự gỡ khỏi lịch
function DonXinOff({ onDoiLich }) {
  const [ds, setDs] = useState([]);
  const [loi, setLoi] = useState(null);

  function tai() {
    goiApi("/api/don-off")
      .then(setDs)
      .catch((err) => setLoi(err.message));
  }

  useEffect(tai, []);

  async function xuLy(don, duyet) {
    setLoi(null);
    try {
      if (duyet) {
        if (
          !window.confirm(
            `Duyệt cho ${don.ho_ten} off ngày ${ngayNgan(don.ngay)}? Ca của ${don.ho_ten} ngày đó sẽ bị gỡ khỏi lịch.`,
          )
        )
          return;
        await goiApi(`/api/don-off/${don.id}/duyet`, { method: "POST" });
        onDoiLich();
      } else {
        const lyDo = window.prompt(`Lý do từ chối đơn của ${don.ho_ten}:`);
        if (lyDo === null) return;
        await goiApi(`/api/don-off/${don.id}/tu-choi`, {
          method: "POST",
          body: JSON.stringify({ ly_do: lyDo }),
        });
      }
      tai();
    } catch (err) {
      setLoi(err.message);
    }
  }

  const soCho = ds.filter((d) => d.trang_thai === "cho_duyet").length;

  return (
    <div className="card">
      <div className="card-dau">
        <div>
          <h2>Đơn xin nghỉ {soCho > 0 && `(${soCho} chờ duyệt)`}</h2>
          <p className="chu-phu">
            Nhân viên gửi đơn ở màn hình quầy. Duyệt thì ca của người đó ngày
            off tự gỡ khỏi lịch.
          </p>
        </div>
      </div>
      {loi && <p className="thong-bao-loi">{loi}</p>}
      {ds.length === 0 ? (
        <p className="chu-phu">Chưa có đơn xin off nào.</p>
      ) : (
        <div className="bang-cuon">
          <table className="bang">
            <thead>
              <tr>
                <th>Nhân viên</th>
                <th>Ngày off</th>
                <th>Lý do</th>
                <th>Trạng thái</th>
                <th className="so">Thao tác</th>
              </tr>
            </thead>
            <tbody>
              {ds.map((d) => (
                <tr key={d.id}>
                  <td>
                    <strong>{d.ho_ten}</strong>
                    <div className="chu-phu">{VI_TRI[d.vi_tri]}</div>
                  </td>
                  <td>{ngayNgan(d.ngay)}</td>
                  <td>{d.ly_do}</td>
                  <td>
                    <span className={`trang-thai-don ${d.trang_thai}`}>
                      {TRANG_THAI_DON[d.trang_thai]}
                    </span>
                    {d.ly_do_tu_choi && (
                      <div className="chu-phu">{d.ly_do_tu_choi}</div>
                    )}
                    {d.ca_da_go && (
                      <div className="chu-phu">Đã gỡ: {d.ca_da_go}</div>
                    )}
                  </td>
                  <td className="so">
                    {d.trang_thai === "cho_duyet" && (
                      <div className="hang-nut">
                        <button
                          className="nut nut-nho"
                          onClick={() => xuLy(d, false)}
                        >
                          Từ chối
                        </button>
                        <button
                          className="nut nut-nho nut-chinh"
                          onClick={() => xuLy(d, true)}
                        >
                          Duyệt
                        </button>
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

// Card kết quả: 5 mục kiểm tra, mỗi lỗi một dòng
export function KetQuaKiemTra({ kq }) {
  // Mỗi lần có kết quả mới thì cuộn trang tới card này
  const theCard = useRef(null);
  useEffect(() => {
    theCard.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }, [kq]);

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
        ...kq.trung_gio.map((x) =>
          // Ca đêm có thể chồng với ca của ngày hôm sau
          x.ngay_2 === x.ngay
            ? `${ngayNgan(x.ngay)} · ${x.ten}: ca ${x.ca_1} chồng giờ ca ${x.ca_2}`
            : `${ngayNgan(x.ngay)} · ${x.ten}: ca ${x.ca_1} chồng giờ ca ${x.ca_2} ngày ${ngayNgan(x.ngay_2)}`,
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
    <div className="card" ref={theCard}>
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

// Biểu đồ ngang: mỗi nhân viên một thanh. Phần đậm = giờ đã làm thật (chấm công),
// phần nhạt = giờ theo lịch cả tháng. Tải lại khi đổi tháng hoặc khi lịch thay đổi.
function BieuDoGioLam({ lich }) {
  const [thang, setThang] = useState(thangHienTai);
  const [duLieu, setDuLieu] = useState([]);
  const [loi, setLoi] = useState(null);
  const [xemLuong, setXemLuong] = useState(false);
  const [xemSuaCong, setXemSuaCong] = useState(false);
  const [lanSua, setLanSua] = useState(0); // tăng sau mỗi lần sửa công để tải lại biểu đồ
  const [soThieu, setSoThieu] = useState(0); // số ca thiếu check in-out, hiện trên nút

  useEffect(() => {
    goiApi(`/api/lich-ca/gio-cong?thang=${thang}`)
      .then((d) => {
        setDuLieu(d);
        setLoi(null);
      })
      .catch((err) => setLoi(err.message));
  }, [thang, lich, lanSua]);

  useEffect(() => {
    goiApi("/api/sua-cong/thieu-ra-ca")
      .then((ds) => setSoThieu(ds.length))
      .catch(() => {}); // chỉ là con số trên nút, lỗi thì để 0
  }, [lanSua]);

  // Thanh dài nhất ứng với người nhiều giờ nhất trong tháng
  const lonNhat = Math.max(
    1,
    ...duLieu.map((x) => Math.max(x.gio_da_lam, x.gio_theo_lich)),
  );
  const phanTram = (gio) => `${(gio / lonNhat) * 100}%`;
  const so = (gio) => gio.toLocaleString("vi-VN");

  return (
    <>
      <div className="card">
        {/* Nhiều nút: màn hình hẹp thì hàng nút xuống dòng, không ép tiêu đề */}
        <div className="card-dau" style={{ flexWrap: "wrap" }}>
          <div>
            <h2>Giờ làm trong tháng {hienThang(thang)}</h2>
            <p className="chu-phu">
              <span className="o-mau da-lam" /> Đã làm (chấm công) &nbsp;
              <span className="o-mau theo-lich" /> Theo lịch cả tháng
            </p>
          </div>
          <div className="thao-tac" style={{ flexWrap: "wrap" }}>
            <NutChonThang thang={thang} doiThang={setThang} />
            <button
              className="nut nut-chinh"
              onClick={() => setXemSuaCong(true)}
            >
              Sửa công {soThieu > 0 && `(${soThieu})`}
            </button>
            <button className="nut nut-chinh" onClick={() => setXemLuong(true)}>
              Bảng lương
            </button>
          </div>
        </div>
        {loi && <p className="thong-bao-loi">{loi}</p>}
        <div className="bieu-do">
          {duLieu.map((x) => (
            <div key={x.id} className="hang-bieu-do">
              <div className="ten-bieu-do">
                <strong>{x.ho_ten}</strong>
                <div className="chu-phu">{VI_TRI[x.vi_tri]}</div>
              </div>
              <div className="ray-bieu-do">
                <div
                  className="thanh theo-lich"
                  style={{ width: phanTram(x.gio_theo_lich) }}
                />
                <div
                  className="thanh da-lam"
                  style={{ width: phanTram(x.gio_da_lam) }}
                />
              </div>
              <div className="so-bieu-do">
                {so(x.gio_da_lam)} / {so(x.gio_theo_lich)} giờ
                <GhiChuThieuCa
                  thieuRa={x.thieu_ra_ca}
                  thieuVao={x.thieu_vao_ca}
                  ngoaiLich={x.ngoai_lich}
                />
              </div>
            </div>
          ))}
        </div>
      </div>
      {/* Popup nằm ngoài .card để phủ cả màn hình */}
      {xemLuong && (
        <HopThoaiBangLuong thang={thang} onDong={() => setXemLuong(false)} />
      )}
      {xemSuaCong && (
        <HopThoaiSuaCong
          thang={thang}
          onDong={() => setXemSuaCong(false)}
          onDoi={() => setLanSua((n) => n + 1)}
        />
      )}
    </>
  );
}
