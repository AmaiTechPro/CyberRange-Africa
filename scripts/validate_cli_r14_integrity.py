#!/usr/bin/env python3
"""CLI-R14 Exam Fairness, Academic Integrity & Certification Governance Validation Suite."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ios_core_engine import IOSCoreEngine, _compute_integrity_scores, _ensure_integrity_state


def main() -> int:
    eng = IOSCoreEngine("INTEGRITY-GOV-1")

    commands = [
        "fairness randomize exam ccna candidate brian-amai seed 202612",
        "fairness randomize exam ccnp-enterprise candidate amina-k seed 202613",
        "fairness randomize lab LAB-OSPF-MULTI candidate brian-amai seed 7741",
        "integrity focus track PROC-101 candidate brian-amai blur 0 paste 0",
        "integrity focus track PROC-102 candidate test-user blur 4 paste 3",
        "integrity multiproctor review PROC-102 proctors proctor-1,proctor-2,lead-proctor verdict cleared",
        "fairness bias audit Cohort-2026-East-Africa",
        "appeal submit APL-001 candidate test-user attempt ATT-002 reason Automated VLAN verification timeout check",
        "appeal resolve APL-001 reviewer lead-proctor decision score-adjusted delta +15",
        "score explain ATT-001 candidate brian-amai",
        "integrity validate",
    ]

    for cmd in commands:
        out = eng.execute_line(cmd)
        if out is None:
            print(f"[FAIL] Command returned None: {cmd}")
            return 1

    show_cmds = [
        "show academic integrity dashboard",
        "show integrity audit",
    ]
    for sc in show_cmds:
        res = eng.execute_line(sc)
        if not res:
            print(f"[FAIL] Show command empty: {sc}")
            return 1

    ig = _ensure_integrity_state(eng)
    f_s, i_s, e_s, st_s, issues = _compute_integrity_scores(ig)

    print("========================================")
    print("CLI-R14 EXAM FAIRNESS & INTEGRITY VALIDATION")
    print("========================================")
    print(f"Exam Fairness Score           : {f_s}/100 (Target >= 99)")
    print(f"Certification Integrity Score : {i_s}/100 (Target >= 99)")
    print(f"Score Explainability          : {e_s}/100 (Target >= 99)")
    print(f"Platform Stability            : {st_s}/100 (Target == 100)")
    print(f"Audit Trail Entries           : {len(ig['audit_trail'])}")
    print(f"Issues                        : {issues if issues else 'None'}")

    assert f_s >= 99, f"Exam Fairness Score {f_s} < 99"
    assert i_s >= 99, f"Certification Integrity Score {i_s} < 99"
    assert e_s >= 99, f"Score Explainability {e_s} < 99"
    assert st_s == 100, f"Platform Stability {st_s} != 100"
    print("[PASS] All CLI-R14 checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
