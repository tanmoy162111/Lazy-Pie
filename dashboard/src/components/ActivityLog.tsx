import { useState, useCallback, useMemo } from "react";
import { useSSE } from "../hooks/useSSE";

interface LogEntry {
  id: number;
  agent_id: string;
  event_type: string;
  message: string;
  timestamp: string;
}

const TRACKED_EVENTS = [
  "state_change",
  "workflow.created",
  "workflow.completed",
  "workflow.failed",
  "task.assigned",
  "task.completed",
  "task.failed",
  "approval.requested",
  "approval.granted",
  "approval.rejected",
];

const EVENT_COLORS: Record<string, string> = {
  state_change: "bg-blue-900 text-blue-300",
  "workflow.created": "bg-indigo-900 text-indigo-300",
  "workflow.completed": "bg-green-900 text-green-300",
  "workflow.failed": "bg-red-900 text-red-300",
  "task.assigned": "bg-cyan-900 text-cyan-300",
  "task.completed": "bg-green-900 text-green-300",
  "task.failed": "bg-red-900 text-red-300",
  "approval.requested": "bg-amber-900 text-amber-300",
  "approval.granted": "bg-green-900 text-green-300",
  "approval.rejected": "bg-red-900 text-red-300",
  error: "bg-red-900 text-red-300",
  tick: "bg-slate-800 text-slate-400",
};

export default function ActivityLog() {
  const [entries, setEntries] = useState<LogEntry[]>([]);
  const [filter, setFilter] = useState("");
  const [lastEventId, setLastEventId] = useState("0");

  const handleSSE = useCallback((data: string) => {
    try {
      const entry: LogEntry = JSON.parse(data);
      if (!TRACKED_EVENTS.includes(entry.event_type)) return;
      setLastEventId(String(entry.id));
      setEntries((prev) => [entry, ...prev].slice(0, 100));
    } catch (error: unknown) {
      console.error("Failed to parse activity log event", error);
    }
  }, []);

  useSSE("/api/stream/logs", handleSSE, { lastEventId });

  const agentIds = useMemo(() => {
    const ids = new Set(entries.map((e) => e.agent_id));
    return Array.from(ids).sort();
  }, [entries]);

  const displayed = filter ? entries.filter((e) => e.agent_id === filter) : entries;

  return (
    <div className="flex flex-col h-full">
      <div className="px-3 py-2 border-b border-slate-800">
        <select
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
          className="text-xs bg-slate-800 border border-slate-700 text-slate-300 rounded px-2 py-1 w-full"
        >
          <option value="">All agents</option>
          {agentIds.map((id) => (
            <option key={id} value={id}>{id}</option>
          ))}
        </select>
      </div>
      <div className="flex-1 overflow-y-auto p-2 space-y-1">
        {displayed.length === 0 && (
          <div className="text-slate-600 text-xs p-2">No events yet…</div>
        )}
        {displayed.map((e) => (
          <div key={e.id} className="text-xs rounded px-2 py-1 bg-slate-900 border border-slate-800">
            <div className="flex items-center gap-2 mb-0.5">
              <span className="text-slate-500 font-mono">{e.agent_id}</span>
              <span className={`text-xs px-1 rounded ${EVENT_COLORS[e.event_type] ?? EVENT_COLORS.tick}`}>
                {e.event_type}
              </span>
            </div>
            <div className="text-slate-400">{e.message}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
