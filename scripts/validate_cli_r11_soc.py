#!/usr/bin/env python3
"""CLI-R11 SOC, Blue Team & Cyber Defense Operations Validation Suite."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ios_core_engine import IOSCoreEngine, SOC_ACADEMY_SCENARIOS, _compute_soc_scores, _ensure_soc_state


def main() -> int:
    eng = IOSCoreEngine("SOC-SIEM-1")

    commands = [
        "soc event generate authentication Failed-SSH-Burst 198.51.100.77 high",
        "soc event generate aaa AAA-Privilege-Escalation 10.10.20.44 high",
        "soc event generate radius RADIUS-Auth-Failure 10.10.50.14 medium",
        "soc event generate tacacs TACACS-Cmd-Denied 10.10.20.44 medium",
        "soc event generate acl ACL-EDGE-Deny-Scan 198.51.100.77 high",
        "soc event generate port-security PortSec-Violation-Gi0/8 00:11:22:33:44:55 high",
        "soc event generate dhcp-snooping Untrusted-DHCP-Offer-Gi0/12 10.10.10.250 critical",
        "soc event generate dai DAI-ARP-Mismatch-Gi0/12 10.10.10.250 critical",
        "soc event generate wireless-security Rogue-AP-Deauth-Flood 10.10.40.99 high",
        "soc detect brute-force 198.51.100.77",
        "soc detect rogue-dhcp 10.10.10.250",
        "soc detect arp-spoof 10.10.10.250",
        "soc detect mac-flood Gi0/8",
        "soc detect bpdu-attack Gi0/9",
        "soc detect reconnaissance 198.51.100.77",
        "soc detect unauthorized-login 10.10.20.44",
        "soc attack simulate arp-poisoning 10.10.10.250",
        "soc siem correlate",
        "soc hunt ioc 198.51.100.77",
        "forensics capture start GigabitEthernet0/12 arp-dhcp-capture",
        "forensics evidence collect EV-101 PCAP-And-CAM-Table Analyst-Brian",
        "soc incident create INC-2026-01 Multi-Vector-L2-L3-Intrusion critical",
        "soc incident phase INC-2026-01 identify",
        "soc incident phase INC-2026-01 contain",
        "soc incident phase INC-2026-01 eradicate",
        "soc incident phase INC-2026-01 recover",
        "soc incident phase INC-2026-01 lessons-learned",
        "soc validate",
    ]

    for cmd in commands:
        out = eng.execute_line(cmd)
        if out is None:
            print(f"[FAIL] Command returned None: {cmd}")
            return 1

    show_cmds = [
        "show security events",
        "show security timeline",
        "show siem dashboard",
        "show threat detections",
        "show incident summary",
        "show forensics summary",
        "show soc dashboard",
    ]
    for sc in show_cmds:
        res = eng.execute_line(sc)
        if not res:
            print(f"[FAIL] Show command empty: {sc}")
            return 1

    assert len(SOC_ACADEMY_SCENARIOS) == 200, f"Expected 200 SOC scenarios, got {len(SOC_ACADEMY_SCENARIOS)}"

    soc = _ensure_soc_state(eng)
    soc_s, td_s, bt_s, stab_s, issues = _compute_soc_scores(soc)

    print("========================================")
    print("CLI-R11 SOC & CYBER DEFENSE VALIDATION")
    print("========================================")
    print(f"SOC Readiness              : {soc_s}/100 (Target >= 98)")
    print(f"Threat Detection Readiness : {td_s}/100 (Target >= 98)")
    print(f"Blue Team Readiness        : {bt_s}/100 (Target >= 98)")
    print(f"Platform Stability         : {stab_s}/100 (Target == 100)")
    print(f"Academy Scenario Count     : {len(SOC_ACADEMY_SCENARIOS)}")
    print(f"Issues                     : {issues if issues else 'None'}")

    assert soc_s >= 98, f"SOC Readiness {soc_s} < 98"
    assert td_s >= 98, f"Threat Detection Readiness {td_s} < 98"
    assert bt_s >= 98, f"Blue Team Readiness {bt_s} < 98"
    assert stab_s == 100, f"Platform Stability {stab_s} != 100"
    print("[PASS] All CLI-R11 checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
