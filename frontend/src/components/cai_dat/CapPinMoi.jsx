import { useEffect, useState } from "react";
import { goiApi } from "../../api.js";
import { VI_TRI } from "../../viTri.js";
import HopThoaiPin from "../nhan_su/HopThoaiPin.jsx";
import Card from "../chung/Card.jsx";

// Cấp PIN mới cho nhân viên đang làm (vd nhân viên quên PIN)
export default function CapPinMoi() {
  const [dangLam, setDangLam] = useState([]);
  const [chonId, setChonId] = useState("");
  const [loi, setLoi] = useState(null);
  const [pinMoi, setPinMoi] = useState(null);

  useEffect(() => {
    goiApi("/api/nhan-vien")
      .then((ds) => setDangLam(ds.filter((nv) => nv.trang_thai === "dang_lam")))
      .catch((err) => setLoi(err.message));
  }, []);

  async function capPin(e) {
    e.preventDefault();
    setLoi(null);
    const nv = dangLam.find((x) => x.id === Number(chonId));
    if (
      !window.confirm(
        `Cấp PIN mới cho ${nv.ho_ten}? PIN cũ sẽ không dùng được nữa.`,
      )
    )
      return;
    try {
      const kq = await goiApi(`/api/nhan-vien/${nv.id}/cap-pin-moi`, {
        method: "POST",
      });
      setPinMoi({ ten: nv.ho_ten, pin: kq.pin });
      setChonId("");
    } catch (err) {
      setLoi(err.message);
    }
  }

  return (
    <>
      <Card
        tieuDe="Cấp PIN mới"
        phu="Dùng khi nhân viên quên PIN. Hệ thống tự sinh PIN 4 số không trùng."
        style={{ maxWidth: 440 }}
      >
        <form onSubmit={capPin}>
          <label className="o-nhap">
            Nhân viên
            <select
              required
              value={chonId}
              onChange={(e) => setChonId(e.target.value)}
            >
              <option value="">— Chọn nhân viên đang làm —</option>
              {dangLam.map((nv) => (
                <option key={nv.id} value={nv.id}>
                  {nv.ho_ten} ({VI_TRI[nv.vi_tri]})
                </option>
              ))}
            </select>
          </label>
          {loi && <p className="thong-bao-loi">{loi}</p>}
          <div className="hang-nut">
            <button type="submit" className="nut nut-chinh">
              Cấp PIN mới
            </button>
          </div>
        </form>
      </Card>
      {/* Hộp thoại nằm ngoài .card để phủ cả màn hình */}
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
