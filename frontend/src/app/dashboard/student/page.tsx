"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { Play, Award, Flame, CheckCircle2, Network, Terminal, Square, ArrowRight, AlertTriangle, ShieldCheck } from "lucide-react";
import { CertificateModal, CertificateData } from "@/components/CertificateModal";

export default function StudentDashboard() {
  const router = useRouter();
  const [labs, setLabs] = useState<any[]>([]);
  const [stats, setStats] = useState<any>({ xp_points: 0, completed_labs: 0, badges: [] });
  const [activeSessions, setActiveSessions] = useState<any[]>([]);
  const [category, setCategory] = useState<string>("networking");
  const [launchingId, setLaunchingId] = useState<string | null>(null);
  const [terminatingId, setTerminatingId] = useState<string | null>(null);
  const [pendingSwitchLab, setPendingSwitchLab] = useState<any | null>(null);
  const [certificates, setCertificates] = useState<CertificateData[]>([]);
  const [selectedCert, setSelectedCert] = useState<CertificateData | null>(null);
  const [upgradePrompt, setUpgradePrompt] = useState<{ message: string; secondsLeft: number } | null>(null);
  const [launchError, setLaunchError] = useState<string | null>(null);

  const loadActiveSessions = () => {
    api.get("/labs/sessions/active").then((res) => setActiveSessions(res.data || [])).catch(() => {});
  };

  useEffect(() => {
    api.get("/analytics/student").then((res) => setStats(res.data));
    api.get("/certificates/me").then((res) => setCertificates(res.data || [])).catch(() => {});
    loadActiveSessions();
  }, []);

  useEffect(() => {
    const query = category && category !== "all" ? `?category=${category}` : "";
    api.get(`/labs/templates${query}`).then((res) => setLabs(res.data));
  }, [category]);

  const sortedLabs = useMemo(() => {
    return [...labs].sort((a, b) => {
      if (a.category === "networking" && b.category !== "networking") return -1;
      if (a.category !== "networking" && b.category === "networking") return 1;
      return 0;
    });
  }, [labs]);

  useEffect(() => {
    if (!upgradePrompt) return;
    if (upgradePrompt.secondsLeft <= 0) {
      router.push("/pricing");
      return;
    }
    const timer = setTimeout(() => {
      setUpgradePrompt((prev) => (prev ? { ...prev, secondsLeft: prev.secondsLeft - 1 } : null));
    }, 1000);
    return () => clearTimeout(timer);
  }, [upgradePrompt, router]);

  const activeSession = activeSessions[0] || null;

  const launchLab = async (lab: any, forceReplace = false) => {
    if (activeSession && activeSession.template_id === lab.id) {
      router.push(`/lab/${activeSession.id}`);
      return;
    }
    if (activeSession && !forceReplace) {
      setPendingSwitchLab(lab);
      return;
    }

    setPendingSwitchLab(null);
    setLaunchingId(lab.id);
    try {
      const suffix = forceReplace ? "?force_replace=true" : "";
      const { data } = await api.post(`/labs/sessions/start/${lab.id}${suffix}`);
      router.push(`/lab/${data.id}`);
    } catch (err: any) {
      loadActiveSessions();
      const status = err.response?.status;
      const detail = err.response?.data?.detail || "Monthly lab limit reached for your current plan.";
      if (status === 402) {
        setUpgradePrompt({ message: detail, secondsLeft: 5 });
      } else {
        setLaunchError(detail);
        setTimeout(() => setLaunchError(null), 5000);
      }
    } finally {
      setLaunchingId(null);
    }
  };

  const terminateActiveSession = async (sessionId: string) => {
    setTerminatingId(sessionId);
    try {
      await api.post(`/labs/sessions/${sessionId}/stop`);
      setActiveSessions((prev) => prev.filter((s) => s.id !== sessionId));
    } catch {
      loadActiveSessions();
    } finally {
      setTerminatingId(null);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-6 py-10">
      <div className="flex flex-wrap items-center justify-between gap-4 mb-8">
        <div>
          <div className="inline-flex items-center gap-2 text-xs font-semibold text-emerald-400 uppercase tracking-wider mb-1">
            <Network className="w-4 h-4" /> CCNA 200-301 & CCNP Enterprise NetLab Platform
          </div>
          <h1 className="text-3xl font-bold">Student CyberRange</h1>
          <p className="text-slate-400">Practice multi-router Cisco IOS-XE topologies in your browser—complemented by Security, Linux & Cloud labs.</p>
        </div>
        <div className="flex flex-wrap items-center gap-4">
          <button
            type="button"
            onClick={() => router.push("/design-studio")}
            className="bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold px-4 py-3 rounded-xl flex items-center gap-2 text-sm transition shadow-lg shadow-emerald-500/10"
          >
            <Network className="w-4 h-4" /> Open Design Studio
          </button>
          <div className="bg-slate-900 border border-slate-800 px-5 py-3 rounded-xl flex items-center gap-3">
            <Flame className="text-amber-400 w-6 h-6" />
            <div>
              <div className="text-xs text-slate-400">Total XP</div>
              <div className="font-bold text-lg">{stats.xp_points} XP</div>
            </div>
          </div>
          <div className="bg-slate-900 border border-slate-800 px-5 py-3 rounded-xl flex items-center gap-3">
            <CheckCircle2 className="text-emerald-400 w-6 h-6" />
            <div>
              <div className="text-xs text-slate-400">Completed</div>
              <div className="font-bold text-lg">{stats.completed_labs} Labs</div>
            </div>
          </div>
        </div>
      </div>

      {/* Active Session Banner */}
      {activeSession && (
        <div className="mb-8 bg-emerald-950/40 border border-emerald-500/40 rounded-2xl p-5 flex flex-wrap items-center justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <div className="w-10 h-10 rounded-xl bg-emerald-500/15 border border-emerald-500/30 flex items-center justify-center text-emerald-400">
              <Terminal className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-emerald-400">
                <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" /> Active Lab Pod Running
              </div>
              <div className="font-bold text-white">{activeSession.template_title}</div>
            </div>
          </div>
          <div className="flex items-center gap-3">
            <button
              onClick={() => router.push(`/lab/${activeSession.id}`)}
              className="px-4 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-sm flex items-center gap-2 transition"
            >
              Resume Lab <ArrowRight className="w-4 h-4" />
            </button>
            <button
              onClick={() => terminateActiveSession(activeSession.id)}
              disabled={terminatingId === activeSession.id}
              className="px-4 py-2 rounded-xl bg-rose-500/15 hover:bg-rose-500/25 border border-rose-500/40 text-rose-300 font-semibold text-sm flex items-center gap-2 transition disabled:opacity-50"
            >
              <Square className="w-3.5 h-3.5" />
              {terminatingId === activeSession.id ? "Terminating..." : "Terminate Lab"}
            </button>
          </div>
        </div>
      )}

      {/* Switch Lab Confirmation Modal */}
      {pendingSwitchLab && activeSession && (
        <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="max-w-md w-full bg-slate-900 border border-slate-700 rounded-2xl p-6 shadow-2xl">
            <div className="flex items-center gap-3 text-amber-400 mb-3">
              <AlertTriangle className="w-6 h-6" />
              <h3 className="text-lg font-bold text-white">Switch Active Lab Environment?</h3>
            </div>
            <p className="text-sm text-slate-300 mb-5 leading-relaxed">
              You currently have <span className="font-semibold text-white">{activeSession.template_title}</span> running. Launching{" "}
              <span className="font-semibold text-emerald-400">{pendingSwitchLab.title}</span> will terminate your existing pod and unsaved configurations.
            </p>
            <div className="flex flex-col sm:flex-row gap-2.5 justify-end">
              <button
                onClick={() => setPendingSwitchLab(null)}
                className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-200 text-sm font-semibold"
              >
                Cancel
              </button>
              <button
                onClick={() => router.push(`/lab/${activeSession.id}`)}
                className="px-4 py-2 rounded-xl bg-slate-800 border border-emerald-500/40 text-emerald-300 hover:bg-slate-700 text-sm font-semibold"
              >
                Resume Current
              </button>
              <button
                onClick={() => launchLab(pendingSwitchLab, true)}
                className="px-4 py-2 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 text-sm font-bold"
              >
                Terminate & Launch New
              </button>
            </div>
          </div>
        </div>
      )}

            {/* Earned Verifiable Certificates */}
      {certificates.length > 0 && (
        <div className="mb-8 bg-slate-900/90 border border-amber-500/30 rounded-2xl p-5">
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2 text-sm font-bold text-amber-300">
              <ShieldCheck className="w-5 h-5" /> Earned Certificates of Completion ({certificates.length})
            </div>
            <span className="text-xs text-slate-400">Click any credential to download PNG/PDF or share on LinkedIn</span>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
            {certificates.map((c) => (
              <button
                key={c.id}
                onClick={() => setSelectedCert(c)}
                className="text-left p-3.5 rounded-xl bg-slate-950 border border-slate-800 hover:border-emerald-500/50 transition flex items-start justify-between gap-3"
              >
                <div>
                  <div className="text-[11px] font-mono text-emerald-400 mb-0.5">{c.certificate_number}</div>
                  <div className="font-bold text-sm text-white line-clamp-1">{c.credential_title}</div>
                  <div className="text-xs text-slate-400 mt-0.5">
                    Issued {new Date(c.issued_at).toLocaleDateString()} • {c.score}/{c.max_points} pts
                  </div>
                </div>
                <Award className="w-5 h-5 text-amber-400 shrink-0 mt-0.5" />
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Achievement Badges */}
      {stats.badges?.length > 0 && (
        <div className="mb-8 flex flex-wrap gap-3">
          {stats.badges.map((b: any) => (
            <span key={b.code} className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-xs font-semibold">
              <Award className="w-4 h-4" /> {b.name}
            </span>
          ))}
        </div>
      )}

      {/* Domain Filter Tabs (Networking First) */}
      <div className="flex flex-wrap gap-2 mb-8">
        {[
          { id: "networking", label: "CCNA & CCNP Networking" },
          { id: "all", label: "All Tracks" },
          { id: "cybersecurity", label: "Cybersecurity" },
          { id: "linux", label: "Linux" },
          { id: "cloud", label: "Cloud" },
          { id: "soc", label: "SOC" },
        ].map((tab) => (
          <button
            key={tab.id}
            onClick={() => setCategory(tab.id)}
            className={`px-4 py-2 rounded-lg text-sm font-medium transition ${
              category === tab.id ? "bg-emerald-500 text-slate-950 font-bold" : "bg-slate-900 text-slate-300 hover:bg-slate-800"
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Lab Cards */}
      <div className="grid md:grid-cols-2 lg:grid-cols-3 gap-6">
        {sortedLabs.map((lab) => {
          const nodeCount = lab.topology_spec?.nodes?.length || 1;
          const isCurrentActive = activeSession?.template_id === lab.id;
          return (
            <div key={lab.id} className="bg-slate-900 border border-slate-800 rounded-2xl p-6 flex flex-col justify-between">
              <div>
                <div className="flex items-center justify-between text-xs mb-3">
                  <span className="uppercase tracking-wider px-2.5 py-1 rounded bg-slate-800 text-emerald-400 font-semibold">
                    {lab.category} {nodeCount > 1 ? `• ${nodeCount} Nodes` : ""}
                  </span>
                  <span className="text-slate-400">{lab.difficulty} • {lab.max_points} Pts</span>
                </div>
                <h3 className="text-lg font-bold mb-2">{lab.title}</h3>
                <p className="text-sm text-slate-400 mb-6">{lab.description}</p>
              </div>
              <button
                onClick={() => launchLab(lab)}
                disabled={launchingId === lab.id}
                className={`w-full py-2.5 rounded-xl font-bold flex items-center justify-center gap-2 transition disabled:opacity-50 ${
                  isCurrentActive
                    ? "bg-emerald-400 text-slate-950 ring-2 ring-emerald-300/60"
                    : "bg-emerald-500 hover:bg-emerald-400 text-slate-950"
                }`}
              >
                <Play className="w-4 h-4" />
                {launchingId === lab.id
                  ? "Provisioning Topology..."
                  : isCurrentActive
                  ? "Resume Active Lab"
                  : "Launch Lab"}
              </button>
            </div>
          );
        })}
      </div>
      {launchError && (
        <div className="fixed bottom-6 right-6 z-50 max-w-md rounded-xl border border-rose-500/40 bg-slate-900/95 px-4 py-3 text-xs text-rose-200 shadow-2xl backdrop-blur">
          {launchError}
        </div>
      )}
      {upgradePrompt && (
        <div className="fixed inset-0 z-50 bg-slate-950/85 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="max-w-md w-full rounded-2xl border border-amber-500/40 bg-slate-900 p-6 shadow-2xl text-center space-y-4">
            <div className="mx-auto w-12 h-12 rounded-full bg-amber-500/15 border border-amber-500/30 flex items-center justify-center text-amber-400">
              <AlertTriangle className="w-6 h-6" />
            </div>
            <h3 className="text-lg font-bold text-white">Plan Limit Reached</h3>
            <p className="text-sm text-slate-300 leading-relaxed">{upgradePrompt.message}</p>
            <p className="text-xs font-mono text-amber-300">
              Redirecting to upgrade plans in {upgradePrompt.secondsLeft}s...
            </p>
            <div className="flex items-center justify-center gap-3 pt-2">
              <button
                onClick={() => setUpgradePrompt(null)}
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
      )}
      {selectedCert && (
        <CertificateModal cert={selectedCert} onClose={() => setSelectedCert(null)} />
      )}
    </div>
  );
}
