#!/usr/bin/env python3
"""CLI-R14 Enterprise Digital Twin & Real-World Network Simulation Validation Suite."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ios_core_engine import IOSCoreEngine, _compute_twin_scores, _ensure_twin_state


def main() -> int:
    eng = IOSCoreEngine("DIGITAL-TWIN-CORE-1")

    commands = [
        "twin create ENT-CAMPUS-01 scope campus",
        "twin create ENT-DC-01 scope datacenter",
        "twin create ENT-WAN-01 scope wan",
        "twin create ENT-CLOUD-01 scope cloud",
        "twin import global-spine-leaf.yaml format yaml-design",
        "twin import campus-blueprint.json format json-design",
        "twin impact analyze routing target OSPF-AREA-0",
        "twin impact analyze security target EDGE-NGFW-POLICY",
        "twin risk calculate CR-2026-88",
        "twin migrate simulate core id MIG-CORE-01",
        "twin migrate simulate wan id MIG-WAN-02",
        "twin failure simulate isp",
        "twin failure recover isp",
        "twin dr test datacenter-loss",
        "twin perf model traffic-growth 25 clients 1500",
        "twin ai review",
        "twin capacity forecast years 3 user-growth 20",
        "twin architect project merger-simulation PRJ-MERGER-01",
        "twin validate",
    ]

    for cmd in commands:
        out = eng.execute_line(cmd)
        if out is None:
            print(f"[FAIL] Command returned None: {cmd}")
            return 1

    show_cmds = [
        "show digital twin dashboard",
        "show twin executive dashboard",
        "show twin timeline",
    ]
    for sc in show_cmds:
        res = eng.execute_line(sc)
        if not res:
            print(f"[FAIL] Show command empty: {sc}")
            return 1

    dt = _ensure_twin_state(eng)
    t_s, m_s, a_s, st_s, issues = _compute_twin_scores(dt)

    print("========================================")
    print("CLI-R14 ENTERPRISE DIGITAL TWIN VALIDATION")
    print("========================================")
    print(f"Digital Twin Readiness            : {t_s}/100 (Target >= 98)")
    print(f"Migration Readiness               : {m_s}/100 (Target >= 98)")
    print(f"Architecture Validation Readiness : {a_s}/100 (Target >= 99)")
    print(f"Platform Stability                : {st_s}/100 (Target == 100)")
    print(f"Active Digital Twins              : {len(dt['twins'])}")
    print(f"Issues                            : {issues if issues else 'None'}")

    assert t_s >= 98, f"Digital Twin Readiness {t_s} < 98"
    assert m_s >= 98, f"Migration Readiness {m_s} < 98"
    assert a_s >= 99, f"Architecture Validation Readiness {a_s} < 99"
    assert st_s == 100, f"Platform Stability {st_s} != 100"
    print("[PASS] All CLI-R14 Digital Twin checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
