import { Fragment, useEffect, useRef, useState } from "react";
import { goiApi, chatRequest } from "../api.js";
import ChuMoki from "../components/moki/ChuMoki.jsx";
import HinhMoki from "../components/moki/HinhMoki.jsx";
import Workspace from "../components/moki/Workspace.jsx";
import "./Dashboard.css";

// Dashboard AI (SPEC mục AI Dashboard): chat với trợ lý Moki bên trái, workspace bên phải.
// - Một hội thoại chung lưu ở backend (bảng tin_nhan_ai).
// - Câu trả lời đến dần (mỗi dòng một JSON), xem các loại sự kiện ở backend/tro_ly_ai.py.
// - Workspace giữ tối đa 3 card kết quả (mới nhất ở trên); xóa card không xóa tin trong lịch sử chat.
// - F5: tải lại lịch sử, khôi phục tối đa 3 kết quả mới nhất chưa bị xóa (gọi lại tool để có số mới),
//   workspace bắt đầu ở trạng thái thu gọn.

const CAU_HOI_MAU = [
  "Quán đang có mấy nhân viên?",
  "Tuần này Lan làm những ca nào?",
  "Tháng này ai làm nhiều giờ nhất?",
  "Có ai quên bấm ra ca không?",
  "Tổng lương tháng trước bao nhiêu?",
  "Lịch tuần này có vấn đề gì?",
];

const TOI_DA_CARD = 3;
// id các tin Moki có card KHÔNG được hiện lại sau F5 (chủ quán đã xóa card, hoặc kết quả bị từ chối vì
// workspace đã đủ 3 card). Lưu trong trình duyệt (localStorage), không sửa database, nên chưa đồng bộ
// giữa các máy: xóa card trên máy tính thì điện thoại vẫn có thể khôi phục card đó.
const KHOA_DA_XOA = "mokiCardDaXoa";

function docDaXoa() {
  try {
    return JSON.parse(localStorage.getItem(KHOA_DA_XOA)) || [];
  } catch {
    return [];
  }
}

function ghiDaXoa(ds) {
  localStorage.setItem(KHOA_DA_XOA, JSON.stringify([...new Set(ds)])); // bỏ id trùng
}

export default function Dashboard() {
  const [tin, setTin] = useState([]); // [{ vai_tro, noi_dung }]
  const [cauHoi, setCauHoi] = useState("");
  const [dangHoi, setDangHoi] = useState(false);
  const [dangLam, setDangLam] = useState(null); // "Đang xem bảng lương..."
  // Các card trong workspace, mới nhất ở đầu: [{ khoa, id, ws }]
  //   id: id tin Moki trong lịch sử (card vừa đến thì có id khi Moki trả lời xong)
  //   ws: { component, data, tool, tham_so }
  const [cards, setCards] = useState([]);
  // Bản sao số card mới nhất để đọc trong lúc nhận câu trả lời (state trong hàm gui là bản cũ)
  const cardsRef = useRef(cards);
  cardsRef.current = cards;
  const demCardMoi = useRef(0);
  // Khóa các card bị xóa khi chưa có id (Moki chưa trả lời xong): có id rồi thì ghi vào danh sách không hiện lại
  const khoaXoaChuaCoId = useRef(new Set());
  const [loi, setLoi] = useState(null);
  // Workspace đang thu gọn (chủ quán bấm "Thu gọn"); F5 luôn bắt đầu thu gọn (SPEC)
  const [thuGonWs, setThuGonWs] = useState(false);
  // Hình Moki cười 2 giây sau câu trả lời thành công (chỉ để hiển thị, SPEC "Hình Moki")
  const [mokiCuoi, setMokiCuoi] = useState(false);
  const henGioCuoi = useRef(null);
  const cuoiChat = useRef(null);

  // Rời trang thì hủy hẹn giờ cười đang chờ
  useEffect(() => () => clearTimeout(henGioCuoi.current), []);

  useEffect(() => {
    goiApi("/api/ai/lich-su")
      .then(async (ds) => {
        setTin(ds);
        // Chỉ giữ id card đã xóa còn trong lịch sử, để danh sách trong trình duyệt không phình mãi
        const daXoa = docDaXoa().filter((id) => ds.some((t) => t.id === id));
        ghiDaXoa(daXoa);
        // Tối đa 3 kết quả mới nhất chưa bị xóa, mới nhất ở đầu
        const canKhoiPhuc = ds
          .filter((t) => t.workspace && !daXoa.includes(t.id))
          .slice(-TOI_DA_CARD)
          .reverse();
        if (canKhoiPhuc.length === 0) return;
        // Gọi lại tool của từng card để lấy số mới (API chỉ đọc); card nào lỗi thì bỏ qua, báo lỗi
        const ketQua = await Promise.all(
          canKhoiPhuc.map((t) =>
            goiApi("/api/ai/workspace", {
              method: "POST",
              body: JSON.stringify(t.workspace),
            })
              .then((ws) => ({ khoa: `tin-${t.id}`, id: t.id, ws }))
              .catch((err) => {
                setLoi(err.message);
                return null;
              }),
          ),
        );
        // Card đến trong lúc đang khôi phục (chủ quán hỏi ngay) giữ ở đầu.
        // Bỏ card đã có: chế độ dev (StrictMode) chạy phần này 2 lần, không lọc thì card bị nhân đôi.
        setCards((cu) =>
          [
            ...cu,
            ...ketQua.filter((c) => c && !cu.some((x) => x.khoa === c.khoa)),
          ].slice(0, TOI_DA_CARD),
        );
        setThuGonWs(true); // F5: workspace thu gọn, bấm "Hiện bảng / biểu đồ" để mở
      })
      .catch((err) => setLoi(err.message));
  }, []);

  // Moki trả về bảng / biểu đồ mới. Chưa đủ 3 card thì thêm lên đầu và mở workspace (SPEC: tự mở ra);
  // đủ 3 thì không thêm, ghi chú vào tin Moki đang trả lời để báo cần xóa card trước.
  // Trả về khóa card mới (null nếu không thêm).
  function themCard(ws) {
    setThuGonWs(false);
    if (cardsRef.current.length >= TOI_DA_CARD) {
      setTin((ds) => {
        const moi = [...ds];
        moi[moi.length - 1] = { ...moi[moi.length - 1], daDuCard: true };
        return moi;
      });
      return null;
    }
    demCardMoi.current += 1;
    const khoa = `moi-${demCardMoi.current}`;
    setCards((cu) => [{ khoa, id: null, ws }, ...cu].slice(0, TOI_DA_CARD));
    return khoa;
  }

  // Bỏ card khỏi workspace; không gọi API, tin trong lịch sử chat giữ nguyên
  function xoaCard(card) {
    setCards((cu) => cu.filter((c) => c.khoa !== card.khoa));
    if (card.id) ghiDaXoa([...docDaXoa(), card.id]);
    else khoaXoaChuaCoId.current.add(card.khoa); // ghi id khi Moki trả lời xong (trong gui)
  }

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
    clearTimeout(henGioCuoi.current); // hỏi câu mới thì thôi cười
    setMokiCuoi(false);
    let coLoi = false; // câu trả lời có lỗi thì Moki không cười
    let khoaCardMoi = null; // card của câu trả lời này, nhận id khi Moki trả lời xong
    let biTuChoi = false; // có kết quả nhưng không thêm card vì workspace đã đủ 3
    setTin((ds) => [
      ...ds,
      { vai_tro: "user", noi_dung: cau },
      { vai_tro: "assistant", noi_dung: "" },
    ]);
    try {
      const res = await chatRequest("/api/ai/chat", {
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
            khoaCardMoi = themCard(sk.workspace);
            biTuChoi = khoaCardMoi === null;
          } else if (sk.loai === "xong" && sk.id) {
            const khoa = khoaCardMoi;
            if (biTuChoi || khoaXoaChuaCoId.current.has(khoa)) {
              // Kết quả bị từ chối hoặc card đã bị xóa: tin vẫn nằm trong lịch sử chat,
              // chỉ ghi id để F5 không khôi phục thành card
              khoaXoaChuaCoId.current.delete(khoa);
              ghiDaXoa([...docDaXoa(), sk.id]);
            } else if (khoa) {
              setCards((cu) =>
                cu.map((c) => (c.khoa === khoa ? { ...c, id: sk.id } : c)),
              );
            }
          } else if (sk.loai === "loi") {
            coLoi = true;
            noiChu(`⚠️ ${sk.noi_dung}`);
          }
        }
      }
    } catch (err) {
      coLoi = true;
      noiChu(`⚠️ ${err.message}`);
    } finally {
      setDangHoi(false);
      setDangLam(null);
      if (!coLoi) {
        setMokiCuoi(true);
        henGioCuoi.current = setTimeout(() => setMokiCuoi(false), 2000);
      }
    }
  }

  async function xoaHoiThoai() {
    if (!window.confirm("Xóa toàn bộ hội thoại với Moki?")) return;
    try {
      await goiApi("/api/ai/lich-su", { method: "DELETE" });
      setTin([]);
      setCards([]);
      localStorage.removeItem(KHOA_DA_XOA);
    } catch (err) {
      setLoi(err.message);
    }
  }

  const coWs = cards.length > 0 && !thuGonWs;

  // Trạng thái hình Moki ở đầu chat, chỉ suy ra từ trạng thái chat đang có (SPEC "Hình Moki"):
  // đang hỏi mà chưa có phản hồi đầu tiên -> suy nghĩ; đang gọi công cụ hoặc chữ đang hiện dần -> làm việc;
  // 2 giây sau câu trả lời thành công -> cười; còn lại -> nghỉ.
  const coChuTraLoi = Boolean(tin[tin.length - 1]?.noi_dung);
  let trangThaiMoki = "idle";
  if (dangHoi) trangThaiMoki = dangLam || coChuTraLoi ? "working" : "thinking";
  else if (mokiCuoi) trangThaiMoki = "happy";

  return (
    // Chưa có workspace hoặc đang thu gọn: chỉ còn cột chat (giãn hết chiều rộng sau sidebar)
    <div className={coWs ? "dashboard" : "dashboard chi-chat"}>
      {/* Khung chat không có card bao ngoài: mỗi tin nhắn và ô nhập là một card kính riêng */}
      <div className="khung-chat">
        {/* Đầu khung chat gọn một dòng: tên Moki + nút mở lại workspace (khi thu gọn) + nút thùng rác xóa hội thoại */}
        <div className="dau-chat">
          <div className="ten-moki">
            <HinhMoki trangThai={trangThaiMoki} co={40} />
            <h2>Moki</h2>
          </div>
          <div className="nut-dau-chat">
            {cards.length > 0 && thuGonWs && (
              <button
                className="nut nut-nho"
                onClick={() => setThuGonWs(false)}
              >
                Hiện bảng / biểu đồ
              </button>
            )}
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
        </div>

        <div className="ds-tin" aria-live="polite">
          {tin.length === 0 && (
            <div className="cau-hoi-mau">
              {/* Chưa có tin nhắn: hình Moki lớn đang nghỉ */}
              <div className="moki-lon">
                <HinhMoki co={160} />
              </div>
              <p className="chu-phu">Thử hỏi:</p>
              {CAU_HOI_MAU.map((c) => (
                <button key={c} className="nut nut-nho" onClick={() => gui(c)}>
                  {c}
                </button>
              ))}
            </div>
          )}
          {tin.map((t, i) => (
            <Fragment key={t.id ?? `moi-${i}`}>
              <div className={`tin ${t.vai_tro}`}>
                {t.noi_dung ? (
                  <ChuMoki chu={t.noi_dung} />
                ) : (
                  <span className="chu-phu">
                    {dangLam || "Moki đang trả lời..."}
                  </span>
                )}
              </div>
              {/* Chỉ hiện trên màn hình, không lưu vào lịch sử */}
              {t.daDuCard && (
                <p className="chu-phu bao-du-card">
                  Workspace đã đủ {TOI_DA_CARD} card, hãy xóa một card trước
                  khi xem kết quả mới.
                </p>
              )}
            </Fragment>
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

      {/* Workspace chỉ hiện khi Moki đã trả về bảng / biểu đồ; trượt vào từ bên phải (CSS) */}
      {coWs && (
        <div className="khung-workspace">
          <div className="dau-workspace">
            <button className="nut nut-nho" onClick={() => setThuGonWs(true)}>
              Thu gọn ›
            </button>
          </div>
          {/* Card nền lớn chứa tối đa 3 card kết quả, tự xếp dọc, mới nhất ở trên */}
          <div className="nen-workspace">
            {cards.map((c) => (
              <div key={c.khoa} className="the-ket-qua">
                <button
                  className="nut-bo nut-xoa-card"
                  onClick={() => xoaCard(c)}
                  aria-label="Xóa card khỏi workspace"
                  title="Xóa card khỏi workspace (không xóa tin nhắn)"
                >
                  ×
                </button>
                <Workspace ws={c.ws} />
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
