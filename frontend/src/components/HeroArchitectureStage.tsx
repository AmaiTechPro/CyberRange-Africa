"use client";

import React, { useEffect, useState } from "react";

interface StageScene {
  code: string;
  domain: string;
  subtitle: string;
  accentHex: string;
}

const SCENES: StageScene[] = [
  {
    code: "01",
    domain: "ENTERPRISE NETWORKING",
    subtitle: "Core Routers • BGP/OSPF Fabric • VLAN & Fiber Switching",
    accentHex: "#34d399",
  },
  {
    code: "02",
    domain: "CYBERSECURITY & SOC",
    subtitle: "Zero-Trust Perimeter • SIEM Threat Detection • Incident Defense",
    accentHex: "#fb7185",
  },
  {
    code: "03",
    domain: "LINUX & AUTOMATION",
    subtitle: "NetDevOps Pipelines • Ansible & Python Orchestration • Bare-Metal Ops",
    accentHex: "#fbbf24",
  },
  {
    code: "04",
    domain: "CLOUD & KUBERNETES",
    subtitle: "Multi-Region Datacenters • Container Orchestration • Microservices",
    accentHex: "#38bdf8",
  },
  {
    code: "05",
    domain: "AI & MACHINE LEARNING",
    subtitle: "Foundational AI Theory • Neural Architectures • GPU Compute Clusters",
    accentHex: "#c084fc",
  },
];

export default function HeroArchitectureStage() {
  const [activeIdx, setActiveIdx] = useState(0);

  useEffect(() => {
    const interval = setInterval(() => {
      setActiveIdx((prev) => (prev + 1) % SCENES.length);
    }, 4200);
    return () => clearInterval(interval);
  }, []);

  const active = SCENES[activeIdx];

  return (
    <div
      aria-hidden="true"
      className="absolute inset-0 overflow-hidden pointer-events-none select-none"
    >
      {/* Crisp Illuminated Engineering Blueprint Grid */}
      <div
        className="absolute inset-0 opacity-55"
        style={{
          backgroundImage:
            "linear-gradient(to right, rgba(56,189,248,0.2) 1px, transparent 1px), linear-gradient(to bottom, rgba(56,189,248,0.2) 1px, transparent 1px)",
          backgroundSize: "44px 44px",
        }}
      />

      {/* Dynamic Domain Ambient Glow */}
      <div
        className="absolute -top-16 right-[18%] w-[560px] h-[460px] rounded-full blur-[120px] transition-colors duration-1000 opacity-45"
        style={{ backgroundColor: active.accentHex }}
      />

      {/* Responsive Full-Stage Architecture SVG (xMidYMid meet ensures zero cutoff on mobile OR wall-sized monitors) */}
      <div className="max-w-7xl mx-auto h-full relative">
        <svg
          viewBox="0 0 1280 640"
          fill="none"
          preserveAspectRatio="xMidYMid meet"
          className="w-full h-full opacity-95"
        >
          <defs>
            <linearGradient id="brightRack" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#1e293b" stopOpacity="0.94" />
              <stop offset="100%" stopColor="#0f172a" stopOpacity="0.97" />
            </linearGradient>
            <linearGradient id="vividFiber" x1="0%" y1="0%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#34d399" />
              <stop offset="33%" stopColor="#fb7185" />
              <stop offset="66%" stopColor="#38bdf8" />
              <stop offset="100%" stopColor="#c084fc" />
            </linearGradient>
            <filter id="neonGlow" x="-40%" y="-40%" width="180%" height="180%">
              <feGaussianBlur stdDeviation="3.5" result="blur" />
              <feMerge>
                <feMergeNode in="blur" />
                <feMergeNode in="SourceGraphic" />
              </feMerge>
            </filter>
          </defs>

          {/* TOP CLOUD & AI NEURAL FABRIC (Spans cleanly across upper-right & center) */}
          <g opacity={activeIdx >= 3 ? 1 : 0.88}>
            <ellipse
              cx="840"
              cy="96"
              rx="340"
              ry="56"
              stroke="#38bdf8"
              strokeOpacity="0.7"
              strokeWidth="1.8"
              strokeDasharray="7 5"
              fill="rgba(14,165,233,0.1)"
            />
            <line x1="585" y1="96" x2="755" y2="74" stroke="#34d399" strokeWidth="2" />
            <line x1="755" y1="74" x2="925" y2="74" stroke="#38bdf8" strokeWidth="2" />
            <line x1="925" y1="74" x2="1095" y2="96" stroke="#c084fc" strokeWidth="2" />

            {[
              { cx: 585, cy: 96, label: "K8S-CONTROL", c: "#38bdf8" },
              { cx: 755, cy: 74, label: "ZERO-TRUST-VPC", c: "#34d399" },
              { cx: 925, cy: 74, label: "AI-MODEL-CORE", c: "#c084fc" },
              { cx: 1095, cy: 96, label: "GPU-TENSOR-POD", c: "#fb7185" },
            ].map((n, i) => (
              <g key={i}>
                <circle
                  cx={n.cx}
                  cy={n.cy}
                  r="15"
                  fill="#0f172a"
                  stroke={n.c}
                  strokeWidth="2.5"
                  filter="url(#neonGlow)"
                />
                <circle cx={n.cx} cy={n.cy} r="5.5" fill={n.c} />
                <rect
                  x={n.cx - 50}
                  y={n.cy + 19}
                  width="100"
                  height="17"
                  rx="4"
                  fill="rgba(15,23,42,0.92)"
                  stroke={n.c}
                  strokeOpacity="0.55"
                  strokeWidth="1"
                />
                <text
                  x={n.cx}
                  y={n.cy + 30.5}
                  textAnchor="middle"
                  fill="#f8fafc"
                  fontSize="9"
                  fontWeight="bold"
                  fontFamily="monospace"
                >
                  {n.label}
                </text>
              </g>
            ))}
          </g>

          {/* THREE FULLY-VISIBLE 42U DATACENTER SERVER RACKS (Framed inside right/center-right stage so zero cutoff on any screen) */}
          {[
            { x: 645, y: 168, h: 390, title: "CORE-RTR-01 • BGP", lit: activeIdx === 0 || activeIdx === 2 },
            { x: 845, y: 155, h: 405, title: "SOC-FW-HA • IDS", lit: activeIdx === 1 || activeIdx === 2 },
            { x: 1045, y: 168, h: 390, title: "AI-GPU-CLUSTER", lit: activeIdx === 3 || activeIdx === 4 },
          ].map((rack, rIdx) => (
            <g key={rIdx} opacity={rack.lit ? 1 : 0.82}>
              <rect
                x={rack.x}
                y={rack.y}
                width="174"
                height={rack.h}
                rx="12"
                fill="url(#brightRack)"
                stroke={rack.lit ? active.accentHex : "#475569"}
                strokeWidth={rack.lit ? "2.5" : "1.8"}
              />
              {/* Top-of-Rack Switch Banner */}
              <rect
                x={rack.x + 12}
                y={rack.y + 12}
                width="150"
                height="26"
                rx="5"
                fill="#0f172a"
                stroke={rack.lit ? active.accentHex : "#64748b"}
                strokeWidth="1.2"
              />
              <text
                x={rack.x + 20}
                y={rack.y + 29}
                fill="#f8fafc"
                fontSize="10"
                fontWeight="bold"
                fontFamily="monospace"
              >
                {rack.title}
              </text>

              {/* 8 Illuminated Server Blades + RJ45/SFP+ Port Arrays */}
              {Array.from({ length: 8 }).map((_, bladeIdx) => {
                const by = rack.y + 48 + bladeIdx * 41;
                return (
                  <g key={bladeIdx}>
                    <rect
                      x={rack.x + 12}
                      y={by}
                      width="150"
                      height="31"
                      rx="5"
                      fill="#0b1220"
                      stroke="#334155"
                      strokeWidth="1.2"
                    />
                    {[0, 1, 2, 3, 4, 5].map((port) => (
                      <rect
                        key={port}
                        x={rack.x + 78 + port * 12}
                        y={by + 9.5}
                        width="8"
                        height="12"
                        rx="1.5"
                        fill="#1e293b"
                        stroke="#64748b"
                        strokeWidth="0.9"
                      />
                    ))}
                    <circle cx={rack.x + 25} cy={by + 15.5} r="3.5" fill="#34d399" filter="url(#neonGlow)">
                      <animate
                        attributeName="opacity"
                        values="1;0.35;1"
                        dur={`${1.2 + (bladeIdx % 4) * 0.4}s`}
                        repeatCount="indefinite"
                      />
                    </circle>
                    <circle cx={rack.x + 38} cy={by + 15.5} r="3.5" fill="#38bdf8" filter="url(#neonGlow)">
                      <animate
                        attributeName="opacity"
                        values="0.35;1;0.35"
                        dur={`${1.5 + (bladeIdx % 3) * 0.4}s`}
                        repeatCount="indefinite"
                      />
                    </circle>
                    <circle
                      cx={rack.x + 51}
                      cy={by + 15.5}
                      r="3.5"
                      fill={bladeIdx % 2 === 0 ? "#fbbf24" : "#f472b6"}
                    />
                  </g>
                );
              })}
            </g>
          ))}

          {/* HIGH-SPEED FIBER INTERCONNECT & ANIMATED PACKET STREAM */}
          <path
            d="M 585 96 L 732 168 L 932 155 L 1132 168 L 1095 96"
            stroke="url(#vividFiber)"
            strokeWidth="3"
            strokeDasharray="8 5"
            filter="url(#neonGlow)"
          />
          <circle r="6" fill="#34d399" filter="url(#neonGlow)">
            <animateMotion
              dur="4.5s"
              repeatCount="indefinite"
              path="M 585 96 L 732 168 L 932 155 L 1132 168 L 1095 96"
            />
          </circle>
          <circle r="5.5" fill="#c084fc" filter="url(#neonGlow)">
            <animateMotion
              dur="4.5s"
              begin="2.2s"
              repeatCount="indefinite"
              path="M 585 96 L 732 168 L 932 155 L 1132 168 L 1095 96"
            />
          </circle>
        </svg>
      </div>

      {/* Self-Cycling Live Domain & Architecture Telemetry Bar (Bottom-Right) */}
      <div className="hidden md:flex items-center gap-3 absolute bottom-4 right-6 px-4 py-2 rounded-xl bg-slate-900/95 border border-slate-600/80 backdrop-blur-md shadow-2xl">
        <span
          className="w-2.5 h-2.5 rounded-full animate-ping"
          style={{ backgroundColor: active.accentHex }}
        />
        <div className="text-xs font-mono">
          <span className="text-slate-400">{active.code}/05 • </span>
          <span className="text-white font-bold">{active.domain}</span>
          <span className="text-slate-200"> — {active.subtitle}</span>
        </div>
        <div className="flex items-center gap-1.5 ml-2">
          {SCENES.map((s, idx) => (
            <span
              key={s.code}
              className={`h-1.5 rounded-full transition-all duration-500 ${
                idx === activeIdx ? "w-6 bg-emerald-400" : "w-2 bg-slate-600"
              }`}
            />
          ))}
        </div>
      </div>
    </div>
  );
}
