"use client";

import React from "react";
import { AcademyRenderingEngine } from "./AcademyRenderingEngine";
import {
  DTPNegotiationSimulator,
  ModeCompatibilityMatrixExplorer,
  TrunkNegotiationVisualizer,
  DTPPacketAnalyzer,
  SwitchPortStateExplorer,
  TrunkFormationSimulator,
  EnterpriseDTPPlanner,
  DTPTroubleshootingSimulator,
} from "./D2S5DtpWorkbenches";

import { IPv4MasteryStudio } from "./IPv4MasteryStudio";
import {
  IPv6AddressExplorer,
  IPv6CompressionTrainer,
  IPv6ExpansionTrainer,
  EUI64Generator,
  NeighborDiscoveryVisualizer,
  SLAACSimulator,
  IPv6PacketAnalyzer,
  DualStackExplorer,
  IPv6RouteVisualizer,
} from "./D1S6IPv6Workbenches";
import {
  EthernetFrameVisualizer,
  SwitchForwardingSimulator,
  DomainBoundaryExplorer,
} from "./EthernetSwitchingSimulators";
import {
  D2S1CompleteWorkbenchSuite,
  SwitchSimulator,
  MacLearningSimulator,
  CamTableExplorer,
  FrameForwardingVisualizer,
  BroadcastExplorer,
  UnknownUnicastSimulator,
  SwitchDecisionEngine,
  Layer2PacketVisualizer,
  EnterpriseSwitchingExplorer,
  CamAgingSimulator,
} from "./D2S1SwitchingWorkbenches";
import {
  D2S2CompleteWorkbenchSuite,
  VlanExplorer,

  BroadcastDomainVisualizer,
  VlanSegmentationSimulator,
  AccessPortSimulator,
  EnterpriseVlanPlanner,
  VlanMembershipExplorer,
  TrafficSegmentationVisualizer,
  NetworkSegmentationDesigner,
  VlanSecurityAnalyzer,
  VlanTroubleshootingSimulator,
} from "./D2S2VlanWorkbenches";
import {
  EnterpriseVlanDesigner,
  DepartmentSegmentationSimulator,
  CampusNetworkPlanner,
  VlanBlueprintBuilder,
  GuestNetworkPlanner,
  VoiceVlanArchitect,
  ManagementVlanPlanner,
  IoTSegmentationExplorer,
  VlanSecurityDesigner,
  ScalabilityAnalyzer,
} from "./D2S3VlanDesignWorkbenches";
import {
  Frame8021QVisualizer,
  TrunkLinkSimulator,
  TaggedFrameExplorer,
  NativeVlanAnalyzer,
  VlanTransportVisualizer,
  TrunkVerificationExplorer,
  AllowedVlanSimulator,
  EnterpriseTrunkDesigner,
  MultiSwitchTrafficExplorer,
  TrunkTroubleshootingSimulator,
} from "./D2S4TrunkingWorkbenches";

export interface AcademyRegistryEntry {
  id: string;
  category: "CORE_VIEWER" | "ASSESSMENT" | "VISUALIZER" | "DASHBOARD";
  description: string;
  supportsSections: string[];
  render?: (props?: any) => React.ReactNode;
}

export const ACADEMY_COMPONENT_REGISTRY: Record<string, AcademyRegistryEntry> = {
  AcademyRenderingEngine: {
    id: "AcademyRenderingEngine",
    category: "CORE_VIEWER",
    description: "Renders Concept, Exam Alert, Troubleshooting, Real World, Career, and Lab cards with Framer Motion and ReactFlow.",
    supportsSections: ["D1-S1", "D1-S2", "D1-S3", "D1-S4"],
    render: (props) => <AcademyRenderingEngine {...props} />,
  },
  IPv6AddressExplorer: { id: "IPv6AddressExplorer", category: "VISUALIZER", description: "128-bit IPv6 hextet and nibble explorer.", supportsSections: ["D1-S6"], render: (p) => <IPv6AddressExplorer {...p} /> },
  IPv6CompressionTrainer: { id: "IPv6CompressionTrainer", category: "VISUALIZER", description: "RFC 5952 IPv6 zero-compression trainer.", supportsSections: ["D1-S6"], render: (p) => <IPv6CompressionTrainer {...p} /> },
  IPv6ExpansionTrainer: { id: "IPv6ExpansionTrainer", category: "VISUALIZER", description: "128-bit IPv6 expansion trainer.", supportsSections: ["D1-S6"], render: (p) => <IPv6ExpansionTrainer {...p} /> },
  EUI64Generator: { id: "EUI64Generator", category: "VISUALIZER", description: "Modified EUI-64 interface ID calculator.", supportsSections: ["D1-S6"], render: (p) => <EUI64Generator {...p} /> },
  NeighborDiscoveryVisualizer: { id: "NeighborDiscoveryVisualizer", category: "VISUALIZER", description: "ICMPv6 Neighbor Discovery (RS/RA/NS/NA/DAD) visualizer.", supportsSections: ["D1-S6"], render: (p) => <NeighborDiscoveryVisualizer {...p} /> },
  SLAACSimulator: { id: "SLAACSimulator", category: "VISUALIZER", description: "SLAAC & DHCPv6 A/O/M flag simulator.", supportsSections: ["D1-S6"], render: (p) => <SLAACSimulator {...p} /> },
  IPv6PacketAnalyzer: { id: "IPv6PacketAnalyzer", category: "VISUALIZER", description: "40-byte fixed IPv6 header analyzer.", supportsSections: ["D1-S6"], render: (p) => <IPv6PacketAnalyzer {...p} /> },
  DualStackExplorer: { id: "DualStackExplorer", category: "VISUALIZER", description: "Dual-stack Cisco IOS configuration explorer.", supportsSections: ["D1-S6"], render: (p) => <DualStackExplorer {...p} /> },
  IPv6RouteVisualizer: { id: "IPv6RouteVisualizer", category: "VISUALIZER", description: "IPv6 static routing & link-local next-hop visualizer.", supportsSections: ["D1-S6"], render: (p) => <IPv6RouteVisualizer {...p} /> },
  IPv4MasteryStudio: {
    id: "IPv4MasteryStudio",
    category: "VISUALIZER",
    description: "10 interactive IPv4, binary, CIDR, FLSM/VLSM, enterprise planning, packet analysis tools and 100 subnetting challenges.",
    supportsSections: ["D1-S5"],
    render: (props) => <IPv4MasteryStudio {...props} />,
  },
  LessonViewer: {
    id: "LessonViewer",
    category: "CORE_VIEWER",
    description: "Renders structured markdown sections, CLI blocks, diagrams, and Boson knowledge checks.",
    supportsSections: ["D1-S1", "D1-S2", "D1-S3", "D1-S4"],
  },
  KnowledgeCheckEngine: {
    id: "KnowledgeCheckEngine",
    category: "ASSESSMENT",
    description: "Interactive lesson knowledge check evaluator with Boson-style distractor breakdowns.",
    supportsSections: ["D1-S1", "D1-S2", "D1-S3", "D1-S4"],
  },
  FlashcardViewer: {
    id: "FlashcardViewer",
    category: "CORE_VIEWER",
    description: "Active recall flip-deck with CLI syntax hints and mastery tracking.",
    supportsSections: ["D1-S1", "D1-S2", "D1-S3", "D1-S4"],
  },
  QuizEngine: {
    id: "QuizEngine",
    category: "ASSESSMENT",
    description: "40-question timed section assessment with Boson-level explanations and exam traps.",
    supportsSections: ["D1-S1", "D1-S2", "D1-S3", "D1-S4"],
  },
  LabPlayer: {
    id: "LabPlayer",
    category: "CORE_VIEWER",
    description: "Step-by-step guided Ethernet & switching topology labs with PFVE verification.",
    supportsSections: ["D1-S1", "D1-S2", "D1-S3", "D1-S4"],
  },
  TroubleshootingPlayer: {
    id: "TroubleshootingPlayer",
    category: "CORE_VIEWER",
    description: "Break-fix NOC troubleshooting tickets for unknown MAC flooding and LAN failures.",
    supportsSections: ["D1-S1", "D1-S2", "D1-S3", "D1-S4"],
  },
  DiagramExplorer: {
    id: "DiagramExplorer",
    category: "VISUALIZER",
    description: "Dispatches interactive Ethernet & LAN switching simulators based on lesson context.",
    supportsSections: ["D1-S1", "D1-S2", "D1-S3", "D1-S4"],
  },
  InterviewPrepViewer: {
    id: "InterviewPrepViewer",
    category: "CORE_VIEWER",
    description: "NOC L1/L2 technical interview Q&A with talking points and follow-up probes.",
    supportsSections: ["D1-S1", "D1-S2", "D1-S3", "D1-S4"],
  },
  CheatSheetViewer: {
    id: "CheatSheetViewer",
    category: "CORE_VIEWER",
    description: "Quick reference tables and Cisco IOS show/debug command matrices.",
    supportsSections: ["D1-S1", "D1-S2", "D1-S3", "D1-S4"],
  },
  CapstonePlayer: {
    id: "CapstonePlayer",
    category: "ASSESSMENT",
    description: "Small Office Ethernet Network architecture & traffic analysis capstone.",
    supportsSections: ["D1-S4"],
  },
  ProgressTracker: {
    id: "ProgressTracker",
    category: "DASHBOARD",
    description: "Tracks completed lessons, checks, flashcards, labs, XP, and Ethernet Explorer I badge.",
    supportsSections: ["D1-S1", "D1-S2", "D1-S3", "D1-S4"],
  },
  AcademyDashboard: {
    id: "AcademyDashboard",
    category: "DASHBOARD",
    description: "Unified CyberRange Learning Center curriculum hub.",
    supportsSections: ["D1-S1", "D1-S2", "D1-S3", "D1-S4"],
  },
  ReadinessDashboard: {
    id: "ReadinessDashboard",
    category: "DASHBOARD",
    description: "CCNA Domain 1.0 exam readiness telemetry across objectives 1.1–1.16.",
    supportsSections: ["D1-S1", "D1-S2", "D1-S3", "D1-S4"],
  },
  SearchEngine: {
    id: "SearchEngine",
    category: "CORE_VIEWER",
    description: "Cross-curriculum instant search across lessons, flashcards, labs, and cheat sheets.",
    supportsSections: ["D1-S1", "D1-S2", "D1-S3", "D1-S4"],
  },
  AnalyticsDashboard: {
    id: "AnalyticsDashboard",
    category: "DASHBOARD",
    description: "Domain mastery breakdown by cognitive level and artifact category.",
    supportsSections: ["D1-S1", "D1-S2", "D1-S3", "D1-S4"],
  },
  D2S1CompleteWorkbenchSuite: { id: "D2S1CompleteWorkbenchSuite", category: "VISUALIZER", description: "Complete 10-tool Switching Fundamentals Master Studio suite.", supportsSections: ["D2-S1"], render: () => <D2S1CompleteWorkbenchSuite /> },
  SwitchSimulator: { id: "SwitchSimulator", category: "VISUALIZER", description: "Store-and-Forward vs Cut-Through switch pipeline simulator.", supportsSections: ["D2-S1"], render: () => <SwitchSimulator /> },
  MacLearningSimulator: { id: "MacLearningSimulator", category: "VISUALIZER", description: "Live Source MAC learning & CAM table simulator.", supportsSections: ["D2-S1"], render: () => <MacLearningSimulator /> },
  CamTableExplorer: { id: "CamTableExplorer", category: "VISUALIZER", description: "Cisco IOS CAM table explorer.", supportsSections: ["D2-S1"], render: () => <CamTableExplorer /> },
  FrameForwardingVisualizer: { id: "FrameForwardingVisualizer", category: "VISUALIZER", description: "4-stage Layer 2 frame forwarding visualizer.", supportsSections: ["D2-S1"], render: () => <FrameForwardingVisualizer /> },
  BroadcastExplorer: { id: "BroadcastExplorer", category: "VISUALIZER", description: "Collision & broadcast domain boundary explorer.", supportsSections: ["D2-S1"], render: () => <BroadcastExplorer /> },
  UnknownUnicastSimulator: { id: "UnknownUnicastSimulator", category: "VISUALIZER", description: "Unknown unicast flooding vs return reply simulator.", supportsSections: ["D2-S1"], render: () => <UnknownUnicastSimulator /> },
  SwitchDecisionEngine: { id: "SwitchDecisionEngine", category: "VISUALIZER", description: "Interactive 4-outcome switch forwarding decision engine.", supportsSections: ["D2-S1"], render: () => <SwitchDecisionEngine /> },
  Layer2PacketVisualizer: { id: "Layer2PacketVisualizer", category: "VISUALIZER", description: "Multi-switch end-to-end frame journey visualizer.", supportsSections: ["D2-S1"], render: () => <Layer2PacketVisualizer /> },
  EnterpriseSwitchingExplorer: { id: "EnterpriseSwitchingExplorer", category: "VISUALIZER", description: "Enterprise Three-Tier campus switching explorer.", supportsSections: ["D2-S1"], render: () => <EnterpriseSwitchingExplorer /> },
  CamAgingSimulator: { id: "CamAgingSimulator", category: "VISUALIZER", description: "300-second dynamic CAM aging timer simulator.", supportsSections: ["D2-S1"], render: () => <CamAgingSimulator /> },
  D2S2CompleteWorkbenchSuite: { id: "D2S2CompleteWorkbenchSuite", category: "VISUALIZER", description: "Complete 10-tool VLAN Fundamentals Master Studio suite.", supportsSections: ["D2-S2"], render: () => <D2S2CompleteWorkbenchSuite /> },
  VlanExplorer: { id: "VlanExplorer", category: "VISUALIZER", description: "12-bit IEEE 802.1Q VLAN ID explorer.", supportsSections: ["D2-S2"], render: () => <VlanExplorer /> },
  BroadcastDomainVisualizer: { id: "BroadcastDomainVisualizer", category: "VISUALIZER", description: "Single vs Multi-VLAN broadcast domain visualizer.", supportsSections: ["D2-S2"], render: () => <BroadcastDomainVisualizer /> },
  VlanSegmentationSimulator: { id: "VlanSegmentationSimulator", category: "VISUALIZER", description: "Layer 2 VLAN isolation simulator.", supportsSections: ["D2-S2"], render: () => <VlanSegmentationSimulator /> },
  AccessPortSimulator: { id: "AccessPortSimulator", category: "VISUALIZER", description: "Access port & Voice VLAN simulator.", supportsSections: ["D2-S2"], render: () => <AccessPortSimulator /> },
  EnterpriseVlanPlanner: { id: "EnterpriseVlanPlanner", category: "VISUALIZER", description: "Enterprise 6-department VLAN matrix planner.", supportsSections: ["D2-S2"], render: () => <EnterpriseVlanPlanner /> },
  VlanMembershipExplorer: { id: "VlanMembershipExplorer", category: "VISUALIZER", description: "Cisco IOS switchport membership explorer.", supportsSections: ["D2-S2"], render: () => <VlanMembershipExplorer /> },
  TrafficSegmentationVisualizer: { id: "TrafficSegmentationVisualizer", category: "VISUALIZER", description: "End-to-end VLAN traffic flow stepper.", supportsSections: ["D2-S2"], render: () => <TrafficSegmentationVisualizer /> },
  NetworkSegmentationDesigner: { id: "NetworkSegmentationDesigner", category: "VISUALIZER", description: "VLAN subnet & broadcast sizing designer.", supportsSections: ["D2-S2"], render: () => <NetworkSegmentationDesigner /> },
  VlanSecurityAnalyzer: { id: "VlanSecurityAnalyzer", category: "VISUALIZER", description: "VLAN hopping & port hardening analyzer.", supportsSections: ["D2-S2"], render: () => <VlanSecurityAnalyzer /> },
  VlanTroubleshootingSimulator: { id: "VlanTroubleshootingSimulator", category: "VISUALIZER", description: "NOC VLAN fault triage simulator.", supportsSections: ["D2-S2"], render: () => <VlanTroubleshootingSimulator /> },
  EnterpriseVlanDesigner: { id: "EnterpriseVlanDesigner", category: "VISUALIZER", description: "Enterprise multi-tier VLAN architecture & IOS blueprint designer.", supportsSections: ["D2-S3"], render: () => <EnterpriseVlanDesigner /> },
  DepartmentSegmentationSimulator: { id: "DepartmentSegmentationSimulator", category: "VISUALIZER", description: "Departmental VLAN isolation & ACL policy simulator.", supportsSections: ["D2-S3"], render: () => <DepartmentSegmentationSimulator /> },
  CampusNetworkPlanner: { id: "CampusNetworkPlanner", category: "VISUALIZER", description: "Multi-floor Local VLAN campus & Distribution SVI planner.", supportsSections: ["D2-S3"], render: () => <CampusNetworkPlanner /> },
  VlanBlueprintBuilder: { id: "VlanBlueprintBuilder", category: "VISUALIZER", description: "Octet-matched 10-block enterprise VLAN numbering builder.", supportsSections: ["D2-S3"], render: () => <VlanBlueprintBuilder /> },
  GuestNetworkPlanner: { id: "GuestNetworkPlanner", category: "VISUALIZER", description: "Zero-trust Guest Wi-Fi DMZ & RFC1918 isolation planner.", supportsSections: ["D2-S3"], render: () => <GuestNetworkPlanner /> },
  VoiceVlanArchitect: { id: "VoiceVlanArchitect", category: "VISUALIZER", description: "Single-drop Data + Voice VLAN (CoS 5 / CDP) architect.", supportsSections: ["D2-S3"], render: () => <VoiceVlanArchitect /> },
  ManagementVlanPlanner: { id: "ManagementVlanPlanner", category: "VISUALIZER", description: "Hardened VLAN 99 SVI & NOC SSH bastion planner.", supportsSections: ["D2-S3"], render: () => <ManagementVlanPlanner /> },
  IoTSegmentationExplorer: { id: "IoTSegmentationExplorer", category: "VISUALIZER", description: "Zero-trust IoT & building facilities VLAN segmentation explorer.", supportsSections: ["D2-S3"], render: () => <IoTSegmentationExplorer /> },
  VlanSecurityDesigner: { id: "VlanSecurityDesigner", category: "VISUALIZER", description: "Native VLAN 998, Blackhole 999 & DTP hardening designer.", supportsSections: ["D2-S3"], render: () => <VlanSecurityDesigner /> },
  ScalabilityAnalyzer: { id: "ScalabilityAnalyzer", category: "VISUALIZER", description: "3-year host growth & <=250 broadcast domain capacity analyzer.", supportsSections: ["D2-S3"], render: () => <ScalabilityAnalyzer /> },
  Frame8021QVisualizer: { id: "Frame8021QVisualizer", category: "VISUALIZER", description: "IEEE 802.1Q frame tag & TCI visualizer.", supportsSections: ["D2-S4"], render: () => <Frame8021QVisualizer /> },
  TrunkLinkSimulator: { id: "TrunkLinkSimulator", category: "VISUALIZER", description: "Trunk link mode & DTP simulator.", supportsSections: ["D2-S4"], render: () => <TrunkLinkSimulator /> },
  TaggedFrameExplorer: { id: "TaggedFrameExplorer", category: "VISUALIZER", description: "Tagged frame hop-by-hop explorer.", supportsSections: ["D2-S4"], render: () => <TaggedFrameExplorer /> },
  NativeVlanAnalyzer: { id: "NativeVlanAnalyzer", category: "VISUALIZER", description: "Native VLAN & PVID mismatch analyzer.", supportsSections: ["D2-S4"], render: () => <NativeVlanAnalyzer /> },
  VlanTransportVisualizer: { id: "VlanTransportVisualizer", category: "VISUALIZER", description: "3-gate VLAN trunk transport visualizer.", supportsSections: ["D2-S4"], render: () => <VlanTransportVisualizer /> },
  TrunkVerificationExplorer: { id: "TrunkVerificationExplorer", category: "VISUALIZER", description: "IOS trunk verification explorer.", supportsSections: ["D2-S4"], render: () => <TrunkVerificationExplorer /> },
  AllowedVlanSimulator: { id: "AllowedVlanSimulator", category: "VISUALIZER", description: "Allowed VLAN list & overwrite simulator.", supportsSections: ["D2-S4"], render: () => <AllowedVlanSimulator /> },
  EnterpriseTrunkDesigner: { id: "EnterpriseTrunkDesigner", category: "VISUALIZER", description: "Hardened enterprise trunk designer.", supportsSections: ["D2-S4"], render: () => <EnterpriseTrunkDesigner /> },
  MultiSwitchTrafficExplorer: { id: "MultiSwitchTrafficExplorer", category: "VISUALIZER", description: "Multi-switch VLAN traffic explorer.", supportsSections: ["D2-S4"], render: () => <MultiSwitchTrafficExplorer /> },
  TrunkTroubleshootingSimulator: { id: "TrunkTroubleshootingSimulator", category: "VISUALIZER", description: "NOC trunk troubleshooting simulator.", supportsSections: ["D2-S4"], render: () => <TrunkTroubleshootingSimulator /> },
  DTPNegotiationSimulator: { id: "DTPNegotiationSimulator", category: "VISUALIZER", description: "Interactive DTP mode negotiation simulator.", supportsSections: ["D2-S5"], render: () => <DTPNegotiationSimulator /> },
  ModeCompatibilityMatrixExplorer: { id: "ModeCompatibilityMatrixExplorer", category: "VISUALIZER", description: "DTP 5x5 mode compatibility matrix explorer.", supportsSections: ["D2-S5"], render: () => <ModeCompatibilityMatrixExplorer /> },
  TrunkNegotiationVisualizer: { id: "TrunkNegotiationVisualizer", category: "VISUALIZER", description: "Step-by-step DTP trunk negotiation visualizer.", supportsSections: ["D2-S5"], render: () => <TrunkNegotiationVisualizer /> },
  DTPPacketAnalyzer: { id: "DTPPacketAnalyzer", category: "VISUALIZER", description: "Wire-level DTP multicast frame & TLV analyzer.", supportsSections: ["D2-S5"], render: () => <DTPPacketAnalyzer /> },
  SwitchPortStateExplorer: { id: "SwitchPortStateExplorer", category: "VISUALIZER", description: "Administrative vs operational switchport state explorer.", supportsSections: ["D2-S5"], render: () => <SwitchPortStateExplorer /> },
  TrunkFormationSimulator: { id: "TrunkFormationSimulator", category: "VISUALIZER", description: "Automatic trunk formation rule simulator.", supportsSections: ["D2-S5"], render: () => <TrunkFormationSimulator /> },
  EnterpriseDTPPlanner: { id: "EnterpriseDTPPlanner", category: "VISUALIZER", description: "Enterprise nonegotiate hardening planner.", supportsSections: ["D2-S5"], render: () => <EnterpriseDTPPlanner /> },
  DTPTroubleshootingSimulator: { id: "DTPTroubleshootingSimulator", category: "VISUALIZER", description: "NOC DTP fault troubleshooting simulator.", supportsSections: ["D2-S5"], render: () => <DTPTroubleshootingSimulator /> },

  EthernetFrameVisualizer: {
    id: "EthernetFrameVisualizer",
    category: "VISUALIZER",
    description: "Interactive IEEE 802.3 / Ethernet II byte-level frame & MAC bit decoder.",
    supportsSections: ["D1-S4"],
    render: () => <EthernetFrameVisualizer />,
  },
  MacTableVisualizer: {
    id: "MacTableVisualizer",
    category: "VISUALIZER",
    description: "Interactive CAM table state and aging timer visualizer.",
    supportsSections: ["D1-S4"],
    render: () => <SwitchForwardingSimulator />,
  },
  SwitchForwardingSimulator: {
    id: "SwitchForwardingSimulator",
    category: "VISUALIZER",
    description: "Live frame injection simulator for MAC learning, forwarding, and flooding.",
    supportsSections: ["D1-S4"],
    render: () => <SwitchForwardingSimulator />,
  },
  CollisionDomainExplorer: {
    id: "CollisionDomainExplorer",
    category: "VISUALIZER",
    description: "Interactive collision domain boundary analyzer.",
    supportsSections: ["D1-S4"],
    render: () => <DomainBoundaryExplorer />,
  },
  BroadcastDomainExplorer: {
    id: "BroadcastDomainExplorer",
    category: "VISUALIZER",
    description: "Interactive broadcast domain boundary analyzer.",
    supportsSections: ["D1-S4"],
    render: () => <DomainBoundaryExplorer />,
  },
};

export function renderLessonVisualizersForSlug(slug: string, title: string) {
  const s = `${slug} ${title}`.toLowerCase();
  if (s.includes("frame") || s.includes("mac-address") || s.includes("standard") || s.includes("unicast") || s.includes("multicast")) {
    return <EthernetFrameVisualizer />;
  }
  if (s.includes("switch") || s.includes("learning") || s.includes("forward") || s.includes("flood") || s.includes("table") || s.includes("enterprise-ethernet")) {
    return <SwitchForwardingSimulator />;
  }
  if (s.includes("collision") || s.includes("broadcast")) {
    return <DomainBoundaryExplorer />;
  }
  return null;
}
