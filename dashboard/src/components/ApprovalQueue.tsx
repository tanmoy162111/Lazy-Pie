import { useEffect, useState, useCallback } from "react";

interface Directive {
  id: number;
  content: string;
  status: string;
}

type Toast = { id: number; message: string; type: "success" | "error" };

export default function ApprovalQueue() {
  const [directives, setDirectives] = useState<Directive[]>([]);
  const [toasts, setToasts] = useState<Toast[]>([]);

  const fetchPending = useCallback(() => {
    fetch("/api/directives?status=pending_approval")
      .then((r) => r.json())
      .then((data) => setDirectives(Array.isArray(data) ? data : []))
      .catch(() => {});
  }, []);

  useEffect(() => {
    fetchPending();
    const id = setInterval(fetchPending, 10000);
    return () => clearInterval(id);
  }, [fetchPending]);

  const addToast = (message: string, type: "success" | "error") => {
    const id = Date.now();
    setToasts((prev) => [...prev, { id, message, type }]);
    setTimeout(() => setToasts((prev) => prev.filter((t) => t.id !== id)), 3000);
  };

  const handleDecision = async (directiveId: number, approved: boolean) => {
    try {
      const resp = await fetch(`/api/directives/${directiveId}/approve`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ approved }),
      });
      if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
      setDirectives((prev) => prev.filter((d) => d.id !== directiveId));
      addToast(approved ? "Directive approved" : "Directive rejected", "success");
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
        {directives.length === 0 && (
          <div className="text-slate-600 text-xs p-2">No pending approvals</div>
        )}
        {directives.map((d) => (
          <div key={d.id} className="bg-slate-900 border border-slate-800 rounded p-2 text-xs">
            <div className="text-slate-300 mb-2">{d.content}</div>
            <div className="flex gap-2">
              <button
                onClick={() => handleDecision(d.id, true)}
                className="flex-1 bg-green-800 hover:bg-green-700 text-green-200 rounded px-2 py-1"
              >
                Approve
              </button>
              <button
                onClick={() => handleDecision(d.id, false)}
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
