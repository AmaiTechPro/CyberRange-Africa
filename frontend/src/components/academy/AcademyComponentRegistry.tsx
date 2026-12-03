"use client";

import React from "react";
import { AcademyRenderingEngine } from "./AcademyRenderingEngine";
import { IPv4MasteryStudio } from "./IPv4MasteryStudio";
import {
  EthernetFrameVisualizer,
  SwitchForwardingSimulator,
  DomainBoundaryExplorer,
} from "./EthernetSwitchingSimulators";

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
    description: "Unified CyberRange Academy curriculum hub.",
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
