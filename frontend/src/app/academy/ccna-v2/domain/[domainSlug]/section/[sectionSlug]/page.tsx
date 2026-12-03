"use client";

import React, { useMemo } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  DOMAIN_REGISTRY,
  normalizeDomainSlug,
  normalizeSectionKey,
  SECTION_REGISTRY,
} from "@/lib/ccnaV2Manifest";
import { IPv4MasteryStudio } from "@/components/academy/IPv4MasteryStudio";
import { D1S6CompleteWorkbenchSuite } from "@/components/academy/D1S6IPv6Workbenches";
import {
  AlertTriangle,
  ArrowLeft,
  Award,
  BookOpen,
  CheckCircle2,
  ClipboardList,
  Compass,
  FileText,
  HelpCircle,
  Layers,
  ShieldCheck,
  Terminal,
  Wrench,
} from "lucide-react";

export default function IsolatedCcnaV2SectionPage() {
  const params = useParams();
  const domainKey = normalizeDomainSlug(String(params?.domainSlug || "d1")) || "D1";
  const domain = DOMAIN_REGISTRY[domainKey];
  const rawSection = String(params?.sectionSlug || "");
  const sectionKey = normalizeSectionKey(rawSection);
  const section = sectionKey ? SECTION_REGISTRY[sectionKey] : null;

  const belongsToDomain = Boolean(section && section.domain === domain.id);

  const buckets = useMemo(() => {
    if (!section) return [];
    return [
      { label: "Lessons", detail: "Section-scoped lessons" },
      { label: "Knowledge Checks", detail: `${section.quizzes.knowledge_checks} questions` },
      { label: "Flashcards", detail: "Section-scoped active recall" },
      { label: "Guided Labs", detail: `${section.labs.guided} labs` },
      { label: "Troubleshooting Labs", detail: `${section.labs.troubleshooting} fault scenarios` },
      { label: "Interview Prep", detail: "Section interview bank" },
      { label: "Cheat Sheets", detail: "Quick reference sheets" },
      { label: "Section Quiz", detail: `${section.quizzes.section_quiz} questions (>= ${section.quizzes.pass_threshold}%)` },
      { label: "Capstone", detail: section.capstones },
      { label: "Simulators", detail: section.simulators.length > 0 ? section.simulators.join(", ") : "None scoped" },
      { label: "Achievements", detail: `${section.badge_reward} (+${section.xp_reward} XP)` },
    ];
  }, [section]);

  if (!section || !belongsToDomain) {
    return (
      <main className="max-w-4xl mx-auto px-4 py-12 space-y-4">
        <div className="rounded-2xl border border-rose-500/40 bg-rose-950/20 p-6 space-y-3">
          <div className="inline-flex items-center gap-2 text-rose-300 font-bold text-sm">
            <AlertTriangle className="w-5 h-5" /> Section Isolation &amp; Routing Guard
          </div>
          <p className="text-xs sm:text-sm text-slate-200">
            Section <code>{rawSection}</code> does not exist under Domain <code>{domain.id}</code>. Cross-domain
            and invalid section access is blocked to prevent content leakage.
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

  return (
    <main key={section.id} className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      {/* Strict Hierarchy Breadcrumb */}
      <div className="flex flex-wrap items-center justify-between gap-3 text-xs">
        <Link
          href={`/academy/ccna-v2/domain/${domain.slug}`}
          className="inline-flex items-center gap-1.5 font-bold text-emerald-400 hover:text-emerald-300"
        >
          <ArrowLeft className="w-4 h-4" /> {domain.id}: {domain.title}
        </Link>
        <span className="font-mono text-slate-400">
          Academy / CCNA / CCNA V2 / {domain.id} / <strong className="text-cyan-300">{section.id}</strong>
        </span>
      </div>

      {/* Isolated Section Hero */}
      <section className="rounded-2xl border border-cyan-500/30 bg-slate-900/80 p-6 space-y-3">
        <div className="flex flex-wrap items-center gap-2 text-xs font-mono">
          <span className="px-2.5 py-0.5 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 font-bold">
            {section.id} · ISOLATED SECTION
          </span>
          <span className="px-2.5 py-0.5 rounded-full bg-slate-950 border border-slate-800 text-slate-300">
            Blueprint: {section.blueprint_mapping.join(", ")}
          </span>
          <span className="px-2.5 py-0.5 rounded-full bg-slate-950 border border-slate-800 text-amber-300">
            {section.badge_reward} · +{section.xp_reward} XP
          </span>
        </div>

        <h1 className="text-2xl sm:text-3xl font-extrabold text-white">{section.title}</h1>
        <p className="text-xs text-slate-400">
          Difficulty: <strong className="text-slate-200">{section.difficulty}</strong> · Estimated Duration:{" "}
          <strong className="text-slate-200">{section.estimated_duration}</strong> · Prerequisites:{" "}
          <strong className="text-slate-200">
            {section.prerequisites.length > 0 ? section.prerequisites.join(", ") : "None"}
          </strong>
        </p>
      </section>

      {/* Strict 11-Bucket Section Ownership Matrix */}
      <section className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-bold text-white inline-flex items-center gap-2">
            <ShieldCheck className="w-4 h-4 text-emerald-400" /> Section Content Ownership Boundary ({section.id})
          </h2>
          <span className="text-[11px] font-mono text-emerald-400">Zero Cross-Section Leakage</span>
        </div>
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-2.5">
          {buckets.map((b) => (
            <div
              key={b.label}
              className="rounded-xl border border-slate-800 bg-slate-950/90 p-3 text-xs space-y-0.5"
            >
              <div className="font-bold text-cyan-300">{b.label}</div>
              <div className="text-slate-400">{b.detail}</div>
            </div>
          ))}
        </div>
      </section>

      {/* Section-Scoped Simulators ONLY */}
      {section.simulators.includes("IPv4MasteryStudio") && (
        <IPv4MasteryStudio key={`isolated-sim-${section.id}`} />
      )}
      {section.id === "D1-S6" && (
        <D1S6CompleteWorkbenchSuite key="isolated-sim-d1-s6-suite" />
      )}

      {section.simulators.length === 0 && (
        <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4 text-xs text-slate-400">
          No external simulators are scoped to <strong className="text-slate-200">{section.id}</strong>. D1-S4
          Ethernet visualizers and D1-S5 IPv4 calculators are strictly isolated to their owning sections.
        </div>
      )}

      {/* Link to Legacy/Active Domain Execution View for Implemented Sections */}
      {section.status === "IMPLEMENTED" && (
        <div className="flex justify-end">
          <Link
            href={`/academy/domain/${domain.backendCode}?section=${section.id}`}
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-extrabold text-xs transition"
          >
            Launch {section.id} Interactive Workspace <CheckCircle2 className="w-4 h-4" />
          </Link>
        </div>
      )}
    </main>
  );
}
