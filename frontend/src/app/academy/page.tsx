"use client";

import React from "react";
import Link from "next/link";
import { CCNA_V2_MASTER_MANIFEST } from "@/lib/ccnaV2Manifest";
import {
  ArrowRight,
  Compass,
  GitBranch,
  Layers,
  Lock,
  Shield,
  Sparkles,
  Terminal,
} from "lucide-react";

const FUTURE_TRACKS = [
  { id: "ccnp-enterprise", title: "CCNP Enterprise", code: "ENCOR / ENARSI", desc: "Enterprise core routing, SD-Access, SD-WAN, and high-availability campus networks." },
  { id: "ccnp-security", title: "CCNP Security", code: "SCOR / SNCF", desc: "Perimeter defense, 802.1X/ISE identity enforcement, VPNs, and threat mitigation." },
  { id: "soc-analyst", title: "SOC Analyst", code: "SOC L1 / L2", desc: "SIEM/EDR triage, alert correlation, incident containment, and investigation runbooks." },
  { id: "network-automation", title: "Network Automation", code: "DEVNET / NETAUTO", desc: "Python, RESTCONF/NETCONF, YANG models, Ansible, and GitOps network pipelines." },
  { id: "cybersecurity-analyst", title: "Cybersecurity Analyst", code: "CYSA / BLUE-TEAM", desc: "Vulnerability management, attack surface hardening, and threat hunting workflows." },
];

export default function AcademyLearningPathChooserPage() {
  return (
    <main className="max-w-7xl mx-auto px-4 sm:px-6 py-10 space-y-10">
      {/* Header */}
      <section className="rounded-2xl border border-emerald-500/30 bg-gradient-to-br from-slate-900 via-slate-950 to-slate-900 p-7 space-y-3">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs font-bold">
          <Sparkles className="w-3.5 h-3.5" /> CyberRange Learning Center · Hierarchical Curriculum Architecture
        </div>
        <h1 className="text-3xl sm:text-4xl font-extrabold text-white tracking-tight">
          Choose Learning Path
        </h1>
        <p className="text-xs sm:text-sm text-slate-300 max-w-3xl leading-relaxed">
          Select your certification track and curriculum version below. Every section is strictly isolated within{" "}
          <code className="text-emerald-300">Academy → Certification → Version → Domain → Section</code> so resources,
          labs, quizzes, and simulators never leak across boundaries.
        </p>
      </section>

      {/* Primary CCNA Paths: CCNA V1 vs CCNA V2 */}
      <section className="grid md:grid-cols-2 gap-6">
        {/* CCNA V1 */}
        <article className="rounded-2xl border border-slate-800 hover:border-emerald-500/45 bg-slate-900/80 p-6 flex flex-col justify-between gap-6 transition">
          <div className="space-y-3">
            <div className="flex items-center justify-between text-xs">
              <span className="font-mono font-bold text-emerald-400 inline-flex items-center gap-1.5">
                <GitBranch className="w-3.5 h-3.5" /> CCNA V1 · LEGACY 17-MODULE TRACK
              </span>
              <span className="px-2.5 py-0.5 rounded-full bg-slate-950 border border-slate-700 text-slate-300 text-[11px] font-semibold">
                Compatibility Preserved
              </span>
            </div>
            <h2 className="text-2xl font-extrabold text-white">CCNA V1 (17-Module Curriculum)</h2>
            <p className="text-xs sm:text-sm text-slate-300 leading-relaxed">
              The original 17-module CCNA 200-301 track preserved untouched for full continuity with existing module
              progress, badges, and capstones.
            </p>
          </div>
          <Link
            href="/academy/ccna-v1"
            className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-white font-bold text-xs transition"
          >
            Enter CCNA V1 <ArrowRight className="w-4 h-4" />
          </Link>
        </article>

        {/* CCNA V2 */}
        <article className="rounded-2xl border border-cyan-500/40 bg-gradient-to-br from-cyan-950/25 via-slate-900/90 to-slate-950 p-6 flex flex-col justify-between gap-6 transition">
          <div className="space-y-3">
            <div className="flex items-center justify-between text-xs">
              <span className="font-mono font-bold text-cyan-300 inline-flex items-center gap-1.5">
                <Layers className="w-3.5 h-3.5" /> CCNA V2 · MASTER CURRICULUM MANIFEST
              </span>
              <span className="px-2.5 py-0.5 rounded-full bg-cyan-500/15 border border-cyan-500/35 text-cyan-200 text-[11px] font-bold">
                {CCNA_V2_MASTER_MANIFEST.totalDomains} Domains · {CCNA_V2_MASTER_MANIFEST.totalSections} Sections
              </span>
            </div>
            <h2 className="text-2xl font-extrabold text-white">CCNA V2 (Domain &amp; Section Mastery)</h2>
            <p className="text-xs sm:text-sm text-slate-300 leading-relaxed">
              Organized around all 6 official Cisco CCNA 200-301 domains (D1–D6) and 55 strictly isolated sections,
              each with dedicated lessons, knowledge checks, flashcards, labs, troubleshooting, quizzes, capstones, and
              scoped simulators.
            </p>
          </div>
          <Link
            href="/academy/ccna-v2"
            className="inline-flex items-center justify-center gap-2 px-4 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-extrabold text-xs transition"
          >
            Enter CCNA V2 <ArrowRight className="w-4 h-4" />
          </Link>
        </article>
      </section>

      {/* Future Tracks */}
      <section className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold text-white inline-flex items-center gap-2">
            <Compass className="w-5 h-5 text-cyan-400" /> Future Tracks (Architecture Ready)
          </h2>
          <span className="text-xs font-mono text-slate-400">Zero Redesign Required</span>
        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {FUTURE_TRACKS.map((ft) => (
            <div
              key={ft.id}
              className="rounded-2xl border border-slate-800 bg-slate-900/60 p-5 space-y-2.5"
            >
              <div className="flex items-center justify-between text-[11px] font-mono">
                <span className="text-cyan-300 font-bold">{ft.code}</span>
                <span className="inline-flex items-center gap-1 text-slate-400">
                  <Lock className="w-3 h-3" /> Upcoming
                </span>
              </div>
              <h3 className="text-base font-bold text-white">{ft.title}</h3>
              <p className="text-xs text-slate-400 leading-relaxed">{ft.desc}</p>
            </div>
          ))}
        </div>
      </section>
    </main>
  );
}
