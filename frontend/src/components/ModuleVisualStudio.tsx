"use client";

import React, { useState } from "react";
import { Cpu, Layers, RefreshCw, CheckCircle2, XCircle } from "lucide-react";

function ipToInt(ip: string): number {
  const parts = ip.split(".").map((n) => parseInt(n, 10));
  if (parts.length !== 4 || parts.some((p) => isNaN(p) || p < 0 || p > 255)) return 0;
  return (((parts[0] << 24) >>> 0) + (parts[1] << 16) + (parts[2] << 8) + parts[3]) >>> 0;
}

function intToIp(num: number): string {
  return [(num >>> 24) & 255, (num >>> 16) & 255, (num >>> 8) & 255, num & 255].join(".");
}

export function ModuleVisualStudio({ diagramType, moduleTitle }: { diagramType: string; moduleTitle: string }) {
  const [ipInput, setIpInput] = useState("192.168.10.138");
  const [cidr, setCidr] = useState(26);
  const [quizTarget, setQuizTarget] = useState({
    ip: "172.16.45.138",
    cidr: 26,
    ansNet: "172.16.45.128",
    ansBcast: "172.16.45.191",
  });
  const [userNet, setUserNet] = useState("");
  const [userBcast, setUserBcast] = useState("");
  const [drillResult, setDrillResult] = useState<boolean | null>(null);
  const [activeLayer, setActiveLayer] = useState(4);

  if (diagramType === "subnet_visualizer") {
    const maskInt = cidr === 0 ? 0 : (0xffffffff << (32 - cidr)) >>> 0;
    const ipInt = ipToInt(ipInput);
    const netInt = (ipInt & maskInt) >>> 0;
    const bcastInt = (netInt | (~maskInt >>> 0)) >>> 0;
    const usable = cidr >= 31 ? (cidr === 32 ? 1 : 2) : Math.pow(2, 32 - cidr) - 2;

    const generateDrill = () => {
      const prefixes = [25, 26, 27, 28, 29, 30];
      const p = prefixes[Math.floor(Math.random() * prefixes.length)];
      const lastOctet = Math.floor(Math.random() * 250) + 1;
      const sampleIp = `10.10.24.${lastOctet}`;
      const m = (0xffffffff << (32 - p)) >>> 0;
      const n = (ipToInt(sampleIp) & m) >>> 0;
      const b = (n | (~m >>> 0)) >>> 0;
      setQuizTarget({ ip: sampleIp, cidr: p, ansNet: intToIp(n), ansBcast: intToIp(b) });
      setUserNet("");
      setUserBcast("");
      setDrillResult(null);
    };

    const checkDrill = () => {
      setDrillResult(userNet.trim() === quizTarget.ansNet && userBcast.trim() === quizTarget.ansBcast);
    };

    return (
      <div className="space-y-6">
        <div className="rounded-xl border border-slate-800 bg-slate-950 p-5">
          <div className="flex items-center gap-2 text-emerald-400 font-bold text-sm mb-4">
            <Cpu className="w-4 h-4" /> Interactive IPv4 CIDR &amp; Bit-Boundary Visualizer
          </div>
          <div className="grid sm:grid-cols-2 gap-4 mb-4">
            <div>
              <label className="block text-xs text-slate-400 mb-1">Host IPv4 Address</label>
              <input
                value={ipInput}
                onChange={(e) => setIpInput(e.target.value)}
                className="w-full rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 font-mono text-sm text-white"
              />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">CIDR Prefix: /{cidr}</label>
              <input
                type="range"
                min={8}
                max={30}
                value={cidr}
                onChange={(e) => setCidr(Number(e.target.value))}
                className="w-full accent-emerald-500 mt-2"
              />
            </div>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 text-xs font-mono">
            <div className="p-3 rounded-lg bg-slate-900 border border-slate-800">
              <div className="text-slate-400">Subnet Mask</div>
              <div className="text-emerald-400 font-bold mt-1">{intToIp(maskInt)}</div>
            </div>
            <div className="p-3 rounded-lg bg-slate-900 border border-slate-800">
              <div className="text-slate-400">Network ID</div>
              <div className="text-white font-bold mt-1">{intToIp(netInt)}</div>
            </div>
            <div className="p-3 rounded-lg bg-slate-900 border border-slate-800">
              <div className="text-slate-400">First Usable</div>
              <div className="text-sky-400 font-bold mt-1">{intToIp(netInt + 1)}</div>
            </div>
            <div className="p-3 rounded-lg bg-slate-900 border border-slate-800">
              <div className="text-slate-400">Broadcast ID</div>
              <div className="text-amber-400 font-bold mt-1">{intToIp(bcastInt)}</div>
            </div>
            <div className="p-3 rounded-lg bg-slate-900 border border-slate-800">
              <div className="text-slate-400">Usable Hosts</div>
              <div className="text-emerald-300 font-bold mt-1">{usable.toLocaleString()}</div>
            </div>
          </div>
        </div>

        <div className="rounded-xl border border-amber-500/30 bg-slate-950 p-5">
          <div className="flex items-center justify-between mb-3">
            <span className="font-bold text-amber-300 text-sm">CCNA Speed Subnetting Challenge</span>
            <button
              onClick={generateDrill}
              className="px-3 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-xs text-slate-200 inline-flex items-center gap-1"
            >
              <RefreshCw className="w-3 h-3" /> New Subnet
            </button>
          </div>
          <p className="text-xs text-slate-300 mb-3">
            Calculate the exact Network Address and Broadcast Address for:{" "}
            <span className="font-mono text-emerald-400 font-bold text-sm">
              {quizTarget.ip}/{quizTarget.cidr}
            </span>
          </p>
          <div className="grid sm:grid-cols-3 gap-3">
            <input
              placeholder="Network ID (e.g. 172.16.45.128)"
              value={userNet}
              onChange={(e) => setUserNet(e.target.value)}
              className="rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 font-mono text-xs text-white"
            />
            <input
              placeholder="Broadcast ID (e.g. 172.16.45.191)"
              value={userBcast}
              onChange={(e) => setUserBcast(e.target.value)}
              className="rounded-lg bg-slate-900 border border-slate-700 px-3 py-2 font-mono text-xs text-white"
            />
            <button
              onClick={checkDrill}
              className="rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs py-2"
            >
              Check Calculation
            </button>
          </div>
          {drillResult !== null && (
            <div className={`mt-3 text-xs font-semibold flex items-center gap-1.5 ${drillResult ? "text-emerald-400" : "text-rose-400"}`}>
              {drillResult ? (
                <>
                  <CheckCircle2 className="w-4 h-4" /> Exact match! Network {quizTarget.ansNet} · Broadcast {quizTarget.ansBcast}.
                </>
              ) : (
                <>
                  <XCircle className="w-4 h-4" /> Not quite — Expected Network {quizTarget.ansNet} and Broadcast {quizTarget.ansBcast}.
                </>
              )}
            </div>
          )}
        </div>
      </div>
    );
  }

  const osiLayers = [
    { num: 7, name: "Application", pdu: "Data", proto: "HTTP/S, DNS, DHCP, SSH, SMTP, SNMP", desc: "Provides network services directly to end-user applications." },
    { num: 6, name: "Presentation", pdu: "Data", proto: "TLS/SSL, JPEG, JSON, ASCII", desc: "Handles encryption, compression, and data format translation." },
    { num: 5, name: "Session", pdu: "Data", proto: "NetBIOS, RPC, Sockets", desc: "Establishes, manages, and terminates dialogue sessions between hosts." },
    { num: 4, name: "Transport", pdu: "Segment / Datagram", proto: "TCP (Reliable), UDP (Fast)", desc: "End-to-end port addressing, segmentation, flow control, and error recovery." },
    { num: 3, name: "Network", pdu: "Packet", proto: "IPv4, IPv6, ICMP, OSPF", desc: "Logical addressing and path determination across routed internetworks." },
    { num: 2, name: "Data Link", pdu: "Frame", proto: "Ethernet 802.3, 802.1Q, Wi-Fi 802.11, ARP", desc: "Physical 48-bit MAC addressing, VLAN tagging, and FCS frame error checking." },
    { num: 1, name: "Physical", pdu: "Bits", proto: "Cat6 Copper, Single-Mode Fiber, RF", desc: "Transmits raw binary 1s and 0s over physical transmission media." },
  ];

  const selected = osiLayers.find((l) => l.num === activeLayer) || osiLayers[3];

  return (
    <div className="rounded-xl border border-slate-800 bg-slate-950 p-5 space-y-5">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2 text-emerald-400 font-bold text-sm">
          <Layers className="w-4 h-4" /> Interactive Protocol &amp; Encapsulation Architecture — {moduleTitle}
        </div>
        <span className="text-[11px] font-mono text-slate-400">Click any layer to inspect PDU &amp; protocols</span>
      </div>

      <div className="grid md:grid-cols-2 gap-5 items-center">
        <div className="space-y-1.5">
          {osiLayers.map((l) => (
            <button
              key={l.num}
              onClick={() => setActiveLayer(l.num)}
              className={`w-full px-3.5 py-2 rounded-lg border text-left flex items-center justify-between text-xs transition ${
                activeLayer === l.num
                  ? "bg-emerald-500/15 border-emerald-500 text-white font-bold"
                  : "bg-slate-900 border-slate-800 text-slate-300 hover:border-slate-700"
              }`}
            >
              <span>
                <span className="font-mono text-emerald-400 mr-2">L{l.num}</span> {l.name}
              </span>
              <span className="font-mono text-[11px] px-2 py-0.5 rounded bg-slate-950 text-amber-300">{l.pdu}</span>
            </button>
          ))}
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-5 space-y-3">
          <div className="text-xs font-mono uppercase text-emerald-400">Layer {selected.num} Inspection</div>
          <h4 className="text-lg font-bold text-white">{selected.name} Layer</h4>
          <p className="text-xs text-slate-300 leading-relaxed">{selected.desc}</p>
          <div className="pt-2 border-t border-slate-800 text-xs space-y-1.5 font-mono">
            <div>
              <span className="text-slate-400">PDU Encapsulation:</span>{" "}
              <span className="text-amber-300 font-bold">{selected.pdu}</span>
            </div>
            <div>
              <span className="text-slate-400">Key Protocols:</span>{" "}
              <span className="text-emerald-300">{selected.proto}</span>
            </div>
          </div>
          <div className="pt-3">
            <div className="text-[11px] text-slate-400 mb-1.5">Wire Frame Encapsulation Layout:</div>
            <div className="flex flex-wrap gap-1 font-mono text-[11px]">
              <span className="px-2 py-1 rounded bg-sky-500/20 border border-sky-500/40 text-sky-300">L2 Eth Header</span>
              <span className="px-2 py-1 rounded bg-emerald-500/20 border border-emerald-500/40 text-emerald-300">L3 IPv4/v6</span>
              <span className="px-2 py-1 rounded bg-amber-500/20 border border-amber-500/40 text-amber-300">L4 TCP/UDP</span>
              <span className="px-2 py-1 rounded bg-purple-500/20 border border-purple-500/40 text-purple-300">L7 Payload</span>
              <span className="px-2 py-1 rounded bg-slate-800 border border-slate-700 text-slate-300">FCS</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
