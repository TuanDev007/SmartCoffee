import { congThang, thangHienTai } from "../../thang.js";

// 3 nút: tháng trước / tháng này / tháng sau
export default function NutChonThang({ thang, doiThang }) {
  return (
    <div className="thao-tac">
      <button className="nut" onClick={() => doiThang(congThang(thang, -1))}>
        ← Tháng trước
      </button>
      <button className="nut" onClick={() => doiThang(thangHienTai())}>
        Tháng này
      </button>
      <button className="nut" onClick={() => doiThang(congThang(thang, 1))}>
        Tháng sau →
      </button>
    </div>
  );
}
