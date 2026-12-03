export type TrackStatus = "ACTIVE" | "PREVIEW" | "PLANNED";

export interface RoadmapMilestone {
  code: string;
  title: string;
  focus: string;
  status: "COMPLETED" | "IN_PROGRESS" | "UPCOMING";
}

export interface CurriculumTrack {
  id: string;
  code: string;
  title: string;
  shortTitle: string;
  category: "NETWORKING" | "SECURITY" | "AUTOMATION";
  status: TrackStatus;
  defaultVersion: string;
  description: string;
  versions: {
    version: string;
    label: string;
    badge: string;
    href: string;
    summary: string;
  }[];
  roadmap: RoadmapMilestone[];
}

export const ACADEMY_TRACKS: CurriculumTrack[] = [
  {
    id: "ccna",
    code: "CCNA 200-301",
    title: "Cisco Certified Network Associate (CCNA)",
    shortTitle: "CCNA",
    category: "NETWORKING",
    status: "ACTIVE",
    defaultVersion: "v2",
    description:
      "Dual-version Cisco enterprise networking portal: V1 preserves the classic 17-module track; V2 delivers the interactive domain engine, Boson-depth checks, simulators, and labs.",
    versions: [
      {
        version: "v2",
        label: "CCNA V2 (Domain Mastery Engine)",
        badge: "Recommended · D1-S1–D1-S4 Live",
        href: "/academy/domain/DOMAIN_1",
        summary:
          "Interactive frame & switching visualizers, 6-card rendering engine, 40-card active recall deck, guided/troubleshooting labs, and Ethernet Explorer I exam.",
      },
      {
        version: "v1",
        label: "CCNA V1 (17-Module Core Track)",
        badge: "Legacy / Classic Modules",
        href: "/academy/v1",
        summary:
          "Complete 17-module CCNA 200-301 curriculum overview, earned badges, module progression, and capstone access.",
      },
    ],
    roadmap: [
      { code: "D1-S1–S3", title: "Network Fundamentals, Topologies & Models", focus: "OSI/TCP-IP, cabling, IPv4/IPv6 basics", status: "COMPLETED" },
      { code: "D1-S4", title: "Ethernet Fundamentals & LAN Switching", focus: "Frames, MAC/CAM learning, collision & broadcast domains", status: "IN_PROGRESS" },
      { code: "D2–D6", title: "VLANs, STP, Routing, Wireless & Automation", focus: "802.1Q, RSTP, OSPF, ACLs, REST/SDN", status: "UPCOMING" },
    ],
  },
  {
    id: "ccnp-enterprise",
    code: "ENCOR / ENARSI",
    title: "CCNP Enterprise",
    shortTitle: "CCNP Enterprise",
    category: "NETWORKING",
    status: "PREVIEW",
    defaultVersion: "v1",
    description:
      "Enterprise routing, SD-Access, SD-WAN, Layer 2 redundancy, and high-availability campus architecture.",
    versions: [
      {
        version: "v1",
        label: "CCNP Enterprise V1",
        badge: "Roadmap Ready",
        href: "/academy/tracks/ccnp-enterprise/roadmap",
        summary: "Structured syllabus & lab blueprint for enterprise core and advanced routing.",
      },
    ],
    roadmap: [
      { code: "E-S1", title: "Enterprise Network Architecture", focus: "SD-Access, SD-WAN, VRF, LISP/VXLAN", status: "IN_PROGRESS" },
      { code: "E-S2", title: "Dynamic Routing & Redundancy", focus: "OSPFv2/v3, EIGRP, BGP, HSRP/VRRP", status: "UPCOMING" },
    ],
  },
  {
    id: "ccnp-security",
    code: "SCOR / SNCF",
    title: "CCNP Security",
    shortTitle: "CCNP Security",
    category: "SECURITY",
    status: "PREVIEW",
    defaultVersion: "v1",
    description:
      "Perimeter defenses, identity & access control (ISE/802.1X), VPNs, cloud security, and threat mitigation.",
    versions: [
      {
        version: "v1",
        label: "CCNP Security V1",
        badge: "Roadmap Ready",
        href: "/academy/tracks/ccnp-security/roadmap",
        summary: "Core security architecture, policy enforcement, and firewall/VPN lab progression.",
      },
    ],
    roadmap: [
      { code: "SEC-S1", title: "Threat Defense & Segmentation", focus: "NGFW, IPS, 802.1X/ISE, TrustSec", status: "IN_PROGRESS" },
      { code: "SEC-S2", title: "Secure Connectivity & Cloud", focus: "Site-to-site/AnyConnect VPN, SASE", status: "UPCOMING" },
    ],
  },
  {
    id: "cybersecurity-analyst",
    code: "CYSA / BLUE-TEAM",
    title: "Cybersecurity Analyst",
    shortTitle: "Cybersecurity Analyst",
    category: "SECURITY",
    status: "PREVIEW",
    defaultVersion: "v1",
    description:
      "Vulnerability management, threat hunting, log correlation, incident response, and risk remediation.",
    versions: [
      {
        version: "v1",
        label: "Cybersecurity Analyst V1",
        badge: "Roadmap Ready",
        href: "/academy/tracks/cybersecurity-analyst/roadmap",
        summary: "Defensive telemetry, asset hardening, and threat analysis progression.",
      },
    ],
    roadmap: [
      { code: "CA-S1", title: "Reconnaissance & Vulnerability Triage", focus: "Attack surface, CVSS prioritization, host/network hardening", status: "IN_PROGRESS" },
      { code: "CA-S2", title: "Incident Detection & Containment", focus: "Packet/log forensics, playbooks, post-incident review", status: "UPCOMING" },
    ],
  },
  {
    id: "soc-analyst",
    code: "SOC L1/L2",
    title: "SOC Analyst",
    shortTitle: "SOC Analyst",
    category: "SECURITY",
    status: "PREVIEW",
    defaultVersion: "v1",
    description:
      "SIEM/EDR alert triage, phishing & malware investigation, containment workflows, and escalations.",
    versions: [
      {
        version: "v1",
        label: "SOC Analyst V1",
        badge: "Roadmap Ready",
        href: "/academy/tracks/soc-analyst/roadmap",
        summary: "Alert triage, SIEM rules, and hands-on SOC range investigation track.",
      },
    ],
    roadmap: [
      { code: "SOC-S1", title: "Alert Triage & SIEM Telemetry", focus: "Wazuh/SIEM correlation, false-positive filtering, IOCs", status: "IN_PROGRESS" },
      { code: "SOC-S2", title: "Escalation & Active Containment", focus: "Host isolation, IR runbooks, L2 handoff", status: "UPCOMING" },
    ],
  },
  {
    id: "network-automation",
    code: "DEVNET / NETAUTO",
    title: "Network Automation",
    shortTitle: "Network Automation",
    category: "AUTOMATION",
    status: "PREVIEW",
    defaultVersion: "v1",
    description:
      "Python/API workflows, NETCONF/RESTCONF, YANG models, Ansible/GitOps, and telemetry pipelines.",
    versions: [
      {
        version: "v1",
        label: "Network Automation V1",
        badge: "Roadmap Ready",
        href: "/academy/tracks/network-automation/roadmap",
        summary: "Programmability, model-driven telemetry, and automated configuration pipelines.",
      },
    ],
    roadmap: [
      { code: "NA-S1", title: "APIs, Data Models & GitOps", focus: "REST, JSON/YAML/YANG, NETCONF/RESTCONF", status: "IN_PROGRESS" },
      { code: "NA-S2", title: "Automated Validation & Telemetry", focus: "Ansible/Python drift checks, streaming telemetry", status: "UPCOMING" },
    ],
  },
];

export const ACADEMY_EVOLUTION_MANDATE = {
  reviewScope: [
    "previous_academy_content",
    "academy_ui_components",
    "academy_dashboards",
    "readiness_analytics",
    "lab_systems",
    "rendering_systems",
    "assessment_systems",
    "troubleshooting_systems",
  ],
  requiresDualImprovement: ["content_library", "academy_platform"] as const,
  policyDocPath: "docs/ACADEMY_EVOLUTION_REQUIREMENT.md",
} as const;

export const D1_S5_MASTERY_SPEC = {
  sectionId: "D1-S5",
  domain: "Network Fundamentals",
  title: "IPv4 Mastery Studio",
  xpReward: 300,
  badgeReward: "IPv4 Architect I",
  ccnaObjectives: ["1.6", "1.7", "1.8", "1.9"],
  lessonsCount: 20,
  knowledgeChecksCount: 160,
  flashcardsCount: 60,
  guidedLabsCount: 9,
  troubleshootingLabsCount: 6,
  subnettingChallengesCount: 100,
  interviewQuestionsCount: 30,
  cheatSheetsCount: 6,
  sectionQuizCount: 60,
  quizPassThresholdPercent: 80,
} as const;

export type ToolScopeTier = "ACADEMY" | "DOMAIN" | "SECTION";

export interface ScopedToolConfig {
  id: string;
  label: string;
  scope: ToolScopeTier;
  sections?: string[];
  modes?: Array<"LESSON" | "LAB" | "CHALLENGE" | "TROUBLESHOOT">;
}

export const TOOL_CLASSIFICATION: ScopedToolConfig[] = [
  // Academy-Level Tools
  { id: "progress_tracking", label: "Progress Tracking", scope: "ACADEMY" },
  { id: "search", label: "Search", scope: "ACADEMY" },
  { id: "flashcards", label: "Flashcards", scope: "ACADEMY" },
  { id: "achievements", label: "Achievements", scope: "ACADEMY" },
  { id: "notes", label: "Notes", scope: "ACADEMY" },
  { id: "bookmarks", label: "Bookmarks", scope: "ACADEMY" },

  // Domain-Level Tools
  { id: "packet_flow_viewer", label: "Packet Flow Viewer", scope: "DOMAIN" },
  { id: "troubleshooting_center", label: "Troubleshooting Center", scope: "DOMAIN" },

  // Section-Level Tools: D1-S4 (Ethernet & Switching)
  {
    id: "ethernet_frame_visualizer",
    label: "Ethernet Frame Visualizer",
    scope: "SECTION",
    sections: ["D1-S4"],
    modes: ["LESSON", "LAB", "CHALLENGE"],
  },
  {
    id: "mac_learning_simulator",
    label: "MAC Learning Simulator",
    scope: "SECTION",
    sections: ["D1-S4"],
    modes: ["LESSON", "LAB", "CHALLENGE"],
  },

  // Section-Level Tools: D1-S5 (IPv4 Mastery Studio)
  {
    id: "ipv4_calculator",
    label: "IPv4 Calculator",
    scope: "SECTION",
    sections: ["D1-S5"],
    modes: ["LESSON", "LAB", "CHALLENGE"],
  },
  {
    id: "cidr_explorer",
    label: "CIDR Explorer",
    scope: "SECTION",
    sections: ["D1-S5"],
    modes: ["LESSON", "LAB", "CHALLENGE"],
  },
  {
    id: "binary_trainer",
    label: "Binary Trainer",
    scope: "SECTION",
    sections: ["D1-S5"],
    modes: ["LESSON", "LAB", "CHALLENGE"],
  },
  {
    id: "subnetting_challenge_engine",
    label: "Subnetting Challenge Engine",
    scope: "SECTION",
    sections: ["D1-S5"],
    modes: ["LESSON", "LAB", "CHALLENGE"],
  },
];

export function resolveScopedAcademyTools(params: {
  sectionCode?: string;
  mode?: "LESSON" | "LAB" | "CHALLENGE" | "TROUBLESHOOT";
  explicitlyReferencedTools?: string[];
}) {
  const sec = (params.sectionCode || "").toUpperCase();
  const mode = params.mode || "LESSON";
  const explicit = new Set((params.explicitlyReferencedTools || []).map((x) => x.toLowerCase()));

  return TOOL_CLASSIFICATION.filter((tool) => {
    if (explicit.has(tool.id.toLowerCase())) return true;
    if (tool.scope === "ACADEMY" || tool.scope === "DOMAIN") return true;
    if (tool.scope === "SECTION") {
      const sectionMatch = !tool.sections || tool.sections.includes(sec);
      const modeMatch = !tool.modes || tool.modes.includes(mode);
      return sectionMatch && modeMatch;
    }
    return false;
  });
}
