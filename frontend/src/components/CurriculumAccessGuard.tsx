"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { api } from "@/lib/api";
import { ArrowRight, KeyRound, Lock, ShieldCheck, Sparkles } from "lucide-react";

interface EntitlementState {
  loaded: boolean;
  hasGlobalAccess: boolean;
  unlockedTracks: string[];
  enrolledCourses: string[];
}

function isPreviewAcademyPath(pathname: string): boolean {
  // Catalog & top-level landing pages remain browsable
  if (
    pathname === "/academy" ||
    pathname === "/academy/ccna-v2" ||
    pathname === "/academy/v1" ||
    pathname === "/academy/ccna-v1" ||
    pathname === "/academy/leaderboard" ||
    pathname === "/academy/instructor"
  ) {
    return true;
  }

  // Domain overview pages remain browsable (individual sections inside are gated)
  if (/^\/academy\/ccna-v2\/domain\/[^/]+\/?$/.test(pathname)) {
    return true;
  }

  // Explorer preview allows Domain 1 Sections D1-S1 and D1-S2 only
  const v2SecMatch = pathname.match(/^\/academy\/ccna-v2\/domain\/([^/]+)\/section\/([^/]+)/i);
  if (v2SecMatch) {
    const dom = v2SecMatch[1].toLowerCase();
    const sec = v2SecMatch[2].toLowerCase();
    if ((dom === "d1" || dom === "domain_1" || dom === "domain-1") && (sec === "d1-s1" || sec === "d1-s2")) {
      return true;
    }
    return false;
  }

  // Legacy V1 modules 1 and 2 are Explorer preview
  const modMatch = pathname.match(/^\/academy\/module\/(\d+)/);
  if (modMatch) {
    return Number(modMatch[1]) <= 2;
  }

  // Any other nested course route (D1-S3+, D2-D6, troubleshooting, capstone, future courses) requires entitlement
  return false;
}

export function CurriculumAccessGuard() {
  const pathname = usePathname() || "";
  const [entitlement, setEntitlement] = useState<EntitlementState>({
    loaded: false,
    hasGlobalAccess: false,
    unlockedTracks: [],
    enrolledCourses: [],
  });

  const isAcademySubroute = pathname.startsWith("/academy/");

  useEffect(() => {
    if (!isAcademySubroute) return;
    const token = typeof window !== "undefined" ? localStorage.getItem("cr_token") : null;
    if (!token) {
      setEntitlement({ loaded: true, hasGlobalAccess: false, unlockedTracks: [], enrolledCourses: [] });
      return;
    }
    api
      .get("/billing/entitlement")
      .then((res) => {
        setEntitlement({
          loaded: true,
          hasGlobalAccess: Boolean(res.data?.has_global_curriculum_access || res.data?.is_unlimited),
          unlockedTracks: Array.isArray(res.data?.unlocked_tracks) ? res.data.unlocked_tracks : [],
          enrolledCourses: Array.isArray(res.data?.enrolled_courses) ? res.data.enrolled_courses : [],
        });
      })
      .catch(() => {
        setEntitlement((prev) => ({ ...prev, loaded: true }));
      });
  }, [pathname, isAcademySubroute]);

  if (!isAcademySubroute || isPreviewAcademyPath(pathname)) {
    return null;
  }

  if (!entitlement.loaded) {
    return null;
  }

  const hasTrackOrCourseAccess =
    entitlement.hasGlobalAccess ||
    entitlement.unlockedTracks.includes("networking") ||
    entitlement.unlockedTracks.includes("all") ||
    entitlement.enrolledCourses.includes("ccna-200-301");

  if (hasTrackOrCourseAccess) {
    return null;
  }

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/90 backdrop-blur-md flex items-center justify-center p-4">
      <div className="max-w-lg w-full rounded-2xl border border-amber-500/40 bg-slate-900 p-7 shadow-2xl space-y-5">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 rounded-2xl bg-amber-500/15 border border-amber-500/35 flex items-center justify-center text-amber-400 shrink-0">
            <Lock className="w-6 h-6" />
          </div>
          <div>
            <span className="inline-flex items-center gap-1 text-[11px] font-mono uppercase tracking-wider text-amber-300">
              <Sparkles className="w-3 h-3" /> Explorer Preview Limit Reached
            </span>
            <h2 className="text-xl font-extrabold text-white">Unlock Full Course &amp; Lab Access</h2>
          </div>
        </div>

        <p className="text-sm text-slate-300 leading-relaxed">
          Your free <strong className="text-white">Explorer</strong> account includes introductory sections (
          <code className="text-cyan-300">D1-S1</code> &amp; <code className="text-cyan-300">D1-S2</code> / Modules 1–2)
          and an interactive sandbox preview. Upgrade to unlock all curriculum sections, troubleshooting scenarios, simulators,
          capstone labs, and official PDF certificates.
        </p>

        <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-2 text-xs text-slate-300">
          <div className="flex items-center gap-2 text-emerald-400 font-bold">
            <ShieldCheck className="w-4 h-4" /> Included with Track Pass, Pro, or Nexus Enrolment:
          </div>
          <ul className="space-y-1 text-slate-400 pl-6 list-disc">
            <li>Full access to all curriculum domains, guided labs &amp; NOC troubleshooting tickets</li>
            <li>Full access to multi-node practical labs &amp; guided capstones</li>
            <li>Verified PDF certificates with calligraphic signatures &amp; public verification ID</li>
          </ul>
        </div>

        <div className="flex flex-col sm:flex-row gap-3 pt-1">
          <Link
            href="/pricing"
            className="flex-1 py-2.5 px-4 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-extrabold text-xs inline-flex items-center justify-center gap-1.5 transition"
          >
            Upgrade Plan Now <ArrowRight className="w-4 h-4" />
          </Link>
          <Link
            href="/enrol/claim"
            className="flex-1 py-2.5 px-4 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-cyan-300 font-bold text-xs inline-flex items-center justify-center gap-1.5 transition"
          >
            <KeyRound className="w-3.5 h-3.5" /> Redeem Nexus Pass
          </Link>
        </div>

        <div className="text-center">
          <Link href="/academy" className="text-xs text-slate-400 hover:text-slate-200 underline">
            ← Return to Academic Tracks Catalog
          </Link>
        </div>
      </div>
    </div>
  );
}
