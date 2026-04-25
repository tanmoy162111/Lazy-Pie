import { useEffect, useState } from "react";

interface CompanyStatus {
  total_agents: number;
  active_count: number;
  directives_today: number;
}

export default function SummaryCard() {
  const [stats, setStats] = useState<CompanyStatus | null>(null);

  useEffect(() => {
    const fetch_ = () =>
      fetch("/api/agents/company/status")
        .then((r) => r.json())
        .then(setStats)
        .catch(() => {});
    fetch_();
    const id = setInterval(fetch_, 10000);
    return () => clearInterval(id);
  }, []);

  return (
    <div className="px-3 py-2 border-b border-slate-800 grid grid-cols-3 gap-2 text-center">
      {[
        { label: "Agents", value: stats?.total_agents },
        { label: "Active", value: stats?.active_count },
        { label: "Today", value: stats?.directives_today },
      ].map(({ label, value }) => (
        <div key={label}>
          <div className="text-lg font-bold text-slate-200">{value ?? "—"}</div>
          <div className="text-xs text-slate-500">{label}</div>
        </div>
      ))}
    </div>
  );
}
