import { useEffect, useRef, useState } from "react";
import { goiApi } from "../api.js";
import { hienThang } from "../ChonThang.jsx";
import { GhiChuThieuCa } from "./NhanVien.jsx";
import { KetQuaKiemTra } from "./XepCa.jsx";

// Dashboard AI (SPEC mục AI Dashboard): chat với trợ lý Moki bên trái, workspace bên phải.
// - Một hội thoại chung lưu ở backend (bảng tin_nhan_ai).
// - Câu trả lời đến dần (mỗi dòng một JSON), xem các loại sự kiện ở backend/tro_ly_ai.py.
// - F5: tải lại lịch sử, rồi gọi lại tool của kết quả cuối để workspace có số mới.

const CAU_HOI_MAU = [
  "Quán đang có mấy nhân viên?",
  "Tuần này Lan làm những ca nào?",
  "Tháng này ai làm nhiều giờ nhất?",
  "Có ai quên bấm ra ca không?",
  "Tổng lương tháng trước bao nhiêu?",
  "Lịch tuần này có vấn đề gì?",
];

export default function Dashboard() {
  const [tin, setTin] = useState([]); // [{ vai_tro, noi_dung }]
  const [cauHoi, setCauHoi] = useState("");
  const [dangHoi, setDangHoi] = useState(false);
  const [dangLam, setDangLam] = useState(null); // "Đang xem bảng lương..."
  const [workspace, setWorkspace] = useState(null); // { component, data, tool, tham_so }
  const [loi, setLoi] = useState(null);
  const cuoiChat = useRef(null);

  useEffect(() => {
    goiApi("/api/ai/lich-su")
      .then((ds) => {
        setTin(ds);
        // Workspace của câu trả lời cuối có workspace: gọi lại tool để lấy số mới
        const cuoi = [...ds].reverse().find((t) => t.workspace);
        if (cuoi) {
          goiApi("/api/ai/workspace", {
            method: "POST",
            body: JSON.stringify(cuoi.workspace),
          })
            .then(setWorkspace)
            .catch((err) => setLoi(err.message));
        }
      })
      .catch((err) => setLoi(err.message));
  }, []);

  // Có tin mới (hoặc chữ mới đến) thì cuộn khung chat xuống cuối
  useEffect(() => {
    cuoiChat.current?.scrollIntoView({ block: "end" });
  }, [tin, dangLam]);

  // Thêm chữ vào tin cuối (tin của Moki đang trả lời)
  // thay = true: thay cả câu trả lời đang hiện (backend chặn câu nói sai)
  function noiChu(chu, thay = false) {
    setTin((ds) => {
      const moi = [...ds];
      const cuoi = moi[moi.length - 1];
      moi[moi.length - 1] = {
        ...cuoi,
        noi_dung: thay ? chu : cuoi.noi_dung + chu,
      };
      return moi;
    });
  }

  async function gui(noiDung) {
    const cau = noiDung.trim();
    if (!cau || dangHoi) return;
    setCauHoi("");
    setLoi(null);
    setDangHoi(true);
    setTin((ds) => [
      ...ds,
      { vai_tro: "user", noi_dung: cau },
      { vai_tro: "assistant", noi_dung: "" },
    ]);
    try {
      const res = await fetch("/api/ai/chat", {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ cau_hoi: cau }),
      });
      if (!res.ok) {
        const data = await res.json().catch(() => null);
        throw new Error(data?.detail || `Lỗi ${res.status}`);
      }
      // Đọc dần từng mẩu; một sự kiện = một dòng JSON, mẩu có thể cắt ngang dòng
      const docDan = res.body.getReader();
      const giaiMa = new TextDecoder();
      let conDu = "";
      while (true) {
        const { value, done } = await docDan.read();
        if (done) break;
        conDu += giaiMa.decode(value, { stream: true });
        const cacDong = conDu.split("\n");
        conDu = cacDong.pop(); // dòng chưa trọn, chờ mẩu sau
        for (const dong of cacDong) {
          if (!dong.trim()) continue;
          const sk = JSON.parse(dong);
          if (sk.loai === "chu") {
            setDangLam(null);
            noiChu(sk.noi_dung);
          } else if (sk.loai === "thay_chu") {
            noiChu(sk.noi_dung, true);
          } else if (sk.loai === "dang_goi") {
            setDangLam(sk.mo_ta);
          } else if (sk.loai === "workspace") {
            setWorkspace(sk.workspace);
          } else if (sk.loai === "loi") {
            noiChu(`⚠️ ${sk.noi_dung}`);
          }
        }
      }
    } catch (err) {
      noiChu(`⚠️ ${err.message}`);
    } finally {
      setDangHoi(false);
      setDangLam(null);
    }
  }

  async function xoaHoiThoai() {
    if (!window.confirm("Xóa toàn bộ hội thoại với Moki?")) return;
    try {
      await goiApi("/api/ai/lich-su", { method: "DELETE" });
      setTin([]);
      setWorkspace(null);
    } catch (err) {
      setLoi(err.message);
    }
  }

  return (
    <div className="dashboard">
      <div className="card khung-chat">
        <div className="card-dau">
          <div>
            <h2>Moki</h2>
            <p className="chu-phu">
              Trợ lý AI: hỏi về nhân viên, chấm công, giờ công, lương, lịch ca.
            </p>
          </div>
          {tin.length > 0 && (
            <button
              className="nut nut-nho"
              onClick={xoaHoiThoai}
              disabled={dangHoi}
            >
              Xóa hội thoại
            </button>
          )}
        </div>

        <div className="ds-tin" aria-live="polite">
          {tin.length === 0 && (
            <div className="cau-hoi-mau">
              <p className="chu-phu">Thử hỏi:</p>
              {CAU_HOI_MAU.map((c) => (
                <button key={c} className="nut nut-nho" onClick={() => gui(c)}>
                  {c}
                </button>
              ))}
            </div>
          )}
          {tin.map((t, i) => (
            <div key={t.id ?? `moi-${i}`} className={`tin ${t.vai_tro}`}>
              {t.noi_dung ? (
                <ChuMoki chu={t.noi_dung} />
              ) : (
                <span className="chu-phu">
                  {dangLam || "Moki đang trả lời..."}
                </span>
              )}
            </div>
          ))}
          {dangLam && tin[tin.length - 1]?.noi_dung && (
            <p className="chu-phu">{dangLam}</p>
          )}
          <div ref={cuoiChat} />
        </div>

        {loi && <p className="thong-bao-loi">{loi}</p>}
        <form
          className="o-gui"
          onSubmit={(e) => {
            e.preventDefault();
            gui(cauHoi);
          }}
        >
          <textarea
            rows={2}
            value={cauHoi}
            maxLength={1000}
            placeholder="Hỏi Moki... (Enter để gửi, Shift+Enter xuống dòng)"
            aria-label="Câu hỏi cho Moki"
            onChange={(e) => setCauHoi(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                gui(cauHoi);
              }
            }}
          />
          <button
            className="nut nut-chinh"
            type="submit"
            disabled={dangHoi || !cauHoi.trim()}
          >
            Gửi
          </button>
        </form>
      </div>

      <div className="khung-workspace">
        {workspace ? (
          <Workspace ws={workspace} />
        ) : (
          <div className="card">
            <p className="chu-phu">
              Bảng hoặc biểu đồ Moki tìm được sẽ hiện ở đây.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}

// Moki hay viết **chữ đậm** kiểu Markdown: chỉ đổi phần đó thành <strong>, còn lại giữ nguyên chữ
function ChuMoki({ chu }) {
  return chu
    .split(/(\*\*[^*]+\*\*)/g)
    .map((doan, i) =>
      doan.startsWith("**") && doan.endsWith("**") ? (
        <strong key={i}>{doan.slice(2, -2)}</strong>
      ) : (
        doan
      ),
    );
}

// ---------- Workspace: chỉ vẽ component trong danh mục ----------

const DANH_MUC = {
  EmployeeTable,
  ShiftTable,
  HoursChart,
  PayrollTable,
  ScheduleCheck,
};

function Workspace({ ws }) {
  const ThanhPhan = DANH_MUC[ws.component];
  if (!ThanhPhan) {
    return (
      <div className="card">
        <p className="thong-bao-loi">
          Không hiển thị được: "{ws.component}" không có trong danh mục.
        </p>
      </div>
    );
  }
  return <ThanhPhan data={ws.data} thamSo={ws.tham_so || {}} tool={ws.tool} />;
}

const tien = (so) => `${(so ?? 0).toLocaleString("vi-VN")} đ`;
const gio = (so) => (so ?? 0).toLocaleString("vi-VN");

// "2026-11-03T06:00:00+07:00" -> "03/11 06:00"
function hienGio(iso) {
  if (!iso) return "—";
  return `${iso.slice(8, 10)}/${iso.slice(5, 7)} ${iso.slice(11, 16)}`;
}

function KhungBang({ tieuDe, phu, children, nut }) {
  return (
    <div className="card">
      <div className="card-dau">
        <div>
          <h2>{tieuDe}</h2>
          {phu && <p className="chu-phu">{phu}</p>}
        </div>
        {nut}
      </div>
      <div className="bang-cuon">{children}</div>
    </div>
  );
}

function EmployeeTable({ data }) {
  return (
    <KhungBang tieuDe="Nhân viên" phu={`${data.length} người`}>
      <table className="bang">
        <thead>
          <tr>
            <th>Họ tên</th>
            <th>Vị trí</th>
            <th>Trạng thái</th>
            <th>Ngày vào</th>
            <th className="so">Đơn giá/giờ</th>
            <th>Hồ sơ</th>
          </tr>
        </thead>
        <tbody>
          {data.map((nv) => (
            <tr key={nv.ho_ten}>
              <td>
                <strong>{nv.ho_ten}</strong>
              </td>
              <td>{nv.vi_tri}</td>
              <td>{nv.trang_thai}</td>
              <td>{nv.ngay_vao}</td>
              <td className="so">{nv.gia_gio ? tien(nv.gia_gio) : "—"}</td>
              <td>
                {/* ho_so_thieu không có ở kết quả cũ đã lưu trước bản này */}
                {nv.ho_so_thieu?.length ? (
                  <span className="thong-bao-loi-chu">
                    Thiếu: {nv.ho_so_thieu.join(", ")}
                  </span>
                ) : (
                  "Đủ"
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </KhungBang>
  );
}

// thamSo là tham số backend THẬT SỰ đã dùng để lọc (không phải tham số model gửi)
function ShiftTable({ data, thamSo, tool }) {
  const phu = [
    thamSo.nhan_vien,
    thamSo.tu_ngay && `${thamSo.tu_ngay} → ${thamSo.den_ngay}`,
    tool === "ca_chua_ra"
      ? `${data.length} ca chưa bấm Ra ca`
      : `${data.length} ca`,
  ]
    .filter(Boolean)
    .join(" · ");
  return (
    <KhungBang tieuDe="Ca làm" phu={phu}>
      {data.length === 0 ? (
        <p className="chu-phu">Không có ca nào.</p>
      ) : (
        <table className="bang">
          <thead>
            <tr>
              <th>Nhân viên</th>
              <th>Giờ vào</th>
              <th>Giờ ra</th>
              <th className="so">Số giờ</th>
              <th>Ca theo lịch</th>
              <th>Trạng thái</th>
            </tr>
          </thead>
          <tbody>
            {data.map((c, i) => (
              <tr
                key={i}
                className={c.trang_thai === "Đã hủy" ? "dong-da-huy" : ""}
              >
                <td>
                  <strong>{c.ho_ten}</strong>
                </td>
                <td>{hienGio(c.gio_vao)}</td>
                <td>{hienGio(c.gio_ra)}</td>
                <td className="so">{c.so_gio ?? "—"}</td>
                <td>
                  {c.ca_lich || <span className="chu-phu">Ngoài lịch</span>}
                </td>
                <td>
                  {c.trang_thai === "Thiếu Ra ca" ? (
                    <span className="thong-bao-loi-chu">{c.trang_thai}</span>
                  ) : (
                    c.trang_thai
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </KhungBang>
  );
}

// Giống biểu đồ "Giờ làm trong tháng" ở trang Xếp ca: đậm = đã làm, nhạt = theo lịch
function HoursChart({ data }) {
  const lonNhat = Math.max(
    1,
    ...data.nhan_vien.map((x) => Math.max(x.gio_da_lam, x.gio_theo_lich)),
  );
  const phanTram = (g) => `${(g / lonNhat) * 100}%`;
  return (
    <div className="card">
      <div className="card-dau">
        <div>
          <h2>Giờ làm tháng {hienThang(data.thang)}</h2>
          <p className="chu-phu">
            <span className="o-mau da-lam" /> Đã làm &nbsp;
            <span className="o-mau theo-lich" /> Theo lịch cả tháng
          </p>
        </div>
      </div>
      <div className="bieu-do">
        {data.nhan_vien.map((x) => (
          <div key={x.ho_ten} className="hang-bieu-do">
            <div className="ten-bieu-do">
              <strong>{x.ho_ten}</strong>
              <div className="chu-phu">{x.vi_tri}</div>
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
              {gio(x.gio_da_lam)} / {gio(x.gio_theo_lich)} giờ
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
  );
}

function PayrollTable({ data }) {
  return (
    <KhungBang
      tieuDe={`Bảng lương ${hienThang(data.thang)}`}
      phu={`Tổng ${gio(data.tong_gio)} giờ · ${tien(data.tong_tien)} · phụ cấp đêm ${data.phu_cap_dem}%`}
      nut={
        // Link tải thẳng file; cookie đăng nhập được gửi kèm vì cùng địa chỉ
        <a
          className="nut nut-chinh"
          href={`/api/bang-luong/excel?thang=${data.thang}`}
          download
        >
          Xuất Excel
        </a>
      }
    >
      {data.nhan_vien.length === 0 ? (
        <p className="chu-phu">Tháng này chưa có ai có công.</p>
      ) : (
        <table className="bang">
          <thead>
            <tr>
              <th>Mã NV</th>
              <th>Họ tên</th>
              <th className="so">Số ca</th>
              <th className="so">Giờ công</th>
              <th className="so">Phụ cấp đêm</th>
              <th className="so">Số tiền</th>
              <th className="so">Thiếu Ra ca</th>
            </tr>
          </thead>
          <tbody>
            {data.nhan_vien.map((x) => (
              <tr key={x.id}>
                <td>{x.ma_nv}</td>
                <td>
                  <strong>{x.ho_ten}</strong>
                </td>
                <td className="so">{x.so_ca}</td>
                <td className="so">{gio(x.gio_cong)}</td>
                <td className="so">{tien(x.phu_cap_dem)}</td>
                <td className="so">
                  <strong>{tien(x.so_tien)}</strong>
                </td>
                <td className="so">{x.thieu_ra_ca}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </KhungBang>
  );
}

function ScheduleCheck({ data }) {
  return <KetQuaKiemTra kq={data} />;
}
