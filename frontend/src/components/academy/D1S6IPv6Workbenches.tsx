"use client";

import React, { useMemo, useState } from "react";
import { Globe, RefreshCw } from "lucide-react";

function expandIpv6(input: string): string | null {
  const clean = input.trim().toLowerCase().split("/")[0];
  if (!clean) return null;
  const parts = clean.split("::");
  if (parts.length > 2) return null;
  const left = parts[0] ? parts[0].split(":") : [];
  const right = parts.length === 2 && parts[1] ? parts[1].split(":") : [];
  if (parts.length === 1 && left.length !== 8) return null;
  if (parts.length === 2 && left.length + right.length >= 8) return null;
  const missing = parts.length === 2 ? 8 - (left.length + right.length) : 0;
  const hextets = [...left, ...Array(missing).fill("0"), ...right];
  if (hextets.length !== 8) return null;
  for (const h of hextets) {
    if (!/^[0-9a-f]{1,4}$/.test(h)) return null;
  }
  return hextets.map((h) => h.padStart(4, "0")).join(":");
}

function compressIpv6(expanded: string): string {
  const stripped = expanded.split(":").map((h) => h.replace(/^0+/, "") || "0");
  let bestStart = -1;
  let bestLen = 0;
  let curStart = -1;
  let curLen = 0;
  for (let i = 0; i < 8; i++) {
    if (stripped[i] === "0") {
      if (curStart === -1) curStart = i;
      curLen++;
      if (curLen > bestLen) {
        bestStart = curStart;
        bestLen = curLen;
      }
    } else {
      curStart = -1;
      curLen = 0;
    }
  }
  if (bestLen < 2) return stripped.join(":");
  return `${stripped.slice(0, bestStart).join(":")}::${stripped.slice(bestStart + bestLen).join(":")}`;
}

export function IPv6AddressExplorer() {
  const [addr, setAddr] = useState("2001:0db8:85a3:0042:021a:2bff:fe3c:4d5e");
  const expanded = useMemo(() => expandIpv6(addr), [addr]);
  const hextets = expanded ? expanded.split(":") : [];

  return (
    <div className="rounded-2xl border border-cyan-500/30 bg-slate-900/85 p-5 space-y-4">
      <div className="flex items-center justify-between">
        <h3 className="text-base font-extrabold text-white inline-flex items-center gap-2">
          <Globe className="w-4 h-4 text-cyan-400" /> IPv6 Address Explorer (128-Bit Hextet &amp; Nibble Anatomy)
        </h3>
        <span className="text-[11px] font-mono text-emerald-400">D1-S6 Exclusive</span>
      </div>
      <input
        type="text"
        value={addr}
        onChange={(e) => setAddr(e.target.value)}
        className="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 font-mono text-xs text-cyan-200"
      />
      {expanded ? (
        <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-2 text-center font-mono text-xs">
          {hextets.map((h, idx) => {
            const role = idx < 3 ? "Global Prefix (/48)" : idx === 3 ? "Subnet ID (/64)" : "Interface ID (64b)";
            const border = idx < 3 ? "border-cyan-500/40" : idx === 3 ? "border-amber-500/40" : "border-emerald-500/40";
            return (
              <div key={idx} className={`rounded-xl border ${border} bg-slate-950 p-2.5 space-y-1`}>
                <div className="text-[10px] text-slate-400">Hextet {idx + 1}</div>
                <div className="text-sm font-extrabold text-white">{h}</div>
                <div className="text-[10px] text-slate-400">{parseInt(h, 16).toString(2).padStart(16, "0")}</div>
                <div className="text-[10px] text-cyan-300">{role}</div>
              </div>
            );
          })}
        </div>
      ) : (
        <div className="text-xs text-rose-300">Enter a valid IPv6 address to inspect its 8 16-bit hextets.</div>
      )}
    </div>
  );
}

export function IPv6CompressionTrainer() {
  const samples = [
    { full: "2001:0db8:0000:0000:0001:0000:0000:0001", expected: "2001:db8::1:0:0:1" },
    { full: "fe80:0000:0000:0000:020c:29ff:fe1b:0004", expected: "fe80::20c:29ff:fe1b:4" },
    { full: "fd00:0010:0000:0000:0000:0000:0000:00ff", expected: "fd00:10::ff" },
    { full: "2001:0db8:0000:00a0:0000:0000:0000:0001", expected: "2001:db8:0:a0::1" },
  ];
  const [idx, setIdx] = useState(0);
  const [attempt, setAttempt] = useState("");
  const [result, setResult] = useState<string | null>(null);

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex items-center justify-between">
        <h3 className="text-base font-extrabold text-white">IPv6 Compression Trainer (RFC 5952)</h3>
        <button
          type="button"
          onClick={() => { setResult(null); setAttempt(""); setIdx((i) => (i + 1) % samples.length); }}
          className="text-cyan-300 font-bold inline-flex items-center gap-1"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Next Address
        </button>
      </div>
      <div className="font-mono text-sm text-amber-300 bg-slate-950 p-3 rounded-xl border border-slate-800">{samples[idx].full}</div>
      <div className="flex gap-2">
        <input
          type="text"
          value={attempt}
          onChange={(e) => setAttempt(e.target.value)}
          placeholder="Type canonical RFC 5952 compressed address..."
          className="flex-1 rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 font-mono text-cyan-200"
        />
        <button
          type="button"
          onClick={() =>
            setResult(
              attempt.trim().toLowerCase() === samples[idx].expected
                ? "PASS: Canonical RFC 5952 compression verified."
                : `Incorrect. Canonical form: ${samples[idx].expected}`
            )
          }
          className="px-4 py-2 rounded-xl bg-emerald-500 text-slate-950 font-extrabold"
        >
          Check
        </button>
      </div>
      {result && <div className="font-semibold text-emerald-300">{result}</div>}
    </div>
  );
}

export function IPv6ExpansionTrainer() {
  const samples = [
    { short: "2001:db8:acad::10", expected: "2001:0db8:acad:0000:0000:0000:0000:0010" },
    { short: "fe80::1", expected: "fe80:0000:0000:0000:0000:0000:0000:0001" },
    { short: "ff02::1:ff00:2a", expected: "ff02:0000:0000:0000:0000:0001:ff00:002a" },
  ];
  const [idx, setIdx] = useState(0);
  const [attempt, setAttempt] = useState("");
  const [result, setResult] = useState<string | null>(null);

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex items-center justify-between">
        <h3 className="text-base font-extrabold text-white">IPv6 Expansion Trainer (Full 32-Nibble Form)</h3>
        <button
          type="button"
          onClick={() => { setResult(null); setAttempt(""); setIdx((i) => (i + 1) % samples.length); }}
          className="text-cyan-300 font-bold inline-flex items-center gap-1"
        >
          <RefreshCw className="w-3.5 h-3.5" /> Next Address
        </button>
      </div>
      <div className="font-mono text-sm text-cyan-300 bg-slate-950 p-3 rounded-xl border border-slate-800">{samples[idx].short}</div>
      <div className="flex gap-2">
        <input
          type="text"
          value={attempt}
          onChange={(e) => setAttempt(e.target.value)}
          placeholder="Expand all 8 hextets with leading zeros..."
          className="flex-1 rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 font-mono text-emerald-200"
        />
        <button
          type="button"
          onClick={() =>
            setResult(
              attempt.trim().toLowerCase() === samples[idx].expected
                ? "PASS: Full 128-bit expansion verified."
                : `Incorrect. Full expansion: ${samples[idx].expected}`
            )
          }
          className="px-4 py-2 rounded-xl bg-emerald-500 text-slate-950 font-extrabold"
        >
          Check
        </button>
      </div>
      {result && <div className="font-semibold text-emerald-300">{result}</div>}
    </div>
  );
}

export function EUI64Generator() {
  const [mac, setMac] = useState("00:1A:2B:3C:4D:5E");
  const clean = mac.replace(/[^0-9a-fA-F]/g, "").toLowerCase();
  const valid = clean.length === 12;
  const b0 = valid ? (parseInt(clean.slice(0, 2), 16) ^ 0x02).toString(16).padStart(2, "0") : "";
  const iid = valid ? `${b0}${clean.slice(2, 4)}:${clean.slice(4, 6)}ff:fe${clean.slice(6, 8)}:${clean.slice(8, 12)}` : "";

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">EUI-64 Interface ID Generator</h3>
      <input
        type="text"
        value={mac}
        onChange={(e) => setMac(e.target.value)}
        className="w-full rounded-xl bg-slate-950 border border-slate-700 px-3 py-2 font-mono text-cyan-200"
      />
      {valid ? (
        <div className="grid sm:grid-cols-3 gap-2 font-mono">
          <div className="p-3 rounded-xl bg-slate-950 border border-slate-800">
            <div className="text-slate-400">1. Insert FFFE</div>
            <div className="text-white">{clean.slice(0, 6)}fffe{clean.slice(6)}</div>
          </div>
          <div className="p-3 rounded-xl bg-slate-950 border border-slate-800">
            <div className="text-slate-400">2. Flip 7th Bit (U/L)</div>
            <div className="text-amber-300">0x{clean.slice(0, 2)} -&gt; 0x{b0}</div>
          </div>
          <div className="p-3 rounded-xl bg-slate-950 border border-slate-800">
            <div className="text-slate-400">3. Link-Local IPv6</div>
            <div className="text-emerald-300">{compressIpv6(`fe80:0000:0000:0000:${iid}`)}/64</div>
          </div>
        </div>
      ) : (
        <div className="text-rose-300">Enter 12 hexadecimal digits for the MAC address.</div>
      )}
    </div>
  );
}

export function NeighborDiscoveryVisualizer() {
  const [step, setStep] = useState(0);
  const steps = [
    { type: "ICMPv6 Type 133 - RS", title: "Router Solicitation (RS)", src: "Host (FE80::10)", dst: "FF02::2 (All Routers)", note: "Host joins link and requests immediate Router Advertisement parameters." },
    { type: "ICMPv6 Type 134 - RA", title: "Router Advertisement (RA)", src: "R1 (FE80::1)", dst: "FF02::1 (All Nodes)", note: "Router advertises /64 prefix, default gateway, MTU, and A/O/M flags." },
    { type: "ICMPv6 Type 135 - NS (DAD)", title: "Duplicate Address Detection (DAD)", src: ":: (Unspecified)", dst: "FF02::1:FF00:10 (Solicited-Node)", note: "Host verifies tentative address uniqueness before marking it Preferred." },
    { type: "ICMPv6 Type 135/136 - NS/NA", title: "Layer 2 MAC Resolution (Replaces ARP)", src: "Host (FE80::10)", dst: "FF02::1:FF00:1 -> Unicast NA", note: "Solicited-Node Multicast resolves target MAC without broadcast storms." },
  ];
  const cur = steps[step];

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-extrabold text-white">Neighbor Discovery Protocol (NDP) Visualizer</h3>
        <div className="flex gap-1">
          {steps.map((_, i) => (
            <button
              key={i}
              type="button"
              onClick={() => setStep(i)}
              className={`px-2.5 py-1 rounded font-bold ${step === i ? "bg-cyan-400 text-slate-950" : "bg-slate-950 text-slate-300"}`}
            >
              Step {i + 1}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-4 space-y-1.5">
        <div className="font-mono text-cyan-300 font-bold">{cur.type} - {cur.title}</div>
        <div className="font-mono text-slate-300">Source: {cur.src} | Destination: {cur.dst}</div>
        <p className="text-slate-400">{cur.note}</p>
      </div>
    </div>
  );
}

export function SLAACSimulator() {
  const [aFlag, setAFlag] = useState(true);
  const [oFlag, setOFlag] = useState(false);
  const [mFlag, setMFlag] = useState(false);

  const mode =
    mFlag && !aFlag
      ? "Stateful DHCPv6 Only (DHCPv6 assigns both IPv6 address & DNS)"
      : aFlag && oFlag && !mFlag
      ? "Stateless DHCPv6 (SLAAC generates IPv6 address; DHCPv6 provides DNS/options)"
      : aFlag && !oFlag && !mFlag
      ? "Pure SLAAC (Host builds /64 address from RA prefix + RDNSS)"
      : "Hybrid / Custom Flag Combination";

  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">SLAAC &amp; DHCPv6 RA Flag Simulator</h3>
      <div className="flex flex-wrap gap-3">
        <label className="inline-flex items-center gap-2 font-mono text-slate-200">
          <input type="checkbox" checked={aFlag} onChange={(e) => setAFlag(e.target.checked)} /> A-Flag (Autonomous)
        </label>
        <label className="inline-flex items-center gap-2 font-mono text-slate-200">
          <input type="checkbox" checked={oFlag} onChange={(e) => setOFlag(e.target.checked)} /> O-Flag (Other Config)
        </label>
        <label className="inline-flex items-center gap-2 font-mono text-slate-200">
          <input type="checkbox" checked={mFlag} onChange={(e) => setMFlag(e.target.checked)} /> M-Flag (Managed)
        </label>
      </div>
      <div className="rounded-xl bg-slate-950 border border-emerald-500/30 p-3.5 text-emerald-300 font-bold">
        Active Host Provisioning Mode: {mode}
      </div>
    </div>
  );
}

export function IPv6PacketAnalyzer() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">IPv6 Fixed 40-Byte Header Analyzer</h3>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 font-mono">
        <div className="p-2.5 rounded-lg bg-slate-950 border border-slate-800">Version: 6 (4 bits)</div>
        <div className="p-2.5 rounded-lg bg-slate-950 border border-slate-800">Traffic Class (8 bits)</div>
        <div className="p-2.5 rounded-lg bg-slate-950 border border-slate-800">Flow Label (20 bits)</div>
        <div className="p-2.5 rounded-lg bg-slate-950 border border-slate-800">Payload Length (16 bits)</div>
        <div className="p-2.5 rounded-lg bg-slate-950 border border-slate-800">Next Header (8 bits)</div>
        <div className="p-2.5 rounded-lg bg-slate-950 border border-slate-800">Hop Limit (8 bits)</div>
        <div className="p-2.5 rounded-lg bg-slate-950 border border-cyan-500/30">Source IPv6 (128 bits)</div>
        <div className="p-2.5 rounded-lg bg-slate-950 border border-emerald-500/30">Dest IPv6 (128 bits)</div>
      </div>
    </div>
  );
}

export function DualStackExplorer() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">Dual-Stack Cisco IOS Interface Explorer</h3>
      <pre className="rounded-xl bg-slate-950 border border-slate-800 p-3.5 font-mono text-[11px] text-cyan-200 overflow-x-auto">{`ipv6 unicast-routing
!
interface GigabitEthernet0/0
 description Enterprise LAN Dual-Stack Gateway
 ip address 10.10.20.1 255.255.255.0
 ipv6 address 2001:db8:acad:20::1/64
 ipv6 address fe80::1 link-local
 no shutdown`}</pre>
    </div>
  );
}

export function IPv6RouteVisualizer() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">IPv6 Routing &amp; Link-Local Next-Hop Visualizer</h3>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3.5 font-mono text-[11px] text-emerald-300 space-y-1">
        <div>R1(config)# ipv6 route 2001:db8:acad:99::/64 GigabitEthernet0/1 fe80::2</div>
        <div className="text-slate-400">
          Rule: Whenever the next-hop is a Link-Local address (FE80::/10), Cisco IOS strictly requires the outgoing exit interface because FE80::/10 is ambiguous across multiple links.
        </div>
      </div>
    </div>
  );
}

export function D1S6CompleteWorkbenchSuite() {
  return (
    <div className="space-y-4">
      <IPv6AddressExplorer />
      <div className="grid lg:grid-cols-2 gap-4">
        <IPv6CompressionTrainer />
        <IPv6ExpansionTrainer />
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        <EUI64Generator />
        <SLAACSimulator />
      </div>
      <NeighborDiscoveryVisualizer />
      <IPv6PacketAnalyzer />
      <div className="grid lg:grid-cols-2 gap-4">
        <DualStackExplorer />
        <IPv6RouteVisualizer />
      </div>
    </div>
  );
}
