"use client";

import React, { useState } from "react";
import { GitBranch, Shield, Activity, AlertTriangle, Layers, Cpu } from "lucide-react";

const SWITCHES = [
  { name: "CORE-SW1", priority: 4096, mac: "001A.2B3C.0001", costToRoot: 0 },
  { name: "CORE-SW2", priority: 8192, mac: "001A.2B3C.0002", costToRoot: 4 },
  { name: "DIST-SW1", priority: 32768, mac: "001A.2B3C.0011", costToRoot: 4 },
  { name: "ACC-SW1", priority: 32768, mac: "001A.2B3C.0021", costToRoot: 8 },
];

export function STPElectionSimulator() {
  const [selectedSw, setSelectedSw] = useState("DIST-SW1");
  const sw = SWITCHES.find((s) => s.name === selectedSw) || SWITCHES[2];
  return (
    <div className="rounded-xl border border-cyan-500/30 bg-slate-950/80 p-4 space-y-3 text-xs">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <span className="font-mono font-bold text-cyan-300 flex items-center gap-1.5"><GitBranch className="w-4 h-4" /> STP Election Simulator (D2-S7)</span>
        <div className="flex gap-1.5 flex-wrap">
          {SWITCHES.map((s) => (
            <button key={s.name} onClick={() => setSelectedSw(s.name)} className={`px-2.5 py-1 rounded font-mono ${selectedSw === s.name ? "bg-cyan-500 text-slate-950 font-bold" : "bg-slate-800 text-slate-300"}`}>
              {s.name}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-lg bg-slate-900 border border-slate-800 p-3 font-mono text-[11px] text-slate-200">
        Root Bridge: <strong className="text-emerald-300">CORE-SW1 (BID 4096.001A.2B3C.0001)</strong> · Selected: <strong className="text-cyan-300">{sw.name}</strong> · Cost to Root: <strong className="text-amber-300">{sw.costToRoot}</strong>
      </div>
    </div>
  );
}

export function RootBridgeVisualizer() {
  const [prio, setPrio] = useState(4096);
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-3 text-xs">
      <div className="flex items-center justify-between">
        <span className="font-mono font-bold text-emerald-300">Root Bridge & BID Visualizer</span>
        <select value={prio} onChange={(e) => setPrio(Number(e.target.value))} className="bg-slate-900 border border-slate-700 rounded px-2.5 py-1 text-white">
          <option value={0}>Priority 0 (Highest)</option>
          <option value={4096}>Priority 4096 (Root Primary)</option>
          <option value={8192}>Priority 8192 (Root Secondary)</option>
          <option value={32768}>Priority 32768 (Default)</option>
        </select>
      </div>
      <div className="font-mono text-[11px] text-cyan-300">Effective BID = {prio} + VLAN_ID + MAC (Lowest value wins Root Bridge)</div>
    </div>
  );
}

export function BPDUAnalyzer() {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-2 text-xs">
      <div className="font-mono font-bold text-cyan-300">BPDU Analyzer (Configuration vs TCN)</div>
      <p className="text-slate-300">Inspects Root Bridge ID, Root Path Cost, Sender BID, Port ID, and Hello/Max Age/Forward Delay timers.</p>
    </div>
  );
}

export function PortRoleSimulator() {
  return <STPElectionSimulator />;
}

export function PortStateSimulator() {
  const [stateIdx, setStateIdx] = useState(3);
  const states = ["Blocking (No data, listens BPDUs)", "Listening (No data/MACs, elects roles)", "Learning (Learns MACs, no data)", "Forwarding (Full traffic + BPDUs)"];
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-3 text-xs">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <span className="font-mono font-bold text-emerald-300">STP Port State Simulator</span>
        <div className="flex gap-1.5 flex-wrap">
          {states.map((st, i) => (
            <button key={st} onClick={() => setStateIdx(i)} className={`px-2 py-1 rounded font-mono ${stateIdx === i ? "bg-emerald-500 text-slate-950 font-bold" : "bg-slate-800 text-slate-300"}`}>
              {st.split(" ")[0]}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded bg-slate-900 border border-slate-800 p-2.5 text-slate-200">{states[stateIdx]}</div>
    </div>
  );
}

export function PathCostCalculator() {
  const [links, setLinks] = useState(2);
  const costPerLink = 4; // 1 Gbps reference cost
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-3 text-xs">
      <div className="flex items-center justify-between">
        <span className="font-mono font-bold text-cyan-300">Path Cost Calculator (1G Links = {costPerLink})</span>
        <input type="range" min={1} max={6} value={links} onChange={(e) => setLinks(Number(e.target.value))} />
      </div>
      <div className="font-mono text-emerald-300">{links} hop(s) × {costPerLink} = Total Root Path Cost {links * costPerLink}</div>
    </div>
  );
}

export function ConvergenceViewer() {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-2 text-xs">
      <div className="font-mono font-bold text-cyan-300 flex items-center gap-1.5"><Activity className="w-4 h-4" /> STP Convergence Viewer</div>
      <p className="text-slate-300">Visualizes link failure detection, alternate port promotion, and port state transition timing.</p>
    </div>
  );
}

export function LoopGeneratorSimulator() {
  const [loopActive, setLoopActive] = useState(false);
  return (
    <div className="rounded-xl border border-amber-500/30 bg-slate-950/80 p-4 space-y-3 text-xs">
      <div className="flex items-center justify-between">
        <span className="font-mono font-bold text-amber-300 flex items-center gap-1.5"><AlertTriangle className="w-4 h-4" /> Layer 2 Loop & Storm Generator</span>
        <button onClick={() => setLoopActive((v) => !v)} className={`px-3 py-1 rounded font-bold ${loopActive ? "bg-rose-500 text-white" : "bg-emerald-500 text-slate-950"}`}>
          {loopActive ? "Loop Active (Mitigate)" : "Simulate Redundant Loop"}
        </button>
      </div>
      <p className="text-slate-300">{loopActive ? "Broadcast frames circulating & MAC table flapping across redundant links!" : "STP / loop mitigation keeping topology loop-free."}</p>
    </div>
  );
}

export function TopologyChangeVisualizer() {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-2 text-xs">
      <div className="font-mono font-bold text-cyan-300">Topology Change Notification (TCN) Visualizer</div>
      <p className="text-slate-300">Traces TCN propagation toward the Root Bridge and CAM table aging updates.</p>
    </div>
  );
}

export function PortFastExplorer() {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-2 text-xs">
      <div className="font-mono font-bold text-emerald-300">PortFast Explorer</div>
      <p className="text-slate-300">Enables immediate forwarding on access ports connected to end hosts while preserving STP participation.</p>
    </div>
  );
}

export function BPDUGuardSimulator() {
  const [tripped, setTripped] = useState(false);
  return (
    <div className="rounded-xl border border-rose-500/30 bg-slate-950/80 p-4 space-y-3 text-xs">
      <div className="flex items-center justify-between">
        <span className="font-mono font-bold text-rose-300 flex items-center gap-1.5"><Shield className="w-4 h-4" /> BPDU Guard Simulator</span>
        <button onClick={() => setTripped((t) => !t)} className="px-3 py-1 rounded bg-slate-800 text-white font-mono">
          {tripped ? "Recover Port (shutdown / no shutdown)" : "Inject Rogue BPDU on Edge Port"}
        </button>
      </div>
      <div className="font-mono text-[11px] text-slate-200">Port State: <strong className={tripped ? "text-rose-400" : "text-emerald-400"}>{tripped ? "err-disabled (bpduguard)" : "connected / forwarding"}</strong></div>
    </div>
  );
}

export function RootGuardExplorer() {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-2 text-xs">
      <div className="font-mono font-bold text-cyan-300">Root Guard Explorer</div>
      <p className="text-slate-300">Places ports receiving superior BPDUs into `root-inconsistent` state to protect Root Bridge placement.</p>
    </div>
  );
}

export function LoopGuardExplorer() {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-2 text-xs">
      <div className="font-mono font-bold text-emerald-300">Loop Guard Explorer</div>
      <p className="text-slate-300">Prevents blocking/alternate ports from transitioning to forwarding when expected BPDUs stop arriving.</p>
    </div>
  );
}

export function EnterpriseSTPDesigner() {
  return (
    <div className="rounded-xl border border-emerald-500/30 bg-slate-950/80 p-4 space-y-2 text-xs">
      <div className="font-mono font-bold text-emerald-300 flex items-center gap-1.5"><Layers className="w-4 h-4" /> Enterprise STP Designer (Core · Distribution · Access)</div>
      <p className="text-slate-300">Aligns primary/secondary root bridges with Core/Distribution switches, VLANs 10/20/30/99, PortFast, BPDU Guard, Root Guard, and Loop Guard.</p>
    </div>
  );
}
