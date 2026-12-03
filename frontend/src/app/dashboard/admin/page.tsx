// frontend/src/app/dashboard/admin/page.tsx
"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import Link from "next/link";
import { api } from "@/lib/api";
import { DOMAIN_REGISTRY, SECTION_REGISTRY, deriveSectionManifestStatus } from "@/lib/ccnaV2Manifest";
import { DOMAIN_REGISTRY, SECTION_REGISTRY, deriveSectionManifestStatus } from "@/lib/ccnaV2Manifest";

export default function AdminDashboard() {
  const router = useRouter();
  const [data, setData] = useState<any>(null);
  const [banner, setBanner] = useState<{ type: "ok" | "err"; text: string } | null>(null);
  const [terminatingId, setTerminatingId] = useState<string | null>(null);
  const [syncInput, setSyncInput] = useState("");
  const [syncing, setSyncing] = useState(false);
  const [selectedCourseInstructor, setSelectedCourseInstructor] = useState<Record<string, string>>({});
  const reviewInstructor = async (userId: string, decision: "approve" | "reject") => {
    try { await api.post(`/admin/instructors/${userId}/review?decision=${decision}`); setBanner({ type: "ok", text: `Instructor ${decision}d.` }); loadData(); } catch (e: any) { setBanner({ type: "err", text: e?.response?.data?.detail || "Failed." }); }
  };
  const assignCourseInstructor = async (slug: string) => {
    const id = selectedCourseInstructor[slug] || data?.approved_instructors?.[0]?.id;
    if (!id) return;
    try { await api.post("/admin/courses/assign-instructor", { course_slug: slug, instructor_id: id, is_default: false }); setBanner({ type: "ok", text: "Course instructor assigned." }); loadData(); } catch (e: any) { setBanner({ type: "err", text: e?.response?.data?.detail || "Failed." }); }
  };
  const removeCourseInstructor = async (slug: string, id: string) => {
    try { await api.delete(`/admin/courses/${slug}/instructors/${id}`); setBanner({ type: "ok", text: "Instructor removed." }); loadData(); } catch (e: any) { setBanner({ type: "err", text: e?.response?.data?.detail || "Failed." }); }
  };
  const assignLabInstructor = async (labId: string, id: string) => {
    try { await api.patch(`/admin/labs/${labId}/instructor`, { instructor_id: id || null }); setBanner({ type: "ok", text: "Lab instructor updated." }); loadData(); } catch (e: any) { setBanner({ type: "err", text: e?.response?.data?.detail || "Failed." }); }
  };
  const [selectedCourseInstructor, setSelectedCourseInstructor] = useState<Record<string, string>>({});

  const reviewInstructor = async (userId: string, decision: "approve" | "reject") => {
    setBanner(null);
    try {
      await api.post(`/admin/instructors/${userId}/review?decision=${decision}`);
      setBanner({ type: "ok", text: decision === "approve" ? "Instructor verified and activated." : "Instructor application rejected." });
      loadData();
    } catch (err: any) {
      setBanner({ type: "err", text: err?.response?.data?.detail || "Review failed." });
    }
  };

  const assignCourseInstructor = async (courseSlug: string) => {
    const instructorId = selectedCourseInstructor[courseSlug] || data?.approved_instructors?.[0]?.id;
    if (!instructorId) return;
    setBanner(null);
    try {
      await api.post("/admin/courses/assign-instructor", { course_slug: courseSlug, instructor_id: instructorId, is_default: false });
      setBanner({ type: "ok", text: `Instructor assigned to ${courseSlug.toUpperCase()}.` });
      loadData();
    } catch (err: any) {
      setBanner({ type: "err", text: err?.response?.data?.detail || "Assignment failed." });
    }
  };

  const removeCourseInstructor = async (courseSlug: string, instructorId: string) => {
    setBanner(null);
    try {
      await api.delete(`/admin/courses/${courseSlug}/instructors/${instructorId}`);
      setBanner({ type: "ok", text: `Removed instructor from ${courseSlug.toUpperCase()}.` });
      loadData();
    } catch (err: any) {
      setBanner({ type: "err", text: err?.response?.data?.detail || "Removal failed." });
    }
  };

  const assignLabInstructor = async (labId: string, instructorId: string) => {
    setBanner(null);
    try {
      await api.patch(`/admin/labs/${labId}/instructor`, { instructor_id: instructorId || null });
      setBanner({ type: "ok", text: "Lab track instructor assignment updated." });
      loadData();
    } catch (err: any) {
      setBanner({ type: "err", text: err?.response?.data?.detail || "Failed to update lab instructor." });
    }
  };

  const loadData = () =>
    api
      .get("/admin/overview")
      .then((res) => setData(res.data))
      .catch((err) => {
        if (err?.response?.status === 403) {
          router.push("/dashboard/student");
        }
      });

  useEffect(() => {
    loadData();
    const timer = setInterval(loadData, 15000);
    return () => clearInterval(timer);
  }, []);

  const handleSyncCredit = async (e: React.FormEvent) => {
    e.preventDefault();
    const val = parseFloat(syncInput);
    if (isNaN(val) || val < 0 || val > 100) return;
    setSyncing(true);
    setBanner(null);
    try {
      await api.post("/admin/credit/sync", { actual_used_usd: val });
      setSyncInput("");
      setBanner({ type: "ok", text: `Azure credit baseline calibrated to $${val.toFixed(2)} used.` });
      loadData();
    } catch (err: any) {
      setBanner({ type: "err", text: err?.response?.data?.detail || "Calibration failed." });
    } finally {
      setSyncing(false);
    }
  };

  const changeRole = async (userId: string, role: string) => {
    setBanner(null);
    try {
      await api.patch(`/admin/users/${userId}/role?role=${role}`);
      setBanner({ type: "ok", text: `Role updated to ${role.toUpperCase()}.` });
      loadData();
    } catch (err: any) {
      setBanner({
        type: "err",
        text: err?.response?.data?.detail || "Role update blocked.",
      });
    }
  };

  const forceTerminate = async (sessionId: string) => {
    setTerminatingId(sessionId);
    setBanner(null);
    try {
      await api.post(`/admin/sessions/${sessionId}/terminate`);
      setBanner({ type: "ok", text: `Lab session ${sessionId.slice(0, 8)} terminated and container purged.` });
      loadData();
    } catch (err: any) {
      setBanner({
        type: "err",
        text: err?.response?.data?.detail || "Failed to terminate lab session.",
      });
    } finally {
      setTerminatingId(null);
    }
  };

  if (!data) return <div className="p-10 text-slate-400">Loading Admin Control Plane...</div>;

  const credit = data.credit_summary || {};
  const tel = data.telemetry || {};
  const pendingInstructors = data.pending_instructors || [];
  const approvedInstructors = data.approved_instructors || [];
  const courses = data.courses || [];
  const labs = data.labs || [];
  const ccnaDomains = Object.values(DOMAIN_REGISTRY);
  const allSections = Object.values(SECTION_REGISTRY);
  const liveSectionCount = allSections.filter((s) => deriveSectionManifestStatus(s) === "LIVE").length;

  return (
    <div className="max-w-7xl mx-auto px-6 py-10 space-y-8">
      <div className="flex flex-wrap justify-between items-center gap-4">
        <div>
          <h1 className="text-3xl font-bold">Platform Admin &amp; Security Audit</h1>
          <p className="text-sm text-slate-400 mt-1">
            RBAC governance, ephemeral container lifecycle control, and Azure credit telemetry.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <button
            onClick={loadData}
            className="px-3.5 py-2 rounded-xl border border-slate-700 hover:bg-slate-800 text-xs font-semibold text-slate-200 transition"
          >
            Refresh Telemetry
          </button>
          <div className="px-4 py-2 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 font-bold text-sm">
            Active Lab Containers: {data.running_containers}
          </div>
        </div>
      </div>

      {banner && (
        <div
          className={`px-4 py-3 rounded-xl border text-sm ${
            banner.type === "ok"
              ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300"
              : "bg-rose-500/10 border-rose-500/30 text-rose-300"
          }`}
        >
          {banner.text}
        </div>
      )}

      {/* Azure Student Credit Ledger: Original vs Used vs Remaining */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 space-y-5">
        <div className="flex flex-wrap justify-between items-center gap-4">
          <div>
            <h2 className="text-lg font-bold">Azure for Students Credit Ledger</h2>
            <p className="text-xs text-slate-400">
              {credit.vm_sku} • {credit.region} (${credit.hourly_rate_usd}/hr) • Source:{" "}
              <span className="text-emerald-400 font-medium">{credit.source_label}</span>
            </p>
          </div>

          <form onSubmit={handleSyncCredit} className="flex items-center gap-2">
            <input
              type="number"
              step="0.01"
              min="0"
              max="100"
              placeholder="Portal Used ($)"
              value={syncInput}
              onChange={(e) => setSyncInput(e.target.value)}
              className="w-36 rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-100 focus:border-emerald-500 focus:outline-none"
            />
            <button
              type="submit"
              disabled={syncing}
              className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 border border-slate-700 text-xs font-semibold text-slate-200 transition"
            >
              {syncing ? "Syncing..." : "Calibrate Used"}
            </button>
          </form>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
            <div className="text-xs text-slate-400">Original Grant</div>
            <div className="text-2xl font-bold text-slate-100 mt-1">
              ${Number(credit.original_credit_usd || 100).toFixed(2)}
            </div>
            <div className="text-xs text-slate-500 mt-1">12-month Student Allocation</div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
            <div className="text-xs text-slate-400">Used Credit</div>
            <div className="text-2xl font-bold text-amber-400 mt-1">
              ${Number(credit.used_credit_usd || 0).toFixed(4)}
            </div>
            <div className="text-xs text-slate-500 mt-1">
              {credit.percent_used ?? 0}% consumed ({credit.total_lab_compute_minutes ?? 0} lab mins)
            </div>
          </div>

          <div className="rounded-xl border border-emerald-500/30 bg-emerald-500/5 p-4">
            <div className="text-xs text-emerald-300">Remaining Balance</div>
            <div className="text-2xl font-bold text-emerald-400 mt-1">
              ${Number(credit.remaining_credit_usd ?? 100).toFixed(4)}
            </div>
            <div className="text-xs text-slate-400 mt-1">
              ~{credit.estimated_remaining_hours ?? 2227} hrs compute left
            </div>
          </div>

          <div className="rounded-xl border border-slate-800 bg-slate-950/70 p-4">
            <div className="text-xs text-slate-400">Host RAM &amp; SSD</div>
            <div className="text-lg font-bold text-slate-100 mt-1">
              {tel.ram_used_mb} / {tel.ram_total_mb} MB
            </div>
            <div className="text-xs text-slate-500 mt-1">
              Disk: {tel.disk_used_gb} / {tel.disk_total_gb} GB
            </div>
          </div>
        </div>

        <div className="w-full h-2 rounded-full bg-slate-800 overflow-hidden">
          <div
            className="h-full bg-emerald-400 transition-all"
            style={{ width: `${Math.min(100, Math.max(1, 100 - Number(credit.percent_used || 0)))}%` }}
          />
        </div>
      </div>

      {/* Live Ephemeral Lab Sessions */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-lg font-bold">Active Lab Sessions &amp; Container Governance</h2>
          <span className="text-xs text-slate-400">Auto-refreshes every 15s</span>
        </div>

        {data.active_sessions.length === 0 ? (
          <div className="text-sm text-slate-400 py-4">
            No active student lab containers running (0 container compute overhead).
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-2">Student</th>
                  <th>Lab Track</th>
                  <th>Container ID</th>
                  <th>Score</th>
                  <th>Expires</th>
                  <th className="text-right">Control</th>
                </tr>
              </thead>
              <tbody>
                {data.active_sessions.map((s: any) => (
                  <tr key={s.id} className="border-b border-slate-800/50">
                    <td className="py-3">
                      <div className="font-medium text-slate-100">{s.user_name}</div>
                      <div className="text-xs text-slate-400">{s.user_email}</div>
                    </td>
                    <td className="text-slate-200">{s.lab_title}</td>
                    <td className="font-mono text-xs text-emerald-400">{s.container_id || "pending"}</td>
                    <td className="font-semibold text-amber-400">{s.score}/100</td>
                    <td className="text-xs text-slate-400">
                      {new Date(s.expires_at).toLocaleTimeString()}
                    </td>
                    <td className="text-right">
                      <button
                        onClick={() => forceTerminate(s.id)}
                        disabled={terminatingId === s.id}
                        className="px-3 py-1.5 rounded-lg bg-rose-500/15 border border-rose-500/40 text-rose-400 hover:bg-rose-500/25 disabled:opacity-50 text-xs font-semibold transition"
                      >
                        {terminatingId === s.id ? "Killing..." : "Terminate"}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* RBAC User Management */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
        <h2 className="text-lg font-bold mb-4">User RBAC Directory</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2">Name</th>
                <th>Email</th>
                <th>Role</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {data.users.map((u: any) => {
                const isSelf = u.id === data.current_admin_id;
                return (
                  <tr key={u.id} className="border-b border-slate-800/50">
                    <td className="py-3">{u.full_name}</td>
                    <td>{u.email}</td>
                    <td className="uppercase font-semibold text-emerald-400">{u.role}</td>
                    <td>
                      {isSelf ? (
                        <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-slate-800 border border-slate-700 text-xs text-slate-300 font-medium">
                          Locked (Current Admin)
                        </span>
                      ) : (
                        <select
                          value={u.role}
                          onChange={(e) => changeRole(u.id, e.target.value)}
                          className="bg-slate-950 border border-slate-700 rounded px-2 py-1 text-xs"
                        >
                          <option value="student">Student</option>
                          <option value="instructor">Instructor</option>
                          <option value="admin">Admin</option>
                        </select>
                      )}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Immutable Security Audit Logs */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
        <h2 className="text-lg font-bold mb-4">Immutable Security Audit Logs</h2>
        <div className="space-y-2 max-h-80 overflow-y-auto font-mono text-xs">
          {data.audit_logs.map((log: any) => (
            <div key={log.id} className="p-2.5 rounded bg-slate-950 border border-slate-800 flex justify-between">
              <span className="text-emerald-400">[{log.action}]</span>
              <span className="text-slate-300">{log.resource}</span>
              <span className="text-slate-500">
                {log.ip} • {new Date(log.at).toLocaleString()}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
