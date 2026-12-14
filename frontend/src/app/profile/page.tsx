"use client";

import { Suspense, useEffect, useState } from "react";
import { useSearchParams, useRouter } from "next/navigation";
import Link from "next/link";
import { api } from "@/lib/api";
import {
  Award,
  FileDown,
  FileText,
  ShieldCheck,
  CheckCircle2,
  Clock,
  User as UserIcon,
  CreditCard,
  Lock,
  Sparkles,
  Info,
} from "lucide-react";
import { CertificateModal, CertificateData } from "@/components/CertificateModal";
import { downloadCertificatePDF, downloadTranscriptPDF } from "@/lib/pdfGenerator";

type TabKey = "profile" | "credentials" | "transcript" | "billing";

function ProfileHubContent() {
  const searchParams = useSearchParams();
  const router = useRouter();
  const initialTab = (searchParams?.get("tab") as TabKey) || "profile";
  const [activeTab, setActiveTab] = useState<TabKey>(initialTab);

  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [country, setCountry] = useState("Kenya");
  const [role, setRole] = useState("STUDENT");
  const [xp, setXp] = useState(0);
  const [emailVerified, setEmailVerified] = useState<boolean>(true);
  const [sendingVerify, setSendingVerify] = useState(false);
  const [verifyFeedback, setVerifyFeedback] = useState<{ type: "ok" | "err"; text: string } | null>(null);

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [statusMsg, setStatusMsg] = useState<{ type: "ok" | "err"; text: string } | null>(null);
  const [saving, setSaving] = useState(false);

  const [transcript, setTranscript] = useState<any>(null);
  const [billingInfo, setBillingInfo] = useState<any>(null);
  const [selectedCert, setSelectedCert] = useState<CertificateData | null>(null);

  useEffect(() => {
    const qTab = searchParams?.get("tab") as TabKey;
    if (qTab && ["profile", "credentials", "transcript", "billing"].includes(qTab)) {
      setActiveTab(qTab);
    }
  }, [searchParams]);

  useEffect(() => {
    api.get("/auth/me").then((res) => {
      setFullName(res.data.full_name || "");
      setEmail(res.data.email || "");
      setCountry(res.data.country || "Kenya");
      setRole(res.data.role || "STUDENT");
      setXp(res.data.xp_points ?? 0);
      setEmailVerified(Boolean(res.data.email_verified));
    });
    api
      .get("/certificates/transcript")
      .then((res) => setTranscript(res.data))
      .catch(() => {});
    api
      .get("/billing/plans")
      .then((res) => setBillingInfo(res.data))
      .catch(() => {});
  }, []);

  const switchTab = (tab: TabKey) => {
    setActiveTab(tab);
    router.replace(`/profile?tab=${tab}`);
  };

  const handleSendVerification = async () => {
    setSendingVerify(true);
    setVerifyFeedback(null);
    try {
      const res = await api.post("/auth/resend-verification");
      setVerifyFeedback({ type: "ok", text: res.data?.message || "Verification link sent to your email." });
    } catch (err: any) {
      setVerifyFeedback({
        type: "err",
        text: err?.response?.data?.detail || "Unable to send verification link right now.",
      });
    } finally {
      setSendingVerify(false);
    }
  };

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setStatusMsg(null);
    try {
      const payload: Record<string, string> = { full_name: fullName, country };
      if (newPassword) {
        payload.current_password = currentPassword;
        payload.new_password = newPassword;
      }
      const res = await api.patch("/auth/me", payload);
      setFullName(res.data.full_name);
      setCountry(res.data.country);
      setCurrentPassword("");
      setNewPassword("");
      setStatusMsg({
        type: "ok",
        text: "Profile saved. Your official name on future and existing certificates is up to date.",
      });
    } catch (err: any) {
      setStatusMsg({
        type: "err",
        text: err?.response?.data?.detail || "Failed to update profile.",
      });
    } finally {
      setSaving(false);
    }
  };

  const certificates: CertificateData[] = transcript?.certificates || [];
  const records: any[] = transcript?.records || [];
  const ent = billingInfo?.entitlement;

  const initials = (fullName || "U")
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((p) => p[0]?.toUpperCase())
    .join("");

  const tabs: { key: TabKey; label: string; icon: any }[] = [
    { key: "profile", label: "Profile & Security", icon: UserIcon },
    { key: "credentials", label: `Badges & Certificates (${certificates.length})`, icon: Award },
    { key: "transcript", label: "Learning History & Transcript", icon: FileText },
    { key: "billing", label: "Plans & Compute Quota", icon: CreditCard },
  ];

  return (
    <main className="max-w-5xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 flex items-center gap-3 text-xs text-emerald-200">
        <Info className="w-4 h-4 text-emerald-400 shrink-0" />
        <span>
          <strong>Reminder:</strong> Verify your legal profile name below — it prints directly on your official verifiable certificates and academic transcripts.
        </span>
      </div>

      <section className="rounded-2xl border border-slate-800 bg-gradient-to-r from-slate-900 via-slate-900 to-emerald-950/30 p-6 md:p-8 flex flex-col md:flex-row md:items-center justify-between gap-6">
        <div className="flex items-center gap-5">
          <div className="w-20 h-20 rounded-full border-2 border-emerald-400/60 bg-slate-950 flex items-center justify-center text-2xl font-bold text-emerald-300 shrink-0 shadow-lg">
            {initials}
          </div>
          <div>
            <p className="text-xs uppercase tracking-widest text-emerald-400 font-semibold">Welcome,</p>
            <h1 className="text-2xl md:text-3xl font-bold text-white tracking-tight mt-0.5">{fullName || "Engineer"}</h1>
            <div className="flex flex-wrap items-center gap-2 mt-2 text-xs text-slate-400">
              <span className="px-2.5 py-0.5 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300 font-semibold uppercase">
                {role}
              </span>
              <span>•</span>
              <span>{country}</span>
              <span>•</span>
              <span className="text-amber-300 font-semibold">{ent?.tier_name || "Explorer (Free)"}</span>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-3 gap-4 border-t md:border-t-0 md:border-l border-slate-800 pt-4 md:pt-0 md:pl-6 text-center">
          <div>
            <div className="text-2xl font-bold text-amber-400">{certificates.length}</div>
            <div className="text-[11px] text-slate-400 mt-0.5">Credentials</div>
          </div>
          <div>
            <div className="text-2xl font-bold text-emerald-400">{records.length}</div>
            <div className="text-[11px] text-slate-400 mt-0.5">Labs Logged</div>
          </div>
          <div>
            <div className="text-2xl font-bold text-white">{xp}</div>
            <div className="text-[11px] text-slate-400 mt-0.5">Total XP</div>
          </div>
        </div>
      </section>

      <div className="flex items-center gap-2 border-b border-slate-800 overflow-x-auto">
        {tabs.map((t) => {
          const Icon = t.icon;
          const active = activeTab === t.key;
          return (
            <button
              key={t.key}
              type="button"
              onClick={() => switchTab(t.key)}
              className={`flex items-center gap-2 px-4 py-3 text-xs font-semibold whitespace-nowrap border-b-2 transition ${
                active
                  ? "border-emerald-400 text-emerald-400"
                  : "border-transparent text-slate-400 hover:text-slate-200"
              }`}
            >
              <Icon className="w-4 h-4" />
              <span>{t.label}</span>
            </button>
          );
        })}
      </div>

      {activeTab === "profile" && (
        <form onSubmit={handleSave} className="space-y-5 rounded-2xl border border-slate-800 bg-slate-900/60 p-6">
          <div>
            <h2 className="text-lg font-bold text-white">Basic Information &amp; Account Security</h2>
            <p className="text-xs text-slate-400 mt-0.5">Update your certificate display name, region, or account password.</p>
          </div>

          {statusMsg && (
            <div
              className={`text-sm px-4 py-2.5 rounded-lg border ${
                statusMsg.type === "ok"
                  ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300"
                  : "bg-rose-500/10 border-rose-500/30 text-rose-300"
              }`}
            >
              {statusMsg.text}
            </div>
          )}

          <div>
            <label className="block text-xs font-medium text-slate-400 mb-1.5">Email Address (Login ID)</label>
            <input
              type="email"
              value={email}
              disabled
              className="w-full rounded-lg border border-slate-800 bg-slate-950/60 px-3.5 py-2 text-sm text-slate-400 cursor-not-allowed"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Full Legal Name (Printed on Certificates)</label>
              <input
                type="text"
                required
                minLength={2}
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2 text-sm text-slate-100 focus:border-emerald-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Country / Region</label>
              <input
                type="text"
                required
                value={country}
                onChange={(e) => setCountry(e.target.value)}
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2 text-sm text-slate-100 focus:border-emerald-500 focus:outline-none"
              />
            </div>
          </div>

          <hr className="border-slate-800" />

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">
                Current Password <span className="text-slate-500">(required only to change password)</span>
              </label>
              <input
                type="password"
                value={currentPassword}
                onChange={(e) => setCurrentPassword(e.target.value)}
                placeholder="••••••••"
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2 text-sm text-slate-100 focus:border-emerald-500 focus:outline-none"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">New Password</label>
              <input
                type="password"
                minLength={8}
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                placeholder="Min 8 characters"
                className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3.5 py-2 text-sm text-slate-100 focus:border-emerald-500 focus:outline-none"
              />
            </div>
          </div>

          <div className="flex justify-end">
            <button
              type="submit"
              disabled={saving}
              className="bg-emerald-500 hover:bg-emerald-400 disabled:opacity-50 text-slate-950 font-bold px-5 py-2 rounded-lg text-sm transition"
            >
              {saving ? "Saving..." : "Save Profile Changes"}
            </button>
          </div>
        </form>
      )}

      {activeTab === "credentials" && (
        <section className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
          <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
            <div className="flex items-center gap-2">
              <ShieldCheck className="w-5 h-5 text-amber-400" />
              <h2 className="text-lg font-bold text-white">Earned Credentials ({certificates.length})</h2>
            </div>
            <Link href="/pricing" className="text-xs text-amber-400 hover:underline font-semibold">
              Upgrade to Pro to unlock all certificates →
            </Link>
          </div>

          {certificates.length === 0 ? (
            <p className="text-sm text-slate-400">
              No certificates earned yet. Complete and pass any lab or course assessment to generate your credential.
            </p>
          ) : (
            <div className="grid sm:grid-cols-2 gap-4">
              {certificates.map((c) => {
                const unlocked = c.is_unlocked !== false;
                const verifyUrl =
                  typeof window !== "undefined" ? `${window.location.origin}/verify/${c.certificate_number}` : "";
                return (
                  <div
                    key={c.id}
                    className="rounded-xl border border-slate-800 bg-slate-950 p-4 flex flex-col justify-between gap-4"
                  >
                    <div>
                      <div className="flex items-center justify-between text-xs mb-1">
                        <span className="font-mono text-emerald-400">{c.certificate_number}</span>
                        <span className="text-amber-400 font-semibold">
                          {c.score}/{c.max_points} pts
                        </span>
                      </div>
                      <h3 className="font-bold text-white text-sm">{c.credential_title}</h3>
                      <p className="text-xs text-slate-400 mt-1">
                        Issued {new Date(c.issued_at).toLocaleDateString()} • {c.category.toUpperCase()}
                      </p>
                    </div>
                    <div className="flex items-center gap-2">
                      <button
                        onClick={() => setSelectedCert(c)}
                        className="flex-1 py-1.5 px-3 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-200 text-xs font-semibold flex items-center justify-center gap-1.5"
                      >
                        <Award className="w-3.5 h-3.5 text-amber-400" />
                        {unlocked ? "View Credential" : "Preview & Unlock"}
                      </button>
                      {unlocked ? (
                        <button
                          onClick={() => downloadCertificatePDF(c, verifyUrl)}
                          className="py-1.5 px-3 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-xs font-bold flex items-center gap-1.5"
                        >
                          <FileDown className="w-3.5 h-3.5" /> PDF
                        </button>
                      ) : (
                        <button
                          onClick={() => setSelectedCert(c)}
                          className="py-1.5 px-3 rounded-lg bg-amber-400 hover:bg-amber-300 text-slate-950 text-xs font-bold flex items-center gap-1.5"
                        >
                          <Lock className="w-3.5 h-3.5" /> Unlock
                        </button>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </section>
      )}

      {activeTab === "transcript" && (
        <section className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6">
          <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
            <div className="flex items-center gap-2">
              <FileText className="w-5 h-5 text-emerald-400" />
              <h2 className="text-lg font-bold text-white">Official Academic &amp; Lab Transcript</h2>
            </div>
            {transcript && (
              <button
                onClick={() => downloadTranscriptPDF(transcript)}
                className="px-4 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs flex items-center gap-2 transition"
              >
                <FileDown className="w-4 h-4" /> Download Full Transcript (PDF)
              </button>
            )}
          </div>

          {records.length === 0 ? (
            <p className="text-sm text-slate-400">Your completed and attempted labs will appear on your transcript automatically.</p>
          ) : (
            <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-800 text-slate-400 uppercase">
                      <th className="py-2.5 pr-4">Lab / Course Title</th>
                      <th className="py-2.5 px-3">Track</th>
                      <th className="py-2.5 px-3">Instructor</th>
                      <th className="py-2.5 px-3">Started</th>
                      <th className="py-2.5 px-3">Completed</th>
                      <th className="py-2.5 px-3">Score</th>
                      <th className="py-2.5 pl-3 text-right">Credential Status</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-800/70">
                    {records.map((r) => (
                      <tr key={r.session_id} className="text-slate-200">
                        <td className="py-3 pr-4 font-semibold">{r.title}</td>
                        <td className="py-3 px-3 uppercase text-slate-400">{r.category}</td>
                        <td className="py-3 px-3 text-slate-300">{r.instructor_name || "Prof. Brian David Amai"}</td>
                        <td className="py-3 px-3 text-slate-400">{r.started_at ? new Date(r.started_at).toLocaleDateString() : "—"}</td>
                        <td className="py-3 px-3 text-slate-400">{r.completed_at ? new Date(r.completed_at).toLocaleDateString() : "—"}</td>
                        <td className="py-3 px-3 font-mono">{r.score}/{r.max_points}</td>
                        <td className="py-3 pl-3 text-right font-mono">
                          {r.certificate_number && r.is_unlocked ? (
                            <span className="inline-flex items-center gap-1 text-emerald-400 font-semibold"><CheckCircle2 className="w-3.5 h-3.5" /> {r.certificate_number}</span>
                          ) : r.certificate_number ? (
                            <span className="inline-flex items-center gap-1 text-amber-400"><Lock className="w-3.5 h-3.5" /> Locked Preview</span>
                          ) : (
                            <span className="inline-flex items-center gap-1 text-slate-400"><Clock className="w-3.5 h-3.5" /> In Progress</span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
            </div>
          )}
        </section>
      )}

      {activeTab === "billing" && (
        <section className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-bold text-white">Subscription Tier &amp; Monthly Lab Compute</h2>
              <p className="text-xs text-slate-400 mt-0.5">
                Active Plan: <strong className="text-emerald-400">{ent?.tier_name || "Explorer (Free)"}</strong>
              </p>
            </div>
            <Link
              href="/pricing"
              className="px-4 py-2 rounded-xl bg-amber-400 hover:bg-amber-300 text-slate-950 font-bold text-xs inline-flex items-center gap-1.5 transition"
            >
              <Sparkles className="w-3.5 h-3.5" /> Manage Plans &amp; Upgrade
            </Link>
          </div>

          {ent && (
            <div className="rounded-xl border border-slate-800 bg-slate-950 p-4 space-y-2">
              <div className="flex items-center justify-between text-xs">
                <span className="text-slate-300 font-semibold">Monthly Container Compute Used</span>
                <span className="font-mono text-emerald-400">
                  {ent.used_minutes} / {ent.quota_minutes} mins ({ent.remaining_minutes} mins remaining)
                </span>
              </div>
              <div className="w-full h-2.5 rounded-full bg-slate-800 overflow-hidden">
                <div
                  className="h-full bg-emerald-500 transition-all"
                  style={{
                    width: `${Math.min(100, Math.round((ent.used_minutes / Math.max(1, ent.quota_minutes)) * 100))}%`,
                  }}
                />
              </div>
            </div>
          )}
        </section>
      )}

      {selectedCert && <CertificateModal cert={selectedCert} onClose={() => setSelectedCert(null)} />}
    </main>
  );
}

export default function ProfileSettingsPage() {
  return (
    <Suspense fallback={<main className="max-w-5xl mx-auto px-6 py-10 text-slate-400">Loading profile...</main>}>
      <ProfileHubContent />
    </Suspense>
  );
}
