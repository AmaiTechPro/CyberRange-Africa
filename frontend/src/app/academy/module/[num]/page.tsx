"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import { api } from "@/lib/api";
import { ModuleVisualStudio } from "@/components/ModuleVisualStudio";
import {
  BookOpen, PlayCircle, Terminal, ShieldAlert, CheckCircle2,
  Award, ArrowLeft, ArrowRight
} from "lucide-react";

export default function ModulePlayerPage() {
  const params = useParams();
  const router = useRouter();
  const modNum = Number(params?.num || 1);

  const [mod, setMod] = useState<any>(null);
  const [activeTab, setActiveTab] = useState<"learn" | "watch" | "practice" | "troubleshoot" | "exam">("learn");
  const [answers, setAnswers] = useState<Record<number, number>>({});
  const [quizResult, setQuizResult] = useState<any>(null);
  const [launchingSlug, setLaunchingSlug] = useState<string | null>(null);

  const loadModule = () => {
    api.get(`/academy/modules/${modNum}`).then((res) => setMod(res.data)).catch(() => {});
  };

  useEffect(() => {
    setQuizResult(null);
    setAnswers({});
    setActiveTab("learn");
    loadModule();
  }, [modNum]);

  const markStage = async (stage: "learn" | "watch") => {
    await api.post(`/academy/modules/${modNum}/stage`, { stage });
    loadModule();
  };

  const launchLab = async (slug: string) => {
    setLaunchingSlug(slug);
    try {
      const labsRes = await api.get("/labs");
      const target = (labsRes.data || []).find((l: any) => l.slug === slug);
      if (!target) return;
      const sessRes = await api.post("/labs/sessions", { template_id: target.id });
      router.push(`/labs/${sessRes.data.id}`);
    } finally {
      setLaunchingSlug(null);
    }
  };

  const submitExam = async () => {
    const ordered = (mod?.quiz_questions || []).map((_: any, i: number) => answers[i] ?? -1);
    const res = await api.post(`/academy/modules/${modNum}/quiz`, { answers: ordered });
    setQuizResult(res.data);
    loadModule();
  };

  if (!mod) {
    return <main className="max-w-5xl mx-auto px-4 py-12 text-slate-400 text-sm">Loading Module {modNum}...</main>;
  }

  const tabs = [
    { id: "learn", label: "1. Learn & Diagrams", icon: BookOpen, done: mod.progress?.learn_completed },
    { id: "watch", label: "2. Watch CLI Walkthrough", icon: PlayCircle, done: mod.progress?.watch_completed },
    { id: "practice", label: `3. Practice Labs (${mod.labs?.length || 0})`, icon: Terminal, done: mod.labs?.every((l: any) => l.completed) },
    { id: "troubleshoot", label: "4. Troubleshoot", icon: ShieldAlert, done: mod.troubleshooting_labs?.some((l: any) => l.completed) },
    { id: "exam", label: "5–6. Verify & Master Exam", icon: Award, done: mod.progress?.quiz_passed },
  ] as const;

  return (
    <main className="max-w-6xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link href="/academy" className="text-xs text-slate-400 hover:text-emerald-400 inline-flex items-center gap-1">
          <ArrowLeft className="w-3.5 h-3.5" /> Back to CCNA 200-301 Roadmap
        </Link>
        <div className="flex items-center gap-2">
          {modNum > 1 && (
            <Link href={`/academy/module/${modNum - 1}`} className="px-3 py-1 rounded-lg bg-slate-800 text-xs text-slate-200">
              ← Module {modNum - 1}
            </Link>
          )}
          {modNum < 17 && (
            <Link href={`/academy/module/${modNum + 1}`} className="px-3 py-1 rounded-lg bg-slate-800 text-xs text-slate-200">
              Module {modNum + 1} →
            </Link>
          )}
        </div>
      </div>

      <div className="rounded-2xl border border-slate-800 bg-slate-900/80 p-6">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
          <span className="font-mono text-xs font-bold text-emerald-400">
            CCNA 200-301 · MODULE {String(mod.module_number).padStart(2, "0")} OF 17
          </span>
          <span className="text-xs text-amber-400 font-semibold">Reward: +{mod.xp_reward} XP</span>
        </div>
        <h1 className="text-2xl font-bold text-white">{mod.title}</h1>
        <p className="text-sm text-slate-300 mt-1">{mod.summary}</p>
        <div className="flex flex-wrap gap-1.5 mt-4">
          {(mod.topics || []).map((t: string) => (
            <span key={t} className="px-2.5 py-0.5 rounded-full bg-slate-950 border border-slate-800 text-xs text-emerald-300">
              {t}
            </span>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-2 md:grid-cols-5 gap-2">
        {tabs.map((t) => {
          const Icon = t.icon;
          const active = activeTab === t.id;
          return (
            <button
              key={t.id}
              onClick={() => setActiveTab(t.id)}
              className={`p-3 rounded-xl border text-left transition flex flex-col justify-between gap-2 ${
                active
                  ? "bg-emerald-500/15 border-emerald-500 text-white"
                  : "bg-slate-900/60 border-slate-800 text-slate-300 hover:border-slate-700"
              }`}
            >
              <div className="flex items-center justify-between">
                <Icon className="w-4 h-4 text-emerald-400" />
                {t.done && <CheckCircle2 className="w-4 h-4 text-emerald-400" />}
              </div>
              <span className="text-xs font-bold">{t.label}</span>
            </button>
          );
        })}
      </div>

      {activeTab === "learn" && (
        <div className="space-y-6">
          <ModuleVisualStudio diagramType={mod.visual_diagram_type} moduleTitle={mod.title} />

          <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 space-y-4">
            <h2 className="text-lg font-bold text-white">Core Concepts &amp; Protocol Deep Dive</h2>
            <pre className="whitespace-pre-wrap font-sans text-sm text-slate-200 leading-relaxed">
              {mod.learn_content_md}
            </pre>
            <div className="pt-4 border-t border-slate-800 flex items-center justify-between">
              <span className="text-xs text-slate-400">
                {mod.progress?.learn_completed ? "Stage 1 completed (+50 XP)" : "Complete Stage 1 to earn +50 XP"}
              </span>
              <button
                onClick={async () => {
                  await markStage("learn");
                  setActiveTab("watch");
                }}
                className="px-5 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs inline-flex items-center gap-1.5"
              >
                Complete &amp; Continue to CLI Walkthrough <ArrowRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>
      )}

      {activeTab === "watch" && (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 space-y-5">
          <h2 className="text-lg font-bold text-white">Guided Cisco IOS-XE CLI Walkthrough</h2>
          <div className="space-y-3">
            {(mod.watch_walkthrough || []).map((w: any, idx: number) => (
              <div key={idx} className="rounded-xl border border-slate-800 bg-slate-950 p-4 space-y-2">
                <div className="text-xs font-bold text-emerald-400">
                  Step {idx + 1}: {w.step}
                </div>
                <div className="px-3 py-2 rounded-lg bg-slate-900 border border-slate-800 font-mono text-xs text-amber-300">
                  {w.cmd}
                </div>
                <p className="text-xs text-slate-300">{w.note}</p>
              </div>
            ))}
          </div>
          <div className="pt-4 border-t border-slate-800 flex justify-end">
            <button
              onClick={async () => {
                await markStage("watch");
                setActiveTab("practice");
              }}
              className="px-5 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs inline-flex items-center gap-1.5"
            >
              Proceed to Hands-On Labs <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        </div>
      )}

      {activeTab === "practice" && (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 space-y-4">
          <h2 className="text-lg font-bold text-white">Hands-On Practical Labs</h2>
          <div className="grid md:grid-cols-3 gap-4">
            {(mod.labs || []).map((l: any) => (
              <div key={l.id} className="rounded-xl border border-slate-800 bg-slate-950 p-4 flex flex-col justify-between gap-4">
                <div>
                  <div className="flex items-center justify-between text-xs mb-1">
                    <span className="text-amber-400 font-semibold">{l.difficulty}</span>
                    {l.completed && <span className="text-emerald-400 font-bold">✓ Completed</span>}
                  </div>
                  <h3 className="font-bold text-white text-sm">{l.title}</h3>
                  <p className="text-xs text-slate-400 mt-1.5">{l.description}</p>
                </div>
                <button
                  onClick={() => launchLab(l.slug)}
                  disabled={launchingSlug === l.slug}
                  className="w-full py-2 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs"
                >
                  {launchingSlug === l.slug ? "Spawning Lab Pod..." : "Launch Live Lab"}
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {activeTab === "troubleshoot" && (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 space-y-4">
          <h2 className="text-lg font-bold text-white">Module Break-Fix Troubleshooting Challenges</h2>
          <div className="grid md:grid-cols-2 gap-4">
            {(mod.troubleshooting_labs || []).map((l: any) => (
              <div key={l.id} className="rounded-xl border border-amber-500/30 bg-slate-950 p-4 flex flex-col justify-between gap-4">
                <div>
                  <span className="text-xs font-bold text-amber-400 uppercase">Fault Ticket</span>
                  <h3 className="font-bold text-white text-sm mt-1">{l.title}</h3>
                  <p className="text-xs text-slate-300 mt-1.5">{l.description}</p>
                </div>
                <button
                  onClick={() => launchLab(l.slug)}
                  className="w-full py-2 rounded-lg bg-amber-400 hover:bg-amber-300 text-slate-950 font-bold text-xs"
                >
                  Diagnose &amp; Repair in Live CLI
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {activeTab === "exam" && (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 space-y-6">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-lg font-bold text-white">End-of-Module Mastery Exam</h2>
              <p className="text-xs text-slate-400">Passing score: {mod.passing_score}% · Unlocks +{mod.xp_reward} XP</p>
            </div>
            {mod.progress?.quiz_passed && (
              <span className="px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs font-bold">
                Best Score: {mod.progress.quiz_score}%
              </span>
            )}
          </div>

          <div className="space-y-5">
            {(mod.quiz_questions || []).map((q: any, idx: number) => (
              <div key={idx} className="rounded-xl border border-slate-800 bg-slate-950 p-4 space-y-3">
                <div className="text-sm font-bold text-white">
                  {idx + 1}. {q.q}
                </div>
                <div className="grid sm:grid-cols-2 gap-2">
                  {(q.options || []).map((opt: string, optIdx: number) => (
                    <button
                      key={optIdx}
                      onClick={() => setAnswers({ ...answers, [idx]: optIdx })}
                      className={`p-3 rounded-lg border text-left text-xs transition ${
                        answers[idx] === optIdx
                          ? "bg-emerald-500/20 border-emerald-500 text-white font-semibold"
                          : "bg-slate-900 border-slate-800 text-slate-300 hover:border-slate-700"
                      }`}
                    >
                      {opt}
                    </button>
                  ))}
                </div>
              </div>
            ))}
          </div>

          <button
            onClick={submitExam}
            className="px-6 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-sm"
          >
            Submit Module Exam
          </button>

          {quizResult && (
            <div className={`rounded-xl border p-5 space-y-3 ${quizResult.passed ? "border-emerald-500/40 bg-emerald-500/10" : "border-rose-500/40 bg-rose-500/10"}`}>
              <div className="font-bold text-base text-white">
                Score: {quizResult.score}% — {quizResult.passed ? `PASSED (+${quizResult.xp_earned} XP)` : "Review Rationales & Retry"}
              </div>
              <div className="space-y-2 text-xs">
                {(quizResult.breakdown || []).map((b: any, i: number) => (
                  <div key={i} className="p-2.5 rounded bg-slate-950/80 border border-slate-800">
                    <div className={b.is_correct ? "text-emerald-400 font-bold" : "text-rose-400 font-bold"}>
                      Q{i + 1}: {b.is_correct ? "Correct" : "Incorrect"}
                    </div>
                    <div className="text-slate-300 mt-1">{b.rationale}</div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </main>
  );
}
