"use client";

import { useEffect, useMemo, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import dynamic from "next/dynamic";
import { api } from "@/lib/api";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { CheckCircle, Square, Award, Network, Terminal as TermIcon, BookOpen, Cpu } from "lucide-react";

const TerminalEmulator = dynamic(() => import("@/components/TerminalEmulator"), { ssr: false });

interface TopoNode {
  id: string;
  hostname?: string;
  role?: string;
  x?: number;
  y?: number;
}

interface TopoLink {
  id?: string;
  source_node: string;
  source_if: string;
  target_node: string;
  target_if: string;
}

function FormattedInstructions({ content, compact = false }: { content: string; compact?: boolean }) {
  return (
    <div className={compact ? "text-xs text-slate-300 space-y-2 leading-relaxed" : "text-sm text-slate-300 space-y-3 leading-relaxed"}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          h1: ({ children }) => <h1 className="text-base font-bold text-slate-100 border-b border-slate-800 pb-1.5 mb-2">{children}</h1>,
          h2: ({ children }) => <h2 className="text-sm font-bold text-emerald-400 mt-3 mb-1.5">{children}</h2>,
          h3: ({ children }) => <h3 className="text-sm font-bold text-slate-100 bg-slate-900/90 border border-slate-800 rounded-lg px-3 py-2 mb-2">{children}</h3>,
          ol: ({ children }) => <ol className="list-decimal list-outside ml-4 space-y-2.5">{children}</ol>,
          ul: ({ children }) => <ul className="list-disc list-outside ml-4 space-y-1.5">{children}</ul>,
          li: ({ children }) => <li className="pl-1 text-slate-300">{children}</li>,
          strong: ({ children }) => <strong className="font-semibold text-emerald-300">{children}</strong>,
          code: ({ children }) => (
            <code className="px-1.5 py-0.5 mx-0.5 rounded bg-slate-950 border border-slate-700/80 text-cyan-300 font-mono text-[11px]">
              {children}
            </code>
          ),
          p: ({ children }) => <p className="text-slate-300 leading-relaxed">{children}</p>,
        }}
      >
        {content || ""}
      </ReactMarkdown>
    </div>
  );
}

export default function ActiveLabWorkspace() {
  const { sessionId } = useParams<{ sessionId: string }>();
  const router = useRouter();
  const [session, setSession] = useState<any>(null);
  const [template, setTemplate] = useState<any>(null);
  const [grading, setGrading] = useState(false);
  const [activeNode, setActiveNode] = useState<string>("R1");
  const [mountedNodes, setMountedNodes] = useState<string[]>(["R1"]);
  const [leftTab, setLeftTab] = useState<"guide" | "topology" | "ios-ref">("guide");

  useEffect(() => {
    api.get(`/labs/sessions/${sessionId}`).then(async (res) => {
      setSession(res.data);
      const tpls = await api.get("/labs/templates");
      const found = tpls.data.find((t: any) => t.id === res.data.template_id);
      setTemplate(found);
      const initialNodes: TopoNode[] = found?.topology_spec?.nodes || [];
      if (initialNodes.length > 0) {
        const firstId = initialNodes[0].id;
        setActiveNode(firstId);
        setMountedNodes([firstId]);
        setLeftTab("topology");
      }
    });
  }, [sessionId]);

  const nodes: TopoNode[] = useMemo(() => {
    if (template?.topology_spec?.nodes?.length) return template.topology_spec.nodes;
    if (template?.category === "networking") {
      return [{ id: "R1", hostname: "R1-EDGE", role: "router", x: 220, y: 120 }];
    }
    return [{ id: "node1", hostname: "cyberrange-node", role: "host", x: 220, y: 120 }];
  }, [template]);

  const links: TopoLink[] = useMemo(() => template?.topology_spec?.links || [], [template]);

  const selectNode = (nodeId: string) => {
    setActiveNode(nodeId);
    setMountedNodes((prev) => (prev.includes(nodeId) ? prev : [...prev, nodeId]));
  };

  const handleGrade = async () => {
    setGrading(true);
    try {
      const { data } = await api.post(`/labs/sessions/${sessionId}/grade`);
      setSession(data);
    } finally {
      setGrading(false);
    }
  };

  const handleStop = async () => {
    await api.post(`/labs/sessions/${sessionId}/stop`);
    router.push("/dashboard/student");
  };

  if (!session || !template) return <div className="p-10 text-slate-400">Provisioning isolated network topology...</div>;

  return (
    <div className="h-screen flex flex-col bg-slate-950 text-slate-100">
      {/* Top Control Bar */}
      <div className="h-14 border-b border-slate-800 px-6 flex items-center justify-between bg-slate-900">
        <div className="flex items-center gap-3">
          <span className="w-2.5 h-2.5 rounded-full bg-emerald-400 animate-pulse" />
          <span className="font-bold">{template.title}</span>
          <span className="text-xs px-2.5 py-0.5 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 font-semibold">
            Score: {session.score}/{template.max_points} Pts
          </span>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={handleGrade}
            disabled={grading}
            className="px-4 py-1.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-sm flex items-center gap-1.5 transition"
          >
            <CheckCircle className="w-4 h-4" />
            {grading ? "Verifying Topology..." : "Submit & Grade"}
          </button>
          <button
            onClick={handleStop}
            className="px-4 py-1.5 rounded-lg bg-red-500/20 hover:bg-red-500/30 border border-red-500/40 text-red-300 text-sm font-semibold flex items-center gap-1.5 transition"
          >
            <Square className="w-4 h-4" /> Terminate Lab
          </button>
        </div>
      </div>

      {/* Main Split Workspace */}
      <div className="flex-1 grid grid-cols-1 lg:grid-cols-12 overflow-hidden">
        {/* Left Panel: Topology Canvas + Instructions + IOS Reference */}
        <div className="lg:col-span-5 border-r border-slate-800 flex flex-col overflow-hidden bg-slate-900/40">
          <div className="flex border-b border-slate-800 bg-slate-900 px-3 pt-2 gap-1">
            <button
              onClick={() => setLeftTab("topology")}
              className={`px-3 py-2 text-xs font-semibold rounded-t-lg flex items-center gap-1.5 ${
                leftTab === "topology" ? "bg-slate-950 text-emerald-400 border-t border-x border-slate-800" : "text-slate-400 hover:text-slate-200"
              }`}
            >
              <Network className="w-3.5 h-3.5" /> Topology ({nodes.length})
            </button>
            <button
              onClick={() => setLeftTab("guide")}
              className={`px-3 py-2 text-xs font-semibold rounded-t-lg flex items-center gap-1.5 ${
                leftTab === "guide" ? "bg-slate-950 text-emerald-400 border-t border-x border-slate-800" : "text-slate-400 hover:text-slate-200"
              }`}
            >
              <BookOpen className="w-3.5 h-3.5" /> Lab Tasks
            </button>
            <button
              onClick={() => setLeftTab("ios-ref")}
              className={`px-3 py-2 text-xs font-semibold rounded-t-lg flex items-center gap-1.5 ${
                leftTab === "ios-ref" ? "bg-slate-950 text-emerald-400 border-t border-x border-slate-800" : "text-slate-400 hover:text-slate-200"
              }`}
            >
              <Cpu className="w-3.5 h-3.5" /> IOS-XE CLI Guide
            </button>
          </div>

          <div className="flex-1 overflow-y-auto p-5 space-y-5">
            {leftTab === "topology" && (
              <div className="space-y-4">
                <div className="bg-slate-950 border border-slate-800 rounded-xl p-3">
                  <div className="text-xs text-slate-400 mb-2 flex justify-between">
                    <span>Click any device to open its console CLI</span>
                    <span className="text-emerald-400 font-mono">Active: {activeNode}</span>
                  </div>
                  <svg viewBox="0 0 460 260" className="w-full h-60 bg-slate-950 rounded-lg border border-slate-900">
                    <defs>
                      <pattern id="grid" width="20" height="20" patternUnits="userSpaceOnUse">
                        <path d="M 20 0 L 0 0 0 20" fill="none" stroke="#0f172a" strokeWidth="1" />
                      </pattern>
                    </defs>
                    <rect width="460" height="260" fill="url(#grid)" />

                    {/* Links */}
                    {links.map((lk, i) => {
                      const sIdx = nodes.findIndex((n) => n.id === lk.source_node);
                      const tIdx = nodes.findIndex((n) => n.id === lk.target_node);
                      const sx = nodes[sIdx]?.x ?? 90 + sIdx * 130;
                      const sy = nodes[sIdx]?.y ?? 130;
                      const tx = nodes[tIdx]?.x ?? 90 + tIdx * 130;
                      const ty = nodes[tIdx]?.y ?? 130;
                      return (
                        <g key={i}>
                          <line x1={sx} y1={sy} x2={tx} y2={ty} stroke="#10b981" strokeWidth="2.5" strokeOpacity="0.75" />
                          <text x={(sx + tx) / 2} y={(sy + ty) / 2 - 6} fill="#94a3b8" fontSize="9" textAnchor="middle" fontFamily="monospace">
                            {lk.source_if} ↔ {lk.target_if}
                          </text>
                        </g>
                      );
                    })}

                    {/* Devices */}
                    {nodes.map((n, idx) => {
                      const cx = n.x ?? 90 + idx * 130;
                      const cy = n.y ?? 130;
                      const isSelected = activeNode === n.id;
                      const role = n.role || "router";
                      return (
                        <g key={n.id} onClick={() => selectNode(n.id)} className="cursor-pointer">
                          {role === "router" || role === "l3_switch" ? (
                            <circle
                              cx={cx}
                              cy={cy}
                              r="24"
                              fill={isSelected ? "#065f46" : "#0f172a"}
                              stroke={isSelected ? "#34d399" : "#38bdf8"}
                              strokeWidth={isSelected ? "3" : "2"}
                            />
                          ) : (
                            <rect
                              x={cx - 24}
                              y={cy - 18}
                              width="48"
                              height="36"
                              rx="6"
                              fill={isSelected ? "#065f46" : "#0f172a"}
                              stroke={isSelected ? "#34d399" : "#818cf8"}
                              strokeWidth={isSelected ? "3" : "2"}
                            />
                          )}
                          <text x={cx} y={cy + 4} fill="#f8fafc" fontSize="11" fontWeight="bold" textAnchor="middle" fontFamily="monospace">
                            {n.id}
                          </text>
                          <text x={cx} y={cy + 38} fill="#94a3b8" fontSize="10" textAnchor="middle">
                            {n.hostname || n.id} ({role})
                          </text>
                        </g>
                      );
                    })}
                  </svg>
                </div>

                {/* Compact Instructions Preview beneath Topology */}
                <div className="bg-slate-900 border border-slate-800 rounded-xl p-4">
                  <h3 className="text-xs uppercase tracking-wider text-emerald-400 font-bold mb-2">Mission Objectives</h3>
                  <FormattedInstructions content={template.instructions_md} compact />
                </div>
              </div>
            )}

            {leftTab === "guide" && (
              <div>
                <h2 className="text-xs uppercase tracking-wider text-emerald-400 font-bold mb-2">Lab Instructions</h2>
                <FormattedInstructions content={template.instructions_md} />
              </div>
            )}

            {leftTab === "ios-ref" && (
              <div className="space-y-3 text-xs font-mono text-slate-300">
                <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
                  <div className="text-emerald-400 font-bold mb-1">1. Interface & Subinterface</div>
                  <div>conf t → int Gi0/0 → ip addr 10.0.12.1 255.255.255.252 → no shut</div>
                  <div>int Gi0/0.10 → encapsulation dot1Q 10 → ip addr 192.168.10.1 255.255.255.0</div>
                </div>
                <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
                  <div className="text-emerald-400 font-bold mb-1">2. Switch VLANs & Trunks</div>
                  <div>vlan 10 → exit → int Gi0/1 → switchport mode access → switchport access vlan 10</div>
                  <div>int Gi0/2 → switchport mode trunk → switchport trunk allowed vlan 10,20</div>
                </div>
                <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
                  <div className="text-emerald-400 font-bold mb-1">3. OSPF / EIGRP / BGP</div>
                  <div>router ospf 1 → router-id 1.1.1.1 → network 10.0.0.0 0.0.255.255 area 0</div>
                  <div>router bgp 65001 → neighbor 10.0.12.2 remote-as 65002</div>
                </div>
                <div className="p-3 rounded-lg bg-slate-950 border border-slate-800">
                  <div className="text-emerald-400 font-bold mb-1">4. Verification & Save</div>
                  <div>show ip interface brief | show ip route | show ip ospf neighbor | write memory</div>
                </div>
              </div>
            )}

            {/* Grading Results */}
            {session.grading_details?.checks && (
              <div className="border-t border-slate-800 pt-4">
                <h3 className="text-sm font-bold mb-3 flex items-center gap-2">
                  <Award className="w-4 h-4 text-emerald-400" /> Auto-Grading Verification
                </h3>
                <div className="space-y-2">
                  {session.grading_details.checks.map((c: any) => (
                    <div
                      key={c.check_id}
                      className={`p-3 rounded-lg border text-xs flex justify-between items-center ${
                        c.passed
                          ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300"
                          : "bg-red-500/10 border-red-500/30 text-red-300"
                      }`}
                    >
                      <span>
                        {c.node && <strong className="mr-1.5 px-1.5 py-0.5 rounded bg-slate-900 text-slate-200">{c.node}</strong>}
                        {c.description}
                      </span>
                      <span className="font-bold">{c.passed ? `+${c.points_awarded} pts` : "Failed"}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Right Panel: Multi-Node Tabbed CLI Dock */}
        <div className="lg:col-span-7 flex flex-col h-full overflow-hidden">
          <div className="h-11 bg-slate-900 border-b border-slate-800 px-3 flex items-center gap-1.5 overflow-x-auto">
            <TermIcon className="w-4 h-4 text-emerald-400 mr-1 shrink-0" />
            {nodes.map((n) => {
              const isSelected = activeNode === n.id;
              return (
                <button
                  key={n.id}
                  onClick={() => selectNode(n.id)}
                  className={`px-3.5 py-1.5 rounded-t-lg text-xs font-mono font-bold flex items-center gap-2 transition shrink-0 ${
                    isSelected
                      ? "bg-slate-950 text-emerald-400 border-t border-x border-slate-700"
                      : "bg-slate-800/60 text-slate-400 hover:text-slate-200"
                  }`}
                >
                  <span className={`w-2 h-2 rounded-full ${isSelected ? "bg-emerald-400" : "bg-slate-500"}`} />
                  {n.id}
                </button>
              );
            })}
          </div>

          <div className="flex-1 p-3 relative overflow-hidden">
            {mountedNodes.map((nodeId) => (
              <div key={nodeId} className={activeNode === nodeId ? "w-full h-full" : "hidden"}>
                <TerminalEmulator sessionId={sessionId} node={nodeId} />
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
