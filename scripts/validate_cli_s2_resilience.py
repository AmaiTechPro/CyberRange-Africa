#!/usr/bin/env python3
"""CLI-S2 CyberRange Disaster Recovery, Business Continuity & Platform Resilience Validation Suite."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ios_core_engine import (
    BACKUP_DOMAINS,
    CONTINUITY_PILLARS,
    IOSCoreEngine,
    _compute_resilience_scores,
    _ensure_resilience_state,
)


def main() -> int:
    eng = IOSCoreEngine("MISSION-CRITICAL-DR-1")

    commands = [
        "dr backup create all id BKP-2026-12-07",
        "dr backup create digital-twins id BKP-TWINS-01",
        "dr backup create certification-records id BKP-CERTS-01",
        "dr snapshot create point-in-time target global-state id SNP-PIT-001",
        "dr snapshot create tenant target dekut-university id SNP-TEN-DEKUT",
        "dr snapshot create lab target LAB-CCIE-SPINE-LEAF id SNP-LAB-001",
        "dr snapshot create digital-twin target ENT-TWIN-CORE id SNP-TWIN-001",
        "dr scenario simulate database-loss",
        "dr scenario recover database-loss",
        "dr scenario simulate region-failure",
        "dr region failover from primary to secondary",
        "dr recover platform target cyberrange-core from SNP-PIT-001",
        "dr recover tenant target dekut-university from SNP-TEN-DEKUT",
        "dr recover single-user target brian-amai from BKP-2026-12-07-USER-DATA",
        "dr recover lab target LAB-CCIE-SPINE-LEAF from SNP-LAB-001",
        "bc maintain training",
        "bc maintain certification",
        "bc maintain collaboration",
        "bc maintain digital-twin",
        "bc tenant isolate-failure failed nairobi-academy protected dekut-university",
        "resilience test scheduled-drill id DRILL-2026-Q4",
        "resilience test failover-exercise id FO-EX-01",
        "chaos inject region-failure auto-heal on",
        "chaos inject database-corruption auto-heal on",
        "chaos inject storage-outage auto-heal on",
        "chaos inject mass-service-failure auto-heal on",
        "chaos inject identity-failure auto-heal on",
        "dr continuity recover-twins",
        "dr continuity protect-certifications",
        "dr verify backup-integrity",
        "dr verify recovery-integrity",
        "dr verify tenant-integrity",
        "dr verify certification-integrity",
        "dr verify digital-twin-integrity",
        "dr validate",
    ]

    for cmd in commands:
        out = eng.execute_line(cmd)
        if out is None:
            print(f"[FAIL] Command returned None: {cmd}")
            return 1

    show_cmds = [
        "show dr dashboard",
        "show dr executive report",
        "show dr audit",
    ]
    for sc in show_cmds:
        res = eng.execute_line(sc)
        if not res:
            print(f"[FAIL] Show command empty: {sc}")
            return 1

    rs = _ensure_resilience_state(eng)
    assert len(BACKUP_DOMAINS) == 8, f"Expected 8 backup domains, got {len(BACKUP_DOMAINS)}"
    assert len(CONTINUITY_PILLARS) == 4, f"Expected 4 continuity pillars, got {len(CONTINUITY_PILLARS)}"

    rec_s, bc_s, res_s, tcont_s, stab_s, issues = _compute_resilience_scores(rs)

    print("========================================")
    print("CLI-S2 RESILIENCE, BC & DR VALIDATION")
    print("========================================")
    print(f"Recovery Readiness     : {rec_s}/100 (Target >= 100)")
    print(f"Business Continuity    : {bc_s}/100 (Target >= 99)")
    print(f"Platform Resilience    : {res_s}/100 (Target >= 100)")
    print(f"Tenant Continuity      : {tcont_s}/100 (Target >= 100)")
    print(f"Platform Stability     : {stab_s}/100 (Target == 100)")
    print(f"Snapshots Captured     : {len(rs['snapshots'])}")
    print(f"Chaos Faults Self-Healed: {len(rs['chaos_experiments'])}")
    print(f"Audit Trail Entries    : {len(rs['audit_trail'])}")
    print(f"Issues                 : {issues if issues else 'None'}")

    assert rec_s >= 100, f"Recovery Readiness {rec_s} < 100"
    assert bc_s >= 99, f"Business Continuity {bc_s} < 99"
    assert res_s >= 100, f"Platform Resilience {res_s} < 100"
    assert tcont_s >= 100, f"Tenant Continuity {tcont_s} < 100"
    assert stab_s == 100, f"Platform Stability {stab_s} != 100"
    print("[PASS] All CLI-S2 Resilience, Business Continuity & DR checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
