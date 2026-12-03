"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { api } from "@/lib/api";
import {
  ArrowLeft, Award, BookOpen, CheckCircle2, Cpu, FileText,
  HelpCircle, Layers, Search, ShieldAlert, Sparkles, Terminal, Wrench
} from "lucide-react";
import {
  ACADEMY_COMPONENT_REGISTRY,
  renderLessonVisualizersForSlug,
} from "@/components/academy/AcademyComponentRegistry";
import {
  EthernetFrameVisualizer,
  SwitchForwardingSimulator,
  DomainBoundaryExplorer,
} from "@/components/academy/EthernetSwitchingSimulators";

type SectionFilter = "ALL" | "D1-S1" | "D1-S2" | "D1-S3" | "D1-S4";
type TabKey = "LESSONS" | "VISUALIZERS" | "FLASHCARDS" | "LABS" | "INTERVIEW" | "CHEATSHEETS" | "EXAM";

function classifySection(displayOrder: number, slug: string): SectionFilter {
  const s = (slug || "").toLowerCase();
  if (s.startsWith("d1-s4") || displayOrder >= 34) return "D1-S4";
  if (s.startsWith("d1-s3") || displayOrder >= 23) return "D1-S3";
  if (s.startsWith("d1-s2") || displayOrder >= 12) return "D1-S2";
  return "D1-S1";
}

export default function AcademyDomainStudioPage() {
  const params = useParams();
  const domainCode = String(params?.code || "DOMAIN_1").toUpperCase();

  const [bundle, setBundle] = useState<any>(null);
  const [progress, setProgress] = useState<any>(null);
  const [studentId, setStudentId] = useState<string>("student-demo");
  const [error, setError] = useState<string | null>(null);

  const [sectionFilter, setSectionFilter] = useState<SectionFilter>("D1-S4");
  const [activeTab, setActiveTab] = useState<TabKey>("LESSONS");
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [selectedLessonId, setSelectedLessonId] = useState<string | null>(null);

  // Knowledge Check state
  const [kcAnswers, setKcAnswers] = useState<Record<string, string[]>>({});
  const [kcResults, setKcResults] = useState<Record<string, any>>({});

  // Flashcard state
  const [cardIndex, setCardIndex] = useState<number>(0);
  const [cardFlipped, setCardFlipped] = useState<boolean>(false);

  // Exam state
  const [selectedExamId, setSelectedExamId] = useState<string | null>(null);
  const [examAnswers, setExamAnswers] = useState<Record<string, string[]>>({});
  const [examResult, setExamResult] = useState<any>(null);
  const [submittingExam, setSubmittingExam] = useState<boolean>(false);

  useEffect(() => {
    let mounted = true;
    async function load() {
      try {
        let resolvedStudentId = "student-demo";
        try {
          const me = await api.get("/auth/me");
          if (me.data?.id) resolvedStudentId = String(me.data.id);
        } catch {
          // fallback if unauthenticated preview
        }
        if (!mounted) return;
        setStudentId(resolvedStudentId);

        const res = await api.get(`/academy/domains/${domainCode}/bundle`);
        if (!mounted) return;
        setBundle(res.data);

        const d1s4Lessons = (res.data.lessons || []).filter(
          (l: any) => classifySection(l.display_order, l.slug) === "D1-S4"
        );
        if (d1s4Lessons.length > 0) {
          setSelectedLessonId(d1s4Lessons[0].id);
        } else if ((res.data.lessons || []).length > 0) {
          setSelectedLessonId(res.data.lessons[0].id);
        }

        const exams = res.data.exams || [];
        if (exams.length > 0) {
          setSelectedExamId(exams[exams.length - 1].id);
        }

        try {
          const progRes = await api.get(`/academy/progress/${resolvedStudentId}/${res.data.domain.id}`);
          if (mounted) setProgress(progRes.data);
        } catch {
          // progress initializes on first action
        }
      } catch (err: any) {
        if (mounted) {
          setError(err?.response?.data?.detail || "Unable to load Domain curriculum bundle.");
        }
      }
    }
    load();
    return () => {
      mounted = false;
    };
  }, [domainCode]);

  const recordProgress = async (artifactType: string, artifactId: string, xpDelta = 10) => {
    if (!bundle?.domain?.id) return;
    try {
      const res = await api.post("/academy/progress", {
        student_id: studentId,
        domain_id: bundle.domain.id,
        artifact_type: artifactType,
        artifact_id: artifactId,
        xp_delta: xpDelta,
      });
      setProgress(res.data);
    } catch {
      // ignore offline error
    }
  };

  const filteredLessons = useMemo(() => {
    if (!bundle?.lessons) return [];
    return bundle.lessons.filter((l: any) => {
      const sec = classifySection(l.display_order, l.slug);
      const matchesSection = sectionFilter === "ALL" || sec === sectionFilter;
      const q = searchQuery.trim().toLowerCase();
      const matchesQuery =
        !q ||
        l.title.toLowerCase().includes(q) ||
        (l.summary || "").toLowerCase().includes(q) ||
        l.slug.toLowerCase().includes(q);
      return matchesSection && matchesQuery;
    });
  }, [bundle, sectionFilter, searchQuery]);

  const activeLesson = useMemo(() => {
    if (!filteredLessons.length) return null;
    return filteredLessons.find((l: any) => l.id === selectedLessonId) || filteredLessons[0];
  }, [filteredLessons, selectedLessonId]);

  const filteredFlashcards = useMemo(() => {
    const cards = bundle?.flashcards || [];
    const q = searchQuery.trim().toLowerCase();
    return cards.filter((c: any) => {
      if (sectionFilter === "D1-S4" && c.display_order < 100 && cards.length > 40) return false;
      return !q || c.front_prompt.toLowerCase().includes(q) || c.back_answer.toLowerCase().includes(q);
    });
  }, [bundle, sectionFilter, searchQuery]);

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
        student_id: studentId,
        check_id: check.id,
        selected_answers: selected,
      });
      setKcResults((prev) => ({ ...prev, [check.id]: res.data }));
      if (res.data.correct) {
        await recordProgress("KNOWLEDGE_CHECK", check.id, 15);
      }
    } catch {
      // ignore
    }
  };

  const submitExam = async (exam: any) => {
    setSubmittingExam(true);
    try {
      const res = await api.post("/academy/exams/evaluate", {
        student_id: studentId,
        exam_id: exam.id,
        answers: examAnswers,
      });
      setExamResult(res.data);
    } finally {
      setSubmittingExam(false);
    }
  };

  if (error) {
    return (
      <main className="max-w-6xl mx-auto px-4 py-12 space-y-4">
        <Link href="/academy" className="inline-flex items-center gap-1.5 text-xs text-emerald-400 hover:underline">
          <ArrowLeft className="w-4 h-4" /> Back to Academy Hub
        </Link>
        <div className="rounded-xl border border-rose-500/40 bg-rose-500/10 p-6 text-sm text-rose-200">
          {error}
        </div>
      </main>
    );
  }

  if (!bundle) {
    return (
      <main className="max-w-7xl mx-auto px-4 py-12 text-slate-400 text-sm">
        Loading CyberRange Academy {domainCode} Curriculum &amp; Interactive Labs...
      </main>
    );
  }

  const { domain, objectives, flashcards, guided_labs, troubleshooting_labs, interview_questions, cheat_sheets, exams } = bundle;
  const activeExam = exams.find((e: any) => e.id === selectedExamId) || exams[0];
  const currentCard = filteredFlashcards[cardIndex % Math.max(filteredFlashcards.length, 1)];
  const d1s4Count = (bundle.lessons || []).filter((l: any) => classifySection(l.display_order, l.slug) === "D1-S4").length;

  return (
    <main className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      {/* Top Breadcrumb & Domain Hero */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link href="/academy" className="inline-flex items-center gap-1.5 text-xs font-semibold text-emerald-400 hover:text-emerald-300">
          <ArrowLeft className="w-4 h-4" /> Back to 17-Module Academy Hub
        </Link>
        <div className="text-[11px] font-mono text-slate-400">
          Registry Components Active: <span className="text-emerald-400">{Object.keys(ACADEMY_COMPONENT_REGISTRY).length}</span>
        </div>
      </div>

      <section className="rounded-2xl border border-emerald-500/30 bg-gradient-to-br from-slate-900 via-slate-950 to-slate-900 p-6 space-y-5">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="space-y-2 max-w-3xl">
            <div className="flex flex-wrap items-center gap-2">
              <span className="px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs font-bold">
                {domain.code} · {domain.exam_weight_pct}% CCNA Exam Weight
              </span>
              <span className="px-3 py-1 rounded-full bg-amber-500/15 border border-amber-500/30 text-amber-300 text-xs font-bold">
                Badge: Ethernet Explorer I · +150 XP
              </span>
            </div>
            <h1 className="text-2xl md:text-3xl font-bold text-white">{domain.title}</h1>
            <p className="text-xs sm:text-sm text-slate-300">{domain.description}</p>
          </div>

          {/* Readiness & Progress Telemetry */}
          <div className="grid grid-cols-3 gap-3 shrink-0">
            <div className="rounded-xl border border-slate-800 bg-slate-950 p-3.5 text-center">
              <div className="text-[11px] text-slate-400">Domain Mastery</div>
              <div className="text-xl font-extrabold text-emerald-400 mt-0.5">
                {Math.round(progress?.domain_completion_pct || 0)}%
              </div>
              <div className="text-[10px] text-slate-500 mt-0.5">
                {(progress?.completed_lesson_ids_json || []).length}/{bundle.lessons.length} Lessons
              </div>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-950 p-3.5 text-center">
              <div className="text-[11px] text-slate-400">D1-S4 Ethernet</div>
              <div className="text-xl font-extrabold text-cyan-400 mt-0.5">{d1s4Count} Lessons</div>
              <div className="text-[10px] text-slate-500 mt-0.5">Obj 1.13–1.16</div>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-950 p-3.5 text-center">
              <div className="text-[11px] text-slate-400">Earned XP</div>
              <div className="text-xl font-extrabold text-amber-400 mt-0.5">
                {progress?.total_xp_earned || 0} XP
              </div>
              <div className="text-[10px] text-slate-500 mt-0.5">
                {progress?.exam_passed ? "★ Certified" : "Pass >= 80%"}
              </div>
            </div>
          </div>
        </div>

        {/* Section Filter Pills + Search */}
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 pt-4 border-t border-slate-800/80">
          <div className="flex flex-wrap gap-1.5">
            {(
              [
                { id: "D1-S4", label: "D1-S4: Ethernet & LAN Switching (New)" },
                { id: "D1-S1", label: "D1-S1: Intro to Networking" },
                { id: "D1-S2", label: "D1-S2: Components & Topologies" },
                { id: "D1-S3", label: "D1-S3: OSI & TCP/IP Models" },
                { id: "ALL", label: `All Domain 1 (${bundle.lessons.length})` },
              ] as const
            ).map((sec) => (
              <button
                key={sec.id}
                onClick={() => setSectionFilter(sec.id)}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition ${
                  sectionFilter === sec.id
                    ? "border-emerald-500 bg-emerald-500/20 text-emerald-300"
                    : "border-slate-800 bg-slate-900/90 text-slate-400 hover:text-white"
                }`}
              >
                {sec.label}
              </button>
            ))}
          </div>

          <div className="relative w-full md:w-72">
            <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              placeholder="Search Ethernet, MAC, CAM, VLAN..."
              className="w-full rounded-lg border border-slate-800 bg-slate-950 pl-8 pr-3 py-1.5 text-xs text-white placeholder:text-slate-500"
            />
          </div>
        </div>
      </section>

      {/* Primary Studio Tabs */}
      <nav className="flex flex-wrap gap-2 border-b border-slate-800 pb-3">
        {(
          [
            { key: "LESSONS", label: `Lessons & Knowledge Checks (${filteredLessons.length})`, icon: BookOpen },
            { key: "VISUALIZERS", label: "Interactive Ethernet Simulators (3)", icon: Cpu },
            { key: "FLASHCARDS", label: `Active Recall Deck (${flashcards.length})`, icon: Layers },
            { key: "LABS", label: `Guided & T-Shoot Labs (${guided_labs.length + troubleshooting_labs.length})`, icon: Terminal },
            { key: "INTERVIEW", label: `Interview Prep (${interview_questions.length})`, icon: HelpCircle },
            { key: "CHEATSHEETS", label: `Cheat Sheets (${cheat_sheets.length})`, icon: FileText },
            { key: "EXAM", label: `Section Quiz & Capstone (${activeExam?.questions?.length || 40} Qs)`, icon: Award },
          ] as const
        ).map((t) => {
          const Icon = t.icon;
          return (
            <button
              key={t.key}
              onClick={() => setActiveTab(t.key)}
              className={`inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-bold border transition ${
                activeTab === t.key
                  ? "border-emerald-500 bg-emerald-500 text-slate-950"
                  : "border-slate-800 bg-slate-900/70 text-slate-300 hover:border-slate-700"
              }`}
            >
              <Icon className="w-3.5 h-3.5" /> {t.label}
            </button>
          );
        })}
      </nav>

      {/* TAB 1: LESSONS + INTERACTIVE VISUALIZERS + KNOWLEDGE CHECKS */}
      {activeTab === "LESSONS" && (
        <div className="grid lg:grid-cols-12 gap-6">
          <aside className="lg:col-span-4 space-y-2 max-h-[78vh] overflow-y-auto pr-1">
            {filteredLessons.map((lesson: any) => {
              const completed = (progress?.completed_lesson_ids_json || []).includes(lesson.id);
              const isSelected = activeLesson?.id === lesson.id;
              return (
                <button
                  key={lesson.id}
                  onClick={() => setSelectedLessonId(lesson.id)}
                  className={`w-full text-left rounded-xl border p-3.5 transition ${
                    isSelected
                      ? "border-emerald-500 bg-emerald-500/10"
                      : "border-slate-800 bg-slate-900/60 hover:border-slate-700"
                  }`}
                >
                  <div className="flex items-center justify-between text-[11px] font-mono">
                    <span className="text-emerald-400 font-bold">
                      {classifySection(lesson.display_order, lesson.slug)} · #{lesson.display_order}
                    </span>
                    {completed ? (
                      <span className="text-emerald-400 inline-flex items-center gap-1">
                        <CheckCircle2 className="w-3.5 h-3.5" /> Done
                      </span>
                    ) : (
                      <span className="text-slate-500">{lesson.estimated_minutes} min</span>
                    )}
                  </div>
                  <div className="text-sm font-bold text-white mt-1">{lesson.title}</div>
                  {lesson.summary && (
                    <p className="text-xs text-slate-400 mt-1 line-clamp-2">{lesson.summary}</p>
                  )}
                </button>
              );
            })}
          </aside>

          <div className="lg:col-span-8 space-y-6">
            {activeLesson ? (
              <>
                <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 space-y-4">
                  <div className="flex flex-wrap items-center justify-between gap-3">
                    <div>
                      <span className="text-xs font-mono text-emerald-400">
                        {classifySection(activeLesson.display_order, activeLesson.slug)} · {activeLesson.slug}
                      </span>
                      <h2 className="text-xl md:text-2xl font-bold text-white mt-0.5">{activeLesson.title}</h2>
                    </div>
                    <button
                      onClick={() => recordProgress("LESSON", activeLesson.id, 15)}
                      className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs"
                    >
                      <CheckCircle2 className="w-4 h-4" /> Mark Lesson Complete (+15 XP)
                    </button>
                  </div>
                  {activeLesson.summary && <p className="text-sm text-slate-300">{activeLesson.summary}</p>}
                </div>

                {/* Contextual Interactive Simulator */}
                {renderLessonVisualizersForSlug(activeLesson.slug, activeLesson.title)}

                {/* Lesson Sections */}
                {(activeLesson.sections || []).map((sec: any) => (
                  <article key={sec.id} className="rounded-xl border border-slate-800 bg-slate-900/60 p-5 space-y-3">
                    <div className="flex items-center justify-between">
                      <h3 className="text-base font-bold text-white">{sec.title}</h3>
                      <span className="px-2 py-0.5 rounded bg-slate-950 border border-slate-800 text-[10px] font-mono text-cyan-400">
                        {sec.section_type}
                      </span>
                    </div>
                    <div className="text-xs sm:text-sm text-slate-300 whitespace-pre-line leading-relaxed">
                      {sec.content_markdown}
                    </div>
                    {(sec.cli_examples_json || []).length > 0 && (
                      <div className="space-y-2 pt-2">
                        {sec.cli_examples_json.map((cli: any, idx: number) => (
                          <div key={idx} className="rounded-lg border border-slate-800 bg-slate-950 p-3 font-mono text-xs">
                            <div className="text-emerald-400 font-bold mb-1">{cli.title || "Cisco IOS CLI"}</div>
                            <pre className="text-slate-200 overflow-x-auto">{cli.commands || cli.output || JSON.stringify(cli, null, 2)}</pre>
                          </div>
                        ))}
                      </div>
                    )}
                    {(sec.diagrams_json || []).length > 0 && (
                      <div className="grid sm:grid-cols-2 gap-2 pt-2">
                        {sec.diagrams_json.map((diag: any, idx: number) => (
                          <div key={idx} className="rounded-lg border border-cyan-500/20 bg-cyan-500/5 p-3 text-xs">
                            <div className="font-bold text-cyan-300">{diag.title || diag.name || "Diagram"}</div>
                            <p className="text-slate-400 mt-1">{diag.description || diag.packet_flow}</p>
                          </div>
                        ))}
                      </div>
                    )}
                  </article>
                ))}

                {/* Lesson Knowledge Checks with Boson Explanations */}
                {(activeLesson.knowledge_checks || []).length > 0 && (
                  <section className="rounded-2xl border border-amber-500/30 bg-slate-900/80 p-6 space-y-5">
                    <div className="flex items-center justify-between">
                      <h3 className="text-base font-bold text-white flex items-center gap-2">
                        <Sparkles className="w-4 h-4 text-amber-400" /> Lesson Knowledge Checks ({activeLesson.knowledge_checks.length})
                      </h3>
                      <span className="text-xs text-slate-400">Boson-Depth Explanations Included</span>
                    </div>

                    {activeLesson.knowledge_checks.map((kc: any, idx: number) => {
                      const multi = kc.question_type === "MULTI_SELECT";
                      const chosen = kcAnswers[kc.id] || [];
                      const result = kcResults[kc.id];
                      return (
                        <div key={kc.id} className="rounded-xl border border-slate-800 bg-slate-950/90 p-4 space-y-3">
                          <div className="flex items-center justify-between text-[11px] font-mono">
                            <span className="text-amber-400">Question {idx + 1} · {kc.question_type}</span>
                            <span className="text-slate-500">{kc.difficulty}</span>
                          </div>
                          <p className="text-sm font-semibold text-white">{kc.prompt}</p>
                          <div className="space-y-1.5">
                            {(kc.options_json || []).map((opt: any) => {
                              const active = chosen.includes(opt.key);
                              return (
                                <button
                                  key={opt.key}
                                  onClick={() => toggleKcOption(kc.id, opt.key, multi)}
                                  className={`w-full text-left px-3.5 py-2 rounded-lg border text-xs transition ${
                                    active
                                      ? "border-emerald-500 bg-emerald-500/15 text-white"
                                      : "border-slate-800 bg-slate-900 text-slate-300 hover:border-slate-700"
                                  }`}
                                >
                                  <strong className="font-mono text-emerald-400 mr-2">{opt.key}.</strong>
                                  {opt.text}
                                </button>
                              );
                            })}
                          </div>
                          <button
                            onClick={() => submitKnowledgeCheck(kc)}
                            className="px-3.5 py-1.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs"
                          >
                            Verify Answer
                          </button>

                          {result && (
                            <div
                              className={`rounded-lg border p-3.5 text-xs space-y-2 ${
                                result.correct
                                  ? "border-emerald-500/40 bg-emerald-500/10 text-emerald-100"
                                  : "border-rose-500/40 bg-rose-500/10 text-rose-100"
                              }`}
                            >
                              <div className="font-bold">
                                {result.correct
                                  ? "✓ Correct!"
                                  : `✗ Incorrect — Correct Answer: ${(result.correct_answers || []).join(", ")}`}
                              </div>
                              {result.boson_explanation && (
                                <div className="space-y-1.5 text-slate-200 pt-1 border-t border-white/10">
                                  <p><strong>Why Correct Works:</strong> {result.boson_explanation.why_correct_answer_works}</p>
                                  {result.boson_explanation.cisco_exam_trap && (
                                    <p className="text-amber-300"><strong>CCNA Exam Trap:</strong> {result.boson_explanation.cisco_exam_trap}</p>
                                  )}
                                  {result.boson_explanation.why_distractors_fail_json && (
                                    <div className="space-y-1">
                                      <strong>Distractor Analysis:</strong>
                                      {Object.entries(result.boson_explanation.why_distractors_fail_json).map(([k, v]) => (
                                        <div key={k} className="pl-2 text-slate-300">• <strong>{k}:</strong> {String(v)}</div>
                                      ))}
                                    </div>
                                  )}
                                </div>
                              )}
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </section>
                )}
              </>
            ) : (
              <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-8 text-center text-xs text-slate-400">
                No lessons matched your current section filter or search query.
              </div>
            )}
          </div>
        </div>
      )}

      {/* TAB 2: INTERACTIVE ETHERNET & SWITCHING VISUALIZERS */}
      {activeTab === "VISUALIZERS" && (
        <div className="space-y-6">
          <EthernetFrameVisualizer />
          <SwitchForwardingSimulator />
          <DomainBoundaryExplorer />
        </div>
      )}

      {/* TAB 3: FLASHCARDS */}
      {activeTab === "FLASHCARDS" && currentCard && (
        <div className="max-w-3xl mx-auto space-y-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span>Card {(cardIndex % filteredFlashcards.length) + 1} of {filteredFlashcards.length}</span>
            <div className="flex flex-wrap gap-1">
              {(currentCard.tags_json || []).map((t: string) => (
                <span key={t} className="px-2 py-0.5 rounded bg-slate-900 border border-slate-800 text-[10px]">{t}</span>
              ))}
            </div>
          </div>

          <div
            onClick={() => setCardFlipped(!cardFlipped)}
            className="cursor-pointer rounded-2xl border border-emerald-500/30 bg-slate-900/90 p-8 min-h-[240px] flex flex-col justify-between hover:border-emerald-500/60 transition"
          >
            <div className="text-[11px] font-mono uppercase text-emerald-400">
              {cardFlipped ? "Answer & Technical Explanation (Click to flip)" : "Prompt (Click card to reveal answer)"}
            </div>
            <div className="text-base md:text-lg font-semibold text-white whitespace-pre-line my-4">
              {cardFlipped ? currentCard.back_answer : currentCard.front_prompt}
            </div>
            {cardFlipped && currentCard.cli_syntax_hint && (
              <div className="rounded-lg bg-slate-950 border border-slate-800 px-3 py-2 font-mono text-xs text-cyan-300">
                CLI Hint: {currentCard.cli_syntax_hint}
              </div>
            )}
          </div>

          <div className="flex items-center justify-between gap-3">
            <button
              onClick={() => {
                setCardFlipped(false);
                setCardIndex((prev) => (prev - 1 + filteredFlashcards.length) % filteredFlashcards.length);
              }}
              className="px-4 py-2 rounded-lg border border-slate-800 bg-slate-900 text-xs text-white"
            >
              Previous Card
            </button>
            <button
              onClick={() => {
                recordProgress("FLASHCARD", currentCard.id, 5);
                setCardFlipped(false);
                setCardIndex((prev) => (prev + 1) % filteredFlashcards.length);
              }}
              className="px-4 py-2 rounded-lg bg-emerald-500 text-slate-950 font-bold text-xs"
            >
              Mastered + Next (+5 XP)
            </button>
          </div>
        </div>
      )}

      {/* TAB 4: GUIDED & TROUBLESHOOTING LABS */}
      {activeTab === "LABS" && (
        <div className="grid md:grid-cols-2 gap-6">
          <div className="space-y-4">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <Terminal className="w-4 h-4 text-emerald-400" /> Guided Ethernet &amp; Switching Labs ({guided_labs.length})
            </h3>
            {guided_labs.map((lab: any) => (
              <div key={lab.id} className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-3">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-mono text-emerald-400">{lab.estimated_minutes} min</span>
                  <span className="text-amber-400 font-bold">+{lab.xp_reward} XP</span>
                </div>
                <h4 className="font-bold text-white text-sm">{lab.title}</h4>
                <ol className="list-decimal list-inside space-y-1 text-xs text-slate-300">
                  {(lab.step_by_step_tasks_json || []).map((task: any, i: number) => (
                    <li key={i}>{task.instruction || task.task || task.title || JSON.stringify(task)}</li>
                  ))}
                </ol>
                <button
                  onClick={() => recordProgress("GUIDED_LAB", lab.id, lab.xp_reward || 50)}
                  className="px-3 py-1.5 rounded-lg bg-emerald-500/20 border border-emerald-500/40 text-emerald-300 text-xs font-semibold hover:bg-emerald-500/30"
                >
                  Complete Lab Verification (+{lab.xp_reward} XP)
                </button>
              </div>
            ))}
          </div>

          <div className="space-y-4">
            <h3 className="text-base font-bold text-white flex items-center gap-2">
              <Wrench className="w-4 h-4 text-amber-400" /> Break-Fix Troubleshooting Tickets ({troubleshooting_labs.length})
            </h3>
            {troubleshooting_labs.map((tlab: any) => (
              <div key={tlab.id} className="rounded-xl border border-amber-500/30 bg-slate-900/70 p-5 space-y-3">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-mono text-amber-400">{tlab.difficulty}</span>
                  <span className="text-emerald-400 font-bold">+{tlab.xp_reward} XP</span>
                </div>
                <h4 className="font-bold text-white text-sm">{tlab.title}</h4>
                <p className="text-xs text-slate-300 whitespace-pre-line">{tlab.ticket_description}</p>
                <button
                  onClick={() => recordProgress("TROUBLESHOOTING_LAB", tlab.id, tlab.xp_reward || 75)}
                  className="px-3 py-1.5 rounded-lg bg-amber-500/20 border border-amber-500/40 text-amber-300 text-xs font-semibold hover:bg-amber-500/30"
                >
                  Resolve Ticket (+{tlab.xp_reward} XP)
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 5: INTERVIEW PREP */}
      {activeTab === "INTERVIEW" && (
        <div className="grid md:grid-cols-2 gap-4">
          {interview_questions.map((iq: any, i: number) => (
            <div key={iq.id} className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-2.5">
              <div className="text-[11px] font-mono text-cyan-400">
                Interview Q{i + 1} · {iq.seniority_level}
              </div>
              <h4 className="font-bold text-white text-sm">{iq.question}</h4>
              <p className="text-xs text-slate-300 leading-relaxed">{iq.ideal_answer}</p>
              {(iq.key_talking_points_json || []).length > 0 && (
                <ul className="list-disc list-inside text-[11px] text-emerald-300 space-y-0.5 pt-1">
                  {iq.key_talking_points_json.map((pt: string, idx: number) => (
                    <li key={idx}>{pt}</li>
                  ))}
                </ul>
              )}
            </div>
          ))}
        </div>
      )}

      {/* TAB 6: CHEAT SHEETS */}
      {activeTab === "CHEATSHEETS" && (
        <div className="grid md:grid-cols-2 gap-4">
          {cheat_sheets.map((cs: any) => (
            <div key={cs.id} className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-3">
              <div className="text-[11px] font-mono text-emerald-400">{cs.category}</div>
              <h4 className="font-bold text-white text-base">{cs.title}</h4>
              <div className="text-xs text-slate-300 whitespace-pre-line leading-relaxed">
                {cs.content_markdown}
              </div>
              {(cs.ios_commands_json || []).length > 0 && (
                <div className="rounded-lg bg-slate-950 border border-slate-800 p-3 font-mono text-xs space-y-1">
                  {cs.ios_commands_json.map((c: any, idx: number) => (
                    <div key={idx}>
                      <span className="text-cyan-300">{c.command || c.cmd}</span>{" "}
                      <span className="text-slate-500">— {c.purpose || c.description}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}

      {/* TAB 7: SECTION QUIZ & SMALL OFFICE ETHERNET CAPSTONE */}
      {activeTab === "EXAM" && activeExam && (
        <div className="space-y-6">
          <div className="rounded-2xl border border-emerald-500/30 bg-slate-900/80 p-6 flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="text-xs font-mono text-emerald-400">
                Pass Threshold: {activeExam.passing_score_pct}% · Time Limit: {activeExam.time_limit_minutes} mins
              </div>
              <h3 className="text-xl font-bold text-white mt-0.5">{activeExam.title}</h3>
            </div>
            {exams.length > 1 && (
              <select
                value={activeExam.id}
                onChange={(e) => {
                  setSelectedExamId(e.target.value);
                  setExamResult(null);
                  setExamAnswers({});
                }}
                className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
              >
                {exams.map((ex: any) => (
                  <option key={ex.id} value={ex.id}>{ex.title}</option>
                ))}
              </select>
            )}
          </div>

          {examResult && (
            <div
              className={`rounded-2xl border p-6 space-y-2 ${
                examResult.passed
                  ? "border-emerald-500 bg-emerald-500/15 text-emerald-100"
                  : "border-amber-500 bg-amber-500/15 text-amber-100"
              }`}
            >
              <div className="text-lg font-extrabold">
                Score: {examResult.score_pct}% ({examResult.earned_points}/{examResult.total_points} pts) —{" "}
                {examResult.passed ? "PASSED! Badge Earned: Ethernet Explorer I (+150 XP)" : "Review Boson Explanations Below & Retry"}
              </div>
            </div>
          )}

          <div className="space-y-4">
            {(activeExam.questions || []).map((q: any, idx: number) => {
              const multi = q.question_type === "MULTI_SELECT";
              const chosen = examAnswers[q.id] || [];
              const review = examResult?.item_reviews?.find((r: any) => r.question_id === q.id);
              return (
                <div key={q.id} className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 space-y-3">
                  <div className="flex items-center justify-between text-[11px] font-mono text-slate-400">
                    <span>Question {idx + 1} of {activeExam.questions.length} · {q.question_type}</span>
                    <span>{q.points} pt</span>
                  </div>
                  <p className="text-sm font-semibold text-white whitespace-pre-line">{q.prompt}</p>
                  <div className="space-y-1.5">
                    {(q.options_json || []).map((opt: any) => {
                      const active = chosen.includes(opt.key);
                      return (
                        <button
                          key={opt.key}
                          onClick={() =>
                            setExamAnswers((prev) => {
                              const cur = prev[q.id] || [];
                              if (!multi) return { ...prev, [q.id]: [opt.key] };
                              return {
                                ...prev,
                                [q.id]: cur.includes(opt.key)
                                  ? cur.filter((k) => k !== opt.key)
                                  : [...cur, opt.key],
                              };
                            })
                          }
                          className={`w-full text-left px-3.5 py-2 rounded-lg border text-xs transition ${
                            active
                              ? "border-emerald-500 bg-emerald-500/15 text-white"
                              : "border-slate-800 bg-slate-950 text-slate-300"
                          }`}
                        >
                          <strong className="font-mono text-emerald-400 mr-2">{opt.key}.</strong>
                          {opt.text}
                        </button>
                      );
                    })}
                  </div>
                  {review && (
                    <div className="rounded-lg border border-slate-700 bg-slate-950 p-3 text-xs space-y-1">
                      <div className={review.correct ? "text-emerald-400 font-bold" : "text-rose-400 font-bold"}>
                        {review.correct ? "✓ Correct" : `✗ Correct Answer: ${review.correct_answers.join(", ")}`}
                      </div>
                      {review.boson_explanation && (
                        <p className="text-slate-300">{review.boson_explanation.why_correct_answer_works}</p>
                      )}
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          <button
            onClick={() => submitExam(activeExam)}
            disabled={submittingExam}
            className="w-full py-3 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-extrabold text-sm"
          >
            {submittingExam ? "Grading Assessment..." : "Submit Section Assessment & Claim Ethernet Explorer I Badge"}
          </button>
        </div>
      )}
    </main>
  );
}
