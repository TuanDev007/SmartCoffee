import { useEffect, useRef, useState } from "react";
import { goiApi } from "../api.js";
import ChuMoki from "../components/moki/ChuMoki.jsx";
import Workspace from "../components/moki/Workspace.jsx";
import Card from "../components/chung/Card.jsx";
import "./Dashboard.css";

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
        {/* Đầu khung chat gọn một dòng: tên Moki + nút thùng rác xóa hội thoại */}
        <div className="dau-chat">
          <h2>Moki</h2>
          {tin.length > 0 && (
            <button
              className="nut-xoa-chat"
              onClick={xoaHoiThoai}
              disabled={dangHoi}
              aria-label="Xóa hội thoại"
              title="Xóa hội thoại"
            >
              <svg
                width="18"
                height="18"
                viewBox="0 0 24 24"
                fill="none"
                stroke="currentColor"
                strokeWidth="2"
                strokeLinecap="round"
                strokeLinejoin="round"
                aria-hidden="true"
              >
                <path d="M3 6h18M8 6V4a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2M19 6l-1 14a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2L5 6M10 11v6M14 11v6" />
              </svg>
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
          <Card>
            <p className="chu-phu">
              Bảng hoặc biểu đồ Moki tìm được sẽ hiện ở đây.
            </p>
          </Card>
        )}
      </div>
    </div>
  );
}
