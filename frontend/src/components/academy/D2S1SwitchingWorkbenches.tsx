"use client";

import React, { useEffect, useState } from "react";
import { Activity, Cpu, Layers, Network, RefreshCw, Server, ShieldCheck } from "lucide-react";

export function SwitchSimulator() {
  const [mode, setMode] = useState<"store-and-forward" | "fast-forward" | "fragment-free">("store-and-forward");
  const [frameBytes, setFrameBytes] = useState(512);
  const [corruptFcs, setCorruptFcs] = useState(false);

  const latencyUs = mode === "fast-forward" ? 2.4 : mode === "fragment-free" ? 5.8 : Number(((frameBytes * 8) / 1000 + 3.2).toFixed(1));
  const action =
    corruptFcs && mode === "store-and-forward"
      ? "DROPPED (32-bit FCS CRC failed — prevents corrupt frame propagation)"
      : corruptFcs && frameBytes < 64 && mode === "fragment-free"
      ? "DROPPED (Runt < 64 bytes caught in 64-byte fragment window)"
      : corruptFcs
      ? "FORWARDED WITH ERRORS (Cut-through transmitted before trailing FCS check)"
      : "FORWARDED AT WIRE SPEED via Hardware ASIC";

  return (
    <div className="rounded-2xl border border-cyan-500/30 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-extrabold text-white flex items-center gap-2">
          <Cpu className="w-4 h-4 text-cyan-400" /> Switch Architecture &amp; Forwarding Pipeline Simulator
        </h3>
        <div className="flex flex-wrap gap-1">
          {(["store-and-forward", "fragment-free", "fast-forward"] as const).map((m) => (
            <button
              key={m}
              type="button"
              onClick={() => setMode(m)}
              className={`px-2.5 py-1 rounded font-bold uppercase ${mode === m ? "bg-cyan-400 text-slate-950" : "bg-slate-950 text-slate-300"}`}
            >
              {m}
            </button>
          ))}
        </div>
      </div>
      <div className="grid sm:grid-cols-2 gap-3">
        <label className="flex items-center justify-between rounded-xl bg-slate-950 border border-slate-800 px-3 py-2">
          <span className="text-slate-300">Frame Size: <strong className="text-white">{frameBytes} Bytes</strong></span>
          <input type="range" min={48} max={1518} value={frameBytes} onChange={(e) => setFrameBytes(Number(e.target.value))} />
        </label>
        <button
          type="button"
          onClick={() => setCorruptFcs(!corruptFcs)}
          className={`rounded-xl border px-3 py-2 font-bold text-left ${corruptFcs ? "border-rose-500/50 bg-rose-950/30 text-rose-200" : "border-emerald-500/40 bg-emerald-950/20 text-emerald-200"}`}
        >
          FCS / CRC Integrity: {corruptFcs ? "CORRUPTED FRAME INJECTED" : "VALID 32-BIT CRC"}
        </button>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono space-y-1">
        <div className="text-cyan-300">Switching Latency: {latencyUs} µs | ASIC Lookup: Destination MAC + VLAN ID</div>
        <div className={corruptFcs && mode !== "store-and-forward" ? "text-amber-300" : "text-emerald-300"}>Pipeline Verdict: {action}</div>
      </div>
    </div>
  );
}

export function MacLearningSimulator() {
  const [cam, setCam] = useState<Array<{ mac: string; port: string; vlan: number; age: number }>>([
    { mac: "00:1A:2B:00:00:01", port: "Gi0/1", vlan: 10, age: 295 },
  ]);
  const [log, setLog] = useState("Ready: Send a frame to observe Source MAC learning & Destination MAC decision.");

  const injectFrame = (src: string, dst: string, ingress: string) => {
    setCam((prev) => {
      const filtered = prev.filter((e) => e.mac !== src);
      return [...filtered, { mac: src, port: ingress, vlan: 10, age: 300 }];
    });
    const hit = cam.find((e) => e.mac === dst);
    if (dst === "FF:FF:FF:FF:FF:FF") {
      setLog(`LEARNED ${src} on ${ingress} (300s) -> BROADCAST: Flooded out all VLAN 10 ports except ${ingress}.`);
    } else if (!hit) {
      setLog(`LEARNED ${src} on ${ingress} (300s) -> UNKNOWN UNICAST (${dst}): Flooded out all VLAN 10 ports except ${ingress}.`);
    } else if (hit.port === ingress) {
      setLog(`LEARNED ${src} on ${ingress} (300s) -> SAME-PORT FILTER: Destination ${dst} is already on ${ingress}; frame dropped.`);
    } else {
      setLog(`LEARNED ${src} on ${ingress} (300s) -> KNOWN UNICAST HIT: Forwarded exclusively out ${hit.port}.`);
    }
  };

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-extrabold text-white">Live MAC Address Learning &amp; Forwarding Simulator</h3>
        <button type="button" onClick={() => { setCam([]); setLog("clear mac address-table dynamic -> CAM table flushed."); }} className="px-2.5 py-1 rounded bg-slate-800 text-slate-200 font-bold">
          Clear CAM
        </button>
      </div>
      <div className="flex flex-wrap gap-2">
        <button type="button" onClick={() => injectFrame("00:1A:2B:00:00:01", "00:1A:2B:00:00:02", "Gi0/1")} className="px-3 py-1.5 rounded-lg bg-cyan-500/20 border border-cyan-500/40 text-cyan-200 font-bold">
          PC-A (Gi0/1) → PC-B
        </button>
        <button type="button" onClick={() => injectFrame("00:1A:2B:00:00:02", "00:1A:2B:00:00:01", "Gi0/2")} className="px-3 py-1.5 rounded-lg bg-emerald-500/20 border border-emerald-500/40 text-emerald-200 font-bold">
          PC-B (Gi0/2) → PC-A
        </button>
        <button type="button" onClick={() => injectFrame("00:1A:2B:00:00:03", "FF:FF:FF:FF:FF:FF", "Gi0/3")} className="px-3 py-1.5 rounded-lg bg-amber-500/20 border border-amber-500/40 text-amber-200 font-bold">
          PC-C (Gi0/3) → ARP Broadcast
        </button>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-cyan-200">{log}</div>
      <div className="overflow-x-auto">
        <table className="w-full text-left font-mono text-[11px]">
          <thead><tr className="text-slate-400 border-b border-slate-800"><th className="py-1">VLAN</th><th>MAC Address</th><th>Type</th><th>Port</th><th>Remaining Age</th></tr></thead>
          <tbody>
            {cam.length === 0 ? (
              <tr><td colSpan={5} className="py-2 text-slate-500">CAM table empty — next unicast frame will flood.</td></tr>
            ) : cam.map((c) => (
              <tr key={c.mac} className="border-b border-slate-800/50 text-emerald-300">
                <td className="py-1">{c.vlan}</td><td>{c.mac}</td><td>DYNAMIC</td><td>{c.port}</td><td>{c.age}s</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function CamTableExplorer() {
  const [entries, setEntries] = useState([
    { vlan: 1, mac: "0050.56c0.0001", type: "STATIC", port: "CPU" },
    { vlan: 10, mac: "aabb.cc00.1101", type: "DYNAMIC", port: "Gi0/1" },
    { vlan: 10, mac: "aabb.cc00.2202", type: "DYNAMIC", port: "Gi0/2" },
    { vlan: 20, mac: "aabb.cc00.9901", type: "DYNAMIC", port: "Gi0/24 (Uplink)" },
  ]);
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex items-center justify-between">
        <h3 className="text-base font-extrabold text-white">CAM Table Explorer (`show mac address-table`)</h3>
        <button type="button" onClick={() => setEntries((e) => [...e, { vlan: 10, mac: `aabb.cc00.${Math.floor(1000 + Math.random() * 8999)}`, type: "DYNAMIC", port: "Gi0/5" }])} className="px-2.5 py-1 rounded bg-cyan-400 text-slate-950 font-bold">
          + Learn Host MAC
        </button>
      </div>
      <pre className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-[11px] text-slate-200 overflow-x-auto">
{`          Mac Address Table
-------------------------------------------
Vlan    Mac Address       Type        Ports
----    -----------       --------    -----
${entries.map((r) => `${String(r.vlan).padEnd(8)}${r.mac.padEnd(18)}${r.type.padEnd(12)}${r.port}`).join("\n")}`}
      </pre>
    </div>
  );
}

export function FrameForwardingVisualizer() {
  const [step, setStep] = useState(0);
  const steps = [
    "Step 1 (Ingress & FCS): Frame arrives on Gi0/1; ASIC verifies 32-bit CRC checksum.",
    "Step 2 (Source MAC Learning): ASIC hashes Source MAC + VLAN 10 into CAM table -> bound to Gi0/1 (timer = 300s).",
    "Step 3 (Destination CAM Lookup): ASIC searches Destination MAC + VLAN 10 in parallel hardware CAM.",
    "Step 4 (Egress Execution): Single port match found (Gi0/4) -> frame switched directly across crossbar fabric to Gi0/4.",
  ];
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-extrabold text-white">Frame Forwarding Decision Pipeline</h3>
        <div className="flex gap-1">
          {steps.map((_, i) => (
            <button key={i} type="button" onClick={() => setStep(i)} className={`px-2.5 py-1 rounded font-bold ${step === i ? "bg-emerald-400 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
              Stage {i + 1}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-emerald-300">{steps[step]}</div>
    </div>
  );
}

export function BroadcastExplorer() {
  const [topology, setTopology] = useState<"hub" | "switch" | "router">("switch");
  const summary = {
    hub: "Layer 1 Hub (24 ports): 1 Collision Domain | 1 Broadcast Domain — every frame (unicast or broadcast) is electrically repeated to all 23 other ports.",
    switch: "Layer 2 Switch (24 ports, VLAN 1): 24 Collision Domains | 1 Broadcast Domain — unicasts are isolated per port, while FF:FF:FF:FF:FF:FF broadcasts flood all 23 other ports.",
    router: "Layer 3 Router / VLAN Boundary: Separates both Collision Domains AND Broadcast Domains — Layer 2 broadcasts are terminated and never forwarded across subnets.",
  };
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-extrabold text-white">Hub vs Switch vs Router Domain Boundary Explorer</h3>
        <div className="flex gap-1">
          {(["hub", "switch", "router"] as const).map((t) => (
            <button key={t} type="button" onClick={() => setTopology(t)} className={`px-2.5 py-1 rounded font-bold uppercase ${topology === t ? "bg-amber-400 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
              {t}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-amber-200">{summary[topology]}</div>
    </div>
  );
}

export function UnknownUnicastSimulator() {
  const [phase, setPhase] = useState<"request" | "reply">("request");
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex items-center justify-between">
        <h3 className="text-base font-extrabold text-white">Unknown Unicast Flow &amp; Asymmetric Aging Simulator</h3>
        <div className="flex gap-1">
          <button type="button" onClick={() => setPhase("request")} className={`px-2.5 py-1 rounded font-bold ${phase === "request" ? "bg-rose-500 text-white" : "bg-slate-950 text-slate-300"}`}>1. Cold Request</button>
          <button type="button" onClick={() => setPhase("reply")} className={`px-2.5 py-1 rounded font-bold ${phase === "reply" ? "bg-emerald-400 text-slate-950" : "bg-slate-950 text-slate-300"}`}>2. Return Reply</button>
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-slate-200">
        {phase === "request"
          ? "Host-A -> Host-B (Unicast): Destination MAC missing in CAM -> Switch learns Host-A on Gi0/1 and FLOODS frame out Gi0/2..Gi0/24."
          : "Host-B -> Host-A (Unicast): Switch learns Host-B on Gi0/8, finds Host-A on Gi0/1 in CAM -> forwards EXCLUSIVELY out Gi0/1 (zero flooding)."}
      </div>
    </div>
  );
}

export function SwitchDecisionEngine() {
  const [destType, setDestType] = useState<"known-diff" | "known-same" | "unknown" | "broadcast" | "multicast">("known-diff");
  const outcomes = {
    "known-diff": "ACTION: FORWARD — Transmit unicast frame solely out the single egress port mapped in the CAM table.",
    "known-same": "ACTION: FILTER (DROP) — Destination MAC resides on the exact same ingress port; frame discarded to prevent duplicate local traffic.",
    "unknown": "ACTION: FLOOD — Replicate frame out all active forwarding ports in the same VLAN except the ingress port.",
    "broadcast": "ACTION: FLOOD (FF:FF:FF:FF:FF:FF) — Replicate frame out all active forwarding ports in the same VLAN except the ingress port.",
    "multicast": "ACTION: FLOOD OR IGMP PRUNE (01:00:5E:xx:xx:xx) — Flooded across VLAN unless IGMP Snooping restricts to subscribed receiver ports.",
  };
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">Interactive Switch Forwarding Decision Engine</h3>
      <div className="flex flex-wrap gap-1.5">
        {[
          { id: "known-diff", label: "Known Unicast (Other Port)" },
          { id: "known-same", label: "Known Unicast (Same Port)" },
          { id: "unknown", label: "Unknown Unicast" },
          { id: "broadcast", label: "Broadcast (FF:FF...)" },
          { id: "multicast", label: "Multicast (01:00:5E...)" },
        ].map((o) => (
          <button key={o.id} type="button" onClick={() => setDestType(o.id as typeof destType)} className={`px-2.5 py-1 rounded font-bold ${destType === o.id ? "bg-cyan-400 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
            {o.label}
          </button>
        ))}
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-cyan-200">{outcomes[destType]}</div>
    </div>
  );
}

export function Layer2PacketVisualizer() {
  const [hop, setHop] = useState(0);
  const hops = [
    "Hop 1 (PC-A → SW-ACCESS-01): Src MAC = AA:11, Dst MAC = BB:22 | Src IP = 10.10.1.10, Dst IP = 10.10.1.20 (L2 & L3 headers untouched).",
    "Hop 2 (SW-ACCESS-01 → SW-DIST-01): Src MAC = AA:11, Dst MAC = BB:22 | Src IP = 10.10.1.10, Dst IP = 10.10.1.20 (Switches NEVER rewrite L2 MACs).",
    "Hop 3 (SW-DIST-01 → SW-ACCESS-02 → PC-B): Src MAC = AA:11, Dst MAC = BB:22 delivered to PC-B NIC with original FCS intact.",
  ];
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex items-center justify-between">
        <h3 className="text-base font-extrabold text-white">Multi-Switch End-to-End Frame Journey Visualizer</h3>
        <div className="flex gap-1">
          {hops.map((_, i) => (
            <button key={i} type="button" onClick={() => setHop(i)} className={`px-2.5 py-1 rounded font-bold ${hop === i ? "bg-indigo-400 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
              Hop {i + 1}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-indigo-200">{hops[hop]}</div>
    </div>
  );
}

export function EnterpriseSwitchingExplorer() {
  const [tier, setTier] = useState<"access" | "distribution" | "core">("access");
  const tiers = {
    access: "Access Layer (Catalyst 9200/9300): Connects endpoints, IP phones, and APs; provides PoE+, Port Security, DHCP Snooping, and VLAN edge assignment.",
    distribution: "Distribution Layer (Catalyst 9500): Aggregates access switches, enforces ACL policies, terminates Layer 2 broadcast domains via SVIs, and provides redundant uplinks.",
    core: "Core Layer (Catalyst 9600): High-speed, ultra-low-latency Layer 3 backbone switching packets rapidly between distribution blocks without packet manipulation.",
  };
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex items-center justify-between">
        <h3 className="text-base font-extrabold text-white">Enterprise Three-Tier Campus Switching Explorer</h3>
        <div className="flex gap-1">
          {(["access", "distribution", "core"] as const).map((t) => (
            <button key={t} type="button" onClick={() => setTier(t)} className={`px-2.5 py-1 rounded font-bold uppercase ${tier === t ? "bg-emerald-400 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
              {t}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-emerald-200">{tiers[tier]}</div>
    </div>
  );
}

export function CamAgingSimulator() {
  const [timer, setTimer] = useState(300);
  const [running, setRunning] = useState(false);

  useEffect(() => {
    if (!running) return;
    const id = setInterval(() => {
      setTimer((t) => (t > 15 ? t - 15 : 0));
    }, 600);
    return () => clearInterval(id);
  }, [running]);

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-extrabold text-white">CAM Aging Timer &amp; Flush Simulator (Default 300s)</h3>
        <div className="flex gap-1">
          <button type="button" onClick={() => setRunning(!running)} className="px-2.5 py-1 rounded bg-cyan-400 text-slate-950 font-bold">
            {running ? "Pause Clock" : "Fast-Forward Aging"}
          </button>
          <button type="button" onClick={() => setTimer(300)} className="px-2.5 py-1 rounded bg-slate-800 text-slate-200 font-bold">
            Refresh Frame (300s)
          </button>
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono">
        {timer > 0 ? (
          <span className="text-emerald-300">ACTIVE ENTRY: 00:1A:2B:CC:44:10 on Gi0/7 — Remaining TTL: {timer}s</span>
        ) : (
          <span className="text-rose-300">AGED OUT (0s): Entry evicted from CAM table — next frame to 00:1A:2B:CC:44:10 will trigger Unknown Unicast Flooding.</span>
        )}
      </div>
    </div>
  );
}

export function D2S1CompleteWorkbenchSuite() {
  return (
    <div className="space-y-4">
      <div className="rounded-2xl border border-cyan-500/40 bg-gradient-to-r from-cyan-950/40 to-slate-900 p-4 text-xs text-cyan-200 font-semibold">
        D2-S1 Switching Fundamentals Master Studio — 10 Interactive Layer 2 Simulators &amp; CAM Visualizers (Foundation for VLANs, Trunks, Inter-VLAN Routing, STP &amp; EtherChannel)
      </div>
      <SwitchSimulator />
      <MacLearningSimulator />
      <CamTableExplorer />
      <FrameForwardingVisualizer />
      <BroadcastExplorer />
      <UnknownUnicastSimulator />
      <SwitchDecisionEngine />
      <Layer2PacketVisualizer />
      <EnterpriseSwitchingExplorer />
      <CamAgingSimulator />
    </div>
  );
}
