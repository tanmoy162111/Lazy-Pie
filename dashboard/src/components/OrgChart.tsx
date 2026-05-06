import { useEffect, useState, useCallback, useRef } from "react";
import Tree from "react-d3-tree";
import type { RawNodeDatum } from "react-d3-tree";
import { useSSE } from "../hooks/useSSE";

interface AgentNode {
  agent_id: string;
  name: string;
  role: string;
  status: string;
  current_task_id: string | null;
  children?: AgentNode[];
}

interface StatusMap {
  [agent_id: string]: string;
}

function transformTree(node: AgentNode): RawNodeDatum {
  return {
    name: node.name,
    attributes: {
      role: node.role,
      status: node.status,
      agent_id: node.agent_id,
    },
    children: (node.children ?? []).map(transformTree),
  };
}

const STATUS_COLORS: Record<string, string> = {
  active: "#22c55e",
  busy: "#f59e0b",
  idle: "#64748b",
  error: "#ef4444",
};

function AgentNodeCard({ nodeDatum }: { nodeDatum: RawNodeDatum }) {
  const status = String(nodeDatum.attributes?.status ?? "idle");
  const color = STATUS_COLORS[status] ?? STATUS_COLORS.idle;
  return (
    <g>
      <rect x="-60" y="-25" width="120" height="50" rx="6" fill="#1e293b" stroke={color} strokeWidth="1.5" />
      <text textAnchor="middle" y="-8" fill="#e2e8f0" fontSize="11" fontWeight="600">
        {nodeDatum.name}
      </text>
      <text textAnchor="middle" y="8" fill="#94a3b8" fontSize="9">
        {String(nodeDatum.attributes?.role ?? "")}
      </text>
      <circle cx="48" cy="-16" r="5" fill={color} />
    </g>
  );
}

export default function OrgChart() {
  const [treeData, setTreeData] = useState<RawNodeDatum | null>(null);
  const [dataKey, setDataKey] = useState(0);
  const rawTreeRef = useRef<AgentNode | null>(null);
  const statusMapRef = useRef<StatusMap>({});

  useEffect(() => {
    fetch("/api/agents/tree")
      .then((r) => r.json())
      .then((data: AgentNode) => {
        if (data) {
          rawTreeRef.current = data;
          setTreeData(transformTree(data));
        }
      })
      .catch((error: unknown) => {
        console.error("Failed to load org chart", error);
      });
  }, []);

  const handleSSE = useCallback((data: string) => {
    try {
      const agents: { agent_id: string; status: string }[] = JSON.parse(data);
      const newMap: StatusMap = {};
      agents.forEach((a) => { newMap[a.agent_id] = a.status; });
      const changed = JSON.stringify(statusMapRef.current) !== JSON.stringify(newMap);
      if (changed && rawTreeRef.current) {
        function applyStatus(node: AgentNode): AgentNode {
          return {
            ...node,
            status: newMap[node.agent_id] ?? node.status,
            children: (node.children ?? []).map(applyStatus),
          };
        }
        statusMapRef.current = newMap;
        rawTreeRef.current = applyStatus(rawTreeRef.current);
        setTreeData(transformTree(rawTreeRef.current));
        setDataKey((k) => k + 1);
      }
    } catch (error: unknown) {
      console.error("Failed to parse agent status event", error);
    }
  }, []);

  useSSE("/api/stream/agents", handleSSE);

  if (!treeData) {
    return (
      <div className="flex items-center justify-center h-full text-slate-500 text-sm">
        Loading org chart…
      </div>
    );
  }

  return (
    <div className="h-full w-full">
      <Tree
        key={dataKey}
        data={treeData}
        orientation="vertical"
        renderCustomNodeElement={({ nodeDatum }) => <AgentNodeCard nodeDatum={nodeDatum} />}
        pathFunc="straight"
        zoom={0.7}
        translate={{ x: 400, y: 60 }}
        separation={{ siblings: 2, nonSiblings: 2.5 }}
      />
    </div>
  );
}
