import { describe, it, expect } from "vitest";

interface LogEntry {
  id: number;
  agent_id: string;
  event_type: string;
  message: string;
  timestamp: string;
}

function addEntry(entries: LogEntry[], newEntry: LogEntry, cap = 100): LogEntry[] {
  return [newEntry, ...entries].slice(0, cap);
}

function filterByAgent(entries: LogEntry[], agentId: string): LogEntry[] {
  if (!agentId) return entries;
  return entries.filter((e) => e.agent_id === agentId);
}

describe("ActivityLog logic", () => {
  it("prepends new entry to list", () => {
    const existing: LogEntry[] = [{ id: 1, agent_id: "ceo", event_type: "tick", message: "e1", timestamp: "" }];
    const newEntry: LogEntry = { id: 2, agent_id: "cto", event_type: "state_change", message: "busy", timestamp: "" };
    const result = addEntry(existing, newEntry);
    expect(result[0].id).toBe(2);
  });

  it("caps at 100 entries", () => {
    const entries: LogEntry[] = Array.from({ length: 100 }, (_, i) => ({
      id: i + 1, agent_id: "ceo", event_type: "tick", message: `e${i}`, timestamp: "",
    }));
    const newEntry: LogEntry = { id: 101, agent_id: "ceo", event_type: "tick", message: "new", timestamp: "" };
    const result = addEntry(entries, newEntry);
    expect(result).toHaveLength(100);
    expect(result[0].id).toBe(101);
  });

  it("filters by agent_id", () => {
    const entries: LogEntry[] = [
      { id: 1, agent_id: "ceo", event_type: "tick", message: "e1", timestamp: "" },
      { id: 2, agent_id: "cto", event_type: "tick", message: "e2", timestamp: "" },
    ];
    expect(filterByAgent(entries, "ceo")).toHaveLength(1);
    expect(filterByAgent(entries, "")).toHaveLength(2);
  });
});
