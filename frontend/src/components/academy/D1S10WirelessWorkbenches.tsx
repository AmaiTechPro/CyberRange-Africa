"use client";

import React, { useState } from "react";

export function RFVisualizer() {
  const [band, setBand] = useState<"2.4" | "5" | "6">("5");
  const specs = {
    "2.4": "2.4 GHz (~12.5 cm wavelength): Longest range & best wall penetration, only 3 non-overlapping 20 MHz channels (1, 6, 11), highest interference.",
    "5": "5 GHz (~6 cm wavelength): Higher throughput, 25 non-overlapping 20 MHz channels (UNII-1/2/2e/3), DFS radar rules, moderate range.",
    "6": "6 GHz / Wi-Fi 6E (~5 cm wavelength): Up to 1,200 MHz clean spectrum (59 x 20 MHz channels), WPA3 mandatory, zero legacy 802.11a/b/g/n/ac clients.",
  };
  return (
    <div className="rounded-2xl border border-cyan-500/30 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-extrabold text-white">RF Visualizer (Frequency, Wavelength &amp; Attenuation)</h3>
        <div className="flex gap-1">
          {(["2.4", "5", "6"] as const).map((b) => (
            <button key={b} type="button" onClick={() => setBand(b)} className={`px-2.5 py-1 rounded font-mono font-bold ${band === b ? "bg-emerald-500 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
              {b} GHz
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-cyan-200">{specs[band]}</div>
    </div>
  );
}

export function ChannelUtilizationExplorer() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">Channel Utilization Explorer (Non-Overlapping Channels &amp; Bonding)</h3>
      <div className="grid sm:grid-cols-2 gap-2 font-mono text-[11px]">
        <div className="p-3 rounded-xl bg-slate-950 border border-amber-500/30 text-amber-300">
          2.4 GHz Plan: Strictly 20 MHz width on Channels 1 (2412 MHz), 6 (2437 MHz), and 11 (2462 MHz) to prevent Adjacent-Channel Interference.
        </div>
        <div className="p-3 rounded-xl bg-slate-950 border border-cyan-500/30 text-cyan-200">
          5 GHz Plan: 20 MHz or 40 MHz bonded channels across UNII-1 (36-48) &amp; UNII-3 (149-165); verify DFS radar events on UNII-2/2e (52-144).
        </div>
      </div>
    </div>
  );
}

export function SSIDExplorer() {
  const [hidden, setHidden] = useState(false);
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex items-center justify-between">
        <h3 className="text-base font-extrabold text-white">SSID &amp; Beacon Explorer (BSSID / ESSID)</h3>
        <button type="button" onClick={() => setHidden((h) => !h)} className="px-2.5 py-1 rounded bg-slate-950 border border-slate-700 text-cyan-300 font-bold">
          {hidden ? "Broadcast SSID: Suppressed (Null)" : "Broadcast SSID: Enabled (100ms Beacon)"}
        </button>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-emerald-300">
        {hidden
          ? "Suppressed SSID sends null length in Beacon frames; clients must transmit active Probe Requests containing the SSID name (not a security boundary)."
          : "AP advertises ESSID 'Corp-Enterprise' every 102.4 ms (1 TU = 1024 us) mapped to radio BSSID MAC & VLAN 20."}
      </div>
    </div>
  );
}

export function WLANSimulator() {
  const [stage, setStage] = useState(0);
  const stages = [
    "1. Passive/Active Scanning: Client listens for Beacons or sends Probe Request -> receives Probe Response.",
    "2. 802.11 Authentication: Open System Auth Request -> Auth Response (Success).",
    "3. 802.11 Association: Client sends Association Request (supported rates, RSN/WPA3 IE) -> AP assigns AID in Association Response.",
    "4. 802.1X / WPA3-Enterprise 4-Way Handshake: RADIUS authenticates user -> PTK/GTK session keys installed -> data port unblocked.",
  ];
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-extrabold text-white">WLAN Client Association &amp; Security Simulator</h3>
        <div className="flex gap-1">
          {stages.map((_, i) => (
            <button key={i} type="button" onClick={() => setStage(i)} className={`px-2.5 py-1 rounded font-bold ${stage === i ? "bg-cyan-400 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
              Phase {i + 1}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-cyan-200">{stages[stage]}</div>
    </div>
  );
}

export function AccessPointExplorer() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">Access Point Explorer (Autonomous vs Lightweight LAP)</h3>
      <div className="grid sm:grid-cols-2 gap-2 font-mono text-[11px]">
        <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 text-slate-200">
          Autonomous AP: Self-contained control &amp; data plane; configured individually via CLI/GUI; bridges SSIDs directly to switch trunk VLANs.
        </div>
        <div className="p-3 rounded-xl bg-slate-950 border border-emerald-500/30 text-emerald-300">
          Lightweight AP (LAP): Split-MAC architecture; forms CAPWAP Control (UDP/5246) &amp; Data (UDP/5247) tunnels to WLC for zero-touch policy &amp; RRM.
        </div>
      </div>
    </div>
  );
}

export function ControllerExplorer() {
  const [arch, setArch] = useState("central");
  const modes: Record<string, string> = {
    central: "Centralized WLC: Data-plane CAPWAP traffic tunnels back to core WLC; ideal for campus mobility & central policy inspection.",
    flexconnect: "FlexConnect (Branch): Local switching at branch switch when WAN goes down; CAPWAP control stays over WAN to HQ WLC.",
    embedded: "Embedded / Cloud-Managed (Catalyst 9800 / Meraki): Distributed or cloud control plane with local VLAN switching at access switch.",
  };
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-extrabold text-white">Enterprise Wireless Controller &amp; Architecture Explorer</h3>
        <div className="flex gap-1">
          {[
            { id: "central", label: "Centralized WLC" },
            { id: "flexconnect", label: "FlexConnect" },
            { id: "embedded", label: "Cloud / Embedded" },
          ].map((m) => (
            <button key={m.id} type="button" onClick={() => setArch(m.id)} className={`px-2.5 py-1 rounded font-bold ${arch === m.id ? "bg-emerald-500 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
              {m.label}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-amber-300">{modes[arch]}</div>
    </div>
  );
}

export function RoamingSimulator() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">Wireless Roaming Simulator (ESS Intra-Controller &amp; 802.11r/k/v)</h3>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-cyan-200">
        Client RSSI drops below -70 dBm on AP-1 -&gt; 802.11k Neighbor Report identifies AP-2 -&gt; 802.11r Fast Transition (FT) reassociates in &lt;50 ms without VoIP drop.
      </div>
    </div>
  );
}

export function InterferenceAnalyzer() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">RF Interference &amp; SNR Analyzer</h3>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-amber-300">
        SNR = Signal (e.g., -62 dBm) - Noise Floor (-92 dBm) = 30 dB SNR. Co-channel contention (CSMA/CA), non-802.11 microwaves/Bluetooth, and channel bonding degrade airtime.
      </div>
    </div>
  );
}

export function WirelessCoveragePlanner() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">Wireless Coverage &amp; Cell Overlap Planner</h3>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-emerald-300">
        Target cell edge: -67 dBm for voice/video with 15-20% cell overlap, staggered 5 GHz channel reuse (36, 40, 44, 48, 149, 153, 157, 161), and reduced Tx power.
      </div>
    </div>
  );
}

export function EnterpriseWLANDesigner() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">Enterprise WLAN Segmentation &amp; Security Designer</h3>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-cyan-200">
        SSID 1: Corp-Staff (VLAN 20, WPA3-Enterprise 802.1X/RADIUS) | SSID 2: Corp-Guest (VLAN 99, Captive Portal + Internet-Only ACL) | AP Mgmt: VLAN 10 (PoE+ 802.3at).
      </div>
    </div>
  );
}

export function WLANPacketJourneyVisualizer() {
  return (
    <div className="rounded-2xl border border-cyan-500/30 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">WLAN Packet Journey Visualizer (802.11 Wireless -&gt; CAPWAP -&gt; 802.3 Ethernet)</h3>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-emerald-300">
        Wireless Client (802.11 3-Address Frame) -&gt; Lightweight AP encapsulates in CAPWAP UDP/5247 -&gt; Access Switch (PoE+) -&gt; WLC decapsulates to 802.1Q VLAN Trunk -&gt; Core Router.
      </div>
    </div>
  );
}

export function D1S10CompleteWorkbenchSuite() {
  return (
    <div className="space-y-4">
      <WLANPacketJourneyVisualizer />
      <div className="grid lg:grid-cols-2 gap-4">
        <RFVisualizer />
        <ChannelUtilizationExplorer />
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        <SSIDExplorer />
        <WLANSimulator />
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        <AccessPointExplorer />
        <ControllerExplorer />
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        <RoamingSimulator />
        <InterferenceAnalyzer />
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        <WirelessCoveragePlanner />
        <EnterpriseWLANDesigner />
      </div>
    </div>
  );
}
