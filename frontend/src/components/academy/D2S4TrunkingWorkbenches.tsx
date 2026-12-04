"use client";
import React, { useState } from "react";

function Card({ badge, title, children }: { badge: string; title: string; children: React.ReactNode }) {
  return (
    <div className="rounded-xl border border-slate-700/80 bg-slate-900/90 p-5 text-slate-100 shadow-lg">
      <span className="rounded bg-cyan-500/20 px-2 py-0.5 text-xs font-semibold text-cyan-300">{badge}</span>
      <h3 className="mt-1 mb-3 text-lg font-bold">{title}</h3>
      {children}
    </div>
  );
}

export function Frame8021QVisualizer() {
  const [vid, setVid] = useState(20);
  const [pcp, setPcp] = useState(5);
  const tci = (((pcp & 7) << 13) | (vid & 4095)).toString(16).toUpperCase().padStart(4, "0");
  return (
    <Card badge="D2-S4 WORKBENCH 1" title="802.1Q Frame Visualizer (1522B Baby Giant)">
      <div className="mb-3 grid grid-cols-2 gap-3 text-xs">
        <label>VLAN ID (1-4094)<input type="number" min={1} max={4094} value={vid} onChange={(e) => setVid(Math.min(4094, Math.max(1, Number(e.target.value) || 1)))} className="mt-1 w-full rounded border border-slate-700 bg-slate-950 p-1.5 font-mono text-cyan-300" /></label>
        <label>PCP CoS (0-7)<input type="number" min={0} max={7} value={pcp} onChange={(e) => setPcp(Math.min(7, Math.max(0, Number(e.target.value) || 0)))} className="mt-1 w-full rounded border border-slate-700 bg-slate-950 p-1.5 font-mono text-amber-300" /></label>
      </div>
      <div className="grid grid-cols-4 gap-2 font-mono text-xs text-center">
        <div className="rounded border border-cyan-500 bg-cyan-950/60 p-2">TPID: 0x8100</div>
        <div className="rounded border border-amber-500 bg-amber-950/60 p-2">TCI: 0x{tci}</div>
        <div className="rounded border border-slate-700 bg-slate-800 p-2">VID: {vid}</div>
        <div className="rounded border border-emerald-500 bg-emerald-950/60 p-2">FCS: Recalculated</div>
      </div>
    </Card>
  );
}

export function TrunkLinkSimulator() {
  const [m1, setM1] = useState("trunk");
  const [m2, setM2] = useState("trunk");
  const [noneg, setNoneg] = useState(true);
  const ok = (m1 === "trunk" && m2 === "trunk") || (!noneg && ((m1 === "trunk" && m2.startsWith("dynamic")) || (m2 === "trunk" && m1.startsWith("dynamic")) || m1 === "dynamic desirable" || m2 === "dynamic desirable"));
  return (
    <Card badge="D2-S4 WORKBENCH 2" title="Trunk Link Negotiation Simulator">
      <div className="grid grid-cols-3 gap-2 text-xs">
        <select value={m1} onChange={(e) => setM1(e.target.value)} className="rounded border border-slate-700 bg-slate-950 p-2"><option value="trunk">SW1: trunk</option><option value="dynamic desirable">SW1: dynamic desirable</option><option value="dynamic auto">SW1: dynamic auto</option><option value="access">SW1: access</option></select>
        <select value={m2} onChange={(e) => setM2(e.target.value)} className="rounded border border-slate-700 bg-slate-950 p-2"><option value="trunk">SW2: trunk</option><option value="dynamic desirable">SW2: dynamic desirable</option><option value="dynamic auto">SW2: dynamic auto</option><option value="access">SW2: access</option></select>
        <label className="flex items-center gap-2"><input type="checkbox" checked={noneg} onChange={(e) => setNoneg(e.target.checked)} />nonegotiate</label>
      </div>
      <div className={`mt-3 rounded border p-2.5 font-mono text-xs ${ok ? "border-emerald-500/40 bg-emerald-950/30 text-emerald-200" : "border-rose-500/40 bg-rose-950/30 text-rose-200"}`}>
        Status: {ok ? "TRUNKING (802.1Q ACTIVE)" : "BROKEN / ACCESS FALLBACK (NO TRUNK)"}
      </div>
    </Card>
  );
}

export function TaggedFrameExplorer() {
  const [hop, setHop] = useState(0);
  const steps = ["1. Ingress Access (Untagged 1518B)", "2. Egress Trunk (Tagged 0x8100 1522B + New FCS)", "3. Transit Dist Trunk (Tagged 0x8100)", "4. Egress Access (Tag Stripped 1518B + New FCS)"];
  return (
    <Card badge="D2-S4 WORKBENCH 3" title="Tagged Frame Journey Explorer">
      <div className="flex flex-wrap gap-2 mb-3">{steps.map((_, i) => <button key={i} onClick={() => setHop(i)} className={`rounded px-3 py-1 text-xs ${hop === i ? "bg-cyan-600" : "bg-slate-800"}`}>Hop {i + 1}</button>)}</div>
      <div className="rounded border border-slate-700 bg-slate-950 p-3 font-mono text-xs text-cyan-200">{steps[hop]}</div>
    </Card>
  );
}

export function NativeVlanAnalyzer() {
  const [n1, setN1] = useState(998);
  const [n2, setN2] = useState(998);
  return (
    <Card badge="D2-S4 WORKBENCH 4" title="Native VLAN & PVID Mismatch Analyzer">
      <div className="grid grid-cols-2 gap-3 text-xs">
        <select value={n1} onChange={(e) => setN1(Number(e.target.value))} className="rounded border border-slate-700 bg-slate-950 p-2"><option value={1}>SW1 Native: 1</option><option value={998}>SW1 Native: 998</option></select>
        <select value={n2} onChange={(e) => setN2(Number(e.target.value))} className="rounded border border-slate-700 bg-slate-950 p-2"><option value={1}>SW2 Native: 1</option><option value={998}>SW2 Native: 998</option></select>
      </div>
      <div className={`mt-3 rounded border p-2.5 font-mono text-xs ${n1 === n2 ? "border-emerald-500/40 bg-emerald-950/30 text-emerald-200" : "border-rose-500/40 bg-rose-950/30 text-rose-200"}`}>
        {n1 === n2 ? `MATCHED: Native VLAN ${n1}` : `%CDP-4-NATIVE_VLAN_MISMATCH (${n1} vs ${n2}) -> STP PVID_Inc BLOCKING`}
      </div>
    </Card>
  );
}

export function VlanTransportVisualizer() {
  const [a, setA] = useState(true);
  const [b, setB] = useState(true);
  const [c, setC] = useState(true);
  return (
    <Card badge="D2-S4 WORKBENCH 5" title="VLAN Transport 3-Gate Visualizer">
      <div className="space-y-1.5 text-xs">
        <label className="flex items-center gap-2"><input type="checkbox" checked={a} onChange={(e) => setA(e.target.checked)} />Allowed on Trunk</label>
        <label className="flex items-center gap-2"><input type="checkbox" checked={b} onChange={(e) => setB(e.target.checked)} />Exists & Active in Local VLAN DB</label>
        <label className="flex items-center gap-2"><input type="checkbox" checked={c} onChange={(e) => setC(e.target.checked)} />STP Forwarding State</label>
      </div>
      <div className={`mt-3 rounded border p-2.5 font-mono text-xs ${a && b && c ? "border-emerald-500/40 text-emerald-300" : "border-rose-500/40 text-rose-300"}`}>
        {a && b && c ? "PASS: End-to-end VLAN transport active." : "DROP: Blocked at failed gate."}
      </div>
    </Card>
  );
}

export function TrunkVerificationExplorer() {
  const [tab, setTab] = useState<"trunk" | "sw" | "vlan">("trunk");
  const out = {
    trunk: "Port Gi0/1 | Mode: on | Encap: 802.1q | Status: trunking | Native vlan: 998 | Allowed: 10,20,30,99,998",
    sw: "Name: Gi0/1 | Admin Mode: trunk | Operational Mode: trunk | Negotiation: Off | Native VLAN: 998",
    vlan: "10 ENGINEERING active | 20 FINANCE active | 30 VOICE active | 99 MANAGEMENT active | 998 NATIVE_UNUSED active",
  };
  return (
    <Card badge="D2-S4 WORKBENCH 6" title="Trunk Verification Explorer">
      <div className="mb-2 flex gap-2 text-xs">
        <button onClick={() => setTab("trunk")} className="rounded bg-slate-800 px-2.5 py-1 font-mono">show int trunk</button>
        <button onClick={() => setTab("sw")} className="rounded bg-slate-800 px-2.5 py-1 font-mono">show int switchport</button>
        <button onClick={() => setTab("vlan")} className="rounded bg-slate-800 px-2.5 py-1 font-mono">show vlan brief</button>
      </div>
      <pre className="rounded border border-slate-700 bg-slate-950 p-3 font-mono text-xs text-emerald-300 whitespace-pre-wrap">{out[tab]}</pre>
    </Card>
  );
}

export function AllowedVlanSimulator() {
  const [list, setList] = useState([10, 20, 30, 99, 998]);
  const [v, setV] = useState(40);
  return (
    <Card badge="D2-S4 WORKBENCH 7" title="Allowed VLAN List Simulator">
      <div className="flex flex-wrap gap-2 text-xs">
        <input type="number" value={v} onChange={(e) => setV(Number(e.target.value) || 10)} className="w-20 rounded border border-slate-700 bg-slate-950 p-1.5 font-mono" />
        <button onClick={() => setList(Array.from(new Set([...list, v])).sort((x, y) => x - y))} className="rounded bg-emerald-600 px-3 py-1 font-mono">allowed vlan add {v}</button>
        <button onClick={() => setList([v])} className="rounded bg-rose-600 px-3 py-1 font-mono">allowed vlan {v} (Overwrite!)</button>
      </div>
      <div className="mt-3 rounded border border-slate-700 bg-slate-950 p-2.5 font-mono text-xs text-cyan-200">Allowed VLANs: {list.join(",")}</div>
    </Card>
  );
}

export function EnterpriseTrunkDesigner() {
  return (
    <Card badge="D2-S4 WORKBENCH 8" title="Enterprise Trunk Designer">
      <pre className="rounded border border-slate-700 bg-slate-950 p-3 font-mono text-xs text-emerald-300">{`vlan 998\n name NATIVE_UNUSED\ninterface GigabitEthernet0/1\n switchport trunk encapsulation dot1q\n switchport mode trunk\n switchport trunk native vlan 998\n switchport trunk allowed vlan 10,20,30,99,998\n switchport nonegotiate`}</pre>
    </Card>
  );
}

export function MultiSwitchTrafficExplorer() {
  const [vlan, setVlan] = useState(10);
  return (
    <Card badge="D2-S4 WORKBENCH 9" title="Multi-Switch Traffic Explorer">
      <div className="mb-2 flex gap-2 text-xs">{[10, 20, 30].map((x) => <button key={x} onClick={() => setVlan(x)} className={`rounded px-3 py-1 font-mono ${vlan === x ? "bg-cyan-600" : "bg-slate-800"}`}>VLAN {x}</button>)}</div>
      <p className="rounded border border-slate-700 bg-slate-950 p-3 text-xs text-slate-300">Frames from SW1 VLAN {vlan} cross trunks tagged with VID={vlan} and flood only to VLAN {vlan} ports on SW2.</p>
    </Card>
  );
}

export function TrunkTroubleshootingSimulator() {
  const [fix, setFix] = useState(false);
  return (
    <Card badge="D2-S4 WORKBENCH 10" title="Trunk Troubleshooting Simulator">
      <p className="text-xs text-amber-300">Fault: SW1 Gi0/1 has `mode trunk` + `nonegotiate`; SW2 Gi0/1 has `dynamic auto`.</p>
      <button onClick={() => setFix(true)} className="mt-2 rounded bg-emerald-600 px-3 py-1 text-xs font-semibold">Show NOC Resolution</button>
      {fix && <p className="mt-2 font-mono text-xs text-emerald-300">Apply `switchport mode trunk` and `switchport nonegotiate` on SW2 Gi0/1.</p>}
    </Card>
  );
}
