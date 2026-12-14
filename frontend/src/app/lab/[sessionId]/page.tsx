"use client";

import { TopologyCanvas, TopoNode, TopoLink } from "@/components/TopologyCanvas";
import { CertificateModal, CertificateData } from "@/components/CertificateModal";
import { PlanLimitModal } from "@/components/PlanLimitModal";

import { useEffect, useMemo, useState } from "react";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import dynamic from "next/dynamic";
import { api } from "@/lib/api";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { CheckCircle, Square, Award, Network, Terminal as TermIcon, BookOpen, Cpu, Clock, AlertTriangle } from "lucide-react";

const TerminalEmulator = dynamic(() => import("@/components/TerminalEmulator"), { ssr: false });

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
  const searchParams = useSearchParams();
  const requestedNode = searchParams.get("node");
  const [session, setSession] = useState<any>(null);
  const [template, setTemplate] = useState<any>(null);
  const [grading, setGrading] = useState(false);
  const [activeNode, setActiveNode] = useState<string>("R1");
  const [mountedNodes, setMountedNodes] = useState<string[]>(["R1"]);
  const [activeCertificate, setActiveCertificate] = useState<CertificateData | null>(null);
  const [leftTab, setLeftTab] = useState<"guide" | "topology" | "ios-ref">("guide");
  const [remainingSeconds, setRemainingSeconds] = useState<number | null>(null);
  const [quotaTotalMinutes, setQuotaTotalMinutes] = useState<number>(15);
  const [isUnlimitedQuota, setIsUnlimitedQuota] = useState<boolean>(false);
  const [tierName, setTierName] = useState<string>("Explorer");
  const [quotaBanner, setQuotaBanner] = useState<{ level: "info" | "warn" | "critical"; text: string } | null>(null);
  const [dismissedMilestones, setDismissedMilestones] = useState<Record<string, boolean>>({});
  const [quotaExpiredModal, setQuotaExpiredModal] = useState<string | null>(null);

  useEffect(() => {
    api.get(`/labs/sessions/${sessionId}`).then(async (res) => {
      setSession(res.data);
      if (res.data?.grading_details?.certificate) {
        setActiveCertificate(res.data.grading_details.certificate);
      }
      const tpls = await api.get("/labs/templates");
      const found = tpls.data.find((t: any) => t.id === res.data.template_id);
      setTemplate(found);
      const initialNodes: TopoNode[] = found?.topology_spec?.nodes || [];
      if (requestedNode) {
        const matched = initialNodes.find(
          (n) =>
            n.id.toLowerCase() === requestedNode.toLowerCase() ||
            (n.hostname || "").toLowerCase() === requestedNode.toLowerCase()
        );
        const targetId = matched ? matched.id : requestedNode;
        setActiveNode(targetId);
        setMountedNodes([targetId]);
        setLeftTab("topology");
      } else if (initialNodes.length > 0) {
        const firstId = initialNodes[0].id;
        setActiveNode(firstId);
        setMountedNodes([firstId]);
        setLeftTab("topology");
      }
    });
  }, [sessionId]);

  useEffect(() => {
    let cancelled = false;
    const syncQuota = () => {
      api.get("/billing/plans")
        .then((res) => {
          if (cancelled) return;
          const ent = res.data?.entitlement;
          if (!ent) return;
          setTierName(ent.tier_name || "Explorer");
          if (ent.is_unlimited) {
            setIsUnlimitedQuota(true);
            setRemainingSeconds(null);
            return;
          }
          setIsUnlimitedQuota(false);
          setQuotaTotalMinutes(Math.max(1, Number(ent.quota_minutes) || 15));
          const secs = Math.max(0, Math.round((Number(ent.remaining_minutes) || 0) * 60));
          setRemainingSeconds(secs);
        })
        .catch(() => {});
    };
    syncQuota();
    const poll = setInterval(syncQuota, 20000);
    return () => {
      cancelled = true;
      clearInterval(poll);
    };
  }, [sessionId]);

  useEffect(() => {
    if (isUnlimitedQuota || remainingSeconds === null) return;
    if (remainingSeconds <= 0) {
      api.post(`/labs/sessions/${sessionId}/stop`).catch(() => {});
      setQuotaExpiredModal(
        `Your ${tierName} sandbox preview has reached its limit. Upgrade your plan to unlock extended multi-node lab environments.`
      );
      return;
    }

    const totalSecs = Math.max(60, quotaTotalMinutes * 60);
    const pctRemaining = (remainingSeconds / totalSecs) * 100;
    if (pctRemaining <= 5 && !dismissedMilestones["95pct"]) {
      setQuotaBanner({
        level: "critical",
        text: `Final Sandbox Warning: Your ${tierName} trial lab session is nearing completion. Save your work now or upgrade to continue seamlessly.`,
      });
    } else if (pctRemaining <= 20 && pctRemaining > 5 && !dismissedMilestones["80pct"]) {
      setQuotaBanner({
        level: "warn",
        text: `Sandbox Preview Notice: You have used most of your ${tierName} trial lab allowance. Upgrade anytime for extended multi-node lab sessions.`,
      });
    }

    const tick = setTimeout(() => {
      setRemainingSeconds((prev) => (prev !== null && prev > 0 ? prev - 1 : 0));
    }, 1000);
    return () => clearTimeout(tick);
  }, [remainingSeconds, quotaTotalMinutes, isUnlimitedQuota, tierName, dismissedMilestones, sessionId]);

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
    <div className="h-[calc(100vh-56px)] overflow-hidden flex flex-col bg-slate-950 text-slate-100">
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
          {false && !isUnlimitedQuota && remainingSeconds !== null && (
            <span
              className={`text-xs px-2.5 py-1 rounded-full border font-mono font-semibold flex items-center gap-1.5 ${
                remainingSeconds <= 60
                  ? "bg-red-500/20 border-red-500/50 text-red-200 animate-pulse"
                  : remainingSeconds <= 300
                  ? "bg-amber-500/20 border-amber-500/40 text-amber-200"
                  : "bg-slate-800 border-slate-700 text-slate-300"
              }`}
            >
              <Clock className="w-3.5 h-3.5" />
              {remainingSeconds <= 60
                ? `${remainingSeconds}s left`
                : `${Math.ceil(remainingSeconds / 60)}m quota left`}
            </span>
          )}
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

      {quotaBanner && (
        <div
          className={`fixed bottom-5 right-5 z-50 max-w-md w-[calc(100vw-2.5rem)] rounded-2xl border p-4 shadow-2xl backdrop-blur-md transition-all ${
            quotaBanner.level === "critical"
              ? "bg-red-950/95 border-red-500/60 text-red-100"
              : "bg-slate-900/95 border-amber-500/50 text-slate-100"
          }`}
        >
          <div className="flex items-start gap-3">
            <div
              className={`w-9 h-9 rounded-xl flex items-center justify-center shrink-0 border ${
                quotaBanner.level === "critical"
                  ? "bg-red-500/20 border-red-500/40 text-red-300"
                  : "bg-amber-500/15 border-amber-500/35 text-amber-300"
              }`}
            >
              <AlertTriangle className="w-4 h-4" />
            </div>
            <div className="flex-1 min-w-0 space-y-2.5">
              <div className="text-[11px] font-bold uppercase tracking-wider text-amber-400">
                {quotaBanner.level === "critical" ? "Workspace Session Notice" : "Plan Allowance Reminder"}
              </div>
              <p className="text-xs leading-relaxed text-slate-200">{quotaBanner.text}</p>
              <div className="flex items-center gap-2 pt-0.5">
                <button
                  onClick={() => router.push("/pricing")}
                  className="px-3.5 py-1.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs transition"
                >
                  Upgrade Plan
                </button>
                <button
                  onClick={() => {
                    const key = quotaBanner.level === "critical" ? "95pct" : "80pct";
                    setDismissedMilestones((prev) => ({ ...prev, [key]: true }));
                    setQuotaBanner(null);
                  }}
                  className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-medium transition"
                >
                  Dismiss
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      <PlanLimitModal message={quotaExpiredModal} onClose={() => setQuotaExpiredModal(null)} />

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
                    <span>Hover any device for interfaces • Click any device to open CLI</span>
                    <span className="text-emerald-400 font-mono">Active: {activeNode}</span>
                  </div>
                  <TopologyCanvas
                    nodes={nodes}
                    links={links}
                    activeNodeId={activeNode}
                    onSelectNode={selectNode}
                    heightClass="h-64"
                  />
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
                <div className="flex items-center justify-between mb-3">
                  <h3 className="text-sm font-bold flex items-center gap-2">
                    <Award className="w-4 h-4 text-emerald-400" /> Auto-Grading Verification
                  </h3>
                  {session.grading_details?.certificate && (
                    <button
                      onClick={() => setActiveCertificate(session.grading_details.certificate)}
                      className="px-3 py-1 rounded-lg bg-amber-500/20 border border-amber-400/50 text-amber-300 hover:bg-amber-500/30 text-xs font-bold flex items-center gap-1.5"
                    >
                      <Award className="w-3.5 h-3.5" /> View Certificate
                    </button>
                  )}
                </div>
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
      {activeCertificate && (
        <CertificateModal cert={activeCertificate} onClose={() => setActiveCertificate(null)} />
      )}
    </div>
  );
}
