// frontend/src/app/page.tsx
import Link from "next/link";
import { Shield, Terminal, Server, Cpu, Award } from "lucide-react";

export default function HomePage() {
  return (
    <div className="min-h-screen flex flex-col bg-slate-950">
      <header className="border-b border-slate-800/80 px-8 py-5 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <Shield className="w-8 h-8 text-emerald-400" />
          <span className="text-xl font-bold tracking-tight">CyberRange <span className="text-emerald-400">Africa</span></span>
        </div>
        <div className="flex items-center gap-4">
          <Link href="/login" className="text-sm text-slate-300 hover:text-white">Sign In</Link>
          <Link href="/register" className="bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-semibold px-4 py-2 rounded-lg text-sm transition">
            Launch Free Range
          </Link>
        </div>
      </header>

      <main className="flex-1 max-w-6xl mx-auto px-6 py-20 text-center">
        <span className="inline-block px-3 py-1 rounded-full bg-emerald-500/10 border border-emerald-500/30 text-emerald-400 text-xs font-medium mb-6">
          ZERO LOCAL VMs REQUIRED • INSTANT CLOUD CONTAINERS
        </span>
        <h1 className="text-5xl md:text-6xl font-extrabold tracking-tight mb-6">
          Train Next-Gen African <br />
          <span className="text-transparent bg-clip-text bg-gradient-to-r from-emerald-400 to-cyan-400">
            Cyber & Cloud Engineers
          </span>
        </h1>
        <p className="text-slate-400 text-lg max-w-2xl mx-auto mb-10">
          Spin up isolated Kali Linux, FRRouting OSPF/BGP routers, Kubernetes clusters, and Wazuh SOC triage environments directly in your browser in under 3 seconds.
        </p>

        <div className="flex justify-center gap-4 mb-20">
          <Link href="/register" className="bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold px-8 py-3.5 rounded-xl transition">
            Start Practicing Now
          </Link>
          <Link href="/login" className="bg-slate-900 hover:bg-slate-800 border border-slate-700 px-8 py-3.5 rounded-xl font-semibold transition">
            Instructor Portal
          </Link>
        </div>

        <div className="grid md:grid-cols-4 gap-6 text-left">
          {[
            { icon: Terminal, title: "Browser PTY Console", desc: "Low-latency xterm.js WebSocket terminals with full TTY resize support." },
            { icon: Server, title: "Networking & BGP", desc: "Real FRRouting daemons for VLANs, ACLs, NAT, OSPF, and BGP peering." },
            { icon: Cpu, title: "Ephemeral Isolation", desc: "Per-student network namespaces and auto-reaped hardened containers." },
            { icon: Award, title: "Auto-Grading & XP", desc: "Real-time state verification scripts with instant feedback and badges." },
          ].map((feat, i) => (
            <div key={i} className="p-6 rounded-2xl bg-slate-900/60 border border-slate-800">
              <feat.icon className="w-7 h-7 text-emerald-400 mb-4" />
              <h3 className="font-bold text-lg mb-2">{feat.title}</h3>
              <p className="text-sm text-slate-400">{feat.desc}</p>
            </div>
          ))}
        </div>
      </main>
    </div>
  );
}