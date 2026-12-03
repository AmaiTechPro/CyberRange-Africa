"use client";

import React, { useState } from "react";

export function CyberAttackSimulator() {
  const [stage, setStage] = useState(0);
  const stages = [
    "1. Reconnaissance & Exposure: Attacker enumerates public DNS, exposed RDP/Telnet ports, and employee OSINT.",
    "2. Initial Access & Credential Theft: Spear-phishing lure harvests un-MFA'd VPN/cloud credentials.",
    "3. Lateral Movement & Privilege Escalation: Compromised workstation pivots across flat VLANs using local admin reuse.",
    "4. Containment & Eradication: SOC isolates host via NAC/EDR, revokes tokens, resets passwords, and enforces segmentation.",
  ];
  return (
    <div className="rounded-2xl border border-cyan-500/30 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-extrabold text-white">Cyber Attack Kill-Chain &amp; Defense Simulator</h3>
        <div className="flex gap-1">
          {stages.map((_, i) => (
            <button key={i} type="button" onClick={() => setStage(i)} className={`px-2.5 py-1 rounded font-bold ${stage === i ? "bg-rose-500 text-white" : "bg-slate-950 text-slate-300"}`}>
              Phase {i + 1}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-cyan-200">{stages[stage]}</div>
    </div>
  );
}

export function ThreatExplorer() {
  const [actor, setActor] = useState<"external" | "insider" | "misconfig">("external");
  const details = {
    external: "External Adversary: Ransomware affiliates, botnets, and APT groups targeting perimeter VPNs, web apps, and phishing.",
    insider: "Insider Threat: Malicious or negligent privileged users abusing over-broad permissions without least-privilege controls.",
    misconfig: "Cloud & Network Misconfiguration: Public storage buckets, default credentials, unencrypted Telnet/HTTP, and open security groups.",
  };
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-extrabold text-white">Threat &amp; Attack Surface Explorer</h3>
        <div className="flex gap-1">
          {[
            { id: "external", label: "External" },
            { id: "insider", label: "Insider" },
            { id: "misconfig", label: "Misconfiguration" },
          ].map((t) => (
            <button key={t.id} type="button" onClick={() => setActor(t.id as typeof actor)} className={`px-2.5 py-1 rounded font-bold ${actor === t.id ? "bg-amber-400 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
              {t.label}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-amber-300">{details[actor]}</div>
    </div>
  );
}

export function MalwareAnalyzer() {
  const [family, setFamily] = useState("Ransomware");
  const specs: Record<string, string> = {
    Virus: "Virus: Attaches to legitimate host executables/documents and requires user execution to replicate.",
    Worm: "Worm: Self-propagating network malware exploiting unpatched services across subnets without human interaction.",
    Ransomware: "Ransomware: Encrypts critical endpoints/shares and demands extortion; mitigated via offline immutable backups & EDR.",
    Spyware: "Spyware / Trojan: Disguised as benign software while silently exfiltrating keystrokes, credentials, and session tokens.",
  };
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-extrabold text-white">Malware Behavior Analyzer</h3>
        <div className="flex gap-1">
          {Object.keys(specs).map((k) => (
            <button key={k} type="button" onClick={() => setFamily(k)} className={`px-2.5 py-1 rounded font-bold ${family === k ? "bg-cyan-400 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
              {k}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-emerald-300">{specs[family]}</div>
    </div>
  );
}

export function PhishingSimulator() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">Phishing &amp; Social Engineering Simulator</h3>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-rose-300">
        Red Flags: Lookalike sender domain (dira1ishq.com), urgent credential-reset pretext, mismatched hover URL, and MFA push-fatigue spam -&gt; Report to SOC + FIDO2 phishing-resistant MFA.
      </div>
    </div>
  );
}

export function PasswordSecurityAnalyzer() {
  const [pw, setPw] = useState("Summer2026!");
  const score =
    pw.length >= 14 && /[A-Z]/.test(pw) && /[a-z]/.test(pw) && /[0-9]/.test(pw) && /[^A-Za-z0-9]/.test(pw)
      ? "STRONG (14+ chars, high entropy, resistant to offline GPU hash cracking)"
      : pw.length >= 10
      ? "MODERATE (Increase length to 14+ char passphrase & avoid predictable seasonal words)"
      : "WEAK (Vulnerable to dictionary, credential stuffing & brute-force attacks)";
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">Password Security &amp; Entropy Analyzer</h3>
      <input
        type="text"
        value={pw}
        onChange={(e) => setPw(e.target.value)}
        aria-label="Sample password policy test"
        className="w-full rounded-lg bg-slate-950 border border-slate-700 px-3 py-1.5 font-mono text-white"
      />
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-cyan-200">{score}</div>
    </div>
  );
}

export function MFADemonstrator() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">Multi-Factor Authentication (MFA) Demonstrator</h3>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-emerald-300">
        Factor 1: Something You Know (Password/PIN) + Factor 2: Something You Have (FIDO2 Hardware Key / TOTP Authenticator) + Factor 3: Something You Are (Biometric).
      </div>
    </div>
  );
}

export function CIATriadVisualizer() {
  const [pillar, setPillar] = useState<"C" | "I" | "A">("C");
  const pillars = {
    C: "Confidentiality: Prevents unauthorized disclosure using AES-256 encryption, TLS 1.3, WPA3, ACLs, and Least Privilege.",
    I: "Integrity: Detects or prevents unauthorized modification using SHA-256/SHA-3 cryptographic hashes, HMAC, digital signatures, and immutable logs.",
    A: "Availability: Ensures authorized users access systems reliably via redundant uplinks, UPS/dual PSUs, load balancing, DDoS mitigation, and tested backups.",
  };
  return (
    <div className="rounded-2xl border border-cyan-500/30 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-extrabold text-white">CIA Triad Visualizer</h3>
        <div className="flex gap-1">
          {[
            { id: "C", label: "Confidentiality" },
            { id: "I", label: "Integrity" },
            { id: "A", label: "Availability" },
          ].map((p) => (
            <button key={p.id} type="button" onClick={() => setPillar(p.id as typeof pillar)} className={`px-2.5 py-1 rounded font-bold ${pillar === p.id ? "bg-emerald-500 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
              {p.label}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-cyan-200">{pillars[pillar]}</div>
    </div>
  );
}

export function AAAExplorer() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">AAA Security Framework Explorer (RADIUS &amp; TACACS+)</h3>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-amber-300">
        Authentication (Who are you?) -&gt; Authorization (What commands/VLANs are you permitted?) -&gt; Accounting (What did you execute &amp; when via Syslog/TACACS+?).
      </div>
    </div>
  );
}

export function DefenseInDepthSimulator() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">Defense-in-Depth Layered Security Simulator</h3>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-emerald-300">
        Layer 1: Policies &amp; Awareness -&gt; Layer 2: Physical Badges/Locks -&gt; Layer 3: Perimeter NGFW &amp; VPN -&gt; Layer 4: VLANs, ACLs, Port Security &amp; DAI -&gt; Layer 5: Endpoint EDR &amp; Patching -&gt; Layer 6: Data Encryption.
      </div>
    </div>
  );
}

export function SecurityControlMapper() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">Security Control Mapper (Preventive, Detective &amp; Corrective)</h3>
      <div className="grid sm:grid-cols-3 gap-2 font-mono text-[11px]">
        <div className="p-2.5 rounded-xl bg-slate-950 border border-slate-800 text-cyan-200">Preventive: Firewalls, ACLs, MFA, WPA3, Port Security, Least Privilege.</div>
        <div className="p-2.5 rounded-xl bg-slate-950 border border-slate-800 text-amber-300">Detective: SIEM, Syslog, IDS, NetFlow, File Integrity Monitoring.</div>
        <div className="p-2.5 rounded-xl bg-slate-950 border border-slate-800 text-emerald-300">Corrective: Automated Quarantine, Patch Rollout, Backup Restore, IR Playbooks.</div>
      </div>
    </div>
  );
}

export function SecurityRiskAnalyzer() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">Security Risk Analyzer (Threat x Vulnerability x Impact)</h3>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-cyan-200">
        Risk = Likelihood (Threat exploiting Vulnerability) x Business Impact -&gt; Treat via Mitigate (controls), Transfer (insurance), Avoid, or Formal Acceptance.
      </div>
    </div>
  );
}

export function SecurityOperationsDashboard() {
  return (
    <div className="rounded-2xl border border-emerald-500/40 bg-slate-900/90 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">Security Operations &amp; Domain 1 Mastery Readiness Gate</h3>
      <div className="rounded-xl bg-slate-950 border border-emerald-500/30 p-3 font-mono text-emerald-300">
        Domain 1 Complete (D1-S1 through D1-S12): Network Fundamentals, IPv4, IPv6, Ethernet, ARP/ICMP, TCP/UDP, Core Protocols, Wireless, Virtualization/Cloud &amp; Security Foundations verified -&gt; Ready for Domain 2 (Network Access).
      </div>
    </div>
  );
}

export function D1S12CompleteWorkbenchSuite() {
  return (
    <div className="space-y-4">
      <SecurityOperationsDashboard />
      <div className="grid lg:grid-cols-2 gap-4">
        <CIATriadVisualizer />
        <AAAExplorer />
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        <CyberAttackSimulator />
        <ThreatExplorer />
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        <MalwareAnalyzer />
        <PhishingSimulator />
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        <PasswordSecurityAnalyzer />
        <MFADemonstrator />
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        <DefenseInDepthSimulator />
        <SecurityControlMapper />
      </div>
      <SecurityRiskAnalyzer />
    </div>
  );
}
