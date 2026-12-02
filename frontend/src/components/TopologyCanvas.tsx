"use client";

import React, { useRef, useState } from "react";

export interface TopoNode {
  id: string;
  hostname?: string;
  role?: string;
  model?: string;
  x?: number;
  y?: number;
}

export interface TopoLink {
  id?: string;
  source_node: string;
  source_if: string;
  target_node: string;
  target_if: string;
  link_type?: string;
  delay_ms?: number;
  loss_pct?: number;
}

export interface DeviceCatalogItem {
  role: string;
  label: string;
  prefix: string;
  defaultIf: string;
  category:
    | "Routers"
    | "Switches"
    | "Firewalls"
    | "Wireless"
    | "End Devices"
    | "WAN & SP"
    | "Security"
    | "Data Center"
    | "Automation";
  shape: "router" | "l3_switch" | "switch" | "firewall" | "wireless" | "server" | "pc" | "phone" | "cloud";
  accent: string;
}

export const CISCO_DEVICE_CATALOG: DeviceCatalogItem[] = [
  // Routers
  { role: "router", label: "ISR 4331 Router", prefix: "R", defaultIf: "Gi0/0", category: "Routers", shape: "router", accent: "#38bdf8" },
  { role: "isr4321", label: "ISR 4321 Branch", prefix: "R", defaultIf: "Gi0/0", category: "Routers", shape: "router", accent: "#38bdf8" },
  { role: "isr4351", label: "ISR 4351 Core", prefix: "CORE", defaultIf: "Gi0/0/0", category: "Routers", shape: "router", accent: "#0ea5e9" },
  { role: "edge_router", label: "Edge Router", prefix: "EDGE", defaultIf: "Gi0/0", category: "Routers", shape: "router", accent: "#38bdf8" },
  { role: "bgp_router", label: "BGP Border Router", prefix: "BGP", defaultIf: "Gi0/0", category: "Routers", shape: "router", accent: "#0284c7" },
  { role: "dmvpn_hub", label: "DMVPN Hub", prefix: "HUB", defaultIf: "Gi0/0", category: "Routers", shape: "router", accent: "#22d3ee" },
  { role: "dmvpn_spoke", label: "DMVPN Spoke", prefix: "SPOKE", defaultIf: "Gi0/0", category: "Routers", shape: "router", accent: "#22d3ee" },

  // Switches
  { role: "switch", label: "Catalyst 2960 (L2)", prefix: "SW", defaultIf: "Gi0/1", category: "Switches", shape: "switch", accent: "#818cf8" },
  { role: "l3_switch", label: "Catalyst 3560 (L3)", prefix: "MLS", defaultIf: "Gi0/1", category: "Switches", shape: "l3_switch", accent: "#6366f1" },
  { role: "catalyst_3850", label: "Catalyst 3850 Dist", prefix: "DIST", defaultIf: "Gi1/0/1", category: "Switches", shape: "l3_switch", accent: "#6366f1" },
  { role: "catalyst_9300", label: "Catalyst 9300 Core", prefix: "CORE-SW", defaultIf: "Te1/0/1", category: "Switches", shape: "l3_switch", accent: "#4f46e5" },
  { role: "spine_switch", label: "Spine Switch", prefix: "SPINE", defaultIf: "Eth1/1", category: "Data Center", shape: "l3_switch", accent: "#8b5cf6" },
  { role: "leaf_switch", label: "Leaf Switch", prefix: "LEAF", defaultIf: "Eth1/1", category: "Data Center", shape: "switch", accent: "#8b5cf6" },

  // Firewalls
  { role: "asa", label: "Cisco ASA 5506-X", prefix: "ASA", defaultIf: "Gi1/1", category: "Firewalls", shape: "firewall", accent: "#f97316" },
  { role: "asa_5525", label: "Cisco ASA 5525", prefix: "ASA", defaultIf: "Gi0/0", category: "Firewalls", shape: "firewall", accent: "#f97316" },
  { role: "ngfw", label: "Firepower NGFW", prefix: "NGFW", defaultIf: "Eth1/1", category: "Firewalls", shape: "firewall", accent: "#ea580c" },
  { role: "vpn_concentrator", label: "VPN Concentrator", prefix: "VPN", defaultIf: "Gi0/0", category: "Firewalls", shape: "firewall", accent: "#fb923c" },

  // Wireless
  { role: "wlc", label: "Cisco 9800 WLC", prefix: "WLC", defaultIf: "Gi1", category: "Wireless", shape: "wireless", accent: "#2dd4bf" },
  { role: "lightweight_ap", label: "Lightweight AP", prefix: "LAP", defaultIf: "Gi0", category: "Wireless", shape: "wireless", accent: "#14b8a6" },
  { role: "wireless_router", label: "Wireless Router", prefix: "WR", defaultIf: "Gi0/0", category: "Wireless", shape: "wireless", accent: "#2dd4bf" },

  // End Devices
  { role: "pc", label: "PC Workstation", prefix: "PC", defaultIf: "eth0", category: "End Devices", shape: "pc", accent: "#34d399" },
  { role: "laptop", label: "Laptop Client", prefix: "LAPTOP", defaultIf: "eth0", category: "End Devices", shape: "pc", accent: "#34d399" },
  { role: "server", label: "Enterprise Server", prefix: "SRV", defaultIf: "eth0", category: "End Devices", shape: "server", accent: "#a78bfa" },
  { role: "dns_server", label: "DNS / DHCP Server", prefix: "DNS", defaultIf: "eth0", category: "End Devices", shape: "server", accent: "#a78bfa" },
  { role: "web_server", label: "Web / HTTP Server", prefix: "WEB", defaultIf: "eth0", category: "End Devices", shape: "server", accent: "#a78bfa" },
  { role: "syslog_server", label: "Syslog / NTP / SNMP", prefix: "LOG", defaultIf: "eth0", category: "End Devices", shape: "server", accent: "#a78bfa" },
  { role: "ip_phone", label: "Cisco IP Phone", prefix: "PHONE", defaultIf: "eth0", category: "End Devices", shape: "phone", accent: "#38bdf8" },
  { role: "modem", label: "Cable / DSL Modem", prefix: "MODEM", defaultIf: "eth0", category: "End Devices", shape: "phone", accent: "#94a3b8" },

  // WAN & Service Provider
  { role: "isp_cloud", label: "ISP / Internet Cloud", prefix: "ISP", defaultIf: "Gi0/0", category: "WAN & SP", shape: "cloud", accent: "#94a3b8" },
  { role: "mpls_cloud", label: "MPLS Core Cloud", prefix: "MPLS", defaultIf: "Gi0/0", category: "WAN & SP", shape: "cloud", accent: "#60a5fa" },
  { role: "pe_router", label: "Provider Edge (PE)", prefix: "PE", defaultIf: "Gi0/0", category: "WAN & SP", shape: "router", accent: "#60a5fa" },
  { role: "rr_router", label: "Route Reflector (RR)", prefix: "RR", defaultIf: "Gi0/0", category: "WAN & SP", shape: "router", accent: "#60a5fa" },

  // Security & SOC
  { role: "radius_server", label: "ISE / AAA RADIUS", prefix: "ISE", defaultIf: "eth0", category: "Security", shape: "server", accent: "#f43f5e" },
  { role: "ids", label: "IPS / IDS Sensor", prefix: "IPS", defaultIf: "eth0", category: "Security", shape: "firewall", accent: "#f43f5e" },
  { role: "siem_node", label: "SIEM / SOC Collector", prefix: "SIEM", defaultIf: "eth0", category: "Security", shape: "server", accent: "#fb7185" },

  // Data Center & Automation
  { role: "load_balancer", label: "Load Balancer", prefix: "LB", defaultIf: "eth0", category: "Data Center", shape: "l3_switch", accent: "#c084fc" },
  { role: "ansible_controller", label: "Ansible / NETCONF", prefix: "AUTO", defaultIf: "eth0", category: "Automation", shape: "server", accent: "#facc15" },
  { role: "linux_host", label: "Linux Admin Host", prefix: "LINUX", defaultIf: "eth0", category: "Automation", shape: "pc", accent: "#eab308" },
];

export const LINK_TYPES: { id: string; label: string; color: string; dash?: string; badge: string }[] = [
  { id: "patch", label: "Copper Straight-Through", color: "#10b981", badge: "Cu" },
  { id: "fiber", label: "Fiber Optic (10G/40G)", color: "#f59e0b", badge: "Fiber" },
  { id: "trunk", label: "802.1Q VLAN Trunk", color: "#38bdf8", badge: "Trunk" },
  { id: "etherchannel", label: "EtherChannel (LACP/PAgP)", color: "#818cf8", badge: "Po" },
  { id: "serial", label: "Serial DCE / DTE", color: "#ef4444", dash: "6,3", badge: "Serial" },
  { id: "console", label: "Rollover Console", color: "#06b6d4", dash: "2,3", badge: "Con" },
  { id: "wireless", label: "802.11 Wireless Link", color: "#2dd4bf", dash: "3,4", badge: "WiFi" },
  { id: "gre_tunnel", label: "GRE Tunnel", color: "#a855f7", dash: "8,4", badge: "GRE" },
  { id: "ipsec_tunnel", label: "IPsec Site-to-Site VPN", color: "#f97316", dash: "8,3,2,3", badge: "IPsec" },
  { id: "dmvpn", label: "DMVPN Cloud Tunnel", color: "#ec4899", dash: "6,3", badge: "DMVPN" },
  { id: "mpls_lsp", label: "MPLS LSP Circuit", color: "#60a5fa", dash: "10,4", badge: "MPLS" },
  { id: "internet", label: "WAN / Internet Uplinks", color: "#94a3b8", badge: "WAN" },
];

export function resolveDeviceMeta(role: string): DeviceCatalogItem {
  const key = (role || "router").toLowerCase();
  const exact = CISCO_DEVICE_CATALOG.find((d) => d.role === key);
  if (exact) return exact;
  if (key.includes("l3") || key.includes("multilayer") || key.includes("3560") || key.includes("3850") || key.includes("9300") || key.includes("core_sw") || key.includes("dist") || key.includes("spine")) {
    return CISCO_DEVICE_CATALOG.find((d) => d.role === "l3_switch")!;
  }
  if (key.includes("switch") || key.includes("2960") || key.includes("leaf")) {
    return CISCO_DEVICE_CATALOG.find((d) => d.role === "switch")!;
  }
  if (key.includes("asa") || key.includes("firewall") || key.includes("ngfw") || key.includes("vpn")) {
    return CISCO_DEVICE_CATALOG.find((d) => d.role === "asa")!;
  }
  if (key.includes("wlc") || key.includes("wireless") || key.includes("ap")) {
    return CISCO_DEVICE_CATALOG.find((d) => d.role === "wlc")!;
  }
  if (key.includes("cloud") || key.includes("isp") || key.includes("mpls")) {
    return CISCO_DEVICE_CATALOG.find((d) => d.role === "isp_cloud")!;
  }
  if (key.includes("server") || key.includes("radius") || key.includes("siem") || key.includes("ansible")) {
    return CISCO_DEVICE_CATALOG.find((d) => d.role === "server")!;
  }
  if (key.includes("phone") || key.includes("modem")) {
    return CISCO_DEVICE_CATALOG.find((d) => d.role === "ip_phone")!;
  }
  if (key.includes("host") || key.includes("pc") || key.includes("laptop") || key.includes("client") || key.includes("iot")) {
    return CISCO_DEVICE_CATALOG.find((d) => d.role === "pc")!;
  }
  return CISCO_DEVICE_CATALOG[0];
}

interface TopologyCanvasProps {
  nodes: TopoNode[];
  links: TopoLink[];
  activeNodeId?: string;
  onSelectNode?: (nodeId: string) => void;
  editable?: boolean;
  onMoveNode?: (nodeId: string, x: number, y: number) => void;
  heightClass?: string;
}

export function TopologyCanvas({
  nodes,
  links,
  activeNodeId,
  onSelectNode,
  editable = false,
  onMoveNode,
  heightClass = "h-64",
}: TopologyCanvasProps) {
  const svgRef = useRef<SVGSVGElement | null>(null);
  const [draggingId, setDraggingId] = useState<string | null>(null);

  const handlePointerMove = (e: React.PointerEvent<SVGSVGElement>) => {
    if (!editable || !draggingId || !onMoveNode || !svgRef.current) return;
    const rect = svgRef.current.getBoundingClientRect();
    const scaleX = 520 / rect.width;
    const scaleY = 280 / rect.height;
    const x = Math.max(32, Math.min(488, Math.round((e.clientX - rect.left) * scaleX)));
    const y = Math.max(28, Math.min(242, Math.round((e.clientY - rect.top) * scaleY)));
    onMoveNode(draggingId, x, y);
  };

  const renderShape = (shape: DeviceCatalogItem["shape"], cx: number, cy: number, stroke: string, fill: string, sw: number) => {
    switch (shape) {
      case "router":
        return (
          <g>
            <circle cx={cx} cy={cy} r="22" fill={fill} stroke={stroke} strokeWidth={sw} />
            <path d={`M ${cx - 10} ${cy - 6} L ${cx - 3} ${cy - 2} M ${cx + 10} ${cy - 6} L ${cx + 3} ${cy - 2} M ${cx - 3} ${cy + 2} L ${cx - 10} ${cy + 6} M ${cx + 3} ${cy + 2} L ${cx + 10} ${cy + 6}`} stroke={stroke} strokeWidth="1.2" opacity="0.55" />
          </g>
        );
      case "l3_switch":
        return (
          <g>
            <rect x={cx - 22} y={cy - 18} width="44" height="36" rx="6" fill={fill} stroke={stroke} strokeWidth={sw} />
            <circle cx={cx} cy={cy} r="11" fill="none" stroke={stroke} strokeWidth="1.2" opacity="0.55" />
          </g>
        );
      case "switch":
        return (
          <g>
            <rect x={cx - 24} y={cy - 15} width="48" height="30" rx="5" fill={fill} stroke={stroke} strokeWidth={sw} />
            <path d={`M ${cx - 14} ${cy - 6} H ${cx + 14} M ${cx - 14} ${cy + 6} H ${cx + 14}`} stroke={stroke} strokeWidth="1.2" opacity="0.45" />
          </g>
        );
      case "firewall":
        return (
          <g>
            <rect x={cx - 23} y={cy - 17} width="46" height="34" rx="4" fill={fill} stroke={stroke} strokeWidth={sw} />
            <path d={`M ${cx - 23} ${cy - 5} H ${cx + 23} M ${cx - 23} ${cy + 6} H ${cx + 23} M ${cx} ${cy - 17} V ${cy - 5} M ${cx - 10} ${cy - 5} V ${cy + 6} M ${cx + 10} ${cy - 5} V ${cy + 6}`} stroke={stroke} strokeWidth="1" opacity="0.45" />
          </g>
        );
      case "wireless":
        return (
          <g>
            <rect x={cx - 21} y={cy - 14} width="42" height="28" rx="7" fill={fill} stroke={stroke} strokeWidth={sw} />
            <path d={`M ${cx - 10} ${cy - 18} Q ${cx} ${cy - 25} ${cx + 10} ${cy - 18}`} fill="none" stroke={stroke} strokeWidth="1.5" />
          </g>
        );
      case "server":
        return (
          <g>
            <rect x={cx - 17} y={cy - 22} width="34" height="44" rx="4" fill={fill} stroke={stroke} strokeWidth={sw} />
            <line x1={cx - 11} y1={cy - 12} x2={cx + 11} y2={cy - 12} stroke={stroke} strokeWidth="1.4" opacity="0.6" />
            <line x1={cx - 11} y1={cy + 12} x2={cx + 11} y2={cy + 12} stroke={stroke} strokeWidth="1.4" opacity="0.6" />
          </g>
        );
      case "cloud":
        return (
          <g>
            <ellipse cx={cx} cy={cy} rx="28" ry="18" fill={fill} stroke={stroke} strokeWidth={sw} strokeDasharray="4,2" />
          </g>
        );
      case "phone":
        return (
          <g>
            <rect x={cx - 19} y={cy - 15} width="38" height="30" rx="8" fill={fill} stroke={stroke} strokeWidth={sw} />
          </g>
        );
      case "pc":
      default:
        return (
          <g>
            <rect x={cx - 21} y={cy - 17} width="42" height="28" rx="4" fill={fill} stroke={stroke} strokeWidth={sw} />
            <path d={`M ${cx - 12} ${cy + 15} H ${cx + 12}`} stroke={stroke} strokeWidth="2.5" strokeLinecap="round" />
          </g>
        );
    }
  };

  return (
    <svg
      ref={svgRef}
      viewBox="0 0 520 280"
      onPointerMove={handlePointerMove}
      onPointerUp={() => setDraggingId(null)}
      onPointerLeave={() => setDraggingId(null)}
      className={`w-full ${heightClass} bg-slate-950 rounded-lg border border-slate-900 select-none`}
    >
      <defs>
        <pattern id="netlab-grid" width="20" height="20" patternUnits="userSpaceOnUse">
          <path d="M 20 0 L 0 0 0 20" fill="none" stroke="#0f172a" strokeWidth="1" />
        </pattern>
      </defs>
      <rect width="520" height="280" fill="url(#netlab-grid)" />

      {/* Links & Cables */}
      {links.map((lk, i) => {
        const sIdx = nodes.findIndex((n) => n.id === lk.source_node);
        const tIdx = nodes.findIndex((n) => n.id === lk.target_node);
        if (sIdx === -1 || tIdx === -1) return null;
        const sx = nodes[sIdx]?.x ?? 90 + sIdx * 130;
        const sy = nodes[sIdx]?.y ?? 130;
        const tx = nodes[tIdx]?.x ?? 90 + tIdx * 130;
        const ty = nodes[tIdx]?.y ?? 130;
        const lMeta = LINK_TYPES.find((lt) => lt.id === (lk.link_type || "patch")) || LINK_TYPES[0];
        const isEtherChannel = lk.link_type === "etherchannel";

        return (
          <g key={i}>
            <line
              x1={sx}
              y1={sy}
              x2={tx}
              y2={ty}
              stroke={lMeta.color}
              strokeWidth={isEtherChannel ? "3.5" : "2.2"}
              strokeDasharray={lMeta.dash}
              strokeOpacity="0.8"
            />
            {isEtherChannel && (
              <circle cx={(sx + tx) / 2} cy={(sy + ty) / 2} r="7" fill="#0f172a" stroke={lMeta.color} strokeWidth="1.5" />
            )}
            <text
              x={(sx + tx) / 2}
              y={(sy + ty) / 2 - 7}
              fill="#cbd5e1"
              fontSize="8.5"
              textAnchor="middle"
              fontFamily="monospace"
            >
              {lk.source_if} ↔ {lk.target_if}
              {lk.link_type && lk.link_type !== "patch" ? ` [${lMeta.badge}]` : ""}
            </text>
          </g>
        );
      })}

      {/* Cisco Network Devices */}
      {nodes.map((n, idx) => {
        const cx = n.x ?? 90 + idx * 130;
        const cy = n.y ?? 130;
        const isSelected = activeNodeId === n.id;
        const meta = resolveDeviceMeta(n.role);
        const stroke = isSelected ? "#34d399" : meta.accent;
        const fill = isSelected ? "#064e3b" : "#0f172a";

        return (
          <g
            key={n.id}
            onPointerDown={() => {
              if (editable) setDraggingId(n.id);
              onSelectNode?.(n.id);
            }}
            className={editable ? "cursor-grab active:cursor-grabbing" : "cursor-pointer"}
          >
            {renderShape(meta.shape, cx, cy, stroke, fill, isSelected ? 3 : 2)}
            <text x={cx} y={cy + 3.5} fill="#f8fafc" fontSize="9.5" fontWeight="bold" textAnchor="middle" fontFamily="monospace">
              {n.id}
            </text>
            <text x={cx} y={cy + 34} fill="#94a3b8" fontSize="9" textAnchor="middle">
              {n.hostname || n.id}
            </text>
          </g>
        );
      })}
    </svg>
  );
}
