import { describe, it, expect } from "vitest";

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

describe("TaskBoard logic", () => {
  it("groups tasks by department prefix", () => {
    const tasks: TaskEntry[] = [
      { agent_id: "eng.lead", name: "Eng Lead", current_task_id: 1, task_content: "Build API" },
      { agent_id: "eng.senior", name: "Senior Eng", current_task_id: 2, task_content: "Write tests" },
      { agent_id: "sales.lead", name: "Sales Lead", current_task_id: 3, task_content: "Close deal" },
    ];
    const groups = groupByDepartment(tasks);
    expect(Object.keys(groups)).toContain("eng");
    expect(groups["eng"]).toHaveLength(2);
    expect(groups["sales"]).toHaveLength(1);
  });

  it("renders empty state for no tasks", () => {
    const tasks: TaskEntry[] = [];
    const groups = groupByDepartment(tasks);
    expect(Object.keys(groups)).toHaveLength(0);
  });
});
