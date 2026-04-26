import { useEffect, useState, useCallback } from "react";

interface TaskEntry {
  id: number;
  workflow_run_id: number;
  task_name: string;
  assignee_id: string;
  state: string;
  attempt_number: number;
  started_at?: string | null;
  completed_at?: string | null;
}

interface TaskBoardProps {
  activeWorkflowId?: number;
}

function groupByDepartment(tasks: TaskEntry[]): Record<string, TaskEntry[]> {
  const result: Record<string, TaskEntry[]> = {};
  tasks.forEach((t) => {
    const dept = t.assignee_id.split(".")[0] ?? "unknown";
    if (!result[dept]) result[dept] = [];
    result[dept].push(t);
  });
  return result;
}

const stateColor: Record<string, string> = {
  PENDING: "bg-gray-100 text-gray-700",
  RUNNING: "bg-blue-100 text-blue-700",
  COMPLETED: "bg-green-100 text-green-700",
  FAILED: "bg-red-100 text-red-700",
  RETRY: "bg-yellow-100 text-yellow-700",
};

// Legacy status style kept for backward compat
const STATUS_STYLE: Record<string, string> = {
  pending: "bg-amber-900 text-amber-300",
  in_progress: "bg-blue-900 text-blue-300",
  completed: "bg-green-900 text-green-300",
};

export default function TaskBoard({ activeWorkflowId }: TaskBoardProps) {
  const [tasks, setTasks] = useState<TaskEntry[]>([]);

  const fetchTasks = useCallback(() => {
    const url = activeWorkflowId
      ? `/tasks?workflow_id=${activeWorkflowId}`
      : `/tasks`;
    fetch(url)
      .then((r) => r.json())
      .then((data: TaskEntry[]) => setTasks(Array.isArray(data) ? data : []))
      .catch(() => {});
  }, [activeWorkflowId]);

  useEffect(() => {
    fetchTasks();
    const id = setInterval(fetchTasks, 5000);
    return () => clearInterval(id);
  }, [fetchTasks]);

  const groups = groupByDepartment(tasks);

  if (tasks.length === 0) {
    return (
      <div className="flex items-center justify-center h-full text-slate-600 text-xs">
        No active tasks
      </div>
    );
  }

  return (
    <div className="overflow-y-auto h-full p-2 space-y-2">
      {Object.entries(groups).map(([dept, items]) => (
        <div key={dept}>
          <div className="text-xs text-slate-500 uppercase font-semibold mb-1">{dept}</div>
          {items.map((t) => (
            <div key={t.id} className="bg-slate-900 border border-slate-800 rounded p-2 mb-1 text-xs">
              <div className="flex items-center justify-between mb-0.5">
                <span className="text-slate-300 font-medium">{t.task_name}</span>
                {t.state && (
                  <span
                    className={`px-1 rounded text-xs ${
                      stateColor[t.state] ?? STATUS_STYLE[t.state.toLowerCase()] ?? "bg-slate-800 text-slate-400"
                    }`}
                  >
                    {t.state}
                  </span>
                )}
              </div>
              <div className="text-slate-500 truncate">{t.assignee_id}</div>
            </div>
          ))}
        </div>
      ))}
    </div>
  );
}
