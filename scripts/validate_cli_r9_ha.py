#!/usr/bin/env python3
"""CLI-R9 High Availability & Enterprise Resiliency Validation Suite."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ios_core_engine import IOSCoreEngine, _compute_ha_scores, _ensure_ha_state


def main() -> int:
    eng = IOSCoreEngine("CORE-GW-1")

    commands = [
        "standby 10 ip 10.10.10.1",
        "standby 10 priority 120",
        "standby 10 preempt",
        "standby 10 authentication md5 key-string CYBER-HA",
        "standby 10 timers 1 3",
        "vrrp 20 ip 10.10.20.1",
        "vrrp 20 priority 130",
        "vrrp 20 preempt",
        "glbp 30 ip 10.10.30.1",
        "glbp 30 priority 125",
        "glbp 30 preempt",
        "glbp 30 load-balancing weighted",
        "ip sla 100 icmp-echo 8.8.8.8 frequency 5",
        "ip sla 101 http get http://10.10.99.20/health",
        "ip sla 102 dns corp.cyberrange.local 10.10.99.10",
        "ip sla 103 tcp-connect 10.10.99.30 443",
        "track 1 ip sla 100 reachability",
        "track 2 interface GigabitEthernet0/1 line-protocol",
        "track 3 ip route 0.0.0.0/0 reachability",
        "standby 10 track 1 decrement 30",
        "ha isp configure primary ISP-A 198.51.100.1 secondary ISP-B 203.0.113.1",
    ]

    for cmd in commands:
        out = eng.execute_line(cmd)
        if out is None:
            print(f"[FAIL] Command returned None: {cmd}")
            return 1

    # Simulate ISP Outage & Gateway Failure + Automatic Recovery
    eng.execute_line("ha fault inject isp-outage ISP-A")
    eng.execute_line("ha fault heal isp-outage ISP-A")
    eng.execute_line("ha fault inject gateway-failure HSRP-10")
    eng.execute_line("ha fault heal gateway-failure HSRP-10")

    show_cmds = [
        "show standby",
        "show standby brief",
        "show vrrp",
        "show glbp",
        "show ip sla statistics",
        "show ip sla summary",
        "show track",
        "show ha summary",
        "show resiliency analytics",
    ]
    for sc in show_cmds:
        res = eng.execute_line(sc)
        if not res:
            print(f"[FAIL] Show command empty: {sc}")
            return 1

    ha = _ensure_ha_state(eng)
    ha_s, fo_s, res_s, stab_s, issues = _compute_ha_scores(ha)

    print("========================================")
    print("CLI-R9 HIGH AVAILABILITY VALIDATION")
    print("========================================")
    print(f"High Availability Readiness : {ha_s}/100 (Target >= 98)")
    print(f"Failover Readiness          : {fo_s}/100 (Target >= 98)")
    print(f"Enterprise Resiliency       : {res_s}/100 (Target >= 98)")
    print(f"Platform Stability          : {stab_s}/100 (Target == 100)")
    print(f"Issues                      : {issues if issues else 'None'}")

    assert ha_s >= 98, f"HA Readiness {ha_s} < 98"
    assert fo_s >= 98, f"Failover Readiness {fo_s} < 98"
    assert res_s >= 98, f"Enterprise Resiliency {res_s} < 98"
    assert stab_s == 100, f"Platform Stability {stab_s} != 100"
    print("[PASS] All CLI-R9 checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
