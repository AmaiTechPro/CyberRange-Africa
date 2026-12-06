"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AlertTriangle, ArrowRight } from "lucide-react";

interface PlanLimitModalProps {
  message: string | null;
  onClose: () => void;
  title?: string;
  redirectSeconds?: number;
}

export function PlanLimitModal({
  message,
  onClose,
  title = "Plan Limit Reached",
  redirectSeconds = 5,
}: PlanLimitModalProps) {
  const router = useRouter();
  const [secondsLeft, setSecondsLeft] = useState(redirectSeconds);

  useEffect(() => {
    if (!message) return;
    setSecondsLeft(redirectSeconds);
  }, [message, redirectSeconds]);

  useEffect(() => {
    if (!message) return;
    if (secondsLeft <= 0) {
      router.push("/pricing");
      return;
    }
    const timer = setTimeout(() => {
      setSecondsLeft((prev) => prev - 1);
    }, 1000);
    return () => clearTimeout(timer);
  }, [message, secondsLeft, router]);

  if (!message) return null;

  return (
    <div className="fixed inset-0 z-50 bg-slate-950/85 backdrop-blur-sm flex items-center justify-center p-4">
      <div className="max-w-md w-full rounded-2xl border border-amber-500/40 bg-slate-900 p-6 shadow-2xl text-center space-y-4">
        <div className="mx-auto w-12 h-12 rounded-full bg-amber-500/15 border border-amber-500/30 flex items-center justify-center text-amber-400">
          <AlertTriangle className="w-6 h-6" />
        </div>
        <h3 className="text-lg font-bold text-white">{title}</h3>
        <p className="text-sm text-slate-300 leading-relaxed">{message}</p>
        <p className="text-xs font-mono text-amber-300">
          Redirecting to upgrade plans in {secondsLeft}s...
        </p>
        <div className="flex items-center justify-center gap-3 pt-2">
          <button
            onClick={onClose}
            className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold transition"
          >
            Stay Here
          </button>
          <button
            onClick={() => router.push("/pricing")}
            className="px-5 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-xs font-bold inline-flex items-center gap-1.5 transition"
          >
            Upgrade Plan Now <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>
    </div>
  );
}
