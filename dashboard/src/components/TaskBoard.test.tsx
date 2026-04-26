import { describe, it, expect } from "vitest";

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

function groupByDepartment(tasks: TaskEntry[]): Record<string, TaskEntry[]> {
  const result: Record<string, TaskEntry[]> = {};
  tasks.forEach((t) => {
    const dept = t.assignee_id.split(".")[0] ?? "unknown";
    if (!result[dept]) result[dept] = [];
    result[dept].push(t);
  });
  return result;
}

describe("TaskBoard logic", () => {
  it("groups tasks by department prefix", () => {
    const tasks: TaskEntry[] = [
      { id: 1, workflow_run_id: 1, task_name: "step1", assignee_id: "eng.lead", state: "RUNNING", attempt_number: 0 },
      { id: 2, workflow_run_id: 1, task_name: "step2", assignee_id: "eng.senior", state: "PENDING", attempt_number: 0 },
      { id: 3, workflow_run_id: 1, task_name: "step3", assignee_id: "sales.lead", state: "COMPLETED", attempt_number: 1 },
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

  it("handles FAILED and RETRY states", () => {
    const tasks: TaskEntry[] = [
      { id: 4, workflow_run_id: 2, task_name: "step1", assignee_id: "analyst", state: "FAILED", attempt_number: 1 },
      { id: 5, workflow_run_id: 2, task_name: "step1", assignee_id: "analyst", state: "RETRY", attempt_number: 2 },
    ];
    const groups = groupByDepartment(tasks);
    expect(groups["analyst"]).toHaveLength(2);
    expect(groups["analyst"][0].state).toBe("FAILED");
    expect(groups["analyst"][1].state).toBe("RETRY");
  });
});
