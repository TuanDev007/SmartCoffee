import { useEffect, useRef } from "react";
import { ngayNgan } from "./tienIch.js";
import Card from "../chung/Card.jsx";
import "./KetQuaKiemTra.css";

export const dinhDangTien = (so) => so.toLocaleString("vi-VN") + "đ";

// Card kết quả: 5 mục kiểm tra, mỗi lỗi một dòng
export default function KetQuaKiemTra({ kq }) {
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
    <Card
      tieuDe="Kết quả kiểm tra"
      phu={<>Tuần {ngayNgan(kq.tu_ngay)} – {ngayNgan(kq.den_ngay)}. Chỉ ghi nhận, không trừ tiền.</>}
      theRef={theCard}
    >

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
    </Card>
  );
}
