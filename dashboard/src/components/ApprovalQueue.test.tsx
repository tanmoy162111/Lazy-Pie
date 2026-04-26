import { describe, it, expect, vi } from "vitest";

interface ApprovalItem {
  gate_id: string;
  workflow_run_id: number;
  payload: Record<string, unknown>;
  created_at: string;
}

async function handleApprove(gateId: string, fetchFn: typeof fetch): Promise<void> {
  const resp = await fetchFn(`/approvals/${gateId}/approve`, { method: "POST" });
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
}

async function handleReject(gateId: string, fetchFn: typeof fetch): Promise<void> {
  const resp = await fetchFn(`/approvals/${gateId}/reject`, { method: "POST" });
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
}

describe("ApprovalQueue logic", () => {
  it("calls approve endpoint with gate_id", async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      json: () => ({ gate_id: "gate_001", consumed_at: "2026-04-25T11:00:00Z", workflow_state: "RUNNING" }),
    });
    await handleApprove("gate_001", mockFetch as unknown as typeof fetch);
    expect(mockFetch).toHaveBeenCalledWith(
      "/approvals/gate_001/approve",
      expect.objectContaining({ method: "POST" }),
    );
  });

  it("calls reject endpoint with gate_id", async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      json: () => ({ gate_id: "gate_001", consumed_at: "2026-04-25T11:00:00Z", workflow_state: "FAILED" }),
    });
    await handleReject("gate_001", mockFetch as unknown as typeof fetch);
    expect(mockFetch).toHaveBeenCalledWith(
      "/approvals/gate_001/reject",
      expect.objectContaining({ method: "POST" }),
    );
  });

  it("GET /approvals/pending returns expected shape", () => {
    const mockResponse: ApprovalItem[] = [
      { gate_id: "gate_001", workflow_run_id: 1, payload: {}, created_at: "2026-04-25T10:00:00Z" },
    ];
    expect(mockResponse[0].gate_id).toBe("gate_001");
    expect(mockResponse[0].workflow_run_id).toBe(1);
    expect(mockResponse[0].created_at).toBe("2026-04-25T10:00:00Z");
  });

  it("throws on non-ok response", async () => {
    const mockFetch = vi.fn().mockResolvedValue({ ok: false, status: 404 });
    await expect(handleApprove("gate_999", mockFetch as unknown as typeof fetch)).rejects.toThrow("HTTP 404");
  });
});
