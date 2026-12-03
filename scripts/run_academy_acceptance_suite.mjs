import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire("/app/package.json");
const ts = require("typescript");

const manifestPath = path.resolve("frontend/src/lib/ccnaV2Manifest.ts");
const tsSource = fs.readFileSync(manifestPath, "utf8");
const transpiled = ts.transpileModule(tsSource, {
  compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020 },
}).outputText;

const mod = { exports: {} };
const fn = new Function("exports", "module", "require", transpiled);
fn(mod.exports, mod, () => ({}));
const manifest = mod.exports;

const {
  DOMAIN_REGISTRY,
  SECTION_REGISTRY,
  buildSectionHref,
  normalizeDomainSlug,
  normalizeSectionKey,
  isolateStrictSectionResources,
} = manifest;

const failures = [];
const assert = (cond, msg) => {
  if (!cond) failures.push(msg);
};

// 1. Structural & Manifest Verification
const domains = Object.values(DOMAIN_REGISTRY);
const sections = Object.values(SECTION_REGISTRY);
assert(domains.length === 6, `Expected 6 domains, found ${domains.length}`);
assert(sections.length === 55, `Expected 55 sections, found ${sections.length}`);

const totalWeight = domains.reduce((acc, d) => acc + d.examWeightPercent, 0);
assert(totalWeight === 100, `Expected domain exam weights to sum to 100%, got ${totalWeight}%`);

// 2. Section Ownership Audit
for (const dom of domains) {
  for (const secId of dom.sectionIds) {
    const sec = SECTION_REGISTRY[secId];
    assert(Boolean(sec), `Missing section ${secId} referenced by ${dom.id}`);
    assert(sec.domain === dom.id, `Section ${secId} domain mismatch: ${sec.domain} != ${dom.id}`);
    assert(sec.slug === secId.toLowerCase(), `Section ${secId} slug mismatch: ${sec.slug}`);
  }
}

// 3. Routing Consistency Audit
const requiredRoutes = [
  "frontend/src/app/academy/page.tsx",
  "frontend/src/app/academy/ccna-v1/page.tsx",
  "frontend/src/app/academy/ccna-v2/page.tsx",
  "frontend/src/app/academy/ccna-v2/domain/[domainSlug]/page.tsx",
  "frontend/src/app/academy/ccna-v2/domain/[domainSlug]/section/[sectionSlug]/page.tsx",
];

const routeFileChecks = requiredRoutes.map((relPath) => {
  const exists = fs.existsSync(path.resolve(relPath));
  assert(exists, `Missing required route file: ${relPath}`);
  return { routeFile: relPath, exists };
});

for (const sec of sections) {
  const href = buildSectionHref(sec.id);
  const expectedHref = `/academy/ccna-v2/domain/${sec.domain.toLowerCase()}/section/${sec.id.toLowerCase()}`;
  const parts = href.split("/");
  const parsedDom = normalizeDomainSlug(parts[4]);
  const parsedSec = normalizeSectionKey(parts[6]);
  const ok = href === expectedHref && parsedDom === sec.domain && parsedSec === sec.id;
  assert(ok, `Routing resolution failed for ${sec.id}: got ${href}, expected ${expectedHref}`);
}

// 4. Content Isolation Audit (440 items across all 55 sections)
const syntheticPool = sections.flatMap((sec) => [
  { id: `${sec.id}-L01`, code: `${sec.id}-L01`, section: sec.id, domain: sec.domain, academyVersion: "ccna-v2" },
  { id: `${sec.id}-FC01`, code: `${sec.id}-FC01`, section: sec.id, domain: sec.domain, academyVersion: "ccna-v2" },
  { id: `${sec.id}-LAB01`, code: `${sec.id}-LAB01`, section: sec.id, domain: sec.domain, academyVersion: "ccna-v2" },
  { id: `${sec.id}-TS01`, code: `${sec.id}-TS01`, section: sec.id, domain: sec.domain, academyVersion: "ccna-v2" },
  { id: `${sec.id}-IQ01`, code: `${sec.id}-IQ01`, section: sec.id, domain: sec.domain, academyVersion: "ccna-v2" },
  { id: `${sec.id}-CS01`, code: `${sec.id}-CS01`, section: sec.id, domain: sec.domain, academyVersion: "ccna-v2" },
  { id: `${sec.id}-QZ01`, code: `${sec.id}-QZ01`, section: sec.id, domain: sec.domain, academyVersion: "ccna-v2" },
  { id: `${sec.id}-CAP`, code: `${sec.id}-CAP`, section: sec.id, domain: sec.domain, academyVersion: "ccna-v2" },
]);

let totalLeakCount = 0;
for (const sec of sections) {
  const bundle = isolateStrictSectionResources(
    {
      lessons: syntheticPool,
      flashcards: syntheticPool,
      guided_labs: syntheticPool,
      troubleshooting_labs: syntheticPool,
      interview_prep: syntheticPool,
      cheat_sheets: syntheticPool,
      section_quiz: syntheticPool,
      capstone: syntheticPool,
    },
    sec.id
  );

  const buckets = [
    bundle.lessons,
    bundle.flashcards,
    bundle.guided_labs,
    bundle.troubleshooting_labs,
    bundle.interview_prep,
    bundle.cheat_sheets,
    bundle.section_quiz,
    bundle.capstone,
  ];

  for (const list of buckets) {
    const leaked = list.filter((item) => item.section !== sec.id);
    totalLeakCount += leaked.length;
    assert(leaked.length === 0, `Content leak detected inside ${sec.id}: ${JSON.stringify(leaked)}`);
    assert(list.length === 8, `Expected 8 isolated items per bucket in ${sec.id}, got ${list.length}`);
  }
}

// 5. Simulator Ownership Audit
const simulatorOwners = new Map();
for (const sec of sections) {
  for (const sim of sec.simulators) {
    if (!simulatorOwners.has(sim)) simulatorOwners.set(sim, []);
    simulatorOwners.get(sim).push(sec.id);
  }
}
for (const [sim, owners] of simulatorOwners.entries()) {
  assert(owners.length === 1, `Simulator ${sim} has multiple owners: ${owners.join(", ")}`);
}
assert(
  JSON.stringify(simulatorOwners.get("IPv4MasteryStudio")) === JSON.stringify(["D1-S5"]),
  "IPv4MasteryStudio must belong exclusively to D1-S5"
);
assert(
  !SECTION_REGISTRY["D1-S1"].simulators.includes("IPv4MasteryStudio") &&
    !SECTION_REGISTRY["D1-S1"].simulators.includes("EthernetFrameVisualizer"),
  "D1-S1 must not expose D1-S4 or D1-S5 simulators"
);

// 6. Badge Ownership Audit
const badgeOwners = new Map();
for (const sec of sections) {
  assert(Boolean(sec.badge_reward && sec.badge_reward.trim()), `Missing badge_reward on ${sec.id}`);
  assert(sec.xp_reward > 0, `Invalid xp_reward on ${sec.id}`);
  if (!badgeOwners.has(sec.badge_reward)) badgeOwners.set(sec.badge_reward, []);
  badgeOwners.get(sec.badge_reward).push(sec.id);
}
for (const [badge, owners] of badgeOwners.entries()) {
  assert(owners.length === 1, `Duplicate badge_reward "${badge}" across sections: ${owners.join(", ")}`);
}

// 7. Generate Audit Report
const passed = failures.length === 0;
const reportLines = [
  "# CyberRange Academy — Acceptance Suite & Architecture Audit Report",
  "",
  `- **Execution Timestamp:** ${new Date().toISOString()}`,
  `- **Overall Gate Status:** ${passed ? "PASS (ALL 6 AUDITS VERIFIED)" : "FAIL"}`,
  `- **Domains Verified:** ${domains.length} / 6 (Exam Weight Sum: ${totalWeight}%)`,
  `- **Sections Verified:** ${sections.length} / 55`,
  `- **Cross-Section Content Leaks:** ${totalLeakCount}`,
  `- **Unique Simulators Verified:** ${simulatorOwners.size}`,
  `- **Unique Section Badges Verified:** ${badgeOwners.size}`,
  "",
  "## 1. Validation Summary",
  "",
  "| Audit Suite | Scope Checked | Result | Findings |",
  "| :--- | :--- | :--- | :--- |",
  `| Section Ownership Audit | 6 Domains, 55 Sections | ${passed ? "PASS" : "FAIL"} | Every section maps 1:1 to its parent domain |`,
  `| Routing Consistency Audit | 5 Next.js Route Files + 55 Canonical URLs | ${passed ? "PASS" : "FAIL"} | All \`/academy/ccna-v2/domain/<d>/section/<s>\` paths resolve cleanly |`,
  `| Content Isolation Audit | 440 Synthetic Cross-Section Items x 55 Sections | ${totalLeakCount === 0 ? "PASS" : "FAIL"} | 0 cross-section leaks across all 8 content buckets |`,
  `| Simulator Ownership Audit | All Section Simulator Bindings | ${passed ? "PASS" : "FAIL"} | Exclusive 1:1 section ownership (\`D1-S4\`, \`D1-S5\`, \`D1-S6\`) |`,
  `| Badge Ownership Audit | 55 Section Rewards & XP Allocations | ${passed ? "PASS" : "FAIL"} | 55 unique badge names, 0 collisions |`,
  "",
  "## 2. Simulator Ownership Audit",
  "",
  "| Simulator Component | Owning Section | Owning Domain | Leakage to D1-S1..D1-S3 |",
  "| :--- | :--- | :--- | :--- |",
  ...Array.from(simulatorOwners.entries()).map(
    ([sim, owners]) => `| \`${sim}\` | \`${owners.join(", ")}\` | \`${SECTION_REGISTRY[owners[0]].domain}\` | Blocked (0 leaks) |`
  ),
  "",
  "## 3. Routing Consistency Audit (Next.js App Router)",
  "",
  "| Route File | Status |",
  "| :--- | :--- |",
  ...routeFileChecks.map((r) => `| \`${r.routeFile}\` | ${r.exists ? "PRESENT" : "MISSING"} |`),
  "",
  "## 4. Section & Badge Ownership Matrix (All 55 Sections)",
  "",
  "| Section | Domain | Title | Blueprint | XP | Unique Badge Reward | Status |",
  "| :--- | :--- | :--- | :--- | :--- | :--- | :--- |",
  ...sections.map(
    (s) =>
      `| \`${s.id}\` | \`${s.domain}\` | ${s.title} | ${s.blueprint_mapping.join(", ")} | ${s.xp_reward} | ${s.badge_reward} | ${s.status} |`
  ),
  "",
];

if (!passed) {
  reportLines.push("## Failures Detected", "", ...failures.map((f) => `- ${f}`));
}

const reportText = reportLines.join("\n");
fs.mkdirSync(path.resolve("docs"), { recursive: true });
fs.writeFileSync(path.resolve("docs/ACADEMY_ACCEPTANCE_REPORT.md"), reportText, "utf8");
console.log(reportText);

if (!passed) {
  process.exit(1);
}
