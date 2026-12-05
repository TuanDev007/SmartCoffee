import Card from "../chung/Card.jsx";

// Card chứa một bảng của Moki: bảng rộng thì cuộn ngang bên trong card
export default function KhungBang({ tieuDe, phu, children, nut }) {
  return (
    <Card tieuDe={tieuDe} phu={phu} nut={nut}>
      <div className="bang-cuon">{children}</div>
    </Card>
  );
}
