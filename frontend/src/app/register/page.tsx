// frontend/src/app/register/page.tsx
"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { api } from "@/lib/api";

export default function RegisterPage() {
  const router = useRouter();
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    country: "Kenya",
    role: "student",
    instructor_bio: "",
  });
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setNotice("");
    try {
      await api.post("/auth/register", form);
      if (form.role === "instructor") {
        setNotice(
          "Account created! Your Instructor application has been forwarded to the Platform Administrator for credential review. You may sign in as a Student while approval is pending."
        );
        setTimeout(() => router.push("/login"), 2600);
      } else {
        router.push("/login");
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || "Registration failed");
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center px-4 py-10 bg-slate-950">
      <form onSubmit={handleSubmit} className="w-full max-w-md bg-slate-900 border border-slate-800 rounded-2xl p-8 space-y-4">
        <div>
          <div className="text-xs font-mono text-emerald-400 uppercase tracking-wider">CyberRange Learning Center</div>
          <h1 className="text-2xl font-bold mt-1">Create Institutional Account</h1>
        </div>
        {error && <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/40 text-red-400 text-sm">{error}</div>}
        {notice && <div className="p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/40 text-emerald-300 text-sm">{notice}</div>}
        <div>
          <label className="block text-sm text-slate-400 mb-1">Full Name</label>
          <input required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })}
            className="w-full px-4 py-2 rounded-lg bg-slate-950 border border-slate-800" />
        </div>
        <div>
          <label className="block text-sm text-slate-400 mb-1">Email</label>
          <input type="email" required value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })}
            className="w-full px-4 py-2 rounded-lg bg-slate-950 border border-slate-800" />
        </div>
        <div>
          <label className="block text-sm text-slate-400 mb-1">Country</label>
          <select value={form.country} onChange={(e) => setForm({ ...form, country: e.target.value })}
            className="w-full px-4 py-2 rounded-lg bg-slate-950 border border-slate-800">
            <option>Kenya</option>
            <option>Nigeria</option>
            <option>South Africa</option>
            <option>Ghana</option>
            <option>Rwanda</option>
            <option>Egypt</option>
            <option>Global</option>
          </select>
        </div>
        <div>
          <label className="block text-sm text-slate-400 mb-1">Account Role</label>
          <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}
            className="w-full px-4 py-2 rounded-lg bg-slate-950 border border-slate-800">
            <option value="student">Student</option>
            <option value="instructor">Instructor (Requires Admin Approval)</option>
          </select>
        </div>
        {form.role === "instructor" && (
          <div className="space-y-2 p-3 rounded-xl bg-amber-500/5 border border-amber-500/30">
            <div className="text-xs text-amber-300 font-semibold">
              Instructor Vetting Policy: Instructor privileges are activated only after Administrator verification.
            </div>
            <textarea
              rows={2}
              required
              placeholder="Certifications & teaching track (e.g., CCNP Enterprise, CCNA 200-301, Network Security)"
              value={form.instructor_bio}
              onChange={(e) => setForm({ ...form, instructor_bio: e.target.value })}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs"
            />
          </div>
        )}
        <div>
          <label className="block text-sm text-slate-400 mb-1">Password (min 8 chars)</label>
          <input type="password" required minLength={8} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })}
            className="w-full px-4 py-2 rounded-lg bg-slate-950 border border-slate-800" />
        </div>
        <button type="submit" className="w-full py-2.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold">
          {form.role === "instructor" ? "Submit Instructor Application" : "Create Account"}
        </button>
        <p className="text-sm text-slate-400 text-center">
          Already registered? <Link href="/login" className="text-emerald-400 hover:underline">Sign In</Link>
        </p>
      </form>
    </div>
  );
}
