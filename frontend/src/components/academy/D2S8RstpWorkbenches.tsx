"use client";

import React, { useState } from "react";
import { Zap, GitMerge, ShieldCheck, Activity, Layers, AlertCircle } from "lucide-react";

export function RSTPConvergenceSimulator() {
  const [fastMode, setFastMode] = useState(true);
  return (
    <div className="rounded-xl border border-cyan-500/30 bg-slate-950/80 p-4 space-y-3 text-xs">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <span className="font-mono font-bold text-cyan-300 flex items-center gap-1.5"><Zap className="w-4 h-4" /> RSTP Convergence Simulator (D2-S8)</span>
        <button onClick={() => setFastMode((m) => !m)} className={`px-3 py-1 rounded font-mono font-bold ${fastMode ? "bg-emerald-500 text-slate-950" : "bg-amber-500 text-slate-950"}`}>
          {fastMode ? "RSTP (802.1w) Active" : "Legacy STP (802.1D) Timers"}
        </button>
      </div>
      <div className="rounded bg-slate-900 border border-slate-800 p-2.5 font-mono text-[11px] text-slate-200">
        {fastMode ? "Convergence: Sub-second via Proposal/Agreement + Alternate port failover" : "Convergence: ~30–50s timer-driven transition (Max Age + 2 × Forward Delay)"}
      </div>
    </div>
  );
}

export function ProposalAgreementAnalyzer() {
  const [step, setStep] = useState(0);
  const phases = ["1. Proposal Sent", "2. Neighbor Syncs Ports", "3. Agreement Returned", "4. Rapid Forwarding"];
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-3 text-xs">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <span className="font-mono font-bold text-emerald-300 flex items-center gap-1.5"><GitMerge className="w-4 h-4" /> Proposal / Agreement Analyzer</span>
        <div className="flex gap-1.5 flex-wrap">
          {phases.map((p, i) => (
            <button key={p} onClick={() => setStep(i)} className={`px-2 py-1 rounded font-mono ${step === i ? "bg-emerald-500 text-slate-950 font-bold" : "bg-slate-800 text-slate-300"}`}>
              {p}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded bg-slate-900 border border-slate-800 p-2.5 text-slate-200">{phases[step]}</div>
    </div>
  );
}

export function EdgePortVisualizer() {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-2 text-xs">
      <div className="font-mono font-bold text-emerald-300">Edge Port Visualizer</div>
      <p className="text-slate-300">Host edge ports enter Forwarding immediately; receiving a BPDU drops Edge status and restores standard RSTP negotiation.</p>
    </div>
  );
}

export function RapidTransitionExplorer() {
  const [state, setState] = useState<"Discarding" | "Learning" | "Forwarding">("Forwarding");
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-3 text-xs">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <span className="font-mono font-bold text-cyan-300">RSTP Port State Explorer</span>
        <div className="flex gap-1.5">
          {(["Discarding", "Learning", "Forwarding"] as const).map((s) => (
            <button key={s} onClick={() => setState(s)} className={`px-2.5 py-1 rounded font-mono ${state === s ? "bg-cyan-500 text-slate-950 font-bold" : "bg-slate-800 text-slate-300"}`}>{s}</button>
          ))}
        </div>
      </div>
      <div className="font-mono text-[11px] text-slate-200">Active RSTP State: <strong className="text-emerald-300">{state}</strong></div>
    </div>
  );
}

export function PortRoleComparisonTool() {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-2 text-xs">
      <div className="font-mono font-bold text-cyan-300">RSTP Port Role Comparison Tool</div>
      <p className="text-slate-300">Compares Root, Designated, Alternate (failover to Root), and Backup (redundant shared-segment port) roles.</p>
    </div>
  );
}

export function STPvRSTPComparator() {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-2 text-xs">
      <div className="font-mono font-bold text-emerald-300">STP vs. RSTP Comparator</div>
      <p className="text-slate-300">Contrasts 802.1D timer-driven convergence with 802.1w Proposal/Agreement, 3 states, and Alternate/Backup roles.</p>
    </div>
  );
}

export function TopologyChangeVisualizer() {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-2 text-xs">
      <div className="font-mono font-bold text-cyan-300 flex items-center gap-1.5"><Activity className="w-4 h-4" /> RSTP Topology Change Visualizer</div>
      <p className="text-slate-300">Tracks non-edge Forwarding transitions and immediate RSTP topology-change propagation.</p>
    </div>
  );
}

export function RSTPElectionSimulator() {
  return <RSTPConvergenceSimulator />;
}

export function EnterpriseRSTPDesigner() {
  return (
    <div className="rounded-xl border border-emerald-500/30 bg-slate-950/80 p-4 space-y-2 text-xs">
      <div className="font-mono font-bold text-emerald-300 flex items-center gap-1.5"><Layers className="w-4 h-4" /> Enterprise RSTP Designer</div>
      <p className="text-slate-300">Designs multi-switch Rapid PVST+ campus topologies with deterministic root placement and fast failover.</p>
    </div>
  );
}

export function RSTPTroubleshootingSimulator() {
  return (
    <div className="rounded-xl border border-amber-500/30 bg-slate-950/80 p-4 space-y-2 text-xs">
      <div className="font-mono font-bold text-amber-300 flex items-center gap-1.5"><AlertCircle className="w-4 h-4" /> RSTP Troubleshooting Simulator</div>
      <p className="text-slate-300">Isolates stalled Proposal/Agreement exchanges, link-type mismatches, and unintended root shifts.</p>
    </div>
  );
}
