import { DOMAIN_REGISTRY, SECTION_REGISTRY } from "./ccnaV2Manifest";

export interface DomainCompletionSpec {
  domainId: string;
  domainTitle: string;
  requiredSections: string[];
  masteryExam: {
    id: string;
    title: string;
    questionCount: number;
    passThresholdPct: number;
    blueprintObjectives: string[];
  };
  readinessReport: {
    id: string;
    title: string;
    metrics: string[];
  };
  analytics: {
    id: string;
    track: string;
    dimensions: string[];
  };
  domainBadge: string;
  domainCapstone: {
    id: string;
    title: string;
    deliverables: string[];
  };
  unlockLogic: {
    nextDomainId: string | null;
    nextDomainTitle: string | null;
    requiresAllSectionsCompleted: boolean;
    requiresMasteryExamPass: boolean;
    requiresCapstoneValidated: boolean;
  };
}

export const DOMAIN_COMPLETION_FRAMEWORK: Record<string, DomainCompletionSpec> = {
  D1: {
    domainId: "D1",
    domainTitle: DOMAIN_REGISTRY.D1?.title ?? "Network Fundamentals",
    requiredSections: [
      "D1-S1", "D1-S2", "D1-S3", "D1-S4", "D1-S5", "D1-S6",
      "D1-S7", "D1-S8", "D1-S9", "D1-S10", "D1-S11", "D1-S12",
    ],
    masteryExam: {
      id: "D1-MASTERY-EXAM",
      title: "Domain 1 Network Fundamentals Mastery Exam",
      questionCount: 100,
      passThresholdPct: 85,
      blueprintObjectives: [
        "1.1", "1.2", "1.3", "1.4", "1.5", "1.6", "1.7", "1.8",
        "1.9", "1.10", "1.11", "1.12", "1.13", "1.14", "1.15",
        "1.16", "1.17", "1.18", "1.19",
      ],
    },
    readinessReport: {
      id: "D1-READINESS-REPORT",
      title: "Domain 1 Certification & Readiness Report",
      metrics: [
        "Sections Completed (12/12)",
        "IPv4 / IPv6 & Transport Accuracy",
        "Protocol & WLAN Diagnostic Score",
        "Virtualization, Cloud & Security Foundation Score",
        "Domain 2 Readiness Index",
      ],
    },
    analytics: {
      id: "D1-ANALYTICS",
      track: "Network Fundamentals & Core Foundations",
      dimensions: [
        "Section Completion Rate",
        "Quiz & Knowledge Check Mastery",
        "Lab & Troubleshooting Pass Rate",
        "XP & Badge Velocity",
      ],
    },
    domainBadge: "Network Fundamentals Master",
    domainCapstone: {
      id: "D1-DOMAIN-CAPSTONE",
      title: "Enterprise Network Foundations & Security Architecture Capstone",
      deliverables: [
        "Addressing & Subnet Plan (IPv4/IPv6)",
        "Transport & Application Protocol Flow Map",
        "Enterprise WLAN & Hybrid Cloud Topology",
        "Layered Security Controls & Risk Matrix",
      ],
    },
    unlockLogic: {
      nextDomainId: "D2",
      nextDomainTitle: DOMAIN_REGISTRY.D2?.title ?? "Network Access",
      requiresAllSectionsCompleted: true,
      requiresMasteryExamPass: true,
      requiresCapstoneValidated: true,
    },
  },
};

export function evaluateDomainCompletion(
  domainId: string,
  completedSectionIds: string[],
  masteryScorePct = 90,
  capstoneValidated = true
) {
  const spec = DOMAIN_COMPLETION_FRAMEWORK[domainId];
  const domainSections = Object.values(SECTION_REGISTRY).filter((s) => s.domain === domainId);
  const completedSet = new Set(completedSectionIds);
  const doneCount = domainSections.filter((s) => completedSet.has(s.id)).length;
  const totalCount = domainSections.length;
  const progressPct = totalCount > 0 ? Math.round((doneCount / totalCount) * 100) : 0;
  const sectionsReady = doneCount === totalCount && totalCount > 0;
  const examPassed = masteryScorePct >= (spec?.masteryExam.passThresholdPct ?? 85);
  const nextDomainUnlocked =
    Boolean(spec?.unlockLogic.nextDomainId) &&
    (!spec?.unlockLogic.requiresAllSectionsCompleted || sectionsReady) &&
    (!spec?.unlockLogic.requiresMasteryExamPass || examPassed) &&
    (!spec?.unlockLogic.requiresCapstoneValidated || capstoneValidated);

  return {
    domainId,
    spec,
    doneCount,
    totalCount,
    progressPct,
    sectionsReady,
    examPassed,
    capstoneValidated,
    nextDomainUnlocked,
    unlockedDomainId: nextDomainUnlocked ? spec?.unlockLogic.nextDomainId ?? null : null,
    unlockedDomainTitle: nextDomainUnlocked ? spec?.unlockLogic.nextDomainTitle ?? null : null,
  };
}
