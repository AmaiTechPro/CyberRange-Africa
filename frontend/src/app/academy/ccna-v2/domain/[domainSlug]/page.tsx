"use client";

import React from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  buildSectionHref,
  DOMAIN_REGISTRY,
  normalizeDomainSlug,
  SECTION_REGISTRY,
} from "@/lib/ccnaV2Manifest";
import { ArrowLeft, ArrowRight, Award, Clock } from "lucide-react";

export default function CcnaV2DomainPage() {
  const params = useParams();
  const domainKey = normalizeDomainSlug(String(params?.domainSlug || "d1")) || "D1";
  const domain = DOMAIN_REGISTRY[domainKey];

  return (
    <main className="max-w-6xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
        <Link
          href="/academy/ccna-v2"
          className="inline-flex items-center gap-1.5 font-bold text-emerald-400 hover:text-emerald-300"
        >
          <ArrowLeft className="w-4 h-4" /> Back to CCNA V2 Domains
        </Link>
        <span className="font-mono text-slate-400">
          Academy / CCNA / CCNA V2 / {domain.id}
        </span>
      </div>

      <section className="rounded-2xl border border-emerald-500/30 bg-slate-900/80 p-6 space-y-2">
        <span className="text-xs font-mono font-bold text-emerald-400">
          {domain.id} · Exam Weight {domain.examWeightPercent}%
        </span>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-white">{domain.title}</h1>
        <p className="text-xs sm:text-sm text-slate-300">
          Choose a section below. Each section opens in an isolated workspace displaying only that section&apos;s
          lessons, labs, simulators, quizzes, and capstone.
        </p>
      </section>

      <div className="grid md:grid-cols-2 gap-4">
        {domain.sectionIds.map((secId) => {
          const sec = SECTION_REGISTRY[secId];
          return (
            <Link
              key={sec.id}
              href={buildSectionHref(sec.id)}
              className="rounded-2xl border border-slate-800 hover:border-cyan-400/50 bg-slate-900/75 p-5 flex flex-col justify-between gap-4 transition"
            >
              <div className="space-y-2">
                <div className="flex items-center justify-between text-xs font-mono">
                  <span className="font-bold text-cyan-300">{sec.id}</span>
                  <span className="text-slate-400">{sec.difficulty}</span>
                </div>
                <h2 className="text-lg font-bold text-white">{sec.title}</h2>
                <div className="text-xs text-slate-400">
                  Blueprint: {sec.blueprint_mapping.join(", ")} · Prerequisites:{" "}
                  {sec.prerequisites.length > 0 ? sec.prerequisites.join(", ") : "None"}
                </div>
              </div>

              <div className="flex items-center justify-between text-xs pt-3 border-t border-slate-800">
                <span className="inline-flex items-center gap-1.5 text-amber-300 font-semibold">
                  <Award className="w-3.5 h-3.5" /> {sec.badge_reward} (+{sec.xp_reward} XP)
                </span>
                <span className="inline-flex items-center gap-1 text-emerald-400 font-bold">
                  Open Section <ArrowRight className="w-3.5 h-3.5" />
                </span>
              </div>
            </Link>
          );
        })}
      </div>
    </main>
  );
}
