#!/usr/bin/env python3
"""CLI-S6 CyberRange AI Mentor, AI Architect, AI Tutor & Learning Intelligence Validation Suite."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ios_core_engine import (
    ARCHITECTURE_DESIGN_DOMAINS,
    CAREER_PATHWAYS,
    DESIGN_REVIEW_DIMENSIONS,
    IOSCoreEngine,
    _compute_ai_intelligence_scores,
    _ensure_ai_intelligence_state,
)


def main() -> int:
    eng = IOSCoreEngine("AI-INTELLIGENCE-CORE-1")

    commands = [
        "ai mentor student brian-amai mode guidance",
        "ai mentor student brian-amai mode weakness-analysis",
        "ai mentor student brian-amai mode study-plan",
        "ai coach ccna mock-exam topic OSPFv2-MultiArea",
        "ai coach ccnp automation topic NETCONF-YANG-Telemetry",
        "ai coach ccie architecture-review topic EVPN-VXLAN-MultiSite",
        "ai troubleshoot coach issue BGP-FLAP-01 stage 1",
        "ai troubleshoot coach issue BGP-FLAP-01 stage 2",
        "ai troubleshoot coach issue BGP-FLAP-01 stage 3",
        "ai troubleshoot coach issue BGP-FLAP-01 stage 4",
        "ai architect review campus topology DEKUT-CORE-CAMPUS",
        "ai architect review cloud topology HYBRID-AWS-AZURE-TRANSIT",
        "ai design evaluate all target ENTERPRISE-SPINE-LEAF",
        "ai generate lab ccie-scenario id LAB-AI-CCIE-01",
        "ai generate lab soc-incident id LAB-AI-SOC-02",
        "ai generate scenario routing-failure id SCN-AI-BGP-01",
        "ai generate scenario security-incident id SCN-AI-ZT-02",
        "ai career advise learner brian-amai target network-architect",
        "ai career advise learner brian-amai target ccie",
        "ai instructor assist create-exam course CCNA-200-301",
        "ai instructor assist create-rubric course CCNP-ENCOR",
        "ai adaptive recommend learner brian-amai action adjust-difficulty",
        "ai adaptive recommend learner brian-amai action recommend-labs",
        "ai learning-twin update learner brian-amai skill evpn-vxlan score 95",
        "ai validate",
    ]

    for cmd in commands:
        out = eng.execute_line(cmd)
        if out is None:
            print(f"[FAIL] Command returned None: {cmd}")
            return 1

    show_cmds = [
        "show ai intelligence dashboard",
        "show ai insights",
        "show ai learning twin brian-amai",
    ]
    for sc in show_cmds:
        res = eng.execute_line(sc)
        if not res:
            print(f"[FAIL] Show command empty: {sc}")
            return 1

    ai = _ensure_ai_intelligence_state(eng)
    assert len(ARCHITECTURE_DESIGN_DOMAINS) == 6
    assert len(DESIGN_REVIEW_DIMENSIONS) == 7
    assert len(CAREER_PATHWAYS) == 8

    m_s, l_s, a_s, st_s, issues = _compute_ai_intelligence_scores(ai)

    print("========================================")
    print("CLI-S6 AI MENTOR & LEARNING INTELLIGENCE VALIDATION")
    print("========================================")
    print(f"AI Mentorship Readiness : {m_s}/100 (Target >= 100)")
    print(f"Learning Intelligence   : {l_s}/100 (Target >= 100)")
    print(f"Adaptive Learning       : {a_s}/100 (Target >= 100)")
    print(f"Platform Stability      : {st_s}/100 (Target == 100)")
    print(f"Architecture Reviews    : {len(ai['architecture_reviews'])}")
    print(f"AI Labs & Scenarios     : {len(ai['generated_labs'])} Labs / {len(ai['generated_scenarios'])} Scenarios")
    print(f"Issues                  : {issues if issues else 'None'}")

    assert m_s >= 100, f"AI Mentorship Readiness {m_s} < 100"
    assert l_s >= 100, f"Learning Intelligence {l_s} < 100"
    assert a_s >= 100, f"Adaptive Learning {a_s} < 100"
    assert st_s == 100, f"Platform Stability {st_s} != 100"
    print("[PASS] All CLI-S6 AI Mentor, Architect, Tutor & Learning Intelligence checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
