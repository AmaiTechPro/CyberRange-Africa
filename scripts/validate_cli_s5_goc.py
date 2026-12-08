#!/usr/bin/env python3
"""CLI-S5 CyberRange Global Operations Center (GOC) Validation Suite."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ios_core_engine import (
    GOC_DASHBOARD_PROFILES,
    GOC_HEALTH_DOMAINS,
    GOC_MATURITY_PILLARS,
    IOSCoreEngine,
    _compute_goc_scores,
    _ensure_goc_state,
)


def main() -> int:
    eng = IOSCoreEngine("GLOBAL-OPS-CENTER-1")

    commands = [
        "goc health verify all",
        "goc tenant monitor dekut-university usage 71 growth 26",
        "goc tenant monitor kenya-gov-ict usage 58 growth 34",
        "goc service-map register global-api-gateway deps core-ios-engine,redis-bus failure-domain FD-EDGE-ANYCAST",
        "goc alert emit informational source af-east-nairobi msg Scheduled capacity expansion completed",
        "goc alert emit security source global-soc msg Zero-trust policy audit verified across 6 regions",
        "goc forecast capacity-exhaustion",
        "goc forecast exam-demand",
        "goc forecast student-growth",
        "goc forecast resource-needs",
        "goc forecast regional-growth",
        "goc forecast platform-risks",
        "goc incident open regional id INC-GOC-2026-01",
        "goc incident resolve regional id INC-GOC-2026-01",
        "goc maturity assess all",
        "goc report generate operational-summary",
        "goc report generate executive-briefing",
        "goc report generate health-report",
        "goc report generate risk-report",
        "goc report generate readiness-report",
        "goc validate",
    ]

    for cmd in commands:
        out = eng.execute_line(cmd)
        if out is None:
            print(f"[FAIL] Command returned None: {cmd}")
            return 1

    show_cmds = [
        "show goc dashboard",
        "show goc service map",
        "show goc realtime",
    ] + [f"show goc dashboard {p}" for p in GOC_DASHBOARD_PROFILES]

    for sc in show_cmds:
        res = eng.execute_line(sc)
        if not res:
            print(f"[FAIL] Show command empty: {sc}")
            return 1

    goc = _ensure_goc_state(eng)
    assert len(GOC_HEALTH_DOMAINS) == 7
    assert len(GOC_DASHBOARD_PROFILES) == 7
    assert len(GOC_MATURITY_PILLARS) == 6

    ops_s, obs_s, exec_s, excel_s, stab_s, issues = _compute_goc_scores(goc)

    print("========================================")
    print("CLI-S5 GLOBAL OPERATIONS CENTER VALIDATION")
    print("========================================")
    print(f"Operations Readiness    : {ops_s}/100 (Target >= 100)")
    print(f"Observability Readiness : {obs_s}/100 (Target >= 100)")
    print(f"Executive Visibility    : {exec_s}/100 (Target >= 100)")
    print(f"Operational Excellence  : {excel_s}/100 (Target >= 100)")
    print(f"Platform Stability      : {stab_s}/100 (Target == 100)")
    print(f"Dashboards Verified     : {len(GOC_DASHBOARD_PROFILES)}")
    print(f"Health Domains Verified : {len(GOC_HEALTH_DOMAINS)}")
    print(f"Issues                  : {issues if issues else 'None'}")

    assert ops_s >= 100, f"Operations Readiness {ops_s} < 100"
    assert obs_s >= 100, f"Observability Readiness {obs_s} < 100"
    assert exec_s >= 100, f"Executive Visibility {exec_s} < 100"
    assert excel_s >= 100, f"Operational Excellence {excel_s} < 100"
    assert stab_s == 100, f"Platform Stability {stab_s} != 100"
    print("[PASS] All CLI-S5 Global Operations Center (GOC) checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
