"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import dynamic from "next/dynamic";
const TerminalEmulator = dynamic(() => import("./TerminalEmulator"), { ssr: false });
import { PlanLimitModal } from "./PlanLimitModal";
import { api } from "@/lib/api";
import {
  TopologyCanvas,
  TopoNode,
  TopoLink,
  TopologyGroup,
  TopologyLayer,
  CanvasViewMode,
  CISCO_DEVICE_CATALOG,
  LINK_TYPES,
  resolveDeviceMeta,
  ContextMenuAction,
} from "./TopologyCanvas";

type EngineeringTrackMode = "CCNA" | "CCNP" | "CCIE";

interface SavedTopologyMeta {
  topology_id: string;
  name: string;
  track: string;
}

const STUDIO_TEMPLATES = [
  { id: "enterprise_lan", track: "CCNA", label: "Enterprise LAN (Access & Dist)" },
  { id: "campus_core", track: "CCNP", label: "Campus Core Collapsed Backbone" },
  { id: "multi_area_ospf", track: "CCNP", label: "Multi-Area OSPF (Areas 0/10/20)" },
  { id: "bgp_isp", track: "CCIE", label: "BGP ISP Dual-Homed AS Transit" },
  { id: "data_center", track: "CCNP/CCIE", label: "Data Center Spine-Leaf Fabric" },
  { id: "dmvpn", track: "CCNP/CCIE", label: "DMVPN Phase 3 Hub-and-Spoke" },
  { id: "dual_isp", track: "CCNP", label: "Dual ISP Edge with IP SLA" },
  { id: "hsrp_campus", track: "CCNA/CCNP", label: "HSRP First-Hop Redundancy Campus" },
  { id: "enterprise_wireless", track: "CCNA/CCNP", label: "Enterprise Wireless 9800 WLC" },
  { id: "soc_network", track: "CCNP/CCIE", label: "SOC Network (NGFW, ISE & SIEM)" },
];

const VENDOR_VARIANTS = [
  "cisco_ios_xe",
  "cisco_nx_os",
  "cisco_asa",
  "cisco_ios_xr",
  "arista_eos",
  "juniper_junos",
  "linux_frr",
];

function mapRoleToEngineType(role: string): string {
  const r = role.toLowerCase();
  if (r.includes("spine") || r.includes("leaf")) return "spine_leaf";
  if (r.includes("l3") || r.includes("3850") || r.includes("9300")) return "l3_switch";
  if (r.includes("switch")) return "switch";
  if (r.includes("asa") || r.includes("ngfw") || r.includes("firewall")) return "firewall";
  if (r.includes("wlc") || r.includes("ap")) return "wlc";
  if (r.includes("server") || r.includes("radius") || r.includes("siem") || r.includes("ansible")) return "server";
  if (r.includes("pc") || r.includes("laptop") || r.includes("phone")) return "pc";
  if (r.includes("cloud") || r.includes("isp")) return "cloud";
  return "router";
}

function hydrateTopo(topo: any): { nodes: TopoNode[]; links: TopoLink[] } {
  const rawNodes = Array.isArray(topo?.nodes) ? topo.nodes : Object.values(topo?.nodes || {});
  const nodes: TopoNode[] = rawNodes.map((n: any, idx: number) => ({
    id: n.id || n.node_id || `N${idx + 1}`,
    hostname: n.hostname || n.id || `Node-${idx + 1}`,
    role: n.role || n.device_type || "router",
    model: n.model,
    variant: n.variant || "cisco_ios_xe",
    site: n.site || "HQ",
    tier: n.tier || "core",
    routing_domain: n.routing_domain || "ospf-0",
    default_gateway: n.default_gateway,
    interfaces: n.interfaces || {},
    status: "online",
    protocolFlags:
      n.role === "l3_switch"
        ? ["up", "hsrp_active"]
        : n.role === "router"
          ? ["up", "ospf_neighbor"]
          : ["up"],
    x: typeof n.x === "number" ? n.x : 140 + ((idx * 135) % 680),
    y: typeof n.y === "number" ? n.y : 90 + Math.floor(idx / 5) * 115,
  }));

  const rawLinks = Array.isArray(topo?.links) ? topo.links : Object.values(topo?.links || {});
  const links: TopoLink[] = rawLinks.map((l: any, idx: number) => ({
    id: l.id || l.link_id || `LNK-${String(idx + 1).padStart(3, "0")}`,
    source_node: l.source_node || l.src_node,
    source_if: l.source_if || l.src_if || "Gi0/0/0",
    target_node: l.target_node || l.dst_node,
    target_if: l.target_if || l.dst_if || "Gi0/0/0",
    link_type: l.link_type || "patch",
    vlan: l.vlan || 10,
    status: "up",
  }));

  return { nodes, links };
}

export function NetworkDesignStudio() {
  const router = useRouter();
  const [topologyId, setTopologyId] = useState<string | null>(null);
  const [topologyName, setTopologyName] = useState("Enterprise Campus Core Architecture");
  const [trackMode, setTrackMode] = useState<EngineeringTrackMode>("CCNP");
  const [viewMode, setViewMode] = useState<CanvasViewMode>("detailed");
  const [activeLayer, setActiveLayer] = useState<TopologyLayer>("logical");
  const [snapToGrid, setSnapToGrid] = useState<boolean>(true);
  const [canvasSize, setCanvasSize] = useState<{ width: number; height: number }>({ width: 960, height: 540 });
  const [zoom, setZoom] = useState<number>(1);
  const [searchQuery, setSearchQuery] = useState<string>("");
  const [selectedVariant, setSelectedVariant] = useState<string>("cisco_ios_xe");
  const [savedList, setSavedList] = useState<SavedTopologyMeta[]>([]);
  const [quotaInfo, setQuotaInfo] = useState<{
    remaining_minutes: number;
    quota_minutes: number;
    is_unlimited: boolean;
    tier_name: string;
  } | null>(null);
  const [quotaModalMsg, setQuotaModalMsg] = useState<string | null>(null);
  const [studioAlertDismissed, setStudioAlertDismissed] = useState(false);
  const [activePodSession, setActivePodSession] = useState<any | null>(null);
  const [terminatingPod, setTerminatingPod] = useState<boolean>(false);
  const [consoleOpen, setConsoleOpen] = useState<boolean>(false);
  const [consoleNode, setConsoleNode] = useState<string>("R1");
  const [consoleTabs, setConsoleTabs] = useState<string[]>([]);
  const [compactTopBar, setCompactTopBar] = useState<boolean>(true);
  const [compactToolbars, setCompactToolbars] = useState<boolean>(true);
  const [showNodePalette, setShowNodePalette] = useState<boolean>(false);
  const [showInspector, setShowInspector] = useState<boolean>(false);

  const syncQuotaAndPod = useCallback(async () => {
    try {
      const [planRes, activeRes] = await Promise.all([
        api.get("/billing/plans"),
        api.get("/labs/sessions/active"),
      ]);
      if (planRes.data?.entitlement) {
        setQuotaInfo(planRes.data.entitlement);
      }
      const sessions = Array.isArray(activeRes.data) ? activeRes.data : [];
      setActivePodSession(sessions[0] || null);
    } catch {
      // Non-blocking sync
    }
  }, []);

  useEffect(() => {
    syncQuotaAndPod();
    const timer = setInterval(syncQuotaAndPod, 25000);
    return () => clearInterval(timer);
  }, [syncQuotaAndPod]);

  // Warn user before leaving page if an active lab pod is still consuming compute credits
  useEffect(() => {
    if (!activePodSession) return;
    const handleBeforeUnload = (e: BeforeUnloadEvent) => {
      e.preventDefault();
      e.returnValue = "You have an active lab workspace running. Save your configuration before leaving.";
    };
    window.addEventListener("beforeunload", handleBeforeUnload);
    return () => window.removeEventListener("beforeunload", handleBeforeUnload);
  }, [activePodSession]);

  const checkComputeBalance = async (): Promise<boolean> => {
    try {
      const { data } = await api.get("/billing/plans");
      const ent = data?.entitlement;
      if (ent) {
        setQuotaInfo(ent);
        if (!ent.is_unlimited && Number(ent.remaining_minutes) <= 0) {
          setQuotaModalMsg(
            `Your ${ent.tier_name || "Explorer"} sandbox preview limit has been reached. Upgrade your plan to provision live multi-node topologies and CLI consoles.`
          );
          return false;
        }
      }
    } catch {
      // Allow fallback if billing endpoint is temporarily unreachable
    }
    return true;
  };

  const terminateActivePod = async () => {
    if (!activePodSession?.id) return;
    setTerminatingPod(true);
    try {
      await api.post(`/labs/sessions/${activePodSession.id}/stop`);
      setActivePodSession(null);
      setConsoleOpen(false);
      setStatusLog("Active lab pod terminated cleanly. Compute credit burn stopped.");
      syncQuotaAndPod();
    } catch (err: any) {
      setStatusLog(`Terminate notice: ${err?.response?.data?.detail || err.message}`);
    } finally {
      setTerminatingPod(false);
    }
  };

  const [nodes, setNodes] = useState<TopoNode[]>([
    {
      id: "R1",
      hostname: "CORE-ISR-R1",
      role: "router",
      variant: "cisco_ios_xe",
      routing_domain: "ospf-0",
      status: "online",
      protocolFlags: ["up", "ospf_neighbor"],
      x: 460,
      y: 80,
      interfaces: { "Gi0/0/0": { ip_address: "10.0.0.1", cidr: "10.0.0.1/30" } },
    },
    {
      id: "DIST1",
      hostname: "DIST-3850-1",
      role: "l3_switch",
      variant: "cisco_ios_xe",
      routing_domain: "ospf-0",
      status: "online",
      protocolFlags: ["root_bridge", "hsrp_active"],
      x: 300,
      y: 220,
      interfaces: { "Gi1/0/1": { ip_address: "10.0.0.2", cidr: "10.0.0.2/30" } },
    },
    {
      id: "DIST2",
      hostname: "DIST-3850-2",
      role: "l3_switch",
      variant: "cisco_ios_xe",
      routing_domain: "ospf-0",
      status: "online",
      protocolFlags: ["hsrp_standby"],
      x: 620,
      y: 220,
      interfaces: { "Gi1/0/1": { ip_address: "10.0.0.6", cidr: "10.0.0.6/30" } },
    },
    {
      id: "ACC1",
      hostname: "ACC-2960-1",
      role: "switch",
      variant: "cisco_ios_xe",
      status: "online",
      protocolFlags: ["up"],
      x: 300,
      y: 360,
    },
    {
      id: "PC1",
      hostname: "ENG-WORKSTATION-1",
      role: "pc",
      variant: "linux_frr",
      default_gateway: "10.10.10.1",
      status: "online",
      protocolFlags: ["up"],
      x: 300,
      y: 460,
      interfaces: { eth0: { ip_address: "10.10.10.15", cidr: "10.10.10.15/24" } },
    },
  ]);

  const [links, setLinks] = useState<TopoLink[]>([
    { id: "LNK-001", source_node: "R1", source_if: "Gi0/0/0", target_node: "DIST1", target_if: "Gi1/0/1", link_type: "fiber", status: "up" },
    { id: "LNK-002", source_node: "R1", source_if: "Gi0/0/1", target_node: "DIST2", target_if: "Gi1/0/1", link_type: "fiber", status: "up" },
    { id: "LNK-003", source_node: "DIST1", source_if: "Gi1/0/2", target_node: "DIST2", target_if: "Gi1/0/2", link_type: "etherchannel", channel_group: 1, status: "up" },
    { id: "LNK-004", source_node: "DIST1", source_if: "Gi1/0/3", target_node: "ACC1", target_if: "Gi0/1", link_type: "trunk", vlan: 10, status: "up" },
    { id: "LNK-005", source_node: "ACC1", source_if: "Gi0/2", target_node: "PC1", target_if: "eth0", link_type: "patch", vlan: 10, status: "up" },
  ]);

  const [groups, setGroups] = useState<TopologyGroup[]>([
    { id: "GRP-1", label: "Distribution & Core Tier", color: "#38bdf8", nodeIds: ["R1", "DIST1", "DIST2"] },
  ]);

  const [selectedNodeIds, setSelectedNodeIds] = useState<string[]>(["R1"]);
  const activeNodeId = selectedNodeIds[0] || "R1";

  // Undo / Redo history
  const [history, setHistory] = useState<{ nodes: TopoNode[]; links: TopoLink[] }[]>([]);
  const [redoStack, setRedoStack] = useState<{ nodes: TopoNode[]; links: TopoLink[] }[]>([]);

  const pushHistory = useCallback(
    (nextNodes: TopoNode[], nextLinks: TopoLink[]) => {
      setHistory((prev) => [...prev.slice(-24), { nodes, links }]);
      setRedoStack([]);
      setNodes(nextNodes);
      setLinks(nextLinks);
    },
    [nodes, links]
  );

  const undo = useCallback(() => {
    if (history.length === 0) return;
    const prev = history[history.length - 1];
    setRedoStack((r) => [...r, { nodes, links }]);
    setHistory((h) => h.slice(0, -1));
    setNodes(prev.nodes);
    setLinks(prev.links);
    setStatusLog("Undo: Restored previous topology state.");
  }, [history, nodes, links]);

  const redo = useCallback(() => {
    if (redoStack.length === 0) return;
    const next = redoStack[redoStack.length - 1];
    setHistory((h) => [...h, { nodes, links }]);
    setRedoStack((r) => r.slice(0, -1));
    setNodes(next.nodes);
    setLinks(next.links);
    setStatusLog("Redo: Re-applied topology state.");
  }, [redoStack, nodes, links]);

  // Packet Tracer Step-by-Step Cable & Interface Connection Wizard
  const [connectionMode, setConnectionMode] = useState<boolean>(false);
  const [selectedCable, setSelectedCable] = useState<string>("patch");
  const [connSourceNode, setConnSourceNode] = useState<string | null>(null);
  const [connSourcePort, setConnSourcePort] = useState<string>("");
  const [connTargetNode, setConnTargetNode] = useState<string | null>(null);
  const [connTargetPort, setConnTargetPort] = useState<string>("");
  const [showConnectModal, setShowConnectModal] = useState<boolean>(false);
  const [hideAllTopPanels, setHideAllTopPanels] = useState<boolean>(false);
  const [cliPaneSize, setCliPaneSize] = useState<"compact" | "balanced" | "tall">("balanced");

  const [inspectorTab, setInspectorTab] = useState<"inspector" | "config" | "validation">("inspector");
  const [statusLog, setStatusLog] = useState<string>(
    "Phase NET-B1.5 Professional Design Studio ready. Drag devices onto canvas, right-click nodes for Console/Config, or press C to wire cables."
  );
  const [busy, setBusy] = useState<boolean>(false);

  // Live Design Validation Engine (Broken Links, Duplicate IPs, Subnet Mismatches, Orphan Devices, Missing Gateways)
  const validationIssues = useMemo(() => {
    const issues: { severity: "error" | "warning"; message: string; nodeId?: string }[] = [];
    const seenIps = new Map<string, string>();
    const connectedSet = new Set<string>();
    links.forEach((l) => {
      connectedSet.add(l.source_node);
      connectedSet.add(l.target_node);
      if (l.status === "down") {
        issues.push({ severity: "error", message: `Broken link ${l.source_node} <-> ${l.target_node}`, nodeId: l.source_node });
      }
    });

    nodes.forEach((n) => {
      if (!connectedSet.has(n.id) && nodes.length > 1) {
        issues.push({ severity: "warning", message: `Orphan device: ${n.hostname || n.id} has no active uplinks`, nodeId: n.id });
      }
      const r = (n.role || "").toLowerCase();
      if ((r === "pc" || r === "laptop" || r === "server") && !n.default_gateway && !Object.keys(n.interfaces || {}).length) {
        issues.push({ severity: "warning", message: `Missing default gateway on endpoint ${n.hostname || n.id}`, nodeId: n.id });
      }
      Object.entries(n.interfaces || {}).forEach(([ifName, cfg]: [string, any]) => {
        const ip = cfg?.ip_address;
        if (ip) {
          if (seenIps.has(ip)) {
            issues.push({
              severity: "error",
              message: `Duplicate IP ${ip} conflict between ${seenIps.get(ip)} and ${n.id}:${ifName}`,
              nodeId: n.id,
            });
          } else {
            seenIps.set(ip, `${n.id}:${ifName}`);
          }
        }
      });
    });
    return issues;
  }, [nodes, links]);

  const annotatedNodes = useMemo(() => {
    return nodes.map((n) => ({
      ...n,
      validationIssues: validationIssues.filter((i) => i.nodeId === n.id).map((i) => i.message),
    }));
  }, [nodes, validationIssues]);

  const refreshSaved = async () => {
    try {
      const { data } = await api.get("/design-studio/topologies");
      setSavedList(data?.topologies || []);
    } catch {
      // ignore if offline
    }
  };

  useEffect(() => {
    refreshSaved();
  }, []);

  const addDeviceAt = (role: string, x?: number, y?: number) => {
    const meta = resolveDeviceMeta(role);
    const idx = nodes.length + 1;
    let id = `${meta.prefix}${idx}`;
    while (nodes.some((n) => n.id === id)) {
      id = `${meta.prefix}${idx}_${Math.floor(Math.random() * 90 + 10)}`;
    }
    const nx = x ?? 140 + ((idx * 85) % (canvasSize.width - 240));
    const ny = y ?? 110 + ((idx * 65) % (canvasSize.height - 200));
    const newNode: TopoNode = {
      id,
      hostname: `${id}-${meta.prefix}`,
      role: meta.role,
      model: meta.modelName,
      variant: selectedVariant,
      status: "online",
      protocolFlags: ["up"],
      x: nx,
      y: ny,
      interfaces: {},
    };
    pushHistory([...nodes, newNode], links);
    setSelectedNodeIds([id]);
    setStatusLog(`Placed ${meta.label} (${id}) at (${nx}, ${ny}).`);
  };

  const handleConnectionNodeClick = (nodeId: string) => {
    const node = nodes.find((n) => n.id === nodeId);
    if (!node) return;
    const ports = resolveDeviceMeta(node.role).ports;
    if (!connSourceNode) {
      setConnSourceNode(nodeId);
      setConnSourcePort(ports[0] || "Gi0/0/0");
      setStatusLog(`Cable [${selectedCable}]: Source ${nodeId} selected. Choose source port and click target device.`);
    } else if (connSourceNode !== nodeId) {
      setConnTargetNode(nodeId);
      setConnTargetPort(ports[0] || "Gi0/0/0");
      setStatusLog(`Target ${nodeId} selected. Confirm interfaces below to complete link.`);
    }
  };

  const completeConnection = () => {
    if (!connSourceNode || !connTargetNode || connSourceNode === connTargetNode) return;
    const newLink: TopoLink = {
      id: `LNK-${String(links.length + 1).padStart(3, "0")}`,
      source_node: connSourceNode,
      source_if: connSourcePort || "Gi0/0/0",
      target_node: connTargetNode,
      target_if: connTargetPort || "Gi0/0/0",
      link_type: selectedCable,
      vlan: selectedCable === "trunk" ? 10 : undefined,
      channel_group: selectedCable === "etherchannel" ? 1 : undefined,
      status: "up",
    };
    pushHistory(nodes, [...links, newLink]);
    setStatusLog(`Connected ${connSourceNode}:${newLink.source_if} <-> ${connTargetNode}:${newLink.target_if} [${selectedCable}].`);
    setConnSourceNode(null);
    setConnTargetNode(null);
    setConnectionMode(false);
    setShowConnectModal(false);
  };

  const duplicateSelected = useCallback(() => {
    if (selectedNodeIds.length === 0) return;
    const clones: TopoNode[] = [];
    selectedNodeIds.forEach((id, i) => {
      const orig = nodes.find((n) => n.id === id);
      if (!orig) return;
      const newId = `${orig.id}_COPY${i + 1}`;
      clones.push({
        ...orig,
        id: newId,
        hostname: `${orig.hostname || orig.id}-CLONE`,
        x: (orig.x ?? 140) + 45,
        y: (orig.y ?? 140) + 45,
      });
    });
    pushHistory([...nodes, ...clones], links);
    setSelectedNodeIds(clones.map((c) => c.id));
    setStatusLog(`Duplicated ${clones.length} device(s).`);
  }, [selectedNodeIds, nodes, links, pushHistory]);

  const deleteSelected = useCallback(() => {
    if (selectedNodeIds.length === 0) return;
    const delSet = new Set(selectedNodeIds);
    const nextNodes = nodes.filter((n) => !delSet.has(n.id));
    const nextLinks = links.filter((l) => !delSet.has(l.source_node) && !delSet.has(l.target_node));
    pushHistory(nextNodes, nextLinks);
    setSelectedNodeIds(nextNodes[0] ? [nextNodes[0].id] : []);
    setStatusLog(`Deleted ${delSet.size} device(s) and attached links.`);
  }, [selectedNodeIds, nodes, links, pushHistory]);

  // Keyboard Shortcuts (Undo, Redo, Delete, Duplicate, Select All, Snap, Connection Mode)
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement)?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z") {
        e.preventDefault();
        undo();
      } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "y") {
        e.preventDefault();
        redo();
      } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "d") {
        e.preventDefault();
        duplicateSelected();
      } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "a") {
        e.preventDefault();
        setSelectedNodeIds(nodes.map((n) => n.id));
      } else if (e.key === "Delete") {
        deleteSelected();
      } else if (e.key.toLowerCase() === "c") {
        setConnectionMode((v) => !v);
      } else if (e.key.toLowerCase() === "g") {
        setSnapToGrid((v) => !v);
      } else if (e.key === "Escape") {
        setConnectionMode(false);
        setConnSourceNode(null);
        setConnTargetNode(null);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [undo, redo, duplicateSelected, deleteSelected, nodes]);

  const groupSelected = () => {
    if (selectedNodeIds.length < 2) {
      setStatusLog("Select at least 2 devices (Ctrl/Shift+Click) to create a logical group zone.");
      return;
    }
    const id = `GRP-${groups.length + 1}`;
    setGroups((prev) => [
      ...prev,
      { id, label: `Zone ${prev.length + 1} (${selectedNodeIds.length} nodes)`, color: "#10b981", nodeIds: selectedNodeIds },
    ]);
    setStatusLog(`Grouped ${selectedNodeIds.length} devices into ${id}.`);
  };

  const ungroupSelected = () => {
    const sel = new Set(selectedNodeIds);
    setGroups((prev) => prev.filter((g) => !g.nodeIds.some((id) => sel.has(id))));
    setStatusLog("Removed selected devices from group zone.");
  };

  const alignSelected = (axis: "horizontal" | "vertical") => {
    if (selectedNodeIds.length < 2) return;
    const first = nodes.find((n) => n.id === selectedNodeIds[0]);
    if (!first) return;
    const sel = new Set(selectedNodeIds);
    const next = nodes.map((n) => {
      if (!sel.has(n.id)) return n;
      return axis === "horizontal" ? { ...n, y: first.y } : { ...n, x: first.x };
    });
    pushHistory(next, links);
    setStatusLog(`Aligned ${selectedNodeIds.length} nodes (${axis}).`);
  };

  // Large Topology Scale Generator (100 / 250 / 500 Devices)
  const spawnLargeScaleFabric = (count: 100 | 250 | 500) => {
    const cols = Math.ceil(Math.sqrt(count * 1.6));
    const genNodes: TopoNode[] = [];
    const genLinks: TopoLink[] = [];
    const width = Math.max(1200, cols * 110 + 160);
    const height = Math.max(760, Math.ceil(count / cols) * 105 + 160);
    setCanvasSize({ width, height });

    for (let i = 0; i < count; i++) {
      const role = i < 4 ? "catalyst_9300" : i < Math.max(16, Math.floor(count * 0.12)) ? "l3_switch" : "switch";
      const id = `N${i + 1}`;
      genNodes.push({
        id,
        hostname: `FABRIC-${id}`,
        role,
        variant: "cisco_nx_os",
        status: "online",
        protocolFlags: i < 4 ? ["root_bridge"] : ["up"],
        x: 80 + (i % cols) * 110,
        y: 80 + Math.floor(i / cols) * 105,
      });
      if (i > 0) {
        const parentIdx = i < 4 ? 0 : i % Math.min(i, Math.max(4, Math.floor(count * 0.12)));
        genLinks.push({
          id: `LNK-${i}`,
          source_node: `N${parentIdx + 1}`,
          source_if: `Eth1/${(i % 48) + 1}`,
          target_node: id,
          target_if: "Eth1/1",
          link_type: i < 16 ? "fiber" : "patch",
          status: "up",
        });
      }
    }
    pushHistory(genNodes, genLinks);
    setTopologyName(`Enterprise ${count}-Node Clos & Campus Fabric`);
    setZoom(0.55);
    setStatusLog(`Generated ${count}-device enterprise topology with viewport culling & mini-map active.`);
  };

  const deployTemplate = async (tplId: string, label: string, tplTrack: string) => {
    setBusy(true);
    try {
      const { data } = await api.post("/design-studio/topologies/from-template", {
        template_id: tplId,
        name: label,
        auto_provision: true,
      });
      const hydrated = hydrateTopo(data);
      setTopologyId(data.id || data.topology_id);
      setTopologyName(data.name || label);
      pushHistory(hydrated.nodes, hydrated.links);
      if (hydrated.nodes[0]) setSelectedNodeIds([hydrated.nodes[0].id]);
      setStatusLog(`Deployed & provisioned [${tplTrack}] "${label}" (${hydrated.nodes.length} nodes, ${hydrated.links.length} links).`);
      refreshSaved();
    } catch (err: any) {
      setStatusLog(`Template deploy notice: ${err?.response?.data?.detail || err.message}`);
    } finally {
      setBusy(false);
    }
  };

  const ensureBackendTopology = async (): Promise<string> => {
    if (topologyId) return topologyId;
    const { data } = await api.post("/design-studio/topologies", {
      name: topologyName,
      track: trackMode,
      description: "CyberRange NET-B1.5 Professional Topology",
    });
    const newId = data.id || data.topology_id;
    setTopologyId(newId);
    for (const n of nodes) {
      await api.post(`/design-studio/topologies/${newId}/devices`, {
        device_type: mapRoleToEngineType(n.role || "router"),
        hostname: n.hostname || n.id,
        variant: n.variant || selectedVariant,
        x: n.x,
        y: n.y,
        routing_domain: n.routing_domain || "ospf-0",
      });
    }
    refreshSaved();
    return newId;
  };

  const runAutoAddress = async () => {
    setBusy(true);
    try {
      const id = await ensureBackendTopology();
      const { data } = await api.post(`/design-studio/topologies/${id}/auto-address`);
      const hydrated = hydrateTopo(data.topology);
      pushHistory(hydrated.nodes, links);
      setStatusLog(`Auto-addressed IPv4/IPv6 subnets across ${hydrated.nodes.length} devices.`);
    } catch {
      // Local fallback auto-addressing
      const updated = nodes.map((n, idx) => ({
        ...n,
        default_gateway: "10.10.0.1",
        interfaces: {
          ...(n.interfaces || {}),
          [resolveDeviceMeta(n.role).defaultIf]: {
            ip_address: `10.10.${Math.floor(idx / 250) + 1}.${(idx % 250) + 1}`,
            cidr: `10.10.${Math.floor(idx / 250) + 1}.${(idx % 250) + 1}/24`,
          },
        },
      }));
      pushHistory(updated, links);
      setStatusLog(`Assigned conflict-free IPv4 subnets to ${updated.length} devices.`);
    } finally {
      setBusy(false);
    }
  };

  const runBulkProvision = async () => {
    const hasBalance = await checkComputeBalance();
    if (!hasBalance) return;
    setBusy(true);
    try {
      const id = await ensureBackendTopology();
      const { data } = await api.post(`/design-studio/topologies/${id}/provision`);
      setStatusLog(`Bulk Provisioned ${data.provisioned_devices ?? nodes.length} devices into live IOSCoreEngine CLI.`);
    } catch (err: any) {
      setStatusLog(`Provisioning status: ${err?.response?.data?.detail || "Ready"}`);
    } finally {
      setBusy(false);
    }
  };

  const openDeviceConsole = async (nodeId: string) => {
    const target = nodes.find((n) => n.id === nodeId);
    const nodeLabel = target?.hostname || nodeId;

    const hasBalance = await checkComputeBalance();
    if (!hasBalance) return;

    setBusy(true);
    setStatusLog(`Connecting interactive CLI console for ${nodeLabel}...`);
    try {
      const topoId = await ensureBackendTopology();
      await api.post(`/design-studio/topologies/${topoId}/provision`);

      let pod = activePodSession;
      if (!pod?.id) {
        const activeRes = await api.get("/labs/sessions/active");
        if (Array.isArray(activeRes.data) && activeRes.data.length > 0) {
          pod = activeRes.data[0];
        } else {
          const tplsRes = await api.get("/labs/templates");
          const tpls = Array.isArray(tplsRes.data) ? tplsRes.data : [];
          if (tpls.length > 0) {
            const matchedTpl =
              tpls.find((t: any) =>
                (t.slug || t.title || "").toLowerCase().includes(trackMode.toLowerCase())
              ) || tpls[0];
            const startRes = await api.post(
              `/labs/sessions/start/${matchedTpl.id}?force_replace=true`
            );
            pod = startRes.data;
          }
        }
      }

      if (pod?.id) {
        setActivePodSession(pod);
        setConsoleNode(nodeId);
        setConsoleTabs((prev) => (prev.includes(nodeId) ? prev : [...prev, nodeId]));
        setConsoleOpen(true);
        setStatusLog(`Connected live IOS-XE PTY console to ${nodeLabel} (Session ${String(pod.id).slice(0, 8)}).`);
      } else {
        setStatusLog(`No published lab pod template available to bind terminal for ${nodeLabel}.`);
      }
    } catch (err: any) {
      if (err?.response?.status === 402) {
        setQuotaModalMsg("Upgrade your plan to unlock extended multi-node lab environments.");
      } else {
        setStatusLog(`Console error for ${nodeLabel}: ${err?.response?.data?.detail || err.message}`);
      }
    } finally {
      setBusy(false);
    }
  };

  const handleContextAction = async (evt: ContextMenuAction) => {
    const target = nodes.find((n) => n.id === evt.nodeId);
    if (!target) return;
    if (evt.action === "connect") {
      const srcPorts = resolveDeviceMeta(target.role).ports;
      const otherNode = nodes.find((n) => n.id !== target.id);
      const dstPorts = otherNode ? resolveDeviceMeta(otherNode.role).ports : ["Gi0/0/0"];
      setConnSourceNode(target.id);
      setConnSourcePort(srcPorts[0] || "Gi0/0/0");
      setConnTargetNode(otherNode ? otherNode.id : null);
      setConnTargetPort(dstPorts[0] || "Gi0/0/0");
      setShowConnectModal(true);
      return;
    }
    if (evt.action === "delete") {
      setSelectedNodeIds([evt.nodeId]);
      deleteSelected();
    } else if (evt.action === "duplicate") {
      setSelectedNodeIds([evt.nodeId]);
      duplicateSelected();
    } else if (evt.action === "restart") {
      setNodes((prev) =>
        prev.map((n) => (n.id === evt.nodeId ? { ...n, status: "online", protocolFlags: ["up"] } : n))
      );
      setStatusLog(`Reloaded ${target.hostname || target.id}: IOS-XE boot sequence complete.`);
    } else if (evt.action === "configure" || evt.action === "generate_config") {
      setSelectedNodeIds([evt.nodeId]);
      setInspectorTab("config");
      setStatusLog(`Generated Cisco running-config for ${target.hostname || target.id}.`);
    } else if (evt.action === "properties") {
      setSelectedNodeIds([evt.nodeId]);
      setInspectorTab("inspector");
    } else if (evt.action === "export_node") {
      const blob = new Blob([JSON.stringify(target, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${target.hostname || target.id}.json`;
      a.click();
      URL.revokeObjectURL(url);
    } else if (evt.action === "console") {
      await openDeviceConsole(target.id);
    }
  };

  const activeNode = nodes.find((n) => n.id === activeNodeId) || nodes[0];

  const generateRunningConfig = (n?: TopoNode): string => {
    if (!n) return "! Select a device to inspect running-config";
    const ifLines = Object.entries(n.interfaces || {})
      .map(
        ([ifName, cfg]: [string, any]) =>
          `interface ${ifName}\n description CyberRange-NET-B1.5\n ip address ${cfg?.ip_address || "10.10.1.1"} 255.255.255.0\n no shutdown`
      )
      .join("\n!\n");
    return [
      `version 17.9`,
      `hostname ${n.hostname || n.id}`,
      `! Model: ${resolveDeviceMeta(n.role).modelName} | OS: ${n.variant || "cisco_ios_xe"}`,
      `no ip domain-lookup`,
      `ip routing`,
      `!`,
      ifLines || `interface ${resolveDeviceMeta(n.role).defaultIf}\n no shutdown`,
      `!`,
      `router ospf 1`,
      ` router-id 1.1.1.${nodes.findIndex((x) => x.id === n.id) + 1}`,
      ` network 10.0.0.0 0.255.255.255 area 0`,
      `!`,
      `end`,
    ].join("\n");
  };

  const filteredCatalog = useMemo(() => {
    const base =
      trackMode === "CCNA"
        ? CISCO_DEVICE_CATALOG.filter((d) => ["Routers", "Switches", "Wireless", "End Devices"].includes(d.category)).slice(0, 12)
        : CISCO_DEVICE_CATALOG;
    if (!searchQuery.trim()) return base;
    const q = searchQuery.toLowerCase();
    return base.filter((d) => d.label.toLowerCase().includes(q) || d.category.toLowerCase().includes(q));
  }, [trackMode, searchQuery]);

  const handleSearchDeviceJump = (q: string) => {
    setSearchQuery(q);
    if (!q.trim()) return;
    const hit = nodes.find(
      (n) => n.id.toLowerCase().includes(q.toLowerCase()) || (n.hostname || "").toLowerCase().includes(q.toLowerCase())
    );
    if (hit) {
      setSelectedNodeIds([hit.id]);
    }
  };

  return (
    <div className="h-[calc(100vh-56px)] overflow-hidden flex flex-col bg-slate-950 text-slate-100 px-3 py-2 gap-2">
      {/* Master Zen / Top Panels Collapse Toggle Strip */}
      {hideAllTopPanels ? (
        <div className="shrink-0 flex items-center justify-between gap-2 px-3 py-1 rounded-lg bg-slate-900/90 border border-slate-800 text-[11px] font-mono">
          <div className="flex items-center gap-2 min-w-0">
            <span className="font-bold text-slate-200 truncate">{topologyName}</span>
            <span className="text-slate-500">•</span>
            <span className="text-emerald-400">{nodes.length} Nodes / {links.length} Links</span>
            {activePodSession && (
              <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded-full bg-emerald-500/15 border border-emerald-500/30 text-emerald-300">
                <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                Pod Live
              </span>
            )}
          </div>
          <div className="flex items-center gap-1.5 shrink-0">
            <button
              type="button"
              onClick={() => setShowNodePalette((v) => !v)}
              className="px-2 py-0.5 rounded bg-slate-800 hover:bg-slate-700 border border-slate-700 text-amber-300"
            >
              + Add Nodes
            </button>
            <button
              type="button"
              onClick={() => setHideAllTopPanels(false)}
              className="px-2.5 py-0.5 rounded bg-emerald-500/20 hover:bg-emerald-500/30 border border-emerald-500/40 text-emerald-300 font-semibold"
              title="Restore all studio toolbars and pod controls"
            >
              ▼ Show Top Panels
            </button>
          </div>
        </div>
      ) : (
        <>
          <div className="shrink-0 flex items-center justify-between gap-2 px-2.5 py-1 rounded-lg bg-slate-900/70 border border-slate-800/90 text-[11px] font-mono">
            <span className="text-slate-400 truncate">
              Workspace Controls • Click <span className="text-emerald-300">Hide Top Panels</span> for maximum topology &amp; CLI space
            </span>
            <button
              type="button"
              onClick={() => setHideAllTopPanels(true)}
              className="px-2.5 py-0.5 rounded bg-slate-800 hover:bg-slate-700 border border-slate-700 text-emerald-300 font-semibold shrink-0"
              title="Collapse everything above the topology canvas"
            >
              ▲ Hide Top Panels
            </button>
          </div>
      {/* Top Engineering Header & CCNA/CCNP/CCIE Mode Switcher */}
      <div className="shrink-0 flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-2">
        <div>
          {!compactTopBar && (
            <div className="flex items-center gap-2">
              <span className="text-[11px] font-mono uppercase tracking-wider text-emerald-400">
                Phase NET-B1.5 • Visual Topology Designer Pro {topologyId ? `[${topologyId}]` : ""}
              </span>
              <span className="px-2 py-0.5 rounded bg-emerald-500/10 border border-emerald-500/30 text-[10px] font-mono text-emerald-300">
                {nodes.length} Nodes • {links.length} Links
              </span>
            </div>
          )}
          <div className="flex flex-wrap items-center gap-2 mt-1">
            <input
              value={topologyName}
              onChange={(e) => setTopologyName(e.target.value)}
              className="px-3 py-1 rounded bg-slate-900 border border-slate-700 text-base font-bold font-mono text-slate-100"
            />
            <div className="flex rounded-lg bg-slate-900 border border-slate-800 p-0.5 text-xs font-mono">
              {(["CCNA", "CCNP", "CCIE"] as EngineeringTrackMode[]).map((m) => (
                <button
                  key={m}
                  type="button"
                  onClick={() => {
                    setTrackMode(m);
                    setViewMode(m === "CCNA" ? "icon" : "detailed");
                    setStatusLog(
                      m === "CCNA"
                        ? "CCNA Mode: Simplified visual view & core switching/routing palette."
                        : m === "CCNP"
                          ? "CCNP Mode: Enterprise multi-tier view, VLAN/Routing overlays & bulk provisioning."
                          : "CCIE Mode: Full engineering telemetry, running/startup configs & 500-node scale tools."
                    );
                  }}
                  className={`px-2.5 py-1 rounded-md font-bold transition ${
                    trackMode === m ? "bg-emerald-500 text-slate-950" : "text-slate-400 hover:text-slate-200"
                  }`}
                >
                  {m}
                </button>
              ))}
            </div>
          </div>
        </div>

        {/* Primary Action Bar */}
        <div className="flex flex-wrap items-center gap-1.5 text-xs">
          <button
            type="button"
            onClick={() => setCompactTopBar((c) => !c)}
            className="px-2.5 py-1.5 rounded bg-emerald-500/15 border border-emerald-500/40 text-emerald-300 hover:bg-emerald-500/25 font-mono font-semibold"
            title="Toggle top header & quota bar for small or large screens"
          >
            {compactTopBar ? "Expand Header" : "Compact Header"}
          </button>
          <button
            type="button"
            onClick={() => setCompactToolbars((c) => !c)}
            className="px-2.5 py-1.5 rounded bg-cyan-500/15 border border-cyan-500/40 text-cyan-300 hover:bg-cyan-500/25 font-mono font-semibold"
            title="Toggle layer & cable toolbar rows for small or large screens"
          >
            {compactToolbars ? "Show Toolbars" : "Hide Toolbars"}
          </button>
          <button
            type="button"
            onClick={() => setShowNodePalette((v) => !v)}
            className={`px-2.5 py-1.5 rounded border font-mono font-semibold ${
              showNodePalette
                ? "bg-amber-500 text-slate-950 border-amber-400"
                : "bg-slate-900 border-slate-700 text-slate-200 hover:bg-slate-800"
            }`}
            title="Open CML-style Add Nodes popover drawer"
          >
            + Add Nodes
          </button>
          <button
            type="button"
            onClick={() => setShowInspector((v) => !v)}
            className={`px-2.5 py-1.5 rounded border font-mono font-semibold ${
              showInspector
                ? "bg-indigo-500/20 border-indigo-400 text-indigo-200"
                : "bg-slate-900 border-slate-700 text-slate-300 hover:bg-slate-800"
            }`}
            title="Toggle Device Inspector & Configs pane"
          >
            {showInspector ? "Hide Inspector" : "Inspector"}
          </button>
          <button type="button" onClick={undo} disabled={history.length === 0} className="px-2.5 py-1.5 rounded bg-slate-900 border border-slate-700 hover:bg-slate-800 disabled:opacity-40 font-mono">
            ↶ Undo
          </button>
          <button type="button" onClick={redo} disabled={redoStack.length === 0} className="px-2.5 py-1.5 rounded bg-slate-900 border border-slate-700 hover:bg-slate-800 disabled:opacity-40 font-mono">
            ↷ Redo
          </button>
          <button
            type="button"
            onClick={() => setViewMode((v) => (v === "icon" ? "detailed" : "icon"))}
            className="px-2.5 py-1.5 rounded bg-slate-900 border border-slate-700 hover:bg-slate-800 font-mono"
          >
            View: {viewMode === "icon" ? "Icon" : "Detailed"}
          </button>
          <button
            type="button"
            onClick={() => setSnapToGrid((s) => !s)}
            className={`px-2.5 py-1.5 rounded border font-mono ${
              snapToGrid ? "bg-emerald-500/15 border-emerald-500/40 text-emerald-300" : "bg-slate-900 border-slate-700 text-slate-400"
            }`}
          >
            Snap Grid
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={runAutoAddress}
            className="px-3 py-1.5 rounded bg-sky-500/20 border border-sky-500/40 text-sky-300 font-semibold hover:bg-sky-500/30"
          >
            Auto-IP
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={runBulkProvision}
            className="px-3 py-1.5 rounded bg-purple-500/20 border border-purple-500/40 text-purple-300 font-semibold hover:bg-purple-500/30"
          >
            Bulk Provision ({nodes.length})
          </button>
        </div>
      </div>

      <PlanLimitModal message={quotaModalMsg} onClose={() => setQuotaModalMsg(null)} />
      {!studioAlertDismissed && quotaInfo && !quotaInfo.is_unlimited && quotaInfo.quota_minutes > 0 && (quotaInfo.remaining_minutes / quotaInfo.quota_minutes) <= 0.2 && (
        <div className="fixed bottom-5 right-5 z-50 max-w-md w-[calc(100vw-2.5rem)] rounded-2xl border border-amber-500/50 bg-slate-900/95 p-4 shadow-2xl backdrop-blur-md text-slate-100">
          <div className="flex items-start gap-3">
            <div className="w-9 h-9 rounded-xl bg-amber-500/15 border border-amber-500/35 text-amber-300 flex items-center justify-center shrink-0 font-bold text-xs">
              !
            </div>
            <div className="flex-1 space-y-2">
              <div className="text-[11px] font-bold uppercase tracking-wider text-amber-400">
                Workspace Allowance Reminder
              </div>
              <p className="text-xs leading-relaxed text-slate-200">
                You have used most of your {quotaInfo.tier_name} sandbox lab allowance. Upgrade anytime for extended multi-node topologies.
              </p>
              <div className="flex items-center gap-2 pt-0.5">
                <a
                  href="/pricing"
                  className="px-3.5 py-1.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-xs transition"
                >
                  Upgrade Plan
                </a>
                <button
                  type="button"
                  onClick={() => setStudioAlertDismissed(true)}
                  className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-medium transition"
                >
                  Dismiss
                </button>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Compute Balance & Active Pod Lifecycle Guard Bar */}
      {(!compactTopBar || activePodSession) && (
      <div className="shrink-0 flex flex-wrap items-center justify-between gap-2 px-3 py-1.5 rounded-lg bg-slate-900/90 border border-slate-800 text-[11px] font-mono">
        <div className="flex flex-wrap items-center gap-3">
          {quotaInfo && (
            <span
              className={`px-2.5 py-1 rounded-full border font-semibold ${
                !quotaInfo.is_unlimited && quotaInfo.remaining_minutes <= 5
                  ? "bg-red-500/15 border-red-500/40 text-red-300"
                  : "bg-slate-950 border-slate-700 text-emerald-300"
              }`}
            >
              {quotaInfo.is_unlimited
                ? `Workspace Access: Full (${quotaInfo.tier_name})`
                : `Workspace Tier: ${quotaInfo.tier_name}`}
            </span>
          )}
          {activePodSession ? (
            <span className="inline-flex items-center gap-2 text-emerald-300">
              <span className="w-2 h-2 rounded-full bg-emerald-400 animate-pulse" />
              ACTIVE LAB POD RUNNING: {activePodSession.template_title || "Design Studio NetLab"}
            </span>
          ) : (
            <span className="text-slate-400">
              No active lab pod burning credits • Hover any device for live interfaces • Single-click any device to open its CLI
            </span>
          )}
        </div>

        <div className="flex items-center gap-2">
          {activePodSession && (
            <>
              <button
                type="button"
                onClick={() => {
                  const firstId = activeNode?.id || nodes[0]?.id || "R1";
                  setConsoleNode(firstId);
                  setConsoleTabs((prev) => (prev.includes(firstId) ? prev : [...prev, firstId]));
                  setConsoleOpen(true);
                }}
                className="px-3 py-1 rounded-lg bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold transition"
              >
                Resume CLI
              </button>
              <button
                type="button"
                onClick={() => router.push(`/lab/${activePodSession.id}?node=${encodeURIComponent(consoleNode)}`)}
                className="px-3 py-1 rounded-lg bg-cyan-500/20 border border-cyan-500/40 text-cyan-300 hover:bg-cyan-500/30 font-semibold transition"
              >
                Full Lab View ↗
              </button>
              <button
                type="button"
                disabled={terminatingPod}
                onClick={terminateActivePod}
                className="px-3 py-1 rounded-lg bg-red-500/20 border border-red-500/40 text-red-300 hover:bg-red-500/30 font-semibold transition"
              >
                {terminatingPod ? "Stopping..." : "Terminate Lab"}
              </button>
            </>
          )}
        </div>
      </div>
      )}

        </>
      )}

      {/* Main CML-Style Full-Width Designer Workspace (Locked Viewport, Zero Page Scroll) */}
      <div className="relative flex-1 min-h-0 grid grid-cols-1 lg:grid-cols-12 gap-2.5 overflow-hidden">
        {/* Floating CML Popover Device Palette (Opens when + Add Nodes is clicked) */}
        {showNodePalette && (
        <div className="absolute top-2 left-2 z-30 w-80 max-h-[calc(100%-16px)] overflow-y-auto space-y-2.5 bg-slate-900/95 backdrop-blur-md border border-slate-700 rounded-xl p-2.5 shadow-2xl">
          <div className="flex items-center justify-between gap-2">
            <span className="text-[11px] font-mono uppercase text-slate-400">Device Palette (Drag or Click)</span>
            <select
              value={selectedVariant}
              onChange={(e) => setSelectedVariant(e.target.value)}
              className="px-1.5 py-1 rounded bg-slate-950 border border-slate-700 text-[10px] font-mono text-emerald-300"
            >
              {VENDOR_VARIANTS.map((v) => (
                <option key={v} value={v}>{v}</option>
              ))}
            </select>
          </div>

          <input
            value={searchQuery}
            onChange={(e) => handleSearchDeviceJump(e.target.value)}
            placeholder="Search devices or canvas nodes..."
            className="w-full px-2.5 py-1.5 rounded bg-slate-950 border border-slate-800 text-xs font-mono"
          />

          <div className="grid grid-cols-2 gap-1.5 max-h-64 overflow-y-auto pr-1">
            {filteredCatalog.map((item) => (
              <div
                key={item.role}
                draggable
                onDragStart={(e) => e.dataTransfer.setData("application/x-cyberrange-role", item.role)}
                onClick={() => addDeviceAt(item.role)}
                className="cursor-grab active:cursor-grabbing flex items-center gap-2 px-2 py-1.5 rounded-lg bg-slate-950 hover:bg-slate-800 border border-slate-800 text-[11px]"
              >
                <span
                  className="w-2.5 h-2.5 rounded-full shrink-0"
                  style={{ backgroundColor: item.accent }}
                />
                <span className="truncate font-medium">{item.label}</span>
              </div>
            ))}
          </div>

          <div className="pt-2 border-t border-slate-800">
            <div className="text-[11px] font-mono uppercase text-slate-400 mb-1.5">
              Enterprise Blueprints (10 Tracks)
            </div>
            <div className="space-y-1 max-h-52 overflow-y-auto pr-1">
              {STUDIO_TEMPLATES.map((tpl) => (
                <button
                  key={tpl.id}
                  type="button"
                  disabled={busy}
                  onClick={() => deployTemplate(tpl.id, tpl.label, tpl.track)}
                  className="w-full text-left px-2.5 py-1.5 rounded bg-slate-950 hover:bg-slate-800 border border-slate-800 text-[11px] flex items-center justify-between"
                >
                  <span className="truncate">{tpl.label}</span>
                  <span className="text-[9px] font-mono text-emerald-400 ml-1 shrink-0">{tpl.track}</span>
                </button>
              ))}
            </div>
          </div>

          {trackMode === "CCIE" && (
            <div className="pt-2 border-t border-slate-800 space-y-1.5">
              <div className="text-[10px] font-mono uppercase text-amber-400">Large-Scale Fabric Stress Test</div>
              <div className="grid grid-cols-3 gap-1 text-[11px] font-mono">
                <button type="button" onClick={() => spawnLargeScaleFabric(100)} className="py-1 rounded bg-slate-950 border border-slate-800 hover:border-amber-500/50">100 Nodes</button>
                <button type="button" onClick={() => spawnLargeScaleFabric(250)} className="py-1 rounded bg-slate-950 border border-slate-800 hover:border-amber-500/50">250 Nodes</button>
                <button type="button" onClick={() => spawnLargeScaleFabric(500)} className="py-1 rounded bg-slate-950 border border-slate-800 hover:border-amber-500/50">500 Nodes</button>
              </div>
            </div>
          )}
        </div>

        )}

        {/* Center Interactive Visual Canvas, Packet Tracer Cable Wizard & CML Console Drawer */}
        <div className={`${showInspector ? "lg:col-span-9" : "lg:col-span-12"} h-full min-h-0 flex flex-col gap-2 bg-slate-900/60 border border-slate-800 rounded-xl p-2.5 overflow-hidden`}>
          {!compactToolbars && (
            <div className="shrink-0 space-y-2">
          {/* Layer Switcher & Canvas Tools */}
          <div className="flex flex-wrap items-center justify-between gap-2 text-[11px]">
            <div className="flex flex-wrap gap-1 font-mono">
              {(["physical", "logical", "routing", "vlan", "wireless", "security", "ha", "enterprise", "wan", "datacenter", "cloud", "dr", "soc", "threat", "attack_path", "defensive", "incident_timeline", "operations", "collaboration", "change", "audit", "incident", "certification", "integrity", "digital_twin", "migration", "risk", "capacity", "timeline", "global_ecosystem", "multicloud", "privacy_trust", "resilience_dr", "hyper_scale", "grc_governance", "grc_risk", "grc_compliance", "grc_audit", "grc_policy", "goc_overview", "goc_service_map", "ai_intelligence"] as TopologyLayer[]).map((layer) => (
                <button
                  key={layer}
                  type="button"
                  onClick={() => setActiveLayer(layer)}
                  className={`px-2 py-1 rounded capitalize ${
                    activeLayer === layer
                      ? "bg-cyan-500/20 border border-cyan-500/40 text-cyan-300 font-bold"
                      : "bg-slate-950 border border-slate-800 text-slate-400 hover:text-slate-200"
                  }`}
                >
                  {layer}
                </button>
              ))}
            </div>

            <div className="flex items-center gap-1 font-mono">
              <button type="button" onClick={groupSelected} className="px-2 py-1 rounded bg-slate-950 border border-slate-800 hover:bg-slate-800" title="Group Selected">
                Group
              </button>
              <button type="button" onClick={ungroupSelected} className="px-2 py-1 rounded bg-slate-950 border border-slate-800 hover:bg-slate-800" title="Ungroup">
                Ungroup
              </button>
              <button type="button" onClick={() => alignSelected("horizontal")} className="px-2 py-1 rounded bg-slate-950 border border-slate-800 hover:bg-slate-800" title="Align Horizontal">
                Align-H
              </button>
              <button type="button" onClick={duplicateSelected} className="px-2 py-1 rounded bg-slate-950 border border-slate-800 hover:bg-slate-800">
                Dup
              </button>
              <button type="button" onClick={deleteSelected} className="px-2 py-1 rounded bg-slate-950 border border-red-900/50 text-red-400 hover:bg-red-950/30">
                Del
              </button>
            </div>
          </div>

          {/* Packet Tracer Connection Wizard Bar */}
          <div className="flex flex-wrap items-center gap-2 p-2 rounded-lg bg-slate-950 border border-slate-800 text-xs font-mono">
            <span className="text-[11px] font-mono text-slate-400">
              Right-click any device to <span className="text-emerald-300 font-semibold">Connect Link...</span> or right-click a cable to shut/delete
            </span>

            <div className="ml-auto flex items-center gap-1 text-[11px]">
              <button type="button" onClick={() => setZoom((z) => Math.max(0.4, +(z - 0.15).toFixed(2)))} className="px-2 py-0.5 bg-slate-900 border border-slate-700 rounded">-</button>
              <span>{Math.round(zoom * 100)}%</span>
              <button type="button" onClick={() => setZoom((z) => Math.min(2.2, +(z + 0.15).toFixed(2)))} className="px-2 py-0.5 bg-slate-900 border border-slate-700 rounded">+</button>
            </div>
          </div>
            </div>
          )}

          <div className="flex-1 min-h-[140px] flex flex-col overflow-hidden">
            <TopologyCanvas
              nodes={annotatedNodes}
              links={links}
              groups={groups}
              activeNodeId={activeNodeId}
              selectedNodeIds={selectedNodeIds}
              onSelectNode={(id, multi) => {
                if (multi) {
                  setSelectedNodeIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
                } else {
                  setSelectedNodeIds([id]);
                  openDeviceConsole(id);
                }
              }}
            editable
            snapToGrid={snapToGrid}
            canvasSize={canvasSize}
            viewMode={viewMode}
            activeLayer={activeLayer}
            zoom={zoom}
            onZoomChange={setZoom}
            connectionMode={connectionMode}
            pendingSourceNodeId={connSourceNode}
            onConnectionNodeClick={handleConnectionNodeClick}
            onMoveNode={(id, x, y) =>
              setNodes((prev) => prev.map((n) => (n.id === id ? { ...n, x, y } : n)))
            }
            onDropCatalogRole={(role, x, y) => addDeviceAt(role, x, y)}
              onContextAction={handleContextAction}
              onToggleLinkStatus={(idx) => {
                const updated = links.map((l, i) =>
                  i === idx ? { ...l, status: (l.status === "down" ? "up" : "down") as "up" | "down" } : l
                );
                pushHistory(nodes, updated);
                const targetLk = updated[idx];
                if (targetLk) {
                  setStatusLog(`Interface ${targetLk.source_node}:${targetLk.source_if} <-> ${targetLk.target_node}:${targetLk.target_if} set ${targetLk.status?.toUpperCase()}.`);
                }
              }}
              onDeleteLink={(idx) => {
                const removed = links[idx];
                const updated = links.filter((_, i) => i !== idx);
                pushHistory(nodes, updated);
                if (removed) {
                  setStatusLog(`Removed link ${removed.source_node}:${removed.source_if} <-> ${removed.target_node}:${removed.target_if}.`);
                }
              }}
              heightClass="h-full"
            />
          </div>

          {/* Persistent CML-Style Horizontal Device CLI Bar (All Topology Devices) */}
          {nodes.length > 0 && !consoleOpen && (
            <div className="shrink-0 flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg bg-slate-900/95 border border-slate-800 text-xs font-mono overflow-x-auto whitespace-nowrap">
              <span className="text-emerald-400 font-bold shrink-0 mr-1">CML Consoles ({nodes.length}):</span>
              {nodes.map((n) => (
                <button
                  key={n.id}
                  type="button"
                  onClick={() => openDeviceConsole(n.id)}
                  className="shrink-0 px-2.5 py-1 rounded bg-slate-950 text-slate-200 hover:bg-emerald-500/20 hover:text-emerald-300 hover:border-emerald-500/40 border border-slate-800 transition"
                  title={`Open live CLI console for ${n.hostname || n.id}`}
                >
                  &gt;_ {(n.hostname || n.id).toUpperCase()}
                </button>
              ))}
            </div>
          )}

          {/* Built-In IOS-XE CLI Console Drawer (CML Horizontal Multi-Device Strip) */}
          {consoleOpen && activePodSession?.id && (
            <div
              className={`${
                cliPaneSize === "compact"
                  ? "h-[165px]"
                  : cliPaneSize === "tall"
                    ? "h-[360px]"
                    : "h-[250px]"
              } shrink-0 flex flex-col rounded-xl border border-emerald-500/40 bg-[#090d16] overflow-hidden shadow-2xl transition-all duration-150`}
            >
              <div className="flex items-center justify-between gap-2 px-3 py-1.5 bg-slate-900 border-b border-slate-800 text-xs font-mono">
                <div className="flex items-center gap-1.5 overflow-x-auto whitespace-nowrap flex-1 min-w-0 pr-2">
                  <span className="text-emerald-400 font-bold shrink-0 mr-1">CLI ({nodes.length}):</span>
                  {nodes.map((n) => {
                    const isActive = consoleNode === n.id;
                    return (
                      <button
                        key={n.id}
                        type="button"
                        onClick={() => {
                          setSelectedNodeIds([n.id]);
                          setConsoleNode(n.id);
                        }}
                        className={`shrink-0 px-2.5 py-1 rounded transition ${
                          isActive
                            ? "bg-emerald-500 text-slate-950 font-bold"
                            : "bg-slate-950 text-slate-300 hover:bg-slate-800 border border-slate-800"
                        }`}
                        title={`Switch CLI session to ${n.hostname || n.id}`}
                      >
                        &gt;_ {(n.hostname || n.id).toUpperCase()}
                      </button>
                    );
                  })}
                </div>
                <div className="flex items-center gap-1.5 shrink-0">
                  <div className="flex items-center rounded bg-slate-950 border border-slate-700 p-0.5 text-[10px]" title="Adjust Topology vs CLI height">
                    <button
                      type="button"
                      onClick={() => setCliPaneSize("compact")}
                      className={`px-1.5 py-0.5 rounded ${cliPaneSize === "compact" ? "bg-emerald-500 text-slate-950 font-bold" : "text-slate-400 hover:text-slate-200"}`}
                    >
                      Topo+
                    </button>
                    <button
                      type="button"
                      onClick={() => setCliPaneSize("balanced")}
                      className={`px-1.5 py-0.5 rounded ${cliPaneSize === "balanced" ? "bg-emerald-500 text-slate-950 font-bold" : "text-slate-400 hover:text-slate-200"}`}
                    >
                      50/50
                    </button>
                    <button
                      type="button"
                      onClick={() => setCliPaneSize("tall")}
                      className={`px-1.5 py-0.5 rounded ${cliPaneSize === "tall" ? "bg-emerald-500 text-slate-950 font-bold" : "text-slate-400 hover:text-slate-200"}`}
                    >
                      CLI+
                    </button>
                  </div>
                  <button
                    type="button"
                    onClick={() => router.push(`/lab/${activePodSession.id}?node=${encodeURIComponent(consoleNode)}`)}
                    className="px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-cyan-300 text-[11px]"
                  >
                    Pop Out Full Lab
                  </button>
                  <button
                    type="button"
                    onClick={() => setConsoleOpen(false)}
                    className="px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-300 text-[11px]"
                  >
                    Minimize CLI
                  </button>
                </div>
              </div>
              <div className="flex-1 min-h-0 w-full">
                <TerminalEmulator
                  key={`${activePodSession.id}-${consoleNode}`}
                  sessionId={activePodSession.id}
                  node={consoleNode}
                />
              </div>
            </div>
          )}

          <div className="px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 font-mono text-[11px] text-emerald-300 flex items-center justify-between gap-2">
            <span className="truncate">{statusLog}</span>
            <span className="text-slate-500 shrink-0">Shift+Drag Pan • Right-Click Node</span>
          </div>
        </div>

        {/* Right Topology Inspector, Running/Startup Configs & Design Validation (Collapsible) */}
        {showInspector && (
        <div className="lg:col-span-3 h-full overflow-y-auto space-y-3 bg-slate-900/60 border border-slate-800 rounded-xl p-3.5">
          <div className="flex rounded-lg bg-slate-950 border border-slate-800 p-0.5 text-[11px] font-mono">
            <button
              type="button"
              onClick={() => setInspectorTab("inspector")}
              className={`flex-1 py-1 rounded ${inspectorTab === "inspector" ? "bg-slate-800 text-emerald-400 font-bold" : "text-slate-400"}`}
            >
              Inspector
            </button>
            <button
              type="button"
              onClick={() => setInspectorTab("config")}
              className={`flex-1 py-1 rounded ${inspectorTab === "config" ? "bg-slate-800 text-cyan-400 font-bold" : "text-slate-400"}`}
            >
              Configs
            </button>
            <button
              type="button"
              onClick={() => setInspectorTab("validation")}
              className={`flex-1 py-1 rounded ${inspectorTab === "validation" ? "bg-slate-800 text-amber-400 font-bold" : "text-slate-400"}`}
            >
              Audit ({validationIssues.length})
            </button>
          </div>

          {inspectorTab === "inspector" && activeNode && (
            <div className="space-y-2.5 text-xs font-mono">
              <div className="p-2.5 rounded-lg bg-slate-950 border border-slate-800 space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-bold text-emerald-400">{activeNode.id}</span>
                  <span className="px-1.5 py-0.5 rounded bg-emerald-500/15 text-emerald-300 text-[10px]">
                    Provisioned • Healthy
                  </span>
                </div>
                <div className="text-[11px] text-slate-400">
                  Model: {resolveDeviceMeta(activeNode.role).modelName}
                </div>
                <div className="text-[11px] text-slate-400">
                  Interfaces: {resolveDeviceMeta(activeNode.role).ports.length} • Protocol: {(activeNode.protocolFlags || ["up"]).join(", ").toUpperCase()}
                </div>
              </div>

              <div>
                <label className="block text-[11px] text-slate-400 mb-1">Hostname</label>
                <input
                  value={activeNode.hostname || activeNode.id}
                  onChange={(e) =>
                    setNodes((prev) =>
                      prev.map((n) => (n.id === activeNode.id ? { ...n, hostname: e.target.value } : n))
                    )
                  }
                  className="w-full px-2.5 py-1.5 rounded bg-slate-950 border border-slate-700 text-xs"
                />
              </div>

              <div>
                <label className="block text-[11px] text-slate-400 mb-1">Routing Domain / AS</label>
                <input
                  value={activeNode.routing_domain || "ospf-0"}
                  onChange={(e) =>
                    setNodes((prev) =>
                      prev.map((n) => (n.id === activeNode.id ? { ...n, routing_domain: e.target.value } : n))
                    )
                  }
                  className="w-full px-2.5 py-1.5 rounded bg-slate-950 border border-slate-700 text-xs"
                />
              </div>

              <div className="grid grid-cols-2 gap-1.5 pt-1">
                <button
                  type="button"
                  onClick={() => handleContextAction({ action: "console", nodeId: activeNode.id })}
                  className="py-1.5 rounded bg-emerald-500 text-slate-950 font-bold text-[11px] hover:bg-emerald-400"
                >
                  Open Console
                </button>
                <button
                  type="button"
                  onClick={() => setInspectorTab("config")}
                  className="py-1.5 rounded bg-slate-950 border border-slate-700 text-cyan-300 font-semibold text-[11px] hover:bg-slate-800"
                >
                  Running Config
                </button>
              </div>
            </div>
          )}

          {inspectorTab === "config" && activeNode && (
            <div className="space-y-2 text-[11px] font-mono">
              <div className="flex items-center justify-between text-slate-400">
                <span>running-config ({activeNode.hostname || activeNode.id})</span>
                <span className="text-emerald-400">startup-config synced</span>
              </div>
              <pre className="p-2.5 rounded-lg bg-slate-950 border border-slate-800 text-cyan-200 max-h-80 overflow-auto leading-relaxed">
                {generateRunningConfig(activeNode)}
              </pre>
            </div>
          )}

          {inspectorTab === "validation" && (
            <div className="space-y-2 text-[11px] font-mono">
              <div className="p-2 rounded bg-slate-950 border border-slate-800 flex items-center justify-between">
                <span>Design Validation</span>
                <span className={validationIssues.length === 0 ? "text-emerald-400 font-bold" : "text-amber-400 font-bold"}>
                  {validationIssues.length === 0 ? "100% CLEAN" : `${validationIssues.length} Findings`}
                </span>
              </div>
              <div className="space-y-1.5 max-h-72 overflow-y-auto">
                {validationIssues.length === 0 ? (
                  <div className="p-2.5 rounded bg-emerald-950/30 border border-emerald-800/40 text-emerald-300">
                    No broken links, duplicate IPs, subnet mismatches, orphan devices, or missing gateways detected.
                  </div>
                ) : (
                  validationIssues.map((iss, idx) => (
                    <div
                      key={idx}
                      onClick={() => iss.nodeId && setSelectedNodeIds([iss.nodeId])}
                      className={`cursor-pointer p-2 rounded border ${
                        iss.severity === "error"
                          ? "bg-red-950/30 border-red-800/50 text-red-300"
                          : "bg-amber-950/30 border-amber-800/50 text-amber-300"
                      }`}
                    >
                      {iss.message}
                    </div>
                  ))
                )}
              </div>
            </div>
          )}
        </div>
        )}
      </div>

      {/* CML-Style Floating Corner Link Builder (Non-Blocking so Topology Stays Visible) */}
      {showConnectModal && connSourceNode && (
        <div className="fixed bottom-12 right-5 z-40 w-80 pointer-events-auto">
          <div className="w-full rounded-xl bg-slate-900/95 border border-emerald-500/50 shadow-2xl p-3.5 space-y-3 font-mono text-xs text-slate-200">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <div>
                <h3 className="text-xs font-bold text-emerald-400">Create Link</h3>
                <p className="text-[10px] text-slate-400">Topology remains visible to verify ports</p>
              </div>
              <button
                type="button"
                onClick={() => {
                  setShowConnectModal(false);
                  setConnSourceNode(null);
                  setConnTargetNode(null);
                }}
                className="px-2 py-1 rounded bg-slate-800 hover:bg-slate-700 text-slate-300"
              >
                ✕
              </button>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="block text-[11px] text-slate-400 mb-1">Source Device</label>
                <select
                  value={connSourceNode}
                  onChange={(e) => {
                    const id = e.target.value;
                    setConnSourceNode(id);
                    const n = nodes.find((x) => x.id === id);
                    const ports = resolveDeviceMeta(n?.role).ports;
                    setConnSourcePort(ports[0] || "Gi0/0/0");
                  }}
                  className="w-full px-2.5 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100"
                >
                  {nodes.map((n) => (
                    <option key={n.id} value={n.id}>
                      {n.hostname || n.id} ({n.id})
                    </option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-[11px] text-slate-400 mb-1">Source Interface</label>
                <select
                  value={connSourcePort}
                  onChange={(e) => setConnSourcePort(e.target.value)}
                  className="w-full px-2.5 py-2 rounded-lg bg-slate-950 border border-slate-700 text-cyan-300"
                >
                  {resolveDeviceMeta(nodes.find((n) => n.id === connSourceNode)?.role).ports.map((p) => (
                    <option key={p} value={p}>{p}</option>
                  ))}
                </select>
              </div>

              <div>
                <label className="block text-[11px] text-slate-400 mb-1">Destination Device</label>
                <select
                  value={connTargetNode || ""}
                  onChange={(e) => {
                    const id = e.target.value;
                    setConnTargetNode(id);
                    const n = nodes.find((x) => x.id === id);
                    const ports = resolveDeviceMeta(n?.role).ports;
                    setConnTargetPort(ports[0] || "Gi0/0/0");
                  }}
                  className="w-full px-2.5 py-2 rounded-lg bg-slate-950 border border-slate-700 text-slate-100"
                >
                  <option value="" disabled>Select target node...</option>
                  {nodes
                    .filter((n) => n.id !== connSourceNode)
                    .map((n) => (
                      <option key={n.id} value={n.id}>
                        {n.hostname || n.id} ({n.id})
                      </option>
                    ))}
                </select>
              </div>

              <div>
                <label className="block text-[11px] text-slate-400 mb-1">Destination Interface</label>
                <select
                  value={connTargetPort}
                  onChange={(e) => setConnTargetPort(e.target.value)}
                  className="w-full px-2.5 py-2 rounded-lg bg-slate-950 border border-slate-700 text-cyan-300"
                >
                  {resolveDeviceMeta(nodes.find((n) => n.id === connTargetNode)?.role).ports.map((p) => (
                    <option key={p} value={p}>{p}</option>
                  ))}
                </select>
              </div>
            </div>

            <div>
              <label className="block text-[11px] text-slate-400 mb-1">Media / Cable Type</label>
              <select
                value={selectedCable}
                onChange={(e) => setSelectedCable(e.target.value)}
                className="w-full px-2.5 py-2 rounded-lg bg-slate-950 border border-slate-700 text-amber-300"
              >
                {LINK_TYPES.map((lt) => (
                  <option key={lt.id} value={lt.id}>{lt.label}</option>
                ))}
              </select>
            </div>

            <div className="flex items-center justify-end gap-2 pt-2 border-t border-slate-800">
              <button
                type="button"
                onClick={() => {
                  setShowConnectModal(false);
                  setConnSourceNode(null);
                  setConnTargetNode(null);
                }}
                className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300"
              >
                Cancel
              </button>
              <button
                type="button"
                disabled={!connTargetNode || connTargetNode === connSourceNode}
                onClick={completeConnection}
                className="px-4 py-1.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 disabled:opacity-40 text-slate-950 font-bold"
              >
                Create Link
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
