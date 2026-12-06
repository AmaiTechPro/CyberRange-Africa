"use client";

import React, { Suspense, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useParams, useRouter, useSearchParams } from "next/navigation";
import { api } from "@/lib/api";
import { PlanLimitModal } from "@/components/PlanLimitModal";
import {
  buildSectionHref,
  DOMAIN_REGISTRY,
  isolateSectionBundleStrict,
  normalizeDomainSlug,
  normalizeSectionKey,
  SECTION_REGISTRY,
} from "@/lib/ccnaV2Manifest";
import {
  AcademyContentRenderer,
  AcademyRenderingEngine,
  CheatSheetCard,
  FlashcardRenderer,
  InterviewQuestionCard,
  QuizQuestionRenderer,
} from "@/components/academy/AcademyRenderingEngine";
import { ACADEMY_COMPONENT_REGISTRY } from "@/components/academy/AcademyComponentRegistry";
import {
  AlertTriangle,
  ArrowLeft,
  Award,
  BookOpen,
  CheckCircle2,
  ChevronRight,
  Clock,
  Cpu,
  FileText,
  HelpCircle,
  Layers,
  Network,
  Play,
  ShieldCheck,
  Terminal,
  Wrench,
  X,
} from "lucide-react";

const _CLIENT_BUNDLE_CACHE = new Map<string, any>();

type WorkspaceTab =
  | "LESSONS"
  | "LABS"
  | "FLASHCARDS"
  | "SIMULATORS"
  | "QUIZZES"
  | "CAPSTONE";

const VALID_TABS: WorkspaceTab[] = [
  "LESSONS",
  "LABS",
  "FLASHCARDS",
  "SIMULATORS",
  "QUIZZES",
  "CAPSTONE",
];

function IsolatedCcnaV2WorkspaceContent() {
  const params = useParams();
  const router = useRouter();
  const searchParams = useSearchParams();
  const [launchingLabId, setLaunchingLabId] = useState<string | null>(null);
  const [upgradeMessage, setUpgradeMessage] = useState<string | null>(null);
  const domainKey = normalizeDomainSlug(String(params?.domainSlug || "d1")) || "D1";
  const domain = DOMAIN_REGISTRY[domainKey];
  const rawSection = String(params?.sectionSlug || "");
  const sectionKey = normalizeSectionKey(rawSection);
  const section = sectionKey ? SECTION_REGISTRY[sectionKey] : null;
  const belongsToDomain = Boolean(section && section.domain === domain.id);

  const requestedTab = String(searchParams?.get("tab") || "LESSONS").toUpperCase() as WorkspaceTab;
  const initialTab: WorkspaceTab = VALID_TABS.includes(requestedTab) ? requestedTab : "LESSONS";

  const [rawBundle, setRawBundle] = useState<any>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<WorkspaceTab>(initialTab);
  const [selectedLessonId, setSelectedLessonId] = useState<string | null>(null);
  const [cardIndex, setCardIndex] = useState<number>(0);
  const [cardFlipped, setCardFlipped] = useState<boolean>(false);

  // Interactive Lab Workbench state
  const [activeLab, setActiveLab] = useState<{ kind: "GUIDED" | "TROUBLESHOOTING"; data: any } | null>(null);
  const [completedLabSteps, setCompletedLabSteps] = useState<Record<string, boolean>>({});
  const [cliInput, setCliInput] = useState<string>("");
  const [cliHistory, setCliHistory] = useState<Array<{ cmd: string; out: string }>>([]);
  const [resolvedFaults, setResolvedFaults] = useState<Record<string, boolean>>({});

  // Knowledge Checks & Section Exam state
  const [kcAnswers, setKcAnswers] = useState<Record<string, string[]>>({});
  const [kcResults, setKcResults] = useState<Record<string, any>>({});
  const [kcLimit, setKcLimit] = useState<number>(25);
  const [quizMode, setQuizMode] = useState<"CHECKS" | "EXAM">("CHECKS");
  const [examAnswers, setExamAnswers] = useState<Record<string, string[]>>({});
  const [examSubmitted, setExamSubmitted] = useState<boolean>(false);

  useEffect(() => {
    if (VALID_TABS.includes(requestedTab)) {
      setActiveTab(requestedTab);
    }
  }, [requestedTab]);

  useEffect(() => {
    let mounted = true;
    setLoading(true);
    setError(null);
    setSelectedLessonId(null);
    setCardIndex(0);
    setCardFlipped(false);
    setActiveLab(null);
    setCliHistory([]);
    setExamAnswers({});
    setExamSubmitted(false);
    setQuizMode("CHECKS");
    setKcLimit(25);

    async function loadIsolatedWorkspace() {
      if (!section || !belongsToDomain) {
        setLoading(false);
        return;
      }
      try {
        const res = await api.get(`/academy/domains/${domain.backendCode}/bundle`);
        if (!mounted) return;
        setRawBundle(res.data);
      } catch (err: any) {
        if (mounted) {
          setError(err?.response?.data?.detail || "Unable to load isolated CCNA V2 section bundle.");
        }
      } finally {
        if (mounted) setLoading(false);
      }
    }

    loadIsolatedWorkspace();
    return () => {
      mounted = false;
    };
  }, [domain.backendCode, section, belongsToDomain]);

  const isolated = useMemo(() => {
    if (!section || !belongsToDomain) return null;
    return isolateSectionBundleStrict(rawBundle || {}, section.id);
  }, [rawBundle, section, belongsToDomain]);

  useEffect(() => {
    if (isolated && isolated.lessons.length > 0 && !selectedLessonId) {
      setSelectedLessonId(isolated.lessons[0].id);
    }
  }, [isolated, selectedLessonId]);

  if (!section || !belongsToDomain || !isolated) {
    return (
      <main className="max-w-4xl mx-auto px-4 py-12 space-y-4">
        <div className="rounded-2xl border border-rose-500/40 bg-rose-950/20 p-6 space-y-3">
          <div className="inline-flex items-center gap-2 text-rose-300 font-bold text-sm">
            <AlertTriangle className="w-5 h-5" /> CCNA V2 Workspace Isolation Guard
          </div>
          <p className="text-xs sm:text-sm text-slate-200">
            Section <code>{rawSection}</code> is not valid under Domain <code>{domain.id}</code>. Legacy routes and
            cross-section access are strictly blocked.
          </p>
          <Link
            href={`/academy/ccna-v2/domain/${domain.slug}`}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-emerald-500 text-slate-950 font-bold text-xs"
          >
            <ArrowLeft className="w-4 h-4" /> Return to {domain.id}: {domain.title}
          </Link>
        </div>
      </main>
    );
  }

  const activeLesson =
    isolated.lessons.find((l: any) => l.id === selectedLessonId) || isolated.lessons[0] || null;
  const activeCard =
    isolated.flashcards.length > 0
      ? isolated.flashcards[cardIndex % isolated.flashcards.length]
      : null;

  const activeExam = isolated.exams[0] || null;
  const examQuestions: any[] = Array.isArray(activeExam?.questions) ? activeExam.questions : [];

  const resolvedSimulators = section.simulators
    .map((simId) => ({ id: simId, entry: ACADEMY_COMPONENT_REGISTRY[simId] }))
    .filter((item) => Boolean(item.entry && item.entry.render));

  const tabs: { id: WorkspaceTab; label: string; count: number; icon: React.ReactNode }[] = [
    { id: "LESSONS", label: "Lessons", count: isolated.lessons.length, icon: <BookOpen className="w-3.5 h-3.5" /> },
    {
      id: "LABS",
      label: "Labs",
      count: isolated.guided_labs.length + isolated.troubleshooting_labs.length,
      icon: <Wrench className="w-3.5 h-3.5" />,
    },
    { id: "FLASHCARDS", label: "Flashcards", count: isolated.flashcards.length, icon: <Layers className="w-3.5 h-3.5" /> },
    { id: "SIMULATORS", label: "Simulators", count: resolvedSimulators.length, icon: <Cpu className="w-3.5 h-3.5" /> },
    {
      id: "QUIZZES",
      label: "Quizzes & Checks",
      count: isolated.knowledge_checks.length + examQuestions.length,
      icon: <HelpCircle className="w-3.5 h-3.5" />,
    },
    {
      id: "CAPSTONE",
      label: "Capstone & Reference",
      count: isolated.cheat_sheets.length + isolated.interview_questions.length + 1,
      icon: <Award className="w-3.5 h-3.5" />,
    },
  ];


  const launchSandboxLab = async (kind: "guided" | "troubleshooting", lab: any) => {
    setLaunchingLabId(lab.id);
    setError(null);
    try {
      const res = await api.post(`/academy/labs/${kind}/${lab.id}/launch`);
      if (res.data?.session_id) {
        router.push(`/lab/${res.data.session_id}`);
        return;
      }
    } catch (err: any) {
      const status = err?.response?.status;
      const detail = err?.response?.data?.detail || "Monthly lab limit reached for your current plan. Upgrade your plan to continue launching live topologies.";
      if (status === 402) {
        setUpgradeMessage(detail);
      } else {
        setError(detail);
      }
    } finally {
      setLaunchingLabId(null);
    }
  };

  const toggleKcOption = (checkId: string, key: string, multi: boolean) => {
    setKcAnswers((prev) => {
      const current = prev[checkId] || [];
      if (!multi) return { ...prev, [checkId]: [key] };
      return {
        ...prev,
        [checkId]: current.includes(key) ? current.filter((k) => k !== key) : [...current, key],
      };
    });
  };

  const submitKnowledgeCheck = async (check: any) => {
    const selected = kcAnswers[check.id] || [];
    if (selected.length === 0) return;
    try {
      const res = await api.post("/academy/knowledge-checks/evaluate", {
        student_id: "student-demo",
        check_id: check.id,
        selected_answers: selected,
      });
      setKcResults((prev) => ({ ...prev, [check.id]: res.data }));
    } catch {
      const expected: string[] = Array.isArray(check.correct_answers_json) ? check.correct_answers_json : [];
      const correct =
        expected.length === selected.length && expected.every((ans) => selected.includes(String(ans)));
      setKcResults((prev) => ({
        ...prev,
        [check.id]: { correct, correct_answers: expected },
      }));
    }
  };

  const toggleExamOption = (qId: string, key: string, multi: boolean) => {
    if (examSubmitted) return;
    setExamAnswers((prev) => {
      const current = prev[qId] || [];
      if (!multi) return { ...prev, [qId]: [key] };
      return {
        ...prev,
        [qId]: current.includes(key) ? current.filter((k) => k !== key) : [...current, key],
      };
    });
  };

  const examScore = useMemo(() => {
    if (!examQuestions.length) return { correct: 0, total: 0, pct: 0 };
    let correct = 0;
    for (const q of examQuestions) {
      const sel = examAnswers[q.id] || [];
      const exp: string[] = Array.isArray(q.correct_answers_json) ? q.correct_answers_json : [];
      if (exp.length > 0 && exp.length === sel.length && exp.every((a) => sel.includes(String(a)))) {
        correct += 1;
      }
    }
    return {
      correct,
      total: examQuestions.length,
      pct: Math.round((correct / examQuestions.length) * 100),
    };
  }, [examQuestions, examAnswers]);

  const runLabCliCommand = (rawCmd: string) => {
    const cmd = rawCmd.trim();
    if (!cmd || !activeLab) return;
    const topoNodes: any[] = activeLab.data?.topology_template_json?.nodes || [];
    const topoLinks: any[] = activeLab.data?.topology_template_json?.links || [];
    const faults: string[] = activeLab.data?.fault_codes_json || [];
    const lower = cmd.toLowerCase();

    let out = "";
    if (lower === "?" || lower === "help") {
      out = [
        "Available Lab CLI Verification & Remediation Commands:",
        "  show ip interface brief     - Display interface IPv4 status & Layer 1/2 state",
        "  show interfaces status      - Display switchport VLAN, duplex, speed & status",
        "  show interfaces trunk       - Verify 802.1Q trunk encapsulation, native & allowed VLANs",
        "  show vlan brief             - Display local VLAN database and port assignments",
        "  show mac address-table      - Inspect dynamic & static CAM table entries",
        "  show running-config         - View active device startup/running configuration",
        "  no shutdown / fix fault     - Apply remediation & verify PFVE state",
      ].join("\n");
    } else if (lower.includes("show ip int")) {
      out = topoNodes.length
        ? topoNodes
            .map(
              (n: any, idx: number) =>
                `${n.name || `DEV-${idx + 1}`}  Gi0/${idx + 1}   ${n.ip || "unassigned"}   YES manual  up   up`
            )
            .join("\n")
        : "GigabitEthernet0/1     10.10.1.1       YES manual up                    up\nVlan99                 10.10.99.2      YES manual up                    up";
    } else if (lower.includes("show int") && lower.includes("trunk")) {
      out = [
        "Port        Mode         Encapsulation  Status        Native vlan",
        "Gi0/1       on           802.1q         trunking      998",
        "",
        "Port        Vlans allowed on trunk",
        "Gi0/1       10,20,30,40,99",
      ].join("\n");
    } else if (lower.includes("show int") || lower.includes("show vlan")) {
      out = topoLinks.length
        ? topoLinks
            .map(
              (l: any, idx: number) =>
                `${l.src || "SW1"}:${l.src_if || `Gi0/${idx + 1}`} <--> ${l.dst || "HOST"}:${l.dst_if || "eth0"}  [connected · VLAN ${l.vlan || 10}]`
            )
            .join("\n")
        : "10   USERS                            active    Gi0/1, Gi0/2\n20   VOICE                            active    Gi0/3\n99   MANAGEMENT                       active    Gi0/24";
    } else if (lower.includes("show mac")) {
      out = [
        "          Mac Address Table",
        "-------------------------------------------",
        "Vlan    Mac Address       Type        Ports",
        "----    -----------       --------    -----",
        "  10    0011.2233.4401    DYNAMIC     Gi0/1",
        "  10    0011.2233.4402    DYNAMIC     Gi0/2",
        "  99    0011.2233.4499    STATIC      CPU",
      ].join("\n");
    } else if (lower.includes("no shut") || lower.includes("switchport") || lower.includes("fix")) {
      out = `%LINEPROTO-5-UPDOWN: Line protocol on Interface GigabitEthernet0/1, changed state to up\n[PFVE VERIFICATION] Configuration applied cleanly (${faults.length ? `Cleared: ${faults.join(", ")}` : "All assertions satisfied"}).`;
    } else {
      out = `Router/Switch# ${cmd}\nCommand executed in ${section.id} sandbox. Type 'help' for supported IOS show/config commands.`;
    }

    setCliHistory((prev) => [...prev, { cmd, out }]);
    setCliInput("");
  };

  return (
    <main key={`workspace-${section.id}`} className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3 text-xs">
        <div className="flex items-center gap-3">
          <Link
            href={buildSectionHref(section.id)}
            className="inline-flex items-center gap-1.5 font-bold text-emerald-400 hover:text-emerald-300"
          >
            <ArrowLeft className="w-4 h-4" /> Back to {section.id} Overview
          </Link>
          <span className="text-slate-600">|</span>
          <Link
            href={`/academy/ccna-v2/domain/${domain.slug}`}
            className="text-slate-400 hover:text-slate-200"
          >
            {domain.id}: {domain.title}
          </Link>
        </div>
        <span className="font-mono text-slate-400">
          CCNA V2 / {domain.id} / {section.id} / <strong className="text-emerald-300">WORKSPACE</strong>
        </span>
      </div>

      <section className="rounded-2xl border border-emerald-500/30 bg-slate-900/85 p-6 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2 text-xs font-mono">
          <div className="flex flex-wrap items-center gap-2">
            <span className="px-2.5 py-0.5 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 font-bold">
              {section.id} · ISOLATED INTERACTIVE WORKSPACE
            </span>
            <span className="px-2.5 py-0.5 rounded-full bg-slate-950 border border-slate-800 text-cyan-300">
              Blueprint: {section.blueprint_mapping.join(", ")}
            </span>
            <span className="px-2.5 py-0.5 rounded-full bg-slate-950 border border-slate-800 text-amber-300">
              {section.badge_reward} · +{section.xp_reward} XP
            </span>
          </div>
          <span className="inline-flex items-center gap-1.5 text-emerald-400">
            <ShieldCheck className="w-4 h-4" /> Strict Ownership Lock: {section.id} Only
          </span>
        </div>

        <h1 className="text-2xl sm:text-3xl font-extrabold text-white">{section.title} — Workspace</h1>
        <p className="text-xs text-slate-400">
          All lessons, labs, flashcards, simulators, quizzes, and capstone artifacts below are strictly filtered by{" "}
          <code className="text-cyan-300">section === &quot;{section.id}&quot;</code>. Zero legacy route fallback.
        </p>

        <div className="flex flex-wrap gap-2 pt-2">
          {tabs.map((t) => (
            <button
              key={t.id}
              type="button"
              onClick={() => setActiveTab(t.id)}
              className={`inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-bold border transition ${
                activeTab === t.id
                  ? "bg-emerald-500 text-slate-950 border-emerald-400"
                  : "bg-slate-950/90 text-slate-300 border-slate-800 hover:border-slate-700"
              }`}
            >
              {t.icon}
              <span>{t.label}</span>
              <span className="px-1.5 py-0.2 rounded bg-black/20 font-mono text-[10px]">{t.count}</span>
            </button>
          ))}
        </div>
      </section>

      {error && (
        <div className="rounded-xl border border-amber-500/40 bg-amber-950/20 p-4 text-xs text-amber-200 flex items-center justify-between gap-3">
          <span>{error}</span>
          <button onClick={() => setError(null)} className="text-amber-300 hover:text-white font-semibold">Dismiss</button>
        </div>
      )}

      <PlanLimitModal message={upgradeMessage} onClose={() => setUpgradeMessage(null)} />

      {activeTab === "LESSONS" && (
        <section className="grid lg:grid-cols-12 gap-5">
          <aside className="lg:col-span-4 rounded-2xl border border-slate-800 bg-slate-900/70 p-4 space-y-2 max-h-[75vh] overflow-y-auto">
            <div className="text-xs font-mono text-slate-400 pb-1">
              {section.id} Lessons ({isolated.lessons.length})
            </div>
            {loading && <div className="text-xs text-slate-400">Loading section-owned lessons...</div>}
            {!loading && isolated.lessons.length === 0 && (
              <div className="text-xs text-slate-400">
                No backend lesson records seeded yet for {section.id}. Switch to Simulators or Capstone tabs.
              </div>
            )}
            {isolated.lessons.map((ls: any, idx: number) => (
              <button
                key={ls.id}
                type="button"
                onClick={() => setSelectedLessonId(ls.id)}
                className={`w-full text-left rounded-xl border p-3 text-xs transition space-y-1 ${
                  activeLesson?.id === ls.id
                    ? "border-emerald-500/60 bg-emerald-500/10 text-white"
                    : "border-slate-800 bg-slate-950/80 text-slate-300 hover:border-slate-700"
                }`}
              >
                <div className="font-mono text-[10px] text-cyan-300">
                  {section.id} · Lesson {idx + 1} · {ls.estimated_minutes || 20}m
                </div>
                <div className="font-bold">{ls.title}</div>
              </button>
            ))}
          </aside>

          <div className="lg:col-span-8 space-y-4">
            {activeLesson ? (
              <div className="rounded-2xl border border-slate-800 bg-slate-900/75 p-5 space-y-4">
                <div className="space-y-1 border-b border-slate-800 pb-3">
                  <div className="text-[11px] font-mono text-emerald-400">
                    OWNING SECTION: {section.id} · {activeLesson.slug}
                  </div>
                  <h2 className="text-xl font-extrabold text-white">{activeLesson.title}</h2>
                  {activeLesson.summary && <p className="text-xs text-slate-400">{activeLesson.summary}</p>}
                </div>

                {Array.isArray(activeLesson.sections) && activeLesson.sections.length > 0 ? (
                  <AcademyRenderingEngine
                    lessonSlug={activeLesson.slug}
                    lessonTitle={activeLesson.title}
                    sections={activeLesson.sections}
                  />
                ) : (
                  <p className="text-xs text-slate-300">{activeLesson.summary}</p>
                )}
              </div>
            ) : (
              <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 text-xs text-slate-400">
                Select a {section.id}-owned lesson from the left navigation to begin.
              </div>
            )}
          </div>
        </section>
      )}

      {activeTab === "LABS" && (
        <section className="space-y-5">
          {activeLab && (
            <div className="rounded-2xl border border-cyan-500/40 bg-slate-900/95 p-6 space-y-5 shadow-xl">
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-800 pb-4">
                <div className="space-y-1">
                  <div className="inline-flex items-center gap-2 text-[11px] font-mono">
                    <span
                      className={`px-2 py-0.5 rounded font-bold ${
                        activeLab.kind === "GUIDED"
                          ? "bg-cyan-500/20 text-cyan-300"
                          : "bg-amber-500/20 text-amber-300"
                      }`}
                    >
                      {activeLab.kind === "GUIDED" ? "GUIDED TOPOLOGY LAB" : "NOC TROUBLESHOOTING TICKET"}
                    </span>
                    <span className="text-emerald-400">+{activeLab.data.xp_reward || 50} XP</span>
                    {activeLab.data.estimated_minutes && (
                      <span className="text-slate-400 inline-flex items-center gap-1">
                        <Clock className="w-3 h-3" /> {activeLab.data.estimated_minutes} min
                      </span>
                    )}
                    {activeLab.data.difficulty && (
                      <span className="text-rose-300">Difficulty: {activeLab.data.difficulty}</span>
                    )}
                  </div>
                  <h2 className="text-lg sm:text-xl font-extrabold text-white">{activeLab.data.title}</h2>
                </div>
                <button
                  type="button"
                  onClick={() => setActiveLab(null)}
                  className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-slate-700 bg-slate-950 text-xs text-slate-300 hover:text-white"
                >
                  <X className="w-3.5 h-3.5" /> Close Lab Workbench
                </button>
              </div>

              {activeLab.kind === "TROUBLESHOOTING" && activeLab.data.ticket_description && (
                <div className="rounded-xl border border-amber-500/35 bg-amber-950/20 p-4 space-y-2 text-xs">
                  <div className="font-mono font-bold text-amber-300">NOC INCIDENT BRIEFING</div>
                  <AcademyContentRenderer content={activeLab.data.ticket_description} />
                  {Array.isArray(activeLab.data.fault_codes_json) && activeLab.data.fault_codes_json.length > 0 && (
                    <div className="flex flex-wrap items-center gap-2 pt-2">
                      <span className="font-mono text-[11px] text-slate-400">Fault Signatures:</span>
                      {activeLab.data.fault_codes_json.map((fc: string) => {
                        const faultKey = `${activeLab.data.id}:${fc}`;
                        const cleared = Boolean(resolvedFaults[faultKey]);
                        return (
                          <button
                            key={fc}
                            type="button"
                            onClick={() =>
                              setResolvedFaults((prev) => ({ ...prev, [faultKey]: !prev[faultKey] }))
                            }
                            className={`px-2.5 py-1 rounded-md font-mono text-[11px] border transition ${
                              cleared
                                ? "border-emerald-500 bg-emerald-500/20 text-emerald-300"
                                : "border-rose-500/40 bg-rose-950/40 text-rose-200 hover:border-rose-400"
                            }`}
                          >
                            {cleared ? `✓ ${fc} (Isolated)` : `⚠ ${fc} (Click to Mark Isolated)`}
                          </button>
                        );
                      })}
                    </div>
                  )}
                </div>
              )}

              <div className="grid lg:grid-cols-12 gap-5">
                <div className="lg:col-span-6 space-y-4">
                  <div className="rounded-xl border border-slate-800 bg-slate-950 p-4 space-y-2.5 text-xs">
                    <div className="font-bold text-cyan-300 inline-flex items-center gap-1.5">
                      <Network className="w-4 h-4" /> Topology Devices &amp; Links
                    </div>
                    {Array.isArray(activeLab.data.topology_template_json?.nodes) &&
                    activeLab.data.topology_template_json.nodes.length > 0 ? (
                      <div className="grid sm:grid-cols-2 gap-2">
                        {activeLab.data.topology_template_json.nodes.map((node: any, idx: number) => (
                          <div
                            key={idx}
                            className="rounded-lg border border-slate-800 bg-slate-900/90 p-2.5 font-mono text-[11px]"
                          >
                            <div className="font-bold text-emerald-300">{node.name || `Node ${idx + 1}`}</div>
                            <div className="text-slate-400">{node.role || node.type || "Network Node"}</div>
                            {node.ip && <div className="text-cyan-300">{node.ip}</div>}
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-slate-400">Standard enterprise pod topology (SW1 — SW2 — R1 — Hosts).</p>
                    )}

                    {Array.isArray(activeLab.data.topology_template_json?.links) &&
                      activeLab.data.topology_template_json.links.length > 0 && (
                        <div className="pt-2 border-t border-slate-800/80 space-y-1 font-mono text-[11px] text-slate-300">
                          {activeLab.data.topology_template_json.links.map((lk: any, idx: number) => (
                            <div key={idx}>
                              • {lk.src} ({lk.src_if || "eth0"}) ⇄ {lk.dst} ({lk.dst_if || "Gi0/1"})
                            </div>
                          ))}
                        </div>
                      )}
                  </div>

                  {Array.isArray(activeLab.data.step_by_step_tasks_json) &&
                    activeLab.data.step_by_step_tasks_json.length > 0 && (
                      <div className="rounded-xl border border-slate-800 bg-slate-950 p-4 space-y-2.5 text-xs">
                        <div className="font-bold text-emerald-300">
                          Step-by-Step Execution Checklist ({activeLab.data.step_by_step_tasks_json.length} tasks)
                        </div>
                        <div className="space-y-2">
                          {activeLab.data.step_by_step_tasks_json.map((task: any, idx: number) => {
                            const stepKey = `${activeLab.data.id}:${idx}`;
                            const done = Boolean(completedLabSteps[stepKey]);
                            const text =
                              typeof task === "string"
                                ? task
                                : task.instruction || task.description || JSON.stringify(task);
                            const cmdHint = typeof task === "object" ? task.command || task.cli : null;
                            return (
                              <button
                                key={idx}
                                type="button"
                                onClick={() =>
                                  setCompletedLabSteps((prev) => ({ ...prev, [stepKey]: !prev[stepKey] }))
                                }
                                className={`w-full text-left rounded-lg border p-3 transition space-y-1 ${
                                  done
                                    ? "border-emerald-500/50 bg-emerald-500/10 text-slate-200"
                                    : "border-slate-800 bg-slate-900/90 text-slate-300 hover:border-slate-700"
                                }`}
                              >
                                <div className="flex items-start gap-2">
                                  <CheckCircle2
                                    className={`w-4 h-4 mt-0.5 shrink-0 ${
                                      done ? "text-emerald-400" : "text-slate-600"
                                    }`}
                                  />
                                  <span className="font-medium">
                                    Step {task.step || idx + 1}: {text}
                                  </span>
                                </div>
                                {cmdHint && (
                                  <div className="pl-6 font-mono text-[11px] text-cyan-300">{cmdHint}</div>
                                )}
                              </button>
                            );
                          })}
                        </div>
                      </div>
                    )}

                  {Array.isArray(activeLab.data.pfve_assertions_json) &&
                    activeLab.data.pfve_assertions_json.length > 0 && (
                      <div className="rounded-xl border border-slate-800 bg-slate-950 p-4 space-y-1.5 text-xs">
                        <div className="font-bold text-violet-300">PFVE Automated Grading Assertions</div>
                        {activeLab.data.pfve_assertions_json.map((a: any, idx: number) => (
                          <div key={idx} className="font-mono text-[11px] text-slate-300">
                            ✓ {typeof a === "string" ? a : a.description || a.assertion || JSON.stringify(a)}
                          </div>
                        ))}
                      </div>
                    )}
                </div>

                <div className="lg:col-span-6 rounded-xl border border-slate-800 bg-slate-950 p-4 flex flex-col justify-between space-y-3 text-xs">
                  <div className="space-y-2">
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-emerald-300 inline-flex items-center gap-1.5">
                        <Terminal className="w-4 h-4" /> Interactive Cisco IOS Verification Console
                      </span>
                      <span className="font-mono text-[10px] text-slate-400">Type &apos;help&apos; for commands</span>
                    </div>

                    <div className="flex flex-wrap gap-1.5">
                      {[
                        "show ip interface brief",
                        "show interfaces status",
                        "show interfaces trunk",
                        "show vlan brief",
                        "show mac address-table",
                      ].map((preset) => (
                        <button
                          key={preset}
                          type="button"
                          onClick={() => runLabCliCommand(preset)}
                          className="px-2 py-1 rounded bg-slate-900 border border-slate-800 font-mono text-[10px] text-cyan-300 hover:border-cyan-500/50"
                        >
                          {preset}
                        </button>
                      ))}
                    </div>

                    <div className="rounded-lg border border-slate-800 bg-black/90 p-3 font-mono text-[11px] text-emerald-200 h-64 overflow-y-auto space-y-3">
                      <div className="text-slate-400">
                        CyberRange IOS-XE Sandbox Ready — {activeLab.data.title}
                      </div>
                      {cliHistory.map((item, idx) => (
                        <div key={idx} className="space-y-1">
                          <div className="text-cyan-300">Switch# {item.cmd}</div>
                          <pre className="whitespace-pre-wrap text-slate-200">{item.out}</pre>
                        </div>
                      ))}
                    </div>
                  </div>

                  <form
                    onSubmit={(e) => {
                      e.preventDefault();
                      runLabCliCommand(cliInput);
                    }}
                    className="flex gap-2"
                  >
                    <input
                      type="text"
                      value={cliInput}
                      onChange={(e) => setCliInput(e.target.value)}
                      placeholder="Enter Cisco IOS verification or fix command..."
                      className="flex-1 rounded-lg border border-slate-800 bg-slate-900 px-3 py-2 font-mono text-xs text-white focus:border-emerald-500 focus:outline-none"
                    />
                    <button
                      type="submit"
                      className="inline-flex items-center gap-1 px-3.5 py-2 rounded-lg bg-emerald-500 text-slate-950 font-bold text-xs hover:bg-emerald-400"
                    >
                      <Play className="w-3.5 h-3.5" /> Run
                    </button>
                  </form>
                </div>
              </div>
            </div>
          )}

          <div className="grid md:grid-cols-2 gap-4">
            <div className="rounded-2xl border border-slate-800 bg-slate-900/75 p-5 space-y-3">
              <h2 className="text-sm font-bold text-cyan-300 inline-flex items-center gap-2">
                <Terminal className="w-4 h-4" /> {section.id} Guided Labs ({isolated.guided_labs.length} /{" "}
                {section.labs.guided} spec)
              </h2>
              {isolated.guided_labs.length === 0 ? (
                <p className="text-xs text-slate-400">
                  {section.labs.guided} guided labs registered in manifest for {section.id}.
                </p>
              ) : (
                isolated.guided_labs.map((lab: any, idx: number) => {
                  const isSelected = activeLab?.kind === "GUIDED" && activeLab.data.id === lab.id;
                  const taskCount = Array.isArray(lab.step_by_step_tasks_json)
                    ? lab.step_by_step_tasks_json.length
                    : 0;
                  return (
                    <button
                      key={lab.id}
                      type="button"
                      onClick={() => launchSandboxLab("guided", lab)}
                      disabled={launchingLabId === lab.id}
                      className={`w-full text-left rounded-xl border p-3.5 text-xs transition space-y-1.5 ${
                        isSelected
                          ? "border-cyan-400 bg-cyan-500/10"
                          : "border-slate-800 bg-slate-950 hover:border-cyan-500/50"
                      }`}
                    >
                      <div className="flex items-center justify-between font-mono text-[10px]">
                        <span className="text-emerald-400">
                          {section.id} · GUIDED-{String(idx + 1).padStart(2, "0")} · +{lab.xp_reward || 50} XP
                        </span>
                        <span className="text-cyan-300 inline-flex items-center gap-0.5 font-bold">
                          {launchingLabId === lab.id ? "Provisioning NetLab Pod..." : "Launch in Lab Sandbox"} <ChevronRight className="w-3.5 h-3.5" />
                        </span>
                      </div>
                      <div className="font-bold text-white">{lab.title}</div>
                      <div className="text-slate-400">
                        {taskCount} interactive tasks · {lab.estimated_minutes || 25} min topology sandbox
                      </div>
                    </button>
                  );
                })
              )}
            </div>

            <div className="rounded-2xl border border-slate-800 bg-slate-900/75 p-5 space-y-3">
              <h2 className="text-sm font-bold text-amber-300 inline-flex items-center gap-2">
                <Wrench className="w-4 h-4" /> {section.id} Troubleshooting Labs (
                {isolated.troubleshooting_labs.length} / {section.labs.troubleshooting} spec)
              </h2>
              {isolated.troubleshooting_labs.length === 0 ? (
                <p className="text-xs text-slate-400">
                  {section.labs.troubleshooting} troubleshooting scenarios registered in manifest for {section.id}.
                </p>
              ) : (
                isolated.troubleshooting_labs.map((lab: any, idx: number) => {
                  const isSelected = activeLab?.kind === "TROUBLESHOOTING" && activeLab.data.id === lab.id;
                  return (
                    <button
                      key={lab.id}
                      type="button"
                      onClick={() => launchSandboxLab("troubleshooting", lab)}
                      disabled={launchingLabId === lab.id}
                      className={`w-full text-left rounded-xl border p-3.5 text-xs transition space-y-1.5 ${
                        isSelected
                          ? "border-amber-400 bg-amber-500/10"
                          : "border-slate-800 bg-slate-950 hover:border-amber-500/50"
                      }`}
                    >
                      <div className="flex items-center justify-between font-mono text-[10px]">
                        <span className="text-amber-400">
                          {section.id} · TICKET-{String(idx + 1).padStart(2, "0")} · {lab.difficulty || "NOC"} · +
                          {lab.xp_reward || 65} XP
                        </span>
                        <span className="text-amber-300 inline-flex items-center gap-0.5 font-bold">
                          {launchingLabId === lab.id ? "Provisioning NetLab Pod..." : "Open in Lab Sandbox"} <ChevronRight className="w-3.5 h-3.5" />
                        </span>
                      </div>
                      <div className="font-bold text-white">{lab.title}</div>
                      {lab.ticket_description && (
                        <p className="text-slate-400 line-clamp-2">{lab.ticket_description}</p>
                      )}
                    </button>
                  );
                })
              )}
            </div>
          </div>
        </section>
      )}

      {activeTab === "FLASHCARDS" && (
        <section className="rounded-2xl border border-slate-800 bg-slate-900/75 p-6 space-y-4">
          <div className="flex items-center justify-between text-xs">
            <span className="font-bold text-white">{section.id} Active Recall Flashcards</span>
            <span className="font-mono text-slate-400">
              {isolated.flashcards.length > 0
                ? `${(cardIndex % isolated.flashcards.length) + 1} / ${isolated.flashcards.length}`
                : "0 cards"}
            </span>
          </div>
          {activeCard ? (
            <div className="space-y-4">
              <FlashcardRenderer
                frontPrompt={activeCard.front_prompt}
                backAnswer={activeCard.back_answer}
                cliHint={activeCard.cli_syntax_hint}
                flipped={cardFlipped}
                onFlip={() => setCardFlipped((f) => !f)}
              />
              <div className="flex justify-between">
                <button
                  type="button"
                  onClick={() => {
                    setCardFlipped(false);
                    setCardIndex((i) => (i - 1 + isolated.flashcards.length) % isolated.flashcards.length);
                  }}
                  className="px-3 py-1.5 rounded-lg border border-slate-700 text-xs text-slate-200 hover:border-slate-500"
                >
                  Previous Card
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setCardFlipped(false);
                    setCardIndex((i) => (i + 1) % isolated.flashcards.length);
                  }}
                  className="px-3 py-1.5 rounded-lg bg-emerald-500 text-slate-950 font-bold text-xs hover:bg-emerald-400"
                >
                  Next Card
                </button>
              </div>
            </div>
          ) : (
            <p className="text-xs text-slate-400">No active-recall flashcards are assigned to {section.id} — review the lesson summaries and knowledge checks.</p>
          )}
        </section>
      )}

      {activeTab === "SIMULATORS" && (
        <section key={`simulators-tab-${section.id}`} className="space-y-6">
          {resolvedSimulators.length > 0 ? (
            resolvedSimulators.map(({ id, entry }) => (
              <div key={id} className="space-y-2">
                <div className="flex items-center justify-between text-xs font-mono text-slate-400 px-1">
                  <span className="text-cyan-300 font-bold">{id}</span>
                  <span>{entry.description}</span>
                </div>
                {entry.render?.()}
              </div>
            ))
          ) : (
            <div className="rounded-2xl border border-slate-800 bg-slate-900/75 p-6 text-xs text-slate-300">
              No simulators are scoped to <strong>{section.id}</strong>. All interactive workbenches are strictly
              isolated to their owning sections.
            </div>
          )}
        </section>
      )}

      {activeTab === "QUIZZES" && (
        <section className="rounded-2xl border border-slate-800 bg-slate-900/75 p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-3">
            <h2 className="text-sm font-bold text-white">
              {section.id} Knowledge Checks ({isolated.knowledge_checks.length}) &amp; Section Exam (
              {examQuestions.length || section.quizzes.section_quiz} questions · Pass {section.quizzes.pass_threshold}%)
            </h2>
            <div className="flex gap-2 text-xs">
              <button
                type="button"
                onClick={() => setQuizMode("CHECKS")}
                className={`px-3 py-1 rounded-lg font-bold border transition ${
                  quizMode === "CHECKS"
                    ? "bg-emerald-500 text-slate-950 border-emerald-400"
                    : "bg-slate-950 text-slate-300 border-slate-800"
                }`}
              >
                Knowledge Checks ({isolated.knowledge_checks.length})
              </button>
              <button
                type="button"
                onClick={() => setQuizMode("EXAM")}
                className={`px-3 py-1 rounded-lg font-bold border transition ${
                  quizMode === "EXAM"
                    ? "bg-amber-400 text-slate-950 border-amber-300"
                    : "bg-slate-950 text-slate-300 border-slate-800"
                }`}
              >
                Boson Section Exam ({examQuestions.length})
              </button>
            </div>
          </div>

          {quizMode === "CHECKS" ? (
            isolated.knowledge_checks.length === 0 ? (
              <p className="text-xs text-slate-400">
                Manifest target: {section.quizzes.knowledge_checks} knowledge checks and {section.quizzes.section_quiz}{" "}
                Boson-level exam items for {section.id}.
              </p>
            ) : (
              <div className="space-y-3">
                {isolated.knowledge_checks.slice(0, kcLimit).map((kc: any) => {
                  const selected = kcAnswers[kc.id] || [];
                  const res = kcResults[kc.id];
                  const opts = Array.isArray(kc.options_json) ? kc.options_json : [];
                  const isMulti =
                    Boolean(kc.is_multi_select) ||
                    String(kc.question_type || "").toUpperCase() === "MULTI_SELECT";
                  return (
                    <QuizQuestionRenderer
                      key={kc.id}
                      headerLabel={`${section.id} · ${kc.lessonTitle || "Lesson Check"}`}
                      prompt={kc.prompt || kc.question_text || ""}
                      options={opts.map((opt: any) => ({
                        key: String(opt.key || opt.id || opt),
                        text: String(opt.text || opt.label || opt),
                      }))}
                      selectedKeys={selected}
                      multiSelect={isMulti}
                      onSelectOption={(key) => toggleKcOption(kc.id, key, isMulti)}
                      footer={
                        <div className="flex items-center justify-between pt-1">
                          <button
                            type="button"
                            onClick={() => submitKnowledgeCheck(kc)}
                            className="px-3 py-1 rounded-lg bg-emerald-500 text-slate-950 font-bold text-[11px] hover:bg-emerald-400"
                          >
                            Verify Answer
                          </button>
                          {res && (
                            <span
                              className={`font-mono font-bold text-xs ${
                                res.correct ? "text-emerald-400" : "text-rose-400"
                              }`}
                            >
                              {res.correct
                                ? "CORRECT"
                                : `INCORRECT (Expected: ${(res.correct_answers || []).join(", ")})`}
                            </span>
                          )}
                        </div>
                      }
                    />
                  );
                })}
                {kcLimit < isolated.knowledge_checks.length && (
                  <button
                    type="button"
                    onClick={() => setKcLimit((n) => n + 25)}
                    className="w-full py-2.5 rounded-xl border border-slate-700 bg-slate-950 text-xs font-bold text-cyan-300 hover:border-cyan-500/50"
                  >
                    Load More Knowledge Checks ({kcLimit} of {isolated.knowledge_checks.length} shown)
                  </button>
                )}
              </div>
            )
          ) : examQuestions.length === 0 ? (
            <p className="text-xs text-slate-400">No section exam questions loaded for {section.id}.</p>
          ) : (
            <div className="space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-500/30 bg-amber-950/15 p-4 text-xs">
                <div>
                  <div className="font-bold text-amber-300">{activeExam?.title || `${section.id} Section Exam`}</div>
                  <div className="text-slate-300">
                    {examQuestions.length} Questions · Time Limit: {activeExam?.time_limit_minutes || 60} min · Pass
                    Threshold: {section.quizzes.pass_threshold}%
                  </div>
                </div>
                {examSubmitted ? (
                  <div className="font-mono font-bold text-sm">
                    <span
                      className={
                        examScore.pct >= section.quizzes.pass_threshold ? "text-emerald-400" : "text-rose-400"
                      }
                    >
                      SCORE: {examScore.correct}/{examScore.total} ({examScore.pct}%) —{" "}
                      {examScore.pct >= section.quizzes.pass_threshold ? "PASSED" : "REVIEW REQUIRED"}
                    </span>
                  </div>
                ) : (
                  <button
                    type="button"
                    onClick={() => setExamSubmitted(true)}
                    className="px-4 py-2 rounded-lg bg-amber-400 text-slate-950 font-bold text-xs hover:bg-amber-300"
                  >
                    Submit Section Exam
                  </button>
                )}
              </div>

              {examQuestions.map((q: any, idx: number) => {
                const selected = examAnswers[q.id] || [];
                const expected: string[] = Array.isArray(q.correct_answers_json) ? q.correct_answers_json : [];
                const opts = Array.isArray(q.options_json) ? q.options_json : [];
                const isMulti = String(q.question_type || "").toUpperCase() === "MULTI_SELECT";
                return (
                  <QuizQuestionRenderer
                    key={q.id}
                    headerLabel={`${section.id} Exam Q${idx + 1} of ${examQuestions.length}`}
                    prompt={q.prompt || ""}
                    options={opts.map((opt: any) => ({
                      key: String(opt.key || opt.id || opt),
                      text: String(opt.text || opt.label || opt),
                    }))}
                    selectedKeys={selected}
                    multiSelect={isMulti}
                    onSelectOption={(key) => toggleExamOption(q.id, key, isMulti)}
                    footer={
                      examSubmitted ? (
                        <div className="text-xs font-mono pt-1">
                          <span className="text-emerald-400">Expected Answer: {expected.join(", ")}</span>
                        </div>
                      ) : undefined
                    }
                  />
                );
              })}
            </div>
          )}
        </section>
      )}

      {activeTab === "CAPSTONE" && (
        <section className="space-y-5">
          <div className="rounded-2xl border border-emerald-500/30 bg-slate-900/80 p-5 space-y-2">
            <div className="text-xs font-mono text-emerald-400">CAPSTONE ID: {section.capstones}</div>
            <h2 className="text-lg font-extrabold text-white">{section.title} — Section Capstone</h2>
            <p className="text-xs text-slate-300">
              Completing <strong>{section.capstones}</strong> awards <strong>{section.badge_reward}</strong> and{" "}
              <strong>+{section.xp_reward} XP</strong> exclusively under {section.id}.
            </p>
          </div>

          <div className="grid lg:grid-cols-2 gap-5">
            <div className="space-y-3">
              <h3 className="text-sm font-bold text-cyan-300 inline-flex items-center gap-2">
                <FileText className="w-4 h-4" /> {section.id} Cheat Sheets ({isolated.cheat_sheets.length})
              </h3>
              {isolated.cheat_sheets.map((cs: any) => (
                <CheatSheetCard
                  key={cs.id}
                  category={cs.category || section.id}
                  title={cs.title}
                  contentMarkdown={cs.content_markdown}
                  iosCommands={Array.isArray(cs.ios_commands_json) ? cs.ios_commands_json : []}
                />
              ))}
            </div>

            <div className="space-y-3">
              <h3 className="text-sm font-bold text-amber-300 inline-flex items-center gap-2">
                <HelpCircle className="w-4 h-4" /> {section.id} Interview Prep ({isolated.interview_questions.length})
              </h3>
              {isolated.interview_questions.map((iq: any, idx: number) => (
                <InterviewQuestionCard
                  key={iq.id}
                  index={idx}
                  seniority={iq.seniority_level || "CCNA / NOC Engineer"}
                  question={iq.question}
                  idealAnswer={iq.ideal_answer || iq.answer || ""}
                  talkingPoints={Array.isArray(iq.talking_points_json) ? iq.talking_points_json : []}
                />
              ))}
            </div>
          </div>
        </section>
      )}
    </main>
  );
}

export default function IsolatedCcnaV2WorkspacePage() {
  return (
    <Suspense
      fallback={
        <main className="max-w-7xl mx-auto px-4 py-12 text-xs font-mono text-slate-400">
          Initializing strict section-isolated CCNA V2 workspace...
        </main>
      }
    >
      <IsolatedCcnaV2WorkspaceContent />
    </Suspense>
  );
}
