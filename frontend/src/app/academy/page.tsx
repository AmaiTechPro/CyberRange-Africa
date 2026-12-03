"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import { ACADEMY_TRACKS, type CurriculumTrack } from "@/lib/academyCatalog";
import {
  ArrowRight,
  CheckCircle2,
  Compass,
  GitBranch,
  Layers,
  Map,
  Shield,
  Sparkles,
  Terminal,
} from "lucide-react";

type CategoryFilter = "ALL" | "NETWORKING" | "SECURITY" | "AUTOMATION";

export default function AcademyPortalLandingPage() {
  const [category, setCategory] = useState<CategoryFilter>("ALL");
  const [ccnaVersion, setCcnaVersion] = useState<"v1" | "v2">("v2");

  const filteredTracks = useMemo(() => {
    if (category === "ALL") return ACADEMY_TRACKS;
    return ACADEMY_TRACKS.filter((t) => t.category === category);
  }, [category]);

  const ccnaTrack = ACADEMY_TRACKS.find((t) => t.id === "ccna")!;
  const activeCcnaVersion =
    ccnaTrack.versions.find((v) => v.version === ccnaVersion) || ccnaTrack.versions[0];

  return (
    <main className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-8">
      {/* Portal Hero + CCNA V1 / V2 Version Switcher */}
      <section className="rounded-2xl border border-emerald-500/30 bg-gradient-to-br from-slate-900 via-slate-950 to-slate-900 p-6 md:p-8 space-y-6">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-6">
          <div className="space-y-2.5 max-w-3xl">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs font-bold">
              <Sparkles className="w-3.5 h-3.5" /> CyberRange Curriculum Portal · Multi-Track &amp; Versioned
            </div>
            <h1 className="text-2xl sm:text-4xl font-extrabold text-white tracking-tight">
              CyberRange Academy Curriculum Portal
            </h1>
            <p className="text-xs sm:text-sm text-slate-300 leading-relaxed">
              Select a certification or role track, switch seamlessly between <strong>CCNA V1</strong> (17-Module Core)
              and <strong>CCNA V2</strong> (Domain Mastery &amp; Interactive Simulators), and follow structured learning
              roadmaps across Networking, Security, and Network Automation.
            </p>
          </div>

          {/* Version Management Switcher for CCNA */}
          <div className="rounded-2xl border border-cyan-500/30 bg-slate-950/90 p-4 space-y-3 shrink-0 lg:w-96">
            <div className="flex items-center justify-between text-xs">
              <span className="font-mono font-bold text-cyan-300 inline-flex items-center gap-1.5">
                <GitBranch className="w-3.5 h-3.5" /> CCNA Version Selector
              </span>
              <span className="text-[11px] text-slate-400">200-301</span>
            </div>

            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => setCcnaVersion("v1")}
                className={`px-3 py-2 rounded-xl border text-xs font-bold transition ${
                  ccnaVersion === "v1"
                    ? "border-emerald-400 bg-emerald-500/20 text-emerald-200"
                    : "border-slate-800 bg-slate-900 text-slate-400 hover:text-white"
                }`}
              >
                CCNA V1 (17 Modules)
              </button>
              <button
                type="button"
                onClick={() => setCcnaVersion("v2")}
                className={`px-3 py-2 rounded-xl border text-xs font-bold transition ${
                  ccnaVersion === "v2"
                    ? "border-cyan-400 bg-cyan-500/20 text-cyan-200"
                    : "border-slate-800 bg-slate-900 text-slate-400 hover:text-white"
                }`}
              >
                CCNA V2 (Domain Engine)
              </button>
            </div>

            <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-3 space-y-2">
              <div className="flex items-center justify-between">
                <span className="text-xs font-bold text-white">{activeCcnaVersion.label}</span>
                <span className="text-[10px] font-mono text-emerald-400">{activeCcnaVersion.badge}</span>
              </div>
              <p className="text-[11px] text-slate-400 leading-relaxed">{activeCcnaVersion.summary}</p>
              <div className="flex items-center gap-2 pt-1">
                <Link
                  href={activeCcnaVersion.href}
                  className="flex-1 inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-extrabold text-xs transition"
                >
                  Open {ccnaVersion.toUpperCase()} <ArrowRight className="w-3.5 h-3.5" />
                </Link>
                <Link
                  href="/academy/tracks/ccna/roadmap"
                  className="inline-flex items-center justify-center gap-1 px-3 py-2 rounded-lg border border-slate-700 bg-slate-950 hover:bg-slate-800 text-xs font-semibold text-slate-200 transition"
                >
                   Roadmap
                </Link>
              </div>
            </div>
          </div>
        </div>

        {/* Track Category Filter Bar */}
        <div className="flex flex-wrap items-center justify-between gap-3 pt-4 border-t border-slate-800/80">
          <div className="flex flex-wrap gap-1.5">
            {(
              [
                { id: "ALL", label: `All Tracks (${ACADEMY_TRACKS.length})` },
                { id: "NETWORKING", label: "Networking (CCNA & CCNP Enterprise)" },
                { id: "SECURITY", label: "Security (CCNP Sec, Cyber & SOC)" },
                { id: "AUTOMATION", label: "Network Automation" },
              ] as const
            ).map((f) => (
              <button
                key={f.id}
                type="button"
                onClick={() => setCategory(f.id)}
                className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition ${
                  category === f.id
                    ? "border-emerald-500 bg-emerald-500/20 text-emerald-300"
                    : "border-slate-800 bg-slate-900 text-slate-400 hover:text-white"
                }`}
              >
                {f.label}
              </button>
            ))}
          </div>

          <div className="text-xs text-slate-400 flex items-center gap-1.5">
            <Layers className="w-3.5 h-3.5 text-emerald-400" /> Extensible Track Registry (Zero Redesign Needed)
          </div>
        </div>
      </section>

      {/* Learning Tracks Grid */}
      <section className="grid md:grid-cols-2 lg:grid-cols-3 gap-5">
        {filteredTracks.map((track: CurriculumTrack) => {
          const primaryVersion =
            track.id === "ccna"
              ? activeCcnaVersion
              : track.versions.find((v) => v.version === track.defaultVersion) || track.versions[0];

          return (
            <article
              key={track.id}
              className="rounded-2xl border border-slate-800 hover:border-emerald-500/45 bg-slate-900/75 p-5 flex flex-col justify-between gap-5 transition"
            >
              <div className="space-y-3">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-mono font-bold text-emerald-400">{track.code}</span>
                  <span
                    className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${
                      track.status === "ACTIVE"
                        ? "bg-emerald-500/15 text-emerald-300 border-emerald-500/30"
                        : "bg-cyan-500/10 text-cyan-300 border-cyan-500/25"
                    }`}
                  >
                    {track.status === "ACTIVE" ? "LIVE PORTAL" : "ROADMAP READY"}
                  </span>
                </div>

                <div>
                  <h2 className="text-lg font-bold text-white">{track.title}</h2>
                  <p className="text-xs text-slate-400 mt-1.5 leading-relaxed">{track.description}</p>
                </div>

                {/* Version Chips */}
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {track.versions.map((ver) => (
                    <Link
                      key={ver.version}
                      href={ver.href}
                      className="px-2.5 py-1 rounded-lg bg-slate-950 border border-slate-800 hover:border-cyan-500/40 text-[11px] font-mono text-cyan-300 transition"
                    >
                      {ver.version.toUpperCase()} · {ver.badge}
                    </Link>
                  ))}
                </div>
              </div>

              <div className="pt-3 border-t border-slate-800/80 flex items-center justify-between gap-2 text-xs">
                <Link
                  href={`/academy/tracks/${track.id}/roadmap`}
                  className="inline-flex items-center gap-1 text-slate-300 hover:text-cyan-300 font-semibold"
                >
                  <Compass className="w-3.5 h-3.5 text-cyan-400" /> View Roadmap
                </Link>
                <Link
                  href={primaryVersion.href}
                  className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold transition"
                >
                  Launch Track <ArrowRight className="w-3.5 h-3.5" />
                </Link>
              </div>
            </article>
          );
        })}
      </section>

      {/* Bottom Quick Pillars */}
      <section className="grid sm:grid-cols-3 gap-4">
        <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 flex items-start gap-3">
          <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0 mt-0.5" />
          <div>
            <div className="text-xs font-bold text-white">CCNA V1 Preserved</div>
            <p className="text-[11px] text-slate-400 mt-0.5">
              All 17 modules, badges, and module views remain accessible under <code>/academy/v1</code>.
            </p>
          </div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 flex items-start gap-3">
          <Terminal className="w-5 h-5 text-cyan-400 shrink-0 mt-0.5" />
          <div>
            <div className="text-xs font-bold text-white">CCNA V2 Domain Studio</div>
            <p className="text-[11px] text-slate-400 mt-0.5">
              Domain-driven lessons, interactive switching simulators, labs, and assessments under <code>/academy/domain/DOMAIN_1</code>.
            </p>
          </div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/50 p-4 flex items-start gap-3">
          <Shield className="w-5 h-5 text-violet-400 shrink-0 mt-0.5" />
          <div>
            <div className="text-xs font-bold text-white">Multi-Track Scalability</div>
            <p className="text-[11px] text-slate-400 mt-0.5">
              CCNP Enterprise, CCNP Security, Cybersecurity Analyst, SOC Analyst, and Network Automation share one portal architecture.
            </p>
          </div>
        </div>
      </section>
    </main>
  );
}
