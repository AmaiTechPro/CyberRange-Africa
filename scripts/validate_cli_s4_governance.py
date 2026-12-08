#!/usr/bin/env python3
"""CLI-S4 CyberRange Governance, Compliance & Enterprise Risk Management Validation Suite."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ios_core_engine import (
    GRC_COMPLIANCE_DOMAINS,
    POLICY_SUBJECTS,
    RISK_DOMAINS,
    IOSCoreEngine,
    _compute_grc_scores,
    _ensure_grc_state,
)


def main() -> int:
    eng = IOSCoreEngine("ENTERPRISE-GRC-CORE-1")

    commands = [
        "grc policy define students id POL-STU-2026 mode mandatory",
        "grc policy define instructors id POL-INS-2026 mode mandatory",
        "grc policy define admins id POL-ADM-2026 mode mandatory",
        "grc policy define soc-teams id POL-SOC-2026 mode mandatory",
        "grc policy define architects id POL-ARC-2026 mode mandatory",
        "grc policy define tenants id POL-TEN-2026 mode mandatory",
        "grc policy define organizations id POL-ORG-2026 mode mandatory",
        "grc tenant govern dekut-university framework ISO27001-KENYA-DPA controls 48",
        "grc workflow approve approval-chains approver CISO-Board",
        "grc workflow approve change-governance approver CAB-Chair",
        "grc workflow approve exam-governance approver Academic-Senate",
        "grc change record CHG-2026-401 req brian-amai app cab-lead exec netops-bot ver soc-lead",
        "grc access-review periodic reviewer iam-auditor",
        "grc access-review privilege reviewer ciso-delegate",
        "grc access-review dormant-account reviewer secops-lead",
        "grc cert-governance verify",
        "grc risk assess operational-risk residual 7",
        "grc risk assess exam-risk residual 5",
        "grc risk assess security-risk residual 8",
        "grc risk assess privacy-risk residual 6",
        "grc risk assess tenant-risk residual 5",
        "grc risk assess platform-risk residual 6",
        "grc compliance verify all",
        "grc audit execute internal auditor internal-audit-lead",
        "grc audit execute external auditor big4-assurance-partner",
        "grc audit execute academic auditor university-accreditation-board",
        "grc audit execute certification auditor iso-17024-assessor",
        "grc ai monitor ai-recommendations",
        "grc ai monitor ai-grading",
        "grc ai monitor ai-decisions",
        "grc escalate policy-violation id ESC-001 action open",
        "grc escalate policy-violation id ESC-001 action resolve",
        "grc validate",
    ]

    for cmd in commands:
        out = eng.execute_line(cmd)
        if out is None:
            print(f"[FAIL] Command returned None: {cmd}")
            return 1

    show_cmds = [
        "show grc dashboard",
        "show executive risk dashboard",
        "show grc maturity",
        "show grc forensic",
    ]
    for sc in show_cmds:
        res = eng.execute_line(sc)
        if not res:
            print(f"[FAIL] Show command empty: {sc}")
            return 1

    grc = _ensure_grc_state(eng)
    assert len(POLICY_SUBJECTS) == 7
    assert len(RISK_DOMAINS) == 6
    assert len(GRC_COMPLIANCE_DOMAINS) == 6

    g_s, c_s, a_s, r_s, st_s, issues = _compute_grc_scores(grc)

    print("========================================")
    print("CLI-S4 GOVERNANCE, COMPLIANCE & ERM VALIDATION")
    print("========================================")
    print(f"Governance Readiness : {g_s}/100 (Target >= 100)")
    print(f"Compliance Readiness : {c_s}/100 (Target >= 99)")
    print(f"Audit Readiness      : {a_s}/100 (Target >= 100)")
    print(f"Risk Visibility      : {r_s}/100 (Target >= 99)")
    print(f"Platform Stability   : {st_s}/100 (Target == 100)")
    print(f"Audits Completed     : {len(grc['audits'])}")
    print(f"Forensic Records     : {len(grc['forensic_history'])}")
    print(f"Issues               : {issues if issues else 'None'}")

    assert g_s >= 100, f"Governance Readiness {g_s} < 100"
    assert c_s >= 99, f"Compliance Readiness {c_s} < 99"
    assert a_s >= 100, f"Audit Readiness {a_s} < 100"
    assert r_s >= 99, f"Risk Visibility {r_s} < 99"
    assert st_s == 100, f"Platform Stability {st_s} != 100"
    print("[PASS] All CLI-S4 Governance, Compliance & ERM checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
