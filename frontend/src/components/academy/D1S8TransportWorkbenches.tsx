"use client";

import React, { useState } from "react";

export function TCPSessionVisualizer() {
  const [state, setState] = useState("ESTABLISHED");
  return (
    <div className="rounded-2xl border border-cyan-500/30 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex items-center justify-between">
        <h3 className="text-base font-extrabold text-white">TCP Session Visualizer (FSM Lifecycle)</h3>
        <div className="flex gap-1">
          {["SYN_SENT", "SYN_RCVD", "ESTABLISHED", "FIN_WAIT_1", "TIME_WAIT"].map((s) => (
            <button key={s} type="button" onClick={() => setState(s)} className={`px-2 py-1 rounded font-mono font-bold ${state === s ? "bg-emerald-500 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
              {s}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-cyan-200">
        Current TCB State: {state} — Tracks sequence numbers, ACK numbers, advertised window, and RTT timers.
      </div>
    </div>
  );
}

export function UDPPacketExplorer() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">UDP Packet Explorer (8-Byte Header)</h3>
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 font-mono">
        <div className="p-2.5 rounded-lg bg-slate-950 border border-slate-800">Source Port (16 bits)</div>
        <div className="p-2.5 rounded-lg bg-slate-950 border border-slate-800">Destination Port (16 bits)</div>
        <div className="p-2.5 rounded-lg bg-slate-950 border border-slate-800">UDP Length (16 bits)</div>
        <div className="p-2.5 rounded-lg bg-slate-950 border border-slate-800">UDP Checksum (16 bits)</div>
      </div>
    </div>
  );
}

export function TCPThreeWayHandshakeSimulator() {
  const [step, setStep] = useState(1);
  const steps = [
    "1. Client &gt; Server: TCP SYN (Seq=100, SYN=1, ACK=0) — proposes initial sequence number.",
    "2. Server &gt; Client: TCP SYN-ACK (Seq=300, Ack=101, SYN=1, ACK=1) — acknowledges SYN and proposes server ISN.",
    "3. Client &gt; Server: TCP ACK (Seq=101, Ack=301, ACK=1) — session ESTABLISHED; payload transfer begins.",
  ];
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex items-center justify-between">
        <h3 className="text-base font-extrabold text-white">TCP Three-Way Handshake Simulator</h3>
        <div className="flex gap-1">
          {[1, 2, 3].map((n) => (
            <button key={n} type="button" onClick={() => setStep(n)} className={`px-2.5 py-1 rounded font-bold ${step === n ? "bg-cyan-400 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
              Step {n}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-emerald-300">{steps[step - 1]}</div>
    </div>
  );
}

export function PortExplorer() {
  const ports = [
    { port: "20 / 21", proto: "TCP", svc: "FTP Data / Control", range: "Well-Known (0-1023)" },
    { port: "22", proto: "TCP", svc: "SSH / SFTP", range: "Well-Known (0-1023)" },
    { port: "53", proto: "UDP / TCP", svc: "DNS (Queries UDP, Zone/Large TCP)", range: "Well-Known (0-1023)" },
    { port: "67 / 68", proto: "UDP", svc: "DHCP Server / Client", range: "Well-Known (0-1023)" },
    { port: "80 / 443", proto: "TCP", svc: "HTTP / HTTPS", range: "Well-Known (0-1023)" },
    { port: "49152-65535", proto: "TCP / UDP", svc: "Ephemeral Client Ports", range: "Dynamic / Private" },
  ];
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">Port Explorer (Well-Known, Registered &amp; Ephemeral)</h3>
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-2 font-mono text-[11px]">
        {ports.map((p) => (
          <div key={p.port} className="p-2.5 rounded-xl bg-slate-950 border border-slate-800">
            <div className="text-cyan-300 font-bold">Port {p.port} ({p.proto})</div>
            <div className="text-white">{p.svc}</div>
            <div className="text-slate-400">{p.range}</div>
          </div>
        ))}
      </div>
    </div>
  );
}

export function TransportLayerAnalyzer() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">Transport Layer Analyzer (TCP vs UDP Comparison)</h3>
      <div className="grid sm:grid-cols-2 gap-3 font-mono text-[11px]">
        <div className="p-3 rounded-xl bg-slate-950 border border-cyan-500/30 text-cyan-200">
          TCP (IP Proto 6): Connection-oriented, ordered byte stream, ACK/retransmission, flow &amp; congestion control, 20-60B header.
        </div>
        <div className="p-3 rounded-xl bg-slate-950 border border-emerald-500/30 text-emerald-200">
          UDP (IP Proto 17): Connectionless, best-effort datagrams, zero handshake/retransmit overhead, low latency, 8B header.
        </div>
      </div>
    </div>
  );
}

export function FlowControlSimulator() {
  const [rwnd, setRwnd] = useState(4096);
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">TCP Flow Control Simulator (Receiver Window)</h3>
      <div className="flex items-center gap-3">
        <span className="text-slate-300">Receiver Advertised Window:</span>
        <input type="range" min={0} max={65535} step={1024} value={rwnd} onChange={(e) => setRwnd(Number(e.target.value))} />
        <span className="font-mono text-emerald-300">{rwnd} bytes</span>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-amber-300">
        {rwnd === 0 ? "ZERO WINDOW advertised (rwnd=0): Sender halts data and sends periodic Zero-Window Probes." : `Sender may transmit up to ${rwnd} unacknowledged bytes before waiting for ACK.`}
      </div>
    </div>
  );
}

export function WindowingSimulator() {
  const [windowSize, setWindowSize] = useState(3);
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">TCP Sliding Window Simulator (MSS Segments in Flight)</h3>
      <div className="flex gap-2">
        {[1, 2, 3, 4, 6].map((w) => (
          <button key={w} type="button" onClick={() => setWindowSize(w)} className={`px-2.5 py-1 rounded font-bold ${windowSize === w ? "bg-emerald-500 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
            Window = {w} MSS
          </button>
        ))}
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-cyan-200">
        Sliding window allows {windowSize} segment(s) in flight per RTT, scaling throughput across higher bandwidth-delay links.
      </div>
    </div>
  );
}

export function RetransmissionVisualizer() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">TCP Retransmission &amp; Recovery Visualizer</h3>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-amber-300">
        Missing segment triggers Duplicate ACKs (3 DupACKs &gt; Fast Retransmit) or RTO expiration &gt; retransmits lost segment &amp; reduces cwnd.
      </div>
    </div>
  );
}

export function ApplicationProtocolMapper() {
  const [app, setApp] = useState("HTTPS");
  const mapping: Record<string, string> = {
    HTTPS: "TCP / 443 — Reliable, encrypted web & API transport.",
    DNS: "UDP / 53 (standard queries) & TCP / 53 (zone transfers / large responses).",
    DHCP: "UDP / 67 (Server) & UDP / 68 (Client) — broadcast bootstrap before IP assignment.",
    VoIP: "UDP / RTP — low-jitter real-time media where retransmission delays harm voice.",
    SSH: "TCP / 22 — reliable, ordered remote CLI session.",
  };
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-extrabold text-white">Application Protocol Mapper</h3>
        <div className="flex gap-1">
          {Object.keys(mapping).map((k) => (
            <button key={k} type="button" onClick={() => setApp(k)} className={`px-2.5 py-1 rounded font-bold ${app === k ? "bg-cyan-400 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
              {k}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-emerald-300">{mapping[app]}</div>
    </div>
  );
}

export function TCPvsUDPDecisionEngine() {
  const [needOrder, setNeedOrder] = useState(true);
  const [lowLatency, setLowLatency] = useState(false);
  const verdict =
    needOrder && !lowLatency
      ? "Recommended: TCP — Ensures ordered, lossless delivery (Web, SSH, File Transfer, SQL)."
      : !needOrder && lowLatency
      ? "Recommended: UDP — Minimizes header & retransmission latency (DNS lookup, VoIP, Live Telemetry)."
      : "Hybrid / Tune Carefully — Evaluate real-time jitter tolerance vs. packet loss impact.";

  return (
    <div className="rounded-2xl border border-cyan-500/30 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">TCP vs UDP Decision Engine</h3>
      <div className="flex flex-wrap gap-4 font-mono">
        <label className="inline-flex items-center gap-2 text-slate-200">
          <input type="checkbox" checked={needOrder} onChange={(e) => setNeedOrder(e.target.checked)} /> Requires Guaranteed Delivery &amp; Ordering
        </label>
        <label className="inline-flex items-center gap-2 text-slate-200">
          <input type="checkbox" checked={lowLatency} onChange={(e) => setLowLatency(e.target.checked)} /> Real-Time / Low-Latency Priority
        </label>
      </div>
      <div className="rounded-xl bg-slate-950 border border-emerald-500/30 p-3 font-mono text-emerald-300 font-bold">{verdict}</div>
    </div>
  );
}

export function D1S8CompleteWorkbenchSuite() {
  return (
    <div className="space-y-4">
      <TCPvsUDPDecisionEngine />
      <div className="grid lg:grid-cols-2 gap-4">
        <TCPSessionVisualizer />
        <TCPThreeWayHandshakeSimulator />
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        <UDPPacketExplorer />
        <TransportLayerAnalyzer />
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        <FlowControlSimulator />
        <WindowingSimulator />
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        <RetransmissionVisualizer />
        <ApplicationProtocolMapper />
      </div>
      <PortExplorer />
    </div>
  );
}
