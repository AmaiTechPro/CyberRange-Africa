export type SectionId = "D1-S1" | "D1-S2" | "D1-S3" | "D1-S4" | "D1-S5" | "D2-S1";

export type IsolatedResourceType =
  | "lessons"
  | "flashcards"
  | "labs"
  | "troubleshooting"
  | "interview_questions"
  | "cheat_sheets"
  | "quizzes"
  | "capstones"
  | "simulators"
  | "achievements";

export interface SectionIdentityRecord {
  sectionId: SectionId;
  domainCode: string;
  title: string;
  order: number;
  allowedSimulatorIds: string[];
  achievementId: string;
}

export const SECTION_REGISTRY: Record<SectionId, SectionIdentityRecord> = {
  "D1-S1": {
    sectionId: "D1-S1",
    domainCode: "DOMAIN_1",
    title: "Introduction to Networking",
    order: 1,
    allowedSimulatorIds: [],
    achievementId: "ACH-D1-S1",
  },
  "D1-S2": {
    sectionId: "D1-S2",
    domainCode: "DOMAIN_1",
    title: "Network Components and Topology Architectures",
    order: 2,
    allowedSimulatorIds: [],
    achievementId: "ACH-D1-S2",
  },
  "D1-S3": {
    sectionId: "D1-S3",
    domainCode: "DOMAIN_1",
    title: "OSI and TCP/IP Models",
    order: 3,
    allowedSimulatorIds: [],
    achievementId: "ACH-D1-S3",
  },
  "D1-S4": {
    sectionId: "D1-S4",
    domainCode: "DOMAIN_1",
    title: "Ethernet Fundamentals and LAN Switching Basics",
    order: 4,
    allowedSimulatorIds: ["EthernetFrameVisualizer", "MacLearningSimulator"],
    achievementId: "ACH-D1-S4",
  },
  "D1-S5": {
    sectionId: "D1-S5",
    domainCode: "DOMAIN_1",
    title: "IPv4 Mastery Studio",
    order: 5,
    allowedSimulatorIds: ["IPv4MasteryStudio"],
    achievementId: "ACH-D1-S5-IPV4-ARCHITECT-I",
  },
  "D2-S1": {
    sectionId: "D2-S1",
    domainCode: "DOMAIN_2",
    title: "Switching Fundamentals Master Studio",
    order: 13,
    allowedSimulatorIds: [
      "D2S1CompleteWorkbenchSuite",
      "SwitchSimulator",
      "MacLearningSimulator",
      "CamTableExplorer",
      "FrameForwardingVisualizer",
      "BroadcastExplorer",
      "UnknownUnicastSimulator",
      "SwitchDecisionEngine",
      "Layer2PacketVisualizer",
      "EnterpriseSwitchingExplorer",
      "CamAgingSimulator",
    ],
    achievementId: "ACH-D2-S1-SWITCHING-FUNDAMENTALS-I",
  },
};

export function normalizeSectionId(raw?: string | null): SectionId | null {
  if (!raw) return null;
  const upper = raw.trim().toUpperCase();
  if (upper in SECTION_REGISTRY) {
    return upper as SectionId;
  }
  const match = upper.match(/\b(D\d+-S\d+)\b/);
  if (match && match[1] in SECTION_REGISTRY) {
    return match[1] as SectionId;
  }
  return null;
}

export function inferItemSectionId(item: Record<string, any>): SectionId | null {
  const direct =
    normalizeSectionId(item.section_id) ||
    normalizeSectionId(item.sectionId) ||
    normalizeSectionId(item.section_code);
  if (direct) return direct;

  const haystack = `${item.code || ""} ${item.id || ""} ${item.slug || ""} ${item.lesson_code || ""}`;
  return normalizeSectionId(haystack);
}

export function validateContentOwnership<T extends Record<string, any>>(
  items: T[],
  targetSection: SectionId,
  resourceType: IsolatedResourceType
): { valid: T[]; rejectedCount: number } {
  const valid: T[] = [];
  let rejectedCount = 0;

  for (const item of items || []) {
    const owner = inferItemSectionId(item);
    if (owner === targetSection) {
      valid.push(item);
    } else {
      rejectedCount += 1;
      if (process.env.NODE_ENV !== "production") {
        console.warn(
          `[SectionIsolation] Blocked ${resourceType} item (${item.id || item.code || "unknown"}) owned by ${owner || "UNOWNED"} while viewing ${targetSection}`
        );
      }
    }
  }

  return { valid, rejectedCount };
}

export function isolateSectionBundle<T extends Record<string, any[]>>(
  bundle: T,
  targetSection: SectionId
) {
  const buckets: IsolatedResourceType[] = [
    "lessons",
    "flashcards",
    "labs",
    "troubleshooting",
    "interview_questions",
    "cheat_sheets",
    "quizzes",
    "capstones",
    "simulators",
    "achievements",
  ];

  const isolated: Record<string, any[]> = {};
  const auditReport: Record<string, { kept: number; blocked: number }> = {};

  for (const key of buckets) {
    const rawArr = Array.isArray(bundle?.[key]) ? bundle[key] : [];
    const { valid, rejectedCount } = validateContentOwnership(rawArr, targetSection, key);
    isolated[key] = valid;
    auditReport[key] = { kept: valid.length, blocked: rejectedCount };
  }

  return {
    section: SECTION_REGISTRY[targetSection],
    isolated,
    auditReport,
  };
}

export function validateAcademyRoute(params: {
  domainCode?: string;
  sectionId?: string | null;
}): { ok: boolean; normalizedSection: SectionId | null; reason?: string } {
  const domain = (params.domainCode || "").trim().toUpperCase();
  if (!domain) {
    return { ok: false, normalizedSection: null, reason: "Missing domain code" };
  }
  if (!params.sectionId) {
    return { ok: true, normalizedSection: null };
  }
  const normalized = normalizeSectionId(params.sectionId);
  if (!normalized) {
    return {
      ok: false,
      normalizedSection: null,
      reason: `Unknown or invalid section identifier: ${params.sectionId}`,
    };
  }
  const meta = SECTION_REGISTRY[normalized];
  if (meta.domainCode !== domain) {
    return {
      ok: false,
      normalizedSection: normalized,
      reason: `Section ${normalized} belongs to ${meta.domainCode}, not ${domain}`,
    };
  }
  return { ok: true, normalizedSection: normalized };
}

export function checkNavigationConsistency(params: {
  activeSection: SectionId;
  activeLessonSection?: string | null;
  renderedSimulatorIds?: string[];
}): { consistent: boolean; issues: string[] } {
  const issues: string[] = [];
  const allowedSims = new Set(SECTION_REGISTRY[params.activeSection].allowedSimulatorIds);

  if (params.activeLessonSection) {
    const lessonSec = normalizeSectionId(params.activeLessonSection);
    if (lessonSec && lessonSec !== params.activeSection) {
      issues.push(
        `Active lesson belongs to ${lessonSec}, which conflicts with active section ${params.activeSection}.`
      );
    }
  }

  for (const simId of params.renderedSimulatorIds || []) {
    if (!allowedSims.has(simId)) {
      issues.push(
        `Simulator ${simId} is not allowed in section ${params.activeSection}.`
      );
    }
  }

  return {
    consistent: issues.length === 0,
    issues,
  };
}
