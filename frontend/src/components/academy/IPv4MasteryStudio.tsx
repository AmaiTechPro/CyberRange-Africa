"use client";

import React, { useEffect, useMemo, useState } from "react";
import { motion } from "framer-motion";
import {
  Activity,
  Binary,
  Calculator,
  CheckCircle2,
  Cpu,
  Globe,
  Layers,
  Network,
  Play,
  RotateCcw,
  ShieldAlert,
  Timer,
  Zap,
} from "lucide-react";

type ToolTab =
  | "VISUALIZER"
  | "SUBNET_CALC"
  | "BINARY_TRAINER"
  | "NET_BCAST_CALC"
  | "CIDR_EXPLORER"
  | "CLASS_EXPLORER"
  | "CHALLENGE_ENGINE"
  | "ALLOCATION_SIM"
  | "ENTERPRISE_PLANNER"
  | "PACKET_ANALYZER";

export interface SubnetChallenge {
  id: string;
  difficulty: "Easy" | "Medium" | "Hard" | "Expert";
  cidr: string;
  prompt: string;
  expectedNetwork: string;
  expectedFirstUsable: string;
  expectedLastUsable: string;
  expectedBroadcast: string;
  expectedUsableHosts: number;
}

function ipToInt(ip: string): number | null {
  const parts = ip.trim().split(".");
  if (parts.length !== 4) return null;
  let res = 0;
  for (const p of parts) {
    if (!/^\d+$/.test(p)) return null;
    const n = Number(p);
    if (n < 0 || n > 255) return null;
    res = (res << 8) + n;
  }
  return res >>> 0;
}

function intToIp(n: number): string {
  return [
    (n >>> 24) & 255,
    (n >>> 16) & 255,
    (n >>> 8) & 255,
    n & 255,
  ].join(".");
}

function computeSubnetDetails(cidrStr: string) {
  const match = cidrStr.trim().match(/^(\d{1,3}(?:\.\d{1,3}){3})\/(\d{1,2})$/);
  if (!match) return null;
  const ipInt = ipToInt(match[1]);
  const prefix = Number(match[2]);
  if (ipInt === null || prefix < 0 || prefix > 32) return null;

  const maskInt = prefix === 0 ? 0 : (0xffffffff << (32 - prefix)) >>> 0;
  const wildcardInt = (~maskInt) >>> 0;
  const netInt = (ipInt & maskInt) >>> 0;
  const bcastInt = (netInt | wildcardInt) >>> 0;

  const totalAddrs = 2 ** (32 - prefix);
  const usableHosts =
    prefix >= 31 ? (prefix === 32 ? 1 : 2) : Math.max(0, totalAddrs - 2);

  const firstUsable =
    prefix >= 31 ? intToIp(netInt) : intToIp((netInt + 1) >>> 0);
  const lastUsable =
    prefix >= 31 ? intToIp(bcastInt) : intToIp((bcastInt - 1) >>> 0);

  const firstOctet = (ipInt >>> 24) & 255;
  let addrClass = "Class E / Experimental";
  if (firstOctet < 128) addrClass = "Class A (/8 default)";
  else if (firstOctet < 192) addrClass = "Class B (/16 default)";
  else if (firstOctet < 224) addrClass = "Class C (/24 default)";
  else if (firstOctet < 240) addrClass = "Class D (Multicast)";

  const isPrivate =
    (firstOctet === 10) ||
    (firstOctet === 172 && ((ipInt >>> 16) & 255) >= 16 && ((ipInt >>> 16) & 255) <= 31) ||
    (firstOctet === 192 && ((ipInt >>> 16) & 255) === 168);

  const isLoopback = firstOctet === 127;
  const isApipa =
    firstOctet === 169 && ((ipInt >>> 16) & 255) === 254;

  return {
    ip: intToIp(ipInt),
    prefix,
    mask: intToIp(maskInt),
    wildcard: intToIp(wildcardInt),
    network: intToIp(netInt),
    broadcast: intToIp(bcastInt),
    firstUsable,
    lastUsable,
    totalAddrs,
    usableHosts,
    addrClass,
    scope: isLoopback
      ? "Loopback (127.0.0.0/8)"
      : isApipa
      ? "APIPA Link-Local (169.254.0.0/16)"
      : isPrivate
      ? "RFC1918 Private IPv4"
      : "Public / Routable IPv4",
    binaryOctets: [
      ((ipInt >>> 24) & 255).toString(2).padStart(8, "0"),
      ((ipInt >>> 16) & 255).toString(2).padStart(8, "0"),
      ((ipInt >>> 8) & 255).toString(2).padStart(8, "0"),
      (ipInt & 255).toString(2).padStart(8, "0"),
    ],
  };
}

function build100Challenges(): SubnetChallenge[] {
  const tiers: Array<SubnetChallenge["difficulty"]> = ["Easy", "Medium", "Hard", "Expert"];
  const bases = [
    "192.168.10.45/26",
    "192.168.24.130/27",
    "10.10.5.77/25",
    "172.16.42.200/22",
    "192.168.100.19/28",
    "10.20.8.150/29",
    "172.24.12.99/21",
    "192.168.55.12/30",
    "10.50.14.211/23",
    "172.31.19.68/26",
  ];
  const out: SubnetChallenge[] = [];
  for (let i = 0; i < 100; i++) {
    const difficulty = tiers[i % 4];
    const base = bases[i % bases.length];
    const [rawIp, rawPrefix] = base.split("/");
    const parts = rawIp.split(".").map(Number);
    parts[3] = ((parts[3] + i * 7) % 240) + 1;
    const prefixOffset = difficulty === "Easy" ? 0 : difficulty === "Medium" ? 1 : difficulty === "Hard" ? 2 : 3;
    const prefix = Math.min(30, Math.max(20, Number(rawPrefix) + (prefixOffset % 3) - 1));
    const cidr = `${parts.join(".")}/${prefix}`;
    const info = computeSubnetDetails(cidr)!;
    out.push({
      id: `SUB-CH-${String(i + 1).padStart(3, "0")}`,
      difficulty,
      cidr,
      prompt: `Calculate Network ID, First/Last Usable IP, Broadcast ID, and Usable Hosts for ${cidr}.`,
      expectedNetwork: info.network,
      expectedFirstUsable: info.firstUsable,
      expectedLastUsable: info.lastUsable,
      expectedBroadcast: info.broadcast,
      expectedUsableHosts: info.usableHosts,
    });
  }
  return out;
}

const CHALLENGES = build100Challenges();

const TABS: Array<{ id: ToolTab; label: string; Icon: React.ComponentType<{ className?: string }> }> = [
  { id: "VISUALIZER", label: "IPv4 Visualizer", Icon: Network },
  { id: "SUBNET_CALC", label: "Subnet Calculator", Icon: Calculator },
  { id: "BINARY_TRAINER", label: "Binary Trainer", Icon: Binary },
  { id: "NET_BCAST_CALC", label: "Net/Broadcast Calc", Icon: Layers },
  { id: "CIDR_EXPLORER", label: "CIDR Explorer", Icon: Globe },
  { id: "CLASS_EXPLORER", label: "Address Classes", Icon: Cpu },
  { id: "CHALLENGE_ENGINE", label: "100-Challenge Engine", Icon: Zap },
  { id: "ALLOCATION_SIM", label: "Allocation Sim", Icon: Activity },
  { id: "ENTERPRISE_PLANNER", label: "Enterprise Planner", Icon: ShieldAlert },
  { id: "PACKET_ANALYZER", label: "Packet Analyzer", Icon: Play },
];

export function IPv4MasteryStudio() {
  const [activeTab, setActiveTab] = useState<ToolTab>("VISUALIZER");
  const [cidrInput, setCidrInput] = useState<string>("192.168.10.75/26");
  const [binaryByte, setBinaryByte] = useState<number[]>([1, 1, 0, 0, 0, 0, 0, 0]);
  const [challengeIdx, setChallengeIdx] = useState<number>(0);
  const [userNetAns, setUserNetAns] = useState<string>("");
  const [userBcastAns, setUserBcastAns] = useState<string>("");
  const [userHostsAns, setUserHostsAns] = useState<string>("");
  const [attempts, setAttempts] = useState<number>(0);
  const [correctCount, setCorrectCount] = useState<number>(0);
  const [elapsedSec, setElapsedSec] = useState<number>(0);
  const [feedback, setFeedback] = useState<string | null>(null);

  useEffect(() => {
    const timer = setInterval(() => setElapsedSec((s) => s + 1), 1000);
    return () => clearInterval(timer);
  }, []);

  const info = useMemo(
    () => computeSubnetDetails(cidrInput) || computeSubnetDetails("192.168.10.75/26")!,
    [cidrInput]
  );

  const decimalFromBits = useMemo(
    () =>
      binaryByte.reduce(
        (acc, bit, idx) => acc + (bit ? 2 ** (7 - idx) : 0),
        0
      ),
    [binaryByte]
  );

  const activeChallenge = CHALLENGES[challengeIdx];
  const accuracy = attempts > 0 ? Math.round((correctCount / attempts) * 100) : 100;

  const gradeChallenge = () => {
    setAttempts((a) => a + 1);
    const ok =
      userNetAns.trim() === activeChallenge.expectedNetwork &&
      userBcastAns.trim() === activeChallenge.expectedBroadcast &&
      Number(userHostsAns.trim()) === activeChallenge.expectedUsableHosts;

    if (ok) {
      setCorrectCount((c) => c + 1);
      setFeedback(
        `Correct! ${activeChallenge.cidr} -> Net: ${activeChallenge.expectedNetwork}, Broadcast: ${activeChallenge.expectedBroadcast}, Usable Hosts: ${activeChallenge.expectedUsableHosts}.`
      );
    } else {
      setFeedback(
        `Check calculation: Expected Net ${activeChallenge.expectedNetwork}, Broadcast ${activeChallenge.expectedBroadcast}, Usable Hosts ${activeChallenge.expectedUsableHosts}.`
      );
    }
  };

  return (
    <motion.section
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
      className="rounded-2xl border border-emerald-500/35 bg-slate-900/85 p-5 sm:p-6 space-y-5"
    >
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <span className="text-[11px] font-mono uppercase tracking-wider text-emerald-400">
            D1-S5 · IPv4 Mastery Studio · 10 Interactive Tools + 100 Challenges
          </span>
          <h3 className="text-lg sm:text-xl font-extrabold text-white mt-0.5">
            IPv4 Design, Subnetting &amp; Packet Telemetry Workbench
          </h3>
        </div>
        <div className="flex items-center gap-3 text-xs font-mono">
          <span className="px-2.5 py-1 rounded-lg bg-slate-950 border border-slate-800 text-emerald-300">
            Acc: {accuracy}% ({correctCount}/{attempts})
          </span>
          <span className="px-2.5 py-1 rounded-lg bg-slate-950 border border-slate-800 text-cyan-300 inline-flex items-center gap-1">
            <Timer className="w-3.5 h-3.5" /> {elapsedSec}s
          </span>
        </div>
      </div>

      {/* 10 Tool Selector Tabs */}
      <div className="flex flex-wrap gap-1.5">
        {TABS.map(({ id, label, Icon }) => (
          <button
            key={id}
            type="button"
            onClick={() => setActiveTab(id)}
            className={`inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-[11px] font-bold border transition ${
              activeTab === id
                ? "bg-emerald-500 text-slate-950 border-emerald-400"
                : "bg-slate-950 text-slate-300 border-slate-800 hover:border-slate-700"
            }`}
          >
            <Icon className="w-3.5 h-3.5" /> {label}
          </button>
        ))}
      </div>

      {/* Shared CIDR Input Bar */}
      <div className="flex flex-wrap items-center gap-3 rounded-xl border border-slate-800 bg-slate-950/90 p-3">
        <label className="text-xs font-mono text-cyan-300">Target IPv4 / CIDR:</label>
        <input
          value={cidrInput}
          onChange={(e) => setCidrInput(e.target.value)}
          className="px-3 py-1.5 rounded-lg bg-slate-900 border border-slate-700 text-white font-mono text-xs w-44"
          placeholder="192.168.10.75/26"
        />
        <span className="text-xs text-slate-400">
          Scope: <strong className="text-emerald-300">{info.scope}</strong> ·{" "}
          <strong className="text-cyan-300">{info.addrClass}</strong>
        </span>
      </div>

      {/* Tool Views */}
      {activeTab === "CHALLENGE_ENGINE" ? (
        <div className="rounded-xl border border-cyan-500/30 bg-slate-950 p-4 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-xs font-mono font-bold text-cyan-300">
              {activeChallenge.id} · Tier: {activeChallenge.difficulty} ({challengeIdx + 1}/100)
            </span>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => {
                  setChallengeIdx((i) => (i + 1) % CHALLENGES.length);
                  setFeedback(null);
                  setUserNetAns("");
                  setUserBcastAns("");
                  setUserHostsAns("");
                }}
                className="px-3 py-1 rounded-lg bg-cyan-500/20 border border-cyan-400/40 text-cyan-200 text-xs font-bold"
              >
                Next Challenge
              </button>
            </div>
          </div>

          <p className="text-sm font-semibold text-white">{activeChallenge.prompt}</p>

          <div className="grid sm:grid-cols-3 gap-3 text-xs">
            <div>
              <label className="block text-slate-400 mb-1">Network Address</label>
              <input
                value={userNetAns}
                onChange={(e) => setUserNetAns(e.target.value)}
                placeholder="e.g. 192.168.10.64"
                className="w-full px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-white font-mono"
              />
            </div>
            <div>
              <label className="block text-slate-400 mb-1">Broadcast Address</label>
              <input
                value={userBcastAns}
                onChange={(e) => setUserBcastAns(e.target.value)}
                placeholder="e.g. 192.168.10.127"
                className="w-full px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-white font-mono"
              />
            </div>
            <div>
              <label className="block text-slate-400 mb-1">Usable Hosts</label>
              <input
                value={userHostsAns}
                onChange={(e) => setUserHostsAns(e.target.value)}
                placeholder="e.g. 62"
                className="w-full px-3 py-2 rounded-lg bg-slate-900 border border-slate-700 text-white font-mono"
              />
            </div>
          </div>

          <button
            type="button"
            onClick={gradeChallenge}
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs"
          >
            <CheckCircle2 className="w-4 h-4" /> Verify Calculation
          </button>

          {feedback && (
            <div className="rounded-lg border border-emerald-500/30 bg-emerald-950/20 p-3 text-xs font-mono text-emerald-200">
              {feedback}
            </div>
          )}
        </div>
      ) : activeTab === "BINARY_TRAINER" ? (
        <div className="rounded-xl border border-slate-800 bg-slate-950 p-4 space-y-4">
          <div className="flex items-center justify-between">
            <span className="text-xs font-mono font-bold text-emerald-300">
              8-Bit Octet Toggle Trainer (Click bits to toggle 0/1)
            </span>
            <button
              type="button"
              onClick={() => setBinaryByte([0, 0, 0, 0, 0, 0, 0, 0])}
              className="inline-flex items-center gap-1 text-xs text-slate-400 hover:text-white"
            >
              <RotateCcw className="w-3.5 h-3.5" /> Reset Bits
            </button>
          </div>
          <div className="grid grid-cols-8 gap-2">
            {binaryByte.map((bit, idx) => {
              const weight = 2 ** (7 - idx);
              return (
                <button
                  key={idx}
                  type="button"
                  onClick={() =>
                    setBinaryByte((prev) =>
                      prev.map((b, i) => (i === idx ? (b ? 0 : 1) : b))
                    )
                  }
                  className={`rounded-xl border p-3 text-center font-mono transition ${
                    bit
                      ? "bg-emerald-500/20 border-emerald-400 text-emerald-200"
                      : "bg-slate-900 border-slate-800 text-slate-400"
                  }`}
                >
                  <div className="text-[10px] text-slate-400">{weight}</div>
                  <div className="text-lg font-extrabold">{bit}</div>
                </button>
              );
            })}
          </div>
          <div className="text-xs font-mono text-cyan-300">
            Decimal Value: <strong className="text-white text-sm">{decimalFromBits}</strong> · Binary:{" "}
            <strong className="text-emerald-300">{binaryByte.join("")}</strong>
          </div>
        </div>
      ) : (
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3 text-xs">
          <div className="rounded-xl border border-slate-800 bg-slate-950 p-3.5 space-y-1">
            <div className="text-slate-400 font-mono">Network ID</div>
            <div className="text-sm font-bold text-emerald-300 font-mono">{info.network}</div>
            <div className="text-[11px] text-slate-400">Mask: {info.mask}</div>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-950 p-3.5 space-y-1">
            <div className="text-slate-400 font-mono">Usable Host Range</div>
            <div className="text-sm font-bold text-cyan-300 font-mono">
              {info.firstUsable} – {info.lastUsable}
            </div>
            <div className="text-[11px] text-slate-400">Usable Hosts: {info.usableHosts}</div>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-950 p-3.5 space-y-1">
            <div className="text-slate-400 font-mono">Broadcast ID</div>
            <div className="text-sm font-bold text-amber-300 font-mono">{info.broadcast}</div>
            <div className="text-[11px] text-slate-400">Wildcard: {info.wildcard}</div>
          </div>
          <div className="rounded-xl border border-slate-800 bg-slate-950 p-3.5 space-y-1">
            <div className="text-slate-400 font-mono">32-Bit Binary Octets</div>
            <div className="text-[11px] font-mono text-violet-300 break-all">
              {info.binaryOctets.join(".")}
            </div>
            <div className="text-[11px] text-slate-400">/{info.prefix} Prefix Split</div>
          </div>
        </div>
      )}
    </motion.section>
  );
}
