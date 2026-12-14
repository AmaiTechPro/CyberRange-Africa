// frontend/src/app/register/page.tsx
"use client";

import { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { api } from "@/lib/api";

const FALLBACK_TRACKS = [
  { slug: "networking", title: "Networking", description: "Enterprise Routing, Switching, Campus Architecture & WAN" },
  { slug: "cybersecurity", title: "Cybersecurity", description: "Perimeter Defense, SOC Operations & Threat Detection" },
  { slug: "cloud-devops", title: "Cloud & DevOps", description: "Cloud Infrastructure, Kubernetes & Linux Systems" },
  { slug: "network-automation", title: "Network Automation", description: "Python NetDevOps, RESTCONF/NETCONF, YANG & Ansible" },
];

function RegisterForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const nextPath = searchParams?.get("next") || "";
  const loginRedirect = nextPath && nextPath.startsWith("/") ? `/login?next=${encodeURIComponent(nextPath)}` : "/login";

  const [tracks, setTracks] = useState(FALLBACK_TRACKS);
  const [form, setForm] = useState({
    full_name: "",
    email: "",
    password: "",
    country: "Kenya",
    role: "student",
    instructor_bio: "",
    requested_tracks: ["networking"] as string[],
  });
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    api.get("/academy/tracks")
      .then((res) => {
        if (res.data?.tracks?.length) setTracks(res.data.tracks);
      })
      .catch(() => {});
  }, []);

  const toggleTrack = (slug: string) => {
    setForm((prev) => {
      const exists = prev.requested_tracks.includes(slug);
      const next = exists
        ? prev.requested_tracks.filter((s) => s !== slug)
        : [...prev.requested_tracks, slug];
      return { ...prev, requested_tracks: next };
    });
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setNotice("");
    if (form.role === "instructor" && form.requested_tracks.length === 0) {
      setError("Please select at least one Academic Track you wish to teach.");
      return;
    }
    try {
      await api.post("/auth/register", form);
      if (form.role === "instructor") {
        setNotice(
          "Account created! Your Instructor application and requested tracks have been forwarded to the Platform Administrator for review. You may sign in as a Student while approval is pending."
        );
        setTimeout(() => router.push(loginRedirect), 2800);
      } else {
        router.push(loginRedirect);
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || "Registration failed");
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center px-4 py-10 bg-slate-950">
      <form onSubmit={handleSubmit} className="w-full max-w-lg bg-slate-900 border border-slate-800 rounded-2xl p-8 space-y-4">
        <div>
          <div className="text-xs font-mono text-emerald-400 uppercase tracking-wider">CyberRange Learning Center</div>
          <h1 className="text-2xl font-bold mt-1">Create Institutional Account</h1>
        </div>
        {error && (
          <div className="p-3 rounded-lg bg-red-500/10 border border-red-500/40 text-red-400 text-sm space-y-1.5">
            <div>{error}</div>
            {error.toLowerCase().includes("already registered") && (
              <div className="text-xs text-slate-300">
                Already have an account?{" "}
                <Link href={loginRedirect} className="text-emerald-400 font-semibold hover:underline">
                  Sign in
                </Link>{" "}
                or{" "}
                <Link
                  href={`/forgot-password?email=${encodeURIComponent(form.email)}${nextPath ? `&next=${encodeURIComponent(nextPath)}` : ""}`}
                  className="text-sky-400 font-semibold hover:underline"
                >
                  reset your password
                </Link>
                .
              </div>
            )}
          </div>
        )}
        {notice && <div className="p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/40 text-emerald-300 text-sm">{notice}</div>}
        <div>
          <label className="block text-sm text-slate-400 mb-1">Full Name</label>
          <input required value={form.full_name} onChange={(e) => setForm({ ...form, full_name: e.target.value })}
            className="w-full px-4 py-2 rounded-lg bg-slate-950 border border-slate-800" />
        </div>
        <div className="grid sm:grid-cols-2 gap-3">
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
        </div>
        <div>
          <label className="block text-sm text-slate-400 mb-1">Account Role</label>
          <select value={form.role} onChange={(e) => setForm({ ...form, role: e.target.value })}
            className="w-full px-4 py-2 rounded-lg bg-slate-950 border border-slate-800">
            <option value="student">Student</option>
            <option value="instructor">Instructor (Requires Admin Track Approval)</option>
          </select>
        </div>
        {form.role === "instructor" && (
          <div className="space-y-3 p-4 rounded-xl bg-amber-500/5 border border-amber-500/30">
            <div className="text-xs text-amber-300 font-semibold">
              Select Academic Tracks to Teach (Multi-Select — Subject to Admin Allocation):
            </div>
            <div className="grid sm:grid-cols-2 gap-2">
              {tracks.map((tr) => {
                const checked = form.requested_tracks.includes(tr.slug);
                return (
                  <label
                    key={tr.slug}
                    className={`flex items-start gap-2.5 p-2.5 rounded-lg border cursor-pointer text-xs transition ${
                      checked
                        ? "bg-emerald-500/15 border-emerald-500/50 text-white"
                        : "bg-slate-950/70 border-slate-800 text-slate-300 hover:border-slate-700"
                    }`}
                  >
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={() => toggleTrack(tr.slug)}
                      className="mt-0.5 accent-emerald-500"
                    />
                    <div>
                      <div className="font-bold">{tr.title}</div>
                      <div className="text-[11px] text-slate-400 leading-snug">{tr.description}</div>
                    </div>
                  </label>
                );
              })}
            </div>
            <div>
              <label className="block text-xs text-slate-300 mb-1">Certifications &amp; Teaching Qualifications</label>
              <textarea
                rows={2}
                required
                placeholder="e.g., CCNP Enterprise, CCNA 200-301, KCNA, Certified Network Security Practitioner"
                value={form.instructor_bio}
                onChange={(e) => setForm({ ...form, instructor_bio: e.target.value })}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-xs"
              />
            </div>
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
          Already registered? <Link href={loginRedirect} className="text-emerald-400 hover:underline">Sign In</Link>
        </p>
      </form>
    </div>
  );
}

export default function RegisterPage() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-slate-950" />}>
      <RegisterForm />
    </Suspense>
  );
}
