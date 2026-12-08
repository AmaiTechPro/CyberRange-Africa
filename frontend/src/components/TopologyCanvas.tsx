"use client";

import React, { useMemo, useRef, useState } from "react";

export type TopologyLayer =
  | "physical"
  | "logical"
  | "routing"
  | "vlan"
  | "wireless"
  | "security"
  | "ha"
  | "enterprise"
  | "wan"
  | "datacenter"
  | "cloud"
  | "dr"
  | "soc"
  | "threat"
  | "attack_path"
  | "defensive"
  | "incident_timeline"
  | "operations"
  | "collaboration"
  | "change"
  | "audit"
  | "incident"
  | "certification"
  | "integrity"
  | "digital_twin"
  | "migration"
  | "risk"
  | "capacity"
    | "timeline"
  | "global_ecosystem"
    | "multicloud"
    | "privacy_trust"
    | "resilience_dr"
    | "hyper_scale"
  | "grc_governance"
  | "grc_risk"
  | "grc_compliance"
  | "grc_audit"
    | "grc_policy"
  | "goc_overview"
    | "goc_service_map"
  | "ai_intelligence";

export type CanvasViewMode = "icon" | "detailed";

export type ProtocolState =
  | "up"
  | "down"
  | "stp_blocked"
  | "root_bridge"
  | "hsrp_active"
  | "hsrp_standby"
  | "ospf_neighbor"
  | "bgp_neighbor"
  | "port_security";

export interface InterfaceTelemetry {
  name: string;
  status: "up/up" | "down/down" | "admin-down";
  speed: string;
  duplex: "Full" | "Half" | "Auto";
  ip?: string;
  vlan?: number | string;
  protocolBadge?: string;
}

export interface TopoNode {
  id: string;
  hostname?: string;
  role?: string;
  model?: string;
  variant?: string;
  site?: string;
  tier?: string;
  routing_domain?: string;
  default_gateway?: string;
  groupId?: string;
  x?: number;
  y?: number;
  status?: "online" | "booting" | "error";
  protocolFlags?: ProtocolState[];
  validationIssues?: string[];
  interfaces?: Record<string, any>;
}

export interface TopoLink {
  id?: string;
  source_node: string;
  source_if: string;
  target_node: string;
  target_if: string;
  link_type?: string;
  vlan?: number;
  channel_group?: number;
  status?: "up" | "down" | "stp_blocked";
  validationIssue?: string;
  delay_ms?: number;
  loss_pct?: number;
}

export interface TopologyGroup {
  id: string;
  label: string;
  color: string;
  nodeIds: string[];
}

export interface DeviceCatalogItem {
  role: string;
  label: string;
  modelName: string;
  prefix: string;
  defaultIf: string;
  ports: string[];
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
  shape:
    | "isr_router"
    | "asr_router"
    | "access_switch"
    | "dist_switch"
    | "core_switch"
    | "asa_firewall"
    | "firepower_ngfw"
    | "wlc"
    | "access_point"
    | "server"
    | "pc"
    | "laptop"
    | "phone"
    | "cloud"
    | "isp_node";
  accent: string;
}

export const CISCO_DEVICE_CATALOG: DeviceCatalogItem[] = [
  // Routers (ISR & ASR)
  {
    role: "router",
    label: "ISR 4331 Router",
    modelName: "Cisco ISR 4331/K9",
    prefix: "R",
    defaultIf: "Gi0/0/0",
    ports: ["Gi0/0/0", "Gi0/0/1", "Gi0/0/2", "Se0/1/0", "Se0/1/1", "Lo0", "Mgmt0"],
    category: "Routers",
    shape: "isr_router",
    accent: "#38bdf8",
  },
  {
    role: "asr_router",
    label: "ASR 1001-X Router",
    modelName: "Cisco ASR 1001-X",
    prefix: "ASR",
    defaultIf: "Te0/0/0",
    ports: ["Te0/0/0", "Te0/0/1", "Gi0/0/0", "Gi0/0/1", "Gi0/0/2", "Lo0", "Mgmt0"],
    category: "Routers",
    shape: "asr_router",
    accent: "#0284c7",
  },
  {
    role: "edge_router",
    label: "ISR 4451 Edge",
    modelName: "Cisco ISR 4451-X",
    prefix: "EDGE",
    defaultIf: "Gi0/0/0",
    ports: ["Gi0/0/0", "Gi0/0/1", "Gi0/0/2", "Gi0/0/3", "Lo0"],
    category: "Routers",
    shape: "isr_router",
    accent: "#0ea5e9",
  },
  {
    role: "bgp_router",
    label: "ASR 9000 BGP Core",
    modelName: "Cisco ASR 9006",
    prefix: "BGP",
    defaultIf: "Te0/0/0/0",
    ports: ["Te0/0/0/0", "Te0/0/0/1", "Te0/0/0/2", "Lo0", "MgmtEth0"],
    category: "Routers",
    shape: "asr_router",
    accent: "#0369a1",
  },

  // Switches (Access, Distribution, Core)
  {
    role: "switch",
    label: "Catalyst 2960 Access",
    modelName: "Catalyst WS-C2960X-24TS",
    prefix: "ACC",
    defaultIf: "Gi0/1",
    ports: ["Fa0/1", "Fa0/2", "Gi0/1", "Gi0/2", "Gi0/3", "Gi0/4", "Po1", "Vlan1", "Vlan10"],
    category: "Switches",
    shape: "access_switch",
    accent: "#818cf8",
  },
  {
    role: "l3_switch",
    label: "Catalyst 3850 Dist",
    modelName: "Catalyst WS-C3850-24P",
    prefix: "DIST",
    defaultIf: "Gi1/0/1",
    ports: ["Gi1/0/1", "Gi1/0/2", "Gi1/0/3", "Gi1/0/4", "Te1/1/1", "Po1", "Vlan10", "Vlan20"],
    category: "Switches",
    shape: "dist_switch",
    accent: "#6366f1",
  },
  {
    role: "catalyst_9300",
    label: "Catalyst 9500 Core",
    modelName: "Catalyst C9500-48Y4C",
    prefix: "CORE",
    defaultIf: "Te1/0/1",
    ports: ["Te1/0/1", "Te1/0/2", "Te1/0/3", "Te1/0/4", "Po1", "Po2", "Lo0", "Vlan10"],
    category: "Switches",
    shape: "core_switch",
    accent: "#4f46e5",
  },
  {
    role: "spine_switch",
    label: "Nexus 9336C Spine",
    modelName: "Cisco Nexus N9K-C9336C",
    prefix: "SPINE",
    defaultIf: "Eth1/1",
    ports: ["Eth1/1", "Eth1/2", "Eth1/3", "Eth1/4", "Lo0", "Mgmt0"],
    category: "Data Center",
    shape: "core_switch",
    accent: "#8b5cf6",
  },
  {
    role: "leaf_switch",
    label: "Nexus 93180YC Leaf",
    modelName: "Cisco Nexus N9K-C93180YC",
    prefix: "LEAF",
    defaultIf: "Eth1/1",
    ports: ["Eth1/1", "Eth1/2", "Eth1/3", "Eth1/4", "Po10", "Vlan100"],
    category: "Data Center",
    shape: "dist_switch",
    accent: "#7c3aed",
  },

  // Firewalls (Cisco ASA & Firepower NGFW)
  {
    role: "asa",
    label: "Cisco ASA 5516-X",
    modelName: "Cisco ASA5516-FPWR-K9",
    prefix: "ASA",
    defaultIf: "Gi1/1",
    ports: ["Gi1/1", "Gi1/2", "Gi1/3", "Gi1/4", "Mgmt1/1"],
    category: "Firewalls",
    shape: "asa_firewall",
    accent: "#f97316",
  },
  {
    role: "ngfw",
    label: "Cisco Firepower 2130",
    modelName: "Cisco FPR-2130-NGFW",
    prefix: "FTD",
    defaultIf: "Eth1/1",
    ports: ["Eth1/1", "Eth1/2", "Eth1/3", "Eth1/4", "Mgmt1/1"],
    category: "Firewalls",
    shape: "firepower_ngfw",
    accent: "#ea580c",
  },

  // Wireless (WLC & Access Points)
  {
    role: "wlc",
    label: "Cisco 9800 WLC",
    modelName: "Catalyst C9800-40-K9",
    prefix: "WLC",
    defaultIf: "Te0/0/0",
    ports: ["Te0/0/0", "Te0/0/1", "Gi0/0/2", "Mgmt0"],
    category: "Wireless",
    shape: "wlc",
    accent: "#2dd4bf",
  },
  {
    role: "lightweight_ap",
    label: "Catalyst 9120 AP",
    modelName: "Cisco C9120AXI-B",
    prefix: "AP",
    defaultIf: "Gi0",
    ports: ["Gi0", "Dot11Radio0", "Dot11Radio1"],
    category: "Wireless",
    shape: "access_point",
    accent: "#14b8a6",
  },

  // End Devices (Servers, PCs, Laptops, IP Phones)
  {
    role: "server",
    label: "UCS Enterprise Server",
    modelName: "Cisco UCS C220 M6",
    prefix: "SRV",
    defaultIf: "eth0",
    ports: ["eth0", "eth1", "ilo0"],
    category: "End Devices",
    shape: "server",
    accent: "#a78bfa",
  },
  {
    role: "pc",
    label: "Desktop Workstation",
    modelName: "Enterprise Desktop PC",
    prefix: "PC",
    defaultIf: "eth0",
    ports: ["eth0"],
    category: "End Devices",
    shape: "pc",
    accent: "#34d399",
  },
  {
    role: "laptop",
    label: "Engineer Laptop",
    modelName: "Mobile Workstation",
    prefix: "LAP",
    defaultIf: "eth0",
    ports: ["eth0", "wlan0"],
    category: "End Devices",
    shape: "laptop",
    accent: "#10b981",
  },
  {
    role: "ip_phone",
    label: "Cisco 8845 IP Phone",
    modelName: "Cisco CP-8845-K9",
    prefix: "PHONE",
    defaultIf: "SW-Port",
    ports: ["SW-Port", "PC-Port"],
    category: "End Devices",
    shape: "phone",
    accent: "#38bdf8",
  },

  // Cloud & ISP Nodes
  {
    role: "isp_cloud",
    label: "ISP Transit Node",
    modelName: "Tier-1 Upstream ISP",
    prefix: "ISP",
    defaultIf: "Te0/0/0",
    ports: ["Te0/0/0", "Te0/0/1", "Gi0/0/0"],
    category: "WAN & SP",
    shape: "isp_node",
    accent: "#60a5fa",
  },
  {
    role: "mpls_cloud",
    label: "WAN / MPLS Cloud",
    modelName: "Enterprise Cloud Fabric",
    prefix: "CLOUD",
    defaultIf: "Gi0/0",
    ports: ["Gi0/0", "Gi0/1", "Gi0/2", "Gi0/3"],
    category: "WAN & SP",
    shape: "cloud",
    accent: "#94a3b8",
  },

  // Security & Automation
  {
    role: "radius_server",
    label: "Cisco ISE / AAA",
    modelName: "Cisco ISE-3655-K9",
    prefix: "ISE",
    defaultIf: "eth0",
    ports: ["eth0", "eth1"],
    category: "Security",
    shape: "server",
    accent: "#f43f5e",
  },
  {
    role: "siem_node",
    label: "SOC SIEM Collector",
    modelName: "Splunk / Security Onion",
    prefix: "SIEM",
    defaultIf: "eth0",
    ports: ["eth0", "eth1"],
    category: "Security",
    shape: "server",
    accent: "#fb7185",
  },
  {
    role: "ansible_controller",
    label: "NETCONF / Ansible",
    modelName: "Automation Controller",
    prefix: "AUTO",
    defaultIf: "eth0",
    ports: ["eth0"],
    category: "Automation",
    shape: "server",
    accent: "#facc15",
  },
];

export const LINK_TYPES: {
  id: string;
  label: string;
  color: string;
  dash?: string;
  badge: string;
  speed: string;
}[] = [
  { id: "patch", label: "Copper Straight-Through", color: "#10b981", badge: "Cu", speed: "1Gbps" },
  { id: "fiber", label: "Fiber Optic (10G/40G)", color: "#f59e0b", badge: "Fiber", speed: "10Gbps" },
  { id: "serial", label: "Serial DCE / DTE", color: "#ef4444", dash: "6,3", badge: "Serial", speed: "1.544Mbps" },
  { id: "wireless", label: "802.11ax Wireless", color: "#2dd4bf", dash: "3,4", badge: "WiFi", speed: "1.2Gbps" },
  { id: "trunk", label: "802.1Q VLAN Trunk", color: "#38bdf8", badge: "Trunk", speed: "10Gbps" },
  { id: "etherchannel", label: "EtherChannel (LACP)", color: "#818cf8", badge: "Po", speed: "20Gbps" },
  { id: "management", label: "Out-of-Band Mgmt", color: "#06b6d4", dash: "2,3", badge: "Mgmt", speed: "1Gbps" },
];

export function resolveDeviceMeta(role?: string): DeviceCatalogItem {
  const key = (role || "router").toLowerCase();
  const exact = CISCO_DEVICE_CATALOG.find((d) => d.role === key);
  if (exact) return exact;
  if (key.includes("asr") || key.includes("bgp")) {
    return CISCO_DEVICE_CATALOG.find((d) => d.role === "asr_router")!;
  }
  if (key.includes("9500") || key.includes("9300") || key.includes("core") || key.includes("spine")) {
    return CISCO_DEVICE_CATALOG.find((d) => d.role === "catalyst_9300")!;
  }
  if (key.includes("l3") || key.includes("3850") || key.includes("3560") || key.includes("dist") || key.includes("leaf")) {
    return CISCO_DEVICE_CATALOG.find((d) => d.role === "l3_switch")!;
  }
  if (key.includes("switch") || key.includes("2960")) {
    return CISCO_DEVICE_CATALOG.find((d) => d.role === "switch")!;
  }
  if (key.includes("ngfw") || key.includes("ftd") || key.includes("firepower")) {
    return CISCO_DEVICE_CATALOG.find((d) => d.role === "ngfw")!;
  }
  if (key.includes("asa") || key.includes("firewall")) {
    return CISCO_DEVICE_CATALOG.find((d) => d.role === "asa")!;
  }
  if (key.includes("ap") || key.includes("lightweight")) {
    return CISCO_DEVICE_CATALOG.find((d) => d.role === "lightweight_ap")!;
  }
  if (key.includes("wlc") || key.includes("wireless")) {
    return CISCO_DEVICE_CATALOG.find((d) => d.role === "wlc")!;
  }
  if (key.includes("isp")) {
    return CISCO_DEVICE_CATALOG.find((d) => d.role === "isp_cloud")!;
  }
  if (key.includes("cloud") || key.includes("mpls")) {
    return CISCO_DEVICE_CATALOG.find((d) => d.role === "mpls_cloud")!;
  }
  if (key.includes("laptop")) {
    return CISCO_DEVICE_CATALOG.find((d) => d.role === "laptop")!;
  }
  if (key.includes("phone")) {
    return CISCO_DEVICE_CATALOG.find((d) => d.role === "ip_phone")!;
  }
  if (key.includes("server") || key.includes("ise") || key.includes("siem") || key.includes("ansible")) {
    return CISCO_DEVICE_CATALOG.find((d) => d.role === "server")!;
  }
  if (key.includes("pc") || key.includes("host")) {
    return CISCO_DEVICE_CATALOG.find((d) => d.role === "pc")!;
  }
  return CISCO_DEVICE_CATALOG[0];
}

export interface ContextMenuAction {
  action:
    | "connect"
    | "configure"
    | "console"
    | "restart"
    | "duplicate"
    | "delete"
    | "properties"
    | "generate_config"
    | "export_node";
  nodeId: string;
}

interface TopologyCanvasProps {
  nodes: TopoNode[];
  links: TopoLink[];
  groups?: TopologyGroup[];
  activeNodeId?: string;
  selectedNodeIds?: string[];
  onSelectNode?: (nodeId: string, multi?: boolean) => void;
  onDoubleClickNode?: (nodeId: string) => void;
  editable?: boolean;
  snapToGrid?: boolean;
  gridSize?: number;
  canvasSize?: { width: number; height: number };
  viewMode?: CanvasViewMode;
  activeLayer?: TopologyLayer;
  zoom?: number;
  onZoomChange?: (z: number) => void;
  connectionMode?: boolean;
  pendingSourceNodeId?: string | null;
  onConnectionNodeClick?: (nodeId: string) => void;
  onMoveNode?: (nodeId: string, x: number, y: number) => void;
  onDropCatalogRole?: (role: string, x: number, y: number) => void;
  onContextAction?: (evt: ContextMenuAction) => void;
  onToggleLinkStatus?: (linkIndex: number) => void;
  onDeleteLink?: (linkIndex: number) => void;
  showMiniMap?: boolean;
  heightClass?: string;
}

const PROTOCOL_BADGE_META: Record<ProtocolState, { label: string; bg: string; fg: string }> = {
  up: { label: "UP", bg: "#064e3b", fg: "#34d399" },
  down: { label: "DOWN", bg: "#7f1d1d", fg: "#fca5a5" },
  stp_blocked: { label: "STP BLK", bg: "#78350f", fg: "#fcd34d" },
  root_bridge: { label: "ROOT", bg: "#312e81", fg: "#a5b4fc" },
  hsrp_active: { label: "HSRP ACT", bg: "#065f46", fg: "#6ee7b7" },
  hsrp_standby: { label: "HSRP STB", bg: "#1e3a8a", fg: "#93c5fd" },
  ospf_neighbor: { label: "OSPF FULL", bg: "#14532d", fg: "#86efac" },
  bgp_neighbor: { label: "BGP ESTAB", bg: "#3b0764", fg: "#d8b4fe" },
  port_security: { label: "P-SEC!", bg: "#881337", fg: "#fda4af" },
};

export function TopologyCanvas({
  nodes,
  links,
  groups = [],
  activeNodeId,
  selectedNodeIds = [],
  onSelectNode,
  onDoubleClickNode,
  editable = false,
  snapToGrid = true,
  gridSize = 20,
  canvasSize = { width: 960, height: 540 },
  viewMode = "detailed",
  activeLayer = "logical",
  zoom = 1,
  onZoomChange,
  connectionMode = false,
  pendingSourceNodeId = null,
  onConnectionNodeClick,
  onMoveNode,
  onDropCatalogRole,
  onContextAction,
  onToggleLinkStatus,
  onDeleteLink,
  showMiniMap = true,
  heightClass = "h-[460px]",
}: TopologyCanvasProps) {
  const svgRef = useRef<SVGSVGElement | null>(null);
  const [draggingId, setDraggingId] = useState<string | null>(null);
  const [dragStartPos, setDragStartPos] = useState<{ id: string; x: number; y: number } | null>(null);
  const [pan, setPan] = useState<{ x: number; y: number }>({ x: 0, y: 0 });
  const [isPanning, setIsPanning] = useState(false);
  const panStartRef = useRef<{ x: number; y: number }>({ x: 0, y: 0 });
  const [hoveredNodeId, setHoveredNodeId] = useState<string | null>(null);
  const [hoveredLinkIdx, setHoveredLinkIdx] = useState<number | null>(null);
  const [contextMenu, setContextMenu] = useState<{ x: number; y: number; nodeId: string } | null>(null);
  const [linkMenu, setLinkMenu] = useState<{ x: number; y: number; index: number } | null>(null);

  const clientToCanvas = (clientX: number, clientY: number) => {
    if (!svgRef.current) return { x: 120, y: 120 };
    const rect = svgRef.current.getBoundingClientRect();
    const vbW = canvasSize.width / zoom;
    const vbH = canvasSize.height / zoom;
    let x = ((clientX - rect.left) / rect.width) * vbW + pan.x;
    let y = ((clientY - rect.top) / rect.height) * vbH + pan.y;
    if (snapToGrid) {
      x = Math.round(x / gridSize) * gridSize;
      y = Math.round(y / gridSize) * gridSize;
    }
    x = Math.max(36, Math.min(canvasSize.width - 36, Math.round(x)));
    y = Math.max(36, Math.min(canvasSize.height - 36, Math.round(y)));
    return { x, y };
  };

  const handlePointerMove = (e: React.PointerEvent<SVGSVGElement>) => {
    if (isPanning && svgRef.current) {
      const rect = svgRef.current.getBoundingClientRect();
      const dx = ((e.clientX - panStartRef.current.x) / rect.width) * (canvasSize.width / zoom);
      const dy = ((e.clientY - panStartRef.current.y) / rect.height) * (canvasSize.height / zoom);
      panStartRef.current = { x: e.clientX, y: e.clientY };
      setPan((prev) => ({
        x: Math.max(-200, Math.min(canvasSize.width - 120, prev.x - dx)),
        y: Math.max(-150, Math.min(canvasSize.height - 120, prev.y - dy)),
      }));
      return;
    }
    if (!editable || !draggingId || !onMoveNode) return;
    const pos = clientToCanvas(e.clientX, e.clientY);
    onMoveNode(draggingId, pos.x, pos.y);
  };

  const handleWheel = (e: React.WheelEvent<SVGSVGElement>) => {
    if (!onZoomChange) return;
    e.preventDefault();
    const delta = e.deltaY < 0 ? 0.1 : -0.1;
    const next = Math.max(0.4, Math.min(2.2, +(zoom + delta).toFixed(2)));
    onZoomChange(next);
  };

  const handleDrop = (e: React.DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    const role = e.dataTransfer.getData("application/x-cyberrange-role");
    if (!role || !onDropCatalogRole) return;
    const pos = clientToCanvas(e.clientX, e.clientY);
    onDropCatalogRole(role, pos.x, pos.y);
  };

  const nodeMap = useMemo(() => {
    const m = new Map<string, TopoNode>();
    nodes.forEach((n, idx) => {
      m.set(n.id, {
        ...n,
        x: n.x ?? 110 + ((idx * 120) % Math.max(360, canvasSize.width - 160)),
        y: n.y ?? 90 + Math.floor(idx / 6) * 105,
      });
    });
    return m;
  }, [nodes, canvasSize.width]);

  // Viewport culling for 100/250/500 node scale performance
  const visibleNodes = useMemo(() => {
    const vbW = canvasSize.width / zoom;
    const vbH = canvasSize.height / zoom;
    const minX = pan.x - 100;
    const maxX = pan.x + vbW + 100;
    const minY = pan.y - 100;
    const maxY = pan.y + vbH + 100;
    return Array.from(nodeMap.values()).filter((n) => {
      const nx = n.x ?? 0;
      const ny = n.y ?? 0;
      return nx >= minX && nx <= maxX && ny >= minY && ny <= maxY;
    });
  }, [nodeMap, pan, zoom, canvasSize]);

  const isNodeHighlightedForLayer = (n: TopoNode): boolean => {
    const r = (n.role || "").toLowerCase();
    if (activeLayer === "physical" || activeLayer === "logical") return true;
    if (activeLayer === "routing") return r.includes("router") || r.includes("l3") || r.includes("9300") || r.includes("spine") || r.includes("leaf") || r.includes("isp");
    if (activeLayer === "vlan") return r.includes("switch") || r.includes("l3") || r.includes("9300") || r.includes("pc") || r.includes("laptop");
    if (activeLayer === "wireless") return r.includes("wlc") || r.includes("ap") || r.includes("wireless") || r.includes("laptop") || r.includes("switch");
    if (activeLayer === "security") return r.includes("asa") || r.includes("ngfw") || r.includes("firewall") || r.includes("radius") || r.includes("siem") || r.includes("router");
    if (activeLayer === "ha") return r.includes("router") || r.includes("l3") || r.includes("9300") || r.includes("isp") || r.includes("wlc") || r.includes("firewall");
    if (activeLayer === "enterprise" || activeLayer === "dr") return true;
    if (activeLayer === "wan") return r.includes("router") || r.includes("isp") || r.includes("sdwan") || r.includes("pe") || r.includes("ce");
    if (activeLayer === "datacenter") return r.includes("spine") || r.includes("leaf") || r.includes("nexus") || r.includes("server") || r.includes("storage") || r.includes("9300");
    if (activeLayer === "cloud") return r.includes("cloud") || r.includes("isp") || r.includes("firewall") || r.includes("ngfw") || r.includes("router");
    if (activeLayer === "soc" || activeLayer === "threat" || activeLayer === "attack_path" || activeLayer === "defensive" || activeLayer === "incident_timeline" || activeLayer === "operations" || activeLayer === "collaboration" || activeLayer === "change" || activeLayer === "audit" || activeLayer === "incident" || activeLayer === "certification" || activeLayer === "integrity" || activeLayer === "digital_twin" || activeLayer === "migration" || activeLayer === "risk" || activeLayer === "capacity" || activeLayer === "timeline" || activeLayer === "global_ecosystem" || activeLayer === "multicloud" || activeLayer === "privacy_trust" || activeLayer === "resilience_dr" || activeLayer === "hyper_scale" || activeLayer === "grc_governance" || activeLayer === "grc_risk" || activeLayer === "grc_compliance" || activeLayer === "grc_audit" || activeLayer === "grc_policy" || activeLayer === "goc_overview" || activeLayer === "goc_service_map" || activeLayer === "ai_intelligence") return true;
    return true;
  };

  const renderShape = (
    shape: DeviceCatalogItem["shape"],
    cx: number,
    cy: number,
    stroke: string,
    fill: string,
    sw: number
  ) => {
    switch (shape) {
      case "isr_router":
        return (
          <g>
            <circle cx={cx} cy={cy} r="23" fill={fill} stroke={stroke} strokeWidth={sw} />
            <path
              d={`M ${cx - 11} ${cy - 6} L ${cx - 4} ${cy - 2} M ${cx + 11} ${cy - 6} L ${cx + 4} ${cy - 2} M ${cx - 4} ${cy + 2} L ${cx - 11} ${cy + 6} M ${cx + 4} ${cy + 2} L ${cx + 11} ${cy + 6}`}
              stroke={stroke}
              strokeWidth="1.5"
              opacity="0.7"
            />
          </g>
        );
      case "asr_router":
        return (
          <g>
            <polygon
              points={`${cx},${cy - 25} ${cx + 24},${cy - 8} ${cx + 16},${cy + 22} ${cx - 16},${cy + 22} ${cx - 24},${cy - 8}`}
              fill={fill}
              stroke={stroke}
              strokeWidth={sw}
            />
            <circle cx={cx} cy={cy} r="10" fill="none" stroke={stroke} strokeWidth="1.2" opacity="0.6" />
          </g>
        );
      case "core_switch":
        return (
          <g>
            <rect x={cx - 24} y={cy - 20} width="48" height="40" rx="6" fill={fill} stroke={stroke} strokeWidth={sw} />
            <circle cx={cx} cy={cy} r="12" fill="none" stroke={stroke} strokeWidth="1.4" opacity="0.75" />
            <path d={`M ${cx - 16} ${cy} H ${cx + 16} M ${cx} ${cy - 15} V ${cy + 15}`} stroke={stroke} strokeWidth="1.1" opacity="0.6" />
          </g>
        );
      case "dist_switch":
        return (
          <g>
            <rect x={cx - 23} y={cy - 18} width="46" height="36" rx="5" fill={fill} stroke={stroke} strokeWidth={sw} />
            <path d={`M ${cx - 13} ${cy - 8} L ${cx + 13} ${cy + 8} M ${cx + 13} ${cy - 8} L ${cx - 13} ${cy + 8}`} stroke={stroke} strokeWidth="1.3" opacity="0.65" />
          </g>
        );
      case "access_switch":
        return (
          <g>
            <rect x={cx - 25} y={cy - 15} width="50" height="30" rx="4" fill={fill} stroke={stroke} strokeWidth={sw} />
            <path d={`M ${cx - 15} ${cy - 6} H ${cx + 15} M ${cx - 15} ${cy + 6} H ${cx + 15}`} stroke={stroke} strokeWidth="1.3" opacity="0.6" />
          </g>
        );
      case "asa_firewall":
      case "firepower_ngfw":
        return (
          <g>
            <rect x={cx - 24} y={cy - 18} width="48" height="36" rx="4" fill={fill} stroke={stroke} strokeWidth={sw} />
            <path
              d={`M ${cx - 24} ${cy - 6} H ${cx + 24} M ${cx - 24} ${cy + 6} H ${cx + 24} M ${cx} ${cy - 18} V ${cy - 6} M ${cx - 11} ${cy - 6} V ${cy + 6} M ${cx + 11} ${cy - 6} V ${cy + 6}`}
              stroke={stroke}
              strokeWidth="1.1"
              opacity="0.55"
            />
          </g>
        );
      case "wlc":
      case "access_point":
        return (
          <g>
            <rect x={cx - 22} y={cy - 14} width="44" height="28" rx="8" fill={fill} stroke={stroke} strokeWidth={sw} />
            <path d={`M ${cx - 12} ${cy - 19} Q ${cx} ${cy - 27} ${cx + 12} ${cy - 19}`} fill="none" stroke={stroke} strokeWidth="1.6" />
            <path d={`M ${cx - 7} ${cy - 16} Q ${cx} ${cy - 21} ${cx + 7} ${cy - 16}`} fill="none" stroke={stroke} strokeWidth="1.3" />
          </g>
        );
      case "server":
        return (
          <g>
            <rect x={cx - 18} y={cy - 23} width="36" height="46" rx="4" fill={fill} stroke={stroke} strokeWidth={sw} />
            <line x1={cx - 12} y1={cy - 13} x2={cx + 12} y2={cy - 13} stroke={stroke} strokeWidth="1.5" opacity="0.7" />
            <line x1={cx - 12} y1={cy + 13} x2={cx + 12} y2={cy + 13} stroke={stroke} strokeWidth="1.5" opacity="0.7" />
          </g>
        );
      case "isp_node":
      case "cloud":
        return (
          <g>
            <ellipse
              cx={cx}
              cy={cy}
              rx="30"
              ry="19"
              fill={fill}
              stroke={stroke}
              strokeWidth={sw}
              strokeDasharray={shape === "cloud" ? "4,2" : undefined}
            />
          </g>
        );
      case "laptop":
        return (
          <g>
            <rect x={cx - 20} y={cy - 16} width="40" height="24" rx="3" fill={fill} stroke={stroke} strokeWidth={sw} />
            <polygon points={`${cx - 25},${cy + 9} ${cx + 25},${cy + 9} ${cx + 29},${cy + 15} ${cx - 29},${cy + 15}`} fill={fill} stroke={stroke} strokeWidth="1.4" />
          </g>
        );
      case "phone":
        return (
          <g>
            <rect x={cx - 18} y={cy - 16} width="36" height="32" rx="7" fill={fill} stroke={stroke} strokeWidth={sw} />
          </g>
        );
      case "pc":
      default:
        return (
          <g>
            <rect x={cx - 22} y={cy - 18} width="44" height="28" rx="4" fill={fill} stroke={stroke} strokeWidth={sw} />
            <path d={`M ${cx - 13} ${cy + 15} H ${cx + 13}`} stroke={stroke} strokeWidth="2.6" strokeLinecap="round" />
          </g>
        );
    }
  };

  const getPortListForNode = (n: TopoNode): InterfaceTelemetry[] => {
    const meta = resolveDeviceMeta(n.role);
    const configured = n.interfaces || {};
    const names = Array.from(new Set([...Object.keys(configured), ...meta.ports]));
    return names.map((ifName, i) => {
      const cfg = configured[ifName] || {};
      const connectedLink = links.find(
        (l) =>
          (l.source_node === n.id && l.source_if === ifName) ||
          (l.target_node === n.id && l.target_if === ifName)
      );
      const isUp = Boolean(cfg.ip_address || connectedLink || ifName.startsWith("Lo"));
      return {
        name: ifName,
        status: connectedLink?.status === "down" ? "down/down" : isUp ? "up/up" : "admin-down",
        speed: ifName.startsWith("Te") ? "10Gbps" : ifName.startsWith("Se") ? "1.544Mbps" : "1Gbps",
        duplex: "Full",
        ip: cfg.cidr || cfg.ip_address,
        vlan: connectedLink?.vlan || (ifName.startsWith("Vlan") ? ifName.replace("Vlan", "") : undefined),
        protocolBadge: connectedLink?.status === "stp_blocked" ? "STP BLK" : undefined,
      };
    });
  };

  const hoveredNode = hoveredNodeId ? nodeMap.get(hoveredNodeId) : null;

  const isRackMountRole = (role?: string) => {
    const r = (role || "").toLowerCase();
    return !(r.includes("pc") || r.includes("laptop") || r.includes("phone") || r.includes("ap") || r.includes("wireless_ap"));
  };

  if (activeLayer === "physical") {
    const rackNodes = visibleNodes.filter((n) => isRackMountRole(n.role));
    const tableNodes = visibleNodes.filter((n) => !isRackMountRole(n.role));

    // Compute slot coordinates for patch-cord routing
    const portAnchors = new Map<string, { x: number; y: number; side: "rack" | "table" }>();
    rackNodes.forEach((n, idx) => {
      portAnchors.set(n.id, { x: 256, y: 122 + idx * 44, side: "rack" });
    });
    tableNodes.forEach((n, idx) => {
      const col = idx % 3;
      const row = Math.floor(idx / 3);
      portAnchors.set(n.id, { x: 430 + col * 155, y: 318 - row * 95, side: "table" });
    });

    return (
      <div
        onDragOver={(e) => e.preventDefault()}
        onDrop={handleDrop}
        onClick={() => setContextMenu(null)}
        className={`relative w-full ${heightClass} bg-[#060911] rounded-xl border border-slate-800 overflow-hidden select-none`}
      >
        <svg viewBox="0 0 960 500" className="w-full h-full">
          <defs>
            <linearGradient id="rack-rail" x1="0" y1="0" x2="1" y2="0">
              <stop offset="0%" stopColor="#1e3a8a" />
              <stop offset="50%" stopColor="#2563eb" />
              <stop offset="100%" stopColor="#1d4ed8" />
            </linearGradient>
            <linearGradient id="chassis-metal" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="#334155" />
              <stop offset="100%" stopColor="#0f172a" />
            </linearGradient>
          </defs>

          {/* Wiring Closet Floor & Wall Grid */}
          <rect x="0" y="0" width="960" height="410" fill="#070b14" />
          <rect x="0" y="410" width="960" height="90" fill="#0b1120" />
          <line x1="0" y1="410" x2="960" y2="410" stroke="#1e293b" strokeWidth="2" />

          {/* Header Conduit & Breadcrumb */}
          <text x="24" y="26" fill="#34d399" fontSize="11" fontWeight="bold" fontFamily="monospace">
            MAIN WIRING CLOSET • 19&quot; EIA-310 EQUIPMENT RACK &amp; WORKBENCH
          </text>
          <text x="936" y="26" fill="#64748b" fontSize="10" textAnchor="end" fontFamily="monospace">
            Click Chassis to Inspect • Double-Click for CLI Console
          </text>

          {/* 19-Inch Equipment Rack Frame */}
          <rect x="44" y="42" width="248" height="378" rx="4" fill="#030712" stroke="#1e293b" strokeWidth="2" />
          <rect x="44" y="42" width="248" height="20" rx="3" fill="url(#rack-rail)" />
          <text x="168" y="55" fill="#eff6ff" fontSize="10" fontWeight="bold" textAnchor="middle" fontFamily="monospace">
            RACK-01 (42U)
          </text>
          {/* Left & Right Mounting Rails with Rack Hole Perforations */}
          <rect x="46" y="62" width="14" height="356" fill="url(#rack-rail)" />
          <rect x="276" y="62" width="14" height="356" fill="url(#rack-rail)" />
          {Array.from({ length: 24 }).map((_, u) => (
            <g key={u}>
              <circle cx="53" cy={72 + u * 14} r="1.5" fill="#020617" />
              <circle cx="283" cy={72 + u * 14} r="1.5" fill="#020617" />
            </g>
          ))}

          {/* Top 1U Power Distribution Unit (PDU) */}
          <g transform="translate(60, 68)">
            <rect width="216" height="24" rx="2" fill="#1e293b" stroke="#475569" strokeWidth="1" />
            <text x="8" y="15" fill="#cbd5e1" fontSize="8.5" fontWeight="bold" fontFamily="monospace">
              PDU-01 (240V AC)
            </text>
            {[0, 1, 2, 3, 4, 5].map((o) => (
              <rect key={o} x={125 + o * 13} y="6" width="9" height="12" rx="1" fill="#020617" stroke="#64748b" strokeWidth="0.8" />
            ))}
            <circle cx="208" cy="12" r="3" fill="#10b981" />
          </g>

          {/* Rack-Mounted Routers, Switches, WLCs, Firewalls & Servers */}
          {rackNodes.map((n, idx) => {
            const y = 102 + idx * 44;
            const isSelected = activeNodeId === n.id || selectedNodeIds.includes(n.id);
            const meta = resolveDeviceMeta(n.role);
            const isSwitch = (n.role || "").includes("switch");
            const portCount = isSwitch ? 12 : 6;

            return (
              <g
                key={n.id}
                transform={`translate(60, ${y})`}
                onMouseEnter={() => setHoveredNodeId(n.id)}
                onMouseLeave={() => setHoveredNodeId(null)}
                onClick={(e) => {
                  e.stopPropagation();
                  onSelectNode?.(n.id, e.ctrlKey || e.metaKey);
                }}
                onContextMenu={(e) => {
                  e.preventDefault();
                  e.stopPropagation();
                  onSelectNode?.(n.id, false);
                  setContextMenu({ x: e.clientX, y: e.clientY, nodeId: n.id });
                }}
                className="cursor-pointer"
              >
                <rect
                  width="216"
                  height="36"
                  rx="2.5"
                  fill="url(#chassis-metal)"
                  stroke={isSelected ? "#34d399" : meta.accent}
                  strokeWidth={isSelected ? "2" : "1.1"}
                />
                {/* Rack Ears & Screws */}
                <circle cx="5" cy="8" r="1.6" fill="#94a3b8" />
                <circle cx="5" cy="28" r="1.6" fill="#94a3b8" />
                <circle cx="211" cy="8" r="1.6" fill="#94a3b8" />
                <circle cx="211" cy="28" r="1.6" fill="#94a3b8" />

                {/* Chassis Label */}
                <text x="12" y="14" fill="#f8fafc" fontSize="8.5" fontWeight="bold" fontFamily="monospace">
                  {n.id} • {(n.hostname || n.id).slice(0, 14)}
                </text>
                <text x="12" y="26" fill="#94a3b8" fontSize="7.2" fontFamily="monospace">
                  {meta.modelName.replace("Cisco ", "")}
                </text>

                {/* RJ45 / SFP Port Bank */}
                {Array.from({ length: portCount }).map((_, pIdx) => {
                  const px = 114 + pIdx * (isSwitch ? 7.5 : 14);
                  const activePort = pIdx < Math.max(1, links.filter((l) => l.source_node === n.id || l.target_node === n.id).length);
                  return (
                    <g key={pIdx} transform={`translate(${px}, 10)`}>
                      <rect
                        width={isSwitch ? "6" : "10"}
                        height="14"
                        rx="1"
                        fill="#020617"
                        stroke="#64748b"
                        strokeWidth="0.7"
                      />
                      <circle
                        cx={isSwitch ? "3" : "5"}
                        cy="3"
                        r="1.3"
                        fill={activePort ? "#10b981" : "#334155"}
                      />
                    </g>
                  );
                })}
              </g>
            );
          })}

          {/* Adjacent Engineering Workbench Table */}
          <g transform="translate(365, 360)">
            <rect x="0" y="0" width="540" height="14" rx="3" fill="#1d4ed8" stroke="#3b82f6" strokeWidth="1" />
            <rect x="18" y="14" width="14" height="58" fill="#1e3a8a" />
            <rect x="508" y="14" width="14" height="58" fill="#1e3a8a" />
            <text x="270" y="10" fill="#dbeafe" fontSize="8.5" fontWeight="bold" textAnchor="middle" fontFamily="monospace">
              ENDPOINT WORKBENCH TABLE
            </text>
          </g>

          {/* Table-Mounted Endpoints (PCs, Laptops, APs) */}
          {tableNodes.map((n, idx) => {
            const col = idx % 3;
            const row = Math.floor(idx / 3);
            const tx = 395 + col * 155;
            const ty = 285 - row * 95;
            const isSelected = activeNodeId === n.id || selectedNodeIds.includes(n.id);
            const isLaptop = (n.role || "").includes("laptop");

            return (
              <g
                key={n.id}
                transform={`translate(${tx}, ${ty})`}
                onMouseEnter={() => setHoveredNodeId(n.id)}
                onMouseLeave={() => setHoveredNodeId(null)}
                onClick={(e) => {
                  e.stopPropagation();
                  onSelectNode?.(n.id, e.ctrlKey || e.metaKey);
                }}
                className="cursor-pointer"
              >
                {isLaptop ? (
                  <>
                    <rect x="14" y="16" width="64" height="42" rx="3" fill="#1e293b" stroke={isSelected ? "#34d399" : "#38bdf8"} strokeWidth="1.5" />
                    <rect x="19" y="21" width="54" height="30" fill="#090d16" />
                    <rect x="4" y="58" width="84" height="8" rx="2" fill="#475569" />
                    <circle cx="76" cy="62" r="2" fill="#10b981" />
                  </>
                ) : (
                  <>
                    <rect x="18" y="0" width="56" height="68" rx="3" fill="#1e293b" stroke={isSelected ? "#34d399" : "#38bdf8"} strokeWidth="1.5" />
                    <rect x="24" y="8" width="44" height="10" rx="1" fill="#0f172a" />
                    <rect x="24" y="24" width="44" height="10" rx="1" fill="#0f172a" />
                    <circle cx="32" cy="56" r="3" fill="#10b981" />
                    <rect x="52" y="52" width="12" height="9" rx="1" fill="#020617" stroke="#64748b" strokeWidth="0.8" />
                  </>
                )}
                <rect x="0" y="74" width="94" height="15" rx="3" fill="#020617" fillOpacity="0.9" />
                <text x="47" y="84" fill="#e2e8f0" fontSize="8.5" fontWeight="bold" textAnchor="middle" fontFamily="monospace">
                  {n.hostname || n.id}
                </text>
              </g>
            );
          })}

          {/* Curved Physical Patch Cables Between Rack & Workbench */}
          {links.map((lk, idx) => {
            const a = portAnchors.get(lk.source_node);
            const b = portAnchors.get(lk.target_node);
            if (!a || !b) return null;
            const lMeta = LINK_TYPES.find((lt) => lt.id === (lk.link_type || "patch")) || LINK_TYPES[0];
            const sagY = Math.max(a.y, b.y) + 48 + (idx % 4) * 10;
            const midX = (a.x + b.x) / 2 + 25;
            const d = `M ${a.x} ${a.y} Q ${midX} ${sagY} ${b.x} ${b.y}`;
            return (
              <g key={lk.id || idx}>
                <path d={d} fill="none" stroke={lMeta.color} strokeWidth="2.2" strokeOpacity="0.85" />
                <circle cx={a.x} cy={a.y} r="3" fill="#10b981" />
                <circle cx={b.x} cy={b.y} r="3" fill="#10b981" />
              </g>
            );
          })}
        </svg>

        {/* Interface Visibility Hover Card (Physical Mode) */}
        {hoveredNode && !contextMenu && (
          <div className="pointer-events-none absolute top-3 right-3 z-20 w-72 rounded-lg bg-slate-950/95 border border-slate-700 p-3 shadow-xl text-[11px] font-mono">
            <div className="flex items-center justify-between border-b border-slate-800 pb-1.5 mb-1.5">
              <span className="font-bold text-emerald-400">{hoveredNode.hostname || hoveredNode.id}</span>
              <span className="text-slate-400">{resolveDeviceMeta(hoveredNode.role).modelName}</span>
            </div>
            <div className="space-y-1 max-h-40 overflow-hidden">
              {getPortListForNode(hoveredNode).slice(0, 6).map((port) => (
                <div key={port.name} className="flex items-center justify-between text-[10px]">
                  <span className="text-cyan-300">{port.name}</span>
                  <span className={port.status === "up/up" ? "text-emerald-400" : "text-slate-500"}>
                    {port.status}
                  </span>
                  <span className="text-slate-400">{port.speed}/{port.duplex}</span>
                  <span className="text-slate-300 truncate max-w-[85px]">{port.ip || (port.vlan ? `VLAN ${port.vlan}` : "unassigned")}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Right-Click Device Context Menu */}
        {contextMenu && onContextAction && (
          <div
            style={{ position: "fixed", left: contextMenu.x, top: contextMenu.y }}
            className="z-50 w-48 rounded-lg bg-slate-900 border border-slate-700 shadow-2xl py-1 text-xs font-mono text-slate-200"
          >
            <div className="px-3 py-1 text-[10px] text-emerald-400 border-b border-slate-800">
              Rack Unit: {contextMenu.nodeId}
            </div>
            {(
              [
                ["connect", "Connect Link..."],
                ["console", "Open Console (CLI)"],
                ["configure", "Configure Interfaces"],
                ["restart", "Power Cycle Unit"],
                ["properties", "Hardware Specs"],
              ] as const
            ).map(([action, label]) => (
              <button
                key={action}
                type="button"
                onClick={() => {
                  onContextAction({ action, nodeId: contextMenu.nodeId });
                  setContextMenu(null);
                }}
                className="w-full text-left px-3 py-1.5 hover:bg-slate-800"
              >
                {label}
              </button>
            ))}
          </div>
        )}
      </div>
    );
  }

  return (
    <div
      onDragOver={(e) => e.preventDefault()}
      onDrop={handleDrop}
      onClick={() => setContextMenu(null)}
      className={`relative w-full ${heightClass} bg-slate-950 rounded-xl border border-slate-800 overflow-hidden select-none`}
    >
      <svg
        ref={svgRef}
        viewBox={`${pan.x} ${pan.y} ${canvasSize.width / zoom} ${canvasSize.height / zoom}`}
        onPointerDown={(e) => {
          if (e.button === 1 || e.shiftKey) {
            setIsPanning(true);
            panStartRef.current = { x: e.clientX, y: e.clientY };
          }
        }}
        onPointerMove={handlePointerMove}
        onPointerUp={() => {
          setDraggingId(null);
          setIsPanning(false);
        }}
        onPointerLeave={() => {
          setDraggingId(null);
          setIsPanning(false);
        }}
        onWheel={handleWheel}
        className="w-full h-full"
      >
        <defs>
          <radialGradient id="rf-heatmap-strong" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#10b981" stopOpacity="0.34" />
            <stop offset="45%" stopColor="#14b8a6" stopOpacity="0.18" />
            <stop offset="78%" stopColor="#f59e0b" stopOpacity="0.09" />
            <stop offset="100%" stopColor="#0f172a" stopOpacity="0" />
          </radialGradient>
          <radialGradient id="rf-heatmap-roam" cx="50%" cy="50%" r="50%">
            <stop offset="0%" stopColor="#38bdf8" stopOpacity="0.24" />
            <stop offset="70%" stopColor="#6366f1" stopOpacity="0.08" />
            <stop offset="100%" stopColor="#0f172a" stopOpacity="0" />
          </radialGradient>
          <pattern id="netlab-grid-b15" width={gridSize} height={gridSize} patternUnits="userSpaceOnUse">
            <path d={`M ${gridSize} 0 L 0 0 0 ${gridSize}`} fill="none" stroke="#0f172a" strokeWidth="1" />
          </pattern>
        </defs>
        <rect x={-400} y={-400} width={canvasSize.width + 800} height={canvasSize.height + 800} fill="url(#netlab-grid-b15)" />

        {/* Device Group Zones */}
        {groups.map((grp) => {
          const members = grp.nodeIds.map((id) => nodeMap.get(id)).filter(Boolean) as TopoNode[];
          if (members.length === 0) return null;
          const xs = members.map((m) => m.x ?? 100);
          const ys = members.map((m) => m.y ?? 100);
          const minX = Math.min(...xs) - 46;
          const minY = Math.min(...ys) - 42;
          const w = Math.max(...xs) - Math.min(...xs) + 92;
          const h = Math.max(...ys) - Math.min(...ys) + 96;
          return (
            <g key={grp.id}>
              <rect
                x={minX}
                y={minY}
                width={w}
                height={h}
                rx="12"
                fill={grp.color}
                fillOpacity="0.08"
                stroke={grp.color}
                strokeWidth="1.5"
                strokeDasharray="6,4"
              />
              <text x={minX + 10} y={minY + 15} fill={grp.color} fontSize="10" fontWeight="bold" fontFamily="monospace">
                [{grp.label}]
              </text>
            </g>
          );
        })}

                {/* CLI-R8 Wireless View SVG Layer */}
        {activeLayer === "wireless" && (() => {
          const apNodes = visibleNodes.filter((n) => (n.role || "").toLowerCase().includes("ap") || (n.role || "").toLowerCase().includes("wireless"));
          const wlcNodes = visibleNodes.filter((n) => (n.role || "").toLowerCase().includes("wlc"));
          const clientNodes = visibleNodes.filter((n) => {
            const r = (n.role || "").toLowerCase();
            return r.includes("laptop") || r.includes("pc") || r.includes("phone") || r.includes("iot");
          });
          return (
            <g className="pointer-events-none">
              {/* RF Heatmaps, Coverage Cells & SSID Broadcast Zones */}
              {apNodes.map((ap, idx) => {
                const ax = ap.x ?? 240 + idx * 220;
                const ay = ap.y ?? 200;
                const isDegraded = ap.status === "error";
                return (
                  <g key={`rf-cell-${ap.id}`}>
                    <circle cx={ax} cy={ay} r="165" fill="url(#rf-heatmap-strong)" />
                    <circle
                      cx={ax}
                      cy={ay}
                      r="145"
                      fill="none"
                      stroke={isDegraded ? "#ef4444" : "#2dd4bf"}
                      strokeWidth="1.2"
                      strokeDasharray="5,4"
                      strokeOpacity="0.65"
                    />
                    <circle
                      cx={ax}
                      cy={ay}
                      r="96"
                      fill="none"
                      stroke="#38bdf8"
                      strokeWidth="1"
                      strokeDasharray="2,3"
                      strokeOpacity="0.55"
                    />
                    <rect x={ax - 62} y={ay - 54} width="124" height="16" rx="4" fill="#020617" fillOpacity="0.88" stroke="#14b8a6" strokeOpacity="0.45" />
                    <text x={ax} y={ay - 43} fill="#5eead4" fontSize="8.5" fontWeight="bold" textAnchor="middle" fontFamily="monospace">
                      {isDegraded ? "AP HEALTH: DEGRADED" : "SSID: Corp/Guest • -54dBm"}
                    </text>
                  </g>
                );
              })}

              {/* 802.11r / L3 Roaming Overlap Zones Between Adjacent APs */}
              {apNodes.slice(0, -1).map((apA, i) => {
                const apB = apNodes[i + 1];
                const mx = ((apA.x ?? 240) + (apB.x ?? 460)) / 2;
                const my = ((apA.y ?? 200) + (apB.y ?? 200)) / 2;
                return (
                  <g key={`roam-zone-${apA.id}-${apB.id}`}>
                    <circle cx={mx} cy={my} r="62" fill="url(#rf-heatmap-roam)" stroke="#818cf8" strokeWidth="1" strokeDasharray="3,3" />
                    <text x={mx} y={my + 3} fill="#a5b4fc" fontSize="8" fontWeight="bold" textAnchor="middle" fontFamily="monospace">
                      802.11r ROAM ZONE
                    </text>
                  </g>
                );
              })}

              {/* CAPWAP Controller-to-AP Control Tunnels */}
              {wlcNodes.flatMap((wlc) =>
                apNodes.map((ap) => (
                  <g key={`capwap-${wlc.id}-${ap.id}`}>
                    <line
                      x1={wlc.x ?? 180}
                      y1={wlc.y ?? 120}
                      x2={ap.x ?? 320}
                      y2={ap.y ?? 220}
                      stroke="#a855f7"
                      strokeWidth="1.6"
                      strokeDasharray="6,4"
                      strokeOpacity="0.8"
                    />
                    <text
                      x={((wlc.x ?? 180) + (ap.x ?? 320)) / 2}
                      y={((wlc.y ?? 120) + (ap.y ?? 220)) / 2 - 5}
                      fill="#d8b4fe"
                      fontSize="8"
                      fontFamily="monospace"
                      textAnchor="middle"
                    >
                      CAPWAP DTLS
                    </text>
                  </g>
                ))
              )}

              {/* Wireless Client Association & RSSI/SNR Vectors */}
              {clientNodes.map((cl) => {
                if (apNodes.length === 0) return null;
                const cx = cl.x ?? 300;
                const cy = cl.y ?? 320;
                const nearest = apNodes.reduce((best, cur) => {
                  const dCur = Math.hypot((cur.x ?? 0) - cx, (cur.y ?? 0) - cy);
                  const dBest = Math.hypot((best.x ?? 0) - cx, (best.y ?? 0) - cy);
                  return dCur < dBest ? cur : best;
                }, apNodes[0]);
                return (
                  <g key={`sta-${cl.id}`}>
                    <line
                      x1={cx}
                      y1={cy}
                      x2={nearest.x ?? 280}
                      y2={nearest.y ?? 200}
                      stroke="#2dd4bf"
                      strokeWidth="1.3"
                      strokeDasharray="2,3"
                    />
                    <text x={cx} y={cy + 34} fill="#99f6e4" fontSize="8" textAnchor="middle" fontFamily="monospace">
                      STA • RSSI -53dBm / SNR 30dB
                    </text>
                  </g>
                );
              })}
            </g>
          );
        })()}

                {/* CLI-R9 High Availability & Resiliency View */}
        {activeLayer === "ha" && (() => {
          const gwNodes = visibleNodes.filter((n) => {
            const r = (n.role || "").toLowerCase();
            return r.includes("router") || r.includes("l3") || r.includes("9300") || r.includes("isp");
          });
          return (
            <g className="pointer-events-none">
              {gwNodes.map((gw, idx) => {
                const gx = gw.x ?? 260 + idx * 220;
                const gy = gw.y ?? 180;
                const isPrimary = idx % 2 === 0;
                const roleTag = isPrimary
                  ? "HSRP ACTIVE • VRRP MASTER • GLBP AVG"
                  : "HSRP STANDBY • VRRP BACKUP • GLBP AVF";
                return (
                  <g key={`ha-node-${gw.id}`}>
                    <circle
                      cx={gx}
                      cy={gy}
                      r="54"
                      fill={isPrimary ? "#10b981" : "#38bdf8"}
                      fillOpacity="0.10"
                      stroke={isPrimary ? "#10b981" : "#38bdf8"}
                      strokeWidth="1.4"
                      strokeDasharray={isPrimary ? undefined : "4,3"}
                    />
                    <rect x={gx - 92} y={gy - 56} width="184" height="16" rx="4" fill="#020617" fillOpacity="0.92" stroke={isPrimary ? "#10b981" : "#38bdf8"} strokeOpacity="0.6" />
                    <text x={gx} y={gy - 45} fill={isPrimary ? "#34d399" : "#7dd3fc"} fontSize="7.5" fontWeight="bold" textAnchor="middle" fontFamily="monospace">
                      {roleTag}
                    </text>
                    <text x={gx} y={gy + 62} fill="#fbbf24" fontSize="7.5" textAnchor="middle" fontFamily="monospace">
                      TRACK 1 (IP SLA): UP • AUTO-FAILOVER
                    </text>
                  </g>
                );
              })}
              {gwNodes.slice(0, -1).map((a, i) => {
                const b = gwNodes[i + 1];
                return (
                  <g key={`ha-peer-${a.id}-${b.id}`}>
                    <line
                      x1={a.x ?? 260}
                      y1={a.y ?? 180}
                      x2={b.x ?? 480}
                      y2={b.y ?? 180}
                      stroke="#f59e0b"
                      strokeWidth="2"
                      strokeDasharray="6,4"
                    />
                    <text
                      x={((a.x ?? 260) + (b.x ?? 480)) / 2}
                      y={((a.y ?? 180) + (b.y ?? 180)) / 2 - 8}
                      fill="#fcd34d"
                      fontSize="8"
                      fontWeight="bold"
                      textAnchor="middle"
                      fontFamily="monospace"
                    >
                      FHRP HEARTBEAT / FAILOVER PATH
                    </text>
                  </g>
                );
              })}
            </g>
          );
        })()}

                {/* CLI-R10 Enterprise, WAN, Data Center, Cloud & DR Views */}
        {(activeLayer === "enterprise" || activeLayer === "wan" || activeLayer === "datacenter" || activeLayer === "cloud" || activeLayer === "dr") && (() => {
          const bannerMap: Record<string, { title: string; subtitle: string; color: string }> = {
            enterprise: {
              title: "ENTERPRISE ARCHITECTURE VIEW • MULTI-CAMPUS CORE / DISTRIBUTION / ACCESS",
              subtitle: "Scalability • Modularity • Hierarchical Redundancy • Zero-Trust Segmentation",
              color: "#38bdf8",
            },
            wan: {
              title: "GLOBAL WAN / MPLS / SD-WAN VIEW • HYBRID MESH & DUAL-ISP TRANSPORT",
              subtitle: "vManage / vBond / vSmart Control Plane • MPLS L3VPN VRFs • App-Aware SLA Pathing",
              color: "#a855f7",
            },
            datacenter: {
              title: "DATA CENTER FABRIC VIEW • NON-BLOCKING SPINE-LEAF & STORAGE SAN",
              subtitle: "ECMP Clos Fabric • Web/App/DB Server Farms • FC / NVMe-oF Storage Network",
              color: "#10b981",
            },
            cloud: {
              title: "HYBRID CLOUD & INTERNET EDGE VIEW • MULTI-REGION TRANSIT GATEWAY",
              subtitle: "Direct Connect / IPSec Tunneling • Cloud Edge Peering • Perimeter NGFW Inspection",
              color: "#06b6d4",
            },
            dr: {
              title: "DISASTER RECOVERY & CONTINUITY VIEW • ACTIVE-ACTIVE SITE FAILOVER",
              subtitle: "Automated Site/DC/WAN Failover • RPO/RTO Verification • Cross-Region Replication",
              color: "#f59e0b",
            },
          };
          const meta = bannerMap[activeLayer];
          return (
            <g className="pointer-events-none">
              <rect x="20" y="16" width="540" height="36" rx="6" fill="#020617" fillOpacity="0.92" stroke={meta.color} strokeOpacity="0.65" />
              <text x="32" y="31" fill={meta.color} fontSize="9.5" fontWeight="bold" fontFamily="monospace">
                {meta.title}
              </text>
              <text x="32" y="44" fill="#94a3b8" fontSize="8" fontFamily="monospace">
                {meta.subtitle}
              </text>
            </g>
          );
        })()}

                {/* CLI-R11 SOC, Threat, Attack Path, Defensive & Incident Timeline Views */}
        {(activeLayer === "soc" || activeLayer === "threat" || activeLayer === "attack_path" || activeLayer === "defensive" || activeLayer === "incident_timeline") && (() => {
          const socMeta: Record<string, { title: string; subtitle: string; color: string }> = {
            soc: {
              title: "SOC OPERATIONS VIEW • SIEM TELEMETRY, AAA/RADIUS/TACACS & ALERT TRIAGE",
              subtitle: "Threat Level: GUARDED • Real-Time Event Correlation • MTTD / MTTR Tracking",
              color: "#ef4444",
            },
            threat: {
              title: "THREAT DETECTION VIEW • BRUTE FORCE, ARP SPOOF, ROGUE DHCP & BPDU SIGNATURES",
              subtitle: "Active L2/L3 Anomaly Sensors • Reconnaissance & Credential Attack Indicators",
              color: "#f97316",
            },
            attack_path: {
              title: "ATTACK PATH RECONSTRUCTION VIEW • LATERAL MOVEMENT & KILL-CHAIN VECTORS",
              subtitle: "Perimeter Ingress -> VLAN Hopping / Credential Pivot -> Containment Chokepoints",
              color: "#e11d48",
            },
            defensive: {
              title: "DEFENSIVE CONTROLS VIEW • DHCP SNOOPING, DAI, PORT SECURITY & NGFW ZONES",
              subtitle: "Zero-Trust Microsegmentation • 802.1X Enforcement • Protected Trunk Uplinks",
              color: "#10b981",
            },
            incident_timeline: {
              title: "INCIDENT TIMELINE & FORENSICS VIEW • PICERL LIFECYCLE & CHAIN OF CUSTODY",
              subtitle: "Identify -> Contain -> Eradicate -> Recover -> Lessons Learned • PCAP Evidence Sealed",
              color: "#8b5cf6",
            },
          };
          const m = socMeta[activeLayer];
          return (
            <g className="pointer-events-none">
              <rect x="20" y="16" width="560" height="36" rx="6" fill="#020617" fillOpacity="0.93" stroke={m.color} strokeOpacity="0.7" />
              <text x="32" y="31" fill={m.color} fontSize="9.5" fontWeight="bold" fontFamily="monospace">
                {m.title}
              </text>
              <text x="32" y="44" fill="#94a3b8" fontSize="8" fontFamily="monospace">
                {m.subtitle}
              </text>
            </g>
          );
        })()}

                {/* CLI-R12 Operations, Collaboration, Change, Audit & Incident Views */}
        {(activeLayer === "operations" || activeLayer === "collaboration" || activeLayer === "change" || activeLayer === "audit" || activeLayer === "incident") && (() => {
          const opsMeta: Record<string, { title: string; subtitle: string; color: string }> = {
            operations: {
              title: "NOC ENTERPRISE OPERATIONS VIEW • MULTI-TEAM HEALTH, SLA & EXECUTIVE METRICS",
              subtitle: "Network Team • Security Team • Wireless Team • SOC Team • Management Command",
              color: "#0ea5e9",
            },
            collaboration: {
              title: "REAL-TIME MULTI-USER COLLABORATION VIEW • LIVE CURSORS, LOCKS & PRESENCE",
              subtitle: "Role-Based Access Control • Device Reservations • Instructor Live Observation",
              color: "#14b8a6",
            },
            change: {
              title: "ITIL CHANGE MANAGEMENT VIEW • APPROVALS, WINDOWS & ROLLBACK PLANS",
              subtitle: "Risk-Assessed Maintenance Windows • Peer Review Gateways • Verified Snapshots",
              color: "#f59e0b",
            },
            audit: {
              title: "IMMUTABLE AUDIT TRAIL VIEW • WHO / WHAT / WHEN / WHY & APPROVAL CHAIN",
              subtitle: "Full Configuration Attribution • Rollback History • Compliance Governance",
              color: "#6366f1",
            },
            incident: {
              title: "CROSS-TEAM INCIDENT COORDINATION VIEW • RED VS BLUE & CRISIS RESPONSE",
              subtitle: "Synchronized Containment • Executive Escalation • Service Restoration Workflow",
              color: "#f43f5e",
            },
          };
          const m = opsMeta[activeLayer];
          return (
            <g className="pointer-events-none">
              <rect x="20" y="16" width="570" height="36" rx="6" fill="#020617" fillOpacity="0.93" stroke={m.color} strokeOpacity="0.7" />
              <text x="32" y="31" fill={m.color} fontSize="9.5" fontWeight="bold" fontFamily="monospace">
                {m.title}
              </text>
              <text x="32" y="44" fill="#94a3b8" fontSize="8" fontFamily="monospace">
                {m.subtitle}
              </text>
            </g>
          );
        })()}

                {/* CLI-R13 Certification Exam & Lab Assessment View */}
        {activeLayer === "certification" && (
          <g className="pointer-events-none">
            <rect x="20" y="16" width="585" height="36" rx="6" fill="#020617" fillOpacity="0.93" stroke="#eab308" strokeOpacity="0.75" />
            <text x="32" y="31" fill="#eab308" fontSize="9.5" fontWeight="bold" fontFamily="monospace">
              CERTIFICATION EXAM &amp; LAB ASSESSMENT VIEW • CCNA / CCNP / SECURITY / DEVNET / SOC
            </text>
            <text x="32" y="44" fill="#94a3b8" fontSize="8" fontFamily="monospace">
              Live Proctored Lab Grading • Blueprint Domain Scoring • Evidence-Based Readiness Engine
            </text>
          </g>
        )}

                {/* CLI-R14 Academic Integrity & Exam Fairness View */}
        {activeLayer === "integrity" && (
          <g className="pointer-events-none">
            <rect x="20" y="16" width="595" height="36" rx="6" fill="#020617" fillOpacity="0.93" stroke="#10b981" strokeOpacity="0.75" />
            <text x="32" y="31" fill="#10b981" fontSize="9.5" fontWeight="bold" fontFamily="monospace">
              ACADEMIC INTEGRITY &amp; FAIRNESS VIEW • RANDOMIZED LABS, ANTI-CHEAT &amp; EXPLAINABILITY
            </text>
            <text x="32" y="44" fill="#94a3b8" fontSize="8" fontFamily="monospace">
              Seeded Subnet/VLAN Variants • Focus Telemetry • Multi-Proctor Quorum • Bias Audits &amp; Appeals
            </text>
          </g>
        )}

                {/* CLI-R14 Digital Twin, Migration, Risk, Capacity & Timeline Views */}
        {(activeLayer === "digital_twin" || activeLayer === "migration" || activeLayer === "risk" || activeLayer === "capacity" || activeLayer === "timeline") && (() => {
          const twinMeta: Record<string, { title: string; subtitle: string; color: string }> = {
            digital_twin: {
              title: "ENTERPRISE DIGITAL TWIN VIEW • LIVE 6-DOMAIN PRODUCTION STATE MIRROR",
              subtitle: "Routing • Switching • Wireless • Security • Automation • Operational Telemetry",
              color: "#06b6d4",
            },
            migration: {
              title: "MIGRATION LAB VIEW • HITLESS CUTOVER, PRE/POST CHECKS & ROLLBACK",
              subtitle: "Core • Distribution • Wireless • NGFW Security • Dual-ISP WAN Migrations",
              color: "#3b82f6",
            },
            risk: {
              title: "CHANGE IMPACT & RISK ENGINE VIEW • BLAST RADIUS & SLA PREDICTION",
              subtitle: "Affected Devices & Users • Convergence Latency • Pre-Deployment Verification",
              color: "#f97316",
            },
            capacity: {
              title: "CAPACITY PLANNING & PERFORMANCE VIEW • BANDWIDTH & GROWTH FORECAST",
              subtitle: "Link Saturation Modeling • Client & Wireless Density • Multi-Year Headroom",
              color: "#22c55e",
            },
            timeline: {
              title: "ENTERPRISE ARCHITECTURE TIMELINE VIEW • HISTORICAL -> CURRENT -> FUTURE",
              subtitle: "Baseline Archive • Active Mirrored Twin • Validated Rollout • Cloud Mesh Roadmap",
              color: "#a855f7",
            },
          };
          const m = twinMeta[activeLayer];
          return (
            <g className="pointer-events-none">
              <rect x="20" y="16" width="585" height="36" rx="6" fill="#020617" fillOpacity="0.93" stroke={m.color} strokeOpacity="0.75" />
              <text x="32" y="31" fill={m.color} fontSize="9.5" fontWeight="bold" fontFamily="monospace">
                {m.title}
              </text>
              <text x="32" y="44" fill="#94a3b8" fontSize="8" fontFamily="monospace">
                {m.subtitle}
              </text>
            </g>
          );
        })()}

                {/* CLI-R15 Global Ecosystem & Hybrid Multi-Cloud Views */}
        {(activeLayer === "global_ecosystem" || activeLayer === "multicloud") && (() => {
          const ecoMeta: Record<string, { title: string; subtitle: string; color: string }> = {
            global_ecosystem: {
              title: "GLOBAL ENTERPRISE ECOSYSTEM VIEW • 6 REGIONS, MULTI-TENANT & FEDERATED TWINS",
              subtitle: "US • EU • Africa • Asia • Middle East • South America | Global NOC/SOC | Marketplace & APIs",
              color: "#38bdf8",
            },
            multicloud: {
              title: "HYBRID & MULTI-CLOUD ARCHITECTURE VIEW • ON-PREM, PRIVATE & PUBLIC CLOUD MESH",
              subtitle: "IaaS • PaaS • SaaS • SASE Security • Intercontinental Submarine & Anycast WAN Links",
              color: "#818cf8",
            },
          };
          const m = ecoMeta[activeLayer];
          return (
            <g className="pointer-events-none">
              <rect x="20" y="16" width="600" height="36" rx="6" fill="#020617" fillOpacity="0.93" stroke={m.color} strokeOpacity="0.75" />
              <text x="32" y="31" fill={m.color} fontSize="9.5" fontWeight="bold" fontFamily="monospace">
                {m.title}
              </text>
              <text x="32" y="44" fill="#94a3b8" fontSize="8" fontFamily="monospace">
                {m.subtitle}
              </text>
            </g>
          );
        })()}

                {/* CLI-S1 Privacy, Trust & Tenant Isolation View */}
        {activeLayer === "privacy_trust" && (
          <g className="pointer-events-none">
            <rect x="20" y="16" width="605" height="36" rx="6" fill="#020617" fillOpacity="0.93" stroke="#14b8a6" strokeOpacity="0.8" />
            <text x="32" y="31" fill="#14b8a6" fontSize="9.5" fontWeight="bold" fontFamily="monospace">
              PRIVACY, TRUST &amp; TENANT ISOLATION VIEW • KMS VAULT SEGREGATION &amp; ZERO-TRUST RBAC/ABAC
            </text>
            <text x="32" y="44" fill="#94a3b8" fontSize="8" fontFamily="monospace">
              8 Segregated Data Domains • Exam &amp; Analytics Privacy • Export Watermarking &amp; Forensic Chains
            </text>
          </g>
        )}

                {/* CLI-S2 Disaster Recovery, Business Continuity & Resilience View */}
        {activeLayer === "resilience_dr" && (
          <g className="pointer-events-none">
            <rect x="20" y="16" width="615" height="36" rx="6" fill="#020617" fillOpacity="0.93" stroke="#f59e0b" strokeOpacity="0.85" />
            <text x="32" y="31" fill="#f59e0b" fontSize="9.5" fontWeight="bold" fontFamily="monospace">
              DISASTER RECOVERY &amp; BUSINESS CONTINUITY VIEW • MULTI-REGION QUORUM &amp; ZERO-RPO VAULTS
            </text>
            <text x="32" y="44" fill="#94a3b8" fontSize="8" fontFamily="monospace">
              Primary • Secondary • Recovery • Failover | Chaos Self-Healing | Tenant-Isolated Recovery
            </text>
          </g>
        )}

                {/* CLI-S3 Planet-Scale Performance, Capacity & Auto-Scaling View */}
        {activeLayer === "hyper_scale" && (
          <g className="pointer-events-none">
            <rect x="20" y="16" width="625" height="36" rx="6" fill="#020617" fillOpacity="0.93" stroke="#ec4899" strokeOpacity="0.85" />
            <text x="32" y="31" fill="#ec4899" fontSize="9.5" fontWeight="bold" fontFamily="monospace">
              PLANET-SCALE PERFORMANCE &amp; AUTO-SCALING VIEW • 100K USERS &amp; 10K-DEVICE TWINS
            </text>
            <text x="32" y="44" fill="#94a3b8" fontSize="8" fontFamily="monospace">
              Geo-Aware Anycast Routing • Predictive HPA/KEDA Workers • Sub-Second OLAP Telemetry
            </text>
          </g>
        )}

                {/* CLI-S4 GRC Workspace Views: Governance, Risk, Compliance, Audit & Policy */}
        {(activeLayer === "grc_governance" || activeLayer === "grc_risk" || activeLayer === "grc_compliance" || activeLayer === "grc_audit" || activeLayer === "grc_policy") && (() => {
          const grcMeta: Record<string, { title: string; subtitle: string; color: string }> = {
            grc_governance: {
              title: "GRC GOVERNANCE VIEW • APPROVAL CHAINS, DELEGATED AUTHORITY & AI OVERSIGHT",
              subtitle: "Change, Lab, Exam & Content Governance • Enterprise Maturity Level 5",
              color: "#eab308",
            },
            grc_risk: {
              title: "GRC RISK VIEW • OPERATIONAL, EXAM, SECURITY, PRIVACY & TENANT ERM",
              subtitle: "Residual Risk Register • Escalation Workflows & Executive Risk Telemetry",
              color: "#ef4444",
            },
            grc_compliance: {
              title: "GRC COMPLIANCE VIEW • ACADEMIC, ENTERPRISE, CERTIFICATION & DATA GOVERNANCE",
              subtitle: "Continuous Control Verification • Tenant Compliance Frameworks",
              color: "#22c55e",
            },
            grc_audit: {
              title: "GRC AUDIT VIEW • INTERNAL, EXTERNAL, ACADEMIC & CERTIFICATION AUDITS",
              subtitle: "Access Reviews • Cryptographic Forensic Decision & Certification History",
              color: "#06b6d4",
            },
            grc_policy: {
              title: "GRC POLICY VIEW • ROLE, TENANT & ORGANIZATION POLICY ENFORCEMENT",
              subtitle: "Students • Instructors • Admins • SOC Teams • Architects • Tenants • Orgs",
              color: "#a855f7",
            },
          };
          const m = grcMeta[activeLayer];
          return (
            <g className="pointer-events-none">
              <rect x="20" y="16" width="625" height="36" rx="6" fill="#020617" fillOpacity="0.93" stroke={m.color} strokeOpacity="0.85" />
              <text x="32" y="31" fill={m.color} fontSize="9.5" fontWeight="bold" fontFamily="monospace">
                {m.title}
              </text>
              <text x="32" y="44" fill="#94a3b8" fontSize="8" fontFamily="monospace">
                {m.subtitle}
              </text>
            </g>
          );
        })()}

                {/* CLI-S5 Global Operations Center (GOC) & Service Dependency Map Views */}
        {(activeLayer === "goc_overview" || activeLayer === "goc_service_map") && (() => {
          const gocMeta: Record<string, { title: string; subtitle: string; color: string }> = {
            goc_overview: {
              title: "GLOBAL OPERATIONS CENTER (GOC) • SINGLE PANE OF GLASS TELEMETRY",
              subtitle: "7 Health Domains • 7 Executive/Ops/SOC Dashboards • Predictive Forecasting & Incident Command",
              color: "#0ea5e9",
            },
            goc_service_map: {
              title: "GOC SERVICE DEPENDENCY & FAILURE DOMAIN MAP • CROSS-REGION TOPOLOGY",
              subtitle: "Tier-0 Core IOS • Exam Engine • Digital Twin Simulator • Multi-Region Dependencies",
              color: "#10b981",
            },
          };
          const m = gocMeta[activeLayer];
          return (
            <g className="pointer-events-none">
              <rect x="20" y="16" width="635" height="36" rx="6" fill="#020617" fillOpacity="0.93" stroke={m.color} strokeOpacity="0.85" />
              <text x="32" y="31" fill={m.color} fontSize="9.5" fontWeight="bold" fontFamily="monospace">
                {m.title}
              </text>
              <text x="32" y="44" fill="#94a3b8" fontSize="8" fontFamily="monospace">
                {m.subtitle}
              </text>
            </g>
          );
        })()}

                {/* CLI-S6 AI Mentor, AI Architect & Learning Digital Twin View */}
        {activeLayer === "ai_intelligence" && (
          <g className="pointer-events-none">
            <rect x="20" y="16" width="640" height="36" rx="6" fill="#020617" fillOpacity="0.93" stroke="#8b5cf6" strokeOpacity="0.85" />
            <text x="32" y="31" fill="#8b5cf6" fontSize="9.5" fontWeight="bold" fontFamily="monospace">
              AI MENTOR, ARCHITECT &amp; LEARNING DIGITAL TWIN VIEW • SOCRATIC COACHING &amp; DESIGN REVIEW
            </text>
            <text x="32" y="44" fill="#94a3b8" fontSize="8" fontFamily="monospace">
              CCNA/CCNP/CCIE Coaches • Dynamic Lab &amp; Scenario Synthesis • Adaptive Mastery Engine
            </text>
          </g>
        )}

        {/* Links & Cabling */}
        {links.map((lk, i) => {
          const src = nodeMap.get(lk.source_node);
          const dst = nodeMap.get(lk.target_node);
          if (!src || !dst) return null;
          const sx = src.x ?? 100;
          const sy = src.y ?? 100;
          const tx = dst.x ?? 200;
          const ty = dst.y ?? 100;
          const mx = (sx + tx) / 2;
          const my = (sy + ty) / 2;

          const lMeta = LINK_TYPES.find((lt) => lt.id === (lk.link_type || "patch")) || LINK_TYPES[0];
          const isBroken = lk.status === "down" || Boolean(lk.validationIssue);
          const isStpBlocked = lk.status === "stp_blocked";
          const strokeColor = isBroken ? "#ef4444" : isStpBlocked ? "#f59e0b" : lMeta.color;
          const isEtherChannel = lk.link_type === "etherchannel";

          // Endpoint link status LEDs
          const dx = tx - sx;
          const dy = ty - sy;
          const dist = Math.max(1, Math.hypot(dx, dy));
          const ux = dx / dist;
          const uy = dy / dist;

          return (
            <g
              key={lk.id || i}
              onMouseEnter={() => setHoveredLinkIdx(i)}
              onMouseLeave={() => setHoveredLinkIdx(null)}
              onContextMenu={(e) => {
                if (!editable) return;
                e.preventDefault();
                e.stopPropagation();
                setContextMenu(null);
                setLinkMenu({ x: e.clientX, y: e.clientY, index: i });
              }}
              className="cursor-pointer"
            >
              <line
                x1={sx}
                y1={sy}
                x2={tx}
                y2={ty}
                stroke={strokeColor}
                strokeWidth={isEtherChannel ? "4" : hoveredLinkIdx === i ? "3.4" : "2.2"}
                strokeDasharray={isBroken ? "4,4" : lMeta.dash}
                strokeOpacity="0.88"
              />
              {isEtherChannel && (
                <ellipse cx={mx} cy={my} rx="12" ry="6" fill="#020617" stroke={strokeColor} strokeWidth="1.6" />
              )}

              {/* Cisco Packet Tracer style Link Status Triangles/Dots at Port Ends */}
              <circle
                cx={sx + ux * 28}
                cy={sy + uy * 28}
                r="3.5"
                fill={isBroken ? "#ef4444" : isStpBlocked ? "#f59e0b" : "#10b981"}
                stroke="#020617"
                strokeWidth="1"
              />
              <circle
                cx={tx - ux * 28}
                cy={ty - uy * 28}
                r="3.5"
                fill={isBroken ? "#ef4444" : isStpBlocked ? "#f59e0b" : "#10b981"}
                stroke="#020617"
                strokeWidth="1"
              />

              {/* Clean dark pill badge so port labels never collide with device names */}
              {(viewMode === "detailed" || hoveredLinkIdx === i || activeLayer === "vlan") && (
                <g transform={`translate(${mx}, ${my})`}>
                  <rect x="-52" y="-9" width="104" height="16" rx="4" fill="#020617" fillOpacity="0.92" stroke="#1e293b" strokeWidth="0.9" />
                  <text y="2" fill="#e2e8f0" fontSize="8" textAnchor="middle" fontFamily="monospace">
                    {lk.source_if}↔{lk.target_if}
                    {activeLayer === "vlan" && lk.vlan ? ` V${lk.vlan}` : ` [${lMeta.badge}]`}
                  </text>
                </g>
              )}
            </g>
          );
        })}

        {/* Network Devices */}
        {visibleNodes.map((n) => {
          const cx = n.x ?? 120;
          const cy = n.y ?? 120;
          const isSelected = activeNodeId === n.id || selectedNodeIds.includes(n.id);
          const isPendingConn = pendingSourceNodeId === n.id;
          const meta = resolveDeviceMeta(n.role);
          const hasValidationIssue = (n.validationIssues && n.validationIssues.length > 0) || n.status === "error";
          const layerVisible = isNodeHighlightedForLayer(n);

          const stroke = isPendingConn
            ? "#facc15"
            : hasValidationIssue
              ? "#ef4444"
              : isSelected
                ? "#34d399"
                : meta.accent;
          const fill = isSelected ? "#064e3b" : "#0f172a";

          const primaryIp = Object.values(n.interfaces || {}).find((i: any) => i?.ip_address)?.ip_address;

          return (
            <g
              key={n.id}
              opacity={layerVisible ? 1 : 0.24}
              onPointerDown={(e) => {
                e.stopPropagation();
                if (connectionMode && onConnectionNodeClick) {
                  onConnectionNodeClick(n.id);
                  return;
                }
                if (e.button === 0) {
                  setDragStartPos({ id: n.id, x: e.clientX, y: e.clientY });
                  if (editable) setDraggingId(n.id);
                }
              }}
              onPointerUp={(e) => {
                e.stopPropagation();
                if (connectionMode) return;
                if (dragStartPos && dragStartPos.id === n.id) {
                  const dist = Math.hypot(e.clientX - dragStartPos.x, e.clientY - dragStartPos.y);
                  if (dist <= 5) {
                    onSelectNode?.(n.id, e.ctrlKey || e.metaKey || e.shiftKey);
                  }
                }
                setDragStartPos(null);
              }}
              onDoubleClick={(e) => {
                e.stopPropagation();
                onDoubleClickNode?.(n.id);
              }}
              onContextMenu={(e) => {
                e.preventDefault();
                e.stopPropagation();
                onSelectNode?.(n.id, false);
                setContextMenu({ x: e.clientX, y: e.clientY, nodeId: n.id });
              }}
              onMouseEnter={() => setHoveredNodeId(n.id)}
              onMouseLeave={() => setHoveredNodeId(null)}
              className={connectionMode ? "cursor-crosshair" : editable ? "cursor-grab active:cursor-grabbing" : "cursor-pointer"}
            >
              {/* Validation Warning / Selection Halo */}
              {(isSelected || hasValidationIssue || isPendingConn) && (
                <circle
                  cx={cx}
                  cy={cy}
                  r="31"
                  fill="none"
                  stroke={hasValidationIssue ? "#ef4444" : isPendingConn ? "#facc15" : "#34d399"}
                  strokeWidth="1.4"
                  strokeDasharray={hasValidationIssue ? "3,2" : undefined}
                />
              )}

              {renderShape(meta.shape, cx, cy, stroke, fill, isSelected ? 3 : 2)}

              {/* Short Node ID inside Icon */}
              <text x={cx} y={cy + 3.5} fill="#f8fafc" fontSize="9.5" fontWeight="bold" textAnchor="middle" fontFamily="monospace">
                {n.id}
              </text>

              {/* Hostname Pill */}
              <rect x={cx - 44} y={cy + 25} width="88" height="14" rx="3" fill="#020617" fillOpacity="0.85" />
              <text x={cx} y={cy + 35} fill="#e2e8f0" fontSize="8.8" fontWeight="600" textAnchor="middle" fontFamily="monospace">
                {n.hostname || n.id}
              </text>

              {/* Detailed View Telemetry Line */}
              {viewMode === "detailed" && (
                <text x={cx} y={cy + 47} fill="#94a3b8" fontSize="7.8" textAnchor="middle" fontFamily="monospace">
                  {activeLayer === "routing" && n.routing_domain
                    ? n.routing_domain.toUpperCase()
                    : primaryIp || meta.modelName.replace("Cisco ", "")}
                </text>
              )}

              {/* Protocol / HA / STP Status Badges */}
              {(n.protocolFlags || []).slice(0, 2).map((flag, fIdx) => {
                const b = PROTOCOL_BADGE_META[flag];
                if (!b) return null;
                return (
                  <g key={flag} transform={`translate(${cx - 26 + fIdx * 36}, ${cy - 32})`}>
                    <rect width="34" height="12" rx="3" fill={b.bg} stroke={b.fg} strokeWidth="0.6" />
                    <text x="17" y="8.5" fill={b.fg} fontSize="6.5" fontWeight="bold" textAnchor="middle" fontFamily="monospace">
                      {b.label}
                    </text>
                  </g>
                );
              })}
            </g>
          );
        })}
      </svg>

      {/* Interface Visibility Hover Card */}
      {hoveredNode && !contextMenu && (
        <div className="pointer-events-none absolute top-3 left-3 z-20 w-72 rounded-lg bg-slate-950/95 border border-slate-700 p-3 shadow-xl text-[11px] font-mono">
          <div className="flex items-center justify-between border-b border-slate-800 pb-1.5 mb-1.5">
            <span className="font-bold text-emerald-400">{hoveredNode.hostname || hoveredNode.id}</span>
            <span className="text-slate-400">{resolveDeviceMeta(hoveredNode.role).modelName}</span>
          </div>
          <div className="space-y-1 max-h-40 overflow-hidden">
            {getPortListForNode(hoveredNode).slice(0, 6).map((port) => (
              <div key={port.name} className="flex items-center justify-between text-[10px]">
                <span className="text-cyan-300">{port.name}</span>
                <span className={port.status === "up/up" ? "text-emerald-400" : "text-slate-500"}>
                  {port.status}
                </span>
                <span className="text-slate-400">{port.speed}/{port.duplex}</span>
                <span className="text-slate-300 truncate max-w-[85px]">{port.ip || (port.vlan ? `VLAN ${port.vlan}` : "unassigned")}</span>
              </div>
            ))}
          </div>
          {hoveredNode.validationIssues && hoveredNode.validationIssues.length > 0 && (
            <div className="mt-2 pt-1.5 border-t border-red-900/60 text-red-400 text-[10px]">
              Alert: {hoveredNode.validationIssues.join(" | ")}
            </div>
          )}
        </div>
      )}

      {/* Interactive Mini-Map for Large Topologies (100/250/500 nodes) */}
      {showMiniMap && (
        <div className="absolute bottom-3 right-3 z-10 w-36 h-24 rounded-lg bg-slate-950/90 border border-slate-700 p-1 shadow-lg">
          <svg viewBox={`0 0 ${canvasSize.width} ${canvasSize.height}`} className="w-full h-full">
            {links.map((lk, i) => {
              const s = nodeMap.get(lk.source_node);
              const d = nodeMap.get(lk.target_node);
              if (!s || !d) return null;
              return (
                <line
                  key={i}
                  x1={s.x ?? 0}
                  y1={s.y ?? 0}
                  x2={d.x ?? 0}
                  y2={d.y ?? 0}
                  stroke="#334155"
                  strokeWidth="3"
                />
              );
            })}
            {Array.from(nodeMap.values()).map((n) => (
              <circle
                key={n.id}
                cx={n.x ?? 0}
                cy={n.y ?? 0}
                r="10"
                fill={activeNodeId === n.id ? "#34d399" : "#38bdf8"}
              />
            ))}
            <rect
              x={Math.max(0, pan.x)}
              y={Math.max(0, pan.y)}
              width={canvasSize.width / zoom}
              height={canvasSize.height / zoom}
              fill="none"
              stroke="#10b981"
              strokeWidth="6"
            />
          </svg>
        </div>
      )}

      {/* Right-Click Device Context Menu */}
      {contextMenu && onContextAction && (
        <div
          style={{ position: "fixed", left: contextMenu.x, top: contextMenu.y }}
          className="z-50 w-48 rounded-lg bg-slate-900 border border-slate-700 shadow-2xl py-1 text-xs font-mono text-slate-200"
        >
          <div className="px-3 py-1 text-[10px] text-emerald-400 border-b border-slate-800">
            Node: {contextMenu.nodeId}
          </div>
          {(
            [
              ["connect", "Connect Link..."],
              ["configure", "Configure Interfaces"],
              ["console", "Open Console (CLI)"],
              ["restart", "Restart Device"],
              ["duplicate", "Duplicate Device"],
              ["generate_config", "Generate Config"],
              ["export_node", "Export Node JSON"],
              ["properties", "Properties & Health"],
              ["delete", "Delete Device"],
            ] as const
          ).map(([action, label]) => (
            <button
              key={action}
              type="button"
              onClick={() => {
                onContextAction({ action, nodeId: contextMenu.nodeId });
                setContextMenu(null);
              }}
              className={`w-full text-left px-3 py-1.5 hover:bg-slate-800 ${
                action === "delete" ? "text-red-400" : ""
              }`}
            >
              {label}
            </button>
          ))}
        </div>
      )}

      {/* Right-Click Link Context Menu */}
      {linkMenu && links[linkMenu.index] && (
        <div
          style={{ position: "fixed", left: linkMenu.x, top: linkMenu.y }}
          className="z-50 w-52 rounded-lg bg-slate-900 border border-slate-700 shadow-2xl py-1 text-xs font-mono text-slate-200"
        >
          <div className="px-3 py-1 text-[10px] text-cyan-400 border-b border-slate-800 truncate">
            Link: {links[linkMenu.index].source_node} ↔ {links[linkMenu.index].target_node}
          </div>
          {onToggleLinkStatus && (
            <button
              type="button"
              onClick={() => {
                onToggleLinkStatus(linkMenu.index);
                setLinkMenu(null);
              }}
              className="w-full text-left px-3 py-1.5 hover:bg-slate-800"
            >
              {links[linkMenu.index].status === "down" ? "Bring Link UP (no shut)" : "Shut Down Link (shut)"}
            </button>
          )}
          {onDeleteLink && (
            <button
              type="button"
              onClick={() => {
                onDeleteLink(linkMenu.index);
                setLinkMenu(null);
              }}
              className="w-full text-left px-3 py-1.5 hover:bg-slate-800 text-red-400"
            >
              Delete Link
            </button>
          )}
          <button
            type="button"
            onClick={() => setLinkMenu(null)}
            className="w-full text-left px-3 py-1 text-[11px] text-slate-400 hover:bg-slate-800 border-t border-slate-800"
          >
            Close
          </button>
        </div>
      )}
    </div>
  );
}
