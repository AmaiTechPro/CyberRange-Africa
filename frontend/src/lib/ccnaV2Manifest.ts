export type CertificationTrackId =
  | "ccna"
  | "ccnp-enterprise"
  | "ccnp-security"
  | "soc-analyst"
  | "network-automation"
  | "cybersecurity-analyst";

export type AcademyVersionKey = "ccna-v1" | "ccna-v2";
export type DomainKey = "D1" | "D2" | "D3" | "D4" | "D5" | "D6";
export type SectionDifficulty = "Beginner" | "Intermediate" | "Advanced" | "Beginner to Advanced";

export type AcademyContentBucket =
  | "lessons"
  | "knowledge_checks"
  | "flashcards"
  | "guided_labs"
  | "troubleshooting_labs"
  | "interview_prep"
  | "cheat_sheets"
  | "section_quiz"
  | "capstone"
  | "simulators"
  | "achievements";

export interface DomainManifestEntry {
  id: DomainKey;
  slug: string;
  backendCode: string;
  title: string;
  examWeightPercent: number;
  blueprintPrefix: string;
  sectionIds: string[];
}

export interface SectionManifestEntry {
  id: string;
  slug: string;
  title: string;
  domain: DomainKey;
  difficulty: SectionDifficulty;
  prerequisites: string[];
  blueprint_mapping: string[];
  estimated_duration: string;
  xp_reward: number;
  badge_reward: string;
  simulators: string[];
  labs: { guided: number; troubleshooting: number };
  quizzes: { knowledge_checks: number; section_quiz: number; pass_threshold: number };
  capstones: string;
  status: "IMPLEMENTED" | "MANIFEST_READY";
  implemented: boolean;
}

export interface ContentOwnershipTag {
  academyVersion: AcademyVersionKey;
  domain: DomainKey;
  section: string;
  contentType: AcademyContentBucket;
}

export const DOMAIN_REGISTRY: Record<DomainKey, DomainManifestEntry> = {
  D1: {
    id: "D1",
    slug: "d1",
    backendCode: "DOMAIN_1",
    title: "Network Fundamentals",
    examWeightPercent: 20,
    blueprintPrefix: "1.0",
    sectionIds: [
      "D1-S1", "D1-S2", "D1-S3", "D1-S4", "D1-S5", "D1-S6",
      "D1-S7", "D1-S8", "D1-S9", "D1-S10", "D1-S11", "D1-S12",
    ],
  },
  D2: {
    id: "D2",
    slug: "d2",
    backendCode: "DOMAIN_2",
    title: "Network Access",
    examWeightPercent: 20,
    blueprintPrefix: "2.0",
    sectionIds: [
      "D2-S1", "D2-S2", "D2-S3", "D2-S4", "D2-S5",
      "D2-S6", "D2-S7", "D2-S8", "D2-S9", "D2-S10",
    ],
  },
  D3: {
    id: "D3",
    slug: "d3",
    backendCode: "DOMAIN_3",
    title: "IP Connectivity",
    examWeightPercent: 25,
    blueprintPrefix: "3.0",
    sectionIds: [
      "D3-S1", "D3-S2", "D3-S3", "D3-S4",
      "D3-S5", "D3-S6", "D3-S7", "D3-S8",
    ],
  },
  D4: {
    id: "D4",
    slug: "d4",
    backendCode: "DOMAIN_4",
    title: "IP Services",
    examWeightPercent: 10,
    blueprintPrefix: "4.0",
    sectionIds: [
      "D4-S1", "D4-S2", "D4-S3", "D4-S4", "D4-S5",
      "D4-S6", "D4-S7", "D4-S8", "D4-S9",
    ],
  },
  D5: {
    id: "D5",
    slug: "d5",
    backendCode: "DOMAIN_5",
    title: "Security Fundamentals",
    examWeightPercent: 15,
    blueprintPrefix: "5.0",
    sectionIds: [
      "D5-S1", "D5-S2", "D5-S3", "D5-S4", "D5-S5",
      "D5-S6", "D5-S7", "D5-S8", "D5-S9", "D5-S10",
    ],
  },
  D6: {
    id: "D6",
    slug: "d6",
    backendCode: "DOMAIN_6",
    title: "Automation and Programmability",
    examWeightPercent: 10,
    blueprintPrefix: "6.0",
    sectionIds: ["D6-S1", "D6-S2", "D6-S3", "D6-S4", "D6-S5", "D6-S6"],
  },
};

type SectionSeedTuple = [
  id: string,
  title: string,
  domain: DomainKey,
  difficulty: SectionDifficulty,
  prerequisites: string[],
  blueprint: string[],
  duration: string,
  xp: number,
  badge: string,
  simulators: string[],
  status: "IMPLEMENTED" | "MANIFEST_READY"
];

const RAW_SECTION_SPECS: SectionSeedTuple[] = [
  // DOMAIN 1: NETWORK FUNDAMENTALS (12 Sections)
  ["D1-S1", "Introduction to Networking", "D1", "Beginner", [], ["1.1"], "3-4 Hours", 150, "Network Foundations I", [], "IMPLEMENTED"],
  ["D1-S2", "Network Components and Topologies", "D1", "Beginner", ["D1-S1"], ["1.1", "1.2"], "4-5 Hours", 175, "Topology Architect I", [], "IMPLEMENTED"],
  ["D1-S3", "OSI and TCP/IP Models", "D1", "Beginner", ["D1-S2"], ["1.3"], "4-5 Hours", 175, "Protocol Stack Analyst I", [], "IMPLEMENTED"],
  ["D1-S4", "Ethernet Fundamentals", "D1", "Intermediate", ["D1-S3"], ["1.3", "1.4"], "5-6 Hours", 225, "Ethernet Explorer I", ["EthernetFrameVisualizer", "SwitchForwardingSimulator", "DomainBoundaryExplorer"], "IMPLEMENTED"],
  ["D1-S5", "IPv4 Mastery Studio", "D1", "Beginner to Advanced", ["D1-S4"], ["1.6", "1.7", "1.8", "1.9"], "8-10 Hours", 300, "IPv4 Architect I", ["IPv4MasteryStudio"], "IMPLEMENTED"],
  ["D1-S6", "IPv6 Mastery Studio", "D1", "Intermediate", ["D1-S5"], ["1.8", "1.9", "1.10"], "8-10 Hours", 275, "IPv6 Architect I", ["D1S6CompleteWorkbenchSuite"], "IMPLEMENTED"],
  ["D1-S7", "ARP and ICMP", "D1", "Beginner", ["D1-S5"], ["1.4", "1.6"], "3-4 Hours", 150, "Neighbor Discovery Specialist", ["D1S7CompleteWorkbenchSuite"], "IMPLEMENTED"],
  ["D1-S8", "TCP and UDP", "D1", "Intermediate", ["D1-S3", "D1-S5"], ["1.5"], "4-5 Hours", 200, "Transport Layer Analyst", ["D1S8CompleteWorkbenchSuite"], "IMPLEMENTED"],
  ["D1-S9", "Common Network Protocols", "D1", "Beginner", ["D1-S8"], ["1.5", "4.0"], "3-4 Hours", 150, "Core Protocol Operator", ["D1S9CompleteWorkbenchSuite"], "IMPLEMENTED"],
  ["D1-S10", "Wireless Fundamentals", "D1", "Intermediate", ["D1-S2"], ["1.11"], "4-5 Hours", 175, "RF & WLAN Fundamentals", ["D1S10CompleteWorkbenchSuite"], "IMPLEMENTED"],
  ["D1-S11", "Virtualization and Cloud Foundations", "D1", "Intermediate", ["D1-S2"], ["1.12"], "3-4 Hours", 175, "Cloud & Virtualization Foundations", ["D1S11CompleteWorkbenchSuite"], "IMPLEMENTED"],
  ["D1-S12", "Network Security Foundations", "D1", "Intermediate", ["D1-S5"], ["5.1"], "4-5 Hours", 200, "Security Foundations I", ["D1S12CompleteWorkbenchSuite"], "IMPLEMENTED"],

  // DOMAIN 2: NETWORK ACCESS (10 Sections)
  ["D2-S1", "Switching Fundamentals Master Studio", "D2", "Intermediate", ["D1-S4", "D1-S7", "D1-S8"], ["2.1", "2.2", "2.3", "2.4"], "8-10 Hours", 350, "Switching Fundamentals I", ["D2S1CompleteWorkbenchSuite", "SwitchSimulator", "MacLearningSimulator", "CamTableExplorer", "FrameForwardingVisualizer", "BroadcastExplorer", "UnknownUnicastSimulator", "SwitchDecisionEngine", "Layer2PacketVisualizer", "EnterpriseSwitchingExplorer", "CamAgingSimulator"], "IMPLEMENTED"],
  ["D2-S2", "VLAN Fundamentals Master Studio", "D2", "Intermediate", ["D2-S1"], ["2.1", "2.2", "2.3", "2.4"], "8-10 Hours", 375, "VLAN Specialist I", ["D2S2CompleteWorkbenchSuite", "VlanExplorer", "BroadcastDomainVisualizer", "VlanSegmentationSimulator", "AccessPortSimulator", "EnterpriseVlanPlanner", "VlanMembershipExplorer", "TrafficSegmentationVisualizer", "NetworkSegmentationDesigner", "VlanSecurityAnalyzer", "VlanTroubleshootingSimulator"], "IMPLEMENTED"],
  ["D2-S3", "VLAN Design Master Studio", "D2", "Intermediate", ["D2-S2"], ["2.1", "2.2", "2.3", "2.4"], "6-8 Hours", 400, "Enterprise VLAN Designer I", ["EnterpriseVlanDesigner", "DepartmentSegmentationSimulator", "CampusNetworkPlanner", "VlanBlueprintBuilder", "GuestNetworkPlanner", "VoiceVlanArchitect", "ManagementVlanPlanner", "IoTSegmentationExplorer", "VlanSecurityDesigner", "ScalabilityAnalyzer"], "IMPLEMENTED"],
  ["D2-S4", "Trunking Master Studio", "D2", "Intermediate", ["D2-S2"], ["2.5", "2.6", "2.7", "2.8"], "6-8 Hours", 425, "802.1Q Specialist I", ["Frame8021QVisualizer", "TrunkLinkSimulator", "TaggedFrameExplorer", "NativeVlanAnalyzer", "VlanTransportVisualizer", "TrunkVerificationExplorer", "AllowedVlanSimulator", "EnterpriseTrunkDesigner", "MultiSwitchTrafficExplorer", "TrunkTroubleshootingSimulator"], "IMPLEMENTED"],
  ["D2-S5", "Dynamic Trunking Protocol (DTP) Master Studio", "D2", "Intermediate", ["D2-S2", "D2-S3", "D2-S4"], ["2.5", "2.6", "2.7", "2.8"], "4-6 Hours", 300, "Trunk Negotiation Specialist I", ["DTPNegotiationSimulator", "ModeCompatibilityMatrixExplorer", "TrunkNegotiationVisualizer", "DTPPacketAnalyzer", "SwitchPortStateExplorer", "TrunkFormationSimulator", "EnterpriseDTPPlanner", "DTPTroubleshootingSimulator"], "IMPLEMENTED"],
  ["D2-S6", "Inter-VLAN Routing Master Studio", "D2", "Advanced", ["D2-S1", "D2-S2", "D2-S3", "D2-S4", "D2-S5", "D1-S5"], ["2.5", "2.6", "2.7", "2.8"], "10-12 Hours", 500, "Inter-VLAN Routing Engineer I", ["InterVLANRoutingSimulator", "RouterOnAStickVisualizer", "SubinterfaceExplorer", "Dot1QRoutingAnalyzer", "SVISimulator", "VLANPacketJourneyExplorer", "GatewayDecisionSimulator", "Layer3SwitchExplorer", "InterVLANTroubleshootingSimulator", "EnterpriseVLANRoutingDesigner"], "IMPLEMENTED"],
  ["D2-S7", "Spanning Tree Protocol (STP) Master Studio", "D2", "Advanced", ["D2-S1", "D2-S2", "D2-S4", "D2-S6"], ["2.9", "2.10", "2.11", "2.12", "2.13"], "12-15 Hours", 600, "STP Convergence Specialist I", ["STPElectionSimulator", "RootBridgeVisualizer", "BPDUAnalyzer", "PortRoleSimulator", "PortStateSimulator", "PathCostCalculator", "ConvergenceViewer", "LoopGeneratorSimulator", "TopologyChangeVisualizer", "PortFastExplorer", "BPDUGuardSimulator", "RootGuardExplorer", "LoopGuardExplorer", "EnterpriseSTPDesigner"], "IMPLEMENTED"],
  ["D2-S8", "Rapid Spanning Tree Protocol (RSTP) Master Studio", "D2", "Advanced", ["D2-S7"], ["2.14", "2.15", "2.16", "2.17"], "8-10 Hours", 500, "Rapid Convergence Specialist I", ["RSTPConvergenceSimulator", "ProposalAgreementAnalyzer", "EdgePortVisualizer", "RapidTransitionExplorer", "PortRoleComparisonTool", "STPvRSTPComparator", "RSTPTopologyChangeVisualizer", "RSTPElectionSimulator", "EnterpriseRSTPDesigner", "RSTPTroubleshootingSimulator"], "IMPLEMENTED"],
  ["D2-S9", "EtherChannel", "D2", "Intermediate", ["D2-S4"], ["2.4"], "6-8 Hours", 350, "Link Aggregation Engineer", ["EtherChannelBundleSimulator", "LACPProtocolAnalyzer", "LoadBalanceHashExplorer", "STPPortChannelVisualizer", "L2EtherChannelConfigurator", "L3RoutedPortChannelLab", "EnterpriseEtherChannelDesigner", "EtherChannelTroubleshootingLab"], "IMPLEMENTED"],
  ["D2-S10", "Wireless Architectures", "D2", "Intermediate", ["D1-S10", "D2-S2"], ["2.6", "2.7", "2.8", "2.9"], "6-8 Hours", 350, "WLC & CAPWAP Specialist", ["WirelessArchitectureExplorer", "SplitMacPacketFlowVisualizer", "CapwapTunnelInspector", "ApModeMatrixWorkbench", "WlcSwitchPortTopologyBuilder", "WlcManagementAccessLab", "WlcWlanConfigStudio", "RfChannelPlannerSimulator", "WirelessRoamingVisualizer", "WlcVerificationLab", "WlcTroubleshootingLab"], "IMPLEMENTED"],

  // DOMAIN 3: IP CONNECTIVITY (8 Sections)
  ["D3-S1", "Routing Fundamentals", "D3", "Beginner", ["D1-S5", "D2-S6"], ["3.1"], "4-5 Hours", 200, "Packet Forwarding Analyst", [], "MANIFEST_READY"],
  ["D3-S2", "Routing Tables", "D3", "Intermediate", ["D3-S1"], ["3.1", "3.2"], "5-6 Hours", 250, "RIB & Longest-Match Master", [], "MANIFEST_READY"],
  ["D3-S3", "Static Routing", "D3", "Intermediate", ["D3-S2"], ["3.3"], "4-5 Hours", 225, "Static Path Engineer", [], "MANIFEST_READY"],
  ["D3-S4", "Default Routing", "D3", "Intermediate", ["D3-S3"], ["3.3"], "3-4 Hours", 175, "Gateway of Last Resort Specialist", [], "MANIFEST_READY"],
  ["D3-S5", "Floating Routes", "D3", "Intermediate", ["D3-S3"], ["3.3"], "3-4 Hours", 200, "AD Failover Specialist", [], "MANIFEST_READY"],
  ["D3-S6", "OSPF Concepts", "D3", "Intermediate", ["D3-S2"], ["3.4"], "5-6 Hours", 250, "OSPF Link-State Analyst", [], "MANIFEST_READY"],
  ["D3-S7", "OSPF Configuration", "D3", "Advanced", ["D3-S6"], ["3.4"], "6-7 Hours", 300, "Single-Area OSPF Engineer", [], "MANIFEST_READY"],
  ["D3-S8", "OSPF Troubleshooting", "D3", "Advanced", ["D3-S7"], ["3.4", "3.5"], "5-6 Hours", 275, "OSPF Adjacency Diagnostician", [], "MANIFEST_READY"],

  // DOMAIN 4: IP SERVICES (9 Sections)
  ["D4-S1", "DHCP", "D4", "Beginner", ["D1-S5"], ["4.3"], "3-4 Hours", 175, "DHCPv4 Server Engineer", [], "MANIFEST_READY"],
  ["D4-S2", "DHCP Relay", "D4", "Intermediate", ["D4-S1", "D2-S6"], ["4.3"], "3-4 Hours", 175, "IP Helper Specialist", [], "MANIFEST_READY"],
  ["D4-S3", "DNS", "D4", "Beginner", ["D1-S9"], ["4.3"], "3-4 Hours", 150, "Name Resolution Specialist", [], "MANIFEST_READY"],
  ["D4-S4", "NAT", "D4", "Intermediate", ["D1-S5", "D3-S3"], ["4.1"], "4-5 Hours", 225, "Static & Dynamic NAT Engineer", [], "MANIFEST_READY"],
  ["D4-S5", "PAT", "D4", "Intermediate", ["D4-S4"], ["4.1"], "4-5 Hours", 225, "NAT Overload Architect", [], "MANIFEST_READY"],
  ["D4-S6", "NTP", "D4", "Beginner", ["D3-S1"], ["4.2"], "2-3 Hours", 150, "Time Synchronization Operator", [], "MANIFEST_READY"],
  ["D4-S7", "Syslog", "D4", "Beginner", ["D3-S1"], ["4.5"], "2-3 Hours", 150, "Telemetry Logging Operator", [], "MANIFEST_READY"],
  ["D4-S8", "SNMP", "D4", "Intermediate", ["D3-S1"], ["4.4"], "3-4 Hours", 175, "SNMP Monitoring Engineer", [], "MANIFEST_READY"],
  ["D4-S9", "QoS Fundamentals", "D4", "Intermediate", ["D1-S8"], ["4.7"], "4-5 Hours", 225, "QoS Traffic Classification Analyst", [], "MANIFEST_READY"],

  // DOMAIN 5: SECURITY FUNDAMENTALS (10 Sections)
  ["D5-S1", "Security Concepts", "D5", "Beginner", ["D1-S12"], ["5.1", "5.2"], "3-4 Hours", 175, "Threat & Mitigation Analyst", [], "MANIFEST_READY"],
  ["D5-S2", "Device Hardening", "D5", "Intermediate", ["D5-S1"], ["5.3"], "4-5 Hours", 200, "IOS Hardening Specialist", [], "MANIFEST_READY"],
  ["D5-S3", "SSH", "D5", "Beginner", ["D5-S2"], ["4.8", "5.3"], "2-3 Hours", 150, "Encrypted Management Specialist", [], "MANIFEST_READY"],
  ["D5-S4", "ACL Concepts", "D5", "Intermediate", ["D1-S5", "D3-S1"], ["5.6"], "3-4 Hours", 175, "Packet Filter Analyst", [], "MANIFEST_READY"],
  ["D5-S5", "Standard ACL", "D5", "Intermediate", ["D5-S4"], ["5.6"], "4-5 Hours", 200, "Standard ACL Engineer", [], "MANIFEST_READY"],
  ["D5-S6", "Extended ACL", "D5", "Advanced", ["D5-S5"], ["5.6"], "5-6 Hours", 250, "Extended ACL Architect", [], "MANIFEST_READY"],
  ["D5-S7", "Port Security", "D5", "Intermediate", ["D2-S1", "D5-S1"], ["5.7"], "4-5 Hours", 225, "Layer 2 Access Defender", [], "MANIFEST_READY"],
  ["D5-S8", "DHCP Snooping", "D5", "Intermediate", ["D4-S1", "D5-S7"], ["5.7"], "3-4 Hours", 200, "Rogue DHCP Defender", [], "MANIFEST_READY"],
  ["D5-S9", "Dynamic ARP Inspection", "D5", "Advanced", ["D5-S8"], ["5.7"], "4-5 Hours", 225, "ARP Spoofing Defender", [], "MANIFEST_READY"],
  ["D5-S10", "Wireless Security", "D5", "Intermediate", ["D2-S10", "D5-S1"], ["5.9", "5.10"], "4-5 Hours", 225, "WPA2/WPA3 Security Engineer", [], "MANIFEST_READY"],

  // DOMAIN 6: AUTOMATION AND PROGRAMMABILITY (6 Sections)
  ["D6-S1", "Automation Fundamentals", "D6", "Beginner", ["D1-S11"], ["6.1"], "3-4 Hours", 175, "Network Automation Explorer", [], "MANIFEST_READY"],
  ["D6-S2", "APIs", "D6", "Intermediate", ["D6-S1"], ["6.4"], "3-4 Hours", 200, "Northbound/Southbound API Analyst", [], "MANIFEST_READY"],
  ["D6-S3", "JSON", "D6", "Beginner", ["D6-S2"], ["6.7"], "2-3 Hours", 150, "Structured Data Specialist", [], "MANIFEST_READY"],
  ["D6-S4", "REST", "D6", "Intermediate", ["D6-S2", "D6-S3"], ["6.4"], "4-5 Hours", 225, "RESTful Network Integrator", [], "MANIFEST_READY"],
  ["D6-S5", "Controllers", "D6", "Intermediate", ["D6-S1"], ["6.2", "6.3"], "4-5 Hours", 225, "SDN Controller Specialist", [], "MANIFEST_READY"],
  ["D6-S6", "SDN Concepts", "D6", "Intermediate", ["D6-S5"], ["6.2", "6.5", "6.6"], "4-5 Hours", 250, "SDN & Intent-Based Architect", [], "MANIFEST_READY"],
];

export const SECTION_REGISTRY: Record<string, SectionManifestEntry> = Object.fromEntries(
  RAW_SECTION_SPECS.map(
    ([
      id,
      title,
      domain,
      difficulty,
      prerequisites,
      blueprint_mapping,
      estimated_duration,
      xp_reward,
      badge_reward,
      simulators,
      status,
    ]) => [
      id,
      {
        id,
        slug: id.toLowerCase(),
        title,
        domain,
        difficulty,
        prerequisites,
        blueprint_mapping,
        estimated_duration,
        xp_reward,
        badge_reward,
        simulators,
        labs: id === "D1-S6" ? { guided: 9, troubleshooting: 6 } : id === "D1-S7" ? { guided: 9, troubleshooting: 7 } : id === "D1-S8" ? { guided: 9, troubleshooting: 7 } : id === "D1-S9" ? { guided: 10, troubleshooting: 9 } : id === "D1-S10" ? { guided: 9, troubleshooting: 7 } : id === "D1-S11" ? { guided: 10, troubleshooting: 7 } : id === "D1-S12" ? { guided: 10, troubleshooting: 8 } : id === "D2-S1" ? { guided: 9, troubleshooting: 7 } : id === "D2-S2" ? { guided: 10, troubleshooting: 7 } : id === "D2-S3" ? { guided: 10, troubleshooting: 7 } : id === "D2-S4" ? { guided: 10, troubleshooting: 7 } : id === "D2-S5" ? { guided: 9, troubleshooting: 6 } : id === "D2-S6" ? { guided: 11, troubleshooting: 8 } : id === "D2-S7" ? { guided: 13, troubleshooting: 8 } : id === "D2-S8" ? { guided: 11, troubleshooting: 8 } : id === "D2-S9" ? { guided: 11, troubleshooting: 8 } : id === "D2-S10" ? { guided: 11, troubleshooting: 8 } : { guided: 6, troubleshooting: 4 },
        quizzes: id === "D1-S6" ? { knowledge_checks: 144, section_quiz: 60, pass_threshold: 80 } : id === "D1-S7" ? { knowledge_checks: 136, section_quiz: 50, pass_threshold: 80 } : id === "D1-S8" ? { knowledge_checks: 160, section_quiz: 60, pass_threshold: 80 } : id === "D1-S9" ? { knowledge_checks: 160, section_quiz: 75, pass_threshold: 80 } : id === "D1-S10" ? { knowledge_checks: 160, section_quiz: 60, pass_threshold: 80 } : id === "D1-S11" ? { knowledge_checks: 160, section_quiz: 70, pass_threshold: 80 } : id === "D1-S12" ? { knowledge_checks: 192, section_quiz: 80, pass_threshold: 80 } : id === "D2-S1" ? { knowledge_checks: 144, section_quiz: 60, pass_threshold: 80 } : id === "D2-S2" ? { knowledge_checks: 144, section_quiz: 60, pass_threshold: 80 } : id === "D2-S3" ? { knowledge_checks: 144, section_quiz: 60, pass_threshold: 80 } : id === "D2-S4" ? { knowledge_checks: 145, section_quiz: 60, pass_threshold: 80 } : id === "D2-S5" ? { knowledge_checks: 128, section_quiz: 60, pass_threshold: 80 } : id === "D2-S6" ? { knowledge_checks: 162, section_quiz: 75, pass_threshold: 80 } : id === "D2-S7" ? { knowledge_checks: 240, section_quiz: 90, pass_threshold: 80 } : id === "D2-S8" ? { knowledge_checks: 180, section_quiz: 80, pass_threshold: 80 } : id === "D2-S9" ? { knowledge_checks: 180, section_quiz: 80, pass_threshold: 80 } : id === "D2-S10" ? { knowledge_checks: 180, section_quiz: 80, pass_threshold: 80 } : { knowledge_checks: 40, section_quiz: 30, pass_threshold: 80 },
        capstones: `${id}-CAPSTONE`,
        status,
        implemented: status === "IMPLEMENTED",
      } satisfies SectionManifestEntry,
    ]
  )
);

export const CCNA_V2_MASTER_MANIFEST = {
  academy: "CyberRange Learning Center",
  certification: "CCNA 200-301",
  version: "ccna-v2" as AcademyVersionKey,
  totalDomains: 6,
  totalSections: Object.keys(SECTION_REGISTRY).length,
  domains: DOMAIN_REGISTRY,
  sections: SECTION_REGISTRY,
  contentBuckets: [
    "lessons",
    "knowledge_checks",
    "flashcards",
    "guided_labs",
    "troubleshooting_labs",
    "interview_prep",
    "cheat_sheets",
    "section_quiz",
    "capstone",
    "simulators",
    "achievements",
  ] as AcademyContentBucket[],
} as const;

export function normalizeDomainSlug(raw?: string | null): DomainKey | null {
  if (!raw) return null;
  const upper = raw.trim().toUpperCase().replace("DOMAIN_", "D");
  if (upper in DOMAIN_REGISTRY) return upper as DomainKey;
  return null;
}

export function normalizeSectionKey(raw?: string | null): string | null {
  if (!raw) return null;
  const upper = raw.trim().toUpperCase();
  if (upper in SECTION_REGISTRY) return upper;
  const match = upper.match(/\b(D[1-6]-S\d{1,2})\b/);
  if (match && match[1] in SECTION_REGISTRY) return match[1];
  return null;
}


export type ManifestDisplayStatus = "LIVE" | "MANIFEST";

export function deriveSectionManifestStatus(
  section: Pick<SectionManifestEntry, "status"> & { implemented?: boolean }
): ManifestDisplayStatus {
  const isImpl =
    typeof section.implemented === "boolean"
      ? section.implemented
      : section.status === "IMPLEMENTED";
  return isImpl ? "LIVE" : "MANIFEST";
}

export function buildSectionWorkspaceHref(sectionId: string, tab?: string): string {
  const normalized = normalizeSectionKey(sectionId) || "D1-S1";
  const sec = SECTION_REGISTRY[normalized];
  const domainSlug = DOMAIN_REGISTRY[sec.domain].slug;
  const base = `/academy/ccna-v2/domain/${domainSlug}/section/${sec.slug}/workspace`;
  return tab ? `${base}?tab=${encodeURIComponent(tab)}` : base;
}

export function buildSectionHref(sectionId: string): string {
  const normalized = normalizeSectionKey(sectionId) || "D1-S1";
  const sec = SECTION_REGISTRY[normalized];
  const domainSlug = DOMAIN_REGISTRY[sec.domain].slug;
  return `/academy/ccna-v2/domain/${domainSlug}/section/${sec.slug}`;
}

export function validateStrictOwnership(params: {
  item: Record<string, any>;
  expectedVersion: AcademyVersionKey;
  expectedDomain: DomainKey;
  expectedSection: string;
}): boolean {
  const { item, expectedVersion, expectedDomain, expectedSection } = params;
  const itemVersion = (item.academyVersion || item.version || "ccna-v2").toLowerCase();
  if (itemVersion !== expectedVersion) return false;

  const ownerSection =
    normalizeSectionKey(item.section) ||
    normalizeSectionKey(item.section_id) ||
    normalizeSectionKey(item.sectionId) ||
    normalizeSectionKey(item.code) ||
    normalizeSectionKey(item.id) ||
    normalizeSectionKey(item.slug);

  if (!ownerSection) return false;
  const meta = SECTION_REGISTRY[ownerSection];
  if (!meta || meta.domain !== expectedDomain) return false;
  return ownerSection === expectedSection;
}

export function isolateStrictSectionResources(
  rawBundle: Record<string, any>,
  sectionId: string
) {
  const normalized = normalizeSectionKey(sectionId) || "D1-S1";
  const sectionMeta = SECTION_REGISTRY[normalized];

  const filterList = (arr: any[]) =>
    (Array.isArray(arr) ? arr : []).filter((item) =>
      validateStrictOwnership({
        item,
        expectedVersion: "ccna-v2",
        expectedDomain: sectionMeta.domain,
        expectedSection: sectionMeta.id,
      })
    );

  return {
    section: sectionMeta,
    domain: DOMAIN_REGISTRY[sectionMeta.domain],
    lessons: filterList(rawBundle?.lessons),
    knowledge_checks: filterList(rawBundle?.knowledge_checks),
    flashcards: filterList(rawBundle?.flashcards),
    guided_labs: filterList(rawBundle?.guided_labs || rawBundle?.labs),
    troubleshooting_labs: filterList(rawBundle?.troubleshooting_labs || rawBundle?.troubleshooting),
    interview_prep: filterList(rawBundle?.interview_prep || rawBundle?.interview_questions),
    cheat_sheets: filterList(rawBundle?.cheat_sheets),
    section_quiz: filterList(rawBundle?.section_quiz || rawBundle?.quizzes),
    capstone: filterList(rawBundle?.capstone || rawBundle?.capstones),
    simulators: sectionMeta.simulators,
    achievements: [sectionMeta.badge_reward],
  };
}


export function resolveBundleItemSectionKey(
  item: Record<string, any>,
  bucket?: string
): string | null {
  const direct =
    normalizeSectionKey(item?.section) ||
    normalizeSectionKey(item?.section_id) ||
    normalizeSectionKey(item?.sectionId) ||
    normalizeSectionKey(item?.code) ||
    normalizeSectionKey(item?.slug);
  if (direct) return direct;

  const textProbe = `${item?.slug || ""} ${item?.title || ""} ${item?.front_prompt || ""}`.toUpperCase();
  const explicitMatch = textProbe.match(/\b(D[1-6]-S(?:1[0-2]|[1-9]))\b/);
  if (explicitMatch) return explicitMatch[1];

  const order = typeof item?.display_order === "number" ? item.display_order : null;
  if (order !== null) {
    if (bucket === "lessons") {
      if (order >= 34 && order < 100) return "D1-S4";
      if (order >= 23 && order < 34) return "D1-S3";
      if (order >= 12 && order < 23) return "D1-S2";
      if (order >= 1 && order < 12) return "D1-S1";
    }
    if (bucket === "flashcards") {
      if (order >= 100 && order < 200) return "D1-S4";
      if (order >= 1 && order < 100) return "D1-S1";
    }
  }
  return null;
}

export function isolateSectionBundleStrict(
  rawBundle: Record<string, any> | null | undefined,
  sectionId: string
) {
  const normalized = normalizeSectionKey(sectionId) || "D1-S1";
  const sectionMeta = SECTION_REGISTRY[normalized];
  const domainMeta = DOMAIN_REGISTRY[sectionMeta.domain];

  const filterBucket = (items: any[] | undefined, bucket: string) =>
    (Array.isArray(items) ? items : []).filter((item) => {
      const ver = String(item?.academyVersion || item?.version || "ccna-v2").toLowerCase();
      if (ver !== "ccna-v2") return false;
      const owner = resolveBundleItemSectionKey(item, bucket);
      if (!owner) return false;
      const ownerMeta = SECTION_REGISTRY[owner];
      if (!ownerMeta || ownerMeta.domain !== sectionMeta.domain) return false;
      return owner === sectionMeta.id;
    });

  const lessons = filterBucket(rawBundle?.lessons, "lessons");
  const knowledge_checks = lessons.flatMap((l: any) =>
    Array.isArray(l?.knowledge_checks)
      ? l.knowledge_checks.map((kc: any) => ({ ...kc, lessonTitle: l.title, section: sectionMeta.id }))
      : []
  );

  return {
    section: sectionMeta,
    domain: domainMeta,
    lessons,
    knowledge_checks,
    flashcards: filterBucket(rawBundle?.flashcards, "flashcards"),
    guided_labs: filterBucket(rawBundle?.guided_labs, "guided_labs"),
    troubleshooting_labs: filterBucket(rawBundle?.troubleshooting_labs, "troubleshooting_labs"),
    interview_questions: filterBucket(rawBundle?.interview_questions, "interview_questions"),
    cheat_sheets: filterBucket(rawBundle?.cheat_sheets, "cheat_sheets"),
    exams: filterBucket(rawBundle?.exams, "exams"),
    capstones: filterBucket(rawBundle?.capstones || rawBundle?.capstone, "capstones"),
    simulators: [...sectionMeta.simulators],
    achievements: [sectionMeta.badge_reward],
  };
}
