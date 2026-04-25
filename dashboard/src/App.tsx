import "./index.css";
import CEOChat from "./components/CEOChat";
import OrgChart from "./components/OrgChart";
import ActivityLog from "./components/ActivityLog";
import TaskBoard from "./components/TaskBoard";
import ApprovalQueue from "./components/ApprovalQueue";
import SummaryCard from "./components/SummaryCard";

export default function App() {
  return (
    <div className="grid h-screen grid-cols-[380px_1fr_360px] overflow-hidden bg-slate-950 text-slate-100">
      <div className="border-r border-slate-800 flex flex-col">
        <div className="p-3 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">CEO Chat</div>
        <div className="flex-1 overflow-hidden"><CEOChat /></div>
      </div>
      <div className="border-r border-slate-800 flex flex-col">
        <div className="p-3 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">Org Chart</div>
        <div className="flex-1 overflow-hidden"><OrgChart /></div>
      </div>
      <div className="flex flex-col">
        <SummaryCard />
        <div className="p-3 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">Activity Log</div>
        <div className="h-[30%] overflow-hidden border-b border-slate-800"><ActivityLog /></div>
        <div className="p-2 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">Tasks</div>
        <div className="flex-1 overflow-hidden border-b border-slate-800"><TaskBoard /></div>
        <div className="h-[25%] overflow-hidden"><ApprovalQueue /></div>
      </div>
    </div>
  );
}
