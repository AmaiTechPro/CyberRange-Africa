// frontend/src/app/dashboard/admin/page.tsx
"use client";

import { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import Link from "next/link";
import { api } from "@/lib/api";
import { DOMAIN_REGISTRY, SECTION_REGISTRY } from "@/lib/ccnaV2Manifest";

function AdminDashboardContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const activeTab = (searchParams?.get("tab") || "overview") as "overview" | "faculty" | "catalog" | "revenue" | "audit";
  const [data, setData] = useState<any>(null);
  const [revData, setRevData] = useState<any>(null);
  const [banner, setBanner] = useState<{ type: "ok" | "err"; text: string } | null>(null);
  const [terminatingId, setTerminatingId] = useState<string | null>(null);
  const [syncInput, setSyncInput] = useState("");
  const [syncing, setSyncing] = useState(false);

  const loadData = () =>
    api
      .get("/admin/overview")
      .then((res) => {
        setData(res.data);
        api.get("/admin/revenue").then((r) => setRevData(r.data)).catch(() => {});
      })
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

  const [newUserForm, setNewUserForm] = useState({
    full_name: "",
    email: "",
    password: "",
    role: "student",
    country: "Kenya",
    email_verified: false,
    send_verification_email: true,
  });
  const [creatingUser, setCreatingUser] = useState(false);
  const [userSearch, setUserSearch] = useState("");
  const [busyUserId, setBusyUserId] = useState<string | null>(null);

  const handleCreateUser = async (e: React.FormEvent) => {
    e.preventDefault();
    setCreatingUser(true);
    setBanner(null);
    try {
      const res = await api.post("/admin/users", newUserForm);
      setBanner({
        type: "ok",
        text: `Created account for ${res.data.email}${
          res.data.verification_email_sent ? " and emailed verification link." : "."
        }`,
      });
      setNewUserForm({
        full_name: "",
        email: "",
        password: "",
        role: "student",
        country: "Kenya",
        email_verified: false,
        send_verification_email: true,
      });
      loadData();
    } catch (err: any) {
      setBanner({ type: "err", text: err?.response?.data?.detail || "Failed to create user." });
    } finally {
      setCreatingUser(false);
    }
  };

  const toggleUserVerified = async (u: any) => {
    setBusyUserId(u.id);
    setBanner(null);
    try {
      await api.patch(`/admin/users/${u.id}`, { email_verified: !u.email_verified });
      setBanner({
        type: "ok",
        text: `${u.email} marked as ${!u.email_verified ? "VERIFIED" : "UNVERIFIED"}.`,
      });
      loadData();
    } catch (err: any) {
      setBanner({ type: "err", text: err?.response?.data?.detail || "Failed to update verification status." });
    } finally {
      setBusyUserId(null);
    }
  };

  const toggleUserActive = async (u: any) => {
    setBusyUserId(u.id);
    setBanner(null);
    try {
      await api.patch(`/admin/users/${u.id}`, { is_active: !u.is_active });
      setBanner({
        type: "ok",
        text: `${u.email} ${!u.is_active ? "activated" : "suspended"}.`,
      });
      loadData();
    } catch (err: any) {
      setBanner({ type: "err", text: err?.response?.data?.detail || "Failed to update account status." });
    } finally {
      setBusyUserId(null);
    }
  };

  const reissueUserVerification = async (u: any) => {
    setBusyUserId(u.id);
    setBanner(null);
    try {
      const res = await api.post(`/admin/users/${u.id}/send-verification`);
      setBanner({ type: "ok", text: res.data?.message || `Verification link sent to ${u.email}.` });
    } catch (err: any) {
      setBanner({ type: "err", text: err?.response?.data?.detail || "Failed to send verification email." });
    } finally {
      setBusyUserId(null);
    }
  };

  const sendUserPasswordReset = async (u: any) => {
    setBusyUserId(u.id);
    setBanner(null);
    try {
      const res = await api.post(`/admin/users/${u.id}/send-password-reset`);
      setBanner({ type: "ok", text: res.data?.message || `Password reset link sent to ${u.email}.` });
    } catch (err: any) {
      setBanner({ type: "err", text: err?.response?.data?.detail || "Failed to send password reset email." });
    } finally {
      setBusyUserId(null);
    }
  };

  const deleteUserAccount = async (u: any) => {
    if (!window.confirm(`Permanently delete user ${u.email} and their certificates/audit records?`)) return;
    setBusyUserId(u.id);
    setBanner(null);
    try {
      await api.delete(`/admin/users/${u.id}`);
      setBanner({ type: "ok", text: `Deleted user ${u.email}.` });
      loadData();
    } catch (err: any) {
      setBanner({ type: "err", text: err?.response?.data?.detail || "Failed to delete user." });
    } finally {
      setBusyUserId(null);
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

  const [manualTx, setManualTx] = useState({
    user_email: "",
    product_code: "cert_unlock",
    currency: "KES",
    amount_major: "450",
    reference: "",
    certificate_id: "",
    track_slug: "",
    status: "success",
  });
  const [entitlementEdit, setEntitlementEdit] = useState<Record<string, { plan_tier: string; extend_days: number; bonus_compute_minutes: number }>>({});

  const createManualTx = async (e: React.FormEvent) => {
    e.preventDefault();
    setBanner(null);
    try {
      await api.post("/admin/transactions", {
        ...manualTx,
        amount_major: parseFloat(manualTx.amount_major) || 0,
        certificate_id: manualTx.certificate_id.trim() || null,
        track_slug: manualTx.track_slug.trim() || null,
      });
      setManualTx({ ...manualTx, user_email: "", reference: "", certificate_id: "" });
      setBanner({ type: "ok", text: "Manual payment recorded and learner entitlement activated." });
      loadData();
    } catch (err: any) {
      setBanner({ type: "err", text: err?.response?.data?.detail || "Failed to record transaction." });
    }
  };

  const updateTxStatus = async (txId: string, status: string) => {
    setBanner(null);
    try {
      await api.patch(`/admin/transactions/${txId}`, { status });
      setBanner({ type: "ok", text: `Transaction marked ${status.toUpperCase()} and entitlement synced.` });
      loadData();
    } catch (err: any) {
      setBanner({ type: "err", text: err?.response?.data?.detail || "Transaction update failed." });
    }
  };

  const deleteTx = async (txId: string) => {
    setBanner(null);
    try {
      await api.delete(`/admin/transactions/${txId}`);
      setBanner({ type: "ok", text: "Transaction record deleted." });
      loadData();
    } catch (err: any) {
      setBanner({ type: "err", text: err?.response?.data?.detail || "Failed to delete transaction." });
    }
  };

  const toggleCertUnlock = async (certId: string, nextUnlocked: boolean) => {
    setBanner(null);
    try {
      await api.patch(`/admin/certificates/${certId}/unlock`, { is_unlocked: nextUnlocked });
      setBanner({
        type: "ok",
        text: nextUnlocked ? "Certificate unlocked for PDF & public verification." : "Certificate locked.",
      });
      loadData();
    } catch (err: any) {
      setBanner({ type: "err", text: err?.response?.data?.detail || "Certificate override failed." });
    }
  };

  const saveStudentEntitlement = async (stu: any) => {
    setBanner(null);
    const edit = entitlementEdit[stu.id] || {
      plan_tier: stu.raw_plan_tier || "explorer",
      extend_days: 0,
      bonus_compute_minutes: stu.bonus_compute_minutes || 0,
    };
    try {
      await api.patch(`/admin/users/${stu.id}/entitlement`, edit);
      setBanner({ type: "ok", text: `Updated ${stu.full_name} to ${edit.plan_tier.toUpperCase()}.` });
      loadData();
    } catch (err: any) {
      setBanner({ type: "err", text: err?.response?.data?.detail || "Failed to update entitlement." });
    }
  };

  const [pendingTrackChoices, setPendingTrackChoices] = useState<Record<string, string[]>>({});
  const [facultyTrackChoices, setFacultyTrackChoices] = useState<Record<string, string[]>>({});
  const [selectedCourseInstructor, setSelectedCourseInstructor] = useState<Record<string, string>>({});
  const [newTrack, setNewTrack] = useState({ title: "", slug: "", code: "", description: "" });
  const [newCourse, setNewCourse] = useState({
    track_slug: "networking",
    title: "",
    slug: "",
    code: "",
    description: "",
    route_path: "/academy/ccna-v2",
  });

  const togglePendingTrack = (userId: string, initial: string[], slug: string) => {
    const curr = pendingTrackChoices[userId] ?? initial;
    const next = curr.includes(slug) ? curr.filter((s) => s !== slug) : [...curr, slug];
    setPendingTrackChoices({ ...pendingTrackChoices, [userId]: next });
  };

  const toggleFacultyTrack = (userId: string, initial: string[], slug: string) => {
    const curr = facultyTrackChoices[userId] ?? initial;
    const next = curr.includes(slug) ? curr.filter((s) => s !== slug) : [...curr, slug];
    setFacultyTrackChoices({ ...facultyTrackChoices, [userId]: next });
  };

  const reviewInstructor = async (userId: string, decision: "approve" | "reject", defaultTracks: string[] = []) => {
    setBanner(null);
    try {
      const approved_tracks = pendingTrackChoices[userId] ?? defaultTracks;
      await api.post(`/admin/instructors/${userId}/review`, { decision, approved_tracks });
      setBanner({
        type: "ok",
        text: decision === "approve"
          ? "Instructor approved & allocated to selected Academic Tracks."
          : "Instructor privileges de-approved / rejected.",
      });
      loadData();
    } catch (e: any) {
      setBanner({ type: "err", text: e?.response?.data?.detail || "Instructor review failed." });
    }
  };

  const saveFacultyTracks = async (userId: string, initial: string[]) => {
    setBanner(null);
    const track_slugs = facultyTrackChoices[userId] ?? initial;
    try {
      await api.put(`/admin/instructors/${userId}/tracks`, { track_slugs });
      setBanner({ type: "ok", text: "Instructor tracks reallocated." });
      loadData();
    } catch (e: any) {
      setBanner({ type: "err", text: e?.response?.data?.detail || "Track reallocation failed." });
    }
  };

  const handleCreateTrack = async (e: React.FormEvent) => {
    e.preventDefault();
    setBanner(null);
    try {
      await api.post("/admin/tracks", {
        ...newTrack,
        slug: newTrack.slug || newTrack.title.toLowerCase().replace(/[^a-z0-9]+/g, "-"),
      });
      setNewTrack({ title: "", slug: "", code: "", description: "" });
      setBanner({ type: "ok", text: "Academic Track created." });
      loadData();
    } catch (err: any) {
      setBanner({ type: "err", text: err?.response?.data?.detail || "Failed to create track." });
    }
  };

  const handleCreateCourse = async (e: React.FormEvent) => {
    e.preventDefault();
    setBanner(null);
    try {
      await api.post("/admin/courses", {
        ...newCourse,
        slug: newCourse.slug || newCourse.title.toLowerCase().replace(/[^a-z0-9]+/g, "-"),
      });
      setNewCourse({
        track_slug: newCourse.track_slug,
        title: "",
        slug: "",
        code: "",
        description: "",
        route_path: "/academy/ccna-v2",
      });
      setBanner({ type: "ok", text: "Course created under selected Track." });
      loadData();
    } catch (err: any) {
      setBanner({ type: "err", text: err?.response?.data?.detail || "Failed to create course." });
    }
  };

  const assignCourseFaculty = async (courseSlug: string) => {
    const instructor_id = selectedCourseInstructor[courseSlug];
    if (!instructor_id) return;
    setBanner(null);
    try {
      await api.post("/admin/courses/assign-instructor", {
        course_slug: courseSlug,
        instructor_id,
        is_default: false,
      });
      setBanner({ type: "ok", text: `Faculty assigned to ${courseSlug}.` });
      loadData();
    } catch (err: any) {
      setBanner({ type: "err", text: err?.response?.data?.detail || "Course assignment failed." });
    }
  };

  const removeCourseFaculty = async (courseSlug: string, instructorId: string) => {
    setBanner(null);
    try {
      await api.delete(`/admin/courses/${courseSlug}/instructors/${instructorId}`);
      setBanner({ type: "ok", text: "Course faculty assignment removed." });
      loadData();
    } catch (err: any) {
      setBanner({ type: "err", text: err?.response?.data?.detail || "Removal failed." });
    }
  };

  if (!data) return <div className="p-10 text-slate-400">Loading Admin Control Plane...</div>;

  const credit = data.credit_summary || {};
  const tel = data.telemetry || {};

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

      {activeTab === "overview" && (
      <>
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

      </>
      )}

      {activeTab === "faculty" && (
      <>
      <div className="bg-slate-900 border border-amber-500/30 rounded-2xl p-6 space-y-5">
        <div className="flex flex-wrap justify-between items-center gap-3">
          <div>
            <h2 className="text-lg font-bold text-white">Instructor Verification, Track Allocation &amp; Governance</h2>
            <p className="text-xs text-slate-400">
              Approve applicants, toggle/reallocate their Academic Tracks, or de-approve instructor access at any time.
            </p>
          </div>
          <span className="px-3 py-1 rounded-full bg-amber-500/15 border border-amber-500/30 text-amber-300 text-xs font-bold">
            Pending: {(data.pending_instructors || []).length} · Approved Faculty: {(data.approved_instructors || []).length}
          </span>
        </div>

        {(data.pending_instructors || []).length === 0 ? (
          <div className="text-sm text-slate-400 bg-slate-950/60 border border-slate-800 rounded-xl p-4">
            No pending instructor applications.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-2">Applicant</th>
                  <th>Qualifications</th>
                  <th>Requested &amp; Approved Tracks (Toggle)</th>
                  <th className="text-right">Decision</th>
                </tr>
              </thead>
              <tbody>
                {(data.pending_instructors || []).map((app: any) => {
                  const activeChoices = pendingTrackChoices[app.id] ?? (app.requested_tracks || []);
                  return (
                    <tr key={app.id} className="border-b border-slate-800/50">
                      <td className="py-3">
                        <div className="font-semibold text-white">{app.full_name}</div>
                        <div className="text-xs text-slate-400">{app.email} · {app.country}</div>
                      </td>
                      <td className="text-xs text-slate-300 max-w-xs">{app.bio}</td>
                      <td className="py-2">
                        <div className="flex flex-wrap gap-1.5">
                          {(data.tracks || []).map((tr: any) => {
                            const checked = activeChoices.includes(tr.slug);
                            return (
                              <button
                                key={tr.slug}
                                type="button"
                                onClick={() => togglePendingTrack(app.id, app.requested_tracks || [], tr.slug)}
                                className={`px-2 py-1 rounded-lg text-[11px] font-bold border ${
                                  checked
                                    ? "bg-emerald-500/20 border-emerald-500/50 text-emerald-300"
                                    : "bg-slate-950 border-slate-800 text-slate-400"
                                }`}
                              >
                                {checked ? "✓ " : ""}{tr.title}
                              </button>
                            );
                          })}
                        </div>
                      </td>
                      <td className="text-right space-x-2 whitespace-nowrap">
                        <button
                          onClick={() => reviewInstructor(app.id, "approve", app.requested_tracks || [])}
                          className="px-3 py-1 rounded-lg bg-emerald-500/20 border border-emerald-500/40 text-emerald-300 text-xs font-bold"
                        >
                          Approve
                        </button>
                        <button
                          onClick={() => reviewInstructor(app.id, "reject")}
                          className="px-3 py-1 rounded-lg bg-rose-500/15 border border-rose-500/40 text-rose-300 text-xs"
                        >
                          Reject
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

        {/* Approved Faculty Track Reallocation & De-approval */}
        <div className="space-y-2 pt-3 border-t border-slate-800">
          <h3 className="text-sm font-bold text-slate-200">Approved Faculty Track Allocation &amp; Status</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-2">Faculty Member</th>
                  <th>Allocated Academic Tracks (Click to Reallocate)</th>
                  <th className="text-right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {(data.approved_instructors || []).map((inst: any) => {
                  const isAdminUser = inst.role === "admin";
                  const currentSlugs = facultyTrackChoices[inst.id] ?? (inst.allocated_tracks || []);
                  return (
                    <tr key={inst.id} className="border-b border-slate-800/50">
                      <td className="py-2.5">
                        <div className="font-bold text-white">{inst.full_name}</div>
                        <div className="text-slate-400">{inst.email} · {inst.role.toUpperCase()}</div>
                      </td>
                      <td className="py-2">
                        {isAdminUser ? (
                          <span className="text-emerald-400 font-semibold">All Academic Tracks (Academic Director)</span>
                        ) : (
                          <div className="flex flex-wrap gap-1.5">
                            {(data.tracks || []).map((tr: any) => {
                              const active = currentSlugs.includes(tr.slug);
                              return (
                                <button
                                  key={tr.slug}
                                  type="button"
                                  onClick={() => toggleFacultyTrack(inst.id, inst.allocated_tracks || [], tr.slug)}
                                  className={`px-2 py-0.5 rounded-md border font-semibold ${
                                    active
                                      ? "bg-cyan-500/20 border-cyan-500/50 text-cyan-200"
                                      : "bg-slate-950 border-slate-800 text-slate-500"
                                  }`}
                                >
                                  {active ? "✓ " : "+ "}{tr.title}
                                </button>
                              );
                            })}
                          </div>
                        )}
                      </td>
                      <td className="text-right space-x-2 whitespace-nowrap">
                        {!isAdminUser && (
                          <>
                            <button
                              onClick={() => saveFacultyTracks(inst.id, inst.allocated_tracks || [])}
                              className="px-2.5 py-1 rounded bg-cyan-500/20 border border-cyan-500/40 text-cyan-300 font-bold"
                            >
                              Save Tracks
                            </button>
                            <button
                              onClick={() => reviewInstructor(inst.id, "reject")}
                              className="px-2.5 py-1 rounded bg-rose-500/15 border border-rose-500/40 text-rose-300"
                            >
                              De-approve
                            </button>
                          </>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      </>
      )}

      {activeTab === "catalog" && (
      <>
      <div className="bg-slate-900 border border-emerald-500/30 rounded-2xl p-6 space-y-5">
        <div>
          <h2 className="text-lg font-bold text-white">Academic Track &amp; Course Catalog Builder</h2>
          <p className="text-xs text-slate-400">
            Create new Academic Tracks (e.g., Networking, Cybersecurity, Cloud) and add new Courses directly under any Track.
          </p>
        </div>
        <div className="grid md:grid-cols-2 gap-6">
          <form onSubmit={handleCreateTrack} className="rounded-xl border border-slate-800 bg-slate-950/70 p-4 space-y-3">
            <div className="text-xs font-bold uppercase tracking-wider text-emerald-400">1. Add New Academic Track</div>
            <div className="grid grid-cols-2 gap-2">
              <input
                required
                placeholder="Track Name (e.g., Cloud Security)"
                value={newTrack.title}
                onChange={(e) => setNewTrack({ ...newTrack, title: e.target.value })}
                className="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white"
              />
              <input
                required
                placeholder="Code (e.g., CLD-SEC)"
                value={newTrack.code}
                onChange={(e) => setNewTrack({ ...newTrack, code: e.target.value })}
                className="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white"
              />
            </div>
            <input
              placeholder="Description"
              value={newTrack.description}
              onChange={(e) => setNewTrack({ ...newTrack, description: e.target.value })}
              className="w-full px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white"
            />
            <button type="submit" className="px-4 py-1.5 rounded-lg bg-emerald-500 text-slate-950 font-bold text-xs">
              Create Track
            </button>
          </form>

          <form onSubmit={handleCreateCourse} className="rounded-xl border border-slate-800 bg-slate-950/70 p-4 space-y-3">
            <div className="text-xs font-bold uppercase tracking-wider text-cyan-400">2. Add New Course Under a Track</div>
            <div className="grid grid-cols-2 gap-2">
              <select
                value={newCourse.track_slug}
                onChange={(e) => setNewCourse({ ...newCourse, track_slug: e.target.value })}
                className="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white"
              >
                {(data.tracks || []).map((tr: any) => (
                  <option key={tr.slug} value={tr.slug}>Track: {tr.title}</option>
                ))}
              </select>
              <input
                required
                placeholder="Course Code (e.g., CCNP-ENCOR)"
                value={newCourse.code}
                onChange={(e) => setNewCourse({ ...newCourse, code: e.target.value })}
                className="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white"
              />
            </div>
            <input
              required
              placeholder="Course Title (e.g., CCNP Enterprise Core)"
              value={newCourse.title}
              onChange={(e) => setNewCourse({ ...newCourse, title: e.target.value })}
              className="w-full px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white"
            />
            <input
              placeholder="Course Description"
              value={newCourse.description}
              onChange={(e) => setNewCourse({ ...newCourse, description: e.target.value })}
              className="w-full px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-xs text-white"
            />
            <button type="submit" className="px-4 py-1.5 rounded-lg bg-cyan-500 text-slate-950 font-bold text-xs">
              Add Course to Track
            </button>
          </form>
        </div>

        {/* Active Courses & Faculty Assignment */}
        <div className="space-y-2 pt-3 border-t border-slate-800">
          <h3 className="text-sm font-bold text-slate-200">Active Courses &amp; Assigned Instructors</h3>
          <div className="grid md:grid-cols-2 gap-4">
            {(data.courses || []).map((course: any) => (
              <div key={course.slug} className="rounded-xl border border-slate-800 bg-slate-950/70 p-4 space-y-2.5">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-bold text-white">{course.title}</span>
                  <span className="px-2 py-0.5 rounded bg-emerald-500/15 text-emerald-300 font-mono text-[11px]">
                    Track: {course.track_slug}
                  </span>
                </div>
                  <div className="flex flex-wrap gap-1.5">
                    {(course.assigned_instructors || []).map((ai: any) => {
                      const tid = ai.instructor_id || ai.id;
                      return (
                        <span key={`${course.slug}-${tid}`} className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-md bg-slate-900 border border-slate-700 text-[11px] text-slate-200">
                          {ai.full_name}
                          {ai.assignment_id === "default" ? <span className="text-[10px] text-slate-400">(Default)</span> : (
                            <button type="button" onClick={() => removeCourseFaculty(course.slug, tid)} className="text-rose-400 hover:text-rose-300 font-bold" title="Remove instructor">×</button>
                          )}
                        </span>
                      );
                    })}
                  </div>
                <div className="flex gap-2">
                  <select
                    value={selectedCourseInstructor[course.slug] || ""}
                    onChange={(e) =>
                      setSelectedCourseInstructor({ ...selectedCourseInstructor, [course.slug]: e.target.value })
                    }
                    className="flex-1 px-2.5 py-1 rounded bg-slate-900 border border-slate-700 text-xs text-slate-200"
                  >
                    <option value="">Select Approved Faculty...</option>
                    {(data.approved_instructors || []).map((inst: any) => (
                      <option key={inst.id} value={inst.id}>
                        {inst.full_name} ({inst.role})
                      </option>
                    ))}
                  </select>
                  <button
                    type="button"
                    onClick={() => assignCourseFaculty(course.slug)}
                    className="px-3 py-1 rounded bg-emerald-500/20 border border-emerald-500/40 text-emerald-300 text-xs font-bold"
                  >
                    Assign
                  </button>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      </>
      )}

            {activeTab === "revenue" && (
      <>
      {/* Monthly Azure Break-Even & Revenue KPIs */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
          <div className="text-xs text-slate-400">This Month Gross Revenue</div>
          <div className="text-2xl font-bold text-emerald-400 mt-1">
            KES {(revData?.metrics?.monthly_gross_kes ?? 0).toLocaleString()}
          </div>
          <div className="text-xs text-slate-400 mt-1">
            ~${(revData?.metrics?.monthly_gross_usd ?? 0).toFixed(2)} USD
          </div>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
          <div className="text-xs text-slate-400">Azure Production Break-Even</div>
          <div className="text-2xl font-bold text-amber-400 mt-1">
            {revData?.metrics?.break_even_pct ?? 0}%
          </div>
          <div className="w-full h-2 bg-slate-800 rounded-full overflow-hidden mt-2">
            <div
              className="h-full bg-emerald-500 transition-all"
              style={{ width: `${revData?.metrics?.break_even_pct ?? 0}%` }}
            />
          </div>
          <div className="text-[11px] text-slate-400 mt-1">
            Target: KES 21,320 ($164/mo)
          </div>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
          <div className="text-xs text-slate-400">All-Time Gross Collected</div>
          <div className="text-2xl font-bold text-white mt-1">
            KES {(revData?.metrics?.all_time_gross_kes ?? 0).toLocaleString()}
          </div>
          <div className="text-xs text-slate-400 mt-1">
            ~${(revData?.metrics?.all_time_gross_usd ?? 0).toFixed(2)} USD
          </div>
        </div>
        <div className="bg-slate-900 border border-slate-800 rounded-xl p-5">
          <div className="text-xs text-slate-400">Instructor Revenue Share</div>
          <div className="text-2xl font-bold text-cyan-400 mt-1">
            {revData?.metrics?.instructor_share_rate_pct ?? 25}%
          </div>
          <div className="text-xs text-slate-400 mt-1">
            Credited to assigned track/lab faculty
          </div>
        </div>
      </div>

      {/* Instructor Payout Attribution Ledger */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
        <h2 className="text-lg font-bold mb-1">Instructor Revenue Share &amp; Payout Ledger</h2>
        <p className="text-xs text-slate-400 mb-4">
          25% revenue attribution for certificates and track passes earned under approved Lead Instructors.
        </p>
        {(revData?.instructor_payouts || []).length === 0 ? (
          <div className="text-xs text-slate-500">No instructor-attributed transactions recorded yet.</div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-xs uppercase text-slate-400 border-b border-slate-800">
                <tr>
                  <th className="py-2">Instructor</th>
                  <th>Paid Conversions</th>
                  <th>Gross Attributed (KES)</th>
                  <th>25% Payout Due (KES / USD)</th>
                </tr>
              </thead>
              <tbody>
                {(revData?.instructor_payouts || []).map((ip: any) => (
                  <tr key={ip.instructor_id} className="border-b border-slate-800/50">
                    <td className="py-2.5">
                      <div className="font-semibold text-white">{ip.instructor_name}</div>
                      <div className="text-xs text-slate-400">{ip.instructor_email}</div>
                    </td>
                    <td>{ip.transactions_count}</td>
                    <td>KES {Number(ip.gross_kes).toLocaleString()}</td>
                    <td className="font-bold text-emerald-400">
                      KES {Number(ip.payout_share_kes).toLocaleString()} (${ip.payout_share_usd})
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Record Manual / Offline Payment (Create) */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
        <h2 className="text-lg font-bold mb-1">Record Manual / Offline Payment &amp; Auto-Fulfill</h2>
        <p className="text-xs text-slate-400 mb-4">
          Use when a student pays via direct M-Pesa Till/Paybill, institutional invoice, or if a webhook needs manual entry.
        </p>
        <form onSubmit={createManualTx} className="grid grid-cols-1 md:grid-cols-6 gap-3 text-xs">
          <input
            type="email"
            required
            placeholder="Student email"
            value={manualTx.user_email}
            onChange={(e) => setManualTx({ ...manualTx, user_email: e.target.value })}
            className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
          />
          <select
            value={manualTx.product_code}
            onChange={(e) => setManualTx({ ...manualTx, product_code: e.target.value })}
            className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
          >
            <option value="cert_unlock">Single Certificate Unlock</option>
            <option value="track_pass">Academic Track Pass (60d)</option>
            <option value="pro_monthly">CyberRange Pro (Monthly)</option>
            <option value="pro_quarterly">CyberRange Pro (3-Month)</option>
            <option value="cohort_seat">Cohort Seat</option>
          </select>
          <select
            value={manualTx.currency}
            onChange={(e) => setManualTx({ ...manualTx, currency: e.target.value })}
            className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
          >
            <option value="KES">KES</option>
            <option value="USD">USD</option>
          </select>
          <input
            type="number"
            step="0.01"
            required
            placeholder="Amount (e.g. 450)"
            value={manualTx.amount_major}
            onChange={(e) => setManualTx({ ...manualTx, amount_major: e.target.value })}
            className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
          />
          <input
            type="text"
            placeholder="M-Pesa / Receipt Ref (optional)"
            value={manualTx.reference}
            onChange={(e) => setManualTx({ ...manualTx, reference: e.target.value })}
            className="bg-slate-950 border border-slate-700 rounded-lg px-3 py-2 text-white"
          />
          <button
            type="submit"
            className="px-4 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold"
          >
            + Record &amp; Unlock
          </button>
        </form>
      </div>

      {/* Payment Transactions Ledger (Read / Reconcile / Refund / Delete) */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
        <h2 className="text-lg font-bold mb-4">Paystack &amp; Manual Payment Transactions (Full CRUD)</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="uppercase text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2">Reference</th>
                <th>Learner</th>
                <th>Product</th>
                <th>Amount</th>
                <th>Instructor</th>
                <th>Status</th>
                <th>Reconcile / CRUD Actions</th>
              </tr>
            </thead>
            <tbody>
              {(revData?.transactions || []).map((tx: any) => (
                <tr key={tx.id} className="border-b border-slate-800/50">
                  <td className="py-2.5 font-mono text-slate-300">{tx.reference}</td>
                  <td>
                    <div className="font-semibold text-white">{tx.user_name}</div>
                    <div className="text-slate-400">{tx.user_email}</div>
                  </td>
                  <td>{tx.product_name}</td>
                  <td className="font-bold text-white">
                    {tx.currency} {Number(tx.amount_major).toLocaleString()}
                  </td>
                  <td className="text-slate-300">{tx.instructor_name}</td>
                  <td>
                    <span
                      className={`px-2 py-0.5 rounded font-bold uppercase ${
                        tx.status === "success"
                          ? "bg-emerald-500/15 text-emerald-400"
                          : tx.status === "pending"
                          ? "bg-amber-500/15 text-amber-400"
                          : "bg-rose-500/15 text-rose-400"
                      }`}
                    >
                      {tx.status}
                    </span>
                  </td>
                  <td className="flex flex-wrap items-center gap-1.5 py-2">
                    {tx.status !== "success" && (
                      <button
                        onClick={() => updateTxStatus(tx.id, "success")}
                        className="px-2 py-1 rounded bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold"
                      >
                        Confirm &amp; Fulfill
                      </button>
                    )}
                    {tx.status === "success" && (
                      <button
                        onClick={() => updateTxStatus(tx.id, "refunded")}
                        className="px-2 py-1 rounded bg-amber-500/20 border border-amber-500/40 text-amber-300 hover:bg-amber-500/30 font-semibold"
                      >
                        Refund &amp; Revoke
                      </button>
                    )}
                    <button
                      onClick={() => deleteTx(tx.id)}
                      className="px-2 py-1 rounded bg-rose-500/20 border border-rose-500/40 text-rose-300 hover:bg-rose-500/30 font-semibold"
                    >
                      Delete
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Certificate Lock / Unlock Override Registry */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
        <h2 className="text-lg font-bold mb-1">Certificate Lock / Unlock Override Registry</h2>
        <p className="text-xs text-slate-400 mb-4">
          Directly unlock or lock any issued certificate if a student payment succeeded or requires manual support intervention.
        </p>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="uppercase text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2">Cert ID</th>
                <th>Learner</th>
                <th>Credential Title</th>
                <th>Score</th>
                <th>PDF / Verify Status</th>
                <th>Override Action</th>
              </tr>
            </thead>
            <tbody>
              {(revData?.certificates || []).map((c: any) => (
                <tr key={c.id} className="border-b border-slate-800/50">
                  <td className="py-2.5 font-mono text-emerald-300">{c.certificate_number}</td>
                  <td>
                    <div className="font-semibold text-white">{c.recipient_name}</div>
                    <div className="text-slate-400">{c.user_email}</div>
                  </td>
                  <td className="text-white">{c.credential_title}</td>
                  <td>
                    {c.score}/{c.max_points}
                  </td>
                  <td>
                    <span
                      className={`px-2 py-0.5 rounded font-bold uppercase ${
                        c.is_unlocked
                          ? "bg-emerald-500/15 text-emerald-400"
                          : "bg-amber-500/15 text-amber-300"
                      }`}
                    >
                      {c.is_unlocked ? "Unlocked (Verified)" : "Locked Preview"}
                    </span>
                  </td>
                  <td>
                    <button
                      onClick={() => toggleCertUnlock(c.id, !c.is_unlocked)}
                      className={`px-2.5 py-1 rounded font-bold ${
                        c.is_unlocked
                          ? "bg-slate-800 hover:bg-slate-700 text-amber-300"
                          : "bg-emerald-500 hover:bg-emerald-400 text-slate-950"
                      }`}
                    >
                      {c.is_unlocked ? "Lock Certificate" : "Force Unlock PDF"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Direct Student Plan & Compute Quota CRUD */}
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6">
        <h2 className="text-lg font-bold mb-1">Student Subscription Tier &amp; Compute Quota CRUD</h2>
        <p className="text-xs text-slate-400 mb-4">
          Manually upgrade/downgrade student tiers, add days, or grant bonus lab compute minutes.
        </p>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="uppercase text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2">Learner</th>
                <th>Plan Tier</th>
                <th>Add Days</th>
                <th>Bonus Mins</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {(revData?.student_entitlements || []).map((stu: any) => {
                const draft = entitlementEdit[stu.id] || {
                  plan_tier: stu.raw_plan_tier || "explorer",
                  extend_days: 0,
                  bonus_compute_minutes: stu.bonus_compute_minutes || 0,
                };
                return (
                  <tr key={stu.id} className="border-b border-slate-800/50">
                    <td className="py-2.5">
                      <div className="font-semibold text-white">{stu.full_name}</div>
                      <div className="text-slate-400">{stu.email}</div>
                    </td>
                    <td>
                      <select
                        value={draft.plan_tier}
                        onChange={(e) =>
                          setEntitlementEdit({
                            ...entitlementEdit,
                            [stu.id]: { ...draft, plan_tier: e.target.value },
                          })
                        }
                        className="bg-slate-950 border border-slate-700 rounded px-2 py-1 text-white"
                      >
                        <option value="explorer">Explorer (Free)</option>
                        <option value="track_pass">Track Pass</option>
                        <option value="pro_monthly">Pro Monthly</option>
                        <option value="pro_quarterly">Pro Quarterly</option>
                        <option value="cohort_seat">Cohort Seat</option>
                      </select>
                    </td>
                    <td>
                      <input
                        type="number"
                        min={0}
                        value={draft.extend_days}
                        onChange={(e) =>
                          setEntitlementEdit({
                            ...entitlementEdit,
                            [stu.id]: { ...draft, extend_days: parseInt(e.target.value || "0", 10) },
                          })
                        }
                        className="w-20 bg-slate-950 border border-slate-700 rounded px-2 py-1 text-white"
                      />
                    </td>
                    <td>
                      <input
                        type="number"
                        min={0}
                        step={30}
                        value={draft.bonus_compute_minutes}
                        onChange={(e) =>
                          setEntitlementEdit({
                            ...entitlementEdit,
                            [stu.id]: {
                              ...draft,
                              bonus_compute_minutes: parseInt(e.target.value || "0", 10),
                            },
                          })
                        }
                        className="w-24 bg-slate-950 border border-slate-700 rounded px-2 py-1 text-white"
                      />
                    </td>
                    <td>
                      <button
                        onClick={() => saveStudentEntitlement(stu)}
                        className="px-3 py-1 rounded bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold"
                      >
                        Save Entitlement
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
      </>
      )}

      {(activeTab === "overview" || activeTab === "audit") && (
      <>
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

        <form onSubmit={handleCreateUser} className="grid sm:grid-cols-6 gap-2.5 mb-4 p-3.5 rounded-xl bg-slate-950/80 border border-slate-800 text-xs">
          <input
            required
            placeholder="Full Name"
            value={newUserForm.full_name}
            onChange={(e) => setNewUserForm({ ...newUserForm, full_name: e.target.value })}
            className="px-3 py-2 rounded-lg bg-slate-900 border border-slate-700"
          />
          <input
            type="email"
            required
            placeholder="Email Address"
            value={newUserForm.email}
            onChange={(e) => setNewUserForm({ ...newUserForm, email: e.target.value })}
            className="px-3 py-2 rounded-lg bg-slate-900 border border-slate-700"
          />
          <input
            type="password"
            required
            minLength={8}
            placeholder="Temp Password (8+)"
            value={newUserForm.password}
            onChange={(e) => setNewUserForm({ ...newUserForm, password: e.target.value })}
            className="px-3 py-2 rounded-lg bg-slate-900 border border-slate-700"
          />
          <select
            value={newUserForm.role}
            onChange={(e) => setNewUserForm({ ...newUserForm, role: e.target.value })}
            className="px-3 py-2 rounded-lg bg-slate-900 border border-slate-700"
          >
            <option value="student">Student</option>
            <option value="instructor">Instructor</option>
            <option value="admin">Admin</option>
          </select>
          <label className="flex items-center gap-2 px-2 text-slate-300 cursor-pointer">
            <input
              type="checkbox"
              checked={newUserForm.email_verified}
              onChange={(e) => setNewUserForm({ ...newUserForm, email_verified: e.target.checked })}
              className="accent-emerald-500"
            />
            <span>Pre-verify</span>
          </label>
          <button
            type="submit"
            disabled={creatingUser}
            className="px-3 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-400 disabled:opacity-50 text-slate-950 font-bold"
          >
            {creatingUser ? "Creating..." : "+ Create User"}
          </button>
        </form>

        <div className="mb-3">
          <input
            type="text"
            placeholder="Filter users by name or email..."
            value={userSearch}
            onChange={(e) => setUserSearch(e.target.value)}
            className="w-full sm:w-80 px-3 py-1.5 rounded-lg bg-slate-950 border border-slate-800 text-xs"
          />
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="text-slate-400 border-b border-slate-800">
              <tr>
                <th className="py-2">Name</th>
                <th>Email</th>
                <th>Email Status</th>
                <th>Role</th>
                <th>Account Actions</th>
              </tr>
            </thead>
            <tbody>
              {data.users
                .filter(
                  (u: any) =>
                    !userSearch.trim() ||
                    u.email.toLowerCase().includes(userSearch.trim().toLowerCase()) ||
                    u.full_name.toLowerCase().includes(userSearch.trim().toLowerCase())
                )
                .map((u: any) => {
                  const isSelf = u.id === data.current_admin_id;
                  const isBusy = busyUserId === u.id;
                  return (
                    <tr key={u.id} className="border-b border-slate-800/50">
                      <td className="py-3 font-medium text-white">
                        {u.full_name}
                        {!u.is_active && (
                          <span className="ml-2 px-1.5 py-0.5 rounded bg-rose-500/20 text-rose-300 text-[10px] font-bold uppercase">
                            Suspended
                          </span>
                        )}
                      </td>
                      <td className="font-mono text-xs text-slate-300">{u.email}</td>
                      <td>
                        <button
                          type="button"
                          disabled={isBusy}
                          onClick={() => toggleUserVerified(u)}
                          title="Click to toggle verified status"
                          className={`px-2 py-0.5 rounded text-[11px] font-bold transition ${
                            u.email_verified
                              ? "bg-emerald-500/15 text-emerald-300 border border-emerald-500/30 hover:bg-emerald-500/25"
                              : "bg-amber-500/15 text-amber-300 border border-amber-500/30 hover:bg-amber-500/25"
                          }`}
                        >
                          {u.email_verified ? "Verified" : "Unverified"}
                        </button>
                      </td>
                      <td>
                        {isSelf ? (
                          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-slate-800 border border-slate-700 text-xs text-slate-300 font-medium">
                            ADMIN (Self)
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
                      <td>
                        <div className="flex flex-wrap items-center gap-1.5">
                          {!u.email_verified && (
                            <button
                              type="button"
                              disabled={isBusy}
                              onClick={() => reissueUserVerification(u)}
                              className="px-2 py-1 rounded bg-amber-500/15 hover:bg-amber-500/25 border border-amber-500/30 text-amber-300 text-[11px] font-semibold"
                            >
                              Reissue Verify Email
                            </button>
                          )}
                          {u.email_verified && (
                            <button
                              type="button"
                              disabled={isBusy}
                              onClick={() => sendUserPasswordReset(u)}
                              className="px-2 py-1 rounded bg-sky-500/15 hover:bg-sky-500/25 border border-sky-500/30 text-sky-300 text-[11px] font-semibold"
                            >
                              Send Password Reset
                            </button>
                          )}
                          {!isSelf && (
                            <>
                              <button
                                type="button"
                                disabled={isBusy}
                                onClick={() => toggleUserActive(u)}
                                className="px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-200 text-[11px]"
                              >
                                {u.is_active ? "Suspend" : "Activate"}
                              </button>
                              <button
                                type="button"
                                disabled={isBusy}
                                onClick={() => deleteUserAccount(u)}
                                className="px-2 py-1 rounded bg-rose-500/15 hover:bg-rose-500/25 border border-rose-500/30 text-rose-300 text-[11px]"
                              >
                                Delete
                              </button>
                            </>
                          )}
                        </div>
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
      </>
      )}
    </div>
  );
}

export default function AdminDashboard() {
  return (
    <Suspense fallback={<div className="min-h-screen bg-slate-950 text-slate-300 p-8">Loading Governance Console...</div>}>
      <AdminDashboardContent />
    </Suspense>
  );
}
