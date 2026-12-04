"use client";

import React, { Suspense, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { api } from "@/lib/api";
import {
  buildSectionHref,
  DOMAIN_REGISTRY,
  isolateSectionBundleStrict,
  normalizeDomainSlug,
  normalizeSectionKey,
  SECTION_REGISTRY,
} from "@/lib/ccnaV2Manifest";
import { AcademyRenderingEngine } from "@/components/academy/AcademyRenderingEngine";
import { IPv4MasteryStudio } from "@/components/academy/IPv4MasteryStudio";
import {
  DomainBoundaryExplorer,
  EthernetFrameVisualizer,
  SwitchForwardingSimulator,
} from "@/components/academy/EthernetSwitchingSimulators";
import { D1S6CompleteWorkbenchSuite } from "@/components/academy/D1S6IPv6Workbenches";
import { D1S7CompleteWorkbenchSuite } from "@/components/academy/D1S7ArpIcmpWorkbenches";
import { D1S8CompleteWorkbenchSuite } from "@/components/academy/D1S8TransportWorkbenches";
import { D1S9CompleteWorkbenchSuite } from "@/components/academy/D1S9ProtocolsWorkbenches";
import { D1S10CompleteWorkbenchSuite } from "@/components/academy/D1S10WirelessWorkbenches";
import { D1S11CompleteWorkbenchSuite } from "@/components/academy/D1S11CloudVirtWorkbenches";
import { D1S12CompleteWorkbenchSuite } from "@/components/academy/D1S12SecurityWorkbenches";
import { D2S1CompleteWorkbenchSuite } from "@/components/academy/D2S1SwitchingWorkbenches";
import { D2S2CompleteWorkbenchSuite } from "@/components/academy/D2S2VlanWorkbenches";
import {
  AlertTriangle,
  ArrowLeft,
  Award,
  BookOpen,
  Cpu,
  FileText,
  HelpCircle,
  Layers,
  ShieldCheck,
  Terminal,
  Wrench,
} from "lucide-react";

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
  const searchParams = useSearchParams();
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

  const [kcAnswers, setKcAnswers] = useState<Record<string, string[]>>({});
  const [kcResults, setKcResults] = useState<Record<string, any>>({});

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

  const tabs: { id: WorkspaceTab; label: string; count: number; icon: React.ReactNode }[] = [
    { id: "LESSONS", label: "Lessons", count: isolated.lessons.length, icon: <BookOpen className="w-3.5 h-3.5" /> },
    {
      id: "LABS",
      label: "Labs",
      count: isolated.guided_labs.length + isolated.troubleshooting_labs.length,
      icon: <Wrench className="w-3.5 h-3.5" />,
    },
    { id: "FLASHCARDS", label: "Flashcards", count: isolated.flashcards.length, icon: <Layers className="w-3.5 h-3.5" /> },
    { id: "SIMULATORS", label: "Simulators", count: isolated.simulators.length, icon: <Cpu className="w-3.5 h-3.5" /> },
    {
      id: "QUIZZES",
      label: "Quizzes & Checks",
      count: isolated.knowledge_checks.length + isolated.exams.length,
      icon: <HelpCircle className="w-3.5 h-3.5" />,
    },
    {
      id: "CAPSTONE",
      label: "Capstone & Reference",
      count: isolated.cheat_sheets.length + isolated.interview_questions.length + 1,
      icon: <Award className="w-3.5 h-3.5" />,
    },
  ];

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
      // ignore offline evaluation error
    }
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
        <div className="rounded-xl border border-amber-500/40 bg-amber-950/20 p-4 text-xs text-amber-200">
          Backend bundle notice: {error}. Section-owned interactive simulators remain active below.
        </div>
      )}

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
        <section className="grid md:grid-cols-2 gap-4">
          <div className="rounded-2xl border border-slate-800 bg-slate-900/75 p-5 space-y-3">
            <h2 className="text-sm font-bold text-cyan-300 inline-flex items-center gap-2">
              <Terminal className="w-4 h-4" /> {section.id} Guided Labs ({isolated.guided_labs.length} / {section.labs.guided} spec)
            </h2>
            {isolated.guided_labs.length === 0 ? (
              <p className="text-xs text-slate-400">
                {section.labs.guided} guided labs registered in manifest for {section.id}.
              </p>
            ) : (
              isolated.guided_labs.map((lab: any) => (
                <div key={lab.id} className="rounded-xl border border-slate-800 bg-slate-950 p-3.5 text-xs space-y-1">
                  <div className="font-mono text-[10px] text-emerald-400">{section.id} · {lab.slug}</div>
                  <div className="font-bold text-white">{lab.title}</div>
                  <p className="text-slate-400">{lab.summary || lab.objective}</p>
                </div>
              ))
            )}
          </div>

          <div className="rounded-2xl border border-slate-800 bg-slate-900/75 p-5 space-y-3">
            <h2 className="text-sm font-bold text-amber-300 inline-flex items-center gap-2">
              <Wrench className="w-4 h-4" /> {section.id} Troubleshooting Labs ({isolated.troubleshooting_labs.length} / {section.labs.troubleshooting} spec)
            </h2>
            {isolated.troubleshooting_labs.length === 0 ? (
              <p className="text-xs text-slate-400">
                {section.labs.troubleshooting} troubleshooting scenarios registered in manifest for {section.id}.
              </p>
            ) : (
              isolated.troubleshooting_labs.map((lab: any) => (
                <div key={lab.id} className="rounded-xl border border-slate-800 bg-slate-950 p-3.5 text-xs space-y-1">
                  <div className="font-mono text-[10px] text-amber-400">{section.id} · {lab.slug}</div>
                  <div className="font-bold text-white">{lab.title}</div>
                  <p className="text-slate-400">{lab.symptom || lab.summary}</p>
                </div>
              ))
            )}
          </div>
        </section>
      )}

      {activeTab === "FLASHCARDS" && (
        <section className="rounded-2xl border border-slate-800 bg-slate-900/75 p-6 space-y-4">
          <div className="flex items-center justify-between text-xs">
            <span className="font-bold text-white">{section.id} Active Recall Flashcards</span>
            <span className="font-mono text-slate-400">
              {isolated.flashcards.length > 0 ? `${(cardIndex % isolated.flashcards.length) + 1} / ${isolated.flashcards.length}` : "0 cards"}
            </span>
          </div>
          {activeCard ? (
            <div className="space-y-4">
              <div
                onClick={() => setCardFlipped((f) => !f)}
                className="cursor-pointer rounded-2xl border border-cyan-500/30 bg-slate-950 p-8 min-h-[180px] flex flex-col justify-center items-center text-center space-y-3"
              >
                <span className="text-[10px] font-mono uppercase tracking-wider text-emerald-400">
                  {section.id} · {cardFlipped ? "Answer" : "Prompt (Click to Flip)"}
                </span>
                <p className="text-sm sm:text-base font-bold text-white max-w-2xl">
                  {cardFlipped ? activeCard.back_answer : activeCard.front_prompt}
                </p>
              </div>
              <div className="flex justify-between">
                <button
                  type="button"
                  onClick={() => {
                    setCardFlipped(false);
                    setCardIndex((i) => (i - 1 + isolated.flashcards.length) % isolated.flashcards.length);
                  }}
                  className="px-3 py-1.5 rounded-lg border border-slate-700 text-xs text-slate-200"
                >
                  Previous Card
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setCardFlipped(false);
                    setCardIndex((i) => (i + 1) % isolated.flashcards.length);
                  }}
                  className="px-3 py-1.5 rounded-lg bg-emerald-500 text-slate-950 font-bold text-xs"
                >
                  Next Card
                </button>
              </div>
            </div>
          ) : (
            <p className="text-xs text-slate-400">No flashcards seeded for {section.id} yet.</p>
          )}
        </section>
      )}

      {activeTab === "SIMULATORS" && (
        <section key={`simulators-tab-${section.id}`} className="space-y-4">
          {section.id === "D1-S4" && (
            <div className="space-y-4">
              <EthernetFrameVisualizer />
              <SwitchForwardingSimulator />
              <DomainBoundaryExplorer />
            </div>
          )}
          {section.simulators.includes("IPv4MasteryStudio") && <IPv4MasteryStudio />}
          {section.id === "D1-S6" && <D1S6CompleteWorkbenchSuite />}
          {section.id === "D1-S7" && <D1S7CompleteWorkbenchSuite />}
          {section.id === "D1-S8" && <D1S8CompleteWorkbenchSuite />}
          {section.id === "D1-S9" && <D1S9CompleteWorkbenchSuite />}
          {section.id === "D1-S10" && <D1S10CompleteWorkbenchSuite />}
          {section.id === "D1-S11" && <D1S11CompleteWorkbenchSuite />}
          {section.id === "D1-S12" && <D1S12CompleteWorkbenchSuite />}
          {section.id === "D2-S1" && <D2S1CompleteWorkbenchSuite />}
          {section.id === "D2-S2" && <D2S2CompleteWorkbenchSuite />}
          {section.simulators.length === 0 && (
            <div className="rounded-2xl border border-slate-800 bg-slate-900/75 p-6 text-xs text-slate-300">
              No simulators are scoped to <strong>{section.id}</strong>. Simulators from D1-S4 through D1-S12 are
              strictly isolated to their owning sections.
            </div>
          )}
        </section>
      )}

      {activeTab === "QUIZZES" && (
        <section className="rounded-2xl border border-slate-800 bg-slate-900/75 p-5 space-y-3">
          <h2 className="text-sm font-bold text-white">
            {section.id} Knowledge Checks ({isolated.knowledge_checks.length}) &amp; Section Exam Spec ({section.quizzes.section_quiz} questions · Pass {section.quizzes.pass_threshold}%)
          </h2>
          {isolated.knowledge_checks.length === 0 ? (
            <p className="text-xs text-slate-400">
              Manifest target: {section.quizzes.knowledge_checks} knowledge checks and {section.quizzes.section_quiz} Boson-level exam items for {section.id}.
            </p>
          ) : (
            <div className="space-y-3">
              {isolated.knowledge_checks.slice(0, 20).map((kc: any) => {
                const selected = kcAnswers[kc.id] || [];
                const res = kcResults[kc.id];
                const opts = Array.isArray(kc.options_json) ? kc.options_json : [];
                return (
                  <div key={kc.id} className="rounded-xl border border-slate-800 bg-slate-950 p-4 text-xs space-y-2">
                    <div className="font-mono text-[10px] text-cyan-300">{section.id} · {kc.lessonTitle}</div>
                    <div className="font-bold text-white">{kc.question_text}</div>
                    <div className="space-y-1.5">
                      {opts.map((opt: any) => {
                        const key = String(opt.key || opt.id || opt);
                        const label = String(opt.text || opt.label || opt);
                        const active = selected.includes(key);
                        return (
                          <button
                            key={key}
                            type="button"
                            onClick={() => toggleKcOption(kc.id, key, Boolean(kc.is_multi_select))}
                            className={`w-full text-left px-3 py-2 rounded-lg border transition ${
                              active
                                ? "border-emerald-500 bg-emerald-500/15 text-white"
                                : "border-slate-800 bg-slate-900 text-slate-300"
                            }`}
                          >
                            <strong className="font-mono mr-2">{key}.</strong> {label}
                          </button>
                        );
                      })}
                    </div>
                    <div className="flex items-center justify-between pt-1">
                      <button
                        type="button"
                        onClick={() => submitKnowledgeCheck(kc)}
                        className="px-3 py-1 rounded-lg bg-emerald-500 text-slate-950 font-bold text-[11px]"
                      >
                        Verify Answer
                      </button>
                      {res && (
                        <span className={`font-mono font-bold ${res.correct ? "text-emerald-400" : "text-rose-400"}`}>
                          {res.correct ? "CORRECT" : `INCORRECT (Expected: ${(res.correct_answers || []).join(", ")})`}
                        </span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </section>
      )}

      {activeTab === "CAPSTONE" && (
        <section className="space-y-4">
          <div className="rounded-2xl border border-emerald-500/30 bg-slate-900/80 p-5 space-y-2">
            <div className="text-xs font-mono text-emerald-400">CAPSTONE ID: {section.capstones}</div>
            <h2 className="text-lg font-extrabold text-white">{section.title} — Section Capstone</h2>
            <p className="text-xs text-slate-300">
              Completing <strong>{section.capstones}</strong> awards <strong>{section.badge_reward}</strong> and{" "}
              <strong>+{section.xp_reward} XP</strong> exclusively under {section.id}.
            </p>
          </div>

          <div className="grid md:grid-cols-2 gap-4">
            <div className="rounded-2xl border border-slate-800 bg-slate-900/75 p-5 space-y-2">
              <h3 className="text-sm font-bold text-cyan-300 inline-flex items-center gap-2">
                <FileText className="w-4 h-4" /> {section.id} Cheat Sheets ({isolated.cheat_sheets.length})
              </h3>
              {isolated.cheat_sheets.map((cs: any) => (
                <div key={cs.id} className="rounded-xl border border-slate-800 bg-slate-950 p-3 text-xs">
                  <div className="font-bold text-white">{cs.title}</div>
                </div>
              ))}
            </div>

            <div className="rounded-2xl border border-slate-800 bg-slate-900/75 p-5 space-y-2">
              <h3 className="text-sm font-bold text-amber-300 inline-flex items-center gap-2">
                <HelpCircle className="w-4 h-4" /> {section.id} Interview Prep ({isolated.interview_questions.length})
              </h3>
              {isolated.interview_questions.map((iq: any) => (
                <div key={iq.id} className="rounded-xl border border-slate-800 bg-slate-950 p-3 text-xs space-y-1">
                  <div className="font-bold text-white">{iq.question}</div>
                  <div className="text-slate-400">{iq.answer}</div>
                </div>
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
        <main className="max-w-7xl mx-auto px-4 sm:px-6 py-8 text-xs text-slate-400">
          Loading isolated CCNA V2 section workspace...
        </main>
      }
    >
      <IsolatedCcnaV2WorkspaceContent />
    </Suspense>
  );
}
