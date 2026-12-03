"use client";

import React, { useMemo, useState } from "react";
import ReactMarkdown, { type Components } from "react-markdown";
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
  Award,
  BookOpen,
  Briefcase,
  CheckCircle2,
  ChevronDown,
  ClipboardCheck,
  Code2,
  Compass,
  FileSpreadsheet,
  Globe,
  HelpCircle,
  Layers,
  Play,
  RotateCw,
  Sparkles,
  Terminal,
  Wrench,
} from "lucide-react";

export type AcademyCardKind =
  | "CONCEPT"
  | "EXAM_ALERT"
  | "TROUBLESHOOTING"
  | "REAL_WORLD"
  | "CAREER"
  | "LAB"
  | "VERIFICATION"
  | "SUMMARY";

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

const markdownComponents: Components = {
  h1: ({ children }) => (
    <h1 className="text-xl md:text-2xl font-extrabold tracking-tight text-white border-b border-slate-800 pb-2 mt-5 mb-3">
      {children}
    </h1>
  ),
  h2: ({ children }) => (
    <h2 className="text-lg md:text-xl font-bold text-cyan-200 mt-4 mb-2">
      {children}
    </h2>
  ),
  h3: ({ children }) => (
    <h3 className="text-base font-bold text-emerald-300 mt-3 mb-1.5">
      {children}
    </h3>
  ),
  p: ({ children }) => (
    <p className="text-xs sm:text-sm text-slate-200 leading-relaxed my-2">
      {children}
    </p>
  ),
  strong: ({ children }) => (
    <strong className="font-bold text-white">{children}</strong>
  ),
  em: ({ children }) => (
    <em className="italic text-slate-100">{children}</em>
  ),
  ul: ({ children }) => (
    <ul className="my-2.5 space-y-1.5 pl-5 list-disc marker:text-emerald-400 text-xs sm:text-sm text-slate-200">
      {children}
    </ul>
  ),
  ol: ({ children }) => (
    <ol className="my-2.5 space-y-1.5 pl-5 list-decimal marker:text-cyan-400 marker:font-mono text-xs sm:text-sm text-slate-200">
      {children}
    </ol>
  ),
  li: ({ children }) => (
    <li className="leading-relaxed pl-1">{children}</li>
  ),
  blockquote: ({ children }) => (
    <blockquote className="my-3 rounded-xl border-l-4 border-cyan-400 bg-slate-950/80 px-4 py-2.5 text-xs sm:text-sm text-slate-200">
      {children}
    </blockquote>
  ),
  pre: ({ children }) => (
    <pre className="my-3 rounded-xl border border-slate-800 bg-slate-950 p-3.5 font-mono text-xs text-emerald-200 overflow-x-auto">
      {children}
    </pre>
  ),
  code: ({ className, children, ...props }) => {
    const isBlock = Boolean(className && className.startsWith("language-"));
    if (isBlock) {
      return (
        <code className={`font-mono text-xs text-emerald-200 ${className || ""}`} {...props}>
          {children}
        </code>
      );
    }
    return (
      <code
        className="rounded bg-slate-950 border border-slate-800 px-1.5 py-0.5 font-mono text-[11px] sm:text-xs text-emerald-300"
        {...props}
      >
        {children}
      </code>
    );
  },
  table: ({ children }) => (
    <div className="my-3 overflow-x-auto rounded-xl border border-slate-800 bg-slate-950/90">
      <table className="w-full text-left border-collapse text-xs">
        {children}
      </table>
    </div>
  ),
  thead: ({ children }) => (
    <thead className="bg-slate-900 text-cyan-300 border-b border-slate-800">
      {children}
    </thead>
  ),
  tbody: ({ children }) => (
    <tbody className="divide-y divide-slate-800/70 text-slate-200">
      {children}
    </tbody>
  ),
  tr: ({ children }) => (
    <tr className="hover:bg-slate-900/50 transition-colors">{children}</tr>
  ),
  th: ({ children }) => (
    <th className="px-3 py-2 font-bold tracking-wide">{children}</th>
  ),
  td: ({ children }) => (
    <td className="px-3 py-2 align-top">{children}</td>
  ),
};

export interface AcademyContentRendererProps {
  content?: string | null;
  className?: string;
}

export function AcademyContentRenderer({
  content,
  className = "",
}: AcademyContentRendererProps) {
  if (!content || !content.trim()) return null;
  return (
    <div className={`academy-rich-content ${className}`}>
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={markdownComponents}>
        {content}
      </ReactMarkdown>
    </div>
  );
}

function resolveCardKind(section: LessonSectionInput): AcademyCardKind {
  const rawType = (section.section_type || "").toUpperCase();
  const hay = `${rawType} ${section.title} ${(section.content_markdown || "").slice(0, 260)}`.toLowerCase();

  if (rawType.includes("EXAM") || hay.includes("exam alert") || hay.includes("exam trap") || hay.includes("ccna relevance")) {
    return "EXAM_ALERT";
  }
  if (hay.includes("verify") || hay.includes("verification") || hay.includes("show mac") || hay.includes("ping ")) {
    return "VERIFICATION";
  }
  if (hay.includes("troubleshoot") || hay.includes("fault") || hay.includes("mismatch") || hay.includes("warning") || hay.includes("drop")) {
    return "TROUBLESHOOTING";
  }
  if (hay.includes("real-world") || hay.includes("real world") || hay.includes("enterprise") || hay.includes("production")) {
    return "REAL_WORLD";
  }
  if (hay.includes("career") || hay.includes("interview") || hay.includes("noc ") || hay.includes("engineer")) {
    return "CAREER";
  }
  if (hay.includes("summary") || hay.includes("key takeaway") || hay.includes("takeaway")) {
    return "SUMMARY";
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
  VERIFICATION: {
    label: "Verification Card",
    badgeClass: "bg-teal-500/15 text-teal-300 border-teal-500/35",
    borderClass: "border-teal-500/30 hover:border-teal-400/60",
    glowClass: "from-teal-950/25 via-slate-900/90 to-slate-950",
    Icon: ClipboardCheck,
  },
  SUMMARY: {
    label: "Summary Card",
    badgeClass: "bg-sky-500/15 text-sky-300 border-sky-500/35",
    borderClass: "border-sky-500/30 hover:border-sky-400/60",
    glowClass: "from-sky-950/25 via-slate-900/90 to-slate-950",
    Icon: Sparkles,
  },
};

export function AcademyHeader({
  code,
  title,
  subtitle,
}: {
  code?: string;
  title: string;
  subtitle?: string;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: -8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className="rounded-2xl border border-slate-800 bg-slate-900/80 p-5 space-y-1.5"
    >
      {code && (
        <span className="inline-block text-[11px] font-mono uppercase tracking-wider text-emerald-400">
          {code}
        </span>
      )}
      <h1 className="text-2xl font-extrabold text-white">{title}</h1>
      {subtitle && <AcademyContentRenderer content={subtitle} />}
    </motion.div>
  );
}

export function LessonHero({
  sectionLabel,
  title,
  summary,
  completed,
  onComplete,
}: {
  sectionLabel?: string;
  title: string;
  summary?: string;
  completed?: boolean;
  onComplete?: () => void;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className="rounded-2xl border border-slate-800 bg-slate-900/75 p-6 space-y-3"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          {sectionLabel && (
            <span className="text-xs font-mono text-emerald-400">{sectionLabel}</span>
          )}
          <h2 className="text-xl md:text-2xl font-bold text-white mt-0.5">{title}</h2>
        </div>
        {onComplete && (
          <button
            type="button"
            onClick={onComplete}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs transition"
          >
            <CheckCircle2 className="w-4 h-4" />
            {completed ? "Completed (+15 XP)" : "Mark Lesson Complete (+15 XP)"}
          </button>
        )}
      </div>
      {summary && <AcademyContentRenderer content={summary} />}
    </motion.div>
  );
}

function StyledKindCard({
  kind,
  title,
  body,
  footer,
}: {
  kind: AcademyCardKind;
  title: string;
  body?: string;
  footer?: React.ReactNode;
}) {
  const meta = CARD_STYLES[kind];
  const Icon = meta.Icon;
  return (
    <motion.div
      initial={{ opacity: 0, y: 10 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className={`rounded-2xl border bg-gradient-to-br ${meta.glowClass} ${meta.borderClass} p-5 space-y-3`}
    >
      <span
        className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full border text-[11px] font-bold ${meta.badgeClass}`}
      >
        <Icon className="w-3.5 h-3.5" /> {meta.label}
      </span>
      <h4 className="text-base font-bold text-white">{title}</h4>
      {body && <AcademyContentRenderer content={body} />}
      {footer}
    </motion.div>
  );
}

export function ConceptCard({ title, content }: { title: string; content?: string }) {
  return <StyledKindCard kind="CONCEPT" title={title} body={content} />;
}

export function ExamTipCard({ title, content }: { title: string; content?: string }) {
  return <StyledKindCard kind="EXAM_ALERT" title={title} body={content} />;
}

export function TroubleshootingCard({ title, content }: { title: string; content?: string }) {
  return <StyledKindCard kind="TROUBLESHOOTING" title={title} body={content} />;
}

export function RealWorldCard({ title, content }: { title: string; content?: string }) {
  return <StyledKindCard kind="REAL_WORLD" title={title} body={content} />;
}

export function CareerCard({ title, content }: { title: string; content?: string }) {
  return <StyledKindCard kind="CAREER" title={title} body={content} />;
}

export function LabCard({
  title,
  content,
  footer,
}: {
  title: string;
  content?: string;
  footer?: React.ReactNode;
}) {
  return <StyledKindCard kind="LAB" title={title} body={content} footer={footer} />;
}

export function VerificationCard({
  title,
  content,
  footer,
}: {
  title: string;
  content?: string;
  footer?: React.ReactNode;
}) {
  return <StyledKindCard kind="VERIFICATION" title={title} body={content} footer={footer} />;
}

export function SummaryCard({ title, content }: { title: string; content?: string }) {
  return <StyledKindCard kind="SUMMARY" title={title} body={content} />;
}

export function FlashcardRenderer({
  frontPrompt,
  backAnswer,
  cliHint,
  flipped,
  onFlip,
}: {
  frontPrompt: string;
  backAnswer: string;
  cliHint?: string;
  flipped: boolean;
  onFlip: () => void;
}) {
  return (
    <motion.div
      key={flipped ? "back" : "front"}
      initial={{ opacity: 0.7, rotateX: 8 }}
      animate={{ opacity: 1, rotateX: 0 }}
      transition={{ duration: 0.22 }}
      onClick={onFlip}
      className="cursor-pointer rounded-2xl border border-emerald-500/35 bg-slate-900/90 p-7 min-h-[220px] flex flex-col justify-between hover:border-emerald-400/60 transition"
    >
      <div className="flex items-center justify-between text-[11px] font-mono uppercase text-emerald-400">
        <span>{flipped ? "Answer & Explanation" : "Active Recall Prompt"}</span>
        <span className="inline-flex items-center gap-1 text-slate-400">
          <RotateCw className="w-3 h-3" /> Flip Card
        </span>
      </div>
      <div className="my-4">
        <AcademyContentRenderer content={flipped ? backAnswer : frontPrompt} />
      </div>
      {flipped && cliHint && (
        <div className="rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 font-mono text-xs text-cyan-300">
          <Code2 className="w-3.5 h-3.5 inline mr-1.5" />
          {cliHint}
        </div>
      )}
    </motion.div>
  );
}

export function InterviewQuestionCard({
  index,
  seniority,
  question,
  idealAnswer,
  talkingPoints,
}: {
  index: number;
  seniority: string;
  question: string;
  idealAnswer: string;
  talkingPoints?: string[];
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className="rounded-2xl border border-violet-500/25 bg-slate-900/75 p-5 space-y-2.5"
    >
      <div className="flex items-center gap-2 text-[11px] font-mono text-violet-300">
        <HelpCircle className="w-3.5 h-3.5" />
        <span>Interview Q{index + 1} · {seniority}</span>
      </div>
      <h4 className="font-bold text-white text-sm">
        <AcademyContentRenderer content={question} />
      </h4>
      <AcademyContentRenderer content={idealAnswer} />
      {talkingPoints && talkingPoints.length > 0 && (
        <ul className="space-y-1 pt-2 border-t border-slate-800/80 text-xs text-emerald-300">
          {talkingPoints.map((pt, idx) => (
            <li key={idx}>• {pt}</li>
          ))}
        </ul>
      )}
    </motion.div>
  );
}

export function CheatSheetCard({
  category,
  title,
  contentMarkdown,
  iosCommands,
}: {
  category: string;
  title: string;
  contentMarkdown?: string;
  iosCommands?: Array<Record<string, any>>;
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.25 }}
      className="rounded-2xl border border-cyan-500/25 bg-slate-900/75 p-5 space-y-3"
    >
      <div className="flex items-center gap-1.5 text-[11px] font-mono text-cyan-300">
        <FileSpreadsheet className="w-3.5 h-3.5" />
        <span>{category}</span>
      </div>
      <h4 className="font-bold text-white text-base">{title}</h4>
      <AcademyContentRenderer content={contentMarkdown} />
      {iosCommands && iosCommands.length > 0 && (
        <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-xs space-y-1.5">
          {iosCommands.map((c, idx) => (
            <div key={idx}>
              <span className="text-emerald-300">{c.command || c.cmd}</span>{" "}
              <span className="text-slate-400">— {c.purpose || c.description}</span>
            </div>
          ))}
        </div>
      )}
    </motion.div>
  );
}

export function QuizQuestionRenderer({
  headerLabel,
  prompt,
  options,
  selectedKeys,
  multiSelect,
  onSelectOption,
  footer,
}: {
  headerLabel: string;
  prompt: string;
  options: Array<{ key: string; text: string }>;
  selectedKeys: string[];
  multiSelect: boolean;
  onSelectOption: (key: string) => void;
  footer?: React.ReactNode;
}) {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/90 p-4 space-y-3">
      <div className="text-[11px] font-mono text-amber-400">
        {headerLabel} {multiSelect ? "· Multi-Select" : "· Single Choice"}
      </div>
      <AcademyContentRenderer content={prompt} />
      <div className="space-y-1.5">
        {options.map((opt) => {
          const active = selectedKeys.includes(opt.key);
          return (
            <button
              key={opt.key}
              type="button"
              onClick={() => onSelectOption(opt.key)}
              className={`w-full text-left px-3.5 py-2 rounded-lg border text-xs transition ${
                active
                  ? "border-emerald-500 bg-emerald-500/15 text-white"
                  : "border-slate-800 bg-slate-900 text-slate-300 hover:border-slate-700"
              }`}
            >
              <strong className="font-mono text-emerald-400 mr-2">{opt.key}.</strong>
              <span className="inline-block align-middle">
                <AcademyContentRenderer content={opt.text} />
              </span>
            </button>
          );
        })}
      </div>
      {footer}
    </div>
  );
}

export function CapstoneRenderer({
  title,
  meta,
  children,
}: {
  title: string;
  meta: string;
  children: React.ReactNode;
}) {
  return (
    <div className="rounded-2xl border border-emerald-500/35 bg-slate-900/80 p-6 space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <span className="inline-flex items-center gap-1.5 text-xs font-mono text-emerald-400">
            <Compass className="w-4 h-4" /> {meta}
          </span>
          <h3 className="text-xl font-extrabold text-white mt-0.5">{title}</h3>
        </div>
        <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-amber-500/15 border border-amber-500/30 text-amber-300 text-xs font-bold">
          <Award className="w-3.5 h-3.5" /> Capstone Assessment
        </span>
      </div>
      {children}
    </div>
  );
}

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
        <ReactFlow nodes={nodes} edges={edges} fitView>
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

      <InteractivePacketFlowDiagram lessonSlug={lessonSlug} />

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

              <AcademyContentRenderer content={sec.content_markdown || ""} />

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
                            <AcademyContentRenderer
                              content={diag.description || diag.packet_flow || JSON.stringify(diag)}
                            />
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
