"use client";

import React, { useState } from "react";

export function DNSResolutionSimulator() {
  const [step, setStep] = useState(0);
  const steps = [
    "1. Client Browser checks OS DNS cache -> miss -> queries Recursive Resolver (UDP/53).",
    "2. Recursive Resolver queries Root (.) -> receives .com TLD referral NS record.",
    "3. Recursive Resolver queries .com TLD -> receives Authoritative NS for diralishq.com.",
    "4. Authoritative NS returns A (IPv4) & AAAA (IPv6) records -> cached per TTL & returned to Client.",
  ];
  return (
    <div className="rounded-2xl border border-cyan-500/30 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-extrabold text-white">DNS Resolution Simulator (Recursive &amp; Iterative Hierarchy)</h3>
        <div className="flex gap-1">
          {steps.map((_, i) => (
            <button key={i} type="button" onClick={() => setStep(i)} className={`px-2.5 py-1 rounded font-bold ${step === i ? "bg-emerald-500 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
              Step {i + 1}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-cyan-200">{steps[step]}</div>
    </div>
  );
}

export function DNSQueryVisualizer() {
  const [rtype, setRtype] = useState("A");
  const records: Record<string, string> = {
    A: "A Record (Host IPv4): app.enterprise.local -> 10.20.40.15 (UDP/53)",
    AAAA: "AAAA Record (Host IPv6): app.enterprise.local -> 2001:db8:acad:40::15 (UDP/53)",
    CNAME: "CNAME Record (Canonical Alias): www.enterprise.local -> edge-lb.enterprise.local",
    MX: "MX Record (Mail Exchanger): enterprise.local -> priority 10 mail1.enterprise.local",
  };
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex items-center justify-between">
        <h3 className="text-base font-extrabold text-white">DNS Query Visualizer (Resource Records)</h3>
        <div className="flex gap-1">
          {Object.keys(records).map((k) => (
            <button key={k} type="button" onClick={() => setRtype(k)} className={`px-2.5 py-1 rounded font-mono font-bold ${rtype === k ? "bg-cyan-400 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
              {k}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-emerald-300">{records[rtype]}</div>
    </div>
  );
}

export function DHCPDORASimulator() {
  const [phase, setPhase] = useState(0);
  const dora = [
    "D - DHCPDISCOVER: Client (0.0.0.0:68) -> Broadcast (255.255.255.255:67, FF:FF:FF:FF:FF:FF)",
    "O - DHCPOFFER: Server (10.10.20.1:67) -> Offers IP 10.10.20.105/24, Gateway, DNS, Lease 86400s",
    "R - DHCPREQUEST: Client broadcasts acceptance of 10.10.20.105 (declining competing offers)",
    "A - DHCPACK: Server commits lease binding -> Client runs GARP & configures interface",
  ];
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-extrabold text-white">DHCP DORA Simulator (UDP Ports 67 &amp; 68)</h3>
        <div className="flex gap-1">
          {["Discover", "Offer", "Request", "Ack"].map((label, i) => (
            <button key={label} type="button" onClick={() => setPhase(i)} className={`px-2.5 py-1 rounded font-bold ${phase === i ? "bg-emerald-500 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
              {label}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-amber-300">{dora[phase]}</div>
    </div>
  );
}

export function HTTPRequestExplorer() {
  const [method, setMethod] = useState("GET");
  const details: Record<string, string> = {
    GET: "GET /api/v1/health HTTP/1.1 | Host: portal.enterprise.local -> 200 OK (TCP/80 plaintext)",
    POST: "POST /api/v1/login HTTP/1.1 | Content-Type: application/json -> 201 Created / 401 Unauthorized",
    PUT: "PUT /api/v1/config/vlan20 HTTP/1.1 -> Idempotent full resource replacement (200 OK)",
  };
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex items-center justify-between">
        <h3 className="text-base font-extrabold text-white">HTTP Request Explorer (TCP/80)</h3>
        <div className="flex gap-1">
          {Object.keys(details).map((m) => (
            <button key={m} type="button" onClick={() => setMethod(m)} className={`px-2.5 py-1 rounded font-mono font-bold ${method === m ? "bg-cyan-400 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
              {m}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-cyan-200">{details[method]}</div>
    </div>
  );
}

export function HTTPSSessionVisualizer() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">HTTPS Session Visualizer (TCP/443 + TLS 1.3)</h3>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-emerald-300">
        1. TCP 3-Way Handshake (Port 443) -&gt; 2. TLS ClientHello / ServerHello + X.509 Certificate Verification -&gt; 3. ECDHE Key Exchange -&gt; 4. Encrypted HTTP Application Data
      </div>
    </div>
  );
}

export function FTPTransferAnalyzer() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">FTP &amp; TFTP Transfer Analyzer</h3>
      <div className="grid sm:grid-cols-2 gap-2 font-mono text-[11px]">
        <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 text-cyan-200">
          FTP (TCP): Control Channel Port 21 + Data Channel Port 20 (Active) or Ephemeral Port (Passive).
        </div>
        <div className="p-3 rounded-xl bg-slate-950 border border-slate-800 text-amber-300">
          TFTP (UDP/69): Connectionless lock-step 512B blocks for IOS images &amp; PXE boot (no auth).
        </div>
      </div>
    </div>
  );
}

export function SSHSessionExplorer() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">SSH (TCP/22) vs Telnet (TCP/23) Session Explorer</h3>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-emerald-300">
        SSH (TCP/22): Encrypted CLI transport with RSA/ECDSA host keys &amp; AES-GCM confidentiality. Replaces plaintext Telnet (TCP/23) in all production networks.
      </div>
    </div>
  );
}

export function EmailFlowSimulator() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">Email Flow Simulator (SMTP, POP3 &amp; IMAP)</h3>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-cyan-200">
        Sender MUA -&gt; SMTP (TCP/25, Submission 587) -&gt; Recipient MTA -&gt; Mailbox Retrieval via IMAP (TCP/143, IMAPS 993 - multi-device sync) or POP3 (TCP/110, POP3S 995 - download).
      </div>
    </div>
  );
}

export function NTPSynchronizationVisualizer() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">NTP Synchronization Visualizer (UDP/123 &amp; Stratum Hierarchy)</h3>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-amber-300">
        Stratum 0 (Atomic/GPS Clock) -&gt; Stratum 1 (Primary Time Server) -&gt; Stratum 2 (Enterprise Core Router) -&gt; Stratum 3 (Access Switches &amp; Servers via UDP/123).
      </div>
    </div>
  );
}

export function SyslogFlowVisualizer() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">Syslog Flow Visualizer (UDP/514 &amp; Severity Levels 0-7)</h3>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-cyan-200">
        0-Emergency | 1-Alert | 2-Critical | 3-Error | 4-Warning | 5-Notification | 6-Informational | 7-Debugging -&gt; Shipped to SIEM/Syslog Collector (UDP/514).
      </div>
    </div>
  );
}

export function SNMPExplorer() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">SNMP Explorer (UDP/161 Polling &amp; UDP/162 Traps)</h3>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-emerald-300">
        NMS Manager polls Agent MIB OIDs via GET/GETNEXT/GETBULK (UDP/161); Agent pushes unsolicited alerts via TRAP/INFORM (UDP/162). SNMPv3 adds authPriv encryption.
      </div>
    </div>
  );
}

export function ProtocolStackAnalyzer() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">Protocol Stack Analyzer (L7 -&gt; L4 -&gt; L3 -&gt; L2 -&gt; L1)</h3>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-cyan-200">
        HTTPS Payload (L7) -&gt; TCP Src Ephemeral / Dst 443 Segment (L4) -&gt; IPv4/IPv6 Packet (L3) -&gt; Ethernet Frame with Gateway Dst MAC (L2) -&gt; Bits on Wire (L1).
      </div>
    </div>
  );
}

export function ApplicationFlowSimulator() {
  const [stage, setStage] = useState(0);
  const chain = [
    "1. User enters https://portal.diralishq.com -> OS triggers DNS query (UDP/53).",
    "2. Host ARPs for Default Gateway MAC (Broadcast 0x0806 -> Unicast Reply).",
    "3. Host executes TCP 3-Way Handshake (SYN, SYN-ACK, ACK) to server port 443.",
    "4. TLS 1.3 handshake validates certificate & negotiates encrypted session keys.",
    "5. HTTP GET /dashboard travels inside TLS -> Server responds with 200 OK HTML/JSON.",
  ];
  return (
    <div className="rounded-2xl border border-cyan-500/30 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-extrabold text-white">End-to-End Web Browsing Application Flow Simulator</h3>
        <div className="flex gap-1">
          {chain.map((_, i) => (
            <button key={i} type="button" onClick={() => setStage(i)} className={`px-2.5 py-1 rounded font-bold ${stage === i ? "bg-emerald-500 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
              Stage {i + 1}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-emerald-300">{chain[stage]}</div>
    </div>
  );
}

export function EnterpriseTrafficExplorer() {
  const services = [
    { app: "DNS", l4: "UDP/TCP", port: "53", purpose: "Name-to-IP resolution" },
    { app: "DHCP", l4: "UDP", port: "67 / 68", purpose: "Dynamic IP/Gateway/DNS lease" },
    { app: "HTTPS", l4: "TCP", port: "443", purpose: "Encrypted web & REST APIs" },
    { app: "SSH", l4: "TCP", port: "22", purpose: "Encrypted device management" },
    { app: "SMTP / IMAP", l4: "TCP", port: "25, 587 / 993", purpose: "Enterprise mail relay & sync" },
    { app: "NTP / Syslog / SNMP", l4: "UDP", port: "123 / 514 / 161-162", purpose: "Time sync, logging & telemetry" },
  ];
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">Enterprise Traffic &amp; Protocol Dependency Explorer</h3>
      <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-2 font-mono text-[11px]">
        {services.map((s) => (
          <div key={s.app} className="p-2.5 rounded-xl bg-slate-950 border border-slate-800">
            <div className="text-cyan-300 font-bold">{s.app} ({s.l4} {s.port})</div>
            <div className="text-slate-300">{s.purpose}</div>
          </div>
        ))}
      </div>
    </div>
  );
}

export function D1S9CompleteWorkbenchSuite() {
  return (
    <div className="space-y-4">
      <ApplicationFlowSimulator />
      <div className="grid lg:grid-cols-2 gap-4">
        <DNSResolutionSimulator />
        <DNSQueryVisualizer />
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        <DHCPDORASimulator />
        <ProtocolStackAnalyzer />
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        <HTTPRequestExplorer />
        <HTTPSSessionVisualizer />
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        <FTPTransferAnalyzer />
        <SSHSessionExplorer />
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        <EmailFlowSimulator />
        <NTPSynchronizationVisualizer />
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        <SyslogFlowVisualizer />
        <SNMPExplorer />
      </div>
      <EnterpriseTrafficExplorer />
    </div>
  );
}
