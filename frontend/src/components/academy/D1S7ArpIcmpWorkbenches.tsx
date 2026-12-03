"use client";

import React, { useState } from "react";
import { Activity, ArrowRight, Network, Radio, Search, ShieldAlert, Terminal } from "lucide-react";

export function ARPVisualizer() {
  const [phase, setPhase] = useState<"request" | "reply" | "gratuitous">("request");
  return (
    <div className="rounded-2xl border border-cyan-500/30 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-extrabold text-white inline-flex items-center gap-2">
          <Radio className="w-4 h-4 text-cyan-400" /> ARP Visualizer (Broadcast Request, Unicast Reply &amp; GARP)
        </h3>
        <div className="flex gap-1.5">
          {[
            { id: "request", label: "ARP Request (FF:FF:FF:FF:FF:FF)" },
            { id: "reply", label: "ARP Reply (Unicast)" },
            { id: "gratuitous", label: "Gratuitous ARP" },
          ].map((p) => (
            <button
              key={p.id}
              type="button"
              onClick={() => setPhase(p.id as typeof phase)}
              className={`px-2.5 py-1 rounded font-bold ${phase === p.id ? "bg-emerald-500 text-slate-950" : "bg-slate-950 text-slate-300"}`}
            >
              {p.label}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3.5 font-mono text-cyan-200 space-y-1">
        {phase === "request" && (
          <>
            <div>L2 Frame: Src MAC 0011.2233.4401 -&gt; Dst MAC FFFF.FFFF.FFFF (Broadcast) | EtherType 0x0806</div>
            <div>ARP Payload: Who has 10.10.10.1? Tell 10.10.10.50 (Target MAC 0000.0000.0000)</div>
          </>
        )}
        {phase === "reply" && (
          <>
            <div>L2 Frame: Src MAC 0050.5699.0001 -&gt; Dst MAC 0011.2233.4401 (Unicast) | EtherType 0x0806</div>
            <div>ARP Payload: 10.10.10.1 is at 0050.5699.0001</div>
          </>
        )}
        {phase === "gratuitous" && (
          <>
            <div>L2 Frame: Src MAC 0050.5699.0001 -&gt; Dst MAC FFFF.FFFF.FFFF (Broadcast) | EtherType 0x0806</div>
            <div>GARP Payload: Sender IP = Target IP = 10.10.10.1 — detects IP conflicts &amp; updates neighbor caches</div>
          </>
        )}
      </div>
    </div>
  );
}

export function ARPTableExplorer() {
  const entries = [
    { ip: "10.10.10.1", mac: "0050.5699.0001", age: "14 min", type: "ARPA", iface: "Gi0/0 (Default GW)" },
    { ip: "10.10.10.25", mac: "0011.2233.4419", age: "2 min", type: "ARPA", iface: "Gi0/0 (Local Host)" },
    { ip: "10.10.10.254", mac: "ca01.0abc.0000", age: "-", type: "ARPA", iface: "Router Local Interface" },
  ];
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">ARP Table Explorer (show ip arp)</h3>
      <div className="overflow-x-auto">
        <table className="w-full text-left font-mono text-[11px]">
          <thead className="text-slate-400 border-b border-slate-800">
            <tr><th className="py-1.5">IP Address</th><th>Age</th><th>MAC Address</th><th>Interface</th></tr>
          </thead>
          <tbody className="divide-y divide-slate-800/70 text-cyan-200">
            {entries.map((e) => (
              <tr key={e.ip}><td className="py-1.5">{e.ip}</td><td>{e.age}</td><td>{e.mac}</td><td>{e.iface}</td></tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

export function MACResolutionSimulator() {
  const [targetIp, setTargetIp] = useState("192.168.50.10");
  const isLocal = targetIp.startsWith("10.10.10.");
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">MAC Resolution Simulator (Local vs Remote Subnet)</h3>
      <div className="flex items-center gap-2">
        <span className="text-slate-400">Host A (10.10.10.50/24) pings:</span>
        <input
          type="text"
          value={targetIp}
          onChange={(e) => setTargetIp(e.target.value)}
          className="rounded-xl bg-slate-950 border border-slate-700 px-3 py-1.5 font-mono text-emerald-300"
        />
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-amber-300">
        {isLocal
          ? `Same /24 subnet: Host A ARPs directly for ${targetIp} and sets L2 destination MAC to ${targetIp}'s MAC.`
          : `Remote subnet: IP packet keeps Dst IP = ${targetIp}, but Host A ARPs for Default Gateway 10.10.10.1 and sets L2 Dst MAC to Gateway's MAC!`}
      </div>
    </div>
  );
}

export function ICMPPacketExplorer() {
  const [code, setCode] = useState("echo");
  const map: Record<string, { typeCode: string; detail: string }> = {
    echo: { typeCode: "Type 8 / Code 0 (Request) | Type 0 / Code 0 (Reply)", detail: "Used by ping to measure round-trip reachability." },
    unreach: { typeCode: "Type 3 / Code 0 (Net) | Code 1 (Host) | Code 3 (Port)", detail: "Sent by router or host when packet cannot be delivered." },
    ttl: { typeCode: "Type 11 / Code 0 (TTL Expired in Transit)", detail: "Sent when a router decrements IPv4 TTL from 1 to 0; drives traceroute." },
  };
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-extrabold text-white">ICMP Packet Explorer</h3>
        <div className="flex gap-1.5">
          {[
            { id: "echo", label: "Echo (8/0)" },
            { id: "unreach", label: "Unreachable (3)" },
            { id: "ttl", label: "TTL Exceeded (11/0)" },
          ].map((b) => (
            <button
              key={b.id}
              type="button"
              onClick={() => setCode(b.id)}
              className={`px-2.5 py-1 rounded font-bold ${code === b.id ? "bg-cyan-400 text-slate-950" : "bg-slate-950 text-slate-300"}`}
            >
              {b.label}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3.5 font-mono text-cyan-200 space-y-1">
        <div>{map[code].typeCode}</div>
        <div className="text-slate-400">{map[code].detail}</div>
      </div>
    </div>
  );
}

export function PingSimulator() {
  const [status, setStatus] = useState("!!!!! (100% success rate — RTT min/avg/max = 1/2/4 ms)");
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex items-center justify-between">
        <h3 className="text-base font-extrabold text-white">Ping Simulator (ICMP Echo / Reply &amp; Cisco Symbols)</h3>
        <div className="flex gap-1.5">
          <button type="button" onClick={() => setStatus("!!!!! (100% success rate — 5/5 Echo Replies received)")} className="px-2.5 py-1 rounded bg-emerald-500 text-slate-950 font-bold">Success (!)</button>
          <button type="button" onClick={() => setStatus("..... (0% success rate — Timed out waiting for Echo Reply)")} className="px-2.5 py-1 rounded bg-slate-950 border border-slate-700 text-amber-300 font-bold">Timeout (.)</button>
          <button type="button" onClick={() => setStatus("UUUUU (0% success rate — Destination Unreachable received)")} className="px-2.5 py-1 rounded bg-slate-950 border border-slate-700 text-rose-300 font-bold">Unreachable (U)</button>
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-emerald-300">{status}</div>
    </div>
  );
}

export function TracerouteSimulator() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">Traceroute Simulator (Incremental TTL 1, 2, 3...)</h3>
      <pre className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-[11px] text-cyan-200">{`1  10.10.10.1     2 ms   1 ms   1 ms   (ICMP Type 11 Code 0: TTL=1 -> 0 at Gateway)
2  172.16.12.2    6 ms   5 ms   5 ms   (ICMP Type 11 Code 0: TTL=2 -> 0 at Core R2)
3  192.168.50.10  9 ms   8 ms   8 ms   (ICMP Type 0 Code 0: Echo Reply from Target)`}</pre>
    </div>
  );
}

export function NeighborDiscoverySimulator() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">IPv6 Neighbor Discovery Simulator (NDP)</h3>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-emerald-300">
        NS (Type 135) sent to Solicited-Node Multicast FF02::1:FFXX:XXXX -&gt; NA (Type 136) returns 64-bit MAC &amp; updates Neighbor Cache (REACHABLE/STALE).
      </div>
    </div>
  );
}

export function ICMPv6Analyzer() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">ICMPv6 Analyzer (Next Header 58)</h3>
      <div className="grid sm:grid-cols-2 gap-2 font-mono text-[11px]">
        <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 text-rose-300">Error (Types 1-4): Unreachable (1), Packet Too Big / PMTUD (2), Time Exceeded (3)</div>
        <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 text-cyan-300">Informational (Types 128-137): Echo Req/Rep (128/129), RS (133), RA (134), NS (135), NA (136)</div>
      </div>
    </div>
  );
}

export function PacketJourneyExplorer() {
  const [stage, setStage] = useState(0);
  const stages = [
    "1. Host A checks subnet mask -> determines target is remote -> looks up Gateway 10.10.10.1.",
    "2. Host A checks ARP table for 10.10.10.1; on miss, sends broadcast ARP Request (FF:FF:FF:FF:FF:FF) via Switch.",
    "3. Gateway responds with unicast ARP Reply; Host A caches Gateway MAC and sends ICMP Echo Request.",
    "4. Switch forwards frame by MAC table; Gateway decrements TTL, rewrites L2 frame headers, and routes to remote subnet.",
    "5. Remote host replies; return path traverses gateway and switch back to Host A with ICMP Echo Reply.",
  ];
  return (
    <div className="rounded-2xl border border-cyan-500/30 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-extrabold text-white">End-to-End Packet Journey Explorer (Host -&gt; Switch -&gt; Gateway -&gt; Remote)</h3>
        <div className="flex gap-1">
          {stages.map((_, i) => (
            <button key={i} type="button" onClick={() => setStage(i)} className={`px-2 py-1 rounded font-bold ${stage === i ? "bg-emerald-500 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
              H{i + 1}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3.5 font-mono text-emerald-300">{stages[stage]}</div>
    </div>
  );
}

export function ConnectivityTroubleshooter() {
  const [symptom, setSymptom] = useState("gateway");
  const fixes: Record<string, string> = {
    gateway: "Symptom: Local ping works, remote ping fails -> Verify default gateway IP, subnet mask, and 'show ip route' on router.",
    arp: "Symptom: ARP entry incomplete / missing -> Check switch port VLAN/shutdown state, cable/duplex, or host firewall/ACL.",
    icmp: "Symptom: Traceroute stops with '*' or Echo fails -> Check ACLs blocking ICMP Echo/Time Exceeded or missing return route.",
  };
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-extrabold text-white">Connectivity Troubleshooter</h3>
        <div className="flex gap-1.5">
          {[
            { id: "gateway", label: "Gateway Fault" },
            { id: "arp", label: "ARP Fault" },
            { id: "icmp", label: "ICMP / ACL Fault" },
          ].map((s) => (
            <button key={s.id} type="button" onClick={() => setSymptom(s.id)} className={`px-2.5 py-1 rounded font-bold ${symptom === s.id ? "bg-amber-400 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
              {s.label}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3.5 font-mono text-amber-300">{fixes[symptom]}</div>
    </div>
  );
}

export function D1S7CompleteWorkbenchSuite() {
  return (
    <div className="space-y-4">
      <PacketJourneyExplorer />
      <div className="grid lg:grid-cols-2 gap-4">
        <ARPVisualizer />
        <MACResolutionSimulator />
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        <ARPTableExplorer />
        <ICMPPacketExplorer />
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        <PingSimulator />
        <TracerouteSimulator />
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        <NeighborDiscoverySimulator />
        <ICMPv6Analyzer />
      </div>
      <ConnectivityTroubleshooter />
    </div>
  );
}
