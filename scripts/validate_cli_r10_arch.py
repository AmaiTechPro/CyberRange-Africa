#!/usr/bin/env python3
"""CLI-R10 Data Center, WAN & Advanced Enterprise Architecture Validation Suite."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ios_core_engine import ARCH_400_SCENARIOS, IOSCoreEngine, _compute_arch_scores, _ensure_arch_state


def main() -> int:
    eng = IOSCoreEngine("ARCH-CORE-1")

    commands = [
        "arch campus deploy CAMPUS-HQ three-tier core 2 distribution 4 access 16",
        "arch campus deploy CAMPUS-BRANCH collapsed-core core 2 distribution 0 access 6",
        "dc fabric deploy DC-CORE-1 spine-leaf spines 4 leafs 12 storage-san fc-nvme",
        "dc tier configure app-tier web-app-db server-farm 48",
        "wan topology deploy hybrid-mesh dual-isp sites 24",
        "mpls pe-ce configure PE-NYERI-1 CE-HQ-1 vrf CORP-VPN label 24010",
        "sdwan fabric init vmanage 10.250.0.10 vbond 10.250.0.11 vsmart 10.250.0.12",
        "sdwan edge register cEdge-HQ-1 color mpls,biz-internet policy app-aware-sla",
        "arch multisite add GLOBAL-HQ hq 10.0.0.0/16",
        "arch multisite add EMEA-REGIONAL regional 10.20.0.0/16",
        "arch multisite add AWS-CLOUD-EDGE cloud-edge 172.16.0.0/16",
        "arch multisite add INET-EDGE internet-edge 198.51.100.0/24",
        "arch multisite add BRANCH-01 branch 10.50.1.0/24",
        "arch dr inject dc-failure DC-CORE-1",
        "arch dr heal dc-failure DC-CORE-1",
        "arch validate",
    ]

    for cmd in commands:
        out = eng.execute_line(cmd)
        if out is None:
            print(f"[FAIL] Command returned None: {cmd}")
            return 1

    show_cmds = [
        "show dc summary",
        "show wan summary",
        "show mpls summary",
        "show mpls topology",
        "show sdwan summary",
        "show arch summary",
        "show arch recommendations",
    ]
    for sc in show_cmds:
        res = eng.execute_line(sc)
        if not res:
            print(f"[FAIL] Show command empty: {sc}")
            return 1

    assert len(ARCH_400_SCENARIOS) == 400, f"Expected 400 scenarios, got {len(ARCH_400_SCENARIOS)}"

    ar = _ensure_arch_state(eng)
    a_s, d_s, c_s, st_s, issues = _compute_arch_scores(ar)

    print("========================================")
    print("CLI-R10 ENTERPRISE ARCHITECTURE VALIDATION")
    print("========================================")
    print(f"Architecture Readiness      : {a_s}/100 (Target >= 98)")
    print(f"Enterprise Design Readiness : {d_s}/100 (Target >= 98)")
    print(f"CCIE Readiness              : {c_s}/100 (Target >= 95)")
    print(f"Platform Stability          : {st_s}/100 (Target == 100)")
    print(f"Generated Scenario Count    : {len(ARCH_400_SCENARIOS)}")
    print(f"Issues                      : {issues if issues else 'None'}")

    assert a_s >= 98, f"Architecture Readiness {a_s} < 98"
    assert d_s >= 98, f"Enterprise Design Readiness {d_s} < 98"
    assert c_s >= 95, f"CCIE Readiness {c_s} < 95"
    assert st_s == 100, f"Platform Stability {st_s} != 100"
    print("[PASS] All CLI-R10 checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
