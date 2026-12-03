export type AcademyVersionId = "v2" | "v1";
export type Domain1SectionId = "D1-S1" | "D1-S2" | "D1-S3" | "D1-S4";

export interface HierarchyNode {
  id: string;
  label: string;
  level: "ACADEMY" | "VERSION" | "DOMAIN" | "SECTION";
  parentId?: string;
  href?: string;
}

export interface SectionHierarchyDefinition {
  sectionId: Domain1SectionId;
  versionId: AcademyVersionId;
  domainCode: "DOMAIN_1";
  order: number;
  title: string;
  summary: string;
  allowedSimulators: string[];
  achievementKey: string;
  promotedResourceIds: string[];
}

export const DOMAIN_1_SECTIONS_HIERARCHY: Record<Domain1SectionId, SectionHierarchyDefinition> = {
  "D1-S1": {
    sectionId: "D1-S1",
    versionId: "v2",
    domainCode: "DOMAIN_1",
    order: 1,
    title: "Introduction to Networking",
    summary: "Foundational hosts, end devices, intermediaries, media, and network roles.",
    allowedSimulators: [],
    achievementKey: "BADGE_D1_S1_FOUNDATIONS",
    promotedResourceIds: [],
  },
  "D1-S2": {
    sectionId: "D1-S2",
    versionId: "v2",
    domainCode: "DOMAIN_1",
    order: 2,
    title: "Network Components and Topology Architectures",
    summary: "LAN/WAN topologies, physical vs. logical layouts, routers, switches, firewalls, and access points.",
    allowedSimulators: [],
    achievementKey: "BADGE_D1_S2_TOPOLOGIES",
    promotedResourceIds: [],
  },
  "D1-S3": {
    sectionId: "D1-S3",
    versionId: "v2",
    domainCode: "DOMAIN_1",
    order: 3,
    title: "OSI and TCP/IP Models",
    summary: "7-layer OSI model vs. 4-layer TCP/IP suite, encapsulation, de-encapsulation, and PDUs.",
    allowedSimulators: [],
    achievementKey: "BADGE_D1_S3_MODELS_PDU",
    promotedResourceIds: [],
  },
  "D1-S4": {
    sectionId: "D1-S4",
    versionId: "v2",
    domainCode: "DOMAIN_1",
    order: 4,
    title: "Ethernet Fundamentals and LAN Switching Basics",
    summary: "Ethernet frames, MAC addressing, CAM table learning/aging, collision domains, and broadcast domains.",
    allowedSimulators: ["EthernetFrameVisualizer", "MacLearningSimulator"],
    achievementKey: "BADGE_D1_S4_ETHERNET_SWITCHING",
    promotedResourceIds: [],
  },
};

export function parseDomain1SectionId(raw?: string | null): Domain1SectionId | null {
  if (!raw) return null;
  const cleaned = raw.trim().toUpperCase();
  if (cleaned in DOMAIN_1_SECTIONS_HIERARCHY) {
    return cleaned as Domain1SectionId;
  }
  const match = cleaned.match(/\b(D1-S[1-4])\b/);
  if (match && match[1] in DOMAIN_1_SECTIONS_HIERARCHY) {
    return match[1] as Domain1SectionId;
  }
  return null;
}

export function resolveResourceOwnerSection(item: Record<string, any>): Domain1SectionId | null {
  const explicit =
    parseDomain1SectionId(item.section_id) ||
    parseDomain1SectionId(item.sectionId) ||
    parseDomain1SectionId(item.section_code);
  if (explicit) return explicit;

  const fallback = `${item.code || ""} ${item.id || ""} ${item.slug || ""} ${item.lesson_code || ""}`;
  return parseDomain1SectionId(fallback);
}

export function validateSectionOwnership<T extends Record<string, any>>(
  items: T[],
  sectionId: Domain1SectionId
): T[] {
  const allowedPromoted = new Set(
    DOMAIN_1_SECTIONS_HIERARCHY[sectionId].promotedResourceIds
  );

  return (items || []).filter((item) => {
    const resourceId = String(item.id || item.code || "");
    if (resourceId && allowedPromoted.has(resourceId)) {
      return true;
    }
    return resolveResourceOwnerSection(item) === sectionId;
  });
}

export function validateSectionRoute(params: {
  domainCode?: string;
  sectionId?: string | null;
}): { valid: boolean; sectionId: Domain1SectionId; error?: string } {
  const domain = (params.domainCode || "DOMAIN_1").trim().toUpperCase();
  const parsed = parseDomain1SectionId(params.sectionId);

  if (domain !== "DOMAIN_1") {
    return {
      valid: false,
      sectionId: parsed || "D1-S1",
      error: `Domain ${domain} is outside the refactored DOMAIN_1 hierarchy.`,
    };
  }

  if (params.sectionId && !parsed) {
    return {
      valid: false,
      sectionId: "D1-S1",
      error: `Invalid or non-Domain-1 section "${params.sectionId}". Defaulting to D1-S1.`,
    };
  }

  return {
    valid: true,
    sectionId: parsed || "D1-S1",
  };
}

export function isolateSectionResources(
  rawBundle: Record<string, any>,
  sectionId: Domain1SectionId
) {
  const buckets = [
    "lessons",
    "labs",
    "flashcards",
    "quizzes",
    "troubleshooting",
    "capstones",
    "simulators",
    "achievements",
  ] as const;

  const isolated: Record<(typeof buckets)[number], any[]> = {
    lessons: [],
    labs: [],
    flashcards: [],
    quizzes: [],
    troubleshooting: [],
    capstones: [],
    simulators: [],
    achievements: [],
  };

  for (const bucket of buckets) {
    const sourceList = Array.isArray(rawBundle?.[bucket]) ? rawBundle[bucket] : [];
    isolated[bucket] = validateSectionOwnership(sourceList, sectionId);
  }

  return isolated;
}

export function filterSectionSimulators(
  sectionId: Domain1SectionId,
  candidateSimulatorIds: string[]
): string[] {
  const allowed = new Set(DOMAIN_1_SECTIONS_HIERARCHY[sectionId].allowedSimulators);
  return (candidateSimulatorIds || []).filter((simId) => allowed.has(simId));
}

export function buildHierarchicalNavigation(params: {
  versionId?: AcademyVersionId;
  domainCode?: string;
  sectionId: Domain1SectionId;
}): HierarchyNode[] {
  const versionId = params.versionId || "v2";
  const domainCode = (params.domainCode || "DOMAIN_1").toUpperCase();
  const sectionMeta = DOMAIN_1_SECTIONS_HIERARCHY[params.sectionId];

  return [
    {
      id: "academy-root",
      label: "Academy",
      level: "ACADEMY",
      href: "/academy",
    },
    {
      id: `version-${versionId}`,
      label: versionId.toUpperCase(),
      level: "VERSION",
      parentId: "academy-root",
      href: versionId === "v1" ? "/academy/v1" : "/academy",
    },
    {
      id: `domain-${domainCode}`,
      label: domainCode,
      level: "DOMAIN",
      parentId: `version-${versionId}`,
      href: `/academy/domain/${domainCode}`,
    },
    {
      id: `section-${sectionMeta.sectionId}`,
      label: `${sectionMeta.sectionId}: ${sectionMeta.title}`,
      level: "SECTION",
      parentId: `domain-${domainCode}`,
      href: `/academy/domain/${domainCode}?section=${sectionMeta.sectionId}`,
    },
  ];
}
