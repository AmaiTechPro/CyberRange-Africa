#!/usr/bin/env python3
"""CLI-S1 CyberRange Privacy, Trust & Tenant Isolation Validation Suite."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ios_core_engine import (
    SEGREGATED_DATA_DOMAINS,
    IOSCoreEngine,
    _compute_trust_scores,
    _ensure_trust_state,
)


def main() -> int:
    eng = IOSCoreEngine("TRUST-GOVERNANCE-1")

    commands = [
        "trust tenant register nairobi-academy category academy",
        "trust tenant register safaricom-enterprise category corporation",
        "trust tenant register noc-sec-team category team",
        "trust segregate verify dekut-university domain labs",
        "trust segregate verify dekut-university domain analytics",
        "trust segregate verify kenya-gov-ict domain digital_twins",
        "trust segregate verify nairobi-academy domain certificates",
        "privacy policy set dekut-university visibility tenant-private disclosure explicit-consent-required",
        "privacy policy set kenya-gov-ict visibility airgapped-tenant disclosure zero-external-disclosure",
        "privacy consent grant user brian-amai tenant dekut-university scope lab-telemetry",
        "privacy export request user brian-amai role architect tenant dekut-university artifact topologies",
        "privacy export request user student-01 role student tenant dekut-university artifact logs",
        "privacy analytics verify",
        "privacy exam verify",
        "governance access grant user brian-amai role architect mode abac tenant dekut-university",
        "governance access grant user guest-01 role guest-user mode least-privilege tenant dekut-university",
        "governance role check role student target grading-rubrics",
        "governance role check role instructor target grading-rubrics",
        "compliance audit data-governance",
        "compliance audit academic-integrity",
        "compliance audit privacy-standards",
        "compliance audit enterprise-governance",
        "trust security test horizontal-access source nairobi-academy target dekut-university",
        "trust security test vertical-escalation source student-01 target admin-console",
        "trust security test cross-tenant-query source safaricom-enterprise target kenya-gov-ict",
        "trust security test unauthorized-request source guest-01 target exam-bank",
        "trust audit record actor brian-amai op accessed resource vault://dekut-university/topologies tenant dekut-university",
        "trust validate",
    ]

    for cmd in commands:
        out = eng.execute_line(cmd)
        if out is None:
            print(f"[FAIL] Command returned None: {cmd}")
            return 1

    show_cmds = [
        "show privacy dashboard",
        "show forensic audit",
    ]
    for sc in show_cmds:
        res = eng.execute_line(sc)
        if not res:
            print(f"[FAIL] Show command empty: {sc}")
            return 1

    st = _ensure_trust_state(eng)
    assert len(SEGREGATED_DATA_DOMAINS) == 8, f"Expected 8 segregated domains, got {len(SEGREGATED_DATA_DOMAINS)}"

    p_s, i_s, t_s, c_s, st_s, issues = _compute_trust_scores(st)

    print("========================================")
    print("CLI-S1 PRIVACY, TRUST & ISOLATION VALIDATION")
    print("========================================")
    print(f"Privacy Readiness      : {p_s}/100 (Target >= 100)")
    print(f"Tenant Isolation       : {i_s}/100 (Target >= 100)")
    print(f"Trust Score            : {t_s}/100 (Target >= 100)")
    print(f"Compliance Readiness   : {c_s}/100 (Target >= 99)")
    print(f"Platform Stability     : {st_s}/100 (Target == 100)")
    print(f"Isolated Tenants       : {len(st['tenants'])}")
    print(f"Forensic Audit Events  : {len(st['audit_events'])}")
    print(f"Issues                 : {issues if issues else 'None'}")

    assert p_s >= 100, f"Privacy Readiness {p_s} < 100"
    assert i_s >= 100, f"Tenant Isolation {i_s} < 100"
    assert t_s >= 100, f"Trust Score {t_s} < 100"
    assert c_s >= 99, f"Compliance Readiness {c_s} < 99"
    assert st_s == 100, f"Platform Stability {st_s} != 100"
    print("[PASS] All CLI-S1 Privacy, Trust & Tenant Isolation checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
