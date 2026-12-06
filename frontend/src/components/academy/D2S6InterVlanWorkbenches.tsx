"use client";

import React, { useState } from "react";
import { Network, Route, Layers, ShieldAlert, ArrowRight, CheckCircle2, Cpu } from "lucide-react";

const VLANS = [
  { id: 10, name: "Engineering", subnet: "10.10.10.0/24", gw: "10.10.10.1", hostIp: "10.10.10.11" },
  { id: 20, name: "Sales", subnet: "10.10.20.0/24", gw: "10.10.20.1", hostIp: "10.10.20.11" },
  { id: 30, name: "Voice", subnet: "10.10.30.0/24", gw: "10.10.30.1", hostIp: "10.10.30.11" },
  { id: 40, name: "Guest", subnet: "10.10.40.0/24", gw: "10.10.40.1", hostIp: "10.10.40.11" },
  { id: 99, name: "Management", subnet: "10.10.99.0/24", gw: "10.10.99.1", hostIp: "10.10.99.11" },
];

export function InterVLANRoutingSimulator() {
  const [srcVlan, setSrcVlan] = useState(10);
  const [dstVlan, setDstVlan] = useState(20);
  const [routedEnabled, setRoutedEnabled] = useState(true);

  const src = VLANS.find((v) => v.id === srcVlan) || VLANS[0];
  const dst = VLANS.find((v) => v.id === dstVlan) || VLANS[1];
  const sameVlan = src.id === dst.id;
  const reachable = sameVlan || routedEnabled;

  return (
    <div className="rounded-xl border border-cyan-500/30 bg-slate-950/80 p-4 space-y-4">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <div className="flex items-center gap-2 text-xs font-mono font-bold text-cyan-300">
          <Route className="w-4 h-4" /> Inter-VLAN Routing Simulator (D2-S6)
        </div>
        <button
          onClick={() => setRoutedEnabled((v) => !v)}
          className={`px-3 py-1 rounded-lg text-xs font-bold border ${
            routedEnabled ? "bg-emerald-500/20 border-emerald-400/40 text-emerald-300" : "bg-rose-500/20 border-rose-400/40 text-rose-300"
          }`}
        >
          L3 Routing: {routedEnabled ? "ENABLED" : "DISABLED"}
        </button>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
        <label className="space-y-1">
          <span className="text-slate-400">Source VLAN / Host</span>
          <select value={srcVlan} onChange={(e) => setSrcVlan(Number(e.target.value))} className="w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-white">
            {VLANS.map((v) => <option key={v.id} value={v.id}>VLAN {v.id} ({v.name}) · {v.hostIp}</option>)}
          </select>
        </label>
        <label className="space-y-1">
          <span className="text-slate-400">Destination VLAN / Host</span>
          <select value={dstVlan} onChange={(e) => setDstVlan(Number(e.target.value))} className="w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 text-white">
            {VLANS.map((v) => <option key={v.id} value={v.id}>VLAN {v.id} ({v.name}) · {v.hostIp}</option>)}
          </select>
        </label>
      </div>
      <div className={`rounded-lg border p-3 text-xs ${reachable ? "border-emerald-500/30 bg-emerald-950/20 text-emerald-200" : "border-amber-500/30 bg-amber-950/20 text-amber-200"}`}>
        {sameVlan
          ? `Intra-VLAN L2 Switched: ${src.hostIp} -> ${dst.hostIp} stays inside VLAN ${src.id} broadcast domain.`
          : reachable
          ? `Inter-VLAN Routed via Gateway ${src.gw}: ${src.hostIp} (VLAN ${src.id}) -> Gateway -> ${dst.hostIp} (VLAN ${dst.id}).`
          : `Blocked at L2 Boundary: VLAN ${src.id} and VLAN ${dst.id} cannot communicate without an active Layer 3 gateway.`}
      </div>
    </div>
  );
}

export function RouterOnAStickVisualizer() {
  const [subifId, setSubifId] = useState(10);
  const v = VLANS.find((x) => x.id === subifId) || VLANS[0];
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-3 text-xs">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <span className="font-mono font-bold text-emerald-300 flex items-center gap-1.5"><Network className="w-4 h-4" /> Router-on-a-Stick Visualizer</span>
        <div className="flex gap-1.5 flex-wrap">
          {VLANS.map((item) => (
            <button key={item.id} onClick={() => setSubifId(item.id)} className={`px-2.5 py-1 rounded font-mono ${subifId === item.id ? "bg-emerald-500 text-slate-950 font-bold" : "bg-slate-800 text-slate-300"}`}>
              .{item.id}
            </button>
          ))}
        </div>
      </div>
      <pre className="rounded-lg bg-slate-900 border border-slate-800 p-3 font-mono text-[11px] text-cyan-300 overflow-x-auto">{`interface GigabitEthernet0/0/0.${v.id}
 description Gateway for ${v.name} (VLAN ${v.id})
 encapsulation dot1Q ${v.id}
 ip address ${v.gw} 255.255.255.0`}</pre>
    </div>
  );
}

export function SubinterfaceExplorer() {
  return <RouterOnAStickVisualizer />;
}

export function Dot1QRoutingAnalyzer() {
  const [nativeVlan, setNativeVlan] = useState(99);
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-3 text-xs">
      <div className="flex items-center justify-between">
        <span className="font-mono font-bold text-cyan-300">802.1Q Encapsulation & Native VLAN Analyzer</span>
        <select value={nativeVlan} onChange={(e) => setNativeVlan(Number(e.target.value))} className="bg-slate-900 border border-slate-700 rounded px-2 py-1 text-white">
          <option value={1}>Native VLAN 1 (Default - Avoid)</option>
          <option value={99}>Native VLAN 99 (Management/Native)</option>
          <option value={998}>Native VLAN 998 (Dedicated Unused)</option>
        </select>
      </div>
      <p className="text-slate-300">
        Tagged VLANs carry an 802.1Q header with VLAN ID; Native VLAN <span className="font-mono text-emerald-300">{nativeVlan}</span> is sent untagged across the trunk and must match on both ends.
      </p>
    </div>
  );
}

export function SVISimulator() {
  const [sviVlan, setSviVlan] = useState(10);
  const [ipRouting, setIpRouting] = useState(true);
  const [noShut, setNoShut] = useState(true);
  const [activePortInVlan, setActivePortInVlan] = useState(true);
  const v = VLANS.find((x) => x.id === sviVlan) || VLANS[0];
  const lineProtocolUp = noShut && activePortInVlan;

  return (
    <div className="rounded-xl border border-emerald-500/30 bg-slate-950/80 p-4 space-y-3 text-xs">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <span className="font-mono font-bold text-emerald-300 flex items-center gap-1.5"><Layers className="w-4 h-4" /> Layer 3 SVI Simulator</span>
        <div className="flex gap-2 flex-wrap">
          <button onClick={() => setIpRouting((x) => !x)} className={`px-2.5 py-1 rounded border font-mono ${ipRouting ? "border-emerald-500/40 text-emerald-300" : "border-rose-500/40 text-rose-300"}`}>
            ip routing: {ipRouting ? "ON" : "OFF"}
          </button>
          <button onClick={() => setNoShut((x) => !x)} className={`px-2.5 py-1 rounded border font-mono ${noShut ? "border-emerald-500/40 text-emerald-300" : "border-rose-500/40 text-rose-300"}`}>
            no shutdown: {noShut ? "ON" : "SHUT"}
          </button>
          <button onClick={() => setActivePortInVlan((x) => !x)} className={`px-2.5 py-1 rounded border font-mono ${activePortInVlan ? "border-emerald-500/40 text-emerald-300" : "border-amber-500/40 text-amber-300"}`}>
            Active VLAN Port: {activePortInVlan ? "YES" : "NO"}
          </button>
        </div>
      </div>
      <div className="flex gap-2">
        {VLANS.map((item) => (
          <button key={item.id} onClick={() => setSviVlan(item.id)} className={`px-2.5 py-1 rounded font-mono ${sviVlan === item.id ? "bg-cyan-500 text-slate-950 font-bold" : "bg-slate-800 text-slate-300"}`}>
            Vlan{item.id}
          </button>
        ))}
      </div>
      <div className="rounded-lg bg-slate-900 border border-slate-800 p-3 font-mono text-[11px] text-slate-200">
        Vlan{v.id} ({v.gw}/24) is <strong className={lineProtocolUp ? "text-emerald-400" : "text-amber-300"}>{lineProtocolUp ? "UP / UP" : "UP / DOWN"}</strong> · Routing Engine: <strong className={ipRouting ? "text-cyan-300" : "text-rose-300"}>{ipRouting ? "ACTIVE (CEF)" : "DISABLED"}</strong>
      </div>
    </div>
  );
}

export function VLANPacketJourneyExplorer() {
  const [step, setStep] = useState(1);
  const stages = [
    "1. Host A (10.10.10.11) ARPs for Default Gateway (10.10.10.1)",
    "2. Switch tags/forwards frame in VLAN 10 to Gateway interface",
    "3. Gateway strips VLAN 10 tag, performs RIB/CEF lookup for 10.10.20.11",
    "4. Gateway rewrites L2 Src/Dst MACs for VLAN 20 and delivers to Host B",
  ];
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-3 text-xs">
      <div className="flex items-center justify-between">
        <span className="font-mono font-bold text-cyan-300">VLAN Packet Journey Explorer</span>
        <button onClick={() => setStep((s) => (s % 4) + 1)} className="px-3 py-1 rounded bg-cyan-500 text-slate-950 font-bold inline-flex items-center gap-1">
          Next Hop <ArrowRight className="w-3.5 h-3.5" />
        </button>
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
        {stages.map((label, idx) => (
          <div key={label} className={`p-2.5 rounded-lg border ${step === idx + 1 ? "border-emerald-400 bg-emerald-950/30 text-emerald-200 font-semibold" : "border-slate-800 bg-slate-900/60 text-slate-400"}`}>
            {label}
          </div>
        ))}
      </div>
    </div>
  );
}

export function GatewayDecisionSimulator() {
  const [hostIp, setHostIp] = useState("10.10.10.11");
  const [gwIp, setGwIp] = useState("10.10.10.1");
  const valid = hostIp.startsWith("10.10.10.") && gwIp === "10.10.10.1";
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-3 text-xs">
      <div className="font-mono font-bold text-emerald-300">Default Gateway Decision Simulator</div>
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        <input value={hostIp} onChange={(e) => setHostIp(e.target.value)} className="rounded bg-slate-900 border border-slate-700 px-3 py-1.5 font-mono text-white" placeholder="Host IP" />
        <input value={gwIp} onChange={(e) => setGwIp(e.target.value)} className="rounded bg-slate-900 border border-slate-700 px-3 py-1.5 font-mono text-white" placeholder="Default Gateway" />
      </div>
      <div className={`p-2.5 rounded-lg border font-mono ${valid ? "border-emerald-500/40 text-emerald-300" : "border-rose-500/40 text-rose-300"}`}>
        {valid ? "Gateway reachable in local subnet 10.10.10.0/24 — off-subnet traffic forwarded cleanly." : "Gateway mismatch or out-of-subnet gateway detected — host cannot reach remote subnets."}
      </div>
    </div>
  );
}

export function Layer3SwitchExplorer() {
  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-2 text-xs">
      <div className="font-mono font-bold text-cyan-300 flex items-center gap-1.5"><Cpu className="w-4 h-4" /> Layer 3 Switch Architecture Explorer</div>
      <p className="text-slate-300">
        Multilayer switches combine VLAN switching with hardware CEF routing across SVIs (`interface Vlan10`, `interface Vlan20`), scaling campus inter-VLAN forwarding without single-link router bottlenecks.
      </p>
    </div>
  );
}

export function InterVLANTroubleshootingSimulator() {
  const [fault, setFault] = useState("wrong-gw");
  const fixes: Record<string, { symptom: string; cmd: string; fix: string }> = {
    "wrong-gw": { symptom: "Host cannot reach other subnets; local ping works", cmd: "show ip interface brief", fix: "Set host default gateway to the active SVI/subinterface IP in that VLAN." },
    "missing-subif": { symptom: "ROAS subinterface missing for VLAN 20", cmd: "show ip interface brief", fix: "Configure `interface Gi0/0/0.20` with `encapsulation dot1Q 20` and IP address." },
    "svi-down": { symptom: "SVI line protocol is down", cmd: "show vlan brief && show ip interface brief", fix: "Ensure `no shutdown` is set and at least one up port is assigned to the VLAN." },
  };
  const cur = fixes[fault] || fixes["wrong-gw"];
  return (
    <div className="rounded-xl border border-amber-500/30 bg-slate-950/80 p-4 space-y-3 text-xs">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <span className="font-mono font-bold text-amber-300 flex items-center gap-1.5"><ShieldAlert className="w-4 h-4" /> Inter-VLAN Troubleshooting Simulator</span>
        <select value={fault} onChange={(e) => setFault(e.target.value)} className="bg-slate-900 border border-slate-700 rounded px-2.5 py-1 text-white">
          <option value="wrong-gw">Lab 11: Wrong Default Gateway</option>
          <option value="missing-subif">Lab 12: Missing Subinterface</option>
          <option value="svi-down">Lab 15: SVI Down / Inactive VLAN</option>
        </select>
      </div>
      <div className="text-slate-300"><strong>Symptom:</strong> {cur.symptom}</div>
      <div className="font-mono text-cyan-300"><strong>Verify:</strong> {cur.cmd}</div>
      <div className="text-emerald-300 flex items-center gap-1.5"><CheckCircle2 className="w-4 h-4 shrink-0" /> <strong>Resolution:</strong> {cur.fix}</div>
    </div>
  );
}

export function EnterpriseVLANRoutingDesigner() {
  return (
    <div className="rounded-xl border border-emerald-500/30 bg-slate-950/80 p-4 space-y-3 text-xs">
      <div className="font-mono font-bold text-emerald-300">Enterprise VLAN Routing Designer (Campus Multi-VLAN)</div>
      <div className="grid grid-cols-1 sm:grid-cols-5 gap-2">
        {VLANS.map((v) => (
          <div key={v.id} className="rounded-lg border border-slate-800 bg-slate-900/80 p-2.5">
            <div className="font-mono font-bold text-cyan-300">VLAN {v.id}</div>
            <div className="text-white font-semibold">{v.name}</div>
            <div className="font-mono text-[10px] text-slate-400">{v.subnet}</div>
            <div className="font-mono text-[10px] text-emerald-300">GW {v.gw}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
