import { useEffect, useState, useCallback } from "react";

interface TaskEntry {
  agent_id: string;
  name: string;
  current_task_id: number | null;
  task_content?: string;
  task_status?: string;
}

function groupByDepartment(tasks: TaskEntry[]): Record<string, TaskEntry[]> {
  const result: Record<string, TaskEntry[]> = {};
  tasks.forEach((t) => {
    const dept = t.agent_id.split(".")[0] ?? "unknown";
    if (!result[dept]) result[dept] = [];
    result[dept].push(t);
  });
  return result;
}

const STATUS_STYLE: Record<string, string> = {
  pending: "bg-amber-900 text-amber-300",
  in_progress: "bg-blue-900 text-blue-300",
  completed: "bg-green-900 text-green-300",
};

export default function TaskBoard() {
  const [tasks, setTasks] = useState<TaskEntry[]>([]);

  const fetchTasks = useCallback(() => {
    fetch("/api/agents/tasks")
      .then((r) => r.json())
      .then((data: TaskEntry[]) => setTasks(Array.isArray(data) ? data : []))
      .catch(() => {});
  }, []);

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
            <div key={t.agent_id} className="bg-slate-900 border border-slate-800 rounded p-2 mb-1 text-xs">
              <div className="flex items-center justify-between mb-0.5">
                <span className="text-slate-300 font-medium">{t.name}</span>
                {t.task_status && (
                  <span className={`px-1 rounded text-xs ${STATUS_STYLE[t.task_status] ?? STATUS_STYLE.pending}`}>
                    {t.task_status}
                  </span>
                )}
              </div>
              <div className="text-slate-500 truncate">{t.task_content ?? "—"}</div>
            </div>
          ))}
        </div>
      ))}
    </div>
  );
}
