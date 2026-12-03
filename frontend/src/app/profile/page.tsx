"use client";

import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { Award, FileDown, FileText, ShieldCheck, CheckCircle2, Clock } from "lucide-react";
import { CertificateModal, CertificateData } from "@/components/CertificateModal";
import { downloadCertificatePDF, downloadTranscriptPDF } from "@/lib/pdfGenerator";

export default function ProfileSettingsPage() {
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [country, setCountry] = useState("Global");
  const [role, setRole] = useState("");
  const [xp, setXp] = useState(0);

  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [statusMsg, setStatusMsg] = useState<{ type: "ok" | "err"; text: string } | null>(null);
  const [saving, setSaving] = useState(false);

  const [transcript, setTranscript] = useState<any>(null);
  const [selectedCert, setSelectedCert] = useState<CertificateData | null>(null);

  useEffect(() => {
    api.get("/auth/me").then((res) => {
      setFullName(res.data.full_name || "");
      setEmail(res.data.email || "");
      setCountry(res.data.country || "Global");
      setRole(res.data.role || "STUDENT");
      setXp(res.data.xp_points ?? 0);
    });
    api
      .get("/certificates/transcript")
      .then((res) => setTranscript(res.data))
      .catch(() => {});
  }, []);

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
      setStatusMsg({ type: "ok", text: "Profile updated successfully." });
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

  return (
    <main className="max-w-5xl mx-auto px-4 sm:px-6 py-10 space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-slate-100">Profile, Credentials &amp; Academic Transcript</h1>
        <p className="text-sm text-slate-400 mt-1">
          Manage your CyberRange Learning Center identity, download official PDF certificates, and export your verified transcript.
        </p>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
          <div className="text-xs text-slate-400">Account Role</div>
          <div className="text-sm font-bold text-emerald-400 mt-1">{role}</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
          <div className="text-xs text-slate-400">Total XP</div>
          <div className="text-sm font-bold text-amber-400 mt-1">{xp} XP</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
          <div className="text-xs text-slate-400">Certificates Earned</div>
          <div className="text-sm font-bold text-white mt-1">{certificates.length}</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4">
          <div className="text-xs text-slate-400">Labs &amp; Modules</div>
          <div className="text-sm font-bold text-slate-100 mt-1">{records.length}</div>
        </div>
      </div>

      <section className="rounded-2xl border border-amber-500/30 bg-slate-900/70 p-6">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
          <div className="flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-amber-400" />
            <h2 className="text-lg font-bold text-white">Earned Certificates ({certificates.length})</h2>
          </div>
          <span className="text-xs text-slate-400">Signed by Brian David Amai, Founder &amp; Director</span>
        </div>

        {certificates.length === 0 ? (
          <p className="text-sm text-slate-400">
            No certificates earned yet. Complete and pass any lab or course assessment to generate your official PDF credential.
          </p>
        ) : (
          <div className="grid sm:grid-cols-2 gap-4">
            {certificates.map((c) => {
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
                      <Award className="w-3.5 h-3.5 text-amber-400" /> View Credential
                    </button>
                    <button
                      onClick={() => downloadCertificatePDF(c, verifyUrl)}
                      className="py-1.5 px-3 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-xs font-bold flex items-center gap-1.5"
                    >
                      <FileDown className="w-3.5 h-3.5" /> PDF
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </section>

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
                  <th className="py-2.5 px-3">Status</th>
                  <th className="py-2.5 px-3">Score</th>
                  <th className="py-2.5 pl-3 text-right">Verification ID</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/70">
                {records.map((r) => (
                  <tr key={r.session_id} className="text-slate-200">
                    <td className="py-3 pr-4 font-semibold">{r.title}</td>
                    <td className="py-3 px-3 uppercase text-slate-400">{r.category}</td>
                    <td className="py-3 px-3">
                      {r.certificate_number ? (
                        <span className="inline-flex items-center gap-1 text-emerald-400 font-semibold">
                          <CheckCircle2 className="w-3.5 h-3.5" /> Passed
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 text-amber-400">
                          <Clock className="w-3.5 h-3.5" /> In Progress
                        </span>
                      )}
                    </td>
                    <td className="py-3 px-3 font-mono">
                      {r.score}/{r.max_points}
                    </td>
                    <td className="py-3 pl-3 text-right font-mono text-emerald-400">
                      {r.certificate_number || "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>

      <form onSubmit={handleSave} className="space-y-5 rounded-2xl border border-slate-800 bg-slate-900/60 p-6">
        <h2 className="text-lg font-bold text-white">Identity &amp; Security Settings</h2>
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
          <label className="block text-xs font-medium text-slate-400 mb-1.5">Email Address</label>
          <input
            type="email"
            value={email}
            disabled
            className="w-full rounded-lg border border-slate-800 bg-slate-950/60 px-3.5 py-2 text-sm text-slate-400 cursor-not-allowed"
          />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-medium text-slate-300 mb-1.5">Full Name (Appears on Certificates)</label>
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
              Current Password <span className="text-slate-500">(if changing)</span>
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
            className="bg-emerald-500 hover:bg-emerald-400 disabled:opacity-50 text-slate-950 font-semibold px-5 py-2 rounded-lg text-sm transition"
          >
            {saving ? "Saving..." : "Save Changes"}
          </button>
        </div>
      </form>

      {selectedCert && <CertificateModal cert={selectedCert} onClose={() => setSelectedCert(null)} />}
    </main>
  );
}
