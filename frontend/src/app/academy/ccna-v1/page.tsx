"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import {
  Flame, ShieldAlert, Cpu, CheckCircle2,
  ArrowRight, Award, Sparkles, Terminal, Layers
} from "lucide-react";

export default function CCNAAcademyHubPage() {
  const router = useRouter();
  const [data, setData] = useState<any>(null);
  const [launchingSlug, setLaunchingSlug] = useState<string | null>(null);

  useEffect(() => {
    api.get("/academy/overview").then((res) => setData(res.data)).catch(() => {});
  }, []);

  const launchLabBySlug = async (slug: string) => {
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

  if (!data) {
    return (
      <main className="max-w-7xl mx-auto px-4 py-12 text-slate-400 text-sm">
        Loading CyberRange Learning Center CCNA 200-301 Curriculum...
      </main>
    );
  }

  const { student, readiness, daily_challenge, badges, assignments, modules } = data;

  return (
    <main className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-8">
      <section className="rounded-2xl border border-emerald-500/30 bg-gradient-to-br from-slate-900 via-slate-950 to-slate-900 p-6 md:p-8">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="space-y-2 max-w-2xl">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-xs font-bold uppercase tracking-wider">
              <Sparkles className="w-3.5 h-3.5" /> CCNA 200-301 Complete Learning Path
            </div>
            <h1 className="text-2xl md:text-3xl font-bold text-white">
              Welcome back, {student.full_name}
            </h1>
            <p className="text-sm text-slate-300">
              Progress from zero networking experience to CCNA 200-301 exam readiness across{" "}
              <strong className="text-white">17 structured modules</strong>,{" "}
              <strong className="text-white">55 guided labs</strong>,{" "}
              <strong className="text-white">22 break-fix troubleshooting tickets</strong>, and the{" "}
              <strong className="text-emerald-400">Final Enterprise Capstone</strong>.
            </p>
          </div>

          <div className="grid grid-cols-3 gap-3 shrink-0">
            <div className="rounded-xl border border-slate-800 bg-slate-950/90 p-4 text-center">
              <div className="text-xs text-slate-400">CCNA Readiness</div>
              <div className="text-2xl font-extrabold text-emerald-400 mt-1">{readiness.readiness_pct}%</div>
              <div className="w-full h-1.5 bg-slate-800 rounded-full mt-2 overflow-hidden">
                <div className="h-full bg-emerald-500" style={{ width: `${readiness.readiness_pct}%` }} />
              </div>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-950/90 p-4 text-center">
              <div className="text-xs text-slate-400">Level &amp; XP</div>
              <div className="text-2xl font-extrabold text-amber-400 mt-1">Lvl {student.level}</div>
              <div className="text-[11px] font-mono text-slate-300 mt-1">{student.xp_points} XP</div>
            </div>
            <div className="rounded-xl border border-slate-800 bg-slate-950/90 p-4 text-center">
              <div className="text-xs text-slate-400 flex items-center justify-center gap-1">
                <Flame className="w-3.5 h-3.5 text-orange-400" /> Streak
              </div>
              <div className="text-2xl font-extrabold text-orange-400 mt-1">{student.current_streak}d</div>
              <div className="text-[11px] text-slate-400 mt-1">Best: {student.longest_streak}d</div>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 mt-6 pt-6 border-t border-slate-800/80 text-xs">
          <div className="bg-slate-950/70 rounded-lg p-3 border border-slate-800">
            <span className="text-slate-400">Modules Passed:</span>{" "}
            <strong className="text-white">{readiness.modules_passed}/{readiness.total_modules}</strong>
          </div>
          <div className="bg-slate-950/70 rounded-lg p-3 border border-slate-800">
            <span className="text-slate-400">Guided Labs:</span>{" "}
            <strong className="text-white">{readiness.guided_labs_completed}/{readiness.total_guided_labs}</strong>
          </div>
          <div className="bg-slate-950/70 rounded-lg p-3 border border-slate-800">
            <span className="text-slate-400">Quiz Average:</span>{" "}
            <strong className="text-emerald-400">{readiness.avg_quiz_score}%</strong>
          </div>
          <div className="bg-slate-950/70 rounded-lg p-3 border border-slate-800">
            <span className="text-slate-400">Troubleshooting:</span>{" "}
            <strong className="text-amber-400">{readiness.troubleshooting_completed}/{readiness.total_troubleshooting}</strong>
          </div>
          <div className="bg-slate-950/70 rounded-lg p-3 border border-slate-800">
            <span className="text-slate-400">Capstone:</span>{" "}
            <strong className={readiness.capstone_completed ? "text-emerald-400" : "text-slate-300"}>
              {readiness.capstone_completed ? "Completed" : "Pending"}
            </strong>
          </div>
        </div>
      </section>

      {assignments && assignments.length > 0 && (
        <section className="rounded-xl border border-sky-500/30 bg-sky-500/10 p-4 flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="text-xs font-bold uppercase text-sky-400">Instructor Assigned Practical</div>
            <div className="text-sm font-bold text-white mt-0.5">
              {assignments[0].lab_title} <span className="text-xs font-normal text-slate-300">({assignments[0].due_note})</span>
            </div>
          </div>
          <button
            onClick={() => launchLabBySlug(assignments[0].lab_slug)}
            className="px-4 py-2 rounded-lg bg-sky-500 hover:bg-sky-400 text-slate-950 font-bold text-xs"
          >
            Launch Assigned Lab
          </button>
        </section>
      )}

      <section className="grid lg:grid-cols-3 gap-4">
        {daily_challenge && (
          <div className="lg:col-span-2 rounded-xl border border-amber-500/30 bg-slate-900/70 p-5 flex flex-col justify-between gap-4">
            <div>
              <div className="flex items-center justify-between text-xs mb-1">
                <span className="font-bold uppercase text-amber-400 flex items-center gap-1.5">
                  <Flame className="w-4 h-4" /> Daily CCNA Break-Fix Challenge (+{daily_challenge.xp_bonus} XP)
                </span>
                <span className="px-2 py-0.5 rounded bg-slate-800 text-slate-300">{daily_challenge.difficulty}</span>
              </div>
              <h2 className="text-base font-bold text-white mt-1">{daily_challenge.title}</h2>
              <p className="text-xs text-slate-300 mt-1">{daily_challenge.description}</p>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-xs text-slate-400">
                {daily_challenge.completed ? "Completed today!" : "Diagnose & repair in live Cisco IOS CLI"}
              </span>
              <button
                onClick={() => launchLabBySlug(daily_challenge.slug)}
                disabled={launchingSlug === daily_challenge.slug}
                className="px-4 py-2 rounded-lg bg-amber-400 hover:bg-amber-300 text-slate-950 font-bold text-xs inline-flex items-center gap-1.5"
              >
                <Terminal className="w-3.5 h-3.5" />
                {launchingSlug === daily_challenge.slug ? "Provisioning..." : "Launch Daily Challenge"}
              </button>
            </div>
          </div>
        )}

        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 flex flex-col justify-between gap-3">
          <div>
            <div className="text-xs font-bold uppercase text-emerald-400">Specialized CCNA Tracks</div>
            <h3 className="text-base font-bold text-white mt-1">Troubleshooting &amp; Capstone</h3>
            <p className="text-xs text-slate-400 mt-1">
              Jump directly into the 22 fault-injection tickets or build the 8-device Enterprise Capstone from scratch.
            </p>
          </div>
          <div className="grid grid-cols-2 gap-2 pt-2">
            <Link
              href="/academy/troubleshooting"
              className="py-2 px-3 rounded-lg bg-slate-800 hover:bg-slate-700 text-amber-300 font-semibold text-xs text-center flex items-center justify-center gap-1.5"
            >
              <ShieldAlert className="w-3.5 h-3.5" /> 22 Fault Labs
            </Link>
            <Link
              href="/academy/capstone"
              className="py-2 px-3 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs text-center flex items-center justify-center gap-1.5"
            >
              <Cpu className="w-3.5 h-3.5" /> Capstone
            </Link>
          </div>
        </div>
      </section>

      <section className="rounded-2xl border border-cyan-500/30 bg-gradient-to-r from-slate-900 via-cyan-950/20 to-slate-900 p-5 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="inline-flex items-center gap-2 text-[11px] font-mono uppercase tracking-wider text-cyan-400">
            <Sparkles className="w-3.5 h-3.5" /> New Domain Curriculum Engine · D1-S1 through D1-S4 Live
          </div>
          <h2 className="text-lg font-bold text-white">
            Domain 1 Mastery Studio: Ethernet Fundamentals &amp; LAN Switching Basics (D1-S4)
          </h2>
          <p className="text-xs text-slate-300">
            15 deep-dive Ethernet lessons, interactive Frame &amp; MAC Learning simulators, 75 Boson knowledge checks, 40 flashcards, 6 labs, and the 40-question Ethernet Explorer I exam.
          </p>
        </div>
        <Link
          href="/academy/domain/DOMAIN_1"
          className="shrink-0 inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-cyan-400 hover:bg-cyan-300 text-slate-950 font-extrabold text-xs transition"
        >
          Launch Domain 1 Studio <ArrowRight className="w-4 h-4" />
        </Link>
      </section>

      {badges && badges.length > 0 && (
        <section className="rounded-xl border border-slate-800 bg-slate-900/50 p-4">
          <div className="text-xs font-bold uppercase text-slate-400 mb-2.5 flex items-center gap-1.5">
            <Award className="w-4 h-4 text-amber-400" /> Earned CCNA Badges ({badges.length})
          </div>
          <div className="flex flex-wrap gap-2">
            {badges.map((b: any) => (
              <span
                key={b.code}
                title={b.description}
                className="px-3 py-1 rounded-full bg-amber-500/10 border border-amber-500/30 text-amber-300 text-xs font-semibold"
              >
                ★ {b.name}
              </span>
            ))}
          </div>
        </section>
      )}

      <section className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold text-white flex items-center gap-2">
            <Layers className="w-5 h-5 text-emerald-400" /> 17-Module CCNA 200-301 Curriculum
          </h2>
          <span className="text-xs text-slate-400">Learn · Watch · Practice · Troubleshoot · Verify · Master</span>
        </div>

        <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-4">
          {modules.map((m: any) => (
            <Link
              key={m.module_number}
              href={`/academy/module/${m.module_number}`}
              className="group rounded-xl border border-slate-800 hover:border-emerald-500/50 bg-slate-900/70 p-5 flex flex-col justify-between gap-4 transition"
            >
              <div>
                <div className="flex items-center justify-between text-xs mb-2">
                  <span className="font-mono font-bold text-emerald-400">
                    MODULE {String(m.module_number).padStart(2, "0")}
                  </span>
                  {m.quiz_passed ? (
                    <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300 font-semibold">
                      <CheckCircle2 className="w-3 h-3" /> Passed ({m.quiz_score}%)
                    </span>
                  ) : (
                    <span className="text-slate-400">+{m.xp_reward} XP</span>
                  )}
                </div>

                <h3 className="font-bold text-white text-base group-hover:text-emerald-300 transition">
                  {m.title}
                </h3>
                <p className="text-xs text-slate-400 mt-1.5 line-clamp-2">{m.summary}</p>

                <div className="flex flex-wrap gap-1.5 mt-3">
                  {(m.topics || []).slice(0, 4).map((t: string) => (
                    <span key={t} className="px-2 py-0.5 rounded bg-slate-950 border border-slate-800 text-[10px] text-slate-300">
                      {t}
                    </span>
                  ))}
                  {(m.topics || []).length > 4 && (
                    <span className="px-2 py-0.5 rounded bg-slate-950 text-[10px] text-slate-500">
                      +{m.topics.length - 4} more
                    </span>
                  )}
                </div>
              </div>

              <div className="pt-3 border-t border-slate-800/80 flex items-center justify-between text-xs">
                <span className="text-slate-400">
                  Labs: <strong className="text-slate-200">{m.labs_completed}/{m.labs_total}</strong>
                </span>
                <span className="text-emerald-400 font-semibold inline-flex items-center gap-1 group-hover:translate-x-0.5 transition">
                  Open Module <ArrowRight className="w-3.5 h-3.5" />
                </span>
              </div>
            </Link>
          ))}
        </div>
      </section>
    </main>
  );
}
