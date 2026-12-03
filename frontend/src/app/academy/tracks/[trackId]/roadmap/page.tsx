"use client";

import React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { ACADEMY_TRACKS } from "@/lib/academyCatalog";
import { ArrowLeft, ArrowRight, CheckCircle2, Circle, Clock, GitBranch } from "lucide-react";

export default function TrackRoadmapPage() {
  const params = useParams();
  const trackId = String(params?.trackId || "ccna").toLowerCase();

  const track = ACADEMY_TRACKS.find((t) => t.id === trackId) || ACADEMY_TRACKS[0];

  return (
    <main className="max-w-6xl mx-auto px-4 sm:px-6 py-8 space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          href="/academy"
          className="inline-flex items-center gap-1.5 text-xs font-bold text-emerald-400 hover:text-emerald-300"
        >
          <ArrowLeft className="w-4 h-4" /> Back to Curriculum Portal
        </Link>
        <span className="text-xs font-mono text-slate-400">
          Track ID: <strong className="text-cyan-300">{track.id}</strong> · {track.code}
        </span>
      </div>

      {/* Track Roadmap Header */}
      <section className="rounded-2xl border border-cyan-500/30 bg-gradient-to-br from-slate-900 via-slate-950 to-slate-900 p-6 space-y-4">
        <div className="flex flex-wrap items-center gap-2">
          <span className="px-3 py-1 rounded-full bg-cyan-500/15 border border-cyan-500/30 text-cyan-300 text-xs font-bold">
            {track.category} ROADMAP
          </span>
          <span className="px-3 py-1 rounded-full bg-slate-900 border border-slate-700 text-slate-300 text-xs font-mono">
            {track.versions.length} Available {track.versions.length === 1 ? "Version" : "Versions"}
          </span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-white">{track.title} — Learning Roadmap</h1>
        <p className="text-xs sm:text-sm text-slate-300 max-w-3xl leading-relaxed">{track.description}</p>

        {/* Version Launchers */}
        <div className="grid sm:grid-cols-2 gap-3 pt-2">
          {track.versions.map((ver) => (
            <Link
              key={ver.version}
              href={ver.href}
              className="rounded-xl border border-slate-800 hover:border-emerald-500/50 bg-slate-950/90 p-4 flex items-center justify-between gap-3 transition"
            >
              <div className="space-y-1">
                <div className="text-xs font-mono font-bold text-emerald-400 inline-flex items-center gap-1.5">
                  <GitBranch className="w-3.5 h-3.5" /> {ver.label}
                </div>
                <p className="text-[11px] text-slate-400">{ver.summary}</p>
              </div>
              <ArrowRight className="w-4 h-4 text-emerald-400 shrink-0" />
            </Link>
          ))}
        </div>
      </section>

      {/* Milestone Timeline */}
      <section className="space-y-4">
        <h2 className="text-lg font-bold text-white">Structured Progression Milestones</h2>
        <div className="space-y-3">
          {track.roadmap.map((step, idx) => (
            <div
              key={step.code}
              className="rounded-2xl border border-slate-800 bg-slate-900/75 p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4"
            >
              <div className="flex items-start gap-3.5">
                <div className="mt-0.5">
                  {step.status === "COMPLETED" ? (
                    <CheckCircle2 className="w-5 h-5 text-emerald-400" />
                  ) : step.status === "IN_PROGRESS" ? (
                    <Clock className="w-5 h-5 text-cyan-400" />
                  ) : (
                    <Circle className="w-5 h-5 text-slate-500" />
                  )}
                </div>
                <div className="space-y-1">
                  <div className="text-xs font-mono text-emerald-400 font-bold">
                    Phase 0{idx + 1} · {step.code}
                  </div>
                  <h3 className="text-base font-bold text-white">{step.title}</h3>
                  <p className="text-xs text-slate-400">{step.focus}</p>
                </div>
              </div>
              <span
                className={`self-start sm:self-center px-3 py-1 rounded-full text-[11px] font-bold border ${
                  step.status === "COMPLETED"
                    ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/30"
                    : step.status === "IN_PROGRESS"
                    ? "bg-cyan-500/15 text-cyan-300 border-cyan-500/30"
                    : "bg-slate-950 text-slate-400 border-slate-800"
                }`}
              >
                {step.status.replace("_", " ")}
              </span>
            </div>
          ))}
        </div>
      </section>
    </main>
  );
}
