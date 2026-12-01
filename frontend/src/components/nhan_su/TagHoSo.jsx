export default function TagHoSo({ truongThieu }) {
  if (!truongThieu) return null;
  return truongThieu.length === 0 ? (
    <span className="nhan-tt dang-lam">Hoàn thành</span>
  ) : (
    <span className="nhan-tt loi">Chưa hoàn thành</span>
  );
}
