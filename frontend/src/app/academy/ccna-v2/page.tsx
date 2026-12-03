"use client";

import React, { useEffect, useState } from "react";
import { api } from "@/lib/api";
import Link from "next/link";
import {
  buildSectionHref,
  deriveSectionManifestStatus,
  DOMAIN_REGISTRY,
  SECTION_REGISTRY,
  type DomainKey,
} from "@/lib/ccnaV2Manifest";
import { ArrowLeft, ArrowRight, CheckCircle2, Clock, Layers } from "lucide-react";

export default function CcnaV2HubPage() {
  const domains = Object.values(DOMAIN_REGISTRY);
  const [instructors, setInstructors] = useState<any[]>([]);
  const [selectedInstructorId, setSelectedInstructorId] = useState<string>("");
  const [instructorSavedMsg, setInstructorSavedMsg] = useState("");
  useEffect(() => {
    api.get("/academy/courses/ccna-v2/instructors").then((res) => {
      setInstructors(res.data?.instructors || []);
      setSelectedInstructorId(res.data?.selected_instructor_id || "");
    }).catch(() => {});
  }, []);
  const handleSelectInstructor = async (newId: string) => {
    setSelectedInstructorId(newId);
    if (!newId) return;
    try {
      const res = await api.post("/academy/courses/ccna-v2/enroll", { instructor_id: newId });
      setInstructorSavedMsg(`Assigned Lead Instructor: ${res.data.instructor_name}`);
    } catch {}
  };
  const activeInstructor = instructors.find((i) => i.id === selectedInstructorId) || instructors[0] || {
    full_name: "Brian David Amai", bio: "Lead Network Architect & Academic Director"
  };

  return (
    <main className="max-w-7xl mx-auto px-4 sm:px-6 py-8 space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          href="/academy"
          className="inline-flex items-center gap-1.5 text-xs font-bold text-emerald-400 hover:text-emerald-300"
        >
          <ArrowLeft className="w-4 h-4" /> Choose Learning Path
        </Link>
        <span className="text-xs font-mono text-slate-400">
          Academy / CCNA / CCNA V2 / Master Manifest
        </span>
      </div>

      <section className="rounded-2xl border border-cyan-500/30 bg-slate-900/80 p-6 space-y-2">
        <div className="text-xs font-mono font-bold text-cyan-300 inline-flex items-center gap-1.5">
          <Layers className="w-4 h-4" /> CCNA 200-301 V2 · 6 Domains · 55 Isolated Sections
        </div>
        <h1 className="text-2xl sm:text-3xl font-extrabold text-white">
          CCNA V2 Domain &amp; Section Architecture
        </h1>
        <p className="text-xs sm:text-sm text-slate-300 max-w-3xl">
          Select a domain or jump directly into an isolated section. Each section owns its own lessons, labs,
          flashcards, troubleshooting scenarios, quizzes, capstones, simulators, and achievement badge.
        </p>
          <div className="pt-3 border-t border-slate-800/80 flex flex-wrap items-center justify-between gap-4">
            <div>
              <div className="text-[11px] font-mono uppercase tracking-wider text-emerald-400">Course Lead Instructor (Certificate Sign-Off)</div>
              <div className="text-sm font-bold text-white">{activeInstructor.full_name} <span className="text-xs font-normal text-slate-400">· {activeInstructor.bio}</span></div>
              {instructorSavedMsg && <div className="text-xs text-emerald-300 mt-0.5">{instructorSavedMsg}</div>}
            </div>
            <select value={selectedInstructorId} onChange={(e) => handleSelectInstructor(e.target.value)} className="bg-slate-950 border border-slate-700 rounded-xl px-3 py-1.5 text-xs text-slate-100">
              {instructors.map((inst) => (<option key={inst.id} value={inst.id}>{inst.full_name} {inst.is_default ? "(Default Lead)" : ""}</option>))}
            </select>
          </div>
      </section>

      <div className="space-y-6">
        {domains.map((dom) => (
          <section
            key={dom.id}
            className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 space-y-4"
          >
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-3">
              <div>
                <span className="text-xs font-mono font-bold text-emerald-400">
                  {dom.id} · Exam Weight {dom.examWeightPercent}% · Blueprint {dom.blueprintPrefix}
                </span>
                <h2 className="text-xl font-extrabold text-white">{dom.title}</h2>
              </div>
              <Link
                href={`/academy/ccna-v2/domain/${dom.slug}`}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-slate-950 border border-slate-700 hover:border-cyan-400 text-xs font-bold text-cyan-300 transition"
              >
                Open Domain {dom.id} ({dom.sectionIds.length} Sections) <ArrowRight className="w-3.5 h-3.5" />
              </Link>
            </div>

            <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {dom.sectionIds.map((secId) => {
                const sec = SECTION_REGISTRY[secId];
                return (
                  <Link
                    key={sec.id}
                    href={buildSectionHref(sec.id)}
                    className="rounded-xl border border-slate-800 hover:border-emerald-500/50 bg-slate-950/90 p-4 flex flex-col justify-between gap-3 transition"
                  >
                    <div className="space-y-1.5">
                      <div className="flex items-center justify-between text-[11px] font-mono">
                        <span className="text-emerald-400 font-bold">{sec.id}</span>
                        {(() => {
                          const manifestStatus = deriveSectionManifestStatus(sec);
                          return (
                            <span
                              className={`px-2 py-0.5 rounded-full text-[10px] font-bold ${
                                manifestStatus === "LIVE"
                                  ? "bg-emerald-500/15 text-emerald-300"
                                  : "bg-slate-900 text-slate-400"
                              }`}
                            >
                              {manifestStatus}
                            </span>
                          );
                        })()}
                      </div>
                      <h3 className="text-sm font-bold text-white">{sec.title}</h3>
                      <div className="text-[11px] text-slate-400">
                        Blueprint: {sec.blueprint_mapping.join(", ")} · {sec.difficulty}
                      </div>
                    </div>

                    <div className="flex items-center justify-between text-[11px] font-mono text-slate-400 pt-2 border-t border-slate-800/80">
                      <span>+{sec.xp_reward} XP</span>
                      <span>{sec.badge_reward}</span>
                    </div>
                  </Link>
                );
              })}
            </div>
          </section>
        ))}
      </div>
    </main>
  );
}
