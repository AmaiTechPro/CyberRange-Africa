"use client";
import React, { useState } from "react";

type DtpMode = "trunk" | "dynamic desirable" | "dynamic auto" | "access";

function Card({ badge, title, children }: { badge: string; title: string; children: React.ReactNode }) {
  return (
    <div className="rounded-xl border border-slate-700/80 bg-slate-900/90 p-5 text-slate-100 shadow-lg">
      <span className="rounded bg-emerald-500/20 px-2 py-0.5 text-xs font-semibold text-emerald-300">{badge}</span>
      <h3 className="mt-1 mb-3 text-lg font-bold">{title}</h3>
      {children}
    </div>
  );
}

function evaluateDtp(m1: DtpMode, ng1: boolean, m2: DtpMode, ng2: boolean) {
  if (m1 === "access" && m2 === "access") return { ok: false, state: "STATIC ACCESS (BOTH ENDS)", reason: "Both ports are locked to access mode; DTP does not form a trunk." };
  if ((m1 === "access" && m2 === "trunk") || (m1 === "trunk" && m2 === "access")) return { ok: false, state: "BROKEN MISMATCH (TRUNK vs ACCESS)", reason: "One side sends 802.1Q tagged frames while the peer expects untagged access frames." };
  if (m1 === "access" || m2 === "access") return { ok: false, state: "STATIC ACCESS FALLBACK", reason: "Access mode refuses DTP trunk negotiation; dynamic peer settles into access." };
  if (m1 === "trunk" && m2 === "trunk") return { ok: true, state: "802.1Q TRUNK ACTIVE (STATIC)", reason: "Both sides are unconditionally set to trunk mode." };
  if (m1 === "trunk" && ng1 && m2.startsWith("dynamic")) return { ok: false, state: "FAILED NEGOTIATION (NONEGOTIATE TRAP)", reason: "SW1 suppressed DTP frames with nonegotiate, so SW2 dynamic mode never hears DTP and stays access." };
  if (m2 === "trunk" && ng2 && m1.startsWith("dynamic")) return { ok: false, state: "FAILED NEGOTIATION (NONEGOTIATE TRAP)", reason: "SW2 suppressed DTP frames with nonegotiate, so SW1 dynamic mode never hears DTP and stays access." };
  if (m1 === "dynamic auto" && m2 === "dynamic auto") return { ok: false, state: "ACCESS FALLBACK (AUTO / AUTO)", reason: "Both ports are passive listeners; neither initiates DTP negotiation." };
  return { ok: true, state: "802.1Q TRUNK NEGOTIATED", reason: "Active DTP initiator converted compatible neighbor into operational 802.1Q trunk." };
}

export function DTPNegotiationSimulator() {
  const [m1, setM1] = useState<DtpMode>("dynamic auto");
  const [m2, setM2] = useState<DtpMode>("dynamic auto");
  const [ng1, setNg1] = useState(false);
  const [ng2, setNg2] = useState(false);
  const res = evaluateDtp(m1, ng1, m2, ng2);
  return (
    <Card badge="D2-S5 WORKBENCH 1" title="DTP Negotiation Simulator">
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs mb-3">
        <div className="rounded border border-slate-800 bg-slate-950 p-3">
          <div className="font-semibold text-slate-300 mb-1">SW1 (Gi0/1)</div>
          <select value={m1} onChange={(e) => setM1(e.target.value as DtpMode)} className="w-full rounded border border-slate-700 bg-slate-900 p-1.5">
            <option value="trunk">switchport mode trunk</option>
            <option value="dynamic desirable">switchport mode dynamic desirable</option>
            <option value="dynamic auto">switchport mode dynamic auto</option>
            <option value="access">switchport mode access</option>
          </select>
          <label className="mt-2 flex items-center gap-2 text-slate-400"><input type="checkbox" checked={ng1} onChange={(e) => setNg1(e.target.checked)} />switchport nonegotiate</label>
        </div>
        <div className="rounded border border-slate-800 bg-slate-950 p-3">
          <div className="font-semibold text-slate-300 mb-1">SW2 (Gi0/1)</div>
          <select value={m2} onChange={(e) => setM2(e.target.value as DtpMode)} className="w-full rounded border border-slate-700 bg-slate-900 p-1.5">
            <option value="trunk">switchport mode trunk</option>
            <option value="dynamic desirable">switchport mode dynamic desirable</option>
            <option value="dynamic auto">switchport mode dynamic auto</option>
            <option value="access">switchport mode access</option>
          </select>
          <label className="mt-2 flex items-center gap-2 text-slate-400"><input type="checkbox" checked={ng2} onChange={(e) => setNg2(e.target.checked)} />switchport nonegotiate</label>
        </div>
      </div>
      <div className={`rounded border p-3 font-mono text-xs ${res.ok ? "border-emerald-500/40 bg-emerald-950/30 text-emerald-200" : "border-rose-500/40 bg-rose-950/30 text-rose-200"}`}>
        <div className="font-bold">{res.state}</div>
        <div className="mt-1 text-[11px] opacity-90">{res.reason}</div>
      </div>
    </Card>
  );
}

export function ModeCompatibilityMatrixExplorer() {
  const modes: DtpMode[] = ["trunk", "dynamic desirable", "dynamic auto", "access"];
  return (
    <Card badge="D2-S5 WORKBENCH 2" title="Mode Compatibility Matrix Explorer">
      <div className="overflow-x-auto text-xs font-mono">
        <table className="w-full border-collapse border border-slate-800">
          <thead>
            <tr className="bg-slate-950 text-slate-300">
              <th className="border border-slate-800 p-2 text-left">SW1 \ SW2</th>
              {modes.map((m) => <th key={m} className="border border-slate-800 p-2">{m}</th>)}
            </tr>
          </thead>
          <tbody>
            {modes.map((r) => (
              <tr key={r}>
                <td className="border border-slate-800 bg-slate-950 p-2 font-bold text-slate-200">{r}</td>
                {modes.map((c) => {
                  const out = evaluateDtp(r, false, c, false);
                  return (
                    <td key={c} className={`border border-slate-800 p-2 text-center ${out.ok ? "bg-emerald-950/30 text-emerald-300" : "bg-rose-950/20 text-rose-300"}`}>
                      {out.ok ? "TRUNK" : r === "trunk" || c === "trunk" ? "MISMATCH" : "ACCESS"}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}

export function TrunkNegotiationVisualizer() {
  const [step, setStep] = useState(0);
  const stages = [
    "T+0s: Link up -> SW1 (dynamic desirable) sends DTP frame to 01-00-0C-CC-CC-CC.",
    "T+1s: SW2 (dynamic auto) receives DTP TLV (Status: Desirable, Type: 802.1Q).",
    "T+2s: Both ports transition Operational Mode -> trunk (802.1Q) and notify STP.",
    "T+30s: Periodic DTP keepalive hello transmitted (Hold timer = 300s).",
  ];
  return (
    <Card badge="D2-S5 WORKBENCH 3" title="Trunk Negotiation Visualizer">
      <div className="flex flex-wrap gap-2 mb-3">
        {stages.map((_, i) => <button key={i} onClick={() => setStep(i)} className={`rounded px-3 py-1 text-xs ${step === i ? "bg-emerald-600 text-white" : "bg-slate-800 text-slate-300"}`}>Stage {i + 1}</button>)}
      </div>
      <div className="rounded border border-slate-800 bg-slate-950 p-3 font-mono text-xs text-emerald-200">{stages[step]}</div>
    </Card>
  );
}

export function DTPPacketAnalyzer() {
  return (
    <Card badge="D2-S5 WORKBENCH 4" title="DTP Packet Analyzer (01-00-0C-CC-CC-CC)">
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 font-mono text-xs text-center">
        <div className="rounded border border-emerald-500/40 bg-emerald-950/30 p-2">Dest MAC: 01-00-0C-CC-CC-CC</div>
        <div className="rounded border border-slate-700 bg-slate-950 p-2">Domain TLV: VTP Domain</div>
        <div className="rounded border border-cyan-500/40 bg-cyan-950/30 p-2">Status TLV: Desirable/Auto</div>
        <div className="rounded border border-amber-500/40 bg-amber-950/30 p-2">Type TLV: 802.1Q (0xA5)</div>
      </div>
    </Card>
  );
}

export function SwitchPortStateExplorer() {
  const [admin, setAdmin] = useState<"trunk" | "dynamic desirable" | "dynamic auto" | "access">("trunk");
  const neg = admin === "trunk" || admin === "access" ? "Off (with nonegotiate)" : "On (DTP Active)";
  return (
    <Card badge="D2-S5 WORKBENCH 5" title="Switch Port State Explorer">
      <div className="flex flex-wrap gap-2 mb-3 text-xs">
        {(["trunk", "dynamic desirable", "dynamic auto", "access"] as const).map((m) => (
          <button key={m} onClick={() => setAdmin(m)} className={`rounded px-2.5 py-1 ${admin === m ? "bg-emerald-600" : "bg-slate-800"}`}>{m}</button>
        ))}
      </div>
      <pre className="rounded border border-slate-800 bg-slate-950 p-3 font-mono text-xs text-slate-200">
{`Name: Gi0/1
Switchport: Enabled
Administrative Mode: ${admin}
Operational Mode: ${admin === "access" ? "static access" : "trunk"}
Negotiation of Trunking: ${neg}`}
      </pre>
    </Card>
  );
}

export function TrunkFormationSimulator() {
  return (
    <Card badge="D2-S5 WORKBENCH 6" title="Trunk Formation Simulator">
      <p className="text-xs text-slate-300 font-mono">
        Rule: At least ONE side must actively initiate DTP (`dynamic desirable` or `trunk` without `nonegotiate`), and NEITHER side may be `access`.
      </p>
    </Card>
  );
}

export function EnterpriseDTPPlanner() {
  return (
    <Card badge="D2-S5 WORKBENCH 7" title="Enterprise DTP Planner (Zero-Trust Hardening)">
      <pre className="rounded border border-emerald-500/30 bg-slate-950 p-3 font-mono text-xs text-emerald-200">
{`! Uplink Trunk Template (Disable DTP)
interface range GigabitEthernet0/1 - 2
 switchport trunk encapsulation dot1q
 switchport mode trunk
 switchport trunk native vlan 998
 switchport trunk allowed vlan 10,20,30,998
 switchport nonegotiate

! Edge Access Template (Block Switch Spoofing)
interface range GigabitEthernet0/3 - 24
 switchport mode access
 switchport access vlan 10
 spanning-tree portfast
 spanning-tree bpduguard enable`}
      </pre>
    </Card>
  );
}

export function DTPTroubleshootingSimulator() {
  const [ticket, setTicket] = useState(0);
  const tickets = [
    { name: "Ticket 1: Auto / Auto Access Fallback", fix: "Configure `switchport mode trunk` + `switchport nonegotiate` on both switches." },
    { name: "Ticket 2: Trunk + nonegotiate vs Dynamic Auto", fix: "Remote side is `dynamic auto` and hears zero DTP frames; set remote end to static `switchport mode trunk` + `switchport nonegotiate`." },
    { name: "Ticket 3: Rogue Switch Spoofing Alert", fix: "Convert user edge port to `switchport mode access` to disable DTP negotiation immediately." },
  ];
  return (
    <Card badge="D2-S5 WORKBENCH 8" title="DTP Troubleshooting Simulator">
      <div className="flex flex-wrap gap-2 mb-3">
        {tickets.map((t, i) => <button key={i} onClick={() => setTicket(i)} className={`rounded px-2.5 py-1 text-xs ${ticket === i ? "bg-emerald-600" : "bg-slate-800"}`}>{t.name}</button>)}
      </div>
      <div className="rounded border border-slate-800 bg-slate-950 p-3 font-mono text-xs text-amber-200">{tickets[ticket].fix}</div>
    </Card>
  );
}
