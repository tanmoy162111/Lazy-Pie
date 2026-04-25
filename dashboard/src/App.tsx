import "./index.css";

export default function App() {
  return (
    <div className="grid h-screen grid-cols-[380px_1fr_360px] overflow-hidden bg-slate-950 text-slate-100">
      <div className="border-r border-slate-800 flex flex-col">
        <div className="p-3 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">
          CEO Chat
        </div>
        <div className="flex-1 overflow-hidden">
          {/* CEOChat component goes here */}
        </div>
      </div>
      <div className="border-r border-slate-800 flex flex-col">
        <div className="p-3 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">
          Org Chart
        </div>
        <div className="flex-1 overflow-hidden">
          {/* OrgChart component goes here */}
        </div>
      </div>
      <div className="flex flex-col">
        <div className="p-3 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">
          Activity Log
        </div>
        <div className="flex-1 overflow-hidden">
          {/* ActivityLog + TaskBoard go here */}
        </div>
      </div>
    </div>
  );
}
