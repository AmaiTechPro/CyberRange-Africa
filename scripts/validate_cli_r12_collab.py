#!/usr/bin/env python3
"""CLI-R12 Multi-User Collaboration & Enterprise Operations Validation Suite."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ios_core_engine import COLLAB_SCENARIO_LIBRARY, IOSCoreEngine, _compute_collab_scores, _ensure_collab_state


def main() -> int:
    eng = IOSCoreEngine("ORG-NOC-1")

    commands = [
        "collab user join eng-brian role architect team Network Team",
        "collab user join wlan-sam role wireless-engineer team Wireless Team",
        "collab user join sec-amina role security-engineer team Security Team",
        "collab user join soc-david role soc-analyst team SOC Team",
        "collab user join inst-prof role instructor team Management Team",
        "collab user join obs-guest role observer team Management Team",
        "collab rbac check obs-guest edit_routing",
        "collab rbac check eng-brian edit_routing",
        "collab device lock CORE-RTR-01 by eng-brian",
        "collab device lock CORE-RTR-01 by wlan-sam",
        "collab device unlock CORE-RTR-01 by eng-brian",
        "collab cursor eng-brian CORE-RTR-01:Gi0/0",
        "collab chat eng-brian Initiating core BGP maintenance window CR-401",
        "change create CR-401 by eng-brian risk medium window 02:00-03:00Z desc Core BGP route-map update",
        "change approve CR-401 by sec-amina",
        "change implement CR-401 by eng-brian",
        "workspace share global-sdwan-template type Shared-Template owner eng-brian",
        "org disaster inject campus-failure",
        "org disaster heal campus-failure",
        "instructor pause ORG-SESSION-01",
        "instructor resume ORG-SESSION-01",
        "instructor grade Network-Team 99",
    ]

    for cmd in commands:
        out = eng.execute_line(cmd)
        if out is None:
            print(f"[FAIL] Command returned None: {cmd}")
            return 1

    show_cmds = [
        "show collab summary",
        "show audit trail",
        "show change summary",
        "show noc dashboard",
        "show executive dashboard",
    ]
    for sc in show_cmds:
        res = eng.execute_line(sc)
        if not res:
            print(f"[FAIL] Show command empty: {sc}")
            return 1

    assert len(COLLAB_SCENARIO_LIBRARY) == 180, f"Expected 180 team scenarios, got {len(COLLAB_SCENARIO_LIBRARY)}"

    cb = _ensure_collab_state(eng)
    col_s, team_s, inst_s, stab_s, issues = _compute_collab_scores(cb)

    print("========================================")
    print("CLI-R12 MULTI-USER COLLABORATION VALIDATION")
    print("========================================")
    print(f"Collaboration Readiness     : {col_s}/100 (Target >= 98)")
    print(f"Enterprise Team Readiness   : {team_s}/100 (Target >= 98)")
    print(f"Instructor Readiness        : {inst_s}/100 (Target >= 98)")
    print(f"Platform Stability          : {stab_s}/100 (Target == 100)")
    print(f"Team Scenario Library Count : {len(COLLAB_SCENARIO_LIBRARY)}")
    print(f"Issues                      : {issues if issues else 'None'}")

    assert col_s >= 98, f"Collaboration Readiness {col_s} < 98"
    assert team_s >= 98, f"Enterprise Team Readiness {team_s} < 98"
    assert inst_s >= 98, f"Instructor Readiness {inst_s} < 98"
    assert stab_s == 100, f"Platform Stability {stab_s} != 100"
    print("[PASS] All CLI-R12 checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
