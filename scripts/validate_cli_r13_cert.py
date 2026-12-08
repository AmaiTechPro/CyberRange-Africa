#!/usr/bin/env python3
"""CLI-R13 Instructor, Exam & Certification Engine Validation Suite."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ios_core_engine import CERT_QUESTION_BANK, IOSCoreEngine, _compute_cert_scores, _ensure_cert_state


def main() -> int:
    eng = IOSCoreEngine("CERT-ACADEMY-1")

    commands = [
        "instructor exam create EX-CCNA-FINAL track ccna cohort cohort-2026-a",
        "instructor exam create EX-CCNP-FINAL track ccnp-enterprise cohort cohort-2026-a",
        "proctor session start PROC-01 candidate brian-amai",
        "proctor verify PROC-01",
        "cert skill evaluate cli_proficiency 99",
        "cert skill evaluate switching 99",
        "cert skill evaluate routing 100",
        "cert skill evaluate wireless 99",
        "cert skill evaluate security 99",
        "cert skill evaluate automation 99",
        "cert skill evaluate troubleshooting 100",
        "cert skill evaluate architecture 99",
        "cert lab assess LAB-CCNA-CAPSTONE type configuration view routing",
        "cert lab assess LAB-CCNP-TROUBLESHOOT type troubleshooting view logical",
        "cert lab assess LAB-SEC-NGFW type security view security",
        "cert exam take ccna mode certification candidate brian-amai",
        "cert exam take ccnp-enterprise mode adaptive candidate brian-amai",
        "cert exam take ccnp-security mode certification candidate brian-amai",
        "cert exam take devnet mode lab candidate brian-amai",
        "cert exam take soc-analyst mode timed candidate brian-amai",
        "cert interview run architecture candidate brian-amai",
        "instructor report generate",
        "cert validate",
    ]

    for cmd in commands:
        out = eng.execute_line(cmd)
        if out is None:
            print(f"[FAIL] Command returned None: {cmd}")
            return 1

    show_cmds = [
        "show skill scores",
        "show certification dashboard",
        "show cert leaderboard",
        "show cert badges",
    ]
    for sc in show_cmds:
        res = eng.execute_line(sc)
        if not res:
            print(f"[FAIL] Show command empty: {sc}")
            return 1

    assert len(CERT_QUESTION_BANK) == 192, f"Expected 192 multi-format questions, got {len(CERT_QUESTION_BANK)}"

    ct = _ensure_cert_state(eng)
    cert_s, acc_s, inst_s, stab_s, issues = _compute_cert_scores(ct)

    print("========================================")
    print("CLI-R13 CERTIFICATION & EXAM VALIDATION")
    print("========================================")
    print(f"Certification Readiness : {cert_s}/100 (Target >= 99)")
    print(f"Assessment Accuracy     : {acc_s}/100 (Target >= 99)")
    print(f"Instructor Readiness    : {inst_s}/100 (Target >= 98)")
    print(f"Platform Stability      : {stab_s}/100 (Target == 100)")
    print(f"Question Bank Count     : {len(CERT_QUESTION_BANK)}")
    print(f"Credentials Issued      : {len(ct['badges'])}")
    print(f"Issues                  : {issues if issues else 'None'}")

    assert cert_s >= 99, f"Certification Readiness {cert_s} < 99"
    assert acc_s >= 99, f"Assessment Accuracy {acc_s} < 99"
    assert inst_s >= 98, f"Instructor Readiness {inst_s} < 98"
    assert stab_s == 100, f"Platform Stability {stab_s} != 100"
    print("[PASS] All CLI-R13 checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
