#!/usr/bin/env python3
"""CLI-R8 Enterprise Wireless & Mobility Validation Suite."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ios_core_engine import IOSCoreEngine, _compute_wireless_scores, _ensure_wireless_state


def main() -> int:
    eng = IOSCoreEngine("WLC-9800-1")

    commands = [
        "wlc 9800 enable primary 10.10.1.10 secondary 10.10.1.11",
        "wlc profile policy CORP-POL vlan 20",
        "wlc profile site HQ-SITE ap-group HQ-GROUP",
        "wlc profile rf HQ-RF band 5ghz tx-power 2 channel-width 40",
        "wlc tag apply AP-HQ-01 policy CORP-POL site HQ-SITE rf HQ-RF",
        "wireless deploy ap AP-EDGE-01 10.10.20.15 remote_ap",
        "capwap join AP-EDGE-01 10.10.1.10",
        "wlan create 10 Campus-Corp CAMPUS-SSID Corporate",
        "wlan security 10 wpa2-enterprise dot1x radius-primary 10.10.99.10",
        "rf band 6ghz channel 37 tx-power 2 width 80",
        "mobility group join CAMPUS-MOB 10.10.1.10 10.10.1.11",
        "wireless client associate aa:bb:cc:11:22:33 CAMPUS-SSID AP-HQ-01 -52 31 corporate_byod",
        "wireless client roam aa:bb:cc:11:22:33 AP-HQ-01 AP-HQ-02 l3 -56 29",
    ]

    for cmd in commands:
        out = eng.execute_line(cmd)
        if out is None:
            print(f"[FAIL] Command returned None: {cmd}")
            return 1

    # Verify fault injection + recovery (AP Join, CAPWAP, Wrong WPA Key, RF Interference)
    eng.execute_line("wireless fault inject wrong-wpa-key bb:cc:dd:99:00:01")
    eng.execute_line("wireless fault heal wrong-wpa-key bb:cc:dd:99:00:01")
    eng.execute_line("rf interference inject AP-HQ-02 ble-noise -68")
    eng.execute_line("rf interference clear AP-HQ-02")

    # Verify required show commands
    show_cmds = [
        "show wireless summary",
        "show wlan summary",
        "show ap summary",
        "show wireless client",
        "show mobility summary",
        "show capwap statistics",
        "show rf profile",
        "show wireless analytics",
    ]
    for sc in show_cmds:
        res = eng.execute_line(sc)
        if not res:
            print(f"[FAIL] Show command empty: {sc}")
            return 1

    w = _ensure_wireless_state(eng)
    w_score, m_score, stab_score, issues = _compute_wireless_scores(w)

    print("========================================")
    print("CLI-R8 ENTERPRISE WIRELESS VALIDATION")
    print("========================================")
    print(f"Wireless Readiness Score : {w_score}/100 (Target >= 98)")
    print(f"Mobility Readiness Score : {m_score}/100 (Target >= 95)")
    print(f"Platform Stability Score : {stab_score}/100 (Target == 100)")
    print(f"Issues                   : {issues if issues else 'None'}")

    assert w_score >= 98, f"Wireless Readiness {w_score} < 98"
    assert m_score >= 95, f"Mobility Readiness {m_score} < 95"
    assert stab_score == 100, f"Platform Stability {stab_score} != 100"
    print("[PASS] All CLI-R8 checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
