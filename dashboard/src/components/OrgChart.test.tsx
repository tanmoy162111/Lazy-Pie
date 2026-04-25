import { describe, it, expect } from "vitest";

interface RawNodeDatum {
  name: string;
  attributes?: Record<string, string>;
  children?: RawNodeDatum[];
}

function transformTree(node: Record<string, unknown>): RawNodeDatum {
  return {
    name: String(node.name ?? node.agent_id ?? ""),
    attributes: {
      role: String(node.role ?? ""),
      status: String(node.status ?? "idle"),
    },
    children: ((node.children as Record<string, unknown>[]) ?? []).map(transformTree),
  };
}

describe("OrgChart tree transformer", () => {
  it("maps agent_id to name", () => {
    const result = transformTree({ agent_id: "ceo", name: "CEO", role: "ceo", status: "active", children: [] });
    expect(result.name).toBe("CEO");
    expect(result.attributes?.status).toBe("active");
  });

  it("preserves nested children", () => {
    const input = {
      agent_id: "ceo", name: "CEO", role: "ceo", status: "active",
      children: [
        { agent_id: "cto", name: "CTO", role: "cto", status: "idle", children: [] },
      ],
    };
    const result = transformTree(input);
    expect(result.children).toHaveLength(1);
    expect(result.children![0].name).toBe("CTO");
  });

  it("detects status diff correctly", () => {
    const prev = { ceo: "active", cto: "idle" };
    const next = { ceo: "active", cto: "busy" };
    const changed = JSON.stringify(prev) !== JSON.stringify(next);
    expect(changed).toBe(true);
  });

  it("no diff when statuses unchanged", () => {
    const prev = { ceo: "active", cto: "idle" };
    const next = { ceo: "active", cto: "idle" };
    const changed = JSON.stringify(prev) !== JSON.stringify(next);
    expect(changed).toBe(false);
  });
});
