"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { Cpu, CheckCircle2, Terminal } from "lucide-react";

export default function EnterpriseCapstonePage() {
  const router = useRouter();
  const [cap, setCap] = useState<any>(null);
  const [launching, setLaunching] = useState(false);

  useEffect(() => {
    api.get("/academy/capstone").then((res) => setCap(res.data)).catch(() => {});
  }, []);

  const launchCapstone = async () => {
    if (!cap) return;
    setLaunching(true);
    try {
      const res = await api.post("/labs/sessions", { template_id: cap.id });
      router.push(`/labs/${res.data.id}`);
    } finally {
      setLaunching(false);
    }
  };

  if (!cap) return <main className="max-w-5xl mx-auto px-4 py-12 text-slate-400 text-sm">Loading Enterprise Capstone...</main>;

  return (
    <main className="max-w-5xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="rounded-2xl border border-emerald-500/40 bg-gradient-to-br from-slate-900 via-slate-950 to-slate-900 p-6 md:p-8 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-400 text-xs font-bold uppercase">
            <Cpu className="w-4 h-4" /> CCNA 200-301 Final Enterprise Capstone · {cap.max_points} PTS
          </span>
          {cap.completed && (
            <span className="inline-flex items-center gap-1 text-emerald-400 font-bold text-xs">
              <CheckCircle2 className="w-4 h-4" /> Capstone Verified
            </span>
          )}
        </div>

        <h1 className="text-2xl md:text-3xl font-bold text-white">{cap.title}</h1>
        <p className="text-sm text-slate-300">{cap.description}</p>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs font-mono">
          <div className="p-3 rounded-xl bg-slate-950 border border-slate-800">2 Edge/WAN Routers</div>
          <div className="p-3 rounded-xl bg-slate-950 border border-slate-800">2 Layer 3 Core Switches</div>
          <div className="p-3 rounded-xl bg-slate-950 border border-slate-800">2 Layer 2 Access Switches</div>
          <div className="p-3 rounded-xl bg-slate-950 border border-slate-800">4 VLANs + OSPF + HSRP + NAT</div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-950 p-5">
          <pre className="whitespace-pre-wrap font-sans text-xs text-slate-200 leading-relaxed">
            {cap.instructions_md}
          </pre>
        </div>

        <div className="flex justify-end">
          <button
            onClick={launchCapstone}
            disabled={launching}
            className="px-6 py-3 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-sm inline-flex items-center gap-2"
          >
            <Terminal className="w-4 h-4" />
            {launching ? "Provisioning 8-Node Enterprise Topology..." : "Launch Final Enterprise Capstone"}
          </button>
        </div>
      </div>
    </main>
  );
}
