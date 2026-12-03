"use client";

import React from "react";
import Link from "next/link";
import { evaluateDomainCompletion } from "@/lib/domainCompletionFramework";
import { SECTION_REGISTRY } from "@/lib/ccnaV2Manifest";

interface Props {
  domainId: string;
  completedSectionIds?: string[];
  masteryScorePct?: number;
  capstoneValidated?: boolean;
}

export function DomainCompletionDashboard({
  domainId,
  completedSectionIds = Object.keys(SECTION_REGISTRY).filter((id) => id.startsWith(`${domainId}-`)),
  masteryScorePct = 92,
  capstoneValidated = true,
}: Props) {
  const status = evaluateDomainCompletion(domainId, completedSectionIds, masteryScorePct, capstoneValidated);
  if (!status.spec) return null;

  return (
    <div className="rounded-2xl border border-emerald-500/40 bg-slate-900/90 p-5 space-y-4 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <div className="text-[11px] font-mono uppercase tracking-wider text-emerald-400">
            Domain Completion Framework &bull; {status.spec.domainId}
          </div>
          <h3 className="text-base font-extrabold text-white">
            {status.spec.domainTitle} — {status.spec.domainBadge}
          </h3>
        </div>
        <div className="px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/40 font-mono font-bold text-emerald-300">
          {status.progressPct}% ({status.doneCount}/{status.totalCount} Sections)
        </div>
      </div>

      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-2 font-mono text-[11px]">
        <div className="p-3 rounded-xl bg-slate-950 border border-slate-800">
          <div className="text-cyan-300 font-bold">{status.spec.masteryExam.title}</div>
          <div className="text-slate-300">
            {status.spec.masteryExam.questionCount} Qs &bull; Pass &ge; {status.spec.masteryExam.passThresholdPct}% (Score: {masteryScorePct}%)
          </div>
        </div>
        <div className="p-3 rounded-xl bg-slate-950 border border-slate-800">
          <div className="text-amber-300 font-bold">{status.spec.readinessReport.title}</div>
          <div className="text-slate-300">{status.spec.readinessReport.metrics.length} readiness KPIs tracked</div>
        </div>
        <div className="p-3 rounded-xl bg-slate-950 border border-slate-800">
          <div className="text-emerald-300 font-bold">{status.spec.domainCapstone.title}</div>
          <div className="text-slate-300">{status.spec.domainCapstone.deliverables.length} architecture deliverables</div>
        </div>
        <div className="p-3 rounded-xl bg-slate-950 border border-slate-800">
          <div className="text-white font-bold">Domain Unlock Status</div>
          <div className={status.nextDomainUnlocked ? "text-emerald-400 font-bold" : "text-amber-300"}>
            {status.nextDomainUnlocked
              ? `Unlocked: ${status.unlockedDomainId} — ${status.unlockedDomainTitle}`
              : "Complete all sections, mastery exam & capstone"}
          </div>
        </div>
      </div>

      {status.nextDomainUnlocked && status.unlockedDomainId && (
        <div className="flex items-center justify-between pt-1">
          <span className="text-slate-300">
            Domain 1 validation complete. Proceed to <strong className="text-white">{status.unlockedDomainId} ({status.unlockedDomainTitle})</strong>.
          </span>
          <Link
            href={`/academy/ccna-v2/domain/${status.unlockedDomainId.toLowerCase()}`}
            className="px-3.5 py-1.5 rounded-lg bg-emerald-500 text-slate-950 font-bold hover:bg-emerald-400"
          >
            Enter {status.unlockedDomainId}: {status.unlockedDomainTitle}
          </Link>
        </div>
      )}
    </div>
  );
}
