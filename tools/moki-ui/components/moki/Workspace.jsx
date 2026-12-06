import EmployeeTable from "./EmployeeTable.jsx";
import HoursChart from "./HoursChart.jsx";
import PayrollTable from "./PayrollTable.jsx";
import ScheduleCheck from "./ScheduleCheck.jsx";
import ShiftTable from "./ShiftTable.jsx";
import Card from "../chung/Card.jsx";

export const DANH_MUC = {
  EmployeeTable,
  ShiftTable,
  HoursChart,
  PayrollTable,
  ScheduleCheck,
};

export default function Workspace({ ws }) {
  const ThanhPhan = DANH_MUC[ws.component];
  if (!ThanhPhan) {
    return (
      <Card>
        <p className="thong-bao-loi">
          Không hiển thị được: "{ws.component}" không có trong danh mục.
        </p>
      </Card>
    );
  }
  return <ThanhPhan data={ws.data} thamSo={ws.tham_so || {}} tool={ws.tool} />;
}
