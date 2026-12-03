"use client";

import React, { useMemo, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { motion, AnimatePresence } from "framer-motion";
import ReactFlow, {
  Background,
  Controls,
  MarkerType,
  type Edge,
  type Node,
} from "reactflow";
import "reactflow/dist/style.css";
import {
  AlertTriangle,
  BookOpen,
  Briefcase,
  ChevronDown,
  Globe,
  Layers,
  Play,
  Terminal,
  Wrench,
} from "lucide-react";

export type AcademyCardKind =
  | "CONCEPT"
  | "EXAM_ALERT"
  | "TROUBLESHOOTING"
  | "REAL_WORLD"
  | "CAREER"
  | "LAB";

export interface LessonSectionInput {
  id: string;
  section_type?: string;
  title: string;
  content_markdown?: string;
  diagrams_json?: Array<Record<string, any>>;
  cli_examples_json?: Array<Record<string, any>>;
  display_order?: number;
}

export interface AcademyRenderingEngineProps {
  lessonSlug?: string;
  lessonTitle?: string;
  sections: LessonSectionInput[];
}

function resolveCardKind(section: LessonSectionInput): AcademyCardKind {
  const rawType = (section.section_type || "").toUpperCase();
  const hay = `${rawType} ${section.title} ${(section.content_markdown || "").slice(0, 240)}`.toLowerCase();

  if (rawType.includes("EXAM") || hay.includes("exam alert") || hay.includes("exam trap") || hay.includes("ccna relevance")) {
    return "EXAM_ALERT";
  }
  if (hay.includes("troubleshoot") || hay.includes("fault") || hay.includes("mismatch") || hay.includes("drop")) {
    return "TROUBLESHOOTING";
  }
  if (hay.includes("real-world") || hay.includes("real world") || hay.includes("enterprise example") || hay.includes("production")) {
    return "REAL_WORLD";
  }
  if (hay.includes("career") || hay.includes("interview") || hay.includes("noc ") || hay.includes("architect")) {
    return "CAREER";
  }
  if (rawType.includes("CLI") || rawType.includes("LAB") || (section.cli_examples_json && section.cli_examples_json.length > 0)) {
    return "LAB";
  }
  return "CONCEPT";
}

const CARD_STYLES: Record<
  AcademyCardKind,
  {
    label: string;
    badgeClass: string;
    borderClass: string;
    glowClass: string;
    Icon: React.ComponentType<{ className?: string }>;
  }
> = {
  CONCEPT: {
    label: "Concept Card",
    badgeClass: "bg-cyan-500/15 text-cyan-300 border-cyan-500/30",
    borderClass: "border-cyan-500/25 hover:border-cyan-400/50",
    glowClass: "from-cyan-950/25 via-slate-900/90 to-slate-950",
    Icon: BookOpen,
  },
  EXAM_ALERT: {
    label: "Exam Alert Card",
    badgeClass: "bg-amber-500/15 text-amber-300 border-amber-500/40",
    borderClass: "border-amber-500/35 hover:border-amber-400/60",
    glowClass: "from-amber-950/25 via-slate-900/90 to-slate-950",
    Icon: AlertTriangle,
  },
  TROUBLESHOOTING: {
    label: "Troubleshooting Card",
    badgeClass: "bg-rose-500/15 text-rose-300 border-rose-500/35",
    borderClass: "border-rose-500/30 hover:border-rose-400/60",
    glowClass: "from-rose-950/25 via-slate-900/90 to-slate-950",
    Icon: Wrench,
  },
  REAL_WORLD: {
    label: "Real World Card",
    badgeClass: "bg-emerald-500/15 text-emerald-300 border-emerald-500/35",
    borderClass: "border-emerald-500/30 hover:border-emerald-400/60",
    glowClass: "from-emerald-950/25 via-slate-900/90 to-slate-950",
    Icon: Globe,
  },
  CAREER: {
    label: "Career Card",
    badgeClass: "bg-violet-500/15 text-violet-300 border-violet-500/35",
    borderClass: "border-violet-500/30 hover:border-violet-400/60",
    glowClass: "from-violet-950/25 via-slate-900/90 to-slate-950",
    Icon: Briefcase,
  },
  LAB: {
    label: "Lab Card",
    badgeClass: "bg-indigo-500/15 text-indigo-300 border-indigo-500/35",
    borderClass: "border-indigo-500/30 hover:border-indigo-400/60",
    glowClass: "from-indigo-950/25 via-slate-900/90 to-slate-950",
    Icon: Terminal,
  },
};

function InteractivePacketFlowDiagram({ lessonSlug }: { lessonSlug?: string }) {
  const [step, setStep] = useState<number>(0);

  const flowSteps = useMemo(() => {
    const s = (lessonSlug || "").toLowerCase();
    if (s.includes("broadcast") || s.includes("flood")) {
      return [
        "1. Ingress: PC1 sends ARP/Broadcast (Dst: FF:FF:FF:FF:FF:FF) into SW1 Fa0/1.",
        "2. MAC Learning: SW1 records PC1 MAC on Fa0/1 in CAM table (VLAN 10).",
        "3. Flooding: SW1 replicates frame out Fa0/2, Fa0/3, and Gi0/1 (excludes Fa0/1).",
        "4. Boundary: Broadcast stops at Router R1 Gi0/0 unless routed/forwarded.",
      ];
    }
    if (s.includes("collision")) {
      return [
        "1. Hub (L1): All attached hosts share one collision domain; simultaneous frames collide.",
        "2. Jam Signal: Colliding stations send a 32-bit jam signal and back off randomly.",
        "3. Switch (L2): Each full-duplex switch port is an isolated collision domain.",
      ];
    }
    return [
      "1. Frame Encapsulation: PC1 builds Ethernet II frame (Src MAC, Dst MAC, EtherType 0x0800, FCS).",
      "2. Switch Learning: SW1 inspects Src MAC on Fa0/1 and updates CAM table.",
      "3. Forwarding Decision: Known unicast exits target port; unknown unicast floods VLAN.",
    ];
  }, [lessonSlug]);

  const nodes: Node[] = useMemo(
    () => [
      {
        id: "pc1",
        position: { x: 20, y: 40 },
        data: { label: "PC1 (Fa0/1)\n00:11:11:11:11:01" },
        style: {
          background: "#0f172a",
          color: "#67e8f9",
          border: step >= 0 ? "2px solid #22d3ee" : "1px solid #334155",
          borderRadius: 10,
          padding: 8,
          fontSize: 11,
          fontWeight: 700,
        },
      },
      {
        id: "sw1",
        position: { x: 230, y: 40 },
        data: { label: "SW1 (L2 Switch)\nCAM + FCS Check" },
        style: {
          background: "#0f172a",
          color: "#6ee7b7",
          border: step >= 1 ? "2px solid #10b981" : "1px solid #334155",
          borderRadius: 10,
          padding: 8,
          fontSize: 11,
          fontWeight: 700,
        },
      },
      {
        id: "pc2",
        position: { x: 450, y: 10 },
        data: { label: "PC2 (Fa0/2)\nTarget Host" },
        style: {
          background: "#0f172a",
          color: "#fde68a",
          border: step >= 2 ? "2px solid #fbbf24" : "1px solid #334155",
          borderRadius: 10,
          padding: 8,
          fontSize: 11,
          fontWeight: 700,
        },
      },
      {
        id: "r1",
        position: { x: 450, y: 95 },
        data: { label: "R1 (Gi0/0)\nL3 Broadcast Edge" },
        style: {
          background: "#0f172a",
          color: "#c4b5fd",
          border: step >= 2 ? "2px solid #a78bfa" : "1px solid #334155",
          borderRadius: 10,
          padding: 8,
          fontSize: 11,
          fontWeight: 700,
        },
      },
    ],
    [step]
  );

  const edges: Edge[] = useMemo(
    () => [
      {
        id: "e1",
        source: "pc1",
        target: "sw1",
        animated: true,
        label: "Step 1–2: Frame In",
        markerEnd: { type: MarkerType.ArrowClosed },
        style: { stroke: "#10b981", strokeWidth: 2 },
      },
      {
        id: "e2",
        source: "sw1",
        target: "pc2",
        animated: step >= 2,
        label: "Forward / Flood",
        markerEnd: { type: MarkerType.ArrowClosed },
        style: { stroke: "#22d3ee", strokeWidth: 2 },
      },
      {
        id: "e3",
        source: "sw1",
        target: "r1",
        animated: step >= 2,
        label: "Uplink / L3 Edge",
        markerEnd: { type: MarkerType.ArrowClosed },
        style: { stroke: "#a78bfa", strokeWidth: 2 },
      },
    ],
    [step]
  );

  return (
    <div className="rounded-2xl border border-cyan-500/30 bg-slate-950/95 p-4 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Layers className="w-4 h-4 text-cyan-400" />
          <span className="text-xs font-bold uppercase tracking-wider text-cyan-300">
            Interactive Topology &amp; Packet Journey (ReactFlow)
          </span>
        </div>
        <button
          type="button"
          onClick={() => setStep((prev) => (prev + 1) % flowSteps.length)}
          className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg bg-cyan-500/20 border border-cyan-400/40 text-cyan-200 text-xs font-semibold hover:bg-cyan-500/30 transition"
        >
          <Play className="w-3.5 h-3.5" /> Advance Packet Hop ({step + 1}/{flowSteps.length})
        </button>
      </div>

      <div className="h-52 w-full rounded-xl overflow-hidden border border-slate-800 bg-slate-900/60">
        <ReactFlow nodes={nodes} edges={edges} fitView proHideAttribution>
          <Background gap={16} color="#1e293b" />
          <Controls showInteractive={false} />
        </ReactFlow>
      </div>

      <motion.div
        key={step}
        initial={{ opacity: 0, y: 6 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.25 }}
        className="rounded-lg border border-slate-800 bg-slate-900/90 px-3.5 py-2.5 text-xs text-slate-200 font-mono"
      >
        {flowSteps[step]}
      </motion.div>
    </div>
  );
}

export function AcademyRenderingEngine({
  lessonSlug,
  sections,
}: AcademyRenderingEngineProps) {
  const [expandedCards, setExpandedCards] = useState<Record<string, boolean>>({});
  const [activeKindFilter, setActiveKindFilter] = useState<AcademyCardKind | "ALL">("ALL");

  const toggleExpand = (id: string) => {
    setExpandedCards((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const classified = useMemo(
    () =>
      (sections || []).map((sec) => ({
        ...sec,
        kind: resolveCardKind(sec),
      })),
    [sections]
  );

  const visibleSections = useMemo(
    () =>
      activeKindFilter === "ALL"
        ? classified
        : classified.filter((item) => item.kind === activeKindFilter),
    [classified, activeKindFilter]
  );

  return (
    <div className="space-y-5">
      {/* Card Type Filter Bar */}
      <div className="flex flex-wrap items-center gap-1.5 rounded-xl border border-slate-800 bg-slate-950/80 p-2.5">
        <button
          type="button"
          onClick={() => setActiveKindFilter("ALL")}
          className={`px-2.5 py-1 rounded-lg text-[11px] font-bold transition ${
            activeKindFilter === "ALL"
              ? "bg-emerald-500 text-slate-950"
              : "bg-slate-900 text-slate-400 hover:text-white"
          }`}
        >
          All Cards ({classified.length})
        </button>
        {(Object.keys(CARD_STYLES) as AcademyCardKind[]).map((kind) => {
          const meta = CARD_STYLES[kind];
          const count = classified.filter((c) => c.kind === kind).length;
          return (
            <button
              key={kind}
              type="button"
              onClick={() => setActiveKindFilter(kind)}
              className={`px-2.5 py-1 rounded-lg text-[11px] font-semibold border transition ${
                activeKindFilter === kind
                  ? meta.badgeClass
                  : "border-slate-800 bg-slate-900/70 text-slate-400 hover:text-white"
              }`}
            >
              {meta.label} ({count})
            </button>
          );
        })}
      </div>

      {/* Interactive ReactFlow Topology & Packet Flow */}
      <InteractivePacketFlowDiagram lessonSlug={lessonSlug} />

      {/* Animated Specialized Educational Cards */}
      <motion.div
        initial="hidden"
        animate="visible"
        variants={{
          hidden: {},
          visible: { transition: { staggerChildren: 0.06 } },
        }}
        className="space-y-4"
      >
        {visibleSections.map((sec) => {
          const meta = CARD_STYLES[sec.kind];
          const Icon = meta.Icon;
          const hasExamples =
            (sec.cli_examples_json && sec.cli_examples_json.length > 0) ||
            (sec.diagrams_json && sec.diagrams_json.length > 0);
          const isOpen = expandedCards[sec.id] ?? sec.kind === "LAB";

          return (
            <motion.article
              key={sec.id}
              variants={{
                hidden: { opacity: 0, y: 12 },
                visible: { opacity: 1, y: 0, transition: { duration: 0.3 } },
              }}
              className={`rounded-2xl border bg-gradient-to-br ${meta.glowClass} ${meta.borderClass} p-5 space-y-3.5 transition`}
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span
                  className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full border text-[11px] font-bold ${meta.badgeClass}`}
                >
                  <Icon className="w-3.5 h-3.5" /> {meta.label}
                </span>
                <span className="text-[11px] font-mono text-slate-400">
                  {sec.section_type || sec.kind}
                </span>
              </div>

              <h3 className="text-base md:text-lg font-bold text-white">{sec.title}</h3>

              {/* Styled Markdown Body (No Raw Text Dump) */}
              <div className="prose prose-invert prose-sm max-w-none text-slate-200 prose-headings:text-white prose-code:text-emerald-300 prose-code:bg-slate-950 prose-code:px-1.5 prose-code:py-0.5 prose-code:rounded prose-li:marker:text-emerald-400">
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                  {sec.content_markdown || ""}
                </ReactMarkdown>
              </div>

              {/* Expandable CLI & Diagram Examples */}
              {hasExamples && (
                <div className="pt-2 border-t border-slate-800/80">
                  <button
                    type="button"
                    onClick={() => toggleExpand(sec.id)}
                    className="inline-flex items-center gap-1.5 text-xs font-bold text-emerald-300 hover:text-emerald-200 transition"
                  >
                    <motion.span
                      animate={{ rotate: isOpen ? 180 : 0 }}
                      transition={{ duration: 0.2 }}
                      className="inline-flex"
                    >
                      <ChevronDown className="w-4 h-4" />
                    </motion.span>
                    {isOpen
                      ? "Collapse CLI & Diagram Examples"
                      : `Expand CLI & Diagram Examples (${(sec.cli_examples_json?.length || 0) + (sec.diagrams_json?.length || 0)})`}
                  </button>

                  <AnimatePresence initial={false}>
                    {isOpen && (
                      <motion.div
                        initial={{ opacity: 0, height: 0 }}
                        animate={{ opacity: 1, height: "auto" }}
                        exit={{ opacity: 0, height: 0 }}
                        transition={{ duration: 0.25 }}
                        className="overflow-hidden pt-3 space-y-2.5"
                      >
                        {(sec.cli_examples_json || []).map((cli, idx) => (
                          <div
                            key={idx}
                            className="rounded-xl border border-slate-800 bg-slate-950 p-3.5 font-mono text-xs"
                          >
                            <div className="text-emerald-400 font-bold mb-1.5">
                              {cli.title || "Cisco IOS CLI Verification"}
                            </div>
                            <pre className="text-slate-200 overflow-x-auto whitespace-pre-wrap">
                              {cli.commands || cli.output || JSON.stringify(cli, null, 2)}
                            </pre>
                          </div>
                        ))}

                        {(sec.diagrams_json || []).map((diag, idx) => (
                          <div
                            key={idx}
                            className="rounded-xl border border-cyan-500/25 bg-cyan-950/15 p-3.5 text-xs space-y-1"
                          >
                            <div className="font-bold text-cyan-300">
                              {diag.title || diag.name || "Visual Architecture Note"}
                            </div>
                            <p className="text-slate-300">
                              {diag.description || diag.packet_flow || JSON.stringify(diag)}
                            </p>
                          </div>
                        ))}
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>
              )}
            </motion.article>
          );
        })}
      </motion.div>
    </div>
  );
}
