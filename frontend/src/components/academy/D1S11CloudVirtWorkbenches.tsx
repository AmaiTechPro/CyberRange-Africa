"use client";

import React, { useState } from "react";

export function VirtualizationExplorer() {
  const [tier, setTier] = useState<"physical" | "virtual">("virtual");
  return (
    <div className="rounded-2xl border border-cyan-500/30 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-extrabold text-white">Virtualization Explorer (Physical vs Virtual Infrastructure)</h3>
        <div className="flex gap-1">
          <button type="button" onClick={() => setTier("physical")} className={`px-2.5 py-1 rounded font-bold ${tier === "physical" ? "bg-amber-400 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
            Bare-Metal 1:1
          </button>
          <button type="button" onClick={() => setTier("virtual")} className={`px-2.5 py-1 rounded font-bold ${tier === "virtual" ? "bg-emerald-500 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
            Virtualized Consolidation
          </button>
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-cyan-200">
        {tier === "physical"
          ? "Physical Server: Single OS bound to hardware (10-15% average CPU utilization, high rack/power footprint, slow hardware provisioning)."
          : "Virtualized Host: Hypervisor abstracts CPU, RAM, NICs, and Storage into isolated vCPU/vRAM/vNIC Virtual Machines (70-85% utilization, snapshots, live migration)."}
      </div>
    </div>
  );
}

export function HypervisorSimulator() {
  const [type, setType] = useState<"type1" | "type2">("type1");
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-extrabold text-white">Hypervisor Simulator (Type 1 Bare-Metal vs Type 2 Hosted)</h3>
        <div className="flex gap-1">
          <button type="button" onClick={() => setType("type1")} className={`px-2.5 py-1 rounded font-bold ${type === "type1" ? "bg-emerald-500 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
            Type 1 (Bare-Metal)
          </button>
          <button type="button" onClick={() => setType("type2")} className={`px-2.5 py-1 rounded font-bold ${type === "type2" ? "bg-cyan-400 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
            Type 2 (Hosted)
          </button>
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-emerald-300">
        {type === "type1"
          ? "Type 1 (VMware ESXi, Microsoft Hyper-V, KVM): Runs directly on server hardware with direct hardware scheduling for enterprise production workloads."
          : "Type 2 (Oracle VirtualBox, VMware Workstation, Parallels): Runs as an application atop a Host OS (Windows/macOS/Linux) for labs and dev workstations."}
      </div>
    </div>
  );
}

export function VMLifecycleExplorer() {
  const [phase, setPhase] = useState(0);
  const stages = [
    "1. Provision & Allocate: Assign vCPU, vRAM, VMDK/QCOW2 virtual disk, and Port Group VLAN.",
    "2. Boot & Guest OS Init: Virtual BIOS/UEFI boots Guest OS kernel and installs paravirtual drivers (VMXNET3 / VirtIO).",
    "3. Snapshot & Live Migration (vMotion): Freeze disk delta state or transfer active RAM pages across hosts with zero downtime.",
    "4. Decommission & Reclaim: Graceful shutdown, archive image, and return vCPU/vRAM/storage to cluster pool.",
  ];
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-extrabold text-white">VM Lifecycle Explorer</h3>
        <div className="flex gap-1">
          {stages.map((_, i) => (
            <button key={i} type="button" onClick={() => setPhase(i)} className={`px-2.5 py-1 rounded font-bold ${phase === i ? "bg-cyan-400 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
              Stage {i + 1}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-cyan-200">{stages[phase]}</div>
    </div>
  );
}

export function VirtualSwitchVisualizer() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">Virtual Switch Visualizer (vSwitch, Port Groups &amp; Physical Uplinks)</h3>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-amber-300">
        VM1 vNIC (VLAN 10 Port Group) &amp; VM2 vNIC (VLAN 20 Port Group) -&gt; vSwitch L2 Forwarding Table -&gt; Physical pNIC Uplinks (802.1Q Trunk) -&gt; Top-of-Rack Switch.
      </div>
    </div>
  );
}

export function ContainerExplorer() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">Container Explorer (Linux Namespaces, cgroups &amp; OCI Images)</h3>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-emerald-300">
        Host OS Kernel -&gt; Container Runtime (containerd / Docker Engine) -&gt; Isolated Microservice Containers sharing host kernel with millisecond startup &amp; bridge/overlay veth networking.
      </div>
    </div>
  );
}

export function VMvsContainerComparator() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">VM vs Container Comparator</h3>
      <div className="grid sm:grid-cols-2 gap-2 font-mono text-[11px]">
        <div className="p-3 rounded-xl bg-slate-950 border border-cyan-500/30 text-cyan-200">
          Virtual Machines: Full Guest OS per VM, hardware-level isolation, GB image footprint, minute-scale boot, mixed Windows/Linux OS support.
        </div>
        <div className="p-3 rounded-xl bg-slate-950 border border-emerald-500/30 text-emerald-300">
          Containers: Shared Host OS kernel, process/namespace isolation, MB layered images, sub-second startup, ideal for cloud-native microservices &amp; Kubernetes.
        </div>
      </div>
    </div>
  );
}

export function CloudArchitectureExplorer() {
  const [model, setModel] = useState<"public" | "private" | "hybrid" | "multi">("hybrid");
  const details = {
    public: "Public Cloud (AWS, Azure, GCP): Multi-tenant hyperscale infrastructure billed on-demand via OpEx with global availability zones.",
    private: "Private Cloud: Dedicated single-tenant cloud stack hosted on-premises or in a dedicated colocation facility for strict regulatory control.",
    hybrid: "Hybrid Cloud: Combines on-premises private infrastructure with public cloud workloads linked via IPsec VPN or dedicated Direct Connect / ExpressRoute.",
    multi: "Multi-Cloud: Consumes services across two or more public cloud providers (e.g., Azure + AWS) to avoid vendor lock-in and optimize best-of-breed services.",
  };
  return (
    <div className="rounded-2xl border border-cyan-500/30 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-extrabold text-white">Cloud Deployment Architecture Explorer</h3>
        <div className="flex gap-1">
          {[
            { id: "public", label: "Public" },
            { id: "private", label: "Private" },
            { id: "hybrid", label: "Hybrid" },
            { id: "multi", label: "Multi-Cloud" },
          ].map((m) => (
            <button key={m.id} type="button" onClick={() => setModel(m.id as typeof model)} className={`px-2.5 py-1 rounded font-bold ${model === m.id ? "bg-emerald-500 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
              {m.label}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-cyan-200">{details[model]}</div>
    </div>
  );
}

export function CloudServiceModelSimulator() {
  const [svc, setSvc] = useState<"iaas" | "paas" | "saas">("iaas");
  const matrix = {
    iaas: "IaaS (EC2, Azure VMs, VPC): Provider manages physical hardware/hypervisor; Customer manages OS, runtime, middleware, data & virtual firewalls.",
    paas: "PaaS (App Service, Cloud Run, Managed DB): Provider manages OS, patching & runtime; Customer deploys application code and manages data.",
    saas: "SaaS (Microsoft 365, Salesforce, Webex): Provider manages full stack end-to-end; Customer consumes software via browser/API and manages user identity/data.",
  };
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h3 className="text-base font-extrabold text-white">Cloud Service Model Simulator (Shared Responsibility)</h3>
        <div className="flex gap-1">
          {(["iaas", "paas", "saas"] as const).map((k) => (
            <button key={k} type="button" onClick={() => setSvc(k)} className={`px-2.5 py-1 rounded uppercase font-mono font-bold ${svc === k ? "bg-cyan-400 text-slate-950" : "bg-slate-950 text-slate-300"}`}>
              {k}
            </button>
          ))}
        </div>
      </div>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-emerald-300">{matrix[svc]}</div>
    </div>
  );
}

export function HybridCloudVisualizer() {
  return (
    <div className="rounded-2xl border border-slate-800 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">Hybrid Cloud Connectivity Visualizer (On-Prem Data Center &lt;-&gt; Cloud VPC)</h3>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-amber-300">
        On-Prem Core Router (10.10.0.0/16) -&gt; Site-to-Site IPsec VPN / Dedicated Private Circuit -&gt; Cloud Virtual Private Gateway -&gt; VPC Subnets (10.200.0.0/16).
      </div>
    </div>
  );
}

export function EnterpriseInfrastructureDesigner() {
  return (
    <div className="rounded-2xl border border-cyan-500/30 bg-slate-900/85 p-5 space-y-3 text-xs">
      <h3 className="text-base font-extrabold text-white">Enterprise Infrastructure Designer (HQ, Branches, Virtual Clusters &amp; Cloud)</h3>
      <div className="rounded-xl bg-slate-950 border border-slate-800 p-3 font-mono text-cyan-200">
        HQ Private Virtualized Cluster (Type 1 Hypervisors + vSwitch VLANs) + Branch SD-WAN / IPsec + Cloud VPC (IaaS/PaaS) + SaaS Productivity with Zero-Trust Identity.
      </div>
    </div>
  );
}

export function D1S11CompleteWorkbenchSuite() {
  return (
    <div className="space-y-4">
      <EnterpriseInfrastructureDesigner />
      <div className="grid lg:grid-cols-2 gap-4">
        <VirtualizationExplorer />
        <HypervisorSimulator />
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        <VMLifecycleExplorer />
        <VirtualSwitchVisualizer />
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        <ContainerExplorer />
        <VMvsContainerComparator />
      </div>
      <div className="grid lg:grid-cols-2 gap-4">
        <CloudArchitectureExplorer />
        <CloudServiceModelSimulator />
      </div>
      <HybridCloudVisualizer />
    </div>
  );
}
