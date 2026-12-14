"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { api } from "@/lib/api";
import { CheckCircle2, AlertTriangle, MailCheck, ArrowRight, RefreshCw } from "lucide-react";

function VerifyEmailContent() {
  const searchParams = useSearchParams();
  const token = (searchParams?.get("token") || "").trim();

  const [status, setStatus] = useState<"idle" | "verifying" | "verified" | "error">(token ? "verifying" : "idle");
  const [message, setMessage] = useState<string>("");
  const [resending, setResending] = useState(false);
  const [resendMsg, setResendMsg] = useState<{ type: "ok" | "err"; text: string } | null>(null);
  const [hasSession, setHasSession] = useState(false);

  useEffect(() => {
    if (typeof window !== "undefined") {
      setHasSession(Boolean(localStorage.getItem("cr_token")));
    }
  }, []);

  useEffect(() => {
    if (!token) return;
    setStatus("verifying");
    api
      .post("/auth/verify-email", { token })
      .then((res) => {
        setStatus("verified");
        setMessage(res.data?.message || "Your email address has been verified.");
      })
      .catch((err: any) => {
        setStatus("error");
        setMessage(err?.response?.data?.detail || "This verification link is invalid or has expired.");
      });
  }, [token]);

  const handleResend = async () => {
    setResending(true);
    setResendMsg(null);
    try {
      const res = await api.post("/auth/resend-verification");
      setResendMsg({ type: "ok", text: res.data?.message || "Verification link sent." });
    } catch (err: any) {
      setResendMsg({
        type: "err",
        text: err?.response?.data?.detail || "Please sign in first to resend your verification email.",
      });
    } finally {
      setResending(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center px-4 bg-slate-950">
      <div className="w-full max-w-md bg-slate-900 border border-slate-800 rounded-2xl p-8 space-y-5 shadow-2xl">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 text-xs font-bold">
          <MailCheck className="w-3.5 h-3.5" /> Institutional Email Verification
        </div>

        {status === "verifying" && (
          <div className="space-y-2">
            <h1 className="text-xl font-bold text-white">Verifying Your Email...</h1>
            <p className="text-xs text-slate-400">Confirming your verification link with CyberRange Learning Center.</p>
          </div>
        )}

        {status === "verified" && (
          <div className="space-y-4">
            <div className="flex items-center gap-2.5 text-emerald-400 font-bold text-lg">
              <CheckCircle2 className="w-6 h-6 shrink-0" />
              <span>Email Address Verified</span>
            </div>
            <p className="text-xs sm:text-sm text-slate-300 leading-relaxed">{message}</p>
            <div className="flex flex-col sm:flex-row gap-2.5 pt-2">
              <Link
                href={hasSession ? "/profile?tab=credentials" : "/login"}
                className="flex-1 py-2.5 px-4 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-extrabold text-xs inline-flex items-center justify-center gap-1.5 transition"
              >
                {hasSession ? "View Unlocked Certificates" : "Sign In to Continue"} <ArrowRight className="w-4 h-4" />
              </Link>
            </div>
          </div>
        )}

        {(status === "error" || status === "idle") && (
          <div className="space-y-4">
            <h1 className="text-xl font-bold text-white">
              {status === "error" ? "Verification Link Expired" : "Verify Your Student Email"}
            </h1>
            {status === "error" && (
              <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/40 text-rose-300 text-xs flex items-start gap-2.5">
                <AlertTriangle className="w-4 h-4 shrink-0 mt-0.5" />
                <span>{message}</span>
              </div>
            )}
            <p className="text-xs text-slate-300 leading-relaxed">
              You can access courses and labs anytime. Verifying your email unlocks official downloadable PDF certificates and self-service password reset.
            </p>

            {resendMsg && (
              <div
                className={`p-3 rounded-xl border text-xs ${
                  resendMsg.type === "ok"
                    ? "bg-emerald-500/10 border-emerald-500/40 text-emerald-300"
                    : "bg-amber-500/10 border-amber-500/40 text-amber-300"
                }`}
              >
                {resendMsg.text}
              </div>
            )}

            {hasSession ? (
              <button
                type="button"
                onClick={handleResend}
                disabled={resending}
                className="w-full py-2.5 px-4 rounded-xl bg-emerald-500 hover:bg-emerald-400 disabled:opacity-50 text-slate-950 font-extrabold text-xs inline-flex items-center justify-center gap-2 transition"
              >
                <RefreshCw className={`w-4 h-4 ${resending ? "animate-spin" : ""}`} />
                {resending ? "Sending Verification Link..." : "Send Fresh Verification Email"}
              </button>
            ) : (
              <Link
                href="/login?next=/verify-email"
                className="w-full py-2.5 px-4 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-extrabold text-xs inline-flex items-center justify-center gap-2 transition"
              >
                Sign In to Request Verification Link <ArrowRight className="w-4 h-4" />
              </Link>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

export default function VerifyEmailPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-slate-950" />}>
      <VerifyEmailContent />
    </Suspense>
  );
}
