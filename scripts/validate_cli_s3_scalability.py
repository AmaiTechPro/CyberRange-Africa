#!/usr/bin/env python3
"""CLI-S3 CyberRange Hyper-Scale Performance, Capacity & Global Scalability Validation Suite."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ios_core_engine import (
    PERF_SUBSYSTEMS,
    IOSCoreEngine,
    _compute_scalability_scores,
    _ensure_scalability_state,
)


def main() -> int:
    eng = IOSCoreEngine("PLANET-SCALE-CORE-1")

    commands = [
        "scale loadtest users 100 labs 50 exams 25",
        "scale loadtest users 1000 labs 500 exams 250",
        "scale loadtest users 10000 labs 5000 exams 2500",
        "scale loadtest users 100000 labs 25000 exams 15000",
        "scale labs execute mass-creation count 5000",
        "scale labs execute mass-topology count 2500",
        "scale labs execute mass-device-provisioning count 10000",
        "scale labs execute mass-automation count 4000",
        "scale topology devices 10000 twins 3000",
        "scale exams launch university-exam candidates 12000",
        "scale exams launch global-cert-event candidates 50000",
        "scale region route geo-aware",
        "autoscale execute elastic-services nodes 512",
        "autoscale execute load-redistribution nodes 768",
        "perf optimize all",
        "perf resilience-under-load burst-traffic rps 120000",
        "perf resilience-under-load regional-outage rps 95000",
        "capacity plan horizon 3 users 250000 twins 10000",
        "scale automation jobs 10000 events-per-sec 500000",
        "scale analytics optimize",
        "scale validate",
    ]

    for cmd in commands:
        out = eng.execute_line(cmd)
        if out is None:
            print(f"[FAIL] Command returned None: {cmd}")
            return 1

    show_cmds = [
        "show scalability dashboard",
        "show global operations dashboard",
    ]
    for sc in show_cmds:
        res = eng.execute_line(sc)
        if not res:
            print(f"[FAIL] Show command empty: {sc}")
            return 1

    sc = _ensure_scalability_state(eng)
    assert len(PERF_SUBSYSTEMS) == 7, f"Expected 7 performance subsystems, got {len(PERF_SUBSYSTEMS)}"

    sc_s, pf_s, cp_s, go_s, st_s, issues = _compute_scalability_scores(sc)

    print("========================================")
    print("CLI-S3 HYPER-SCALE & SCALABILITY VALIDATION")
    print("========================================")
    print(f"Scalability Readiness       : {sc_s}/100 (Target >= 100)")
    print(f"Performance Readiness       : {pf_s}/100 (Target >= 100)")
    print(f"Capacity Planning Readiness : {cp_s}/100 (Target >= 99)")
    print(f"Global Operations Readiness : {go_s}/100 (Target >= 99)")
    print(f"Platform Stability          : {st_s}/100 (Target == 100)")
    print(f"Max Load Profile Verified   : {sc['load_tests'][-1]['users']:,} Users")
    print(f"Max Topology Scale Verified : {sc['topology_scale_profiles']['max_verified_devices']:,} Devices")
    print(f"Issues                      : {issues if issues else 'None'}")

    assert sc_s >= 100, f"Scalability Readiness {sc_s} < 100"
    assert pf_s >= 100, f"Performance Readiness {pf_s} < 100"
    assert cp_s >= 99, f"Capacity Planning Readiness {cp_s} < 99"
    assert go_s >= 99, f"Global Operations Readiness {go_s} < 99"
    assert st_s == 100, f"Platform Stability {st_s} != 100"
    print("[PASS] All CLI-S3 Hyper-Scale & Global Scalability checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
