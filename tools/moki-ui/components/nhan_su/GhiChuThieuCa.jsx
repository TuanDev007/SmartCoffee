import "./GhiChuThieuCa.css";
// Ghi chú nhỏ màu đỏ khi có ca thiếu Ra ca / thiếu Vào ca / ngoài lịch (không cộng vào giờ công)
export default function GhiChuThieuCa({ thieuRa, thieuVao, ngoaiLich }) {
  const phan = [];
  if (thieuRa > 0) phan.push(`${thieuRa} thiếu Ra ca`);
  if (thieuVao > 0) phan.push(`${thieuVao} thiếu Vào ca`);
  if (ngoaiLich > 0) phan.push(`${ngoaiLich} ca ngoài lịch`);
  if (phan.length === 0) return null;
  return <div className="ghi-chu-thieu">{phan.join(" · ")}</div>;
}
