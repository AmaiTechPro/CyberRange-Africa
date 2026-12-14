"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { api } from "@/lib/api";
import PublicHeader from "@/components/PublicHeader";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Info,
  KeyRound,
  LogIn,
  LogOut,
  ShieldCheck,
  UserPlus,
} from "lucide-react";

function NexusClaimContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const initialToken = (searchParams?.get("token") || "").trim();

  const [tokenInput, setTokenInput] = useState(initialToken);
  const [preview, setPreview] = useState<any>(null);
  const [previewError, setPreviewError] = useState<string | null>(null);
  const [loadingPreview, setLoadingPreview] = useState<boolean>(false);

  const [currentUser, setCurrentUser] = useState<any>(null);
  const [authLoaded, setAuthLoaded] = useState<boolean>(false);
  const [claiming, setClaiming] = useState<boolean>(false);
  const [claimError, setClaimError] = useState<string | null>(null);
  const [claimSuccess, setClaimSuccess] = useState<any>(null);

  useEffect(() => {
    if (typeof window !== "undefined") {
      try {
        const raw = localStorage.getItem("cr_user");
        if (raw) setCurrentUser(JSON.parse(raw));
      } catch {}
      setAuthLoaded(true);
    }
  }, []);

  const fetchPreview = async (tok: string) => {
    if (!tok.trim()) return;
    setLoadingPreview(true);
    setPreviewError(null);
    setPreview(null);
    try {
      const res = await api.get("/nexus/claim/preview", { params: { token: tok.trim() } });
      setPreview(res.data);
    } catch (err: any) {
      setPreviewError(err?.response?.data?.detail || "Unable to verify enrolment pass token.");
    } finally {
      setLoadingPreview(false);
    }
  };

  useEffect(() => {
    if (!authLoaded || !initialToken) return;
    setTokenInput(initialToken);
    if (typeof window !== "undefined") {
      sessionStorage.setItem("cr_pending_claim_url", `/enrol/claim?token=${initialToken}`);
    }
    fetchPreview(initialToken);
  }, [initialToken, authLoaded]);

  const handleSwitchAccount = () => {
    if (typeof window !== "undefined") {
      localStorage.removeItem("cr_token");
      localStorage.removeItem("cr_user");
    }
    setCurrentUser(null);
    const targetNext = `/enrol/claim?token=${tokenInput.trim()}`;
    router.push(`/login?next=${encodeURIComponent(targetNext)}`);
  };

  const handleRedeem = async () => {
    if (!tokenInput.trim()) return;
    setClaiming(true);
    setClaimError(null);
    try {
      const res = await api.post("/nexus/claim", { token: tokenInput.trim() });
      if (typeof window !== "undefined") {
        sessionStorage.removeItem("cr_pending_claim_url");
      }
      setClaimSuccess(res.data);
    } catch (err: any) {
      setClaimError(err?.response?.data?.detail || "Failed to activate Nexus Pro Solutions enrolment pass.");
    } finally {
      setClaiming(false);
    }
  };

  const nextEncoded = encodeURIComponent(`/enrol/claim?token=${tokenInput.trim()}`);
  const maskedTargetEmail = preview?.masked_email || preview?.allowed_email_masked || "registered email";
  const isEmailMismatch = Boolean(currentUser && preview && preview.email_matches === false);

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      <PublicHeader />
      <main className="max-w-xl mx-auto px-4 py-10 space-y-6">
        <div className="flex items-center gap-2 text-xs text-slate-400">
          <Link href="/" className="hover:text-emerald-400 transition">Home</Link>
          <span>/</span>
          <span className="text-slate-200 font-medium">Redeem Enrolment Pass</span>
        </div>
      <div className="rounded-2xl border border-cyan-500/30 bg-slate-900/90 p-7 shadow-2xl space-y-6">
        <div className="space-y-2">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-cyan-500/15 border border-cyan-500/30 text-cyan-300 text-xs font-bold">
            <KeyRound className="w-3.5 h-3.5" /> Nexus Pro Solutions · Course Access Provisioning
          </div>
          <h1 className="text-2xl sm:text-3xl font-extrabold text-white">Redeem Enrolment Pass</h1>
          <p className="text-xs sm:text-sm text-slate-300 leading-relaxed">
            Activate your course pass using the email address from your Nexus Pro Solutions registration.
          </p>
        </div>

        <div className="space-y-2">
          <label className="block text-xs font-semibold text-slate-400">Enrolment Access Token</label>
          <div className="flex gap-2">
            <input
              type="text"
              value={tokenInput}
              onChange={(e) => setTokenInput(e.target.value)}
              placeholder="nx_live_..."
              className="flex-1 px-3.5 py-2.5 rounded-xl bg-slate-950 border border-slate-800 focus:border-cyan-500 outline-none text-xs font-mono text-slate-100"
            />
            <button
              type="button"
              onClick={() => fetchPreview(tokenInput)}
              disabled={loadingPreview || !tokenInput.trim()}
              className="px-4 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 disabled:opacity-50 text-xs font-bold text-white transition"
            >
              {loadingPreview ? "Checking..." : "Verify"}
            </button>
          </div>
        </div>

        {previewError && (
          <div className="rounded-xl border border-rose-500/40 bg-rose-950/30 p-4 text-xs text-rose-300 flex items-start gap-2.5">
            <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
            <span>{previewError}</span>
          </div>
        )}

        {preview && (
          <div className="rounded-xl border border-slate-800 bg-slate-950/90 p-4 space-y-3 text-xs">
            <div className="flex items-center justify-between">
              <span className="text-slate-400">Course:</span>
              <span className="font-bold text-white">{preview.course_title}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-slate-400">Registered Student:</span>
              <span className="font-mono text-cyan-300">{maskedTargetEmail}</span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-slate-400">Access Included:</span>
              <span className="font-bold text-emerald-400">
                Full Course &amp; Lab Access ·{" "}
                {preview.duration_days} days
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-slate-400">Pass Status:</span>
              <span
                className={`font-mono font-bold uppercase ${
                  preview.status === "pending" ? "text-emerald-400" : "text-amber-400"
                }`}
              >
                {preview.status}
              </span>
            </div>
          </div>
        )}

        {claimError && (
          <div className="rounded-xl border border-slate-700 bg-slate-950/90 p-4 text-xs text-slate-200 flex items-start gap-2.5">
            <Info className="w-4 h-4 text-cyan-400 shrink-0 mt-0.5" />
            <span>{claimError}</span>
          </div>
        )}

        {claimSuccess ? (
          <div className="rounded-xl border border-emerald-500/40 bg-emerald-950/25 p-5 space-y-4">
            <div className="flex items-center gap-2 text-emerald-400 font-bold text-sm">
              <CheckCircle2 className="w-5 h-5" /> Enrolment Activated!
            </div>
            <p className="text-xs text-slate-200 leading-relaxed">{claimSuccess.message}</p>
            <button
              onClick={() => router.push(claimSuccess.route_path || "/academy/ccna-v2")}
              className="w-full py-3 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-extrabold text-xs inline-flex items-center justify-center gap-2 transition"
            >
              Launch {claimSuccess.course_title || "Course"} Workspace <ArrowRight className="w-4 h-4" />
            </button>
          </div>
        ) : !currentUser ? (
          <div className="rounded-xl border border-slate-800 bg-slate-950/75 p-4 space-y-3">
            <p className="text-xs text-slate-300 leading-relaxed">
              Sign in or create a CyberRange Learning Center account using the <strong>exact email address</strong>{" "}
              from your Nexus Pro Solutions registration to activate this pass.
            </p>
            <div className="flex flex-col sm:flex-row gap-2.5">
              <Link
                href={`/login?next=${nextEncoded}`}
                className="flex-1 py-2.5 px-4 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-extrabold text-xs inline-flex items-center justify-center gap-1.5 transition"
              >
                <LogIn className="w-3.5 h-3.5" /> Sign In to Claim
              </Link>
              <Link
                href={`/register?next=${nextEncoded}`}
                className="flex-1 py-2.5 px-4 rounded-xl bg-slate-800 hover:bg-slate-700 text-white font-bold text-xs inline-flex items-center justify-center gap-1.5 transition"
              >
                <UserPlus className="w-3.5 h-3.5" /> Create Account
              </Link>
            </div>
          </div>
        ) : isEmailMismatch ? (
          <div className="rounded-xl border border-slate-700/80 bg-slate-950/85 p-4 space-y-3.5">
            <div className="flex items-start gap-2.5 text-xs text-slate-200 leading-relaxed">
              <Info className="w-4 h-4 text-cyan-400 shrink-0 mt-0.5" />
              <span>
                You&apos;re currently signed in as <strong className="font-mono text-white">{currentUser.email}</strong>.
                Switch to your registered student account (<strong className="font-mono text-cyan-300">{maskedTargetEmail}</strong>) to activate this pass.
              </span>
            </div>
            <button
              type="button"
              onClick={handleSwitchAccount}
              className="w-full py-3 px-4 rounded-xl bg-cyan-500 hover:bg-cyan-400 text-slate-950 font-extrabold text-xs inline-flex items-center justify-center gap-2 transition"
            >
              <LogOut className="w-4 h-4" /> Switch Account
            </button>
          </div>
        ) : (
          <div className="space-y-3">
            <div className="text-xs text-slate-400 flex items-center justify-between bg-slate-950/70 px-3.5 py-2.5 rounded-xl border border-slate-800">
              <span>Signed in as:</span>
              <strong className="text-white font-mono">{currentUser.email}</strong>
            </div>
            <button
              type="button"
              onClick={handleRedeem}
              disabled={claiming || !tokenInput.trim() || (preview && preview.status !== "pending")}
              className="w-full py-3 rounded-xl bg-emerald-500 hover:bg-emerald-400 disabled:opacity-50 text-slate-950 font-extrabold text-xs inline-flex items-center justify-center gap-2 transition"
            >
              <ShieldCheck className="w-4 h-4" />
              {claiming ? "Activating Enrolment Pass..." : "Activate Course Access on My Account"}
            </button>
          </div>
        )}
      </div>
      </main>
    </div>
  );
}

export default function NexusClaimPage() {
  return (
    <Suspense fallback={<main className="max-w-xl mx-auto px-4 py-12 text-xs text-slate-400">Loading enrolment pass...</main>}>
      <NexusClaimContent />
    </Suspense>
  );
}
