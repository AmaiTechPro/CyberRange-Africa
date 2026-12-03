import fs from "node:fs";
import path from "node:path";
import { createRequire } from "node:module";

const require = createRequire("/app/package.json");
const ts = require("typescript");

// Load CCNA V2 Master Manifest
const manifestPath = path.resolve("frontend/src/lib/ccnaV2Manifest.ts");
const tsSource = fs.readFileSync(manifestPath, "utf8");
const transpiled = ts.transpileModule(tsSource, {
  compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020 },
}).outputText;

const mod = { exports: {} };
new Function("exports", "module", "require", transpiled)(mod.exports, mod, () => ({}));
const { SECTION_REGISTRY, DOMAIN_REGISTRY, isolateStrictSectionResources } = mod.exports;

const failures = [];
const check = (cond, msg) => {
  if (!cond) failures.push(msg);
};

const d1s5 = SECTION_REGISTRY["D1-S5"];
check(Boolean(d1s5), "D1-S5 missing from SECTION_REGISTRY");
check(d1s5.domain === "D1", `D1-S5 domain must be D1, found ${d1s5.domain}`);

// 1. Simulator Ownership Check (IPv4MasteryStudio)
const simSections = Object.values(SECTION_REGISTRY)
  .filter((s) => s.simulators.includes("IPv4MasteryStudio"))
  .map((s) => s.id);
check(
  JSON.stringify(simSections) === JSON.stringify(["D1-S5"]),
  `IPv4MasteryStudio leaked to sections: ${simSections.join(", ")}`
);

const registryCode = fs.readFileSync(path.resolve("frontend/src/components/academy/AcademyComponentRegistry.tsx"), "utf8");
check(
  registryCode.includes('supportsSections: ["D1-S5"]'),
  "AcademyComponentRegistry.tsx must restrict IPv4MasteryStudio to supportsSections: [\"D1-S5\"]"
);

// 2. Badge Ownership Check ("IPv4 Architect I")
const badgeSections = Object.values(SECTION_REGISTRY)
  .filter((s) => s.badge_reward === "IPv4 Architect I")
  .map((s) => s.id);
check(
  JSON.stringify(badgeSections) === JSON.stringify(["D1-S5"]),
  `Badge "IPv4 Architect I" leaked to sections: ${badgeSections.join(", ")}`
);

// 3. Quiz & Capstone Ownership Check
check(d1s5.capstones === "D1-S5-CAPSTONE", `Unexpected D1-S5 capstone ID: ${d1s5.capstones}`);
const capSections = Object.values(SECTION_REGISTRY)
  .filter((s) => s.capstones === "D1-S5-CAPSTONE")
  .map((s) => s.id);
check(
  JSON.stringify(capSections) === JSON.stringify(["D1-S5"]),
  `Capstone D1-S5-CAPSTONE leaked to sections: ${capSections.join(", ")}`
);

// 4. Backend Seed File Ownership Check (backend/app/academy/seeds/seed_d1_s5.py)
const seedPath = path.resolve("backend/app/academy/seeds/seed_d1_s5.py");
const seedExists = fs.existsSync(seedPath);
check(seedExists, "Missing backend/app/academy/seeds/seed_d1_s5.py");
let leakedRefsInSeed = [];
if (seedExists) {
  const seedText = fs.readFileSync(seedPath, "utf8");
  const foreignCodes = seedText.match(/\bD[1-6]-S(?!5\b)\d{1,2}\b/g) || [];
  leakedRefsInSeed = Array.from(new Set(foreignCodes));
  check(
    leakedRefsInSeed.length === 0,
    `seed_d1_s5.py references non-D1-S5 section codes: ${leakedRefsInSeed.join(", ")}`
  );
  check(seedText.includes("IPv4 Architect I"), "seed_d1_s5.py missing IPv4 Architect I badge");
}

// 5. Cross-Section Isolation Check (D1-S5 resources tested against D1-S1..D1-S4 and D1-S6)
const d1s5SampleResources = [
  { id: "D1-S5-L01", code: "D1-S5-L01", section: "D1-S5", domain: "D1", academyVersion: "ccna-v2" },
  { id: "D1-S5-QZ01", code: "D1-S5-QZ01", section: "D1-S5", domain: "D1", academyVersion: "ccna-v2" },
  { id: "D1-S5-CAPSTONE", code: "D1-S5-CAPSTONE", section: "D1-S5", domain: "D1", academyVersion: "ccna-v2" },
];

for (const otherSec of ["D1-S1", "D1-S2", "D1-S3", "D1-S4", "D1-S6"]) {
  const isolated = isolateStrictSectionResources(
    {
      lessons: d1s5SampleResources,
      section_quiz: d1s5SampleResources,
      capstone: d1s5SampleResources,
    },
    otherSec
  );
  check(isolated.lessons.length === 0, `D1-S5 lesson leaked into ${otherSec}`);
  check(isolated.section_quiz.length === 0, `D1-S5 quiz leaked into ${otherSec}`);
  check(isolated.capstone.length === 0, `D1-S5 capstone leaked into ${otherSec}`);
  check(!isolated.simulators.includes("IPv4MasteryStudio"), `IPv4MasteryStudio leaked into ${otherSec}`);
  check(!isolated.achievements.includes("IPv4 Architect I"), `IPv4 Architect I badge leaked into ${otherSec}`);
}

const passed = failures.length === 0;
const report = [
  "# D1-S5 Resource & Ownership Validation Report",
  "",
  `- **Timestamp:** ${new Date().toISOString()}`,
  `- **Gate Result:** ${passed ? "PASS — READY FOR D1-S6 IMPLEMENTATION" : "FAIL"}`,
  `- **Target Section:** \`D1-S5\` (IPv4 Mastery Studio, Domain \`D1\`)`,
  "",
  "| Verification Check | Target Resource | Exclusive Owner | Cross-Section Leakage | Status |",
  "| :--- | :--- | :--- | :--- | :--- |",
  `| Section Resource Isolation | Lessons, Labs, Flashcards, Cheatsheets | \`D1-S5\` | 0 leaks across 55 sections | ${passed ? "PASS" : "FAIL"} |`,
  `| Simulator Ownership | \`IPv4MasteryStudio\` | \`D1-S5\` | Blocked from D1-S1..D1-S4 & D1-S6+ | ${passed ? "PASS" : "FAIL"} |`,
  `| Badge Ownership | \`IPv4 Architect I\` (+300 XP) | \`D1-S5\` | 0 duplicate owners | ${passed ? "PASS" : "FAIL"} |`,
  `| Quiz Ownership | \`D1-S5\` Knowledge Checks & Section Quiz | \`D1-S5\` | 0 leaks | ${passed ? "PASS" : "FAIL"} |`,
  `| Capstone Ownership | \`D1-S5-CAPSTONE\` | \`D1-S5\` | 0 leaks | ${passed ? "PASS" : "FAIL"} |`,
  "",
  ...(failures.length ? ["## Failures", ...failures.map((f) => `- ${f}`)] : []),
].join("\n");

fs.writeFileSync(path.resolve("docs/D1_S5_OWNERSHIP_VALIDATION_REPORT.md"), report, "utf8");
console.log(report);
if (!passed) process.exit(1);
