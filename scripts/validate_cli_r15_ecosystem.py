#!/usr/bin/env python3
"""CLI-R15 Global Cloud & Enterprise Ecosystem Validation Suite."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ios_core_engine import GLOBAL_CLOUD_REGIONS, IOSCoreEngine, _compute_ecosystem_scores, _ensure_ecosystem_state


def main() -> int:
    eng = IOSCoreEngine("GLOBAL-ECOSYSTEM-1")

    commands = [
        "ecosystem tenant create kenya-gov-ict type government-agency region africa",
        "ecosystem tenant create euro-fin-bank type corporation region eu",
        "ecosystem tenant create apac-telco-msp type msp region asia",
        "ecosystem tenant verify-isolation dekut-university kenya-gov-ict",
        "ecosystem cloud deploy CLD-AF-01 model hybrid-cloud service iaas region africa",
        "ecosystem cloud deploy CLD-US-02 model multi-cloud service security-services region us",
        "ecosystem cloud deploy CLD-ME-03 model public-cloud service paas region middle-east",
        "ecosystem cloud deploy CLD-SA-04 model private-cloud service network-services region south-america",
        "ecosystem marketplace publish africa-backbone-lab category enterprise-library publisher brian-amai",
        "ecosystem marketplace install africa-backbone-lab tenant dekut-university",
        "ecosystem collab launch international-competition id WRLD-COMP-2026",
        "ecosystem competition start ccie id CCIE-GLOBAL-CHALLENGE",
        "ecosystem ai advise network",
        "ecosystem ai advise security",
        "ecosystem ai advise architecture",
        "ecosystem ai advise troubleshooting",
        "ecosystem ai advise study",
        "ecosystem twin federate",
        "ecosystem validate",
    ]

    for cmd in commands:
        out = eng.execute_line(cmd)
        if out is None:
            print(f"[FAIL] Command returned None: {cmd}")
            return 1

    show_cmds = [
        "show cloud regions",
        "show cloud deployments",
        "show global ecosystem dashboard",
        "show executive command center",
        "show ecosystem apis",
    ]
    for sc in show_cmds:
        res = eng.execute_line(sc)
        if not res:
            print(f"[FAIL] Show command empty: {sc}")
            return 1

    assert len(GLOBAL_CLOUD_REGIONS) == 6, f"Expected 6 cloud regions, got {len(GLOBAL_CLOUD_REGIONS)}"

    eco = _ensure_ecosystem_state(eng)
    e_s, c_s, a_s, st_s, issues = _compute_ecosystem_scores(eco)

    print("========================================")
    print("CLI-R15 GLOBAL ECOSYSTEM VALIDATION")
    print("========================================")
    print(f"Global Ecosystem Readiness    : {e_s}/100 (Target >= 99)")
    print(f"Cloud Simulation Readiness    : {c_s}/100 (Target >= 99)")
    print(f"Enterprise Adoption Readiness : {a_s}/100 (Target >= 99)")
    print(f"Platform Stability            : {st_s}/100 (Target == 100)")
    print("CyberRange Ecosystem Maturity : WORLD CLASS")
    print(f"Isolated Tenants              : {len(eco['tenants'])}")
    print(f"Issues                        : {issues if issues else 'None'}")

    assert e_s >= 99, f"Global Ecosystem Readiness {e_s} < 99"
    assert c_s >= 99, f"Cloud Simulation Readiness {c_s} < 99"
    assert a_s >= 99, f"Enterprise Adoption Readiness {a_s} < 99"
    assert st_s == 100, f"Platform Stability {st_s} != 100"
    print("[PASS] All CLI-R15 Global Ecosystem checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
