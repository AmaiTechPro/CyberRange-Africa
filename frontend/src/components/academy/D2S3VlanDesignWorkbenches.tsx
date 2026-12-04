"use client";

import React, { useMemo, useState } from "react";
import {
  Building2,
  CheckCircle2,
  Layers,
  Lock,
  Network,
  PhoneCall,
  Radio,
  Server,
  ShieldAlert,
  TrendingUp,
  Wifi,
} from "lucide-react";

type WorkbenchProps = {
  variant?:
    | "EnterpriseVlanDesigner"
    | "DepartmentSegmentationSimulator"
    | "CampusNetworkPlanner"
    | "VlanBlueprintBuilder"
    | "GuestNetworkPlanner"
    | "VoiceVlanArchitect"
    | "ManagementVlanPlanner"
    | "IoTSegmentationExplorer"
    | "VlanSecurityDesigner"
    | "ScalabilityAnalyzer";
};

interface DeptTier {
  id: string;
  vlanId: number;
  name: string;
  category: "Data" | "Voice" | "Management" | "Guest" | "IoT" | "Security";
  hosts: number;
  subnet: string;
  gateway: string;
  securityZone: string;
}

const DEFAULT_TIERS: DeptTier[] = [
  { id: "hr", vlanId: 10, name: "HR_DATA", category: "Data", hosts: 45, subnet: "10.10.10.0/25", gateway: "10.10.10.1", securityZone: "Internal-Restricted" },
  { id: "fin", vlanId: 20, name: "FINANCE_DATA", category: "Data", hosts: 35, subnet: "10.10.20.0/26", gateway: "10.10.20.1", securityZone: "PCI-Sensitive" },
  { id: "eng", vlanId: 30, name: "ENG_DEV_DATA", category: "Data", hosts: 180, subnet: "10.10.30.0/24", gateway: "10.10.30.1", securityZone: "Internal-Standard" },
  { id: "guest", vlanId: 90, name: "GUEST_WIFI", category: "Guest", hosts: 95, subnet: "172.16.90.0/24", gateway: "172.16.90.1", securityZone: "DMZ-InternetOnly" },
  { id: "mgmt", vlanId: 99, name: "NET_MGMT", category: "Management", hosts: 24, subnet: "10.10.99.0/27", gateway: "10.10.99.1", securityZone: "NOC-BastionOnly" },
  { id: "voice", vlanId: 150, name: "VOICE_VOIP", category: "Voice", hosts: 220, subnet: "10.10.150.0/24", gateway: "10.10.150.1", securityZone: "QoS-EF-Strict" },
  { id: "iot", vlanId: 180, name: "IOT_FACILITIES", category: "IoT", hosts: 110, subnet: "10.10.180.0/24", gateway: "10.10.180.1", securityZone: "ZeroTrust-Isolated" },
  { id: "blackhole", vlanId: 999, name: "BLACKHOLE_UNUSED", category: "Security", hosts: 0, subnet: "None (Unrouted)", gateway: "None", securityZone: "Quarantine-Shutdown" },
];

export function D2S3VlanDesignWorkbench({ variant = "EnterpriseVlanDesigner" }: WorkbenchProps) {
  const [tiers, setTiers] = useState<DeptTier[]>(DEFAULT_TIERS);
  const [floors, setFloors] = useState<number>(3);
  const [growthPct, setGrowthPct] = useState<number>(35);
  const [designScope, setDesignScope] = useState<"local" | "end-to-end">("local");
  const [nativeVlan, setNativeVlan] = useState<number>(998);
  const [dtpHardened, setDtpHardened] = useState<boolean>(true);
  const [guestAclApplied, setGuestAclApplied] = useState<boolean>(true);
  const [iotInternetBlocked, setIotInternetBlocked] = useState<boolean>(true);
  const [voiceQosTrusted, setVoiceQosTrusted] = useState<boolean>(true);
  const [mgmtOutOfBand, setMgmtOutOfBand] = useState<boolean>(true);
  const [selectedVisual, setSelectedVisual] = useState<string>("Enterprise Campus Design");

  const visualsCatalog: Record<string, { title: string; summary: string; topology: string; antiPattern: string }> = {
    "Small Office VLAN Design": {
      title: "Small Office Collapsed-Core VLAN Architecture",
      summary: "Single Layer 3 switch with 4 isolated VLANs (Data 10, Voice 150, Guest 90, Mgmt 99) and Router-on-a-Stick / SVI uplinks.",
      topology: "[ISP Edge] -> [Firewall] -> [L3 Access Switch: VLAN 10 | VLAN 90 | VLAN 99 | VLAN 150]",
      antiPattern: "Avoid placing Guest Wi-Fi and Corporate PCs on default VLAN 1.",
    },
    "Enterprise Campus Design": {
      title: "Three-Tier / Collapsed-Core Campus Local VLAN Design",
      summary: "Local VLANs terminate at Distribution Layer 3 switches; Core routes pure IP without spanning Layer 2 broadcasts across buildings.",
      topology: "[Access IDF (VLAN 10/20/150)] ==802.1Q==> [Distribution L3 SVI Boundary] ==OSPF/IP==> [Core Backbone]",
      antiPattern: "Never stretch user VLANs across the campus Core layer.",
    },
    "Multi-Building VLAN Architecture": {
      title: "Multi-Building Standardized Block Numbering (10.Bldg.VLAN.0/24)",
      summary: "Building 1 uses 10.1.x.0/24 and Building 2 uses 10.2.x.0/24 with identical functional VLAN IDs (10=Data, 150=Voice, 99=Mgmt).",
      topology: "Bldg-A (10.1.10.0/24, VLAN 10) <--L3 Routed Core--> Bldg-B (10.2.10.0/24, VLAN 10)",
      antiPattern: "Reusing overlapping subnets across buildings breaks deterministic routing.",
    },
    "Voice VLAN Deployment": {
      title: "Dual-VLAN Access Port (Untagged Data + 802.1Q Tagged Voice CoS 5)",
      summary: "Cisco IP Phone 3-port internal switch tags VoIP frames in VLAN 150 via CDP/LLDP-MED while forwarding PC frames untagged in VLAN 10.",
      topology: "[PC (Untagged VLAN 10)] -> [Cisco IP Phone] ==(VLAN 10 Untagged + VLAN 150 Tagged)==> [Catalyst Access]",
      antiPattern: "Never configure `switchport mode trunk` on an end-user IP phone port.",
    },
    "Management VLAN Architecture": {
      title: "Hardened Network Management Plane (VLAN 99 SVI + ACL)",
      summary: "Switch SVIs reside exclusively in VLAN 99 with VTY SSH-only ACLs permitting jump-host/NOC management subnets.",
      topology: "[NOC Bastion 10.10.99.5] -> [FW Policy] -> [Switch SVI Vlan99: 10.10.99.11/27]",
      antiPattern: "Never leave management IP addresses bound to interface Vlan1.",
    },
    "Guest Network Isolation": {
      title: "Zero-Trust Guest Wi-Fi DMZ Segmentation (VLAN 90)",
      summary: "Guest wireless controllers tunnel or trunk VLAN 90 directly to the perimeter firewall DMZ, denying RFC1918 internal subnets.",
      topology: "[Guest AP SSID] ==VLAN 90==> [Edge Firewall DMZ] -> [Internet Only | RFC1918 Blocked]",
      antiPattern: "Never route Guest VLANs through internal core switches without firewall enforcement.",
    },
    "IoT Segmentation Models": {
      title: "Micro-Segmented IoT & Building Facilities Plane (VLAN 180)",
      summary: "HVAC, IP cameras, and badge readers are isolated in VLAN 180 with east-west port isolation and strict controller-only egress.",
      topology: "[IP Cameras / BMS Sensors] -> [VLAN 180 Private/Isolated] -> [On-Premise BMS Controller]",
      antiPattern: "Unpatched IoT sensors on Corporate Data VLANs provide trivial lateral movement pivots.",
    },
    "Broadcast Domain Optimization": {
      title: "Sub-250 Host Broadcast Domain Sizing (/24 Maximum)",
      summary: "Capping each VLAN at <=250 active hosts keeps ARP/DHCP broadcast chatter below 0.5% of link utilization.",
      topology: "1,000 Users -> 5x /24 VLANs (200 hosts each) instead of 1x /22 Flat Broadcast Domain",
      antiPattern: "Flat /20 or /21 user VLANs cause severe broadcast storms and NIC CPU interrupts.",
    },
    "Scalable VLAN Design Examples": {
      title: "Modular 10-Block VLAN ID Allocation Schema",
      summary: "Reserves contiguous blocks (10–49 User Data, 80–99 Guest/DMZ, 99 Mgmt, 150–159 Voice, 180–189 IoT, 998–999 Native/Blackhole).",
      topology: "Block 10s: Data | Block 90s: DMZ/Mgmt | Block 150s: Voice | Block 180s: IoT | 998/999: Security",
      antiPattern: "Random non-contiguous VLAN numbering (e.g., 3, 417, 812) prevents route summarization.",
    },
    "Bad VLAN Design Examples": {
      title: "Anti-Pattern Audit: Flat VLAN 1 + Stretched L2 + Native VLAN 1",
      summary: "Highlights cascading STP blast radius, DTP switch-spoofing exposure, and uncontained broadcast propagation.",
      topology: "[All Users + Phones + Switches on VLAN 1] ==Stretched L2==> [Campus-Wide Broadcast Failure]",
      antiPattern: "Remediation: Partition into Local VLANs, enforce `switchport mode access`, and set Native VLAN 998.",
    },
  };

  const metrics = useMemo(() => {
    const totalCurrentHosts = tiers.reduce((acc, t) => acc + t.hosts, 0);
    const projectedHosts = Math.ceil(totalCurrentHosts * (1 + growthPct / 100));
    const maxSubnetHosts = Math.max(...tiers.map((t) => Math.ceil(t.hosts * (1 + growthPct / 100))));
    const scoreChecks = [
      nativeVlan !== 1 && nativeVlan !== 10 && nativeVlan !== 20,
      dtpHardened,
      guestAclApplied,
      iotInternetBlocked,
      voiceQosTrusted,
      mgmtOutOfBand,
      designScope === "local",
      maxSubnetHosts <= 250,
    ];
    const readinessScore = Math.round((scoreChecks.filter(Boolean).length / scoreChecks.length) * 100);
    return { totalCurrentHosts, projectedHosts, maxSubnetHosts, readinessScore };
  }, [tiers, growthPct, nativeVlan, dtpHardened, guestAclApplied, iotInternetBlocked, voiceQosTrusted, mgmtOutOfBand, designScope]);

  const updateTierHosts = (id: string, delta: number) => {
    setTiers((prev) =>
      prev.map((t) => (t.id === id ? { ...t, hosts: Math.max(0, t.hosts + delta) } : t))
    );
  };

  const iosPreview = useMemo(() => {
    const lines = [
      "! === CyberRange Enterprise VLAN Architecture Blueprint (D2-S3) ===",
      ...tiers.map((t) => `vlan ${t.vlanId}\n name ${t.name}`),
      `vlan ${nativeVlan}\n name NATIVE_TRUNK_UNUSED`,
      "!",
      "interface GigabitEthernet1/0/1",
      " description Enterprise_Workstation_And_IP_Phone",
      " switchport mode access",
      " switchport access vlan 30",
      " switchport voice vlan 150",
      voiceQosTrusted ? " mls qos trust cos" : " ! WARNING: Voice CoS trust disabled",
      " spanning-tree portfast",
      "!",
      "interface Vlan99",
      " description Hardened_Management_SVI",
      " ip address 10.10.99.11 255.255.255.224",
      " no shutdown",
      "!",
      "interface TwentyFiveGigE1/0/1",
      " description Distribution_Uplink_Trunk",
      " switchport mode trunk",
      ` switchport trunk native vlan ${nativeVlan}`,
      " switchport trunk allowed vlan 10,20,30,90,99,150,180",
      " switchport nonegotiate",
    ];
    return lines.join("\n");
  }, [tiers, nativeVlan, voiceQosTrusted]);

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/90 p-5 text-slate-100 shadow-xl space-y-5">
      {/* Header Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 pb-4">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-cyan-500/15 border border-cyan-500/30 text-cyan-400">
            <Network className="h-5 w-5" />
          </div>
          <div>
            <div className="flex items-center gap-2">
              <span className="rounded bg-cyan-500/20 px-2 py-0.5 text-[11px] font-bold uppercase tracking-wider text-cyan-300">
                D2-S3 Studio · {variant}
              </span>
              <span className="rounded bg-emerald-500/15 px-2 py-0.5 text-[11px] font-semibold text-emerald-300">
                1 VLAN = 1 Broadcast Domain = 1 Subnet
              </span>
            </div>
            <h3 className="text-base font-bold text-white mt-1">
              Enterprise VLAN Architecture, Segmentation & Scalability Workbench
            </h3>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <div className="rounded-lg border border-slate-800 bg-slate-900 px-3 py-1.5 text-right">
            <div className="text-[10px] uppercase tracking-wider text-slate-400">Architecture Score</div>
            <div className={`text-sm font-extrabold ${metrics.readinessScore >= 85 ? "text-emerald-400" : "text-amber-400"}`}>
              {metrics.readinessScore}% Enterprise Ready
            </div>
          </div>
        </div>
      </div>

      {/* Interactive Controls Grid */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-3">
        <div className="rounded-lg border border-slate-800 bg-slate-900/70 p-3">
          <div className="flex items-center justify-between text-xs text-slate-400 mb-1">
            <span className="flex items-center gap-1"><Building2 className="h-3.5 w-3.5 text-cyan-400" /> Campus Floors</span>
            <span className="font-bold text-white">{floors} Floors</span>
          </div>
          <input
            type="range"
            min={1}
            max={8}
            value={floors}
            onChange={(e) => setFloors(Number(e.target.value))}
            className="w-full accent-cyan-400"
          />
          <div className="mt-2 flex gap-1.5">
            <button
              type="button"
              onClick={() => setDesignScope("local")}
              className={`flex-1 rounded px-2 py-1 text-[11px] font-semibold ${designScope === "local" ? "bg-emerald-600 text-white" : "bg-slate-800 text-slate-300"}`}
            >
              Local VLANs (Best)
            </button>
            <button
              type="button"
              onClick={() => setDesignScope("end-to-end")}
              className={`flex-1 rounded px-2 py-1 text-[11px] font-semibold ${designScope === "end-to-end" ? "bg-amber-600 text-white" : "bg-slate-800 text-slate-300"}`}
            >
              End-to-End
            </button>
          </div>
        </div>

        <div className="rounded-lg border border-slate-800 bg-slate-900/70 p-3">
          <div className="flex items-center justify-between text-xs text-slate-400 mb-1">
            <span className="flex items-center gap-1"><TrendingUp className="h-3.5 w-3.5 text-emerald-400" /> 3-Year Growth</span>
            <span className="font-bold text-emerald-300">+{growthPct}% ({metrics.projectedHosts} Hosts)</span>
          </div>
          <input
            type="range"
            min={10}
            max={100}
            step={5}
            value={growthPct}
            onChange={(e) => setGrowthPct(Number(e.target.value))}
            className="w-full accent-emerald-400"
          />
          <div className="mt-2 text-[11px] text-slate-400">
            Largest Projected VLAN: <strong className={metrics.maxSubnetHosts > 250 ? "text-rose-400" : "text-emerald-300"}>{metrics.maxSubnetHosts} hosts</strong> (Cap: 250)
          </div>
        </div>

        <div className="rounded-lg border border-slate-800 bg-slate-900/70 p-3 space-y-1.5">
          <div className="text-xs font-semibold text-slate-300 flex items-center gap-1">
            <Lock className="h-3.5 w-3.5 text-amber-400" /> Trunk & L2 Hardening
          </div>
          <div className="flex items-center justify-between text-xs">
            <span className="text-slate-400">Native VLAN ID:</span>
            <select
              value={nativeVlan}
              onChange={(e) => setNativeVlan(Number(e.target.value))}
              className="rounded bg-slate-800 border border-slate-700 px-2 py-0.5 text-xs text-white"
            >
              <option value={1}>VLAN 1 (Insecure Default)</option>
              <option value={998}>VLAN 998 (Dedicated Unused)</option>
            </select>
          </div>
          <label className="flex items-center gap-2 text-xs text-slate-300 cursor-pointer">
            <input type="checkbox" checked={dtpHardened} onChange={(e) => setDtpHardened(e.target.checked)} className="accent-cyan-400" />
            Disable DTP (`nonegotiate` / `access`)
          </label>
        </div>

        <div className="rounded-lg border border-slate-800 bg-slate-900/70 p-3 space-y-1.5">
          <div className="text-xs font-semibold text-slate-300 flex items-center gap-1">
            <ShieldAlert className="h-3.5 w-3.5 text-cyan-400" /> Service Plane Controls
          </div>
          <label className="flex items-center gap-2 text-[11px] text-slate-300 cursor-pointer">
            <input type="checkbox" checked={guestAclApplied} onChange={(e) => setGuestAclApplied(e.target.checked)} className="accent-cyan-400" />
            Guest DMZ RFC1918 Isolation
          </label>
          <label className="flex items-center gap-2 text-[11px] text-slate-300 cursor-pointer">
            <input type="checkbox" checked={iotInternetBlocked} onChange={(e) => setIotInternetBlocked(e.target.checked)} className="accent-cyan-400" />
            IoT Zero-Trust Controller ACL
          </label>
          <label className="flex items-center gap-2 text-[11px] text-slate-300 cursor-pointer">
            <input type="checkbox" checked={voiceQosTrusted} onChange={(e) => setVoiceQosTrusted(e.target.checked)} className="accent-cyan-400" />
            Voice VLAN 802.1p CoS 5 Trust
          </label>
          <label className="flex items-center gap-2 text-[11px] text-slate-300 cursor-pointer">
            <input type="checkbox" checked={mgmtOutOfBand} onChange={(e) => setMgmtOutOfBand(e.target.checked)} className="accent-cyan-400" />
            Management VLAN 99 NOC Bastion
          </label>
        </div>
      </div>

      {/* VLAN Numbering & Segmentation Matrix */}
      <div className="overflow-x-auto rounded-lg border border-slate-800">
        <table className="w-full text-left text-xs">
          <thead className="bg-slate-900 text-slate-300 uppercase text-[10px] tracking-wider">
            <tr>
              <th className="px-3 py-2">VLAN ID</th>
              <th className="px-3 py-2">Standardized Name</th>
              <th className="px-3 py-2">Plane</th>
              <th className="px-3 py-2">Current / Projected Hosts</th>
              <th className="px-3 py-2">IPv4 Subnet & Gateway</th>
              <th className="px-3 py-2">Security Policy</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-800/80 bg-slate-950/60">
            {tiers.map((t) => {
              const proj = Math.ceil(t.hosts * (1 + growthPct / 100));
              const overCap = proj > 250;
              return (
                <tr key={t.id} className="hover:bg-slate-900/50">
                  <td className="px-3 py-2 font-mono font-bold text-cyan-300">VLAN {t.vlanId}</td>
                  <td className="px-3 py-2 font-mono text-white">{t.name}</td>
                  <td className="px-3 py-2">
                    <span className="inline-flex items-center gap-1 rounded bg-slate-800 px-2 py-0.5 text-[11px] text-slate-200">
                      {t.category === "Voice" && <PhoneCall className="h-3 w-3 text-emerald-400" />}
                      {t.category === "Guest" && <Wifi className="h-3 w-3 text-amber-400" />}
                      {t.category === "IoT" && <Radio className="h-3 w-3 text-purple-400" />}
                      {t.category === "Management" && <Server className="h-3 w-3 text-cyan-400" />}
                      {t.category === "Data" && <Layers className="h-3 w-3 text-blue-400" />}
                      {t.category}
                    </span>
                  </td>
                  <td className="px-3 py-2">
                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        onClick={() => updateTierHosts(t.id, -15)}
                        className="rounded bg-slate-800 px-1.5 py-0.5 text-slate-300 hover:bg-slate-700"
                      >
                        -15
                      </button>
                      <span className={`font-mono ${overCap ? "text-rose-400 font-bold" : "text-slate-200"}`}>
                        {t.hosts} → {proj}
                      </span>
                      <button
                        type="button"
                        onClick={() => updateTierHosts(t.id, 15)}
                        className="rounded bg-slate-800 px-1.5 py-0.5 text-slate-300 hover:bg-slate-700"
                      >
                        +15
                      </button>
                    </div>
                  </td>
                  <td className="px-3 py-2 font-mono text-slate-300">
                    {t.subnet} <span className="text-slate-500">({t.gateway})</span>
                  </td>
                  <td className="px-3 py-2 text-slate-300">{t.securityZone}</td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {/* Visual Architecture Diagram Explorer + Live Cisco IOS Blueprint */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-3.5 space-y-2.5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-cyan-300">
              Visual Architecture Blueprints (10 Models)
            </span>
            <select
              value={selectedVisual}
              onChange={(e) => setSelectedVisual(e.target.value)}
              className="rounded bg-slate-800 border border-slate-700 px-2 py-1 text-xs text-white"
            >
              {Object.keys(visualsCatalog).map((k) => (
                <option key={k} value={k}>
                  {k}
                </option>
              ))}
            </select>
          </div>
          <div className="rounded border border-slate-800 bg-slate-950 p-3 space-y-2">
            <div className="text-sm font-bold text-white">{visualsCatalog[selectedVisual].title}</div>
            <p className="text-xs text-slate-300 leading-relaxed">{visualsCatalog[selectedVisual].summary}</p>
            <div className="rounded bg-slate-900 p-2 font-mono text-[11px] text-cyan-300 overflow-x-auto">
              {visualsCatalog[selectedVisual].topology}
            </div>
            <div className="flex items-start gap-1.5 text-[11px] text-amber-300">
              <CheckCircle2 className="h-3.5 w-3.5 shrink-0 mt-0.5 text-emerald-400" />
              <span>Architect Guardrail: {visualsCatalog[selectedVisual].antiPattern}</span>
            </div>
          </div>
        </div>

        <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-3.5 space-y-2">
          <div className="text-xs font-bold uppercase tracking-wider text-emerald-300">
            Generated Cisco Catalyst IOS Architecture Config
          </div>
          <pre className="h-44 overflow-auto rounded border border-slate-800 bg-slate-950 p-3 font-mono text-[11px] text-emerald-300 leading-relaxed">
            {iosPreview}
          </pre>
        </div>
      </div>
    </div>
  );
}

export const EnterpriseVlanDesigner = () => <D2S3VlanDesignWorkbench variant="EnterpriseVlanDesigner" />;
export const DepartmentSegmentationSimulator = () => <D2S3VlanDesignWorkbench variant="DepartmentSegmentationSimulator" />;
export const CampusNetworkPlanner = () => <D2S3VlanDesignWorkbench variant="CampusNetworkPlanner" />;
export const VlanBlueprintBuilder = () => <D2S3VlanDesignWorkbench variant="VlanBlueprintBuilder" />;
export const GuestNetworkPlanner = () => <D2S3VlanDesignWorkbench variant="GuestNetworkPlanner" />;
export const VoiceVlanArchitect = () => <D2S3VlanDesignWorkbench variant="VoiceVlanArchitect" />;
export const ManagementVlanPlanner = () => <D2S3VlanDesignWorkbench variant="ManagementVlanPlanner" />;
export const IoTSegmentationExplorer = () => <D2S3VlanDesignWorkbench variant="IoTSegmentationExplorer" />;
export const VlanSecurityDesigner = () => <D2S3VlanDesignWorkbench variant="VlanSecurityDesigner" />;
export const ScalabilityAnalyzer = () => <D2S3VlanDesignWorkbench variant="ScalabilityAnalyzer" />;

export default D2S3VlanDesignWorkbench;
