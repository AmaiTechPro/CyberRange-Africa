"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";
import { ShieldAlert, CheckCircle2, Terminal } from "lucide-react";

export default function TroubleshootingArenaPage() {
  const router = useRouter();
  const [data, setData] = useState<any>(null);
  const [launching, setLaunching] = useState<string | null>(null);

  useEffect(() => {
    api.get("/academy/troubleshooting").then((res) => setData(res.data)).catch(() => {});
  }, []);

  const launchTicket = async (id: string) => {
    setLaunching(id);
    try {
      const res = await api.post("/labs/sessions", { template_id: id });
      router.push(`/labs/${res.data.id}`);
    } finally {
      setLaunching(null);
    }
  };

  if (!data) return <main className="max-w-6xl mx-auto px-4 py-12 text-slate-400 text-sm">Loading Troubleshooting Tickets...</main>;

  return (
    <main className="max-w-6xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="rounded-2xl border border-amber-500/30 bg-slate-900/80 p-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="text-xs font-bold uppercase text-amber-400 flex items-center gap-1.5">
            <ShieldAlert className="w-4 h-4" /> CCNA 200-301 Break-Fix Arena
          </div>
          <h1 className="text-2xl font-bold text-white mt-1">22 Live Network Troubleshooting Tickets</h1>
          <p className="text-xs text-slate-300 mt-1">
            Diagnose pre-injected VLAN, 802.1Q trunk, Native VLAN, STP, EtherChannel, OSPF, DHCP, NAT, ACL, SSH, and HSRP faults.
          </p>
        </div>
        <div className="px-4 py-3 rounded-xl bg-slate-950 border border-slate-800 text-center">
          <div className="text-xs text-slate-400">Tickets Resolved</div>
          <div className="text-xl font-extrabold text-emerald-400">
            {data.completed} / {data.total}
          </div>
        </div>
      </div>

      <div className="grid md:grid-cols-2 gap-4">
        {(data.tickets || []).map((t: any) => (
          <div key={t.id} className="rounded-xl border border-slate-800 bg-slate-900/70 p-5 flex flex-col justify-between gap-4">
            <div>
              <div className="flex items-center justify-between text-xs mb-1.5">
                <span className="px-2 py-0.5 rounded bg-amber-500/15 text-amber-300 font-semibold">{t.difficulty}</span>
                {t.completed && (
                  <span className="inline-flex items-center gap-1 text-emerald-400 font-bold">
                    <CheckCircle2 className="w-3.5 h-3.5" /> Resolved
                  </span>
                )}
              </div>
              <h2 className="font-bold text-white text-sm">{t.title}</h2>
              <p className="text-xs text-slate-300 mt-1.5">{t.description}</p>
            </div>
            <button
              onClick={() => launchTicket(t.id)}
              disabled={launching === t.id}
              className="w-full py-2 rounded-lg bg-amber-400 hover:bg-amber-300 text-slate-950 font-bold text-xs inline-flex items-center justify-center gap-1.5"
            >
              <Terminal className="w-3.5 h-3.5" />
              {launching === t.id ? "Injecting Fault Topology..." : "Launch Break-Fix Pod"}
            </button>
          </div>
        ))}
      </div>
    </main>
  );
}
