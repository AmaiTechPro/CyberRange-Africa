"use client";

import React, { useMemo, useState } from "react";
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Cpu,
  Layers,
  Lock,
  Network,
  Phone,
  Play,
  RefreshCw,
  Server,
  Shield,
  ShieldAlert,
  Terminal,
  Wrench,
} from "lucide-react";

type ToolId =
  | "VLAN_EXPLORER"
  | "BROADCAST_VISUALIZER"
  | "SEGMENTATION_SIM"
  | "ACCESS_PORT_SIM"
  | "ENTERPRISE_PLANNER"
  | "MEMBERSHIP_EXPLORER"
  | "TRAFFIC_ANIMATOR"
  | "SEGMENTATION_DESIGNER"
  | "SECURITY_ANALYZER"
  | "TROUBLESHOOT_SIM";

const TOOLS: Array<{ id: ToolId; label: string; tag: string }> = [
  { id: "VLAN_EXPLORER", label: "VLAN Explorer", tag: "802.1Q & IDs" },
  { id: "BROADCAST_VISUALIZER", label: "Broadcast Domain Visualizer", tag: "Containment" },
  { id: "SEGMENTATION_SIM", label: "VLAN Segmentation Simulator", tag: "Multi-VLAN" },
  { id: "ACCESS_PORT_SIM", label: "Access Port Simulator", tag: "Data + Voice" },
  { id: "ENTERPRISE_PLANNER", label: "Enterprise VLAN Planner", tag: "6-Dept Matrix" },
  { id: "MEMBERSHIP_EXPLORER", label: "VLAN Membership Explorer", tag: "IOS Switchport" },
  { id: "TRAFFIC_ANIMATOR", label: "Traffic Segmentation Visualizer", tag: "Frame Flow" },
  { id: "SEGMENTATION_DESIGNER", label: "Network Segmentation Designer", tag: "Architect" },
  { id: "SECURITY_ANALYZER", label: "VLAN Security Analyzer", tag: "Hopping Audit" },
  { id: "TROUBLESHOOT_SIM", label: "VLAN Troubleshooting Simulator", tag: "Break-Fix NOC" },
];

export function VlanExplorer() {
  const [vlanId, setVlanId] = useState<number>(10);

  const classification = useMemo(() => {
    if (vlanId === 0 || vlanId === 4095) {
      return {
        range: "Reserved (0 / 4095)",
        storage: "System Reserved — Not User Configurable",
        vtp: "N/A",
        color: "text-rose-300 border-rose-500/40 bg-rose-950/25",
        notes: "VLAN 0 identifies 802.1p priority-tagged frames; VLAN 4095 is reserved by IEEE 802.1Q.",
      };
    }
    if (vlanId === 1) {
      return {
        range: "Cisco Default VLAN (1)",
        storage: "flash:vlan.dat (Built-in)",
        vtp: "VTP v1 / v2 / v3",
        color: "text-amber-300 border-amber-500/40 bg-amber-950/25",
        notes: "Factory default on all ports and default Native VLAN. Cannot be deleted or renamed.",
      };
    }
    if (vlanId >= 1002 && vlanId <= 1005) {
      return {
        range: "Legacy Token Ring / FDDI Reserved (1002–1005)",
        storage: "flash:vlan.dat (Built-in)",
        vtp: "VTP v1 / v2 / v3",
        color: "text-amber-300 border-amber-500/40 bg-amber-950/25",
        notes: "Pre-created for legacy media compatibility. Cannot be deleted.",
      };
    }
    if (vlanId >= 2 && vlanId <= 1001) {
      return {
        range: "Normal Range VLAN (2–1001)",
        storage: "flash:vlan.dat (Survives erase startup-config)",
        vtp: "Propagated by VTP v1 / v2 / v3",
        color: "text-emerald-300 border-emerald-500/40 bg-emerald-950/25",
        notes: "Standard enterprise VLAN range. Always assign descriptive uppercase names (up to 32 chars).",
      };
    }
    return {
      range: "Extended Range VLAN (1006–4094)",
      storage: "running-config (NVRAM when saved)",
      vtp: "Requires VTP Transparent / Off or VTPv3",
      color: "text-cyan-300 border-cyan-500/40 bg-cyan-950/25",
      notes: "Used in large campus or service-provider environments requiring >1,000 VLANs.",
    };
  }, [vlanId]);

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-sm font-bold text-white flex items-center gap-2">
          <Layers className="w-4 h-4 text-emerald-400" /> IEEE 802.1Q 12-Bit VLAN ID Explorer (0–4095)
        </h3>
        <div className="flex flex-wrap gap-1.5">
          {[0, 1, 10, 99, 150, 999, 1002, 2050, 4095].map((preset) => (
            <button
              key={preset}
              type="button"
              onClick={() => setVlanId(preset)}
              className={`px-2 py-1 rounded text-[11px] font-mono border transition ${
                vlanId === preset
                  ? "bg-emerald-500 text-slate-950 border-emerald-400 font-bold"
                  : "bg-slate-950 text-slate-300 border-slate-800 hover:border-slate-600"
              }`}
            >
              VID {preset}
            </button>
          ))}
        </div>
      </div>

      <div className="flex items-center gap-3">
        <label className="text-xs text-slate-300 font-semibold">Inspect VLAN ID:</label>
        <input
          type="number"
          min={0}
          max={4095}
          value={vlanId}
          onChange={(e) => setVlanId(Math.max(0, Math.min(4095, Number(e.target.value) || 0)))}
          className="w-28 rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs font-mono text-white"
        />
        <span className="text-xs font-mono text-cyan-300">
          12-Bit Binary: {vlanId.toString(2).padStart(12, "0")}
        </span>
      </div>

      <div className={`rounded-xl border p-4 space-y-2 text-xs ${classification.color}`}>
        <div className="font-extrabold text-sm">{classification.range}</div>
        <div>
          <strong>Storage Location:</strong> {classification.storage}
        </div>
        <div>
          <strong>VTP Requirement:</strong> {classification.vtp}
        </div>
        <p className="text-slate-200">{classification.notes}</p>
      </div>
    </div>
  );
}

export function BroadcastDomainVisualizer() {
  const [segmented, setSegmented] = useState(true);
  const [senderVlan, setSenderVlan] = useState<number>(10);

  const ports = [
    { port: "Fa0/1", host: "HR-PC1", vlan: 10 },
    { port: "Fa0/2", host: "HR-PC2", vlan: 10 },
    { port: "Fa0/3", host: "FIN-PC1", vlan: 20 },
    { port: "Fa0/4", host: "FIN-PC2", vlan: 20 },
    { port: "Fa0/5", host: "IT-ADMIN", vlan: 30 },
    { port: "Fa0/6", host: "GUEST-1", vlan: 90 },
  ];

  const activeBroadcastDomains = segmented ? 4 : 1;

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-sm font-bold text-white flex items-center gap-2">
          <Activity className="w-4 h-4 text-cyan-400" /> Single Broadcast Domain vs. Multiple VLAN Containment
        </h3>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setSegmented(false)}
            className={`px-3 py-1.5 rounded-lg text-xs font-bold border ${
              !segmented ? "bg-rose-500 text-slate-950 border-rose-400" : "bg-slate-950 text-slate-300 border-slate-800"
            }`}
          >
            Flat Switch (VLAN 1 Only)
          </button>
          <button
            type="button"
            onClick={() => setSegmented(true)}
            className={`px-3 py-1.5 rounded-lg text-xs font-bold border ${
              segmented ? "bg-emerald-500 text-slate-950 border-emerald-400" : "bg-slate-950 text-slate-300 border-slate-800"
            }`}
          >
            Multi-VLAN Segmented (4 VLANs)
          </button>
        </div>
      </div>

      <div className="grid sm:grid-cols-3 gap-3 text-xs">
        <div className="rounded-xl border border-slate-800 bg-slate-950 p-3">
          <div className="text-slate-400">Collision Domains</div>
          <div className="text-lg font-extrabold text-cyan-300">6 (1 per switch port)</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-950 p-3">
          <div className="text-slate-400">Broadcast Domains</div>
          <div className="text-lg font-extrabold text-emerald-300">{activeBroadcastDomains}</div>
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-950 p-3">
          <div className="text-slate-400">Broadcast Sender VLAN</div>
          <select
            value={senderVlan}
            onChange={(e) => setSenderVlan(Number(e.target.value))}
            disabled={!segmented}
            className="mt-1 w-full rounded bg-slate-900 border border-slate-700 px-2 py-1 text-white font-mono"
          >
            <option value={10}>VLAN 10 (HR)</option>
            <option value={20}>VLAN 20 (Finance)</option>
            <option value={30}>VLAN 30 (IT)</option>
            <option value={90}>VLAN 90 (Guest)</option>
          </select>
        </div>
      </div>

      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-2.5 text-xs">
        {ports.map((p) => {
          const effVlan = segmented ? p.vlan : 1;
          const receivesBroadcast = !segmented || p.vlan === senderVlan;
          return (
            <div
              key={p.port}
              className={`rounded-xl border p-3 transition ${
                receivesBroadcast
                  ? "border-amber-500/50 bg-amber-950/20 text-amber-200"
                  : "border-emerald-500/35 bg-emerald-950/15 text-emerald-300"
              }`}
            >
              <div className="flex justify-between font-mono font-bold">
                <span>{p.port} · {p.host}</span>
                <span>VLAN {effVlan}</span>
              </div>
              <div className="mt-1 text-[11px]">
                {receivesBroadcast
                  ? "Receives FF:FF:FF:FF:FF:FF ARP Broadcast"
                  : "Isolated — Broadcast Blocked at Layer 2"}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export function VlanSegmentationSimulator() {
  const [srcHost, setSrcHost] = useState("PC-A (VLAN 10)");
  const [dstHost, setDstHost] = useState("PC-B (VLAN 10)");

  const sameVlan = srcHost.includes("VLAN 10") === dstHost.includes("VLAN 10");

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-4">
      <h3 className="text-sm font-bold text-white flex items-center gap-2">
        <Network className="w-4 h-4 text-emerald-400" /> Layer 2 Switch VLAN Segmentation Simulator
      </h3>
      <div className="grid sm:grid-cols-2 gap-3 text-xs">
        <div>
          <label className="text-slate-400 block mb-1">Source Host</label>
          <select
            value={srcHost}
            onChange={(e) => setSrcHost(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-white"
          >
            <option>PC-A (VLAN 10 · 10.10.10.11/24)</option>
            <option>PC-C (VLAN 20 · 10.10.20.11/24)</option>
          </select>
        </div>
        <div>
          <label className="text-slate-400 block mb-1">Destination Host</label>
          <select
            value={dstHost}
            onChange={(e) => setDstHost(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-white"
          >
            <option>PC-B (VLAN 10 · 10.10.10.12/24)</option>
            <option>PC-D (VLAN 20 · 10.10.20.12/24)</option>
          </select>
        </div>
      </div>

      <div
        className={`rounded-xl border p-4 text-xs space-y-1.5 ${
          sameVlan
            ? "border-emerald-500/40 bg-emerald-950/20 text-emerald-200"
            : "border-rose-500/40 bg-rose-950/20 text-rose-200"
        }`}
      >
        <div className="font-bold text-sm">
          {sameVlan
            ? "FORWARDED AT LAYER 2: Same VLAN Broadcast & CAM Domain"
            : "BLOCKED AT LAYER 2: Different VLANs Require Layer 3 Inter-VLAN Routing"}
        </div>
        <p>
          {sameVlan
            ? "Switch performs MAC lookup strictly inside the shared VLAN CAM table and delivers the frame directly out the destination access port."
            : "Because VLAN 10 and VLAN 20 maintain isolated Layer 2 forwarding tables, the Layer 2 switch never bridges frames between them without a Router or Layer 3 SVI."}
        </p>
      </div>
    </div>
  );
}

export function AccessPortSimulator() {
  const [dataVlan, setDataVlan] = useState(10);
  const [voiceVlan, setVoiceVlan] = useState<number | null>(150);
  const [cdpEnabled, setCdpEnabled] = useState(true);

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-4">
      <h3 className="text-sm font-bold text-white flex items-center gap-2">
        <Phone className="w-4 h-4 text-cyan-400" /> Access Port &amp; Voice VLAN Workflow Simulator
      </h3>

      <div className="grid sm:grid-cols-3 gap-3 text-xs">
        <div>
          <label className="text-slate-400 block mb-1">Access (Data) VLAN</label>
          <input
            type="number"
            min={2}
            max={4094}
            value={dataVlan}
            onChange={(e) => setDataVlan(Number(e.target.value) || 10)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 font-mono text-white"
          />
        </div>
        <div>
          <label className="text-slate-400 block mb-1">Voice VLAN (IP Phone)</label>
          <select
            value={voiceVlan ?? 0}
            onChange={(e) => setVoiceVlan(Number(e.target.value) || null)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 font-mono text-white"
          >
            <option value={150}>VLAN 150 (VOICE)</option>
            <option value={250}>VLAN 250 (VOIP_HQ)</option>
            <option value={0}>None (Data Only)</option>
          </select>
        </div>
        <div>
          <label className="text-slate-400 block mb-1">CDP / LLDP-MED Discovery</label>
          <button
            type="button"
            onClick={() => setCdpEnabled(!cdpEnabled)}
            className={`w-full rounded-lg border px-3 py-1.5 font-bold ${
              cdpEnabled
                ? "border-emerald-500/40 bg-emerald-950/30 text-emerald-300"
                : "border-rose-500/40 bg-rose-950/30 text-rose-300"
            }`}
          >
            {cdpEnabled ? "CDP Enabled (Active)" : "CDP Disabled (Fault!)"}
          </button>
        </div>
      </div>

      <pre className="rounded-xl border border-slate-800 bg-slate-950 p-3.5 text-xs font-mono text-emerald-300 overflow-x-auto">
{`interface FastEthernet0/5
 switchport mode access
 switchport access vlan ${dataVlan}${voiceVlan ? `\n switchport voice vlan ${voiceVlan}\n mls qos trust cos` : ""}
 spanning-tree portfast`}
      </pre>

      <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-3 text-xs text-slate-200 space-y-1">
        <div>
          <strong>Operational Mode:</strong> <code className="text-cyan-300">static access</code> (even with Voice VLAN active!)
        </div>
        <div>
          <strong>PC Traffic:</strong> Untagged Ethernet frames -&gt; Placed into <code className="text-emerald-300">VLAN {dataVlan}</code>.
        </div>
        {voiceVlan && (
          <div>
            <strong>IP Phone Status:</strong>{" "}
            {cdpEnabled ? (
              <span className="text-emerald-300">
                Discovers Voice VLAN {voiceVlan} via CDP; tags VoIP frames with 802.1Q VID {voiceVlan} &amp; CoS 5.
              </span>
            ) : (
              <span className="text-rose-300">
                FAULT: Without CDP/LLDP-MED, phone cannot learn VLAN {voiceVlan} and falls back to Data VLAN {dataVlan}!
              </span>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

export function EnterpriseVlanPlanner() {
  const departments = [
    { dept: "HR Department", vlan: 10, name: "HR_DATA", subnet: "10.10.10.0/24", gw: "10.10.10.1", policy: "Internal ERP + HR Portal Only" },
    { dept: "Finance Department", vlan: 20, name: "FINANCE_DATA", subnet: "10.10.20.0/24", gw: "10.10.20.1", policy: "Strict ACL Isolation; PCI/ERP Access" },
    { dept: "IT Operations", vlan: 30, name: "IT_OPS_DATA", subnet: "10.10.30.0/24", gw: "10.10.30.1", policy: "Permitted Jump-Host Access to VLAN 99" },
    { dept: "Guest Wi-Fi / BYOD", vlan: 90, name: "GUEST_INTERNET", subnet: "10.10.90.0/24", gw: "10.10.90.1", policy: "Internet-Only NAT; RFC1918 Blocked" },
    { dept: "Infrastructure Mgmt", vlan: 99, name: "NET_MGMT", subnet: "10.10.99.0/24", gw: "10.10.99.1", policy: "Switch SVIs, SSHv2, SNMPv3, Syslog" },
    { dept: "Enterprise Voice", vlan: 150, name: "VOICE_VOIP", subnet: "10.10.150.0/24", gw: "10.10.150.1", policy: "QoS Priority Queue (EF / CoS 5)" },
    { dept: "Unused / Native", vlan: 999, name: "BLACKHOLE_NATIVE", subnet: "Unrouted", gw: "None", policy: "Shutdown Ports + Non-Default Trunk Native" },
  ];

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3">
      <h3 className="text-sm font-bold text-white flex items-center gap-2">
        <Server className="w-4 h-4 text-emerald-400" /> Enterprise Multi-Department VLAN Architecture Matrix
      </h3>
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs border-collapse">
          <thead>
            <tr className="border-b border-slate-800 text-slate-400">
              <th className="py-2 pr-3">Department / Function</th>
              <th className="py-2 pr-3">VLAN ID</th>
              <th className="py-2 pr-3">IOS Name</th>
              <th className="py-2 pr-3">IPv4 Subnet</th>
              <th className="py-2">Security &amp; QoS Policy</th>
            </tr>
          </thead>
          <tbody>
            {departments.map((d) => (
              <tr key={d.vlan} className="border-b border-slate-800/60 text-slate-200">
                <td className="py-2 pr-3 font-semibold">{d.dept}</td>
                <td className="py-2 pr-3 font-mono text-cyan-300">{d.vlan}</td>
                <td className="py-2 pr-3 font-mono text-emerald-300">{d.name}</td>
                <td className="py-2 pr-3 font-mono">{d.subnet}</td>
                <td className="py-2 text-slate-300">{d.policy}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function VlanMembershipExplorer() {
  const [selectedPort, setSelectedPort] = useState("Fa0/1");
  const portOutputs: Record<string, string> = {
    "Fa0/1": `Name: Fa0/1
Switchport: Enabled
Administrative Mode: static access
Operational Mode: static access
Administrative Trunking Encapsulation: dot1q
Negotiation of Trunking: Off
Access Mode VLAN: 10 (HR_DATA)
Trunking Native Mode VLAN: 1 (default)
Voice VLAN: none`,
    "Fa0/5": `Name: Fa0/5
Switchport: Enabled
Administrative Mode: static access
Operational Mode: static access
Negotiation of Trunking: Off
Access Mode VLAN: 10 (HR_DATA)
Voice VLAN: 150 (VOICE_VOIP)`,
    "Fa0/24": `Name: Fa0/24
Switchport: Enabled
Administrative Mode: static access
Operational Mode: static access
Negotiation of Trunking: Off
Access Mode VLAN: 999 (BLACKHOLE_NATIVE)
Administrative Status: down (administratively shut down)`,
  };

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-bold text-white flex items-center gap-2">
          <Terminal className="w-4 h-4 text-cyan-400" /> Cisco IOS `show interfaces switchport` Membership Explorer
        </h3>
        <div className="flex gap-1.5">
          {Object.keys(portOutputs).map((p) => (
            <button
              key={p}
              type="button"
              onClick={() => setSelectedPort(p)}
              className={`px-2.5 py-1 rounded text-xs font-mono border ${
                selectedPort === p
                  ? "bg-cyan-500 text-slate-950 border-cyan-400 font-bold"
                  : "bg-slate-950 text-slate-300 border-slate-800"
              }`}
            >
              {p}
            </button>
          ))}
        </div>
      </div>
      <pre className="rounded-xl border border-slate-800 bg-slate-950 p-3.5 text-xs font-mono text-slate-200 overflow-x-auto">
        {portOutputs[selectedPort]}
      </pre>
    </div>
  );
}

export function TrafficSegmentationVisualizer() {
  const [step, setStep] = useState(0);
  const stages = [
    "Stage 1 (Ingress Access Port): Workstation PC1 transmits a standard untagged Ethernet frame into SW1 Fa0/1 (Access VLAN 10).",
    "Stage 2 (Internal VLAN Classification): SW1 binds the ingress frame to internal VLAN 10 and queries only VLAN 10's CAM table.",
    "Stage 3 (802.1Q Trunk Transit): If destination MAC resides on SW2, SW1 inserts a 4-byte 802.1Q header (VID = 10) across Gi0/1 trunk.",
    "Stage 4 (Egress Access Port Strip): SW2 strips the 802.1Q tag and transmits an untagged frame out Fa0/2 to target PC2 in VLAN 10.",
  ];

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-bold text-white flex items-center gap-2">
          <Play className="w-4 h-4 text-emerald-400" /> End-to-End VLAN Traffic Segmentation Stepper
        </h3>
        <button
          type="button"
          onClick={() => setStep((s) => (s + 1) % stages.length)}
          className="inline-flex items-center gap-1.5 px-3 py-1 rounded-lg bg-emerald-500 text-slate-950 font-bold text-xs"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Next Frame Stage ({step + 1}/4)
        </button>
      </div>
      <div className="rounded-xl border border-cyan-500/35 bg-cyan-950/20 p-4 text-xs text-cyan-100 font-medium">
        {stages[step]}
      </div>
    </div>
  );
}

export function NetworkSegmentationDesigner() {
  const [hostsPerDept, setHostsPerDept] = useState(60);
  const mask = hostsPerDept <= 62 ? "/26 (62 hosts)" : hostsPerDept <= 126 ? "/25 (126 hosts)" : "/24 (254 hosts)";

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-sm font-bold text-white flex items-center gap-2">
        <Cpu className="w-4 h-4 text-cyan-400" /> VLAN-to-Subnet Capacity &amp; Broadcast Sizing Designer
      </h3>
      <div className="flex items-center gap-3">
        <span className="text-slate-300">Peak Hosts per Department VLAN:</span>
        <input
          type="range"
          min={10}
          max={250}
          value={hostsPerDept}
          onChange={(e) => setHostsPerDept(Number(e.target.value))}
          className="accent-emerald-500"
        />
        <span className="font-mono font-bold text-emerald-300">{hostsPerDept} hosts -&gt; {mask}</span>
      </div>
      <p className="text-slate-400">
        Cisco Validated Design recommendation: Keep single-VLAN broadcast domains at or below ~250 hosts (`/24` or smaller) to bound ARP/DHCP broadcast overhead.
      </p>
    </div>
  );
}

export function VlanSecurityAnalyzer() {
  const [staticAccess, setStaticAccess] = useState(true);
  const [nonDefaultNative, setNonDefaultNative] = useState(true);
  const [unusedShutdown, setUnusedShutdown] = useState(true);

  const score = [staticAccess, nonDefaultNative, unusedShutdown].filter(Boolean).length;

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-bold text-white flex items-center gap-2">
          <Shield className="w-4 h-4 text-emerald-400" /> Layer 2 VLAN Hopping &amp; Port Security Posture Analyzer
        </h3>
        <span className={`px-2.5 py-1 rounded-full font-bold ${score === 3 ? "bg-emerald-500/20 text-emerald-300" : "bg-rose-500/20 text-rose-300"}`}>
          Hardening Score: {score}/3
        </span>
      </div>
      <div className="grid sm:grid-cols-3 gap-2.5">
        <button
          type="button"
          onClick={() => setStaticAccess(!staticAccess)}
          className={`rounded-xl border p-3 text-left ${staticAccess ? "border-emerald-500/40 bg-emerald-950/20 text-emerald-200" : "border-rose-500/40 bg-rose-950/20 text-rose-200"}`}
        >
          <div className="font-bold">{staticAccess ? "PASS: Static Access Mode" : "RISK: DTP Dynamic Auto"}</div>
          <div className="mt-1 text-[11px]">{staticAccess ? "Blocks Switch Spoofing trunk negotiation." : "Attacker can negotiate rogue 802.1Q trunk."}</div>
        </button>
        <button
          type="button"
          onClick={() => setNonDefaultNative(!nonDefaultNative)}
          className={`rounded-xl border p-3 text-left ${nonDefaultNative ? "border-emerald-500/40 bg-emerald-950/20 text-emerald-200" : "border-rose-500/40 bg-rose-950/20 text-rose-200"}`}
        >
          <div className="font-bold">{nonDefaultNative ? "PASS: Native VLAN 998" : "RISK: Native VLAN 1"}</div>
          <div className="mt-1 text-[11px]">{nonDefaultNative ? "Prevents 802.1Q Double Tagging attacks." : "Susceptible to Double Tagging VLAN hopping."}</div>
        </button>
        <button
          type="button"
          onClick={() => setUnusedShutdown(!unusedShutdown)}
          className={`rounded-xl border p-3 text-left ${unusedShutdown ? "border-emerald-500/40 bg-emerald-950/20 text-emerald-200" : "border-rose-500/40 bg-rose-950/20 text-rose-200"}`}
        >
          <div className="font-bold">{unusedShutdown ? "PASS: Unused Ports Shut" : "RISK: Open VLAN 1 Ports"}</div>
          <div className="mt-1 text-[11px]">{unusedShutdown ? "Parked in Blackhole VLAN 999 + shutdown." : "Unauthorized wall jacks active in VLAN 1."}</div>
        </button>
      </div>
    </div>
  );
}

export function VlanTroubleshootingSimulator() {
  const [ticketIdx, setTicketIdx] = useState(0);
  const [selectedFix, setSelectedFix] = useState<number | null>(null);

  const tickets = [
    {
      title: "Ticket #1: Orphaned Access Ports After Maintenance",
      symptom: "Hosts on Fa0/1–4 have link lights up, but `show vlan brief` does not list Fa0/1–4 under any VLAN.",
      options: [
        "VLAN 20 was deleted (`no vlan 20`), leaving ports orphaned/inactive. Recreate `vlan 20` or reassign ports.",
        "Configure `ip routing` on the Layer 2 switch.",
        "Change trunk encapsulation from ISL to 802.1Q.",
      ],
      correct: 0,
    },
    {
      title: "Ticket #2: Native VLAN Mismatch & Broadcast Leakage",
      symptom: "Console logs `%CDP-4-NATIVE_VLAN_MISMATCH: Native VLAN mismatch discovered on Gi0/1 (10), with SW2 Gi0/1 (20)`.",
      options: [
        "Disable CDP globally so the warning disappears.",
        "Configure identical `switchport trunk native vlan 998` on both SW1 Gi0/1 and SW2 Gi0/1.",
        "Change both ports to `switchport mode access`.",
      ],
      correct: 1,
    },
    {
      title: "Ticket #3: Management SVI Vlan99 Shows up/down",
      symptom: "`interface vlan 99` is configured with `10.99.99.11/24` and `no shutdown`, yet `show ip interface brief` displays `up/down`.",
      options: [
        "Create `vlan 99` in the VLAN database and ensure at least one active access or trunk port is forwarding VLAN 99.",
        "Assign a second IP address to `interface vlan 1`.",
        "Enable `spanning-tree portfast` on `interface vlan 99`.",
      ],
      correct: 0,
    },
  ];

  const t = tickets[ticketIdx];

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-bold text-white flex items-center gap-2">
          <Wrench className="w-4 h-4 text-amber-400" /> NOC VLAN Fault Triage Simulator
        </h3>
        <div className="flex gap-1.5">
          {tickets.map((_, i) => (
            <button
              key={i}
              type="button"
              onClick={() => {
                setTicketIdx(i);
                setSelectedFix(null);
              }}
              className={`px-2.5 py-1 rounded font-bold border ${
                ticketIdx === i ? "bg-amber-400 text-slate-950 border-amber-300" : "bg-slate-950 text-slate-300 border-slate-800"
              }`}
            >
              Ticket #{i + 1}
            </button>
          ))}
        </div>
      </div>

      <div className="rounded-xl border border-slate-800 bg-slate-950 p-3.5 space-y-2">
        <div className="font-bold text-amber-300">{t.title}</div>
        <div className="text-slate-300"><strong>Symptom:</strong> {t.symptom}</div>
        <div className="space-y-1.5 pt-1">
          {t.options.map((opt, idx) => (
            <button
              key={idx}
              type="button"
              onClick={() => setSelectedFix(idx)}
              className={`w-full text-left rounded-lg border p-2.5 transition ${
                selectedFix === idx
                  ? idx === t.correct
                    ? "border-emerald-500 bg-emerald-950/30 text-emerald-200 font-semibold"
                    : "border-rose-500 bg-rose-950/30 text-rose-200"
                  : "border-slate-800 bg-slate-900/70 text-slate-200 hover:border-slate-600"
              }`}
            >
              {opt}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}

export function D2S2CompleteWorkbenchSuite() {
  const [activeTool, setActiveTool] = useState<ToolId>("VLAN_EXPLORER");

  return (
    <section className="rounded-2xl border border-emerald-500/30 bg-slate-950/90 p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-3">
        <div>
          <span className="text-[11px] font-mono uppercase tracking-wider text-emerald-400">
            D2-S2 Interactive Studio · 10 VLAN Engineering Workbenches
          </span>
          <h2 className="text-base sm:text-lg font-extrabold text-white">
            VLAN Fundamentals Master Studio
          </h2>
        </div>
        <span className="text-[11px] font-mono text-slate-400">
          Strictly Scoped to Domain 2 · Section 2 (D2-S2)
        </span>
      </div>

      <div className="flex flex-wrap gap-1.5">
        {TOOLS.map((tool) => (
          <button
            key={tool.id}
            type="button"
            onClick={() => setActiveTool(tool.id)}
            className={`px-3 py-1.5 rounded-lg text-xs font-bold border transition ${
              activeTool === tool.id
                ? "bg-emerald-500 text-slate-950 border-emerald-400"
                : "bg-slate-900 text-slate-300 border-slate-800 hover:border-slate-600"
            }`}
          >
            {tool.label} <span className="opacity-75 font-mono text-[10px]">({tool.tag})</span>
          </button>
        ))}
      </div>

      {activeTool === "VLAN_EXPLORER" && <VlanExplorer />}
      {activeTool === "BROADCAST_VISUALIZER" && <BroadcastDomainVisualizer />}
      {activeTool === "SEGMENTATION_SIM" && <VlanSegmentationSimulator />}
      {activeTool === "ACCESS_PORT_SIM" && <AccessPortSimulator />}
      {activeTool === "ENTERPRISE_PLANNER" && <EnterpriseVlanPlanner />}
      {activeTool === "MEMBERSHIP_EXPLORER" && <VlanMembershipExplorer />}
      {activeTool === "TRAFFIC_ANIMATOR" && <TrafficSegmentationVisualizer />}
      {activeTool === "SEGMENTATION_DESIGNER" && <NetworkSegmentationDesigner />}
      {activeTool === "SECURITY_ANALYZER" && <VlanSecurityAnalyzer />}
      {activeTool === "TROUBLESHOOT_SIM" && <VlanTroubleshootingSimulator />}
    </section>
  );
}
