import { useEffect, useRef, useState, useCallback } from "react";

interface ApprovalItem {
  gate_id: string;
  workflow_run_id: number;
  payload: Record<string, unknown>;
  created_at: string;
}

type Toast = { id: number; message: string; type: "success" | "error" };

export default function ApprovalQueue() {
  const [items, setItems] = useState<ApprovalItem[]>([]);
  const [toasts, setToasts] = useState<Toast[]>([]);
  const nextToastId = useRef(0);

  const fetchPending = useCallback(() => {
    fetch("/approvals/pending")
      .then((r) => r.json())
      .then((data) => setItems(Array.isArray(data) ? data : []))
      .catch((error: unknown) => {
        console.error("Failed to load pending approvals", error);
      });
  }, []);

  useEffect(() => {
    fetchPending();
    const id = setInterval(fetchPending, 10000);
    return () => clearInterval(id);
  }, [fetchPending]);

  const addToast = (message: string, type: "success" | "error") => {
    nextToastId.current += 1;
    const id = nextToastId.current;
    setToasts((prev) => [...prev, { id, message, type }]);
    setTimeout(() => setToasts((prev) => prev.filter((t) => t.id !== id)), 3000);
  };

  const handleApprove = async (gateId: string) => {
    try {
      const resp = await fetch(`/approvals/${gateId}/approve`, { method: "POST" });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      fetchPending();
      addToast("Approved", "success");
    } catch (err) {
      addToast(`Failed: ${String(err)}`, "error");
    }
  };

  const handleReject = async (gateId: string) => {
    try {
      const resp = await fetch(`/approvals/${gateId}/reject`, { method: "POST" });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      fetchPending();
      addToast("Rejected", "success");
    } catch (err) {
      addToast(`Failed: ${String(err)}`, "error");
    }
  };

  return (
    <div className="flex flex-col h-full relative">
      <div className="p-2 border-b border-slate-800 text-xs font-semibold text-slate-400 uppercase tracking-wider">
        Pending Approval
      </div>
      <div className="flex-1 overflow-y-auto p-2 space-y-2">
        {items.length === 0 && (
          <div className="text-slate-600 text-xs p-2">No pending approvals</div>
        )}
        {items.map((item) => (
          <div key={item.gate_id} className="bg-slate-900 border border-slate-800 rounded p-2 text-xs">
            <div className="text-slate-300 mb-1 font-mono">{item.gate_id}</div>
            <div className="text-slate-500 mb-2 truncate">
              {Object.keys(item.payload).length > 0
                ? JSON.stringify(item.payload)
                : `Workflow run ${item.workflow_run_id}`}
            </div>
            <div className="flex gap-2">
              <button
                onClick={() => handleApprove(item.gate_id)}
                className="flex-1 bg-green-800 hover:bg-green-700 text-green-200 rounded px-2 py-1"
              >
                Approve
              </button>
              <button
                onClick={() => handleReject(item.gate_id)}
                className="flex-1 bg-red-900 hover:bg-red-800 text-red-200 rounded px-2 py-1"
              >
                Reject
              </button>
            </div>
          </div>
        ))}
      </div>
      <div className="absolute bottom-2 left-2 right-2 space-y-1 pointer-events-none">
        {toasts.map((t) => (
          <div
            key={t.id}
            className={`text-xs px-3 py-2 rounded ${
              t.type === "success" ? "bg-green-900 text-green-200" : "bg-red-900 text-red-200"
            }`}
          >
            {t.message}
          </div>
        ))}
      </div>
    </div>
  );
}
