"use client";

import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { Play, Award, Flame, CheckCircle2, Network } from "lucide-react";

export default function StudentDashboard() {
  const router = useRouter();
  const [labs, setLabs] = useState<any[]>([]);
  const [stats, setStats] = useState<any>({ xp_points: 0, completed_labs: 0, badges: [] });
  const [category, setCategory] = useState<string>("networking");
  const [launchingId, setLaunchingId] = useState<string | null>(null);

  useEffect(() => {
    api.get("/analytics/student").then((res) => setStats(res.data));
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

  const launchLab = async (templateId: string) => {
    setLaunchingId(templateId);
    try {
      const { data } = await api.post(`/labs/sessions/start/${templateId}`);
      router.push(`/lab/${data.id}`);
    } catch (err: any) {
      alert(err.response?.data?.detail || "Failed to provision topology");
    } finally {
      setLaunchingId(null);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-6 py-10">
      <div className="flex flex-wrap items-center justify-between gap-4 mb-10">
        <div>
          <div className="inline-flex items-center gap-2 text-xs font-semibold text-emerald-400 uppercase tracking-wider mb-1">
            <Network className="w-4 h-4" /> CCNA 200-301 & CCNP Enterprise NetLab Platform
          </div>
          <h1 className="text-3xl font-bold">Student CyberRange</h1>
          <p className="text-slate-400">Practice multi-router Cisco IOS-XE topologies in your browser—complemented by Security, Linux & Cloud labs.</p>
        </div>
        <div className="flex gap-4">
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
                onClick={() => launchLab(lab.id)}
                disabled={launchingId === lab.id}
                className="w-full py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 disabled:opacity-50 text-slate-950 font-bold flex items-center justify-center gap-2 transition"
              >
                <Play className="w-4 h-4" />
                {launchingId === lab.id ? "Provisioning Topology..." : "Launch Lab"}
              </button>
            </div>
          );
        })}
      </div>
    </div>
  );
}
