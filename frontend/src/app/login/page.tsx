// frontend/src/app/login/page.tsx
"use client";

import { Suspense, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { api } from "@/lib/api";

function LoginForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const nextPath = searchParams?.get("next") || "";
  const reason = searchParams?.get("reason") || "";

  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    try {
      const form = new URLSearchParams();
      form.append("username", email);
      form.append("password", password);
      const { data } = await api.post("/auth/login", form);
      localStorage.setItem("cr_token", data.access_token);
      localStorage.setItem("cr_user", JSON.stringify(data.user));

      const savedClaim = typeof window !== "undefined" ? sessionStorage.getItem("cr_pending_claim_url") : null;
      const targetRedirect =
        (nextPath && nextPath.startsWith("/") ? nextPath : "") ||
        (savedClaim && savedClaim.startsWith("/enrol/claim") ? savedClaim : "");

      if (targetRedirect) {
        if (typeof window !== "undefined") sessionStorage.removeItem("cr_pending_claim_url");
        router.push(targetRedirect);
        return;
      }

      if (data.user.role === "admin") router.push("/dashboard/admin");
      else if (data.user.role === "instructor") router.push("/dashboard/instructor");
      else router.push("/dashboard/student");
    } catch (err: any) {
      setError(err.response?.data?.detail || "Authentication failed");
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center px-4 bg-slate-950">
      <form onSubmit={handleLogin} className="w-full max-w-md bg-slate-900 border border-slate-800 rounded-2xl p-8 space-y-5">
        <h1 className="text-2xl font-bold">Sign in to CyberRange Learning Center</h1>
        {reason === "session_expired" && (
          <div className="p-3.5 rounded-lg bg-amber-500/10 border border-amber-500/40 text-amber-300 text-xs leading-relaxed">
            Session expired because your account was signed in on another device. Only one active session is allowed per student account.
          </div>
        )}
        {error && <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/40 text-red-400 text-sm">{error}</div>}
        <div>
          <label className="block text-sm text-slate-400 mb-1">Email</label>
          <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)}
            className="w-full px-4 py-2.5 rounded-lg bg-slate-950 border border-slate-800 focus:border-emerald-500 outline-none" />
        </div>
        <div>
          <div className="flex items-center justify-between mb-1">
            <label className="block text-sm text-slate-400">Password</label>
            <Link
              href={nextPath ? `/forgot-password?next=${encodeURIComponent(nextPath)}` : "/forgot-password"}
              className="text-xs text-sky-400 hover:underline"
            >
              Forgot password?
            </Link>
          </div>
          <input type="password" required value={password} onChange={(e) => setPassword(e.target.value)}
            className="w-full px-4 py-2.5 rounded-lg bg-slate-950 border border-slate-800 focus:border-emerald-500 outline-none" />
        </div>
        <button type="submit" className="w-full py-2.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold">
          Sign In
        </button>
        <p className="text-sm text-slate-400 text-center">
          No account?{" "}
          <Link href={nextPath ? `/register?next=${encodeURIComponent(nextPath)}` : "/register"} className="text-emerald-400 hover:underline">
            Register here
          </Link>
        </p>
      </form>
    </div>
  );
}

export default function LoginPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-slate-950" />}>
      <LoginForm />
    </Suspense>
  );
}
