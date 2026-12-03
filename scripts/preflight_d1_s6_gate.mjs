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
new Function("exports", "module", "require", transpiled)(mod.exports, mod, () => ({}));
const {
  DOMAIN_REGISTRY,
  SECTION_REGISTRY,
  buildSectionHref,
  normalizeDomainSlug,
  normalizeSectionKey,
  isolateStrictSectionResources,
} = mod.exports;

const errors = [];
const assert = (cond, msg) => {
  if (!cond) errors.push(msg);
};

// 1. Academy Hierarchy Integrity
assert(Object.keys(DOMAIN_REGISTRY).length === 6, "Expected 6 domains in DOMAIN_REGISTRY");
assert(Object.keys(SECTION_REGISTRY).length === 55, "Expected 55 sections in SECTION_REGISTRY");

// 2. Section Ownership Validation
const d1s6 = SECTION_REGISTRY["D1-S6"];
assert(Boolean(d1s6), "D1-S6 missing from SECTION_REGISTRY");
assert(d1s6.domain === "D1", "D1-S6 must belong to D1");
assert(d1s6.badge_reward === "IPv6 Architect I", "D1-S6 badge must be IPv6 Architect I");
assert(d1s6.xp_reward === 275, "D1-S6 XP reward must be 275");

// 3. D1-S5 Resources Isolated from D1-S6
const d1s5LeakTest = isolateStrictSectionResources(
  {
    lessons: [{ id: "D1-S5-L01", section: "D1-S5", domain: "D1", academyVersion: "ccna-v2" }],
    section_quiz: [{ id: "D1-S5-QZ01", section: "D1-S5", domain: "D1", academyVersion: "ccna-v2" }],
    capstone: [{ id: "D1-S5-CAPSTONE", section: "D1-S5", domain: "D1", academyVersion: "ccna-v2" }],
  },
  "D1-S6"
);
assert(d1s5LeakTest.lessons.length === 0, "D1-S5 lesson leaked into D1-S6");
assert(d1s5LeakTest.section_quiz.length === 0, "D1-S5 quiz leaked into D1-S6");
assert(d1s5LeakTest.capstone.length === 0, "D1-S5 capstone leaked into D1-S6");
assert(!d1s5LeakTest.simulators.includes("IPv4MasteryStudio"), "D1-S5 IPv4MasteryStudio leaked into D1-S6");

// 4. Simulator Ownership Validation
for (const [secId, sec] of Object.entries(SECTION_REGISTRY)) {
  if (secId !== "D1-S5") {
    assert(!sec.simulators.includes("IPv4MasteryStudio"), `IPv4MasteryStudio leaked to ${secId}`);
  }
}

// 5. Route-to-Section Resolution
const href = buildSectionHref("D1-S6");
assert(href === "/academy/ccna-v2/domain/d1/section/d1-s6", `Unexpected D1-S6 route: ${href}`);
assert(normalizeDomainSlug("d1") === "D1", "Domain slug d1 failed normalization");
assert(normalizeSectionKey("d1-s6") === "D1-S6", "Section slug d1-s6 failed normalization");

// 6. Content Ownership Audit
const badgeSet = new Set(Object.values(SECTION_REGISTRY).map((s) => s.badge_reward));
assert(badgeSet.size === 55, "Duplicate badges detected in SECTION_REGISTRY");

if (errors.length > 0) {
  console.error("PRE-FLIGHT GATE FAILED:\n" + errors.map((e) => `- ${e}`).join("\n"));
  process.exit(1);
}
console.log("PRE-FLIGHT GATE PASSED: All 6 hierarchy, ownership, routing, and isolation checks verified.");
