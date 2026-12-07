"use client";

import Link from "next/link";

import { useEffect, useMemo, useState } from "react";
import { api } from "@/lib/api";
import { Network, Plus, Trash2, Move } from "lucide-react";
import {
  CISCO_DEVICE_CATALOG,
  DeviceCatalogItem,
  LINK_TYPES,
  TopoLink,
  TopoNode,
  TopologyCanvas,
} from "@/components/TopologyCanvas";

interface RubricCheck {
  id: string;
  node: string;
  description: string;
  cmd: string;
  expected: string;
  points: number;
}

const PRESETS: Record<string, { label: string; nodes: TopoNode[]; links: TopoLink[] }> = {
  ospf3: {
    label: "3-Router OSPF / EIGRP Triangle",
    nodes: [
      { id: "R1", hostname: "R1-EDGE", role: "router", x: 100, y: 200 },
      { id: "R2", hostname: "R2-CORE", role: "router", x: 260, y: 60 },
      { id: "R3", hostname: "R3-BRANCH", role: "router", x: 420, y: 200 },
    ],
    links: [
      { source_node: "R1", source_if: "Gi0/0", target_node: "R2", target_if: "Gi0/0", link_type: "patch" },
      { source_node: "R2", source_if: "Gi0/1", target_node: "R3", target_if: "Gi0/0", link_type: "patch" },
      { source_node: "R1", source_if: "Gi0/1", target_node: "R3", target_if: "Gi0/1", link_type: "serial" },
    ],
  },
  roas: {
    label: "Router-on-a-Stick (R1 + SW1 + 2 PCs)",
    nodes: [
      { id: "R1", hostname: "R1-GW", role: "router", x: 260, y: 48 },
      { id: "SW1", hostname: "SW1-ACCESS", role: "switch", x: 260, y: 140 },
      { id: "PC1", hostname: "PC1-VLAN10", role: "pc", x: 130, y: 225 },
      { id: "PC2", hostname: "PC2-VLAN20", role: "pc", x: 390, y: 225 },
    ],
    links: [
      { source_node: "R1", source_if: "Gi0/0", target_node: "SW1", target_if: "Gi0/1", link_type: "trunk" },
      { source_node: "SW1", source_if: "Gi0/2", target_node: "PC1", target_if: "eth0", link_type: "patch" },
      { source_node: "SW1", source_if: "Gi0/3", target_node: "PC2", target_if: "eth0", link_type: "patch" },
    ],
  },
  campus_full: {
    label: "Enterprise Campus (ASA + Core L3 + WLC + Server + PC)",
    nodes: [
      { id: "ISP1", hostname: "ISP-CLOUD", role: "isp_cloud", x: 90, y: 55 },
      { id: "ASA1", hostname: "ASA-PERIMETER", role: "asa", x: 230, y: 55 },
      { id: "CORE1", hostname: "CAT9300-CORE", role: "catalyst_9300", x: 230, y: 145 },
      { id: "WLC1", hostname: "WLC-9800", role: "wlc", x: 400, y: 80 },
      { id: "SRV1", hostname: "ISE-RADIUS", role: "radius_server", x: 400, y: 185 },
      { id: "PC1", hostname: "ADMIN-PC1", role: "pc", x: 100, y: 225 },
    ],
    links: [
      { source_node: "ISP1", source_if: "Gi0/0", target_node: "ASA1", target_if: "Gi1/1", link_type: "internet" },
      { source_node: "ASA1", source_if: "Gi1/2", target_node: "CORE1", target_if: "Te1/0/1", link_type: "fiber" },
      { source_node: "CORE1", source_if: "Te1/0/2", target_node: "WLC1", target_if: "Gi1", link_type: "trunk" },
      { source_node: "CORE1", source_if: "Te1/0/3", target_node: "SRV1", target_if: "eth0", link_type: "patch" },
      { source_node: "CORE1", source_if: "Gi1/0/4", target_node: "PC1", target_if: "eth0", link_type: "patch" },
    ],
  },
  bgp_isp: {
    label: "Dual-ISP BGP Multi-Homing",
    nodes: [
      { id: "R1", hostname: "ENT-EDGE-R1", role: "bgp_router", x: 110, y: 140 },
      { id: "ISP1", hostname: "ISP-A-AS65100", role: "isp_cloud", x: 390, y: 65 },
      { id: "ISP2", hostname: "ISP-B-AS65200", role: "isp_cloud", x: 390, y: 215 },
    ],
    links: [
      { source_node: "R1", source_if: "Gi0/0", target_node: "ISP1", target_if: "Gi0/0", link_type: "fiber" },
      { source_node: "R1", source_if: "Gi0/1", target_node: "ISP2", target_if: "Gi0/0", link_type: "fiber" },
    ],
  },
};

const CATEGORIES: DeviceCatalogItem["category"][] = [
  "Routers",
  "Switches",
  "Firewalls",
  "Wireless",
  "End Devices",
  "WAN & SP",
  "Security",
  "Data Center",
  "Automation",
];

export default function InstructorDashboard() {
  const [analytics, setAnalytics] = useState<any>(null);
  const [templates, setTemplates] = useState<any[]>([]);
  const [statusMsg, setStatusMsg] = useState<{ type: "ok" | "err"; text: string } | null>(null);
  const [publishing, setPublishing] = useState(false);
  const [paletteCategory, setPaletteCategory] = useState<DeviceCatalogItem["category"]>("Routers");

  const [labForm, setLabForm] = useState({
    slug: "",
    title: "",
    description: "",
    category: "networking",
    difficulty: "Intermediate",
    docker_image: "cyberrange/netlab-engine:latest",
    ttl_minutes: 90,
    network_isolated: true,
    instructions_md:
      "### CCNA / CCNP Practical Objectives (100 Points)\n1. Configure IPv4/IPv6 addressing across all topology nodes.\n2. Establish routing, switching, security, or wireless services and verify end-to-end reachability.",
  });

  const [nodes, setNodes] = useState<TopoNode[]>(PRESETS.ospf3.nodes);
  const [links, setLinks] = useState<TopoLink[]>(PRESETS.ospf3.links);

  const [checks, setChecks] = useState<RubricCheck[]>([
    {
      id: "c1",
      node: "R1",
      description: "Verify R1 interface Gi0/0 IP & UP state",
      cmd: "ip -4 addr show dev Gi0_0 | grep -q '10.0.12.1/30' && echo PASS",
      expected: "PASS",
      points: 50,
    },
    {
      id: "c2",
      node: "R2",
      description: "Verify R2 OSPF neighbor FULL adjacency",
      cmd: "vtysh -N R2 -c 'show ip ospf neighbor' | grep -q 'Full' && echo PASS",
      expected: "PASS",
      points: 50,
    },
  ]);

  const loadAll = () => {
    api.get("/analytics/instructor").then((res) => setAnalytics(res.data)).catch(() => {});
    api.get("/labs/templates").then((res) => setTemplates(res.data)).catch(() => {});
  };

  useEffect(() => {
    loadAll();
  }, []);

  const paletteDevices = useMemo(
    () => CISCO_DEVICE_CATALOG.filter((d) => d.category === paletteCategory),
    [paletteCategory]
  );

  const totalPoints = checks.reduce((acc, c) => acc + (Number(c.points) || 0), 0);

  const applyPreset = (key: string) => {
    const p = PRESETS[key];
    if (!p) return;
    setNodes(p.nodes.map((n) => ({ ...n })));
    setLinks(p.links.map((l) => ({ ...l })));
  };

  const addCatalogNode = (item: DeviceCatalogItem) => {
    let num = 1;
    while (nodes.some((n) => n.id === `${item.prefix}${num}`)) num++;
    const id = `${item.prefix}${num}`;
    const idx = nodes.length;
    setNodes([
      ...nodes,
      {
        id,
        hostname: `${id}-${item.role.toUpperCase()}`,
        role: item.role,
        model: item.label,
        x: 85 + ((idx * 95) % 360),
        y: 55 + Math.floor(idx / 4) * 85,
      },
    ]);
  };

  const moveNode = (nodeId: string, x: number, y: number) => {
    setNodes((prev) => prev.map((n) => (n.id === nodeId ? { ...n, x, y } : n)));
  };

  const removeNode = (id: string) => {
    if (nodes.length <= 1) return;
    setNodes(nodes.filter((n) => n.id !== id));
    setLinks(links.filter((l) => l.source_node !== id && l.target_node !== id));
  };

  const addLink = () => {
    if (nodes.length < 2) return;
    const sItem = CISCO_DEVICE_CATALOG.find((d) => d.role === nodes[0].role);
    const tItem = CISCO_DEVICE_CATALOG.find((d) => d.role === nodes[1].role);
    setLinks([
      ...links,
      {
        source_node: nodes[0].id,
        source_if: sItem?.defaultIf || "Gi0/1",
        target_node: nodes[1].id,
        target_if: tItem?.defaultIf || "Gi0/1",
        link_type: "patch",
      },
    ]);
  };

  const addCheck = () => {
    const nextIdx = checks.length + 1;
    setChecks([
      ...checks,
      {
        id: `c${nextIdx}`,
        node: nodes[0]?.id || "R1",
        description: `Verification Check #${nextIdx}`,
        cmd: "",
        expected: "PASS",
        points: 25,
      },
    ]);
  };

  const updateCheck = (idx: number, field: keyof RubricCheck, value: string | number) => {
    const copy = [...checks];
    copy[idx] = { ...copy[idx], [field]: value };
    setChecks(copy);
  };

  const removeCheck = (idx: number) => {
    if (checks.length <= 1) return;
    setChecks(checks.filter((_, i) => i !== idx));
  };

  const createLab = async (e: React.FormEvent) => {
    e.preventDefault();
    setPublishing(true);
    setStatusMsg(null);
    try {
      const isNetlab = labForm.category === "networking" || labForm.docker_image.includes("netlab-engine");
      await api.post("/labs/templates", {
        slug: labForm.slug.trim().toLowerCase(),
        title: labForm.title.trim(),
        description: labForm.description.trim(),
        category: labForm.category,
        difficulty: labForm.difficulty,
        docker_image: labForm.docker_image.trim(),
        ttl_minutes: Number(labForm.ttl_minutes) || 90,
        max_points: totalPoints || 100,
        network_isolated: labForm.network_isolated,
        topology_spec: isNetlab ? { nodes, links } : {},
        instructions_md: labForm.instructions_md,
        grading_rubric: checks.map((c, idx) => ({
          id: c.id || `c${idx + 1}`,
          node: isNetlab ? c.node : undefined,
          type: "exec",
          description: c.description,
          cmd: c.cmd,
          expected: c.expected,
          points: Number(c.points) || 0,
        })),
      });
      setStatusMsg({ type: "ok", text: `Published "${labForm.title}" (${nodes.length} nodes, ${totalPoints} pts)!` });
      setLabForm({ ...labForm, slug: "", title: "", description: "" });
      loadAll();
    } catch (err: any) {
      setStatusMsg({
        type: "err",
        text: err?.response?.data?.detail || "Failed to publish lab template (ensure slug is unique).",
      });
    } finally {
      setPublishing(false);
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-6 py-10 space-y-10">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-2 text-xs font-semibold text-emerald-400 uppercase tracking-wider mb-1">
            <Network className="w-4 h-4" /> CCNA &amp; CCNP Enterprise Lab Authoring Studio
          </div>
          <h1 className="text-3xl font-bold">Instructor Studio &amp; Cohort Analytics</h1>
          <p className="text-sm text-slate-400 mt-1">
            Build full Packet Tracer / CML / EVE-NG topologies with Routers, Switches, ASA Firewalls, WLCs, Servers &amp; End Devices.
          </p>
        </div>
        <Link
          href="/design-studio"
          className="px-4 py-2.5 rounded-xl bg-emerald-500 hover:bg-emerald-400 text-slate-950 font-bold text-sm inline-flex items-center gap-2 transition shrink-0"
        >
          <Network className="w-4 h-4" /> Launch Full Design Studio
        </Link>
      </div>

      {analytics && (
        <div className="grid md:grid-cols-3 gap-6">
          <div className="bg-slate-900 border border-slate-800 p-6 rounded-2xl">
            <div className="text-sm text-slate-400">Enrolled Students</div>
            <div className="text-3xl font-bold mt-1">{analytics.total_students}</div>
          </div>
          <div className="bg-slate-900 border border-slate-800 p-6 rounded-2xl">
            <div className="text-sm text-slate-400">Completed Lab Sessions</div>
            <div className="text-3xl font-bold mt-1 text-emerald-400">{analytics.total_completions}</div>
          </div>
          <div className="bg-slate-900 border border-slate-800 p-6 rounded-2xl">
            <div className="text-sm text-slate-400">Average Cohort Score</div>
            <div className="text-3xl font-bold mt-1">{analytics.average_score}%</div>
          </div>
        </div>
      )}

      <div className="grid lg:grid-cols-12 gap-8">
        {/* Lab & Topology Builder Form */}
        <form onSubmit={createLab} className="lg:col-span-7 bg-slate-900 border border-slate-800 p-6 rounded-2xl space-y-5">
          <div className="flex justify-between items-center">
            <h2 className="text-xl font-bold">Publish Multi-Node Lab</h2>
            <span className="text-xs font-semibold px-2.5 py-1 rounded bg-emerald-500/10 border border-emerald-500/30 text-emerald-400">
              {nodes.length} Nodes • {totalPoints} Pts
            </span>
          </div>

          {statusMsg && (
            <div
              className={`px-4 py-2.5 rounded-xl border text-sm ${
                statusMsg.type === "ok"
                  ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-300"
                  : "bg-rose-500/10 border-rose-500/30 text-rose-300"
              }`}
            >
              {statusMsg.text}
            </div>
          )}

          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs text-slate-400 mb-1">Unique Slug</label>
              <input
                placeholder="e.g., ccnp-enterprise-campus-wlc"
                required
                value={labForm.slug}
                onChange={(e) => setLabForm({ ...labForm, slug: e.target.value })}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-sm"
              />
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Lab Title</label>
              <input
                placeholder="e.g., CCNP ENCOR: Enterprise Campus, ASA & WLC"
                required
                value={labForm.title}
                onChange={(e) => setLabForm({ ...labForm, title: e.target.value })}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-sm"
              />
            </div>
          </div>

          <div>
            <label className="block text-xs text-slate-400 mb-1">Description</label>
            <input
              placeholder="Short summary shown on the Student Catalog card"
              required
              value={labForm.description}
              onChange={(e) => setLabForm({ ...labForm, description: e.target.value })}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-sm"
            />
          </div>

          <div className="grid sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-xs text-slate-400 mb-1">Domain Track</label>
              <select
                value={labForm.category}
                onChange={(e) => {
                  const cat = e.target.value;
                  setLabForm({
                    ...labForm,
                    category: cat,
                    docker_image: cat === "networking" ? "cyberrange/netlab-engine:latest" : "ubuntu:22.04",
                  });
                }}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-sm"
              >
                <option value="networking">Networking (CCNA / CCNP)</option>
                <option value="cybersecurity">Cybersecurity</option>
                <option value="linux">Linux</option>
                <option value="cloud">Cloud</option>
                <option value="soc">SOC</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Difficulty</label>
              <select
                value={labForm.difficulty}
                onChange={(e) => setLabForm({ ...labForm, difficulty: e.target.value })}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-sm"
              >
                <option value="Beginner">Beginner</option>
                <option value="Intermediate">Intermediate</option>
                <option value="Advanced">Advanced</option>
              </select>
            </div>
            <div>
              <label className="block text-xs text-slate-400 mb-1">Session TTL (mins)</label>
              <input
                type="number"
                min={15}
                max={240}
                value={labForm.ttl_minutes}
                onChange={(e) => setLabForm({ ...labForm, ttl_minutes: Number(e.target.value) })}
                className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-sm"
              />
            </div>
          </div>

          {/* Visual Multi-Node Topology Designer */}
          {labForm.category === "networking" && (
            <div className="rounded-xl border border-slate-800 bg-slate-950/80 p-4 space-y-4">
              <div className="flex flex-wrap justify-between items-center gap-2">
                <div>
                  <div className="text-xs font-bold text-emerald-400 uppercase tracking-wider flex items-center gap-1.5">
                    Visual Cisco Topology Designer <span className="text-[10px] font-normal text-slate-400 inline-flex items-center gap-1"><Move className="w-3 h-3" /> Drag devices on canvas</span>
                  </div>
                </div>
                <select
                  onChange={(e) => applyPreset(e.target.value)}
                  defaultValue="ospf3"
                  className="px-2.5 py-1.5 rounded bg-slate-900 border border-slate-700 text-xs text-slate-200"
                >
                  <option value="ospf3">Preset: 3-Router OSPF/EIGRP</option>
                  <option value="roas">Preset: Router-on-a-Stick</option>
                  <option value="campus_full">Preset: Enterprise Campus (ASA+WLC+Core)</option>
                  <option value="bgp_isp">Preset: Dual-ISP BGP</option>
                </select>
              </div>

              {/* Categorized Cisco Device Palette */}
              <div className="space-y-2">
                <div className="flex flex-wrap gap-1">
                  {CATEGORIES.map((cat) => (
                    <button
                      key={cat}
                      type="button"
                      onClick={() => setPaletteCategory(cat)}
                      className={`px-2 py-1 rounded text-[11px] font-semibold transition ${
                        paletteCategory === cat
                          ? "bg-emerald-500 text-slate-950"
                          : "bg-slate-900 text-slate-400 hover:text-slate-200"
                      }`}
                    >
                      {cat}
                    </button>
                  ))}
                </div>
                <div className="flex flex-wrap gap-1.5 p-2 rounded-lg bg-slate-900/80 border border-slate-800">
                  {paletteDevices.map((item) => (
                    <button
                      key={item.role}
                      type="button"
                      onClick={() => addCatalogNode(item)}
                      className="px-2.5 py-1 rounded bg-slate-950 hover:bg-slate-800 border border-slate-700 text-xs text-slate-200 font-medium flex items-center gap-1.5 transition"
                    >
                      <span className="w-2 h-2 rounded-full" style={{ backgroundColor: item.accent }} />
                      + {item.label}
                    </button>
                  ))}
                  <button
                    type="button"
                    onClick={addLink}
                    className="px-2.5 py-1 rounded bg-emerald-500/15 border border-emerald-500/40 text-emerald-300 hover:bg-emerald-500/25 text-xs font-semibold flex items-center gap-1 ml-auto"
                  >
                    <Plus className="w-3.5 h-3.5" /> Wire Cable
                  </button>
                </div>
              </div>

              {/* Interactive Drag-and-Drop Cisco Vector Canvas */}
              <TopologyCanvas nodes={nodes} links={links} editable onMoveNode={moveNode} heightClass="h-60" />

              {/* Node List */}
              <div className="space-y-1.5">
                <div className="text-[11px] font-semibold text-slate-400">Topology Nodes ({nodes.length})</div>
                {nodes.map((n, idx) => (
                  <div key={n.id} className="grid grid-cols-12 gap-2 items-center text-xs">
                    <span className="col-span-2 font-mono font-bold text-emerald-400">{n.id}</span>
                    <input
                      value={n.hostname}
                      onChange={(e) => {
                        const copy = [...nodes];
                        copy[idx].hostname = e.target.value;
                        setNodes(copy);
                      }}
                      className="col-span-4 px-2 py-1 rounded bg-slate-900 border border-slate-800 font-mono"
                    />
                    <span className="col-span-3 text-slate-400 uppercase text-[10px] truncate">{n.role}</span>
                    <span className="col-span-2 text-slate-500 font-mono text-[10px] text-right">
                      ({n.x},{n.y})
                    </span>
                    <button
                      type="button"
                      onClick={() => removeNode(n.id)}
                      className="col-span-1 text-rose-400 hover:text-rose-300 flex justify-end"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                ))}
              </div>

              {/* Link & Cable Wiring Table */}
              <div className="space-y-1.5">
                <div className="text-[11px] font-semibold text-slate-400">Cables &amp; Logical Tunnels ({links.length})</div>
                {links.map((lk, idx) => (
                  <div key={idx} className="grid grid-cols-12 gap-1.5 items-center text-xs font-mono">
                    <select
                      value={lk.source_node}
                      onChange={(e) => {
                        const copy = [...links];
                        copy[idx].source_node = e.target.value;
                        setLinks(copy);
                      }}
                      className="col-span-2 px-1 py-1 rounded bg-slate-900 border border-slate-800"
                    >
                      {nodes.map((n) => (
                        <option key={n.id} value={n.id}>{n.id}</option>
                      ))}
                    </select>
                    <input
                      value={lk.source_if}
                      onChange={(e) => {
                        const copy = [...links];
                        copy[idx].source_if = e.target.value;
                        setLinks(copy);
                      }}
                      className="col-span-2 px-1.5 py-1 rounded bg-slate-900 border border-slate-800"
                    />
                    <select
                      value={lk.link_type || "patch"}
                      onChange={(e) => {
                        const copy = [...links];
                        copy[idx].link_type = e.target.value;
                        setLinks(copy);
                      }}
                      className="col-span-3 px-1 py-1 rounded bg-slate-900 border border-slate-800 text-[10px] font-sans text-emerald-300"
                    >
                      {LINK_TYPES.map((lt) => (
                        <option key={lt.id} value={lt.id}>{lt.label}</option>
                      ))}
                    </select>
                    <select
                      value={lk.target_node}
                      onChange={(e) => {
                        const copy = [...links];
                        copy[idx].target_node = e.target.value;
                        setLinks(copy);
                      }}
                      className="col-span-2 px-1 py-1 rounded bg-slate-900 border border-slate-800"
                    >
                      {nodes.map((n) => (
                        <option key={n.id} value={n.id}>{n.id}</option>
                      ))}
                    </select>
                    <input
                      value={lk.target_if}
                      onChange={(e) => {
                        const copy = [...links];
                        copy[idx].target_if = e.target.value;
                        setLinks(copy);
                      }}
                      className="col-span-2 px-1.5 py-1 rounded bg-slate-900 border border-slate-800"
                    />
                    <button
                      type="button"
                      onClick={() => setLinks(links.filter((_, i) => i !== idx))}
                      className="col-span-1 text-rose-400 text-right font-sans"
                    >
                      ✕
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div>
            <label className="block text-xs text-slate-400 mb-1">Student Lab Guide (Markdown)</label>
            <textarea
              rows={4}
              value={labForm.instructions_md}
              onChange={(e) => setLabForm({ ...labForm, instructions_md: e.target.value })}
              className="w-full px-3 py-2 rounded-lg bg-slate-950 border border-slate-800 text-sm font-mono"
            />
          </div>

          {/* Multi-Node Automated Grading Rubric */}
          <div className="space-y-3">
            <div className="flex justify-between items-center">
              <label className="text-xs font-bold text-slate-200">Automated Multi-Node Grading Checks</label>
              <button
                type="button"
                onClick={addCheck}
                className="px-2.5 py-1 rounded bg-slate-800 hover:bg-slate-700 text-xs font-semibold text-emerald-400"
              >
                + Add Check
              </button>
            </div>
            {checks.map((chk, idx) => (
              <div key={idx} className="p-3 rounded-xl border border-slate-800 bg-slate-950/70 space-y-2">
                <div className="flex gap-2">
                  {labForm.category === "networking" && (
                    <select
                      value={chk.node}
                      onChange={(e) => updateCheck(idx, "node", e.target.value)}
                      className="px-2 py-1.5 rounded bg-slate-900 border border-slate-700 text-xs font-mono text-emerald-400"
                    >
                      {nodes.map((n) => (
                        <option key={n.id} value={n.id}>{n.id}</option>
                      ))}
                    </select>
                  )}
                  <input
                    placeholder="Check Description"
                    value={chk.description}
                    onChange={(e) => updateCheck(idx, "description", e.target.value)}
                    className="flex-1 px-2.5 py-1.5 rounded bg-slate-900 border border-slate-800 text-xs"
                  />
                  <input
                    type="number"
                    min={5}
                    max={100}
                    value={chk.points}
                    onChange={(e) => updateCheck(idx, "points", Number(e.target.value))}
                    className="w-20 px-2.5 py-1.5 rounded bg-slate-900 border border-slate-800 text-xs text-right"
                  />
                  {checks.length > 1 && (
                    <button
                      type="button"
                      onClick={() => removeCheck(idx)}
                      className="px-2 text-rose-400 text-xs font-bold"
                    >
                      ✕
                    </button>
                  )}
                </div>
                <div className="grid sm:grid-cols-3 gap-2">
                  <input
                    placeholder="Verification command inside target node"
                    value={chk.cmd}
                    onChange={(e) => updateCheck(idx, "cmd", e.target.value)}
                    className="sm:col-span-2 px-2.5 py-1.5 rounded bg-slate-900 border border-slate-800 text-xs font-mono"
                  />
                  <input
                    placeholder="Expected stdout"
                    value={chk.expected}
                    onChange={(e) => updateCheck(idx, "expected", e.target.value)}
                    className="px-2.5 py-1.5 rounded bg-slate-900 border border-slate-800 text-xs font-mono"
                  />
                </div>
              </div>
            ))}
          </div>

          <button
            type="submit"
            disabled={publishing}
            className="w-full py-2.5 rounded-lg bg-emerald-500 hover:bg-emerald-400 disabled:opacity-50 text-slate-950 font-bold text-sm transition"
          >
            {publishing ? "Publishing Topology Lab..." : "Publish Lab Template"}
          </button>
        </form>

        {/* Right Column: Published Catalog & Recent Submissions */}
        <div className="lg:col-span-5 space-y-6">
          <div className="bg-slate-900 border border-slate-800 p-6 rounded-2xl">
            <h2 className="text-lg font-bold mb-4">Published Lab Catalog ({templates.length})</h2>
            <div className="space-y-2.5 max-h-80 overflow-y-auto">
              {templates.map((tpl: any) => {
                const nCount = tpl.topology_spec?.nodes?.length || 1;
                return (
                  <div key={tpl.id} className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex justify-between items-center text-sm">
                    <div>
                      <div className="font-semibold text-slate-100">{tpl.title}</div>
                      <div className="text-xs text-slate-400 uppercase">
                        {tpl.category} {nCount > 1 ? `• ${nCount} Nodes` : ""} • {tpl.difficulty} • {tpl.ttl_minutes}m
                      </div>
                    </div>
                    <span className="text-xs font-bold text-emerald-400">{tpl.max_points} pts</span>
                  </div>
                );
              })}
            </div>
          </div>

          <div className="bg-slate-900 border border-slate-800 p-6 rounded-2xl">
            <h2 className="text-lg font-bold mb-4">Recent Student Submissions</h2>
            <div className="space-y-3">
              {analytics?.recent_submissions?.length ? (
                analytics.recent_submissions.map((sub: any) => (
                  <div key={sub.session_id} className="p-3 rounded-lg bg-slate-950 border border-slate-800 flex justify-between text-sm">
                    <div>
                      <div className="font-semibold">{sub.student}</div>
                      <div className="text-xs text-slate-400">{sub.lab}</div>
                    </div>
                    <div className="text-right">
                      <div className="font-bold text-emerald-400">{sub.score} pts</div>
                      <div className="text-xs uppercase text-slate-500">{sub.status}</div>
                    </div>
                  </div>
                ))
              ) : (
                <div className="text-sm text-slate-400">No student submissions recorded yet.</div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
