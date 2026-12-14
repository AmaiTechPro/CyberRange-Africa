"use client";

import { Suspense, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { api } from "@/lib/api";
import { KeyRound, Mail, ArrowLeft, CheckCircle2 } from "lucide-react";

function ForgotPasswordForm() {
  const searchParams = useSearchParams();
  const nextPath = searchParams?.get("next") || "";
  const [email, setEmail] = useState(searchParams?.get("email") || "");
  const [submitting, setSubmitting] = useState(false);
  const [submittedMsg, setSubmittedMsg] = useState("");
  const [error, setError] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    setError("");
    setSubmittedMsg("");
    try {
      const res = await api.post("/auth/forgot-password", { email: email.trim() });
      setSubmittedMsg(
        res.data?.message || "If an account with a verified email matches that address, a password reset link has been sent."
      );
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Unable to process password reset request right now.");
    } finally {
      setSubmitting(false);
    }
  };

  const loginHref = nextPath ? `/login?next=${encodeURIComponent(nextPath)}` : "/login";

  return (
    <div className="min-h-screen flex items-center justify-center px-4 bg-slate-950">
      <form onSubmit={handleSubmit} className="w-full max-w-md bg-slate-900 border border-slate-800 rounded-2xl p-8 space-y-5 shadow-2xl">
        <div className="space-y-1.5">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-sky-500/15 border border-sky-500/30 text-sky-300 text-xs font-bold">
            <KeyRound className="w-3.5 h-3.5" /> Account Recovery
          </div>
          <h1 className="text-2xl font-bold text-white">Reset Your Password</h1>
          <p className="text-xs text-slate-400 leading-relaxed">
            Enter the verified email address associated with your CyberRange account and we&apos;ll send you a secure reset link.
          </p>
        </div>

        {error && (
          <div className="p-3 rounded-xl bg-rose-500/10 border border-rose-500/40 text-rose-300 text-xs">{error}</div>
        )}

        {submittedMsg ? (
          <div className="p-4 rounded-xl bg-emerald-500/10 border border-emerald-500/40 text-emerald-200 text-xs space-y-2 leading-relaxed">
            <div className="flex items-center gap-2 font-bold text-emerald-400 text-sm">
              <CheckCircle2 className="w-4 h-4" /> Check Your Inbox
            </div>
            <p>{submittedMsg}</p>
            <p className="text-[11px] text-slate-400">
              Note: Self-service password reset requires a verified email address. If you haven&apos;t verified your email yet, contact Platform Support or your administrator.
            </p>
          </div>
        ) : (
          <>
            <div>
              <label className="block text-sm text-slate-400 mb-1">Registered Email Address</label>
              <div className="relative">
                <Mail className="w-4 h-4 text-slate-500 absolute left-3.5 top-3" />
                <input
                  type="email"
                  required
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="student@example.com"
                  className="w-full pl-10 pr-4 py-2.5 rounded-lg bg-slate-950 border border-slate-800 focus:border-sky-500 outline-none text-sm"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full py-2.5 rounded-lg bg-sky-500 hover:bg-sky-400 disabled:opacity-50 text-slate-950 font-bold text-sm transition"
            >
              {submitting ? "Sending Reset Link..." : "Send Password Reset Link"}
            </button>
          </>
        )}

        <div className="pt-1 text-center">
          <Link href={loginHref} className="inline-flex items-center gap-1.5 text-xs text-slate-400 hover:text-emerald-400 transition">
            <ArrowLeft className="w-3.5 h-3.5" /> Back to Sign In
          </Link>
        </div>
      </form>
    </div>
  );
}

export default function ForgotPasswordPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-slate-950" />}>
      <ForgotPasswordForm />
    </Suspense>
  );
}
