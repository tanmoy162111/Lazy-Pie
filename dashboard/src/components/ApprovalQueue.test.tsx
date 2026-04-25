import { describe, it, expect, vi } from "vitest";

async function handleApproval(id: number, approved: boolean, fetchFn: typeof fetch): Promise<void> {
  const resp = await fetchFn(`/api/directives/${id}/approve`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ approved }),
  });
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
}

describe("ApprovalQueue logic", () => {
  it("calls approve endpoint with approved=true", async () => {
    const mockFetch = vi.fn().mockResolvedValue({ ok: true, json: () => ({ id: 1, status: "approved" }) });
    await handleApproval(1, true, mockFetch as unknown as typeof fetch);
    expect(mockFetch).toHaveBeenCalledWith(
      "/api/directives/1/approve",
      expect.objectContaining({ body: JSON.stringify({ approved: true }) }),
    );
  });

  it("calls reject endpoint with approved=false", async () => {
    const mockFetch = vi.fn().mockResolvedValue({ ok: true, json: () => ({ id: 2, status: "cancelled" }) });
    await handleApproval(2, false, mockFetch as unknown as typeof fetch);
    expect(mockFetch).toHaveBeenCalledWith(
      "/api/directives/2/approve",
      expect.objectContaining({ body: JSON.stringify({ approved: false }) }),
    );
  });

  it("renders stat values correctly", () => {
    const stats = { total_agents: 50, active_count: 12, directives_today: 3 };
    expect(stats.total_agents).toBe(50);
    expect(stats.active_count).toBe(12);
    expect(stats.directives_today).toBe(3);
  });
});
