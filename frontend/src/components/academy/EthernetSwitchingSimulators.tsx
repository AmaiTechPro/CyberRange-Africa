"use client";

import React, { useState } from "react";
import { Cpu, Network, Radio, ShieldCheck, ArrowRight, RotateCcw, Play } from "lucide-react";

type FramePreset = {
  id: string;
  name: string;
  dstMac: string;
  srcMac: string;
  etherType: string;
  etherLabel: string;
  payloadSize: number;
  trafficClass: "UNICAST" | "BROADCAST" | "MULTICAST";
  notes: string;
};

const FRAME_PRESETS: FramePreset[] = [
  {
    id: "ipv4-unicast",
    name: "IPv4 Unicast Data Frame",
    dstMac: "00:1A:2B:3C:4D:5E",
    srcMac: "00:50:56:A1:02:11",
    etherType: "0x0800",
    etherLabel: "IPv4 (Internet Protocol v4)",
    payloadSize: 1460,
    trafficClass: "UNICAST",
    notes: "I/G bit = 0 (Unicast), U/L bit = 0 (Globally Unique OUI). Switch checks MAC table for 00:1A:2B:3C:4D:5E."
  },
  {
    id: "arp-broadcast",
    name: "ARP Request Broadcast Frame",
    dstMac: "FF:FF:FF:FF:FF:FF",
    srcMac: "00:50:56:A1:02:11",
    etherType: "0x0806",
    etherLabel: "ARP (Address Resolution Protocol)",
    payloadSize: 46,
    trafficClass: "BROADCAST",
    notes: "All 48 destination bits = 1. Minimum payload padded to 46 bytes to satisfy 64-byte minimum Ethernet frame size."
  },
  {
    id: "ipv6-multicast",
    name: "IPv6 Neighbor Discovery Multicast",
    dstMac: "33:33:00:00:00:01",
    srcMac: "00:0C:29:88:44:22",
    etherType: "0x86DD",
    etherLabel: "IPv6 (Internet Protocol v6)",
    payloadSize: 72,
    trafficClass: "MULTICAST",
    notes: "Destination prefix 33:33 indicates IPv6 multicast (I/G bit = 1). Forwarded out all ports in VLAN unless MLD snooping is active."
  },
  {
    id: "stp-bpdu",
    name: "STP Bridge Protocol Data Unit (802.3)",
    dstMac: "01:80:C2:00:00:00",
    srcMac: "00:1E:BD:11:22:01",
    etherType: "0x0026",
    etherLabel: "IEEE 802.3 Length (38 bytes LLC/STP)",
    payloadSize: 46,
    trafficClass: "MULTICAST",
    notes: "Reserved IEEE 802.1D multicast MAC (01:80:C2:00:00:00). Consumed by switch control plane; never forwarded."
  }
];

export function EthernetFrameVisualizer() {
  const [selectedId, setSelectedId] = useState<string>(FRAME_PRESETS[0].id);
  const [activeField, setActiveField] = useState<string>("dst");

  const preset = FRAME_PRESETS.find((p) => p.id === selectedId) || FRAME_PRESETS[0];
  const firstOctet = parseInt(preset.dstMac.split(":")[0], 16);
  const igBit = firstOctet & 1;
  const ulBit = (firstOctet >> 1) & 1;
  const totalWireBytes = 8 + 6 + 6 + 2 + preset.payloadSize + 4;

  const fields = [
    { key: "preamble", label: "Preamble + SFD", bytes: "7B + 1B", value: "10101010...10101011", color: "border-slate-600 bg-slate-800/80 text-slate-200", detail: "Synchronizes receiver clock (7 bytes) and marks frame start with Start Frame Delimiter 0xAB (1 byte). Stripped before MAC lookup." },
    { key: "dst", label: "Destination MAC", bytes: "6 Bytes", value: preset.dstMac, color: "border-emerald-500/60 bg-emerald-500/15 text-emerald-300", detail: `Target L2 hardware address (${preset.trafficClass}). First byte 0x${preset.dstMac.split(":")[0]} -> I/G bit = ${igBit} (${igBit === 0 ? "Unicast" : "Group/Multicast/Broadcast"}), U/L bit = ${ulBit} (${ulBit === 0 ? "BIA/OUI" : "Locally Administered"}).` },
    { key: "src", label: "Source MAC", bytes: "6 Bytes", value: preset.srcMac, color: "border-cyan-500/60 bg-cyan-500/15 text-cyan-300", detail: "Always a Unicast Burned-In Address (BIA). Switches inspect this field FIRST on ingress to populate/refresh the CAM table." },
    { key: "type", label: "EtherType / Len", bytes: "2 Bytes", value: preset.etherType, color: "border-amber-500/60 bg-amber-500/15 text-amber-300", detail: `${preset.etherLabel}. Values >= 0x0600 (1536) indicate Ethernet II protocol type; values <= 0x05DC (1500) indicate IEEE 802.3 payload length.` },
    { key: "payload", label: "Payload + Pad", bytes: `${preset.payloadSize} Bytes`, value: `L3 PDU (${preset.payloadSize}B)`, color: "border-indigo-500/60 bg-indigo-500/15 text-indigo-300", detail: "Encapsulated IPv4/IPv6/ARP packet (46–1500 bytes standard MTU). Frames under 64 bytes total are padded to prevent runt drops." },
    { key: "fcs", label: "FCS (CRC-32)", bytes: "4 Bytes", value: "0x9A4F12C8", color: "border-rose-500/60 bg-rose-500/15 text-rose-300", detail: "32-bit Cyclic Redundancy Check calculated over Destination MAC through Payload. Corrupted frames fail CRC and are silently dropped." }
  ];

  const currentDetail = fields.find((f) => f.key === activeField) || fields[1];

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/90 p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <span className="text-[11px] font-mono uppercase tracking-wider text-emerald-400">Interactive Frame Anatomy</span>
          <h4 className="text-base font-bold text-white">IEEE 802.3 / Ethernet II Frame Inspector</h4>
        </div>
        <div className="flex flex-wrap gap-1.5">
          {FRAME_PRESETS.map((item) => (
            <button
              key={item.id}
              onClick={() => setSelectedId(item.id)}
              className={`px-2.5 py-1 rounded-lg text-xs font-semibold border transition ${
                selectedId === item.id
                  ? "border-emerald-500 bg-emerald-500/20 text-emerald-300"
                  : "border-slate-800 bg-slate-900 text-slate-400 hover:text-white"
              }`}
            >
              {item.name}
            </button>
          ))}
        </div>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2">
        {fields.map((f) => (
          <button
            key={f.key}
            onClick={() => setActiveField(f.key)}
            className={`text-left rounded-lg border p-3 transition ${f.color} ${
              activeField === f.key ? "ring-2 ring-white/40 scale-[1.01]" : "opacity-85 hover:opacity-100"
            }`}
          >
            <div className="text-[10px] font-mono uppercase opacity-80">{f.bytes}</div>
            <div className="text-xs font-bold mt-0.5">{f.label}</div>
            <div className="text-[11px] font-mono mt-1.5 truncate">{f.value}</div>
          </button>
        ))}
      </div>

      <div className="rounded-lg border border-slate-800 bg-slate-900/80 p-4 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="text-xs font-bold text-white">
            Selected Field: <span className="text-emerald-400">{currentDetail.label}</span> ({currentDetail.bytes})
          </div>
          <p className="text-xs text-slate-300 leading-relaxed">{currentDetail.detail}</p>
          <p className="text-[11px] text-slate-400 pt-1">{preset.notes}</p>
        </div>
        <div className="shrink-0 rounded-lg border border-slate-800 bg-slate-950 px-3 py-2 text-right font-mono">
          <div className="text-[10px] text-slate-400">On-Wire Frame Size</div>
          <div className="text-sm font-bold text-cyan-400">{totalWireBytes} Bytes</div>
          <div className="text-[10px] text-emerald-400">{preset.trafficClass}</div>
        </div>
      </div>
    </div>
  );
}

type MacEntry = {
  vlan: number;
  mac: string;
  type: "DYNAMIC";
  port: string;
  ageSec: number;
};

const HOSTS = [
  { name: "PC1", port: "Fa0/1", mac: "00:11:11:11:11:01", ip: "10.10.10.11" },
  { name: "PC2", port: "Fa0/2", mac: "00:22:22:22:22:02", ip: "10.10.10.12" },
  { name: "Printer", port: "Fa0/3", mac: "00:33:33:33:33:03", ip: "10.10.10.13" },
  { name: "Server", port: "Fa0/4", mac: "00:44:44:44:44:04", ip: "10.10.10.14" }
];

export function SwitchForwardingSimulator() {
  const [srcHost, setSrcHost] = useState("PC1");
  const [dstTarget, setDstTarget] = useState("PC2");
  const [macTable, setMacTable] = useState<MacEntry[]>([]);
  const [eventLog, setEventLog] = useState<string[]>([
    "SW1 booted with empty MAC Address Table (CAM). Send a frame to observe ingress learning & egress decisions."
  ]);

  const sendFrame = () => {
    const src = HOSTS.find((h) => h.name === srcHost)!;
    const isBroadcast = dstTarget === "BROADCAST";
    const dst = isBroadcast
      ? { name: "Broadcast", port: "ALL_OTHER", mac: "FF:FF:FF:FF:FF:FF" }
      : HOSTS.find((h) => h.name === dstTarget)!;

    const updated = [...macTable];
    const existingSrcIdx = updated.findIndex((e) => e.mac === src.mac);
    let learnMsg = "";
    if (existingSrcIdx >= 0) {
      updated[existingSrcIdx] = { ...updated[existingSrcIdx], port: src.port, ageSec: 300 };
      learnMsg = `[LEARN] Refreshed ${src.mac} on ${src.port} (timer reset to 300s).`;
    } else {
      updated.push({ vlan: 10, mac: src.mac, type: "DYNAMIC", port: src.port, ageSec: 300 });
      learnMsg = `[LEARN] Added ${src.mac} -> ${src.port} (VLAN 10) to MAC table.`;
    }

    let forwardMsg = "";
    if (isBroadcast) {
      const egressPorts = HOSTS.filter((h) => h.port !== src.port).map((h) => h.port).join(", ");
      forwardMsg = `[FLOOD - BROADCAST] Destination FF:FF:FF:FF:FF:FF flooded out all active VLAN 10 ports except ingress (${egressPorts}).`;
    } else {
      const dstEntry = updated.find((e) => e.mac === dst.mac);
      if (!dstEntry) {
        const egressPorts = HOSTS.filter((h) => h.port !== src.port).map((h) => h.port).join(", ");
        forwardMsg = `[FLOOD - UNKNOWN UNICAST] ${dst.mac} not in CAM table -> flooded out ${egressPorts}.`;
      } else if (dstEntry.port === src.port) {
        forwardMsg = `[FILTER] Destination ${dst.mac} resides on ingress port ${src.port} -> frame dropped/filtered.`;
      } else {
        forwardMsg = `[FORWARD - KNOWN UNICAST] Hit for ${dst.mac} -> forwarded exclusively out ${dstEntry.port}.`;
      }
    }

    setMacTable(updated);
    setEventLog((prev) => [`${src.name} (${src.port}) -> ${dst.name}: ${learnMsg} ${forwardMsg}`, ...prev.slice(0, 6)]);
  };

  const clearMacTable = () => {
    setMacTable([]);
    setEventLog(["SW1# clear mac address-table dynamic — CAM table flushed."]);
  };

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/90 p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <span className="text-[11px] font-mono uppercase tracking-wider text-cyan-400">Live Switching Engine</span>
          <h4 className="text-base font-bold text-white">Switch MAC Learning, Forwarding &amp; Flooding Simulator</h4>
        </div>
        <button
          onClick={clearMacTable}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-700 bg-slate-900 hover:bg-slate-800 text-xs text-slate-300"
        >
          <RotateCcw className="w-3.5 h-3.5" /> clear mac address-table dynamic
        </button>
      </div>

      <div className="grid sm:grid-cols-3 gap-3 items-end bg-slate-900/70 p-3.5 rounded-lg border border-slate-800">
        <div>
          <label className="block text-[11px] text-slate-400 mb-1">Source Host (Ingress)</label>
          <select
            value={srcHost}
            onChange={(e) => setSrcHost(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
          >
            {HOSTS.map((h) => (
              <option key={h.name} value={h.name}>{h.name} ({h.port} — {h.mac})</option>
            ))}
          </select>
        </div>

        <div>
          <label className="block text-[11px] text-slate-400 mb-1">Destination Target</label>
          <select
            value={dstTarget}
            onChange={(e) => setDstTarget(e.target.value)}
            className="w-full rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs text-white"
          >
            {HOSTS.map((h) => (
              <option key={h.name} value={h.name}>{h.name} ({h.mac})</option>
            ))}
            <option value="BROADCAST">ARP Broadcast (FF:FF:FF:FF:FF:FF)</option>
          </select>
        </div>

        <button
          onClick={sendFrame}
          className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs px-4 py-2"
        >
          <Play className="w-3.5 h-3.5" /> Inject Ethernet Frame
        </button>
      </div>

      <div className="grid lg:grid-cols-2 gap-4">
        <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-3.5">
          <div className="text-xs font-mono font-bold text-emerald-400 mb-2">
            SW1# show mac address-table dynamic ({macTable.length} entries)
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs font-mono">
              <thead>
                <tr className="border-b border-slate-800 text-slate-400">
                  <th className="py-1.5">VLAN</th>
                  <th className="py-1.5">MAC Address</th>
                  <th className="py-1.5">Type</th>
                  <th className="py-1.5">Ports</th>
                </tr>
              </thead>
              <tbody>
                {macTable.length === 0 ? (
                  <tr>
                    <td colSpan={4} className="py-4 text-center text-slate-500">
                      CAM Table Empty — Every unicast frame will flood until learned.
                    </td>
                  </tr>
                ) : (
                  macTable.map((row) => (
                    <tr key={row.mac} className="border-b border-slate-800/60 text-slate-200">
                      <td className="py-1.5">{row.vlan}</td>
                      <td className="py-1.5 text-cyan-300">{row.mac}</td>
                      <td className="py-1.5">{row.type}</td>
                      <td className="py-1.5 text-emerald-400 font-bold">{row.port}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>

        <div className="rounded-lg border border-slate-800 bg-slate-900/60 p-3.5 space-y-2">
          <div className="text-xs font-bold text-white">Switch Control-Plane Decision Trace</div>
          <div className="space-y-1.5 max-h-44 overflow-y-auto">
            {eventLog.map((line, i) => (
              <div key={i} className="text-[11px] font-mono leading-relaxed rounded bg-slate-950 border border-slate-800/80 p-2 text-slate-300">
                {line}
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

export function DomainBoundaryExplorer() {
  const [topology, setTopology] = useState<"HUB" | "SWITCH" | "SWITCH_ROUTER">("SWITCH_ROUTER");

  const stats = {
    HUB: {
      collisionDomains: 1,
      broadcastDomains: 1,
      duplex: "Half-Duplex (CSMA/CD Active)",
      summary: "All 4 ports share 1 single collision domain and 1 broadcast domain. Simultaneous transmissions cause collisions."
    },
    SWITCH: {
      collisionDomains: 4,
      broadcastDomains: 1,
      duplex: "Full-Duplex (Zero Collisions)",
      summary: "Each switch port forms an independent collision domain (4 total), but all ports in VLAN 1 remain in 1 shared broadcast domain."
    },
    SWITCH_ROUTER: {
      collisionDomains: 6,
      broadcastDomains: 2,
      duplex: "Full-Duplex + L3 Segmentation",
      summary: "2 switches (4 host ports + 2 router uplinks = 6 collision domains). The router's two Layer-3 interfaces split the LAN into 2 separate broadcast domains."
    }
  }[topology];

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950/90 p-5 space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <span className="text-[11px] font-mono uppercase tracking-wider text-amber-400">Collision &amp; Broadcast Boundaries</span>
          <h4 className="text-base font-bold text-white">Collision Domain &amp; Broadcast Domain Explorer</h4>
        </div>
        <div className="flex gap-1.5">
          {(["HUB", "SWITCH", "SWITCH_ROUTER"] as const).map((mode) => (
            <button
              key={mode}
              onClick={() => setTopology(mode)}
              className={`px-3 py-1 rounded-lg text-xs font-semibold border transition ${
                topology === mode
                  ? "border-amber-500 bg-amber-500/20 text-amber-300"
                  : "border-slate-800 bg-slate-900 text-slate-400 hover:text-white"
              }`}
            >
              {mode === "HUB" ? "Legacy Hub (L1)" : mode === "SWITCH" ? "Layer-2 Switch" : "2 Switches + Router"}
            </button>
          ))}
        </div>
      </div>

      <div className="grid sm:grid-cols-3 gap-3">
        <div className="rounded-lg border border-cyan-500/30 bg-cyan-500/10 p-3.5">
          <div className="text-[11px] text-cyan-300 font-semibold flex items-center gap-1.5">
            <Network className="w-3.5 h-3.5" /> Collision Domains
          </div>
          <div className="text-2xl font-extrabold text-white mt-1">{stats.collisionDomains}</div>
          <div className="text-[11px] text-slate-300 mt-1">{stats.duplex}</div>
        </div>
        <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3.5">
          <div className="text-[11px] text-amber-300 font-semibold flex items-center gap-1.5">
            <Radio className="w-3.5 h-3.5" /> Broadcast Domains
          </div>
          <div className="text-2xl font-extrabold text-white mt-1">{stats.broadcastDomains}</div>
          <div className="text-[11px] text-slate-300 mt-1">Terminated at Router / VLAN boundaries</div>
        </div>
        <div className="rounded-lg border border-slate-800 bg-slate-900/80 p-3.5">
          <div className="text-[11px] text-emerald-400 font-semibold flex items-center gap-1.5">
            <ShieldCheck className="w-3.5 h-3.5" /> CCNA Rule of Thumb
          </div>
          <p className="text-xs text-slate-300 mt-1 leading-relaxed">{stats.summary}</p>
        </div>
      </div>
    </div>
  );
}
