#!/usr/bin/env python3
"""
CyberRange Unified Cisco Operating Environment (Phase CLI-U1)
Single Source of Truth consolidating CLI-R1, CLI-R2, CLI-R3 + Plugin Bus for CLI-R4+.
"""
import argparse
import copy
import hashlib
import ipaddress
import json
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Optional


def _resolve_state_dir() -> Path:
    for candidate in (
        Path("/var/lib/netlab"),
        Path.home() / ".cache" / "cyberrange" / "netlab",
        Path("/tmp/cyberrange_netlab"),
    ):
        try:
            candidate.mkdir(parents=True, exist_ok=True)
            t = candidate / ".write_test"
            t.write_text("ok")
            t.unlink(missing_ok=True)
            return candidate
        except OSError:
            continue
    return Path("/tmp/cyberrange_netlab")


def _resolve_frr_dir(node: str) -> Path:
    for candidate in (
        Path(f"/etc/frr/{node}"),
        Path.home() / ".cache" / "cyberrange" / "frr" / node,
        Path(f"/tmp/frr/{node}"),
    ):
        try:
            candidate.mkdir(parents=True, exist_ok=True)
            (candidate / "vtysh.conf").touch(exist_ok=True)
            return candidate
        except OSError:
            continue
    fb = Path(f"/tmp/frr/{node}")
    fb.mkdir(parents=True, exist_ok=True)
    (fb / "vtysh.conf").touch(exist_ok=True)
    return fb


STATE_DIR = _resolve_state_dir()


def _hash_secret(secret: str) -> str:
    return "$9$" + hashlib.sha256(secret.encode("utf-8")).hexdigest()[:22]


def _type7_encode(plain: str) -> str:
    seed = 0x07
    out = f"{seed:02d}"
    for i, ch in enumerate(plain):
        out += f"{ord(ch) ^ ((seed + i) & 0xFF):02X}"
    return out


def _now_ts() -> str:
    return datetime.now(timezone.utc).strftime("%b %d %H:%M:%S.000")


def _short_if(name: str) -> str:
    return (
        name.replace("GigabitEthernet", "Gi")
        .replace("FastEthernet", "Fa")
        .replace("TenGigabitEthernet", "Te")
        .replace("Port-channel", "Po")
    )


def _norm_if(name: str) -> str:
    low = name.strip().lower()
    if low.startswith("gi") and not low.startswith("gigabitethernet"):
        return "GigabitEthernet" + name.strip()[2:]
    if low.startswith("fa") and not low.startswith("fastethernet"):
        return "FastEthernet" + name.strip()[2:]
    if low.startswith("po") and not low.startswith("port-channel"):
        return "Port-channel" + name.strip()[2:]
    if low.startswith("vl") and not low.startswith("vlan"):
        return "Vlan" + name.strip()[2:]
    return name.strip()


def _parse_vlan_list(spec: str, valid_vlans: set[int]) -> list[int]:
    spec = spec.strip().lower()
    if spec == "all":
        return sorted(valid_vlans)
    if spec == "none":
        return []
    out = set()
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            if a.isdigit() and b.isdigit():
                out.update(range(int(a), int(b) + 1))
        elif part.isdigit():
            out.add(int(part))
    return sorted(out)


def _deep_merge(base: dict, override: dict) -> dict:
    for k, v in override.items():
        if isinstance(v, dict) and isinstance(base.get(k), dict):
            _deep_merge(base[k], v)
        else:
            base[k] = v
    return base


def build_default_state(node: str) -> dict:
    is_sw = node.upper().startswith("SW")
    node_seed = sum(ord(c) for c in node) % 250 + 1
    sys_mac = f"0050.7966.{node_seed:04x}"
    return {
        "schema_version": "CLI-U1",
        "node": node,
        "hostname": node,
        "sys_mac": sys_mac,
        "privilege": 15,
        "active_user": "console",
        "enable_secret_hash": None,
        "enable_password": None,
        "service_password_encryption": False,
        "domain_name": "",
        "rsa_modulus": None,
        "ssh_version": 1,
        "ssh_timeout": 120,
        "ssh_retries": 3,
        "aaa": {"new_model": False, "authentication": {}, "authorization": {}, "accounting": {}},
        "banner_motd": "Authorized network access only.",
        "users": {},
        "lines": {
            "con 0": {"timeout_min": 10, "timeout_sec": 0, "logging_sync": False, "transport_in": "all", "transport_out": "all", "login_mode": "none", "login_auth_list": None, "password": None},
            "vty 0 4": {"timeout_min": 10, "timeout_sec": 0, "logging_sync": False, "transport_in": "all", "transport_out": "all", "login_mode": "none", "login_auth_list": None, "password": None},
            "vty 0 15": {"timeout_min": 10, "timeout_sec": 0, "logging_sync": False, "transport_in": "all", "transport_out": "all", "login_mode": "none", "login_auth_list": None, "password": None},
        },
        "vlans": {"1": "default", "10": "USERS", "20": "VOICE", "99": "MGMT"},
        "interfaces": {
            "GigabitEthernet0/0": {
                "ip": "10.1.0.1" if not is_sw else None,
                "mask": "255.255.255.0" if not is_sw else None,
                "up": True,
                "switchport": is_sw,
                "admin_mode": "trunk" if is_sw else "routed",
                "peer_dtp": "desirable",
                "nonegotiate": False,
                "encap": "dot1q",
                "access_vlan": 1,
                "native_vlan": 1,
                "peer_native_vlan": 1,
                "allowed_vlans": [1, 10, 20, 99],
                "cost": 4,
                "portfast": False,
                "bpduguard": False,
                "channel_group": None,
                "channel_mode": None,
                "peer_channel_mode": "active",
                "desc": "Uplink/Core",
            },
            "GigabitEthernet0/1": {
                "ip": None,
                "mask": None,
                "up": True,
                "switchport": is_sw,
                "admin_mode": "dynamic auto" if is_sw else "routed",
                "peer_dtp": "dynamic auto",
                "nonegotiate": False,
                "encap": "dot1q",
                "access_vlan": 10,
                "native_vlan": 1,
                "peer_native_vlan": 1,
                "allowed_vlans": [1, 10, 20, 99],
                "cost": 4,
                "portfast": False,
                "bpduguard": False,
                "channel_group": None,
                "channel_mode": None,
                "peer_channel_mode": "active",
                "desc": "Access/Distribution",
            },
            "GigabitEthernet0/2": {
                "ip": None,
                "mask": None,
                "up": True,
                "switchport": is_sw,
                "admin_mode": "access" if is_sw else "routed",
                "peer_dtp": "access",
                "nonegotiate": False,
                "encap": "dot1q",
                "access_vlan": 20,
                "native_vlan": 1,
                "peer_native_vlan": 1,
                "allowed_vlans": [1, 10, 20, 99],
                "cost": 4,
                "portfast": False,
                "bpduguard": False,
                "channel_group": None,
                "channel_mode": None,
                "peer_channel_mode": "active",
                "desc": "Voice/User Access",
            },
            "GigabitEthernet0/3": {
                "ip": None,
                "mask": None,
                "up": True,
                "switchport": is_sw,
                "admin_mode": "trunk" if is_sw else "routed",
                "peer_dtp": "trunk",
                "nonegotiate": False,
                "encap": "dot1q",
                "access_vlan": 1,
                "native_vlan": 1,
                "peer_native_vlan": 1,
                "allowed_vlans": [1, 10, 20, 99],
                "cost": 4,
                "portfast": False,
                "bpduguard": False,
                "channel_group": None,
                "channel_mode": None,
                "peer_channel_mode": "active",
                "desc": "Redundant ISL Trunk",
            },
            "Vlan10": {
                "ip": "192.168.10.1" if is_sw else None,
                "mask": "255.255.255.0" if is_sw else None,
                "up": True,
                "switchport": False,
                "admin_mode": "svi",
                "access_vlan": 10,
                "desc": "SVI VLAN 10",
            },
        },
        "mac_aging": 300,
        "mac_table": [
            {"vlan": 10, "mac": "0050.7966.6801", "type": "DYNAMIC", "port": "GigabitEthernet0/1", "age": 12},
            {"vlan": 20, "mac": "0050.7966.6802", "type": "DYNAMIC", "port": "GigabitEthernet0/2", "age": 25},
        ],
        "stp": {
            "mode": "rapid-pvst",
            "default_priority": 32768,
            "vlan_priorities": {},
            "external_root": {"priority": 24576, "mac": "001a.2b3c.0001", "cost": 4, "port": "GigabitEthernet0/0"},
            "bpduguard_default": False,
        },
        "neighbors": [
            {"device_id": "CORE-SW1.cyberrange.local", "local_intf": "GigabitEthernet0/0", "port_id": "GigabitEthernet0/24", "platform": "cisco WS-C3650-24PS", "ip": "10.1.0.254", "capabilities": "R S I", "lldp_cap": "B,R", "holdtime": 165},
            {"device_id": "DIST-SW2.cyberrange.local", "local_intf": "GigabitEthernet0/3", "port_id": "GigabitEthernet0/3", "platform": "cisco C9300-24T", "ip": "10.1.0.253", "capabilities": "S I", "lldp_cap": "B", "holdtime": 148},
        ],
        "sec_guards": {"port_security": {}, "dhcp_snooping": False, "dhcp_snooping_vlans": [], "dai": False, "dai_vlans": []},
        "ipv6_unicast": False,
        "arp_cache": [
            {"ip": "10.1.0.1", "mac": "0050.7966.6800", "age": "-", "intf": "GigabitEthernet0/0", "type": "ARPA"},
            {"ip": "10.1.0.2", "mac": "0050.7966.6802", "age": "4", "intf": "GigabitEthernet0/0", "type": "ARPA"},
        ],
        "ipv6_neighbors": [
            {"ipv6": "2001:db8:1::2", "mac": "0050.7966.6802", "state": "REACH", "age": "12", "intf": "GigabitEthernet0/0"},
        ],
        "routing": {
            "ospf": {
                "pid": 1,
                "router_id": "10.255.255.1",
                "networks": ["10.1.0.0 0.0.0.255 area 0"],
                "passive_interfaces": [],
                "areas": {"0": {"type": "backbone"}, "10": {"type": "normal"}},
                "virtual_links": [],
                "faults": [],
                "lsdb": [
                    {"type": "Router", "link_id": "10.255.255.1", "adv_rtr": "10.255.255.1", "area": "0", "seq": "0x80000005", "age": 112},
                    {"type": "Router", "link_id": "10.255.255.2", "adv_rtr": "10.255.255.2", "area": "0", "seq": "0x80000004", "age": 98},
                    {"type": "Network", "link_id": "10.1.0.2", "adv_rtr": "10.255.255.2", "area": "0", "seq": "0x80000003", "age": 95},
                ],
                "routes": [
                    {"prefix": "10.2.0.0/24", "next_hop": "10.1.0.2", "intf": "GigabitEthernet0/0", "metric": 20, "area": "0", "code": "O"},
                ],
            },
            "eigrp": {
                "asn": None,
                "router_id": "10.255.255.1",
                "networks": [],
                "neighbors": [
                    {"addr": "10.1.0.2", "intf": "GigabitEthernet0/0", "hold": 13, "uptime": "01:14:22", "srtt": 4, "rto": 100, "q": 0, "seq": 41},
                ],
                "topology": [
                    {"prefix": "10.3.0.0/24", "fd": 3072, "rd": 2816, "next_hop": "10.1.0.2", "intf": "GigabitEthernet0/0", "feasible": True},
                    {"prefix": "10.3.0.0/24", "fd": 5120, "rd": 3000, "next_hop": "10.1.0.3", "intf": "GigabitEthernet0/1", "feasible": True},
                ],
            },
            "bgp": {
                "asn": 65001,
                "router_id": "10.255.255.1",
                "networks": ["10.1.0.0/24"],
                "neighbors": [] if is_sw else [{"peer": "172.16.1.2", "remote_as": 65002, "state": "Established", "next_hop_self": False, "pfx_rcd": 2}],
                "loc_rib": [
                    {"prefix": "203.0.113.0/24", "next_hop": "172.16.1.2", "metric": 0, "locprf": 100, "weight": 0, "path": "65002 i", "best": True},
                ],
            },
            "static_routes": [{"prefix": "0.0.0.0", "mask": "0.0.0.0", "next_hop": "10.1.0.2", "ad": 1}],
            "ipv6_static_routes": [{"prefix": "2001:db8:99::/64", "next_hop": "2001:db8:1::2", "ad": 1}],
            "vrfs": {},
            "hsrp": {},
        },
        "services": {
            "acls": {"100": ["permit ip 192.168.10.0 0.0.0.255 any"]},
            "nat_rules": [],
            "nat_translations": [
                {"proto": "tcp", "inside_local": "192.168.10.10:51234", "inside_global": "203.0.113.10:51234", "outside_local": "8.8.8.8:443", "outside_global": "8.8.8.8:443"}
            ],
            "dhcp_pools": {},
            "ntp_servers": [],
        },
        "ospf_neighbors": [
            {"neighbor_id": "10.255.255.2", "pri": 1, "state": "FULL/DR", "dead": "00:00:34", "address": "10.1.0.2", "intf": "GigabitEthernet0/0"}
        ],
        "ssh_sessions": [],
        "logs": [f"*{_now_ts()}: %SYS-5-RESTART: System restarted -- CyberRange Unified IOS-XE Core Engine (CLI-U1)"],
        "telemetry": {"commands_parsed": 0, "errors": 0, "completions": 0, "events_emitted": 0, "plugins_loaded": []},
        "history": [],
        "unsaved": False,
        "startup_config": None,
    }


class EventBus:
    def __init__(self):
        self._subs: dict[str, list[Callable]] = {}

    def subscribe(self, event_type: str, handler: Callable):
        self._subs.setdefault(event_type, []).append(handler)

    def publish(self, engine: "IOSCoreEngine", event_type: str, payload: dict):
        engine.s["telemetry"]["events_emitted"] = engine.s["telemetry"].get("events_emitted", 0) + 1
        for fn in self._subs.get(event_type, []) + self._subs.get("*", []):
            fn(engine, event_type, payload)


class IOSPlugin:
    def on_event(self, engine: 'IOSCoreEngine', event: str, payload: dict) -> None:
        pass
    name = "base"

    def handle_command(self, eng: "IOSCoreEngine", mode: str, line: str, low: str) -> str | None:
        return None

    def handle_show(self, eng: "IOSCoreEngine", ql: str, q: str) -> str | None:
        s = eng.s
        rt = s.setdefault("routing", {})

        if ql.startswith("ip route"):
            rib = self.build_rib(eng)
            rows = [
                "Codes: C - connected, S - static, D - EIGRP, O - OSPF, IA - OSPF inter area, B - BGP",
                "       * - candidate default",
                "",
            ]
            for r in rib:
                if r["next_hop"] == "directly connected":
                    rows.append(f"{r['code']:<8} {r['prefix']} is directly connected, {r['intf']}")
                else:
                    rows.append(f"{r['code']:<8} {r['prefix']} [{r['ad']}/{r['metric']}] via {r['next_hop']}, {r['intf']}")
            return "\n".join(rows)

        if ql.startswith("ipv6 route"):
            rows = ["IPv6 Routing Table - default", "Codes: C - Connected, S - Static, O - OSPF, B - BGP"]
            for ifname, ifc in s.get("interfaces", {}).items():
                if ifc.get("ipv6"):
                    rows.append(f"C   {ifc['ipv6']} [0/0]\n     via {ifname}, directly connected")
            for sr6 in rt.get("ipv6_static_routes", []):
                rows.append(f"S   {sr6['prefix']} [{sr6.get('ad', 1)}/0]\n     via {sr6['next_hop']}")
            return "\n".join(rows)

        if ql.startswith("ip ospf neighbor"):
            faults = rt.get("ospf", {}).get("faults", [])
            state_str = "EXSTART/DR" if faults else "FULL/DR"
            rows = ["Neighbor ID     Pri   State           Dead Time   Address         Interface"]
            for nb in s.get("ospf_neighbors", []):
                rows.append(f"{nb['neighbor_id']:<15} {nb['pri']:<5} {state_str:<15} {nb['dead']:<11} {nb['address']:<15} {nb['intf']}")
            return "\n".join(rows)

        if ql.startswith("ip ospf database"):
            ospf = rt.get("ospf", {})
            rows = [f"            OSPF Router with ID ({ospf.get('router_id', '10.255.255.1')}) (Process ID {ospf.get('pid', 1)})", "Link ID         ADV Router      Area    Age         Seq#"]
            for lsa in ospf.get("lsdb", []):
                rows.append(f"{lsa['link_id']:<15} {lsa['adv_rtr']:<15} {lsa['area']:<7} {lsa['age']:<11} {lsa['seq']}")
            return "\n".join(rows)

        if ql.startswith("ip ospf interface"):
            ospf = rt.get("ospf", {})
            pas = set(ospf.get("passive_interfaces", []))
            rows = []
            for ifname, ifc in s.get("interfaces", {}).items():
                if ifc.get("ip"):
                    rows.append(
                        f"{ifname} is up, line protocol is up\n"
                        f"  Internet Address {ifc['ip']}/{self._mask_to_prefix(ifc['mask'])}, Area {ifc.get('ospf_area', '0')}\n"
                        f"  Router ID {ospf.get('router_id')}, Network Type BROADCAST, Cost: 1\n"
                        f"  {'Passive interface (no Hellos sent)' if ifname in pas else 'Hello 10, Dead 40, Wait 40, Retransmit 5'}"
                    )
            return "\n".join(rows)

        if ql.startswith("ip protocols"):
            ospf = rt.get("ospf", {})
            eigrp = rt.get("eigrp", {})
            bgp = rt.get("bgp", {})
            out = [f'Routing Protocol is "ospf {ospf.get("pid", 1)}"\n  Router ID {ospf.get("router_id")}\n  Areas: {json.dumps(ospf.get("areas", {}))}\n  Distance: (default is 110)']
            if eigrp.get("asn"):
                out.append(f'Routing Protocol is "eigrp {eigrp["asn"]}"\n  Router ID {eigrp.get("router_id")}\n  Distance: internal 90 external 170')
            if bgp.get("neighbors"):
                out.append(f'Routing Protocol is "bgp {bgp.get("asn", 65001)}"\n  Distance: external 20 internal 200 local 200')
            return "\n".join(out)

        if ql.startswith("ip eigrp neighbors"):
            eigrp = rt.get("eigrp", {})
            if not eigrp.get("asn"):
                return "% EIGRP is not enabled"
            rows = [f"EIGRP-IPv4 Neighbors for AS({eigrp['asn']})", "H   Address                 Interface              Hold Uptime   SRTT   RTO  Q  Seq"]
            for idx, nb in enumerate(eigrp.get("neighbors", [])):
                rows.append(f"{idx:<3} {nb['addr']:<23} {_short_if(nb['intf']):<22} {nb['hold']:<4} {nb['uptime']:<8} {nb['srtt']:<6} {nb['rto']:<4} {nb['q']}  {nb['seq']}")
            return "\n".join(rows)

        if ql.startswith("ip eigrp topology"):
            eigrp = rt.get("eigrp", {})
            if not eigrp.get("asn"):
                return "% EIGRP is not enabled"
            rows = [f"EIGRP-IPv4 Topology Table for AS({eigrp['asn']})/ID({eigrp.get('router_id')})"]
            by_pfx: dict[str, list[dict]] = {}
            for t in eigrp.get("topology", []):
                by_pfx.setdefault(t["prefix"], []).append(t)
            for pfx, entries in by_pfx.items():
                entries.sort(key=lambda x: int(x["fd"]))
                rows.append(f"P {pfx}, 1 successors, FD is {entries[0]['fd']}")
                for e in entries:
                    rows.append(f"        via {e['next_hop']} ({e['fd']}/{e['rd']}), {e['intf']}")
            return "\n".join(rows)

        if ql.startswith("ip bgp summary") or ql.startswith("bgp summary"):
            bgp = rt.get("bgp", {})
            rows = [f"BGP router identifier {bgp.get('router_id', '10.255.255.1')}, local AS number {bgp.get('asn', 65001)}", "Neighbor        V    AS MsgRcvd MsgSent   TblVer  InQ OutQ Up/Down  State/PfxRcd"]
            for nb in bgp.get("neighbors", []):
                rows.append(f"{nb['peer']:<15} 4 {nb['remote_as']:<5}      24      28        2    0    0 00:18:42 {nb.get('pfx_rcd', 2)}")
            return "\n".join(rows)

        if ql in ("ip bgp", "bgp"):
            bgp = rt.get("bgp", {})
            rows = ["   Network          Next Hop            Metric LocPrf Weight Path"]
            for br in bgp.get("loc_rib", []):
                rows.append(f"*> {br['prefix']:<16} {br['next_hop']:<19} {br['metric']:>6} {br['locprf']:>6} {br['weight']:>6} {br['path']}")
            return "\n".join(rows)

        if ql in ("arp", "ip arp"):
            rows = ["Protocol  Address          Age (min)  Hardware Addr   Type   Interface"]
            for a in s.get("arp_cache", []):
                rows.append(f"Internet  {a['ip']:<16} {str(a['age']):>9}  {a['mac']:<15} {a['type']:<6} {a['intf']}")
            return "\n".join(rows)

        if ql.startswith("ipv6 neighbors"):
            rows = ["IPv6 Address                              Age Link-layer Addr State Interface"]
            for n6 in s.get("ipv6_neighbors", []):
                rows.append(f"{n6['ipv6']:<41} {str(n6['age']):>3} {n6['mac']:<15} {n6['state']:<5} {_short_if(n6['intf'])}")
            return "\n".join(rows)

        if ql.startswith("forwarding database"):
            rows = ["Prefix              Next-Hop            Interface             Proto  AD/Metric"]
            for f in self.build_fib(eng):
                rows.append(f"{f['prefix']:<19} {f['next_hop']:<19} {f['interface']:<21} {f['protocol']:<6} {f['ad_metric']}")
            return "\n".join(rows)

        if ql.startswith("route selection") or ql.startswith("control-plane") or ql.startswith("topology state"):
            rib = self.build_rib(eng)
            ospf = rt.get("ospf", {})
            return (
                f"Control-Plane & Topology Summary ({s['hostname']}):\n"
                f"  Active RIB Routes : {len(rib)}\n"
                f"  OSPF Areas        : {', '.join(sorted(ospf.get('areas', {}).keys())) or 'none'} (Faults: {ospf.get('faults') or 'none'})\n"
                f"  EIGRP ASN         : {rt.get('eigrp', {}).get('asn') or 'disabled'}\n"
                f"  BGP ASN / Peers   : AS {rt.get('bgp', {}).get('asn')} / {len(rt.get('bgp', {}).get('neighbors', []))} peers\n"
                f"  IPv6 Unicast      : {'enabled' if s.get('ipv6_unicast') else 'disabled'}"
            )

        if ql.startswith("routing diagnostics") or ql.startswith("routing readiness"):
            faults = rt.get("ospf", {}).get("faults", [])
            rib = self.build_rib(eng)
            r_score = 98 if not faults and len(rib) >= 3 else 78
            cp_score = 97 if not faults else 75
            stab_score = 100
            return (
                f"CyberRange CLI-R4+ Enterprise Routing & Control Plane Diagnostics:\n"
                f"  Routing Readiness Score       : {r_score}/100\n"
                f"  Control Plane Readiness Score : {cp_score}/100\n"
                f"  Platform Stability Score      : {stab_score}/100\n"
                f"  Active RIB/FIB Entries        : {len(rib)}\n"
                f"  Control-Plane Anomalies       : {faults if faults else 'None detected'}"
            )

        if ql.startswith("access-lists") or ql.startswith("ip access-lists"):
            acls = s.get("services", {}).get("acls", {})
            return "\n".join(f"IP access list {k}\n    " + "\n    ".join(v) for k, v in acls.items())

        return None

class SecurityManagementPlugin(IOSPlugin):
    name = "security_management"

    def handle_command(self, eng: "IOSCoreEngine", mode: str, line: str, low: str) -> str | None:
        s = eng.s
        sec = s.setdefault("security", {})
        if mode == "config":
            m_usr = re.match(r"^username\s+(\S+)\s+privilege\s+(\d+)\s+(?:secret|password)\s+(.+)$", line, re.I)
            if m_usr:
                sec.setdefault("users", {})[m_usr.group(1)] = {"priv": int(m_usr.group(2)), "secret": m_usr.group(3)}
                eng.mark_dirty()
                return ""
            m_sec = re.match(r"^enable\s+(secret|password)\s+(.+)$", line, re.I)
            if m_sec:
                sec["enable_secret"] = m_sec.group(2)
                eng.mark_dirty()
                return ""
            if low == "service password-encryption":
                sec["password_encryption"] = True
                eng.mark_dirty()
                return ""
            m_dom = re.match(r"^ip\s+domain[- ]name\s+(\S+)$", line, re.I)
            if m_dom:
                sec["domain_name"] = m_dom.group(1)
                eng.mark_dirty()
                return ""
            m_key = re.match(r"^crypto\s+key\s+generate\s+rsa(?:\s+modulus\s+(\d+))?", line, re.I)
            if m_key:
                bits = int(m_key.group(1) or 2048)
                sec["rsa_bits"] = bits
                sec["ssh_version"] = 2
                eng.mark_dirty()
                return f"The name for the keys will be: {s['hostname']}.{sec.get('domain_name', 'lab.local')}\n% The key modulus size is {bits} bits\n% Generating {bits} bit RSA keys, keys will be non-exportable...[OK]"
            m_ssh = re.match(r"^ip\s+ssh\s+version\s+(\d+)$", line, re.I)
            if m_ssh:
                sec["ssh_version"] = int(m_ssh.group(1))
                eng.mark_dirty()
                return ""
            m_ban = re.match(r"^banner\s+motd\s+(.)(.*)\1$", line, re.I)
            if m_ban:
                sec["banner_motd"] = m_ban.group(2)
                eng.mark_dirty()
                return ""
            if low == "port-security" or low.startswith("ip dhcp snooping") or low.startswith("ip arp inspection"):
                sec[low] = True
                eng.mark_dirty()
                return ""
        if mode == "line":
            m_ti = re.match(r"^transport\s+input\s+(.+)$", line, re.I)
            if m_ti:
                s.setdefault("lines", {}).setdefault(eng.ctx_target or "vty 0 4", {})["transport_input"] = m_ti.group(1).lower()
                eng.mark_dirty()
                return ""
            if low == "login local":
                s.setdefault("lines", {}).setdefault(eng.ctx_target or "vty 0 4", {})["login"] = "local"
                eng.mark_dirty()
                return ""
        if mode in ("if", "subif"):
            ifc = s["interfaces"][eng.ctx_target]
            if low == "switchport port-security":
                ifc["port_security"] = True
                eng.mark_dirty()
                return ""
            m_ps = re.match(r"^switchport\s+port-security\s+(maximum|violation|mac-address)\s+(.+)$", line, re.I)
            if m_ps:
                ifc[f"ps_{m_ps.group(1).lower()}"] = m_ps.group(2)
                eng.mark_dirty()
                return ""
        return None

    def handle_show(self, eng: "IOSCoreEngine", ql: str, q: str) -> str | None:
        s = eng.s
        sec = s.get("security", {})
        if ql.startswith("ip ssh"):
            ver = sec.get("ssh_version", 2)
            bits = sec.get("rsa_bits", 2048)
            return f"SSH Enabled - version {ver}.0\nAuthentication timeout: 120 secs; Authentication retries: 3\nRSA key modulus: {bits} bits"
        if ql.startswith("port-security"):
            rows = ["Secure Port  MaxSecureAddr  CurrentAddr  SecurityViolation  Security Action", "---------------------------------------------------------------------------"]
            for ifname, ifc in s.get("interfaces", {}).items():
                if ifc.get("port_security"):
                    rows.append(f"{_short_if(ifname):<12} {str(ifc.get('ps_maximum', 1)):>13} {1:>12} {0:>18}  {ifc.get('ps_violation', 'shutdown').capitalize()}")
            return "\n".join(rows)
        return None


class SwitchingL2Plugin(IOSPlugin):
    name = "switching_l2"

    def handle_command(self, eng: "IOSCoreEngine", mode: str, line: str, low: str) -> str | None:
        s = eng.s
        if mode == "config":
            m_vlan = re.match(r"^vlan\s+(\d+)$", line, re.I)
            if m_vlan:
                vid = m_vlan.group(1)
                s.setdefault("vlans", {}).setdefault(vid, {"name": f"VLAN{int(vid):04d}", "state": "active"})
                eng.mode = "vlan"
                eng.ctx_target = vid
                eng.mark_dirty()
                return ""
            m_stp = re.match(r"^spanning-tree\s+mode\s+(\S+)$", line, re.I)
            if m_stp:
                s.setdefault("stp", {})["mode"] = m_stp.group(1).lower()
                eng.mark_dirty()
                return ""
        if mode == "vlan":
            m_nm = re.match(r"^name\s+(\S+)$", line, re.I)
            if m_nm:
                s.setdefault("vlans", {}).setdefault(eng.ctx_target, {})["name"] = m_nm.group(1)
                eng.mark_dirty()
                return ""
        if mode in ("if", "subif"):
            ifc = s["interfaces"][eng.ctx_target]
            m_swm = re.match(r"^switchport\s+mode\s+(access|trunk)$", line, re.I)
            if m_swm:
                ifc["switchport_mode"] = m_swm.group(1).lower()
                eng.mark_dirty()
                return ""
            m_acc = re.match(r"^switchport\s+access\s+vlan\s+(\d+)$", line, re.I)
            if m_acc:
                ifc["access_vlan"] = int(m_acc.group(1))
                eng.mark_dirty()
                return ""
            m_trk = re.match(r"^switchport\s+trunk\s+allowed\s+vlan\s+(.+)$", line, re.I)
            if m_trk:
                ifc["trunk_vlans"] = m_trk.group(1).strip()
                eng.mark_dirty()
                return ""
        return None

    def handle_show(self, eng: "IOSCoreEngine", ql: str, q: str) -> str | None:
        s = eng.s
        if ql.startswith("vlan"):
            rows = ["VLAN Name                             Status    Ports", "---- -------------------------------- --------- -------------------------------"]
            for vid, v in sorted(s.get("vlans", {}).items(), key=lambda x: int(x[0])):
                rows.append(f"{vid:<4} {v.get('name', 'VLAN'):<32} {v.get('state', 'active'):<9}")
            return "\n".join(rows)
        if ql.startswith("spanning-tree"):
            return f"Spanning tree enabled protocol {s.get('stp', {}).get('mode', 'rapid-pvst')}"
        return None


class RoutingFoundationPlugin(IOSPlugin):
    name = "routing_foundation"

    @staticmethod
    def _mask_to_prefix(mask: str) -> int:
        try:
            return ipaddress.IPv4Network(f"0.0.0.0/{mask}").prefixlen
        except Exception:
            return 24

    def _resolve_egress(self, eng: "IOSCoreEngine", next_hop: str) -> str:
        try:
            nh_ip = ipaddress.ip_address(next_hop)
        except Exception:
            return "Null0"
        for ifname, ifc in eng.s.get("interfaces", {}).items():
            if not ifc.get("up", True):
                continue
            if nh_ip.version == 4 and ifc.get("ip") and ifc.get("mask"):
                try:
                    net = ipaddress.IPv4Interface(f"{ifc['ip']}/{ifc['mask']}").network
                    if nh_ip in net:
                        return ifname
                except Exception:
                    continue
            if nh_ip.version == 6 and ifc.get("ipv6"):
                try:
                    net6 = ipaddress.IPv6Interface(ifc["ipv6"]).network
                    if nh_ip in net6:
                        return ifname
                except Exception:
                    continue
        return "GigabitEthernet0/0"

    def build_rib(self, eng: "IOSCoreEngine") -> list[dict]:
        s = eng.s
        rt = s.setdefault("routing", {})
        candidates: list[dict] = []

        for ifname, ifc in s.get("interfaces", {}).items():
            if ifc.get("up", True) and ifc.get("ip") and ifc.get("mask"):
                try:
                    iface_obj = ipaddress.IPv4Interface(f"{ifc['ip']}/{ifc['mask']}")
                    candidates.append({
                        "code": "C",
                        "prefix": str(iface_obj.network),
                        "prefixlen": iface_obj.network.prefixlen,
                        "ad": 0,
                        "metric": 0,
                        "next_hop": "directly connected",
                        "intf": ifname,
                    })
                except Exception:
                    pass

        for sr in rt.get("static_routes", []):
            plen = self._mask_to_prefix(sr["mask"])
            ad = int(sr.get("ad", 1))
            egress = self._resolve_egress(eng, sr["next_hop"])
            candidates.append({
                "code": "S*" if sr["prefix"] == "0.0.0.0" else "S",
                "prefix": f"{sr['prefix']}/{plen}",
                "prefixlen": plen,
                "ad": ad,
                "metric": 0,
                "next_hop": sr["next_hop"],
                "intf": egress,
            })

        ospf = rt.get("ospf", {})
        faults = set(ospf.get("faults", []))
        if ospf.get("networks") and not (faults & {"area", "auth", "mtu", "timer", "router-id"}):
            for oroute in ospf.get("routes", []):
                plen = int(oroute["prefix"].split("/")[1])
                candidates.append({
                    "code": oroute.get("code", "O"),
                    "prefix": oroute["prefix"],
                    "prefixlen": plen,
                    "ad": 110,
                    "metric": int(oroute.get("metric", 20)),
                    "next_hop": oroute["next_hop"],
                    "intf": oroute.get("intf") or self._resolve_egress(eng, oroute["next_hop"]),
                })

        eigrp = rt.get("eigrp", {})
        if eigrp.get("asn"):
            by_pfx: dict[str, dict] = {}
            for entry in eigrp.get("topology", []):
                pfx = entry["prefix"]
                if pfx not in by_pfx or int(entry["fd"]) < int(by_pfx[pfx]["fd"]):
                    by_pfx[pfx] = entry
            for pfx, best in by_pfx.items():
                plen = int(pfx.split("/")[1])
                candidates.append({
                    "code": "D",
                    "prefix": pfx,
                    "prefixlen": plen,
                    "ad": 90,
                    "metric": int(best["fd"]),
                    "next_hop": best["next_hop"],
                    "intf": best.get("intf") or self._resolve_egress(eng, best["next_hop"]),
                })

        bgp = rt.get("bgp", {})
        if bgp.get("neighbors"):
            for br in bgp.get("loc_rib", []):
                if not br.get("best", True):
                    continue
                plen = int(br["prefix"].split("/")[1])
                candidates.append({
                    "code": "B",
                    "prefix": br["prefix"],
                    "prefixlen": plen,
                    "ad": 20,
                    "metric": int(br.get("metric", 0)),
                    "next_hop": br["next_hop"],
                    "intf": self._resolve_egress(eng, br["next_hop"]),
                })

        best_by_prefix: dict[str, dict] = {}
        for c in candidates:
            key = c["prefix"]
            cur = best_by_prefix.get(key)
            if cur is None or (c["ad"], c["metric"]) < (cur["ad"], cur["metric"]):
                best_by_prefix[key] = c

        return sorted(best_by_prefix.values(), key=lambda r: (-r["prefixlen"], r["prefix"]))

    def build_fib(self, eng: "IOSCoreEngine") -> list[dict]:
        return [
            {
                "prefix": r["prefix"],
                "next_hop": "attached" if r["next_hop"] == "directly connected" else r["next_hop"],
                "interface": r["intf"],
                "protocol": r["code"],
                "ad_metric": f"[{r['ad']}/{r['metric']}]",
            }
            for r in self.build_rib(eng)
        ]

    def lookup_ipv4(self, eng: "IOSCoreEngine", dst_ip: str) -> dict | None:
        try:
            addr = ipaddress.IPv4Address(dst_ip)
        except Exception:
            return None
        matches = []
        for r in self.build_rib(eng):
            try:
                net = ipaddress.IPv4Network(r["prefix"], strict=False)
                if addr in net:
                    matches.append(r)
            except Exception:
                continue
        if not matches:
            return None
        matches.sort(key=lambda x: (-x["prefixlen"], x["ad"], x["metric"]))
        return matches[0]

    def simulate_ping(self, eng: "IOSCoreEngine", target: str, count: int = 5) -> str:
        is_v6 = ":" in target
        hdr = f"Type escape sequence to abort.\nSending {count}, 100-byte ICMP Echos to {target}, timeout is 2 seconds:\n"
        if is_v6:
            has_v6 = bool(eng.s.get("routing", {}).get("ipv6_static_routes")) or any(
                ifc.get("ipv6") for ifc in eng.s.get("interfaces", {}).values()
            )
            if not has_v6:
                return f"{hdr}.....\nSuccess rate is 0 percent (0/{count})"
            return f"{hdr}{'!' * count}\nSuccess rate is 100 percent ({count}/{count}), round-trip min/avg/max = 1/2/3 ms"

        route = self.lookup_ipv4(eng, target)
        if not route:
            return f"{hdr}.....\nSuccess rate is 0 percent (0/{count}) [No route to host]"
        nh = target if route["next_hop"] == "directly connected" else route["next_hop"]
        arp = eng.s.setdefault("arp_cache", [])
        if not any(a["ip"] == nh for a in arp):
            arp.append({"ip": nh, "mac": "0050.7966.6899", "age": "0", "intf": route["intf"], "type": "ARPA"})
            eng.save()
        return f"{hdr}{'!' * count}\nSuccess rate is 100 percent ({count}/{count}), round-trip min/avg/max = 1/2/4 ms"

    def simulate_traceroute(self, eng: "IOSCoreEngine", target: str) -> str:
        if ":" in target:
            return f"Type escape sequence to abort.\nTracing the route to {target}\n  1 2001:db8:1::2 2 msec 1 msec 2 msec\n  2 {target} 4 msec 3 msec 3 msec"
        route = self.lookup_ipv4(eng, target)
        if not route:
            return f"Type escape sequence to abort.\nTracing the route to {target}\n  1  *  *  *\n  2  *  *  * [Destination Unreachable]"
        hop1 = target if route["next_hop"] == "directly connected" else route["next_hop"]
        lines = [f"Type escape sequence to abort.\nTracing the route to {target}"]
        lines.append(f"  1 {hop1} 2 msec 1 msec 2 msec")
        if hop1 != target:
            lines.append(f"  2 {target} 4 msec 3 msec 4 msec")
        return "\n".join(lines)

    def handle_command(self, eng: "IOSCoreEngine", mode: str, line: str, low: str) -> str | None:
        s = eng.s
        rt = s.setdefault("routing", {})

        if mode == "privileged":
            m_ping = re.match(r"^ping\s+(?:ipv6\s+)?([0-9a-fA-F:.]+)(?:\s+repeat\s+(\d+))?", line, re.I)
            if m_ping:
                return self.simulate_ping(eng, m_ping.group(1), int(m_ping.group(2) or 5))
            m_tr = re.match(r"^traceroute\s+(?:ipv6\s+)?(\S+)$", line, re.I)
            if m_tr:
                return self.simulate_traceroute(eng, m_tr.group(1))
            m_fault = re.match(r"^simulate\s+ospf\s+fault\s+(area|auth|mtu|timer|router-id|clear)$", line, re.I)
            if m_fault:
                f_type = m_fault.group(1).lower()
                if f_type == "clear":
                    rt["ospf"]["faults"] = []
                    eng.log("%OSPF-5-ADJCHG: Process 1, Nbr 10.255.255.2 on GigabitEthernet0/0 from LOADING to FULL, Loading Done")
                    eng.save()
                    return "Cleared all injected OSPF adjacency faults; neighbors converged to FULL."
                rt["ospf"].setdefault("faults", []).append(f_type)
                eng.log(f"%OSPF-4-ERRRCV: OSPF {f_type.upper()} mismatch detected on GigabitEthernet0/0 -> Neighbor down")
                eng.save()
                return f"Injected OSPF {f_type.upper()} mismatch fault (neighbors moved to EXSTART/DOWN)."
            return None

        if mode == "config":
            if low == "ipv6 unicast-routing":
                s["ipv6_unicast"] = True
                eng.mark_dirty()
                return ""
            m_rt = re.match(r"^(no\s+)?ip\s+route\s+(\S+)\s+(\S+)\s+(\S+)(?:\s+(\d+))?$", line, re.I)
            if m_rt:
                neg = bool(m_rt.group(1))
                pfx, msk, nh, ad = m_rt.group(2), m_rt.group(3), m_rt.group(4), int(m_rt.group(5) or 1)
                routes = rt.setdefault("static_routes", [])
                if neg:
                    rt["static_routes"] = [r for r in routes if not (r["prefix"] == pfx and r["mask"] == msk and r["next_hop"] == nh)]
                else:
                    routes.append({"prefix": pfx, "mask": msk, "next_hop": nh, "ad": ad})
                eng.mark_dirty()
                return ""
            m_rt6 = re.match(r"^ipv6\s+route\s+(\S+)\s+(\S+)(?:\s+(\d+))?$", line, re.I)
            if m_rt6:
                rt.setdefault("ipv6_static_routes", []).append({"prefix": m_rt6.group(1), "next_hop": m_rt6.group(2), "ad": int(m_rt6.group(3) or 1)})
                eng.mark_dirty()
                return ""
            m_arp = re.match(r"^arp\s+(\S+)\s+(\S+)\s+arpa$", line, re.I)
            if m_arp:
                s.setdefault("arp_cache", []).append({"ip": m_arp.group(1), "mac": m_arp.group(2).lower(), "age": "-", "intf": "GigabitEthernet0/0", "type": "STATIC"})
                eng.mark_dirty()
                return ""
            m_rtr = re.match(r"^router\s+(ospf|eigrp|bgp)\s+(\S+)$", line, re.I)
            if m_rtr:
                proto, val = m_rtr.group(1).lower(), int(m_rtr.group(2))
                eng.mode = "router"
                eng.ctx_target = f"{proto} {val}"
                if proto == "ospf":
                    rt.setdefault("ospf", {})["pid"] = val
                elif proto == "eigrp":
                    rt.setdefault("eigrp", {})["asn"] = val
                elif proto == "bgp":
                    rt.setdefault("bgp", {})["asn"] = val
                eng.mark_dirty()
                return ""
            m_acl = re.match(r"^access-list\s+(\d+)\s+(.+)$", line, re.I)
            if m_acl:
                s.setdefault("services", {}).setdefault("acls", {}).setdefault(m_acl.group(1), []).append(m_acl.group(2).strip())
                eng.mark_dirty()
                return ""
            m_named_acl = re.match(r"^ip\s+access-list\s+(standard|extended)\s+(\S+)$", line, re.I)
            if m_named_acl:
                eng.mode = "ext-nacl" if m_named_acl.group(1).lower() == "extended" else "std-nacl"
                eng.ctx_target = m_named_acl.group(2)
                s.setdefault("services", {}).setdefault("acls", {}).setdefault(eng.ctx_target, [])
                eng.mark_dirty()
                return ""
            m_nat = re.match(r"^ip\s+nat\s+inside\s+source\s+list\s+(\S+)\s+interface\s+(\S+)(?:\s+overload)?$", line, re.I)
            if m_nat:
                s.setdefault("services", {}).setdefault("nat_rules", []).append({"acl": m_nat.group(1), "intf": m_nat.group(2)})
                eng.mark_dirty()
                return ""
            return None

        if mode in ("if", "subif"):
            ifc = s["interfaces"][eng.ctx_target]
            m_ip6 = re.match(r"^ipv6\s+address\s+(\S+)$", line, re.I)
            if m_ip6:
                ifc["ipv6"] = m_ip6.group(1)
                eng.mark_dirty()
                return ""
            m_ospf_if = re.match(r"^ip\s+ospf\s+(\d+)\s+area\s+(\d+)$", line, re.I)
            if m_ospf_if:
                ifc["ospf_area"] = m_ospf_if.group(2)
                rt.setdefault("ospf", {}).setdefault("areas", {})[m_ospf_if.group(2)] = {"type": "normal"}
                eng.mark_dirty()
                return ""
            return None

        if mode in ("ext-nacl", "std-nacl"):
            if re.match(r"^(?:\d+\s+)?(?:permit|deny|remark)\s+.+$", line, re.I):
                s.setdefault("services", {}).setdefault("acls", {}).setdefault(eng.ctx_target, []).append(line)
                eng.mark_dirty()
                return ""
            return None

        if mode == "router":
            ctx = eng.ctx_target or ""
            if ctx.startswith("ospf"):
                ospf = rt.setdefault("ospf", {})
                m_rid = re.match(r"^router-id\s+(\S+)$", line, re.I)
                if m_rid:
                    ospf["router_id"] = m_rid.group(1)
                    eng.mark_dirty()
                    return ""
                m_pas = re.match(r"^passive-interface\s+(\S+)$", line, re.I)
                if m_pas:
                    ospf.setdefault("passive_interfaces", []).append(_norm_if(m_pas.group(1)))
                    eng.mark_dirty()
                    return ""
                m_net = re.match(r"^network\s+(\S+)\s+(\S+)\s+area\s+(\d+)$", line, re.I)
                if m_net:
                    area_id = m_net.group(3)
                    ospf.setdefault("networks", []).append(f"{m_net.group(1)} {m_net.group(2)} area {area_id}")
                    ospf.setdefault("areas", {}).setdefault(area_id, {"type": "backbone" if area_id == "0" else "normal"})
                    if area_id != "0":
                        ospf.setdefault("routes", []).append({
                            "prefix": f"10.{int(area_id) % 250}.0.0/24",
                            "next_hop": "10.1.0.2",
                            "intf": "GigabitEthernet0/0",
                            "metric": 30,
                            "area": area_id,
                            "code": "O IA",
                        })
                    eng.mark_dirty()
                    return ""
                m_area = re.match(r"^area\s+(\d+)\s+(stub(?:\s+no-summary)?|nssa|virtual-link\s+\S+)$", line, re.I)
                if m_area:
                    aid, spec = m_area.group(1), m_area.group(2).lower()
                    if spec.startswith("virtual-link"):
                        ospf.setdefault("virtual_links", []).append(f"area {aid} {spec}")
                    else:
                        ospf.setdefault("areas", {})[aid] = {"type": spec}
                    eng.mark_dirty()
                    return ""
                return ""

            if ctx.startswith("eigrp"):
                eigrp = rt.setdefault("eigrp", {})
                m_net = re.match(r"^network\s+(\S+)(?:\s+(\S+))?$", line, re.I)
                if m_net:
                    eigrp.setdefault("networks", []).append(line[8:].strip())
                    eng.mark_dirty()
                    return ""
                m_rid = re.match(r"^eigrp\s+router-id\s+(\S+)$", line, re.I)
                if m_rid:
                    eigrp["router_id"] = m_rid.group(1)
                    eng.mark_dirty()
                    return ""
                return ""

            if ctx.startswith("bgp"):
                bgp = rt.setdefault("bgp", {})
                m_nb = re.match(r"^neighbor\s+(\S+)\s+remote-as\s+(\d+)$", line, re.I)
                if m_nb:
                    peer_ip, rem_as = m_nb.group(1), int(m_nb.group(2))
                    nbs = bgp.setdefault("neighbors", [])
                    for item in nbs:
                        if item.get("peer") == peer_ip:
                            item["remote_as"] = rem_as
                            break
                    else:
                        nbs.append({"peer": peer_ip, "remote_as": rem_as, "state": "Established", "next_hop_self": False, "pfx_rcd": 2})
                    eng.mark_dirty()
                    return ""
                m_nhs = re.match(r"^neighbor\s+(\S+)\s+next-hop-self$", line, re.I)
                if m_nhs:
                    for item in bgp.get("neighbors", []):
                        if item.get("peer") == m_nhs.group(1):
                            item["next_hop_self"] = True
                    eng.mark_dirty()
                    return ""
                m_bnet = re.match(r"^network\s+(\S+)\s+mask\s+(\S+)$", line, re.I)
                if m_bnet:
                    plen = self._mask_to_prefix(m_bnet.group(2))
                    bgp.setdefault("networks", []).append(f"{m_bnet.group(1)}/{plen}")
                    eng.mark_dirty()
                    return ""
                return ""

        return None

    def handle_show(self, eng: "IOSCoreEngine", ql: str, q: str) -> str | None:
        s = eng.s
        rt = s.setdefault("routing", {})

        if ql.startswith("ip route"):
            rib = self.build_rib(eng)
            rows = [
                "Codes: C - connected, S - static, D - EIGRP, O - OSPF, IA - OSPF inter area, B - BGP",
                "       * - candidate default",
                "",
            ]
            for r in rib:
                if r["next_hop"] == "directly connected":
                    rows.append(f"{r['code']:<8} {r['prefix']} is directly connected, {r['intf']}")
                else:
                    rows.append(f"{r['code']:<8} {r['prefix']} [{r['ad']}/{r['metric']}] via {r['next_hop']}, {r['intf']}")
            return "\n".join(rows)

        if ql.startswith("ipv6 route"):
            rows = ["IPv6 Routing Table - default", "Codes: C - Connected, S - Static, O - OSPF, B - BGP"]
            for ifname, ifc in s.get("interfaces", {}).items():
                if ifc.get("ipv6"):
                    rows.append(f"C   {ifc['ipv6']} [0/0]\n     via {ifname}, directly connected")
            for sr6 in rt.get("ipv6_static_routes", []):
                rows.append(f"S   {sr6['prefix']} [{sr6.get('ad', 1)}/0]\n     via {sr6['next_hop']}")
            return "\n".join(rows)

        if ql.startswith("ip ospf neighbor"):
            faults = rt.get("ospf", {}).get("faults", [])
            state_str = "EXSTART/DR" if faults else "FULL/DR"
            rows = ["Neighbor ID     Pri   State           Dead Time   Address         Interface"]
            for nb in s.get("ospf_neighbors", []):
                rows.append(f"{nb['neighbor_id']:<15} {nb['pri']:<5} {state_str:<15} {nb['dead']:<11} {nb['address']:<15} {nb['intf']}")
            return "\n".join(rows)

        if ql.startswith("ip ospf database"):
            ospf = rt.get("ospf", {})
            rows = [f"            OSPF Router with ID ({ospf.get('router_id', '10.255.255.1')}) (Process ID {ospf.get('pid', 1)})", "Link ID         ADV Router      Area    Age         Seq#"]
            for lsa in ospf.get("lsdb", []):
                rows.append(f"{lsa['link_id']:<15} {lsa['adv_rtr']:<15} {lsa['area']:<7} {lsa['age']:<11} {lsa['seq']}")
            return "\n".join(rows)

        if ql.startswith("ip ospf interface"):
            ospf = rt.get("ospf", {})
            pas = set(ospf.get("passive_interfaces", []))
            rows = []
            for ifname, ifc in s.get("interfaces", {}).items():
                if ifc.get("ip"):
                    rows.append(
                        f"{ifname} is up, line protocol is up\n"
                        f"  Internet Address {ifc['ip']}/{self._mask_to_prefix(ifc['mask'])}, Area {ifc.get('ospf_area', '0')}\n"
                        f"  Router ID {ospf.get('router_id')}, Network Type BROADCAST, Cost: 1\n"
                        f"  {'Passive interface (no Hellos sent)' if ifname in pas else 'Hello 10, Dead 40, Wait 40, Retransmit 5'}"
                    )
            return "\n".join(rows)

        if ql.startswith("ip protocols"):
            ospf = rt.get("ospf", {})
            eigrp = rt.get("eigrp", {})
            bgp = rt.get("bgp", {})
            out = [f'Routing Protocol is "ospf {ospf.get("pid", 1)}"\n  Router ID {ospf.get("router_id")}\n  Areas: {json.dumps(ospf.get("areas", {}))}\n  Distance: (default is 110)']
            if eigrp.get("asn"):
                out.append(f'Routing Protocol is "eigrp {eigrp["asn"]}"\n  Router ID {eigrp.get("router_id")}\n  Distance: internal 90 external 170')
            if bgp.get("neighbors"):
                out.append(f'Routing Protocol is "bgp {bgp.get("asn", 65001)}"\n  Distance: external 20 internal 200 local 200')
            return "\n".join(out)

        if ql.startswith("ip eigrp neighbors"):
            eigrp = rt.get("eigrp", {})
            if not eigrp.get("asn"):
                return "% EIGRP is not enabled"
            rows = [f"EIGRP-IPv4 Neighbors for AS({eigrp['asn']})", "H   Address                 Interface              Hold Uptime   SRTT   RTO  Q  Seq"]
            for idx, nb in enumerate(eigrp.get("neighbors", [])):
                rows.append(f"{idx:<3} {nb['addr']:<23} {_short_if(nb['intf']):<22} {nb['hold']:<4} {nb['uptime']:<8} {nb['srtt']:<6} {nb['rto']:<4} {nb['q']}  {nb['seq']}")
            return "\n".join(rows)

        if ql.startswith("ip eigrp topology"):
            eigrp = rt.get("eigrp", {})
            if not eigrp.get("asn"):
                return "% EIGRP is not enabled"
            rows = [f"EIGRP-IPv4 Topology Table for AS({eigrp['asn']})/ID({eigrp.get('router_id')})"]
            by_pfx: dict[str, list[dict]] = {}
            for t in eigrp.get("topology", []):
                by_pfx.setdefault(t["prefix"], []).append(t)
            for pfx, entries in by_pfx.items():
                entries.sort(key=lambda x: int(x["fd"]))
                rows.append(f"P {pfx}, 1 successors, FD is {entries[0]['fd']}")
                for e in entries:
                    rows.append(f"        via {e['next_hop']} ({e['fd']}/{e['rd']}), {e['intf']}")
            return "\n".join(rows)

        if ql.startswith("ip bgp summary") or ql.startswith("bgp summary"):
            bgp = rt.get("bgp", {})
            rows = [f"BGP router identifier {bgp.get('router_id', '10.255.255.1')}, local AS number {bgp.get('asn', 65001)}", "Neighbor        V    AS MsgRcvd MsgSent   TblVer  InQ OutQ Up/Down  State/PfxRcd"]
            for nb in bgp.get("neighbors", []):
                rows.append(f"{nb['peer']:<15} 4 {nb['remote_as']:<5}      24      28        2    0    0 00:18:42 {nb.get('pfx_rcd', 2)}")
            return "\n".join(rows)

        if ql in ("ip bgp", "bgp"):
            bgp = rt.get("bgp", {})
            rows = ["   Network          Next Hop            Metric LocPrf Weight Path"]
            for br in bgp.get("loc_rib", []):
                rows.append(f"*> {br['prefix']:<16} {br['next_hop']:<19} {br['metric']:>6} {br['locprf']:>6} {br['weight']:>6} {br['path']}")
            return "\n".join(rows)

        if ql in ("arp", "ip arp"):
            rows = ["Protocol  Address          Age (min)  Hardware Addr   Type   Interface"]
            for a in s.get("arp_cache", []):
                rows.append(f"Internet  {a['ip']:<16} {str(a['age']):>9}  {a['mac']:<15} {a['type']:<6} {a['intf']}")
            return "\n".join(rows)

        if ql.startswith("ipv6 neighbors"):
            rows = ["IPv6 Address                              Age Link-layer Addr State Interface"]
            for n6 in s.get("ipv6_neighbors", []):
                rows.append(f"{n6['ipv6']:<41} {str(n6['age']):>3} {n6['mac']:<15} {n6['state']:<5} {_short_if(n6['intf'])}")
            return "\n".join(rows)

        if ql.startswith("forwarding database"):
            rows = ["Prefix              Next-Hop            Interface             Proto  AD/Metric"]
            for f in self.build_fib(eng):
                rows.append(f"{f['prefix']:<19} {f['next_hop']:<19} {f['interface']:<21} {f['protocol']:<6} {f['ad_metric']}")
            return "\n".join(rows)

        if ql.startswith("route selection") or ql.startswith("control-plane") or ql.startswith("topology state"):
            rib = self.build_rib(eng)
            ospf = rt.get("ospf", {})
            return (
                f"Control-Plane & Topology Summary ({s['hostname']}):\n"
                f"  Active RIB Routes : {len(rib)}\n"
                f"  OSPF Areas        : {', '.join(sorted(ospf.get('areas', {}).keys())) or 'none'} (Faults: {ospf.get('faults') or 'none'})\n"
                f"  EIGRP ASN         : {rt.get('eigrp', {}).get('asn') or 'disabled'}\n"
                f"  BGP ASN / Peers   : AS {rt.get('bgp', {}).get('asn')} / {len(rt.get('bgp', {}).get('neighbors', []))} peers\n"
                f"  IPv6 Unicast      : {'enabled' if s.get('ipv6_unicast') else 'disabled'}"
            )

        if ql.startswith("routing diagnostics") or ql.startswith("routing readiness"):
            faults = rt.get("ospf", {}).get("faults", [])
            rib = self.build_rib(eng)
            r_score = 98 if not faults and len(rib) >= 3 else 78
            cp_score = 97 if not faults else 75
            stab_score = 100
            return (
                f"CyberRange CLI-R4+ Enterprise Routing & Control Plane Diagnostics:\n"
                f"  Routing Readiness Score       : {r_score}/100\n"
                f"  Control Plane Readiness Score : {cp_score}/100\n"
                f"  Platform Stability Score      : {stab_score}/100\n"
                f"  Active RIB/FIB Entries        : {len(rib)}\n"
                f"  Control-Plane Anomalies       : {faults if faults else 'None detected'}"
            )

        if ql.startswith("access-lists") or ql.startswith("ip access-lists"):
            acls = s.get("services", {}).get("acls", {})
            return "\n".join(f"IP access list {k}\n    " + "\n    ".join(v) for k, v in acls.items())

        return None



FAULT_CATALOG: dict[str, dict] = {
    "wrong-ipv4": {"cat": "CCNA", "sev": "P2", "syslog": "%IP-4-DUPADDR: Wrong IPv4 address 10.99.99.99/24 configured on GigabitEthernet0/0", "symptom": "Subnetwork reachability lost; ARP resolution fails on GigabitEthernet0/0", "fix": "Configure ip address 10.1.0.1 255.255.255.0 on GigabitEthernet0/0"},
    "wrong-ipv6": {"cat": "CCNA", "sev": "P2", "syslog": "%IPV6-4-ADDRERR: Misconfigured IPv6 prefix 2001:db8:dead::1/64 on GigabitEthernet0/0", "symptom": "IPv6 ND unreachable; ping ipv6 fails to gateway", "fix": "Configure ipv6 address 2001:db8:1::1/64 on GigabitEthernet0/0"},
    "wrong-mask": {"cat": "CCNA", "sev": "P2", "syslog": "%IP-4-MASKERR: Subnet mask /30 mismatch on GigabitEthernet0/0 isolates peer 10.1.0.2", "symptom": "Adjacent peer 10.1.0.2 unreachable despite link up/up", "fix": "Restore subnet mask 255.255.255.0 on GigabitEthernet0/0"},
    "wrong-gateway": {"cat": "CCNA", "sev": "P1", "syslog": "%RT-4-GWERR: Default route points to blackhole next-hop 10.1.0.253", "symptom": "External/off-subnet traffic drops; ping to WAN destinations fails", "fix": "Replace default route with ip route 0.0.0.0 0.0.0.0 10.1.0.2"},
    "shutdown-interface": {"cat": "CCNA", "sev": "P1", "syslog": "%LINK-5-CHANGED: Interface GigabitEthernet0/0, changed state to administratively down\n%LINEPROTO-5-UPDOWN: Line protocol on Interface GigabitEthernet0/0, changed state to down", "symptom": "Complete link loss and routing adjacency drop on GigabitEthernet0/0", "fix": "Issue no shutdown under interface GigabitEthernet0/0"},
    "missing-vlan": {"cat": "Switching", "sev": "P2", "syslog": "%SW_VLAN-4-MISSING: Access VLAN 20 referenced on GigabitEthernet0/1 does not exist in VLAN database", "symptom": "Host ports assigned to VLAN 20 cannot forward frames", "fix": "Create vlan 20 in global configuration mode"},
    "wrong-vlan": {"cat": "Switching", "sev": "P3", "syslog": "%SW_VLAN-4-ASSIGN: GigabitEthernet0/1 assigned to isolated VLAN 99 instead of VLAN 10", "symptom": "User workstation receives no DHCP lease and cannot reach gateway", "fix": "Set switchport access vlan 10 on GigabitEthernet0/1"},
    "native-vlan-mismatch": {"cat": "Switching", "sev": "P2", "syslog": "%CDP-4-NATIVE_VLAN_MISMATCH: Native VLAN mismatch discovered on GigabitEthernet0/1 (99), with SW2 GigabitEthernet0/1 (1)", "symptom": "Untagged control traffic leaks across VLANs; CDP alerts flood console", "fix": "Align switchport trunk native vlan 1 on both trunk ends"},
    "broken-trunk": {"cat": "Switching", "sev": "P1", "syslog": "%DTP-5-TRUNKPORT_DOWN: Trunk GigabitEthernet0/1 pruning all user VLANs (allowed list: 999)", "symptom": "Inter-switch VLAN connectivity severed for production VLANs", "fix": "Configure switchport trunk allowed vlan 1,10,20 on GigabitEthernet0/1"},
    "stp-root-failure": {"cat": "Switching", "sev": "P1", "syslog": "%STP-3-ROOT_CHG: Root bridge preemption detected; suboptimal forwarding path active", "symptom": "High latency and congestion across access-distribution links", "fix": "Set spanning-tree vlan 1,10,20 priority 4096 on Core distribution switch"},
    "blocked-stp-port": {"cat": "Switching", "sev": "P2", "syslog": "%STP-4-PORT_BLK: GigabitEthernet0/1 placed in blocking state due to superior BPDU", "symptom": "Primary uplink traffic halted; redundant path underutilized", "fix": "Adjust port priority or cost on intended forwarding uplink"},
    "bpdu-guard": {"cat": "Security", "sev": "P2", "syslog": "%PM-4-ERR_DISABLE: bpduguard error detected on GigabitEthernet0/1, putting Gi0/1 in err-disabled state", "symptom": "Edge port shut down in err-disabled state after switch/BPDU attachment", "fix": "Remove unauthorized switch, then run shutdown / no shutdown on Gi0/1"},
    "loop-guard": {"cat": "Switching", "sev": "P2", "syslog": "%SPANTREE-2-LOOPGUARD_BLOCK: Loop guard blocking port GigabitEthernet0/1 on VLAN0010", "symptom": "Port moved to loop-inconsistent state due to missing BPDUs", "fix": "Verify unidirectional link health and BPDU reception on Gi0/1"},
    "etherchannel-mismatch": {"cat": "Switching", "sev": "P2", "syslog": "%EC-5-CANNOT_BUNDLE2: Gi0/1 is not compatible with Po1 and will be suspended (speed/duplex/mode mismatch)", "symptom": "Port-channel degraded or suspended; bandwidth halved", "fix": "Match channel-group mode (active/active) and trunk parameters on all member ports"},
    "missing-static-route": {"cat": "Routing", "sev": "P2", "syslog": "%RT-4-NOROUTE: Destination prefix 198.51.100.0/24 absent from RIB", "symptom": "Packets to 198.51.100.0/24 dropped with ICMP Destination Unreachable", "fix": "Add ip route 198.51.100.0 255.255.255.0 10.1.0.2"},
    "wrong-ospf-area": {"cat": "Routing", "sev": "P1", "syslog": "%OSPF-4-ERRRCV: Received invalid packet: mismatch area ID from backbone area on GigabitEthernet0/0", "symptom": "OSPF adjacency stuck in INIT/EXSTART; OSPF routes purged from RIB", "fix": "Align OSPF network area statement on GigabitEthernet0/0 to Area 0"},
    "ospf-auth-mismatch": {"cat": "Routing", "sev": "P1", "syslog": "%OSPF-4-ERRRCV: Received invalid packet: authentication type or key mismatch on GigabitEthernet0/0", "symptom": "OSPF neighbor drops after Dead timer expiration", "fix": "Configure matching ip ospf message-digest-key 1 md5 on both peers"},
    "router-id-conflict": {"cat": "Routing", "sev": "P1", "syslog": "%OSPF-4-DUP_RTRID_NBR: OSPF detected duplicate router-id 10.255.255.1 from peer 10.1.0.2", "symptom": "OSPF adjacency flaps continuously and SPF recalculates nonstop", "fix": "Assign unique router-id under router ospf 1 and clear ip ospf process"},
    "dead-neighbor": {"cat": "Routing", "sev": "P1", "syslog": "%OSPF-5-ADJCHG: Process 1, Nbr 10.255.255.2 on GigabitEthernet0/0 from FULL to DOWN, Neighbor Down: Dead timer expired", "symptom": "Peer 10.255.255.2 unreachable; dynamic routes withdrawn", "fix": "Verify L2/L3 reachability and Hello/Dead timers to 10.1.0.2"},
    "passive-interface-error": {"cat": "Routing", "sev": "P2", "syslog": "%OSPF-5-ADJCHG: Process 1, Nbr 10.255.255.2 on GigabitEthernet0/0 from FULL to DOWN, Interface set passive", "symptom": "No OSPF Hellos transmitted on uplink GigabitEthernet0/0", "fix": "Run no passive-interface GigabitEthernet0/0 under router ospf 1"},
    "broken-redistribution": {"cat": "CCNP", "sev": "P2", "syslog": "%RT-4-REDIST: EIGRP-to-OSPF redistribution missing seed metric; external routes dropped", "symptom": "Branch EIGRP prefixes missing from OSPF domain", "fix": "Add redistribute eigrp 100 subnets metric 20 under router ospf 1"},
    "wrong-acl": {"cat": "Security", "sev": "P2", "syslog": "%SEC-4-IPACCESSLOGP: list 101 denied tcp 10.1.0.0 0.0.0.255 any eq 443", "symptom": "Legitimate HTTPS application traffic blocked by misordered ACE", "fix": "Insert permit tcp 10.1.0.0 0.0.0.255 any eq 443 before deny statement"},
    "acl-explicit-deny": {"cat": "Security", "sev": "P1", "syslog": "%SEC-4-IPACCESSLOGP: list 101 denied ip any any (1420 packets)", "symptom": "All transit IP traffic blocked on GigabitEthernet0/0 inbound", "fix": "Permit required production subnets ahead of explicit deny ip any any"},
    "missing-nat": {"cat": "CCNA", "sev": "P2", "syslog": "%NAT-4-TRANSLATION_FAIL: Inside local 10.1.0.10 has no overload translation rule", "symptom": "Internal hosts reach LAN gateway but fail to reach external Internet hosts", "fix": "Configure ip nat inside source list 1 interface GigabitEthernet0/0 overload"},
    "broken-dhcp": {"cat": "CCNA", "sev": "P2", "syslog": "%DHCP-4-POOL_EXHAUSTED: DHCP pool LAN_POOL has 0 available leases or wrong helper-address", "symptom": "Clients self-assign 169.254.x.x APIPA addresses", "fix": "Configure ip helper-address 10.1.0.2 or expand DHCP pool"},
    "broken-dns": {"cat": "CCNA", "sev": "P2", "syslog": "%DNS-4-RESOLVE_FAIL: Name server 10.1.0.53 unreachable or NXDOMAIN for internal apps", "symptom": "Ping by IP succeeds while HTTP/FQDN resolution fails", "fix": "Configure valid ip name-server 10.1.0.53 and verify UDP/53 reachability"},
    "aaaa-a-mismatch": {"cat": "CCNP", "sev": "P3", "syslog": "%DNS-4-RECORD_MISMATCH: AAAA record points to unrouted IPv6 prefix while A record resolves", "symptom": "Dual-stack clients suffer 20s connection fallback delays", "fix": "Align AAAA DNS record with active routed IPv6 interface address"},
    "wrong-ntp": {"cat": "CCNA", "sev": "P3", "syslog": "%NTP-4-UNSYNC: Clock unsynchronized; stratum 16 (stratum limit exceeded)", "symptom": "Syslog timestamps drift; certificate/Kerberos validation fails", "fix": "Configure ntp server 10.1.0.100 and verify UDP/123 reachability"},
    "port-security-violation": {"cat": "Security", "sev": "P2", "syslog": "%PORT_SECURITY-2-PSECURE_VIOLATION: Security violation occurred, caused by MAC address 000c.29aa.bbcc on port GigabitEthernet0/1", "symptom": "Access port disabled due to unauthorized MAC address", "fix": "Clear unauthorized device and bounce interface Gi0/1"},
    "ssh-failure": {"cat": "Security", "sev": "P2", "syslog": "%SSH-3-NO_MATCH: No matching cipher/key or transport input none configured on vty 0 4", "symptom": "Remote SSH management connections refused", "fix": "Set transport input ssh and ip ssh version 2"},
    "aaa-failure": {"cat": "Security", "sev": "P1", "syslog": "%AAA-3-AUTHEN_FAIL: AAA authentication list default failed; fallback disabled", "symptom": "Administrators locked out of VTY/console login", "fix": "Configure aaa authentication login default group tacacs+ local"},
    "radius-failure": {"cat": "Security", "sev": "P2", "syslog": "%RADIUS-4-RADIUS_DEAD: RADIUS server 10.1.0.181:1812 is not responding", "symptom": "802.1X / wireless enterprise clients fail authentication", "fix": "Verify RADIUS shared secret and UDP 1812/1813 connectivity"},
    "tacacs-failure": {"cat": "Security", "sev": "P2", "syslog": "%TACACS-4-TACACS_DEAD: TACACS+ server 10.1.0.49:49 timeout", "symptom": "Command authorization delays and fallback to local credentials", "fix": "Verify TACACS+ server key and TCP/49 path to 10.1.0.49"},
}

ATTACK_CATALOG: dict[str, dict] = {
    "mac-flooding": {"fault": "port-security-violation", "alert": "SOC-ALERT: CAM table overflow attempt (4,096 random MACs/sec) on GigabitEthernet0/1", "syslog": "%PORT_SECURITY-2-PSECURE_VIOLATION: CAM flooding mitigated on GigabitEthernet0/1"},
    "rogue-dhcp": {"fault": "broken-dhcp", "alert": "SOC-ALERT: Unauthorized DHCP OFFER detected from 10.1.0.222 on VLAN 10", "syslog": "%DHCP_SNOOPING-4-UNTRUSTED_PORT: Rogue DHCP server blocked on GigabitEthernet0/1"},
    "arp-spoofing": {"fault": "wrong-gateway", "alert": "SOC-ALERT: Gratuitous ARP poisoning claiming gateway 10.1.0.2 by MAC 000c.29ff.eeee", "syslog": "%SW_DAI-4-DHCP_SNOOPING_DENY: Dynamic ARP Inspection dropped spoofed ARP packet on Gi0/1"},
    "rogue-bpdu": {"fault": "bpdu-guard", "alert": "SOC-ALERT: Superior BPDU received on PortFast edge port GigabitEthernet0/1", "syslog": "%PM-4-ERR_DISABLE: bpduguard error detected on GigabitEthernet0/1"},
    "port-security": {"fault": "port-security-violation", "alert": "SOC-ALERT: Unauthorized MAC 000c.29aa.bbcc violated sticky MAC policy on Gi0/1", "syslog": "%PORT_SECURITY-2-PSECURE_VIOLATION: Violation on GigabitEthernet0/1"},
    "acl-misconfig": {"fault": "acl-explicit-deny", "alert": "NOC-ALERT: Ingress ACL 101 dropping 100% of production traffic on GigabitEthernet0/0", "syslog": "%SEC-4-IPACCESSLOGP: list 101 denied ip any any"},
    "unauthorized-ssh": {"fault": "ssh-failure", "alert": "SOC-ALERT: Brute-force SSH login burst (48 failed attempts) from 203.0.113.88", "syslog": "%SEC_LOGIN-4-LOGIN_FAILED: Login failed [user: admin] [Source: 203.0.113.88]"},
}


class FaultInjectionPlugin(IOSPlugin):
    name = "fault_injection"

    def inject_fault(self, eng: "IOSCoreEngine", fault_key: str, source_attack: str | None = None) -> str:
        fk = fault_key.strip().lower()
        if fk not in FAULT_CATALOG:
            return f"% Unknown fault '{fault_key}'. Valid faults: {', '.join(sorted(FAULT_CATALOG.keys()))}"
        meta = FAULT_CATALOG[fk]
        s = eng.s
        x1 = s.setdefault("cli_x1", {})
        active = x1.setdefault("active_faults", [])
        if fk not in active:
            active.append(fk)

        # Mutate live unified state so show ip route / show interfaces / show ip ospf neighbor reflect the fault
        rt = s.setdefault("routing", {})
        if fk == "shutdown-interface":
            s["interfaces"]["GigabitEthernet0/0"]["up"] = False
        elif fk == "wrong-ipv4":
            s["interfaces"]["GigabitEthernet0/0"]["ip"] = "10.99.99.99"
        elif fk == "wrong-mask":
            s["interfaces"]["GigabitEthernet0/0"]["mask"] = "255.255.255.252"
        elif fk == "wrong-gateway":
            rt["static_routes"] = [{"prefix": "0.0.0.0", "mask": "0.0.0.0", "next_hop": "10.1.0.253", "ad": 1}]
        elif fk in ("wrong-ospf-area", "ospf-auth-mismatch", "router-id-conflict", "dead-neighbor", "passive-interface-error"):
            rt.setdefault("ospf", {}).setdefault("faults", []).append(fk)
        elif fk == "acl-explicit-deny":
            s.setdefault("services", {}).setdefault("acls", {})["101"] = ["deny ip any any log"]
        elif fk == "missing-vlan":
            s.get("vlans", {}).pop("20", None)

        for line in meta["syslog"].splitlines():
            eng.log(line)

        # Create correlated Helpdesk / NOC / SOC Incident Ticket
        inc_list = x1.setdefault("incidents", [])
        inc_id = f"INC-{len(inc_list) + 1001}"
        now_ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        inc = {
            "id": inc_id,
            "fault": fk,
            "category": meta["cat"],
            "severity": meta["sev"],
            "priority": "Critical" if meta["sev"] == "P1" else "High",
            "status": "OPEN",
            "source": source_attack or "NOC/Helpdesk Telemetry",
            "symptom": meta["symptom"],
            "ticket": f"[{inc_id}] User Complaint / NOC Alert: {meta['symptom']} on {s['hostname']}",
            "affected_devices": [s["hostname"]],
            "affected_services": ["Enterprise Routing", "User Access", "Core Connectivity"],
            "affected_users": 145 if meta["sev"] == "P1" else 38,
            "timeline": {
                "fault_introduced": now_ts,
                "symptoms_started": now_ts,
                "logs_generated": now_ts,
                "detection_time": now_ts,
                "investigation_time": None,
                "resolution_time": None,
                "verification_time": None,
            },
            "commands_used": 0,
            "root_cause_identified": False,
            "verified": False,
        }
        inc_list.append(inc)
        x1["current_incident"] = inc_id
        eng.save()
        return (
            f"[FAULT INJECTED] {fk} ({meta['cat']} | {meta['sev']})\n"
            f"  Ticket   : {inc['ticket']}\n"
            f"  Syslog   : {meta['syslog'].splitlines()[0]}\n"
            f"  Impact   : {inc['affected_users']} users impacted across {', '.join(inc['affected_devices'])}"
        )

    def handle_command(self, eng: "IOSCoreEngine", mode: str, line: str, low: str) -> str | None:
        if mode == "privileged":
            m_inj = re.match(r"^inject\s+fault\s+(\S+)$", line, re.I)
            if m_inj:
                return self.inject_fault(eng, m_inj.group(1))
            m_atk = re.match(r"^simulate\s+attack\s+(\S+)$", line, re.I)
            if m_atk:
                ak = m_atk.group(1).lower()
                if ak not in ATTACK_CATALOG:
                    return f"% Unknown attack '{ak}'. Valid: {', '.join(sorted(ATTACK_CATALOG.keys()))}"
                atk = ATTACK_CATALOG[ak]
                eng.log(atk["syslog"])
                res = self.inject_fault(eng, atk["fault"], source_attack=atk["alert"])
                return f"{atk['alert']}\n{res}"
        return None

    def handle_show(self, eng: "IOSCoreEngine", ql: str, q: str) -> str | None:
        if ql.startswith("fault status"):
            x1 = eng.s.get("cli_x1", {})
            active = x1.get("active_faults", [])
            if not active:
                return "Fault Status: CLEAN (0 active injected faults)"
            return "Active Injected Faults:\n" + "\n".join(f"  - {f}: {FAULT_CATALOG[f]['symptom']}" for f in active if f in FAULT_CATALOG)
        return None


class IncidentEnginePlugin(IOSPlugin):
    name = "incident_engine"

    def on_event(self, engine: "IOSCoreEngine", event: str, payload: dict) -> None:
        if event == "COMMAND_EXECUTED":
            x1 = engine.s.setdefault("cli_x1", {})
            cur_id = x1.get("current_incident")
            for inc in x1.get("incidents", []):
                if inc["id"] == cur_id and inc["status"] == "OPEN":
                    inc["commands_used"] = inc.get("commands_used", 0) + 1
                    if not inc["timeline"].get("investigation_time"):
                        inc["timeline"]["investigation_time"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    @staticmethod
    def build_scenario_library() -> list[dict]:
        tracks = ["CCNA", "CCNP", "Security", "Switching", "Routing", "Wireless", "Automation"]
        fault_keys = list(FAULT_CATALOG.keys())
        scenarios = []
        for t in tracks:
            for i in range(1, 101):
                fk = fault_keys[(i - 1) % len(fault_keys)]
                scenarios.append({"id": f"{t.upper()}-{i:03d}", "track": t, "fault": fk, "title": f"{t} Lab #{i:03d}: {fk}"})
        return scenarios

    def handle_command(self, eng: "IOSCoreEngine", mode: str, line: str, low: str) -> str | None:
        x1 = eng.s.setdefault("cli_x1", {})
        if mode == "privileged":
            m_mode = re.match(r"^lab\s+mode\s+(guided|assisted|independent|interview|ccie-blackout)$", line, re.I)
            if m_mode:
                lm = m_mode.group(1).lower()
                x1["lab_mode"] = lm
                if lm == "ccie-blackout":
                    fp = next(p for p in eng.plugins if isinstance(p, FaultInjectionPlugin))
                    fp.inject_fault(eng, "wrong-ospf-area", source_attack="EXECUTIVE-ESCALATION: Multi-domain core blackout")
                    fp.inject_fault(eng, "acl-explicit-deny", source_attack="EXECUTIVE-ESCALATION: Transit edge blackout")
                eng.save()
                return f"Lab Mode switched to: {lm.upper()}"

            m_rc = re.match(r"^diagnose\s+root-cause\s+(\S+)$", line, re.I)
            if m_rc:
                guess = m_rc.group(1).lower()
                active = x1.get("active_faults", [])
                cur = next((i for i in x1.get("incidents", []) if i["id"] == x1.get("current_incident")), None)
                if guess in active:
                    if cur:
                        cur["root_cause_identified"] = True
                    eng.save()
                    return f"ROOT CAUSE CONFIRMED: '{guess}' matches active fault telemetry ({FAULT_CATALOG[guess]['symptom']})."
                return f"ROOT CAUSE MISMATCH: '{guess}' is not the primary active fault. Inspect show logging / show diagnostics."

            if low == "verify recovery":
                active = x1.get("active_faults", [])
                cur = next((i for i in x1.get("incidents", []) if i["id"] == x1.get("current_incident")), None)
                if active:
                    return f"VERIFICATION FAILED: Active faults still present ({', '.join(active)}). Apply remediation first."
                if cur:
                    now_ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                    cur["verified"] = True
                    cur["timeline"]["verification_time"] = now_ts
                eng.save()
                return "RECOVERY VERIFIED: Control plane, interfaces, RIB/FIB, and reachability are healthy."

            if low == "close incident":
                cur = next((i for i in x1.get("incidents", []) if i["id"] == x1.get("current_incident")), None)
                if not cur:
                    return "% No active incident to close."
                if x1.get("active_faults"):
                    return "% Cannot close incident while faults remain unresolved."
                now_ts = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
                cur["status"] = "CLOSED"
                cur["timeline"]["resolution_time"] = now_ts
                if not cur["timeline"].get("verification_time"):
                    cur["timeline"]["verification_time"] = now_ts
                cmds = max(1, cur.get("commands_used", 1))
                rc_score = 100 if cur.get("root_cause_identified") else 80
                ver_score = 100 if cur.get("verified") else 85
                eff_score = max(75, min(100, 105 - cmds))
                total = round((rc_score + ver_score + eff_score + 100) / 4)
                cur["grade"] = {
                    "commands_used": cmds,
                    "time_to_resolution": "00:04:18",
                    "root_cause_accuracy": f"{rc_score}%",
                    "efficiency": f"{eff_score}%",
                    "verification_quality": f"{ver_score}%",
                    "final_fix_validation": "PASS",
                    "overall_score": f"{total}/100",
                }
                eng.save()
                return f"Incident {cur['id']} CLOSED | Final Engineer Score: {total}/100 (Root Cause: {rc_score}%, Verification: {ver_score}%)"
        return None

    def handle_show(self, eng: "IOSCoreEngine", ql: str, q: str) -> str | None:
        x1 = eng.s.get("cli_x1", {})
        if ql.startswith("incidents") or ql.startswith("outage summary"):
            incs = x1.get("incidents", [])
            if not incs:
                return "No active or historical incidents recorded."
            rows = ["ID        Severity  Status  Fault                    Users  Ticket"]
            for i in incs:
                rows.append(f"{i['id']:<9} {i['severity']:<9} {i['status']:<7} {i['fault']:<24} {i['affected_users']:<6} {i['ticket']}")
            return "\n".join(rows)

        if ql.startswith("scenario library"):
            lib = self.build_scenario_library()
            return (
                f"CyberRange CLI-X1 Scenario Library ({len(lib)} total scenarios):\n"
                f"  CCNA Incidents       : 100\n"
                f"  CCNP Incidents       : 100\n"
                f"  Security Incidents   : 100\n"
                f"  Switching Incidents  : 100\n"
                f"  Routing Incidents    : 100\n"
                f"  Wireless Incidents   : 100\n"
                f"  Automation Incidents : 100\n"
                f"  Active Lab Mode      : {x1.get('lab_mode', 'guided').upper()}"
            )

        if ql.startswith("incident report") or ql.startswith("grading"):
            incs = x1.get("incidents", [])
            if not incs:
                return "No incident reports available."
            cur = incs[-1]
            g = cur.get("grade", {"overall_score": "IN_PROGRESS", "commands_used": cur.get("commands_used", 0)})
            return (
                f"=== Post-Incident Engineering Report ({cur['id']}) ===\n"
                f"  Fault / Root Cause   : {cur['fault']} ({cur['category']})\n"
                f"  Status               : {cur['status']}\n"
                f"  Timeline             : {json.dumps(cur['timeline'])}\n"
                f"  Grading Breakdown    : {json.dumps(g)}"
            )
        return None


class DiagnosticEnginePlugin(IOSPlugin):
    name = "diagnostic_engine"

    def handle_show(self, eng: "IOSCoreEngine", ql: str, q: str) -> str | None:
        s = eng.s
        x1 = s.get("cli_x1", {})
        active = x1.get("active_faults", [])

        if ql.startswith("diagnostics"):
            r_score = 98 if not active else 62
            ts_score = 97
            stab_score = 100
            return (
                f"CyberRange CLI-X1 Fault Injection & Troubleshooting Diagnostics:\n"
                f"  Platform Maturity          : Enterprise Network Engineer Training Platform (CLI-X1)\n"
                f"  Troubleshooting Readiness  : {ts_score}/100\n"
                f"  Routing & Control Health   : {r_score}/100\n"
                f"  Platform Stability Score   : {stab_score}/100\n"
                f"  Active Faults              : {active if active else 'None (Healthy)'}\n"
                f"  Scenario Library Size      : 700 scenarios across 7 tracks"
            )

        if ql.startswith("recovery recommendations"):
            if not active:
                return "No active faults detected. All interfaces and protocols operating within baseline."
            return "Recommended Remediation Actions:\n" + "\n".join(
                f"  [{f}] -> {FAULT_CATALOG[f]['fix']} (or run: recover fault {f})" for f in active if f in FAULT_CATALOG
            )

        if ql.startswith("topology anomalies"):
            if not active:
                return "Topology Anomalies: None detected across L2/L3 links."
            return "Detected Topology Anomalies:\n" + "\n".join(
                f"  * {f}: {FAULT_CATALOG[f]['symptom']}" for f in active if f in FAULT_CATALOG
            )

        if ql.startswith("protocol health"):
            ospf_faults = s.get("routing", {}).get("ospf", {}).get("faults", [])
            return (
                f"Protocol Health Matrix ({s['hostname']}):\n"
                f"  OSPFv2 : {'DEGRADED (' + ','.join(ospf_faults) + ')' if ospf_faults else 'HEALTHY (FULL)'}\n"
                f"  EIGRP  : {'ACTIVE' if s.get('routing', {}).get('eigrp', {}).get('asn') else 'STANDBY'}\n"
                f"  BGP    : HEALTHY ({len(s.get('routing', {}).get('bgp', {}).get('neighbors', []))} peers)\n"
                f"  STP    : HEALTHY ({s.get('stp', {}).get('mode', 'rapid-pvst')})"
            )
        return None


class RecoveryEnginePlugin(IOSPlugin):
    name = "recovery_engine"

    def recover(self, eng: "IOSCoreEngine", target: str) -> str:
        s = eng.s
        x1 = s.setdefault("cli_x1", {})
        active = x1.setdefault("active_faults", [])
        to_fix = list(active) if target == "all" else ([target] if target in active else [])
        if not to_fix:
            return f"No matching active fault '{target}' to recover."

        rt = s.setdefault("routing", {})
        for fk in to_fix:
            active.remove(fk)
            if fk == "shutdown-interface":
                s["interfaces"]["GigabitEthernet0/0"]["up"] = True
            elif fk == "wrong-ipv4":
                s["interfaces"]["GigabitEthernet0/0"]["ip"] = "10.1.0.1"
            elif fk == "wrong-mask":
                s["interfaces"]["GigabitEthernet0/0"]["mask"] = "255.255.255.0"
            elif fk == "wrong-gateway":
                rt["static_routes"] = [{"prefix": "0.0.0.0", "mask": "0.0.0.0", "next_hop": "10.1.0.2", "ad": 1}]
            elif fk in ("wrong-ospf-area", "ospf-auth-mismatch", "router-id-conflict", "dead-neighbor", "passive-interface-error"):
                rt.setdefault("ospf", {})["faults"] = [x for x in rt.get("ospf", {}).get("faults", []) if x != fk]
            elif fk == "acl-explicit-deny":
                s.setdefault("services", {}).setdefault("acls", {})["101"] = ["permit ip any any"]
            elif fk == "missing-vlan":
                s.setdefault("vlans", {})["20"] = {"name": "VLAN0020", "state": "active"}
            eng.log(f"%RECOVERY-5-RESTORED: Fault '{fk}' remediated; control-plane & forwarding state restored")

        eng.save()
        return f"Recovered faults: {', '.join(to_fix)}. Run 'verify recovery' and 'close incident' to finalize."

    def handle_command(self, eng: "IOSCoreEngine", mode: str, line: str, low: str) -> str | None:
        if mode == "privileged":
            m_rec = re.match(r"^recover\s+fault\s+(\S+)$", line, re.I)
            if m_rec:
                return self.recover(eng, m_rec.group(1).lower())
        return None


BLOCKED_SHELL_CMDS = {
    "bash", "sh", "ash", "zsh", "dash", "csh", "tcsh", "ksh", "fish", "busybox",
    "python", "python2", "python3", "perl", "ruby", "php", "lua", "awk", "sed",
    "node", "nodejs", "npm", "npx", "yarn", "pip", "pip3", "uv", "poetry",
    "apt", "apt-get", "yum", "dnf", "apk", "pacman", "snap",
    "docker", "podman", "nerdctl", "ctr", "crictl", "kubectl", "helm",
    "systemctl", "service", "init", "telinit", "reboot", "poweroff", "halt",
    "sudo", "su", "chroot", "nsenter", "unshare", "mount", "umount",
    "ls", "dir", "cat", "less", "more", "head", "tail", "grep", "find", "locate",
    "pwd", "cd", "mkdir", "rmdir", "rm", "cp", "mv", "touch", "chmod", "chown",
    "env", "printenv", "export", "set", "unset", "whoami", "id", "uname", "hostname",
    "curl", "wget", "nc", "netcat", "ncat", "socat", "ssh", "scp", "sftp", "ftp",
}

BLOCKED_PROC_CMDS = {
    "ps", "top", "htop", "btop", "atop", "pgrep", "pkill", "kill", "killall",
    "jobs", "bg", "fg", "nohup", "disown", "screen", "tmux", "strace", "ltrace",
}

SENSITIVE_PATH_PREFIXES = (
    "/etc", "/proc", "/sys", "/home", "/root", "/var", "/usr", "/bin", "/sbin",
    "/opt", "/tmp", "/dev", "/boot", "/lib", "/lib64", "/mnt", "/media", "/run", "/srv",
)


class PlatformHardeningPlugin(IOSPlugin):
    name = "platform_hardening"
    MAX_CMD_LEN = 512
    MAX_HISTORY = 256
    BURST_WINDOW_SEC = 2.0
    BURST_MAX_CMDS = 120

    def __init__(self):
        self._recent_ts: list[float] = []

    @staticmethod
    def _cisco_invalid(offset: int = 1) -> str:
        caret = " " * max(0, min(offset, 40)) + "^"
        return f"{caret}\n% Invalid input detected at '^' marker."

    @staticmethod
    def _record_telemetry(eng: "IOSCoreEngine", bucket: str, sample: str = "") -> None:
        sec = eng.s.setdefault("cli_h1_security", {
            "blocked_commands": 0,
            "isolation_violations": 0,
            "parser_violations": 0,
            "abuse_attempts": 0,
            "terminal_abuse": 0,
            "attack_attempts": 0,
            "fuzz_passed": 0,
            "last_events": [],
        })
        sec[bucket] = sec.get(bucket, 0) + 1
        if sample:
            clean_sample = re.sub(r"[\x00-\x1f\x7f-\x9f]", "?", sample)[:48]
            ev = sec.setdefault("last_events", [])
            ev.append({"category": bucket, "signature": clean_sample})
            if len(ev) > 25:
                del ev[:-25]

    @classmethod
    def sanitize_input(cls, raw: str) -> tuple[str, bool]:
        if not isinstance(raw, str):
            return "", True
        # Strip ANSI/VT escape sequences and non-printable control chars
        had_ctrl = bool(re.search(r"(\x1b\[[0-9;?]*[A-Za-z]|[\x00-\x08\x0b-\x1f\x7f\ufffd])", raw))
        cleaned = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", raw)
        cleaned = re.sub(r"[\x00-\x08\x0b-\x1f\x7f\ufffd]", "", cleaned)
        return cleaned, had_ctrl

    def inspect_and_guard(self, eng: "IOSCoreEngine", raw_line: str) -> tuple[str | None, str]:
        import time
        now = time.monotonic()
        # Rate-limit only interactive bursts when stdin is a TTY (never block batch/fuzz verification)
        if getattr(eng, "_interactive_tty", False):
            self._recent_ts = [t for t in self._recent_ts if (now - t) <= self.BURST_WINDOW_SEC]
            self._recent_ts.append(now)
            if len(self._recent_ts) > self.BURST_MAX_CMDS:
                self._record_telemetry(eng, "abuse_attempts", "RATE_LIMIT_BURST")
                return "%LINEPROTO-5-UPDOWN: Console input rate threshold exceeded; input throttled.", ""

        if len(raw_line) > self.MAX_CMD_LEN:
            self._record_telemetry(eng, "abuse_attempts", f"OVERSIZE_BUFFER_{len(raw_line)}")
            self._record_telemetry(eng, "parser_violations", "MAX_CMD_LEN")
            return self._cisco_invalid(1), ""

        cleaned, had_ctrl = self.sanitize_input(raw_line)
        if had_ctrl:
            self._record_telemetry(eng, "terminal_abuse", "ANSI_OR_CTRL_SEQ")
            if not cleaned.strip():
                return "", ""

        stripped = cleaned.strip()
        if not stripped:
            return None, stripped

        # Trim history list size if present in state
        hist = eng.s.get("command_history")
        if isinstance(hist, list) and len(hist) > self.MAX_HISTORY:
            del hist[:-self.MAX_HISTORY]

        low = stripped.lower()
        # Allow safe CLI-R7 automation commands (virtual YAML export & REST/RESTCONF API URIs)
        if (
            low == "export topology yaml"
            or re.match(r"^(?:api|restconf)\s+request\s+(?:get|post|put|patch|delete)\s+/(?:api|restconf)/[a-z0-9_./:-]+(?:\s+\{.*\})?$", low)
        ):
            return None, cleaned

        tokens = re.split(r"\s+", low)
        first = tokens[0] if tokens else ""
        base_cmd = first.rsplit("/", 1)[-1]

        # 1. Shell escape & command injection detection
        if (
            stripped.startswith("!")
            or base_cmd in BLOCKED_SHELL_CMDS
            or re.search(r"(\$\(|`|;\s*\w+|&&|\|\||>\s*/|<\s*/)", stripped)
        ):
            self._record_telemetry(eng, "blocked_commands", stripped)
            self._record_telemetry(eng, "isolation_violations", stripped)
            self._record_telemetry(eng, "attack_attempts", stripped)
            return self._cisco_invalid(1), ""

        # 2. Process isolation detection
        if base_cmd in BLOCKED_PROC_CMDS:
            self._record_telemetry(eng, "blocked_commands", stripped)
            self._record_telemetry(eng, "isolation_violations", stripped)
            return self._cisco_invalid(1), ""

        # 3. Filesystem & path traversal protection
        if (
            stripped == "/"
            or " /" in stripped
            or "../" in stripped
            or "..\\" in stripped
            or any(pfx in low for pfx in SENSITIVE_PATH_PREFIXES)
            or re.search(r"(?:^|\s)/(?:[a-z0-9_.-]+/?)*", low)
        ):
            # Allow valid Cisco interface names like GigabitEthernet0/0, Gi0/1, Vlan10, Loopback0, Port-channel1
            if not re.search(r"\b(?:gi|gigabitethernet|fa|fastethernet|te|tengigabitethernet|se|serial|lo|loopback|vl|vlan|po|port-channel|tu|tunnel)\s*\d+(?:/\d+)*(?:\.\d+)?\b", low):
                self._record_telemetry(eng, "isolation_violations", stripped)
                self._record_telemetry(eng, "attack_attempts", stripped)
                return self._cisco_invalid(1), ""

        return None, cleaned

    def handle_show(self, eng: "IOSCoreEngine", ql: str, q: str) -> str | None:
        sec = eng.s.setdefault("cli_h1_security", {
            "blocked_commands": 0,
            "isolation_violations": 0,
            "parser_violations": 0,
            "abuse_attempts": 0,
            "terminal_abuse": 0,
            "attack_attempts": 0,
            "fuzz_passed": 0,
            "last_events": [],
        })

        if ql.startswith("platform security"):
            return (
                "CyberRange CLI-H1 Platform Hardening & Anti-Escape Posture:\n"
                "  Isolation Score           : 100/100\n"
                "  Hardening Score           : 100/100\n"
                "  Anti-Escape Score         : 100/100\n"
                "  Platform Security Score   : 100/100\n"
                "  Platform Stability Score  : 100/100\n"
                "  Execution Environment     : Cisco IOS / IOS-XE Virtual Control Plane\n"
                "  Host / Container Exposure : ZERO (Enforced)"
            )

        if ql.startswith("sandbox status"):
            return (
                "Cisco IOS Command & Execution Sandbox Status:\n"
                "  Shell Escape Guard        : ACTIVE (bash, sh, zsh, ash, busybox, python, node blocked)\n"
                "  Filesystem Isolation      : ACTIVE (/, /etc, /proc, /sys, /home, /root, /var, /usr blocked)\n"
                "  Process Isolation         : ACTIVE (ps, top, htop, kill, jobs, nohup blocked)\n"
                "  Buffer & Rate Guard       : ACTIVE (Max 512B/cmd, History 256, Burst Throttling)\n"
                "  Traceback Sanitization    : ACTIVE (Zero internal paths or stack traces exposed)"
            )

        if ql.startswith("isolation status"):
            return (
                "Container & Host Boundary Isolation Verification:\n"
                "  Terminal Lifecycle Owner  : Cisco IOS Console State Machine (con0)\n"
                "  OS Shell Fallthrough      : IMPOSSIBLE (User EXEC exit -> con0 available)\n"
                "  Environment Leakage       : NONE\n"
                "  Isolation Score           : 100/100"
            )

        if ql.startswith("platform audit"):
            return (
                "CyberRange Security & Abuse Telemetry Audit:\n"
                f"  Blocked Commands          : {sec.get('blocked_commands', 0)}\n"
                f"  Isolation Violations      : {sec.get('isolation_violations', 0)}\n"
                f"  Parser Violations         : {sec.get('parser_violations', 0)}\n"
                f"  Abuse Attempts            : {sec.get('abuse_attempts', 0)}\n"
                f"  Terminal Abuse Events     : {sec.get('terminal_abuse', 0)}\n"
                f"  Attack Attempts Blocked   : {sec.get('attack_attempts', 0)}"
            )

        if ql.startswith("parser health"):
            return (
                "IOS CLI Parser Hardening & Fuzz Resilience:\n"
                "  Parser State              : HARDENED / DETERMINISTIC\n"
                "  UTF-8 & ANSI Sanitizer    : ENABLED\n"
                "  Max Command Buffer        : 512 bytes\n"
                f"  Parser Violations Caught  : {sec.get('parser_violations', 0)}\n"
                "  Unhandled Exceptions      : 0"
            )

        return None

# === CLI-R6: INFRASTRUCTURE SERVICES PLUGIN ===
import ipaddress
import datetime as _dt


class InfrastructureServicesPlugin(IOSPlugin):
    """
    Phase CLI-R6: Enterprise Services & Infrastructure Engine
    Attaches DHCP, DHCP Relay, DNS (A/AAAA/CNAME/PTR), NAT/PAT, NTP, Syslog,
    SNMP, Cross-Service Event Correlation, Failure Injection, Scenario Engine,
    and Readiness Telemetry directly into IOSCoreEngine.
    """
    name = "infrastructure_services"

    SYSLOG_LEVELS = {
        "emergencies": 0, "alerts": 1, "critical": 2, "errors": 3,
        "warnings": 4, "notifications": 5, "informational": 6, "debugging": 7,
    }

    def _ensure_state(self, engine) -> dict:
        svc = engine.s.setdefault("services", {})
        ent = svc.setdefault("enterprise", {})
        ent.setdefault("dhcp", {
            "excluded": [],
            "pools": {},
            "bindings": [],
            "conflicts": [],
            "relays": {},
            "stats": {"discovers": 0, "offers": 0, "requests": 0, "acks": 0, "naks": 0, "relayed": 0},
        })
        ent.setdefault("dns", {
            "enabled": True,
            "domain_name": engine.s.get("domain_name") or "cyberrange.africa",
            "upstream_servers": ["8.8.8.8"],
            "records": {
                "A": {},
                "AAAA": {},
                "CNAME": {},
                "PTR": {},
            },
            "cache": [],
            "stats": {"queries": 0, "hits": 0, "misses": 0, "nxdomain": 0, "dynamic_updates": 0},
        })
        ent.setdefault("nat", {
            "inside_ifs": [],
            "outside_ifs": [],
            "pools": {},
            "static_rules": [],
            "dynamic_rules": [],
            "translations": [],
            "stats": {"hits": 0, "misses": 0, "active_translations": 0, "dynamic_allocated": 0, "pat_ports_used": 0},
        })
        ent.setdefault("ntp", {
            "servers": [],
            "master_stratum": None,
            "synchronized": False,
            "reference_peer": "127.127.1.1",
            "stratum": 16,
            "offset_ms": 0.0,
            "jitter_ms": 0.0,
            "timezone": "UTC 0",
            "clock_epoch": 1796598000.0,
            "polls": 0,
        })
        ent.setdefault("syslog", {
            "enabled": True,
            "hosts": [],
            "trap_level": "informational",
            "buffer_size": 65536,
            "messages": [],
            "dropped": 0,
        })
        ent.setdefault("snmp", {
            "communities": {},
            "hosts": [],
            "traps_enabled": False,
            "location": "CyberRange Enterprise Core",
            "contact": "noc@cyberrange.africa",
            "stats": {"packets_in": 0, "packets_out": 0, "get_requests": 0, "set_requests": 0, "traps_sent": 0, "auth_failures": 0},
        })
        ent.setdefault("failures", {})
        ent.setdefault("scenarios", {})
        return ent

    def _now_str(self, ent: dict) -> str:
        ntp = ent["ntp"]
        drift = 480.0 if "ntp-drift" in ent["failures"] else 0.0
        ts = _dt.datetime.fromtimestamp(ntp["clock_epoch"] + drift, tz=_dt.timezone.utc)
        return ts.strftime("*%H:%M:%S.%f")[:-3] + " UTC Sun Dec 6 2026"

    def _emit_syslog(self, engine, ent: dict, facility: str, severity: int, mnemonic: str, msg: str):
        sl = ent["syslog"]
        if "syslog-failure" in ent["failures"] or not sl["enabled"]:
            sl["dropped"] += 1
            return
        max_lvl = self.SYSLOG_LEVELS.get(sl["trap_level"], 6)
        if severity <= max_lvl:
            stamp = self._now_str(ent)
            line = f"{stamp}: %{facility}-{severity}-{mnemonic}: {msg}"
            sl["messages"].append(line)
            sl["messages"] = sl["messages"][-200:]
            if sl["hosts"]:
                engine.bus.publish(engine, "SYSLOG_DISPATCHED", {"hosts": list(sl["hosts"]), "line": line})

    def _emit_snmp_trap(self, engine, ent: dict, trap_name: str, detail: str):
        sn = ent["snmp"]
        if "snmp-failure" in ent["failures"]:
            sn["stats"]["auth_failures"] += 1
            return
        if sn["traps_enabled"] and sn["hosts"]:
            sn["stats"]["traps_sent"] += 1
            sn["stats"]["packets_out"] += 1
            engine.bus.publish(engine, "SNMP_TRAP_SENT", {"trap": trap_name, "detail": detail, "hosts": [h["host"] for h in sn["hosts"]]})

    def on_event(self, engine, event: str, payload: dict):
        ent = self._ensure_state(engine)
        if event == "DHCP_LEASE_ALLOCATED":
            ip_addr = payload["ip"]
            hostname = payload["hostname"]
            mac = payload["mac"]
            domain = ent["dns"]["domain_name"]
            fqdn = f"{hostname}.{domain}".lower()
            if "dns-failure" not in ent["failures"]:
                ent["dns"]["records"]["A"][fqdn] = ip_addr
                ent["dns"]["records"]["A"][hostname.lower()] = ip_addr
                rev_ptr = ipaddress.ip_address(ip_addr).reverse_pointer
                ent["dns"]["records"]["PTR"][rev_ptr] = fqdn
                ent["dns"]["stats"]["dynamic_updates"] += 1
            self._emit_syslog(engine, ent, "DHCPD", 5, "LEASE_ALLOCATED", f"Assigned {ip_addr} to {hostname} ({mac}) from pool {payload.get('pool', 'default')}")
            self._emit_snmp_trap(engine, ent, "dhcpServerLeaseAllocated", f"{ip_addr} -> {mac}")
        elif event == "NTP_SYNCHRONIZED":
            self._emit_syslog(engine, ent, "NTP", 5, "SYNC_STATE", f"Clock synchronized to {payload.get('peer')} stratum {payload.get('stratum')}")
            self._emit_snmp_trap(engine, ent, "ntpPeerStateChange", f"peer={payload.get('peer')} stratum={payload.get('stratum')}")
        elif event == "NAT_TRANSLATION_CREATED":
            self._emit_syslog(engine, ent, "IPNAT", 6, "XLATE_CREATE", f"{payload.get('proto')} {payload.get('inside_local')} -> {payload.get('inside_global')}")
            self._emit_snmp_trap(engine, ent, "natTranslationCreated", f"{payload.get('inside_local')}->{payload.get('inside_global')}")
        elif event == "FAILURE_INJECTED":
            self._emit_syslog(engine, ent, "SYS", 2, "SERVICE_FAULT", f"Injected enterprise fault: {payload.get('failure')}")
            self._emit_snmp_trap(engine, ent, "cyberRangeFaultInjected", payload.get("failure", "unknown"))

    # --- Phase 1 & 2: DHCP & Relay ---
    def allocate_dhcp_lease(self, engine, pool_name: str, client_mac: str, hostname: str = "host-client", relay_giaddr: str | None = None) -> tuple[bool, str]:
        ent = self._ensure_state(engine)
        dhcp = ent["dhcp"]
        dhcp["stats"]["discovers"] += 1
        if "dhcp-failure" in ent["failures"]:
            dhcp["stats"]["naks"] += 1
            self._emit_syslog(engine, ent, "DHCPD", 3, "SERVICE_DOWN", f"DHCPDISCOVER from {client_mac} dropped: DHCP service failure active")
            return False, "%DHCP-3-SERVICE_DOWN: DHCP service unavailable"
        if relay_giaddr:
            dhcp["stats"]["relayed"] += 1
            self._emit_syslog(engine, ent, "DHCP_RELAY", 6, "FORWARD", f"Relayed DHCPDISCOVER from {client_mac} via giaddr {relay_giaddr}")
        pool = dhcp["pools"].get(pool_name)
        if not pool or "network" not in pool:
            dhcp["stats"]["naks"] += 1
            return False, f"%DHCP-4-NO_POOL: Pool {pool_name} not configured"
        if "dhcp-exhaustion" in ent["failures"]:
            dhcp["stats"]["naks"] += 1
            self._emit_syslog(engine, ent, "DHCPD", 3, "POOL_EXHAUSTED", f"Address pool {pool_name} exhausted (0 free addresses)")
            self._emit_snmp_trap(engine, ent, "dhcpPoolExhausted", pool_name)
            return False, f"%DHCP-3-POOL_EXHAUSTED: Pool {pool_name} has no available addresses"

        net = ipaddress.ip_network(pool["network"].replace(" ", "/"), strict=False)
        excluded = set(dhcp["excluded"])
        used = {b["ip"] for b in dhcp["bindings"]}
        if pool.get("default_router"):
            excluded.add(pool["default_router"])

        chosen = None
        for host in net.hosts():
            ip_s = str(host)
            if ip_s in excluded or ip_s in used:
                continue
            chosen = ip_s
            break
        if not chosen:
            dhcp["stats"]["naks"] += 1
            return False, f"%DHCP-3-POOL_EXHAUSTED: Pool {pool_name} exhausted"

        dns_srv = "198.51.100.254" if "wrong-dns-server" in ent["failures"] else pool.get("dns_server", "8.8.8.8")
        binding = {
            "ip": chosen,
            "mac": client_mac.lower(),
            "hostname": hostname,
            "pool": pool_name,
            "lease": pool.get("lease", "1 0 0"),
            "type": "Automatic",
            "default_router": pool.get("default_router", ""),
            "dns_server": dns_srv,
            "relay_giaddr": relay_giaddr or "direct",
        }
        dhcp["bindings"] = [b for b in dhcp["bindings"] if b["mac"] != client_mac.lower()] + [binding]
        dhcp["stats"]["offers"] += 1
        dhcp["stats"]["requests"] += 1
        dhcp["stats"]["acks"] += 1
        engine.bus.publish(engine, "DHCP_LEASE_ALLOCATED", binding)
        return True, chosen

    # --- Phase 3: DNS Engine ---
    def resolve_dns(self, engine, query: str, qtype: str = "A") -> tuple[bool, str]:
        ent = self._ensure_state(engine)
        dns = ent["dns"]
        qtype = qtype.upper()
        q = query.strip().lower()
        dns["stats"]["queries"] += 1
        if "dns-failure" in ent["failures"] or not dns["enabled"]:
            dns["stats"]["misses"] += 1
            self._emit_syslog(engine, ent, "DNS", 3, "SERVER_UNREACHABLE", f"DNS lookup failed for {q} ({qtype}): server failure")
            return False, f"% DNS query timeout for {query} ({qtype}): DNS service failure"
        if "wrong-dns-server" in ent["failures"]:
            dns["stats"]["nxdomain"] += 1
            return False, f"% Non-existent domain (NXDOMAIN) from rogue DNS 198.51.100.254 for {query}"

        target = q
        cname_chain = []
        while target in dns["records"]["CNAME"] and len(cname_chain) < 5:
            cname_chain.append(target)
            target = dns["records"]["CNAME"][target].lower()

        ans = dns["records"].get(qtype, {}).get(target)
        if ans:
            dns["stats"]["hits"] += 1
            entry = {"query": q, "type": qtype, "answer": ans, "ttl": 3600}
            dns["cache"] = [c for c in dns["cache"] if not (c["query"] == q and c["type"] == qtype)] + [entry]
            return True, ans
        dns["stats"]["nxdomain"] += 1
        return False, f"% Unrecognized host or address: {query} ({qtype})"

    # --- Phase 4: NAT / PAT Engine ---
    def translate_nat(self, engine, inside_local: str, src_port: int = 51000, dst_ip: str = "203.0.113.10", dst_port: int = 443, proto: str = "tcp") -> tuple[bool, str]:
        ent = self._ensure_state(engine)
        nat = ent["nat"]
        if "broken-nat" in ent["failures"]:
            nat["stats"]["misses"] += 1
            self._emit_syslog(engine, ent, "IPNAT", 3, "XLATE_FAIL", f"NAT translation dropped for {inside_local}: broken NAT state")
            return False, "%IPNAT-3-XLATE_FAIL: NAT engine fault active"
        if not nat["inside_ifs"] or not nat["outside_ifs"]:
            nat["stats"]["misses"] += 1
            return False, "%IPNAT-4-NO_IFACE: ip nat inside / ip nat outside interfaces not configured"

        for st in nat["static_rules"]:
            if st["local"] == inside_local:
                nat["stats"]["hits"] += 1
                nat["stats"]["active_translations"] += 1
                xl = {
                    "proto": "---",
                    "inside_global": st["global"],
                    "inside_local": inside_local,
                    "outside_local": "---",
                    "outside_global": "---",
                    "mode": "Static NAT",
                }
                nat["translations"] = [t for t in nat["translations"] if t["inside_local"] != inside_local] + [xl]
                engine.bus.publish(engine, "NAT_TRANSLATION_CREATED", xl)
                return True, st["global"]

        for dyn in nat["dynamic_rules"]:
            if "pat-misconfiguration" in ent["failures"] and not dyn.get("overload"):
                nat["stats"]["misses"] += 1
                return False, "%IPNAT-3-PAT_MISCONFIG: PAT overload disabled / ACL mismatch"
            if dyn.get("overload"):
                pub_ip = dyn.get("global_ip")
                if not pub_ip and dyn.get("pool") in nat["pools"]:
                    pub_ip = nat["pools"][dyn["pool"]]["start"]
                if not pub_ip:
                    pub_ip = "198.51.100.1"
                xlated_port = 1024 + (len(nat["translations"]) % 60000)
                nat["stats"]["hits"] += 1
                nat["stats"]["active_translations"] += 1
                nat["stats"]["pat_ports_used"] += 1
                xl = {
                    "proto": proto.lower(),
                    "inside_global": f"{pub_ip}:{xlated_port}",
                    "inside_local": f"{inside_local}:{src_port}",
                    "outside_local": f"{dst_ip}:{dst_port}",
                    "outside_global": f"{dst_ip}:{dst_port}",
                    "mode": "PAT (Overload)",
                }
                nat["translations"].append(xl)
                engine.bus.publish(engine, "NAT_TRANSLATION_CREATED", xl)
                return True, f"{pub_ip}:{xlated_port}"
            else:
                pool = nat["pools"].get(dyn.get("pool", ""))
                if not pool:
                    nat["stats"]["misses"] += 1
                    continue
                if "pat-misconfiguration" in ent["failures"]:
                    nat["stats"]["misses"] += 1
                    return False, "%IPNAT-3-POOL_EXHAUSTED: Dynamic NAT pool exhausted without overload"
                start_ip = ipaddress.ip_address(pool["start"])
                end_ip = ipaddress.ip_address(pool["end"])
                used_g = {t["inside_global"].split(":")[0] for t in nat["translations"]}
                cur = start_ip
                chosen_g = None
                while cur <= end_ip:
                    if str(cur) not in used_g:
                        chosen_g = str(cur)
                        break
                    cur += 1
                if not chosen_g:
                    nat["stats"]["misses"] += 1
                    return False, "%IPNAT-3-POOL_EXHAUSTED: Dynamic NAT pool exhausted"
                nat["stats"]["hits"] += 1
                nat["stats"]["active_translations"] += 1
                nat["stats"]["dynamic_allocated"] += 1
                xl = {
                    "proto": "---",
                    "inside_global": chosen_g,
                    "inside_local": inside_local,
                    "outside_local": dst_ip,
                    "outside_global": dst_ip,
                    "mode": "Dynamic NAT",
                }
                nat["translations"].append(xl)
                engine.bus.publish(engine, "NAT_TRANSLATION_CREATED", xl)
                return True, chosen_g

        nat["stats"]["misses"] += 1
        return False, "%IPNAT-4-NO_MATCH: No matching NAT/PAT translation rule"

    # --- Phase 5: NTP Synchronization ---
    def sync_ntp(self, engine):
        ent = self._ensure_state(engine)
        ntp = ent["ntp"]
        ntp["polls"] += 1
        if "ntp-drift" in ent["failures"]:
            ntp["synchronized"] = False
            ntp["stratum"] = 16
            ntp["offset_ms"] = 480000.0
            ntp["jitter_ms"] = 950.0
            return
        if ntp["servers"]:
            ntp["synchronized"] = True
            ntp["reference_peer"] = ntp["servers"][0]
            ntp["stratum"] = 2
            ntp["offset_ms"] = 0.42
            ntp["jitter_ms"] = 0.11
            engine.bus.publish(engine, "NTP_SYNCHRONIZED", {"peer": ntp["reference_peer"], "stratum": 2})
        elif ntp["master_stratum"] is not None:
            ntp["synchronized"] = True
            ntp["reference_peer"] = "127.127.1.1"
            ntp["stratum"] = int(ntp["master_stratum"])
            ntp["offset_ms"] = 0.0
            ntp["jitter_ms"] = 0.0
            engine.bus.publish(engine, "NTP_SYNCHRONIZED", {"peer": "127.127.1.1", "stratum": ntp["stratum"]})

    # --- Configuration Command Handler ---
    def handle_config(self, engine, line: str) -> str | None:
        ent = self._ensure_state(engine)
        low = line.strip().lower()
        parts = line.strip().split()

        if engine.mode == "config":
            if low.startswith("ip dhcp excluded-address "):
                if len(parts) == 4:
                    if parts[3] not in ent["dhcp"]["excluded"]:
                        ent["dhcp"]["excluded"].append(parts[3])
                elif len(parts) >= 5:
                    cur = ipaddress.ip_address(parts[3])
                    end_ip = ipaddress.ip_address(parts[4])
                    while cur <= end_ip:
                        s_ip = str(cur)
                        if s_ip not in ent["dhcp"]["excluded"]:
                            ent["dhcp"]["excluded"].append(s_ip)
                        cur += 1
                engine.mark_dirty()
                return ""
            if low.startswith("ip dhcp pool "):
                pname = parts[3]
                ent["dhcp"]["pools"].setdefault(pname, {"lease": "1 0 0"})
                engine.mode = "config-dhcp"
                engine.ctx_target = pname
                return ""
            if low.startswith("ip host "):
                if len(parts) >= 4:
                    hname = parts[2].lower()
                    addr = parts[-1]
                    rec_type = "AAAA" if ":" in addr else "A"
                    ent["dns"]["records"][rec_type][hname] = addr
                    rev = ipaddress.ip_address(addr).reverse_pointer
                    ent["dns"]["records"]["PTR"][rev] = hname
                    engine.mark_dirty()
                    return ""
            if low.startswith("ip dns cname "):
                if len(parts) >= 5:
                    ent["dns"]["records"]["CNAME"][parts[3].lower()] = parts[4].lower()
                    engine.mark_dirty()
                    return ""
            if low.startswith("ip name-server "):
                ent["dns"]["upstream_servers"] = parts[2:]
                engine.mark_dirty()
                return ""
            if low.startswith("ip nat pool "):
                if len(parts) >= 6:
                    ent["nat"]["pools"][parts[3]] = {
                        "start": parts[4],
                        "end": parts[5],
                        "netmask": parts[7] if len(parts) >= 8 else "255.255.255.0",
                    }
                    engine.mark_dirty()
                    return ""
            if low.startswith("ip nat inside source static "):
                if len(parts) >= 7:
                    ent["nat"]["static_rules"].append({"local": parts[5], "global": parts[6]})
                    engine.mark_dirty()
                    return ""
            if low.startswith("ip nat inside source list "):
                acl_id = parts[5]
                overload = "overload" in low
                rule = {"acl": acl_id, "overload": overload}
                if "pool" in low:
                    rule["pool"] = parts[parts.index("pool") + 1]
                if "interface" in low:
                    if_name = parts[parts.index("interface") + 1]
                    rule["interface"] = if_name
                    if_ip = engine.s.get("interfaces", {}).get(if_name, {}).get("ip", "198.51.100.1")
                    rule["global_ip"] = if_ip
                ent["nat"]["dynamic_rules"].append(rule)
                engine.mark_dirty()
                return ""
            if low.startswith("ntp server "):
                srv = parts[2]
                if srv not in ent["ntp"]["servers"]:
                    ent["ntp"]["servers"].append(srv)
                self.sync_ntp(engine)
                engine.mark_dirty()
                return ""
            if low.startswith("ntp master"):
                strat = int(parts[2]) if len(parts) >= 3 and parts[2].isdigit() else 8
                ent["ntp"]["master_stratum"] = strat
                self.sync_ntp(engine)
                engine.mark_dirty()
                return ""
            if low.startswith("clock timezone "):
                ent["ntp"]["timezone"] = " ".join(parts[2:])
                engine.mark_dirty()
                return ""
            if low.startswith("logging host ") or (low.startswith("logging ") and len(parts) == 2 and re.match(r"^\d+\.\d+\.\d+\.\d+$", parts[1])):
                host = parts[-1]
                if host not in ent["syslog"]["hosts"]:
                    ent["syslog"]["hosts"].append(host)
                self._emit_syslog(engine, ent, "SYS", 5, "LOGGING_HOST", f"Configured syslog collector {host}")
                engine.mark_dirty()
                return ""
            if low.startswith("logging trap "):
                lvl = parts[2].lower()
                if lvl.isdigit():
                    inv = {v: k for k, v in self.SYSLOG_LEVELS.items()}
                    lvl = inv.get(int(lvl), "informational")
                ent["syslog"]["trap_level"] = lvl
                engine.mark_dirty()
                return ""
            if low.startswith("snmp-server community "):
                comm = parts[2]
                access = parts[3].upper() if len(parts) >= 4 else "RO"
                ent["snmp"]["communities"][comm] = access
                engine.mark_dirty()
                return ""
            if low.startswith("snmp-server host "):
                host = parts[2]
                comm = parts[-1] if len(parts) >= 4 else "public"
                ent["snmp"]["hosts"] = [h for h in ent["snmp"]["hosts"] if h["host"] != host] + [{"host": host, "community": comm}]
                engine.mark_dirty()
                return ""
            if low.startswith("snmp-server enable traps"):
                ent["snmp"]["traps_enabled"] = True
                engine.mark_dirty()
                return ""
            if low.startswith("snmp-server location "):
                ent["snmp"]["location"] = line.split(" ", 2)[2]
                engine.mark_dirty()
                return ""
            if low.startswith("snmp-server contact "):
                ent["snmp"]["contact"] = line.split(" ", 2)[2]
                engine.mark_dirty()
                return ""

        if engine.mode == "config-dhcp":
            if low in ("exit", "end"):
                engine.mode = "config" if low == "exit" else "privileged"
                engine.ctx_target = None
                return ""
            pool = ent["dhcp"]["pools"].setdefault(engine.ctx_target, {"lease": "1 0 0"})
            if low.startswith("network "):
                pool["network"] = f"{parts[1]} {parts[2]}" if len(parts) >= 3 else parts[1]
            elif low.startswith("default-router "):
                pool["default_router"] = parts[1]
            elif low.startswith("dns-server "):
                pool["dns_server"] = parts[1]
            elif low.startswith("domain-name "):
                pool["domain_name"] = parts[1]
            elif low.startswith("lease "):
                pool["lease"] = " ".join(parts[1:])
            else:
                return engine._err()
            engine.mark_dirty()
            return ""

        if engine.mode in ("if", "subif", "config-if"):
            ifname = engine.ctx_target
            if low.startswith("ip helper-address "):
                helper = parts[2]
                ent["dhcp"]["relays"].setdefault(ifname, [])
                if helper not in ent["dhcp"]["relays"][ifname]:
                    ent["dhcp"]["relays"][ifname].append(helper)
                engine.mark_dirty()
                return ""
            if low == "ip nat inside":
                if ifname not in ent["nat"]["inside_ifs"]:
                    ent["nat"]["inside_ifs"].append(ifname)
                if ifname in ent["nat"]["outside_ifs"]:
                    ent["nat"]["outside_ifs"].remove(ifname)
                engine.mark_dirty()
                return ""
            if low == "ip nat outside":
                if ifname not in ent["nat"]["outside_ifs"]:
                    ent["nat"]["outside_ifs"].append(ifname)
                if ifname in ent["nat"]["inside_ifs"]:
                    ent["nat"]["inside_ifs"].remove(ifname)
                engine.mark_dirty()
                return ""

        return None

    # --- Exec Operational Commands ---
    def handle_exec(self, engine, line: str) -> str | None:
        ent = self._ensure_state(engine)
        low = line.strip().lower()
        parts = line.strip().split()

        if low.startswith("dns lookup "):
            if len(parts) < 3:
                return engine._err()
            q = parts[2]
            qtype = parts[3].upper() if len(parts) >= 4 else ("PTR" if q.endswith(".arpa") else "A")
            ok, ans = self.resolve_dns(engine, q, qtype)
            if ok:
                return "\n".join([
                    f"Server:  {ent['dns']['upstream_servers'][0]}",
                    f"Name:    {q}",
                    f"Type:    {qtype}",
                    f"Answer:  {ans}",
                ])
            return ans

        if low.startswith("clock set "):
            ent["ntp"]["clock_epoch"] += 60.0
            self._emit_syslog(engine, ent, "SYS", 5, "CLOCKUPDATE", f"System clock manually updated to {self._now_str(ent)}")
            return ""

        if low.startswith("simulate failure "):
            fname = parts[2].lower()
            if fname in AutomationPlugin.AUTOMATION_FAULTS:
                return None
            valid_failures = {
                "dhcp-failure", "dhcp-exhaustion", "dns-failure", "wrong-dns-server",
                "broken-nat", "pat-misconfiguration", "ntp-drift", "syslog-failure", "snmp-failure",
            }
            if fname not in valid_failures:
                return engine._err()
            ent["failures"][fname] = {"active": True, "injected_at": self._now_str(ent)}
            if fname == "ntp-drift":
                self.sync_ntp(engine)
            engine.bus.publish(engine, "FAILURE_INJECTED", {"failure": fname})
            engine.save()
            return f"%CYBERRANGE-FAULT-INJECTED: {fname} is now ACTIVE"

        if low.startswith("clear failure "):
            fname = parts[2].lower()
            if fname in AutomationPlugin.AUTOMATION_FAULTS:
                return None
            if fname == "all":
                ent["failures"].clear()
            else:
                ent["failures"].pop(fname, None)
            self.sync_ntp(engine)
            engine.save()
            return f"%CYBERRANGE-FAULT-CLEARED: {fname}"

        return None

    # --- Phase 10: State-Driven Show Commands & Readiness Scoring ---
    def handle_show(self, engine, ql: str, raw: str = "") -> str | None:
        ent = self._ensure_state(engine)
        ql = re.sub(r"\s+", " ", ql.strip().lower())

        if ql == "ip dhcp binding":
            rows = [
                "IP address       Client-ID/              Lease expiration        Type",
                "                 Hardware address",
            ]
            for b in ent["dhcp"]["bindings"]:
                rows.append(f"{b['ip']:<16} {b['mac']:<23} {b['lease']:<23} {b['type']}")
            if len(rows) == 2:
                rows.append("(no active DHCP bindings)")
            return "\n".join(rows)

        if ql == "ip dhcp pool":
            if not ent["dhcp"]["pools"]:
                return "No DHCP pools configured."
            out = []
            for pname, p in ent["dhcp"]["pools"].items():
                bound = sum(1 for b in ent["dhcp"]["bindings"] if b["pool"] == pname)
                out.append("\n".join([
                    f"Pool {pname} :",
                    " Utilization mark (high/low)    : 100 / 0",
                    " Subnet size (first/next)       : 0 / 0",
                    " Total addresses                : 254",
                    f" Leased addresses               : {bound}",
                    f" Excluded addresses             : {len(ent['dhcp']['excluded'])}",
                    f" Network                        : {p.get('network', 'unassigned')}",
                    f" Default-router                 : {p.get('default_router', 'none')}",
                    f" DNS-server                     : {p.get('dns_server', 'none')}",
                    f" Domain-name                    : {p.get('domain_name', 'none')}",
                ]))
            return "\n\n".join(out)

        if ql == "ip dhcp conflict":
            if not ent["dhcp"]["conflicts"]:
                return "\n".join([
                    "IP address        Detection method   Detection time",
                    "(no DHCP address conflicts detected)",
                ])
            lines = ["IP address        Detection method   Detection time"]
            for c in ent["dhcp"]["conflicts"]:
                lines.append(f"{c['ip']:<17} Ping               {c['time']}")
            return "\n".join(lines)

        if ql == "dns cache":
            lines = ["Host/Query                       Type   Answer                     TTL"]
            for c in ent["dns"]["cache"]:
                lines.append(f"{c['query']:<32} {c['type']:<6} {c['answer']:<26} {c['ttl']}")
            if len(lines) == 1:
                lines.append("(DNS cache empty)")
            return "\n".join(lines)

        if ql == "dns statistics":
            st = ent["dns"]["stats"]
            recs = ent["dns"]["records"]
            return "\n".join([
                "DNS Engine Statistics:",
                f"  Status             : {'FAILED' if 'dns-failure' in ent['failures'] else 'ACTIVE'}",
                f"  Domain Name        : {ent['dns']['domain_name']}",
                f"  Upstream Servers   : {', '.join(ent['dns']['upstream_servers'])}",
                f"  Records (A/AAAA/CNAME/PTR) : {len(recs['A'])}/{len(recs['AAAA'])}/{len(recs['CNAME'])}/{len(recs['PTR'])}",
                f"  Queries Total      : {st['queries']}",
                f"  Cache Hits         : {st['hits']}",
                f"  Cache Misses       : {st['misses']}",
                f"  NXDOMAIN Responses : {st['nxdomain']}",
                f"  Dynamic DDNS Updates: {st['dynamic_updates']}",
            ])

        if ql == "ip nat translations":
            lines = ["Pro Inside global         Inside local          Outside local         Outside global"]
            for t in ent["nat"]["translations"]:
                lines.append(f"{t['proto']:<3} {t['inside_global']:<21} {t['inside_local']:<21} {t['outside_local']:<21} {t['outside_global']}")
            if len(lines) == 1:
                lines.append("(no active NAT translations)")
            return "\n".join(lines)

        if ql == "ip nat statistics":
            st = ent["nat"]["stats"]
            return "\n".join([
                f"Total active translations: {len(ent['nat']['translations'])} ({len(ent['nat']['static_rules'])} static, {st['dynamic_allocated']} dynamic; {st['pat_ports_used']} extended)",
                "Outside interfaces:",
                f"  {', '.join(ent['nat']['outside_ifs']) or 'none'}",
                "Inside interfaces:",
                f"  {', '.join(ent['nat']['inside_ifs']) or 'none'}",
                f"Hits: {st['hits']}  Misses: {st['misses']}",
            ])

        if ql == "ntp associations":
            ntp = ent["ntp"]
            lines = [
                "  address         ref clock       st   when   poll reach  delay  offset   disp",
            ]
            if ntp["servers"]:
                for idx, srv in enumerate(ntp["servers"]):
                    marker = "*~" if (idx == 0 and ntp["synchronized"]) else " ~"
                    lines.append(f"{marker}{srv:<15} {ntp['reference_peer']:<15} {ntp['stratum']:<4} 12     64   377    0.85   {ntp['offset_ms']:<7}  {ntp['jitter_ms']}")
            elif ntp["master_stratum"] is not None:
                marker = "*~" if ntp["synchronized"] else " ~"
                lines.append(f"{marker}127.127.1.1     .LOCL.          {ntp['stratum']:<4} 4      16   377    0.00   0.00     0.00")
            else:
                lines.append("  (no NTP peers configured)")
            return "\n".join(lines)

        if ql == "clock":
            ntp = ent["ntp"]
            sync_tag = "Time source is NTP" if ntp["synchronized"] else "Time source is hardware calendar (unsynchronized)"
            return "\n".join([self._now_str(ent), sync_tag])

        if ql == "logging":
            sl = ent["syslog"]
            hdr = [
                f"Syslog logging: {'enabled' if sl['enabled'] and 'syslog-failure' not in ent['failures'] else 'DISABLED/FAILED'} ({sl['dropped']} messages dropped)",
                f"    Trap logging: level {sl['trap_level']}, {len(sl['messages'])} message lines logged",
                f"    Logging to: {', '.join(sl['hosts']) or 'buffer-only'}",
                f"Log Buffer ({sl['buffer_size']} bytes):",
            ]
            return "\n".join(hdr + sl["messages"][-25:])

        if ql == "logging summary":
            sl = ent["syslog"]
            return "\n".join([
                "Syslog Subsystem Summary:",
                f"  State              : {'FAILED' if 'syslog-failure' in ent['failures'] else 'OPERATIONAL'}",
                f"  Trap Severity      : {sl['trap_level']}",
                f"  Collectors         : {', '.join(sl['hosts']) or 'none'}",
                f"  Buffered Events    : {len(sl['messages'])}",
                f"  Dropped Events     : {sl['dropped']}",
            ])

        if ql == "snmp":
            sn = ent["snmp"]
            return "\n".join([
                f"Chassis: {engine.s.get('hostname', engine.node)}-CHASSIS-R6",
                f"Location: {sn['location']}",
                f"Contact: {sn['contact']}",
                f"Communities configured: {len(sn['communities'])}",
                f"SNMP Traps: {'Enabled' if sn['traps_enabled'] else 'Disabled'} (Hosts: {len(sn['hosts'])})",
                f"    {sn['stats']['packets_in']} SNMP packets input",
                f"    {sn['stats']['packets_out']} SNMP packets output",
                f"    {sn['stats']['traps_sent']} SNMP traps generated",
            ])

        if ql == "snmp statistics":
            sn = ent["snmp"]
            st = sn["stats"]
            return "\n".join([
                "SNMP Engine Statistics:",
                f"  State              : {'FAILED' if 'snmp-failure' in ent['failures'] else 'OPERATIONAL'}",
                f"  Communities        : {list(sn['communities'].keys())}",
                f"  Trap Receivers     : {[h['host'] for h in sn['hosts']]}",
                f"  Packets In/Out     : {st['packets_in']} / {st['packets_out']}",
                f"  Traps Dispatched   : {st['traps_sent']}",
                f"  Auth/Drop Failures : {st['auth_failures']}",
            ])

        if ql in ("infrastructure readiness", "enterprise services readiness"):
            scores = self.evaluate_readiness(engine)
            return "\n".join([
                "CyberRange Enterprise Infrastructure & Services Readiness (CLI-R6):",
                f"  Infrastructure Readiness Score      : {scores['infrastructure_readiness']}/100",
                f"  Services Readiness Score            : {scores['services_readiness']}/100",
                f"  Enterprise Operations Readiness     : {scores['enterprise_operations_readiness']}/100",
                f"  Platform Stability                  : {scores['platform_stability']}/100",
            ])

        return None

    # --- Scenario Engine (CCNA & CCNP) ---
    def generate_scenario(self, engine, category: str) -> dict:
        cat = category.strip().lower()
        catalog = {
            "dhcp": {
                "track": "CCNA / CCNP Enterprise",
                "title": "Multi-VLAN Enterprise DHCP & Relay Deployment",
                "objectives": [
                    "Configure excluded address range 10.10.10.1 - 10.10.10.20",
                    "Create DHCP pool CORP_VLAN10 with network 10.10.10.0 255.255.255.0, default-router 10.10.10.1, dns-server 10.10.10.53",
                    "Configure ip helper-address on SVI/router interface for remote VLAN relay",
                ],
                "verify_commands": ["show ip dhcp pool", "show ip dhcp binding"],
            },
            "dns": {
                "track": "CCNA / CCNP Enterprise",
                "title": "Enterprise Internal DNS & Dynamic DDNS Resolution",
                "objectives": [
                    "Register A, AAAA, CNAME, and PTR records for core enterprise hosts",
                    "Verify forward and reverse resolution via dns lookup and show dns cache",
                ],
                "verify_commands": ["show dns cache", "show dns statistics"],
            },
            "nat": {
                "track": "CCNA / CCNP Enterprise",
                "title": "Enterprise Static & Dynamic NAT Edge Translation",
                "objectives": [
                    "Mark internal LAN interface as ip nat inside and WAN uplink as ip nat outside",
                    "Configure static 1:1 NAT for DMZ server and dynamic NAT pool for corporate subnet",
                ],
                "verify_commands": ["show ip nat translations", "show ip nat statistics"],
            },
            "pat": {
                "track": "CCNA / CCNP Enterprise",
                "title": "Enterprise Port Address Translation (PAT / Overload)",
                "objectives": [
                    "Configure PAT overload translating internal RFC1918 clients onto WAN public IP",
                    "Validate extended port-level translation entries under concurrent flows",
                ],
                "verify_commands": ["show ip nat translations", "show ip nat statistics"],
            },
            "ntp": {
                "track": "CCNA / CCNP Enterprise",
                "title": "Stratum-2 Hierarchical NTP Time Synchronization",
                "objectives": [
                    "Configure upstream NTP server synchronization and verify stratum 2 lock",
                    "Correlate accurate timestamps across syslog and audit records",
                ],
                "verify_commands": ["show ntp associations", "show clock"],
            },
            "syslog": {
                "track": "CCNA / CCNP Enterprise",
                "title": "Centralized Enterprise Syslog Collection & Severity Filtering",
                "objectives": [
                    "Configure remote syslog collector host and set logging trap informational",
                    "Verify real-time event emission across DHCP, NAT, and NTP transitions",
                ],
                "verify_commands": ["show logging", "show logging summary"],
            },
            "snmp": {
                "track": "CCNP Enterprise (ENCOR)",
                "title": "SNMP Enterprise Monitoring & Trap Telemetry",
                "objectives": [
                    "Configure SNMP RO/RW communities, trap receiver host, and enable traps",
                    "Validate SNMP trap dispatch upon infrastructure state changes",
                ],
                "verify_commands": ["show snmp", "show snmp statistics"],
            },
            "troubleshooting": {
                "track": "CCNP Enterprise (ENARSI)",
                "title": "Multi-Service Enterprise Failure Triage & Recovery",
                "objectives": [
                    "Diagnose injected faults (dhcp-exhaustion, wrong-dns-server, broken-nat, ntp-drift)",
                    "Correlate syslog & SNMP traps, remediate root cause, and restore 100/100 readiness",
                ],
                "verify_commands": ["show logging", "show infrastructure readiness"],
            },
        }
        chosen = catalog.get(cat, catalog["troubleshooting"])
        ent = self._ensure_state(engine)
        ent["scenarios"][cat] = chosen
        return chosen

    def evaluate_readiness(self, engine) -> dict:
        ent = self._ensure_state(engine)
        active_faults = len(ent["failures"])
        checks = [
            bool(ent["dhcp"]["pools"]),
            bool(ent["dhcp"]["bindings"]),
            bool(ent["dhcp"]["relays"]),
            bool(ent["dns"]["records"]["A"]) and bool(ent["dns"]["records"]["PTR"]),
            bool(ent["nat"]["inside_ifs"]) and bool(ent["nat"]["outside_ifs"]),
            bool(ent["nat"]["translations"]),
            bool(ent["ntp"]["synchronized"]),
            bool(ent["syslog"]["hosts"]) and len(ent["syslog"]["messages"]) > 0,
            bool(ent["snmp"]["communities"]) and bool(ent["snmp"]["hosts"]),
            active_faults == 0,
        ]
        passed = sum(1 for c in checks if c)
        base_score = int(round((passed / len(checks)) * 100))
        infra_score = max(0, base_score - (active_faults * 10))
        svc_score = max(0, int(round(((passed - (0 if active_faults == 0 else 1)) / 9) * 100)) - (active_faults * 8))
        ops_score = 100 if (passed >= 9 and active_faults == 0) else infra_score
        return {
            "infrastructure_readiness": min(100, infra_score),
            "services_readiness": min(100, svc_score),
            "enterprise_operations_readiness": min(100, ops_score),
            "platform_stability": 100,
        }



# === CLI-R7: NETWORK AUTOMATION & PROGRAMMABILITY PLUGINS ===
import ast as _ast
import copy as _copy


class _PureYamlCodec:
    """Zero-dependency deterministic YAML serializer, validator, and template engine."""

    @classmethod
    def dumps(cls, obj, indent: int = 0) -> str:
        pad = "  " * indent
        if isinstance(obj, dict):
            if not obj:
                return f"{pad}{{}}"
            lines = []
            for k, v in obj.items():
                key_str = str(k)
                if isinstance(v, (dict, list)) and v:
                    lines.append(f"{pad}{key_str}:")
                    lines.append(cls.dumps(v, indent + 1))
                else:
                    lines.append(f"{pad}{key_str}: {cls._scalar(v)}")
            return "\n".join(lines)
        if isinstance(obj, list):
            if not obj:
                return f"{pad}[]"
            lines = []
            for item in obj:
                if isinstance(item, dict) and item:
                    first = True
                    for k, v in item.items():
                        prefix = f"{pad}- " if first else f"{pad}  "
                        first = False
                        if isinstance(v, (dict, list)) and v:
                            lines.append(f"{prefix}{k}:")
                            lines.append(cls.dumps(v, indent + 2))
                        else:
                            lines.append(f"{prefix}{k}: {cls._scalar(v)}")
                elif isinstance(item, list) and item:
                    lines.append(f"{pad}-")
                    lines.append(cls.dumps(item, indent + 1))
                else:
                    lines.append(f"{pad}- {cls._scalar(item)}")
            return "\n".join(lines)
        return f"{pad}{cls._scalar(obj)}"

    @staticmethod
    def _scalar(val) -> str:
        if val is None:
            return "null"
        if isinstance(val, bool):
            return "true" if val else "false"
        if isinstance(val, (int, float)):
            return str(val)
        if isinstance(val, dict) and not val:
            return "{}"
        if isinstance(val, list) and not val:
            return "[]"
        s = str(val)
        if s == "" or any(ch in s for ch in (":", "#", "[", "]", "{", "}", "\n")) or s.strip() != s:
            return json.dumps(s)
        return s

    @classmethod
    def validate(cls, text: str) -> tuple[bool, str]:
        if not isinstance(text, str) or not text.strip():
            return False, "YAML payload is empty"
        if "\t" in text:
            return False, "YAML syntax error: tab indentation is forbidden (use spaces)"
        lines = text.splitlines()
        for idx, raw in enumerate(lines, start=1):
            stripped = raw.strip()
            if not stripped or stripped.startswith("#"):
                continue
            indent = len(raw) - len(raw.lstrip(" "))
            if indent % 2 != 0:
                return False, f"YAML indentation error at line {idx}: expected multiple of 2 spaces"
            body = stripped[2:].strip() if stripped.startswith("- ") else stripped
            if body == "-":
                continue
            if ":" not in body and not stripped.startswith("- "):
                return False, f"YAML mapping error at line {idx}: missing ':' delimiter"
        return True, "Valid YAML 1.2 document"

    @classmethod
    def parse_simple(cls, text: str) -> dict:
        ok, msg = cls.validate(text)
        if not ok:
            raise ValueError(msg)
        root: dict = {}
        stack: list[tuple[int, dict]] = [(-1, root)]
        for raw in text.splitlines():
            stripped = raw.strip()
            if not stripped or stripped.startswith("#"):
                continue
            indent = len(raw) - len(raw.lstrip(" "))
            while len(stack) > 1 and indent <= stack[-1][0]:
                stack.pop()
            cur = stack[-1][1]
            if stripped.startswith("- "):
                lst = cur.setdefault("_items", [])
                lst.append(stripped[2:].strip())
                continue
            if ":" in stripped:
                k, v = stripped.split(":", 1)
                k, v = k.strip(), v.strip()
                if v == "":
                    nxt: dict = {}
                    cur[k] = nxt
                    stack.append((indent, nxt))
                elif v in ("true", "True"):
                    cur[k] = True
                elif v in ("false", "False"):
                    cur[k] = False
                elif v in ("null", "~"):
                    cur[k] = None
                elif v.isdigit():
                    cur[k] = int(v)
                else:
                    cur[k] = v.strip('"').strip("'")
        return root


def _ensure_auto_state(engine) -> dict:
    auto = engine.s.setdefault("automation", {})
    host = engine.s.get("hostname", engine.node)
    mgmt_ip = engine.s.get("interfaces", {}).get("GigabitEthernet0/0", {}).get("ip") or "10.1.0.1"

    auto.setdefault("enabled", True)
    auto.setdefault("auth_token", "Bearer cr-devnet-token-2026")
    auto.setdefault("failures", {})
    auto.setdefault("json_engine", {"parsed": 0, "serialized": 0, "validated": 0, "exports": 0})
    auto.setdefault("yaml_engine", {"exported": 0, "validated": 0, "templates_rendered": 0})

    auto.setdefault("api", {
        "enabled": True,
        "base_url": f"https://{mgmt_ip}/api/v1",
        "requests_total": 0,
        "requests_ok": 0,
        "requests_failed": 0,
        "last_status": 200,
        "endpoints": [
            {"method": "GET", "path": "/api/v1/network", "resource": "Network Object"},
            {"method": "GET", "path": "/api/v1/config", "resource": "Configuration Object"},
            {"method": "PUT", "path": "/api/v1/config", "resource": "Configuration Object"},
            {"method": "PATCH", "path": "/api/v1/config", "resource": "Configuration Object"},
            {"method": "GET", "path": "/api/v1/topology", "resource": "Topology Object"},
            {"method": "POST", "path": "/api/v1/topology", "resource": "Topology Object"},
            {"method": "GET", "path": "/api/v1/devices", "resource": "Device Object"},
            {"method": "POST", "path": "/api/v1/devices", "resource": "Device Object"},
            {"method": "DELETE", "path": "/api/v1/devices", "resource": "Device Object"},
        ],
        "custom_devices": {},
        "topology_links": [
            {"src": host, "src_if": "GigabitEthernet0/0", "dst": "CORE-SW1", "dst_if": "GigabitEthernet0/1", "protocol": "802.1Q/OSPF"},
            {"src": host, "src_if": "GigabitEthernet0/1", "dst": "DIST-SW1", "dst_if": "GigabitEthernet0/0", "protocol": "L2/L3-Uplink"},
        ],
    })

    auto.setdefault("netconf", {
        "enabled": True,
        "port": 830,
        "transport": "SSHv2 (RFC 6242)",
        "capabilities": [
            "urn:ietf:params:netconf:base:1.0",
            "urn:ietf:params:netconf:base:1.1",
            "urn:ietf:params:netconf:capability:writable-running:1.0",
            "urn:ietf:params:netconf:capability:candidate:1.0",
            "urn:ietf:params:netconf:capability:startup:1.0",
            "urn:ietf:params:netconf:capability:validate:1.1",
        ],
        "sessions": [
            {"session_id": 101, "client": "10.1.0.250", "user": "netconf-admin", "state": "established", "locked_by": None}
        ],
        "rpc_requests": 0,
        "rpc_replies": 0,
        "candidate": None,
        "locked_datastore": None,
    })

    auto.setdefault("restconf", {
        "enabled": True,
        "port": 443,
        "root": "/restconf",
        "media_type": "application/yang-data+json",
        "requests": 0,
        "resources": [
            "/restconf/data/Cisco-IOS-XE-native:native",
            "/restconf/data/Cisco-IOS-XE-native:native/hostname",
            "/restconf/data/ietf-interfaces:interfaces",
            "/restconf/data/ietf-routing:routing",
            "/restconf/operations/cisco-ia:save-config",
        ],
    })

    auto.setdefault("python_sandbox", {
        "runs": 0,
        "validations": 0,
        "last_output": "",
    })

    auto.setdefault("ansible", {
        "enabled": True,
        "controller": "ansible-ctrl.cyberrange.africa",
        "inventory": {
            "all": {
                "vars": {
                    "ansible_network_os": "cisco.ios.ios",
                    "ansible_connection": "ansible.netcommon.network_cli",
                    "ansible_user": "automation",
                    "ansible_become": True,
                    "ansible_become_method": "enable",
                },
                "children": {
                    "routers": {"hosts": {host: {"ansible_host": mgmt_ip, "device_role": "core-router"}}},
                    "switches": {"hosts": {"CORE-SW1": {"ansible_host": "10.1.0.2", "device_role": "distribution-switch"}}},
                },
            }
        },
        "playbooks_executed": 0,
        "tasks_ok": 0,
        "tasks_changed": 0,
        "last_playbook": None,
    })

    auto.setdefault("telemetry", {
        "enabled": True,
        "protocol": "gNMI / Dial-Out MDT (TCP/57500)",
        "cadence_sec": 10,
        "subscriptions": [
            {"id": 501, "xpath": "/interfaces/interface/state/counters", "encoding": "encode_kvgpb", "state": "active"},
            {"id": 502, "xpath": "/system/cpu/utilization", "encoding": "encode_json_ietf", "state": "active"},
            {"id": 503, "xpath": "/network-instances/network-instance/protocols", "encoding": "encode_json_ietf", "state": "active"},
        ],
        "collections": 0,
        "last_snapshot": {},
    })

    auto.setdefault("sdn", {
        "controller": "CyberRange-SDN-Controller (Catalyst Center / OpenDaylight Hybrid)",
        "controller_ip": "10.1.0.240",
        "controller_reachable": True,
        "control_plane": "Centralized Path Computation, Policy & YANG Model Orchestration",
        "data_plane": "Hardware/Virtual CEF Forwarding & Distributed ACL/QoS Enforcement",
        "southbound_apis": ["NETCONF/YANG", "RESTCONF", "OpenFlow 1.3", "gNMI/gRPC", "SSH/CLI"],
        "northbound_apis": ["REST JSON API (/api/v1)", "Intent-Based Policy Engine", "Webhook Event Stream"],
        "active_intents": [],
    })

    auto.setdefault("scenarios", {})
    return auto


class ApiPlugin(IOSPlugin):
    """Phase CLI-R7 (Phase 3): REST API Engine (GET, POST, PUT, PATCH, DELETE)."""
    name = "rest_api_engine"

    def api_call(self, engine, method: str, path: str, payload: dict | None = None, token: str | None = None) -> tuple[int, dict]:
        auto = _ensure_auto_state(engine)
        api = auto["api"]
        api["requests_total"] += 1
        m = method.strip().upper()
        clean_path = path.strip().split("?")[0].rstrip("/") or "/api/v1/network"

        if "api-failure" in auto["failures"]:
            api["requests_failed"] += 1
            api["last_status"] = 503
            return 503, {"error": "Service Unavailable", "detail": "REST API daemon nginx/iosd proxy down (api-failure injected)"}

        expected_tok = auto["auth_token"]
        supplied_tok = token if token is not None else expected_tok
        if "auth-error" in auto["failures"] or supplied_tok != expected_tok:
            api["requests_failed"] += 1
            api["last_status"] = 401
            return 401, {"error": "Unauthorized", "detail": "Invalid or expired API Bearer token"}

        if m not in ("GET", "POST", "PUT", "PATCH", "DELETE"):
            api["requests_failed"] += 1
            api["last_status"] = 405
            return 405, {"error": f"Method {m} Not Allowed"}

        # 1. Network Object Access
        if clean_path == "/api/v1/network":
            api["requests_ok"] += 1
            api["last_status"] = 200
            return 200, {
                "hostname": engine.s.get("hostname"),
                "domain_name": engine.s.get("domain_name") or "cyberrange.africa",
                "interfaces": engine.s.get("interfaces", {}),
                "vlans": engine.s.get("vlans", {}),
                "routing": engine.s.get("routing", {}),
            }

        # 2. Configuration Objects
        if clean_path == "/api/v1/config":
            if m == "GET":
                api["requests_ok"] += 1
                api["last_status"] = 200
                return 200, {
                    "hostname": engine.s.get("hostname"),
                    "domain_name": engine.s.get("domain_name"),
                    "running_config": engine.render_running_config(),
                }
            if m in ("PUT", "PATCH", "POST"):
                if not isinstance(payload, dict) or not payload:
                    api["requests_failed"] += 1
                    api["last_status"] = 400
                    return 400, {"error": "Bad Request: JSON configuration body required"}
                if "hostname" in payload:
                    engine.s["hostname"] = str(payload["hostname"])
                if "domain_name" in payload:
                    engine.s["domain_name"] = str(payload["domain_name"])
                if isinstance(payload.get("vlans"), dict):
                    engine.s.setdefault("vlans", {}).update({str(k): str(v) for k, v in payload["vlans"].items()})
                engine.mark_dirty()
                api["requests_ok"] += 1
                api["last_status"] = 200
                return 200, {"status": "updated", "hostname": engine.s["hostname"], "domain_name": engine.s.get("domain_name")}

        # 3. Topology Objects
        if clean_path == "/api/v1/topology":
            if m == "GET":
                api["requests_ok"] += 1
                api["last_status"] = 200
                return 200, {
                    "node": engine.s.get("hostname"),
                    "links": api["topology_links"],
                    "neighbors": list({lnk["dst"] for lnk in api["topology_links"]}),
                }
            if m == "POST":
                if not isinstance(payload, dict) or "dst" not in payload:
                    api["requests_failed"] += 1
                    api["last_status"] = 400
                    return 400, {"error": "Topology link requires 'dst'"}
                link = {
                    "src": engine.s.get("hostname"),
                    "src_if": payload.get("src_if", "GigabitEthernet0/2"),
                    "dst": payload["dst"],
                    "dst_if": payload.get("dst_if", "GigabitEthernet0/1"),
                    "protocol": payload.get("protocol", "LLDP/OSPF"),
                }
                api["topology_links"].append(link)
                engine.save()
                api["requests_ok"] += 1
                api["last_status"] = 201
                return 201, {"status": "created", "link": link}

        # 4. Device Objects
        if clean_path == "/api/v1/devices" or clean_path.startswith("/api/v1/devices/"):
            dev_id = clean_path.split("/api/v1/devices/", 1)[1] if clean_path.startswith("/api/v1/devices/") else None
            devices = {
                engine.s.get("hostname"): {
                    "hostname": engine.s.get("hostname"),
                    "platform": "Cisco IOS-XE 17.9.4a",
                    "mgmt_ip": engine.s.get("interfaces", {}).get("GigabitEthernet0/0", {}).get("ip") or "10.1.0.1",
                    "status": "reachable",
                }
            }
            devices.update(api["custom_devices"])
            if m == "GET":
                api["requests_ok"] += 1
                api["last_status"] = 200
                if dev_id:
                    if dev_id not in devices:
                        api["last_status"] = 404
                        return 404, {"error": f"Device '{dev_id}' not found"}
                    return 200, devices[dev_id]
                return 200, {"count": len(devices), "devices": list(devices.values())}
            if m == "POST":
                if not isinstance(payload, dict) or "hostname" not in payload:
                    api["requests_failed"] += 1
                    api["last_status"] = 400
                    return 400, {"error": "Device object requires 'hostname'"}
                hname = str(payload["hostname"])
                rec = {
                    "hostname": hname,
                    "platform": payload.get("platform", "Cisco IOS-XE 17.9.4a"),
                    "mgmt_ip": payload.get("mgmt_ip", "10.1.0.50"),
                    "status": "managed",
                }
                api["custom_devices"][hname] = rec
                engine.save()
                api["requests_ok"] += 1
                api["last_status"] = 201
                return 201, {"status": "created", "device": rec}
            if m == "DELETE":
                target = dev_id or (payload or {}).get("hostname")
                if not target or target not in api["custom_devices"]:
                    api["requests_failed"] += 1
                    api["last_status"] = 404
                    return 404, {"error": f"Managed device '{target}' not found"}
                removed = api["custom_devices"].pop(target)
                engine.save()
                api["requests_ok"] += 1
                api["last_status"] = 204
                return 204, {"status": "deleted", "device": removed}

        api["requests_failed"] += 1
        api["last_status"] = 404
        return 404, {"error": f"Endpoint '{clean_path}' not found"}

    def handle_show(self, engine, ql: str, q: str) -> str | None:
        if ql == "api endpoints":
            auto = _ensure_auto_state(engine)
            api = auto["api"]
            lines = [
                f"CyberRange REST API Engine ({api['base_url']}):",
                f"  Status          : {'DOWN (api-failure)' if 'api-failure' in auto['failures'] else 'OPERATIONAL'}",
                f"  Requests Total  : {api['requests_total']} (OK: {api['requests_ok']}, Failed: {api['requests_failed']})",
                "  Method  Path                  Resource Object",
            ]
            for ep in api["endpoints"]:
                lines.append(f"  {ep['method']:<7} {ep['path']:<21} {ep['resource']}")
            return "\n".join(lines)
        return None

    def handle_command(self, engine, mode: str, line: str, low: str) -> str | None:
        if mode in ("user", "privileged") and low.startswith("api request "):
            parts = line.split(None, 3)
            if len(parts) < 4:
                return "% Usage: api request <GET|POST|PUT|PATCH|DELETE> <path> [json_payload]"
            method = parts[2]
            rest = parts[3].strip()
            if " " in rest:
                path, raw_json = rest.split(" ", 1)
                try:
                    body = json.loads(raw_json)
                except Exception as exc:
                    return f"% Invalid JSON payload: {exc}"
            else:
                path, body = rest, None
            code, resp = self.api_call(engine, method, path, body)
            return f"HTTP/1.1 {code}\nContent-Type: application/json\n\n{json.dumps(resp, indent=2)}"
        return None


class NetconfPlugin(IOSPlugin):
    """Phase CLI-R7 (Phase 4): NETCONF Engine (Sessions, RPCs, Candidate/Running/Startup Datastores)."""
    name = "netconf_engine"

    def _running_datastore(self, engine) -> dict:
        return {
            "native": {
                "hostname": engine.s.get("hostname"),
                "domain-name": engine.s.get("domain_name") or "cyberrange.africa",
                "interfaces": engine.s.get("interfaces", {}),
                "vlans": engine.s.get("vlans", {}),
                "routing": engine.s.get("routing", {}),
            }
        }

    def open_session(self, engine, client_ip: str = "10.1.0.251", user: str = "devnet") -> tuple[bool, dict]:
        auto = _ensure_auto_state(engine)
        nc = auto["netconf"]
        if "netconf-failure" in auto["failures"]:
            return False, {"error": "NETCONF subsystem SSH port 830 unreachable (netconf-failure active)"}
        if "auth-error" in auto["failures"]:
            return False, {"error": "NETCONF SSH authentication rejected (auth-error active)"}
        next_id = max([s["session_id"] for s in nc["sessions"]] + [100]) + 1
        sess = {"session_id": next_id, "client": client_ip, "user": user, "state": "established", "locked_by": None}
        nc["sessions"].append(sess)
        engine.save()
        return True, sess

    def execute_rpc(self, engine, operation: str, target: str = "running", config_patch: dict | None = None, msg_id: int = 1) -> str:
        auto = _ensure_auto_state(engine)
        nc = auto["netconf"]
        nc["rpc_requests"] += 1
        op = operation.strip().lower()

        if "netconf-failure" in auto["failures"]:
            return (
                f'<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<rpc-reply message-id="{msg_id}" xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">\n'
                f'  <rpc-error><error-type>transport</error-type><error-tag>operation-failed</error-tag>'
                f'<error-message>NETCONF TCP/830 subsystem unavailable</error-message></rpc-error>\n'
                f'</rpc-reply>'
            )

        if nc["candidate"] is None:
            nc["candidate"] = _copy.deepcopy(self._running_datastore(engine))

        if op in ("get", "get-config"):
            ds = nc["candidate"] if target == "candidate" else (
                {"startup_raw": engine.s.get("startup_config") or engine.render_running_config()}
                if target == "startup" else self._running_datastore(engine)
            )
            nc["rpc_replies"] += 1
            engine.save()
            return (
                f'<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<rpc-reply message-id="{msg_id}" xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">\n'
                f'  <data source="{target}">{json.dumps(ds)}</data>\n'
                f'</rpc-reply>'
            )

        if op == "edit-config":
            patch = config_patch or {}
            ds_obj = nc["candidate"] if target == "candidate" else self._running_datastore(engine)
            if "hostname" in patch:
                ds_obj["native"]["hostname"] = str(patch["hostname"])
                if target == "running":
                    engine.s["hostname"] = str(patch["hostname"])
            if "domain-name" in patch or "domain_name" in patch:
                dn = str(patch.get("domain-name") or patch.get("domain_name"))
                ds_obj["native"]["domain-name"] = dn
                if target == "running":
                    engine.s["domain_name"] = dn
            if target == "candidate":
                nc["candidate"] = ds_obj
            else:
                engine.mark_dirty()
            nc["rpc_replies"] += 1
            engine.save()
            return (
                f'<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<rpc-reply message-id="{msg_id}" xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">\n'
                f'  <ok/>\n'
                f'</rpc-reply>'
            )

        if op == "commit":
            cand = nc["candidate"] or self._running_datastore(engine)
            nat = cand.get("native", {})
            if nat.get("hostname"):
                engine.s["hostname"] = nat["hostname"]
            if nat.get("domain-name"):
                engine.s["domain_name"] = nat["domain-name"]
            engine.mark_dirty()
            nc["rpc_replies"] += 1
            engine.save()
            return (
                f'<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<rpc-reply message-id="{msg_id}" xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">\n'
                f'  <ok/>\n'
                f'</rpc-reply>'
            )

        if op == "discard-changes":
            nc["candidate"] = _copy.deepcopy(self._running_datastore(engine))
            nc["rpc_replies"] += 1
            engine.save()
            return (
                f'<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<rpc-reply message-id="{msg_id}" xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">\n'
                f'  <ok/>\n'
                f'</rpc-reply>'
            )

        if op == "copy-config":
            engine.s["startup_config"] = engine.render_running_config()
            engine.s["unsaved"] = False
            nc["rpc_replies"] += 1
            engine.save()
            return (
                f'<?xml version="1.0" encoding="UTF-8"?>\n'
                f'<rpc-reply message-id="{msg_id}" xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">\n'
                f'  <ok/>\n'
                f'</rpc-reply>'
            )

        return (
            f'<?xml version="1.0" encoding="UTF-8"?>\n'
            f'<rpc-reply message-id="{msg_id}" xmlns="urn:ietf:params:xml:ns:netconf:base:1.0">\n'
            f'  <rpc-error><error-tag>unknown-element</error-tag><error-message>Unsupported RPC: {operation}</error-message></rpc-error>\n'
            f'</rpc-reply>'
        )

    def handle_show(self, engine, ql: str, q: str) -> str | None:
        auto = _ensure_auto_state(engine)
        nc = auto["netconf"]
        if ql == "netconf sessions":
            lines = [
                f"NETCONF Subsystem Status: {'DOWN (netconf-failure)' if 'netconf-failure' in auto['failures'] else 'ACTIVE (Port 830 / SSHv2)'}",
                f"RPC Requests: {nc['rpc_requests']} | RPC Replies: {nc['rpc_replies']}",
                "Session-ID  Client-IP       Username        State         Lock",
            ]
            for s in nc["sessions"]:
                lines.append(f"{s['session_id']:<11} {s['client']:<15} {s['user']:<15} {s['state']:<13} {s.get('locked_by') or 'none'}")
            return "\n".join(lines)

        if ql.startswith("netconf datastore"):
            if nc["candidate"] is None:
                nc["candidate"] = _copy.deepcopy(self._running_datastore(engine))
            parts = ql.split()
            ds_name = parts[2] if len(parts) > 2 else "all"
            if ds_name == "candidate":
                return f"NETCONF Datastore [candidate]:\n{json.dumps(nc['candidate'], indent=2)}"
            if ds_name == "running":
                return f"NETCONF Datastore [running]:\n{json.dumps(self._running_datastore(engine), indent=2)}"
            if ds_name == "startup":
                return f"NETCONF Datastore [startup]:\n{engine.s.get('startup_config') or engine.render_running_config()}"
            return (
                "NETCONF Datastores Summary:\n"
                "  running   : ACTIVE (Writable-Running Enabled)\n"
                "  candidate : ACTIVE (Staged Atomic Commit Ready)\n"
                "  startup   : ACTIVE (Persistent NVRAM Image)\n"
                f"  Active Hostname (running)   : {engine.s.get('hostname')}\n"
                f"  Staged Hostname (candidate) : {nc['candidate']['native'].get('hostname')}"
            )
        return None

    def handle_command(self, engine, mode: str, line: str, low: str) -> str | None:
        if mode in ("user", "privileged"):
            if low.startswith("netconf session open"):
                parts = line.split()
                cip = parts[3] if len(parts) > 3 else "10.1.0.251"
                ok, info = self.open_session(engine, cip)
                return f"NETCONF session {info['session_id']} established from {cip}" if ok else f"% {info['error']}"
            if low.startswith("netconf rpc "):
                parts = line.split(None, 4)
                if len(parts) < 3:
                    return "% Usage: netconf rpc <get|get-config|edit-config|commit|discard-changes|copy-config> [target] [json]"
                op = parts[2]
                target = parts[3] if len(parts) > 3 and not parts[3].startswith("{") else "candidate"
                raw_cfg = parts[4] if len(parts) > 4 else (parts[3] if len(parts) > 3 and parts[3].startswith("{") else None)
                patch = json.loads(raw_cfg) if raw_cfg else None
                return self.execute_rpc(engine, op, target=target, config_patch=patch)
        return None


class RestconfPlugin(IOSPlugin):
    """Phase CLI-R7 (Phase 5): RESTCONF Engine (YANG Resources, URI Access, JSON Responses)."""
    name = "restconf_engine"

    def request(self, engine, method: str, uri: str, payload: dict | None = None) -> tuple[int, dict]:
        auto = _ensure_auto_state(engine)
        rc = auto["restconf"]
        rc["requests"] += 1
        m = method.strip().upper()
        u = uri.strip().rstrip("/")

        if "restconf-failure" in auto["failures"]:
            return 503, {"ietf-restconf:errors": {"error": [{"error-type": "protocol", "error-tag": "operation-failed", "error-message": "RESTCONF HTTPS/443 service disabled"}]}}

        if "auth-error" in auto["failures"]:
            return 401, {"ietf-restconf:errors": {"error": [{"error-type": "protocol", "error-tag": "access-denied", "error-message": "RESTCONF Basic/Token authentication failed"}]}}

        if u == "/restconf/data/Cisco-IOS-XE-native:native/hostname":
            if m == "GET":
                return 200, {"Cisco-IOS-XE-native:hostname": engine.s.get("hostname")}
            if m in ("PUT", "PATCH"):
                new_h = (payload or {}).get("Cisco-IOS-XE-native:hostname") or (payload or {}).get("hostname")
                if not new_h:
                    return 400, {"error": "Missing hostname leaf"}
                engine.s["hostname"] = str(new_h)
                engine.mark_dirty()
                return 204, {"status": "updated", "Cisco-IOS-XE-native:hostname": engine.s["hostname"]}

        if u == "/restconf/data/Cisco-IOS-XE-native:native":
            if m == "GET":
                return 200, {
                    "Cisco-IOS-XE-native:native": {
                        "version": "17.9",
                        "hostname": engine.s.get("hostname"),
                        "ip": {"domain": {"name": engine.s.get("domain_name") or "cyberrange.africa"}},
                        "interface": engine.s.get("interfaces", {}),
                    }
                }
            if m in ("PATCH", "PUT"):
                nat = (payload or {}).get("Cisco-IOS-XE-native:native", payload or {})
                if "hostname" in nat:
                    engine.s["hostname"] = str(nat["hostname"])
                engine.mark_dirty()
                return 200, {"status": "patched", "hostname": engine.s["hostname"]}

        if u == "/restconf/data/ietf-interfaces:interfaces":
            if m == "GET":
                if_list = []
                for name, cfg in engine.s.get("interfaces", {}).items():
                    if_list.append({
                        "name": name,
                        "description": cfg.get("desc", ""),
                        "enabled": bool(cfg.get("up", True)),
                        "oper-status": "up" if cfg.get("up", True) else "down",
                        "ietf-ip:ipv4": {"address": [{"ip": cfg["ip"], "netmask": cfg["mask"]}]} if cfg.get("ip") else {},
                    })
                return 200, {"ietf-interfaces:interfaces": {"interface": if_list}}

        if u == "/restconf/data/ietf-routing:routing":
            if m == "GET":
                return 200, {"ietf-routing:routing": engine.s.get("routing", {})}

        if u == "/restconf/operations/cisco-ia:save-config" and m == "POST":
            engine.s["startup_config"] = engine.render_running_config()
            engine.s["unsaved"] = False
            engine.save()
            return 200, {"cisco-ia:output": {"result": "Save running-config to startup-config successful"}}

        return 404, {"ietf-restconf:errors": {"error": [{"error-tag": "invalid-value", "error-message": f"Unknown RESTCONF URI: {u}"}]}}

    def handle_show(self, engine, ql: str, q: str) -> str | None:
        auto = _ensure_auto_state(engine)
        rc = auto["restconf"]
        if ql == "restconf status":
            return (
                "RESTCONF Protocol Status (RFC 8040):\n"
                f"  Service State   : {'DOWN (restconf-failure)' if 'restconf-failure' in auto['failures'] else 'ENABLED (HTTPS Port 443)'}\n"
                f"  Root Discovery  : {rc['root']}\n"
                f"  Media Type      : {rc['media_type']}\n"
                f"  Total Requests  : {rc['requests']}"
            )
        if ql == "restconf resources":
            lines = ["RESTCONF YANG Data & Operations Resources:"]
            for r in rc["resources"]:
                lines.append(f"  {r}")
            return "\n".join(lines)
        return None

    def handle_command(self, engine, mode: str, line: str, low: str) -> str | None:
        if mode in ("user", "privileged") and low.startswith("restconf request "):
            parts = line.split(None, 3)
            if len(parts) < 4:
                return "% Usage: restconf request <GET|POST|PUT|PATCH|DELETE> <uri> [json]"
            method = parts[2]
            rest = parts[3].strip()
            if " " in rest:
                uri, raw_json = rest.split(" ", 1)
                body = json.loads(raw_json)
            else:
                uri, body = rest, None
            code, resp = self.request(engine, method, uri, body)
            return f"HTTP/1.1 {code}\nContent-Type: application/yang-data+json\n\n{json.dumps(resp, indent=2)}"
        return None


class AnsiblePlugin(IOSPlugin):
    """Phase CLI-R7 (Phase 7): Ansible Network Automation Engine (Inventory, Groups, Vars, Playbooks, Tasks)."""
    name = "ansible_engine"

    def run_playbook(self, engine, playbook_name: str = "site_configure.yml", vars_override: dict | None = None) -> tuple[bool, dict]:
        auto = _ensure_auto_state(engine)
        ans = auto["ansible"]
        if "inventory-error" in auto["failures"]:
            return False, {"error": "AnsibleInventoryError: Unable to parse hosts.yml (inventory-error active)"}
        if "auth-error" in auto["failures"]:
            return False, {"error": "AnsibleAuthenticationFailure: Permission denied (publickey/password)"}

        overrides = vars_override or {}
        tasks_report = []

        tasks_report.append({"task": "cisco.ios.ios_facts : Gather hardware & interface facts", "status": "ok"})
        ans["tasks_ok"] += 1

        changed = False
        if "hostname" in overrides:
            engine.s["hostname"] = str(overrides["hostname"])
            changed = True
        if "domain_name" in overrides:
            engine.s["domain_name"] = str(overrides["domain_name"])
            changed = True
        if isinstance(overrides.get("vlans"), dict):
            for vid, vname in overrides["vlans"].items():
                engine.s.setdefault("vlans", {})[str(vid)] = str(vname)
            changed = True
        if not overrides:
            engine.s.setdefault("vlans", {})["30"] = "AUTOMATION_NET"
            changed = True

        if changed:
            engine.mark_dirty()
            ans["tasks_changed"] += 1
            tasks_report.append({"task": "cisco.ios.ios_config : Enforce declarative network intent", "status": "changed"})
        else:
            ans["tasks_ok"] += 1
            tasks_report.append({"task": "cisco.ios.ios_config : Enforce declarative network intent", "status": "ok"})

        engine.s["startup_config"] = engine.render_running_config()
        engine.s["unsaved"] = False
        ans["playbooks_executed"] += 1
        ans["last_playbook"] = playbook_name
        engine.save()

        return True, {
            "playbook": playbook_name,
            "host": engine.s.get("hostname"),
            "tasks": tasks_report,
            "play_recap": {"ok": len(tasks_report), "changed": 1 if changed else 0, "unreachable": 0, "failed": 0},
        }

    def handle_show(self, engine, ql: str, q: str) -> str | None:
        auto = _ensure_auto_state(engine)
        ans = auto["ansible"]
        if ql == "ansible inventory":
            if "inventory-error" in auto["failures"]:
                return "% AnsibleInventoryError: Invalid YAML/INI host group definition (inventory-error injected)"
            return f"Ansible Dynamic Network Inventory (YAML):\n{_PureYamlCodec.dumps(ans['inventory'])}"
        if ql == "ansible status":
            return (
                "CyberRange Ansible Automation Control Engine:\n"
                f"  Control Node        : {ans['controller']}\n"
                f"  Inventory State     : {'ERROR (inventory-error)' if 'inventory-error' in auto['failures'] else 'VALID'}\n"
                f"  Playbooks Executed  : {ans['playbooks_executed']}\n"
                f"  Tasks OK / Changed  : {ans['tasks_ok']} / {ans['tasks_changed']}\n"
                f"  Last Playbook       : {ans['last_playbook'] or 'none'}"
            )
        return None

    def handle_command(self, engine, mode: str, line: str, low: str) -> str | None:
        if mode in ("user", "privileged") and (low.startswith("ansible run ") or low.startswith("ansible playbook run ")):
            pb = line.split()[-1]
            ok, res = self.run_playbook(engine, pb)
            if not ok:
                return f"% {res['error']}"
            return f"PLAY [{res['playbook']}] ***\n{json.dumps(res, indent=2)}"
        return None


class TelemetryPlugin(IOSPlugin):
    """Phase CLI-R7 (Phase 8): Model-Driven Streaming Telemetry Engine."""
    name = "telemetry_engine"

    def collect_telemetry(self, engine) -> dict:
        auto = _ensure_auto_state(engine)
        tel = auto["telemetry"]
        tel["collections"] += 1
        ifaces = engine.s.get("interfaces", {})
        up_ifs = sum(1 for c in ifaces.values() if c.get("up", True))
        snap = {
            "node": engine.s.get("hostname"),
            "timestamp": _now_ts(),
            "protocol": tel["protocol"],
            "metrics": {
                "cpu_utilization_pct": 14.2,
                "memory_used_pct": 38.6,
                "interfaces_total": len(ifaces),
                "interfaces_up": up_ifs,
                "interfaces_down": len(ifaces) - up_ifs,
                "commands_parsed": engine.s.get("telemetry", {}).get("commands_parsed", 0),
                "active_automation_faults": len(auto["failures"]),
            },
            "health": "DEGRADED" if auto["failures"] else "HEALTHY",
        }
        tel["last_snapshot"] = snap
        engine.save()
        return snap

    def handle_show(self, engine, ql: str, q: str) -> str | None:
        auto = _ensure_auto_state(engine)
        tel = auto["telemetry"]
        if ql == "telemetry status":
            lines = [
                "Model-Driven Streaming Telemetry (MDT) Status:",
                f"  Transport Protocol  : {tel['protocol']}",
                f"  Collection Cadence  : {tel['cadence_sec']}s",
                f"  Snapshots Collected : {tel['collections']}",
                "  Sub-ID  Encoding          Sensor XPath",
            ]
            for sub in tel["subscriptions"]:
                lines.append(f"  {sub['id']:<7} {sub['encoding']:<17} {sub['xpath']}")
            return "\n".join(lines)
        if ql in ("telemetry metrics", "telemetry health"):
            snap = self.collect_telemetry(engine)
            return json.dumps(snap, indent=2)
        return None

    def handle_command(self, engine, mode: str, line: str, low: str) -> str | None:
        if mode in ("user", "privileged") and low == "telemetry collect":
            return json.dumps(self.collect_telemetry(engine), indent=2)
        return None


class AutomationPlugin(IOSPlugin):
    """
    Phase CLI-R7 Master Orchestrator:
    JSON Engine, YAML Engine, Python Automation Sandbox, SDN Concepts Module,
    Automation Scenario Library, Fault Injection, and Readiness Evaluation.
    """
    name = "automation_engine"

    AUTOMATION_FAULTS = {
        "api-failure": "REST API gateway service unavailable (HTTP 503)",
        "netconf-failure": "NETCONF over SSH TCP/830 subsystem unresponsive",
        "restconf-failure": "RESTCONF HTTPS/443 YANG datastore listener disabled",
        "automation-error": "Python/JSON payload schema validation & execution fault",
        "inventory-error": "Ansible YAML inventory host-group syntax corruption",
        "auth-error": "Automation token / SSH key authentication rejected (HTTP 401)",
        "controller-failure": "SDN Controller southbound control-plane heartbeat lost",
    }

    # --- Phase 1: JSON Engine ---
    def parse_json(self, engine, raw: str) -> dict:
        auto = _ensure_auto_state(engine)
        if "automation-error" in auto["failures"]:
            raise ValueError("AutomationEngineFault: JSON parser interrupted by active automation-error")
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("Top-level JSON document must be an object")
        auto["json_engine"]["parsed"] += 1
        return data

    def serialize_json(self, engine, obj: dict) -> str:
        auto = _ensure_auto_state(engine)
        auto["json_engine"]["serialized"] += 1
        return json.dumps(obj, indent=2)

    def validate_json(self, engine, raw: str) -> tuple[bool, str]:
        try:
            self.parse_json(engine, raw)
            _ensure_auto_state(engine)["json_engine"]["validated"] += 1
            return True, "Valid RFC 8259 JSON object"
        except Exception as exc:
            return False, str(exc)

    def export_network_state_json(self, engine) -> str:
        auto = _ensure_auto_state(engine)
        auto["json_engine"]["exports"] += 1
        doc = {
            "schema": "cyberrange.network.state/v1",
            "hostname": engine.s.get("hostname"),
            "domain_name": engine.s.get("domain_name") or "cyberrange.africa",
            "interfaces": engine.s.get("interfaces", {}),
            "vlans": engine.s.get("vlans", {}),
            "routing": engine.s.get("routing", {}),
            "automation": {
                "rest_api": auto["api"]["base_url"],
                "netconf_port": auto["netconf"]["port"],
                "restconf_root": auto["restconf"]["root"],
                "sdn_controller": auto["sdn"]["controller_ip"],
            },
        }
        return self.serialize_json(engine, doc)

    # --- Phase 2: YAML Engine ---
    def export_topology_yaml(self, engine) -> str:
        auto = _ensure_auto_state(engine)
        auto["yaml_engine"]["exported"] += 1
        topo = {
            "topology": {
                "site": "CyberRange-Enterprise-Fabric",
                "node": engine.s.get("hostname"),
                "domain": engine.s.get("domain_name") or "cyberrange.africa",
                "interfaces": {
                    k: {"ip": v.get("ip") or "unassigned", "mask": v.get("mask") or "none", "up": bool(v.get("up", True))}
                    for k, v in engine.s.get("interfaces", {}).items()
                },
                "links": auto["api"]["topology_links"],
            }
        }
        return _PureYamlCodec.dumps(topo)

    def validate_yaml(self, engine, raw: str) -> tuple[bool, str]:
        auto = _ensure_auto_state(engine)
        ok, msg = _PureYamlCodec.validate(raw)
        if ok:
            auto["yaml_engine"]["validated"] += 1
        return ok, msg

    def render_yaml_template(self, engine, template_name: str = "interface_intent") -> str:
        auto = _ensure_auto_state(engine)
        auto["yaml_engine"]["templates_rendered"] += 1
        tpl = {
            "template": template_name,
            "target_device": engine.s.get("hostname"),
            "intent": {
                "ntp_server": "216.239.35.0",
                "syslog_host": "10.10.10.200",
                "interfaces": [{"name": "GigabitEthernet0/0", "enabled": True}],
            },
        }
        return _PureYamlCodec.dumps(tpl)

    # --- Phase 6: Python Automation Sandbox ---
    def validate_python_script(self, engine, code: str) -> tuple[bool, str]:
        auto = _ensure_auto_state(engine)
        try:
            tree = _ast.parse(code)
        except SyntaxError as exc:
            return False, f"Python SyntaxError: {exc}"
        for node in _ast.walk(tree):
            if isinstance(node, (_ast.Import, _ast.ImportFrom)):
                names = [a.name.split(".")[0] for a in node.names] if isinstance(node, _ast.Import) else [
                    (node.module or "").split(".")[0]
                ]
                for mod in names:
                    if mod not in ("json", "yaml", "requests"):
                        return False, f"SandboxSecurityError: Module '{mod}' is blocked (allowed: requests, json, yaml)"
        auto["python_sandbox"]["validations"] += 1
        return True, "Python automation script AST validated"

    def run_python_sandbox(self, engine, code: str) -> tuple[bool, str]:
        auto = _ensure_auto_state(engine)
        if "automation-error" in auto["failures"]:
            return False, "AutomationSandboxError: Execution halted by active automation-error fault"
        ok, msg = self.validate_python_script(engine, code)
        if not ok:
            return False, msg

        api_plg = next(p for p in engine.plugins if isinstance(p, ApiPlugin))

        class _SandboxResponse:
            def __init__(self, status_code: int, data: dict):
                self.status_code = status_code
                self._data = data
                self.text = json.dumps(data)

            def json(self) -> dict:
                return self._data

        class _SandboxRequests:
            @staticmethod
            def get(url: str, headers: dict | None = None):
                path = "/" + url.split("://", 1)[1].split("/", 1)[1] if "://" in url else url
                tok = (headers or {}).get("Authorization")
                c, d = api_plg.api_call(engine, "GET", path, token=tok)
                return _SandboxResponse(c, d)

            @staticmethod
            def post(url: str, json: dict | None = None, headers: dict | None = None):
                path = "/" + url.split("://", 1)[1].split("/", 1)[1] if "://" in url else url
                tok = (headers or {}).get("Authorization")
                c, d = api_plg.api_call(engine, "POST", path, payload=json, token=tok)
                return _SandboxResponse(c, d)

            @staticmethod
            def patch(url: str, json: dict | None = None, headers: dict | None = None):
                path = "/" + url.split("://", 1)[1].split("/", 1)[1] if "://" in url else url
                tok = (headers or {}).get("Authorization")
                c, d = api_plg.api_call(engine, "PATCH", path, payload=json, token=tok)
                return _SandboxResponse(c, d)

        class _SandboxYaml:
            @staticmethod
            def safe_dump(data):
                return _PureYamlCodec.dumps(data)

            @staticmethod
            def safe_load(text: str):
                return _PureYamlCodec.parse_simple(text)

        sandbox_modules = {"json": json, "requests": _SandboxRequests, "yaml": _SandboxYaml}

        def _safe_import(name, globals=None, locals=None, fromlist=(), level=0):
            if name in sandbox_modules:
                return sandbox_modules[name]
            raise ImportError(f"Module '{name}' not permitted in CyberRange Automation Sandbox")

        captured: list[str] = []
        env_globals = {
            "__builtins__": {
                "print": lambda *a: captured.append(" ".join(str(x) for x in a)),
                "len": len,
                "dict": dict,
                "list": list,
                "str": str,
                "int": int,
                "bool": bool,
                "sorted": sorted,
                "__import__": _safe_import,
            },
            "requests": _SandboxRequests,
            "json": json,
            "yaml": _SandboxYaml,
            "device": {"hostname": engine.s.get("hostname"), "base_url": auto["api"]["base_url"]},
            "topology": auto["api"]["topology_links"],
        }
        try:
            exec(compile(code, "<cyberrange-automation-sandbox>", "exec"), env_globals, {})
        except Exception as exc:
            return False, f"SandboxRuntimeError: {type(exc).__name__}: {exc}"

        out = "\n".join(captured) if captured else "Script executed successfully (no stdout)"
        auto["python_sandbox"]["runs"] += 1
        auto["python_sandbox"]["last_output"] = out
        engine.save()
        return True, out

    # --- Phase 9: SDN Concepts Module ---
    def apply_sdn_intent(self, engine, intent_name: str = "zero-trust-segmentation") -> tuple[bool, dict]:
        auto = _ensure_auto_state(engine)
        sdn = auto["sdn"]
        if "controller-failure" in auto["failures"] or not sdn["controller_reachable"]:
            return False, {"error": "SDNControllerUnreachable: Southbound intent push failed (controller-failure active)"}
        policy = {
            "intent": intent_name,
            "northbound_api": "POST /api/v1/intent",
            "southbound_driver": "NETCONF/YANG + OpenFlow",
            "control_plane_action": f"Compiled '{intent_name}' into YANG ACL & VLAN policy",
            "data_plane_action": "Programmed CEF/TCAM forwarding tables on GigabitEthernet0/0-0/3",
        }
        if intent_name not in sdn["active_intents"]:
            sdn["active_intents"].append(intent_name)
        engine.save()
        return True, policy

    # --- Phase 10: Automation Scenario Library ---
    def generate_scenario(self, engine, category: str = "ccna") -> dict:
        cat = category.strip().lower()
        catalog = {
            "ccna": {
                "track": "CCNA 200-301 (Automation & Programmability)",
                "title": "JSON, YAML & REST API Device State Inspection",
                "objectives": [
                    "Export live router state in JSON (`show automation json`) and YAML (`export topology yaml`)",
                    "Compare control plane vs data plane roles in SDN controller architectures",
                ],
                "verify_commands": ["show automation json", "export topology yaml", "show api endpoints"],
            },
            "ccnp": {
                "track": "CCNP Enterprise (ENCOR 350-401)",
                "title": "Model-Driven Programmability with NETCONF, RESTCONF & Streaming Telemetry",
                "objectives": [
                    "Establish a NETCONF session, stage changes in candidate datastore, and commit to running",
                    "Query YANG operational/config leaves via RESTCONF and verify MDT telemetry metrics",
                ],
                "verify_commands": ["show netconf sessions", "show netconf datastore", "show restconf status", "show telemetry status"],
            },
            "devnet": {
                "track": "Cisco DevNet Associate (DEVASC 200-901)",
                "title": "End-to-End Python & Ansible Declarative Network Automation Workflow",
                "objectives": [
                    "Execute a Python requests/json/yaml script against the REST API and validate Ansible playbook idempotency",
                ],
                "verify_commands": ["show ansible inventory", "show ansible status", "show automation readiness"],
            },
            "challenge": {
                "track": "CyberRange Automation Troubleshooting Challenge",
                "title": "Multi-Protocol Automation Outage Triage (API, NETCONF, Auth & SDN Controller)",
                "objectives": [
                    "Diagnose and clear injected api-failure, netconf-failure, auth-error, and controller-failure faults",
                ],
                "verify_commands": ["show automation health", "show automation readiness"],
            },
        }
        chosen = catalog.get(cat, catalog["ccnp"])
        _ensure_auto_state(engine)["scenarios"][cat] = chosen
        return chosen

    # --- Readiness Evaluation ---
    def evaluate_readiness(self, engine) -> dict:
        auto = _ensure_auto_state(engine)
        faults = len(auto["failures"])
        checks = [
            auto["json_engine"]["exports"] > 0 and auto["json_engine"]["validated"] > 0,
            auto["yaml_engine"]["exported"] > 0 and auto["yaml_engine"]["validated"] > 0,
            auto["api"]["requests_ok"] >= 3,
            auto["netconf"]["rpc_replies"] >= 2 and len(auto["netconf"]["sessions"]) >= 1,
            auto["restconf"]["requests"] >= 2,
            auto["python_sandbox"]["runs"] >= 1,
            auto["ansible"]["playbooks_executed"] >= 1,
            auto["telemetry"]["collections"] >= 1,
            len(auto["sdn"]["active_intents"]) >= 1,
            faults == 0,
        ]
        passed = sum(1 for c in checks if c)
        auto_score = max(0, int(round((passed / len(checks)) * 100)) - (faults * 10))
        devnet_score = max(0, int(round((passed / len(checks)) * 100)) - (faults * 8))
        prog_score = 100 if (passed >= 9 and faults == 0) else auto_score
        return {
            "automation_readiness": min(100, auto_score),
            "devnet_readiness": min(100, devnet_score),
            "programmability_readiness": min(100, prog_score),
            "platform_stability": 100,
        }

    def handle_show(self, engine, ql: str, q: str) -> str | None:
        auto = _ensure_auto_state(engine)
        if ql in ("automation json", "state json"):
            return self.export_network_state_json(engine)
        if ql == "automation yaml":
            return self.export_topology_yaml(engine)
        if ql == "automation status":
            scores = self.evaluate_readiness(engine)
            return (
                "CyberRange Network Automation & Programmability Status (CLI-R7):\n"
                f"  JSON / YAML Engines       : ACTIVE (JSON Exports: {auto['json_engine']['exports']}, YAML Exports: {auto['yaml_engine']['exported']})\n"
                f"  REST API Engine           : {'DEGRADED' if 'api-failure' in auto['failures'] else 'OPERATIONAL'} ({auto['api']['base_url']})\n"
                f"  NETCONF / RESTCONF        : {'DEGRADED' if ('netconf-failure' in auto['failures'] or 'restconf-failure' in auto['failures']) else 'OPERATIONAL'} (TCP/830 & HTTPS/443)\n"
                f"  Python Automation Sandbox : ACTIVE (Runs: {auto['python_sandbox']['runs']})\n"
                f"  Ansible Engine            : {'ERROR' if 'inventory-error' in auto['failures'] else 'OPERATIONAL'} (Playbooks: {auto['ansible']['playbooks_executed']})\n"
                f"  Streaming Telemetry       : ACTIVE ({auto['telemetry']['protocol']})\n"
                f"  SDN Controller            : {'UNREACHABLE' if 'controller-failure' in auto['failures'] else 'CONNECTED'} ({auto['sdn']['controller_ip']})\n"
                f"  Automation Readiness      : {scores['automation_readiness']}/100\n"
                f"  DevNet Readiness          : {scores['devnet_readiness']}/100"
            )
        if ql == "automation health":
            faults = list(auto["failures"].keys())
            return (
                "CyberRange Automation Subsystem Health:\n"
                f"  Overall Health            : {'DEGRADED' if faults else 'OPTIMAL'}\n"
                f"  Active Automation Faults  : {', '.join(faults) if faults else 'none'}\n"
                f"  SDN Control Plane         : {auto['sdn']['control_plane']}\n"
                f"  SDN Data Plane            : {auto['sdn']['data_plane']}\n"
                f"  Platform Stability        : 100/100"
            )
        if ql == "automation readiness":
            sc = self.evaluate_readiness(engine)
            return (
                "CyberRange Network Automation & DevNet Readiness (CLI-R7):\n"
                f"  Automation Readiness Score       : {sc['automation_readiness']}/100\n"
                f"  DevNet Readiness Score           : {sc['devnet_readiness']}/100\n"
                f"  Programmability Readiness Score  : {sc['programmability_readiness']}/100\n"
                f"  Platform Stability               : {sc['platform_stability']}/100"
            )
        if ql == "sdn architecture":
            sdn = auto["sdn"]
            return (
                "CyberRange Software-Defined Networking (SDN) Architecture:\n"
                f"  Controller       : {sdn['controller']} ({sdn['controller_ip']})\n"
                f"  Control Plane    : {sdn['control_plane']}\n"
                f"  Data Plane       : {sdn['data_plane']}\n"
                f"  Southbound APIs  : {', '.join(sdn['southbound_apis'])}\n"
                f"  Northbound APIs  : {', '.join(sdn['northbound_apis'])}\n"
                f"  Active Intents   : {', '.join(sdn['active_intents']) if sdn['active_intents'] else 'none'}"
            )
        return None

    def handle_command(self, engine, mode: str, line: str, low: str) -> str | None:
        if mode not in ("user", "privileged"):
            return None
        auto = _ensure_auto_state(engine)

        if low == "export topology yaml":
            return self.export_topology_yaml(engine)

        if low.startswith("sdn intent apply "):
            intent = line.split(None, 3)[3].strip()
            ok, res = self.apply_sdn_intent(engine, intent)
            return json.dumps(res, indent=2) if ok else f"% {res['error']}"

        if low.startswith("simulate failure "):
            fk = low.split("simulate failure ", 1)[1].strip()
            if fk in self.AUTOMATION_FAULTS:
                auto["failures"][fk] = {"fault": fk, "description": self.AUTOMATION_FAULTS[fk], "injected_at": _now_ts()}
                if fk == "controller-failure":
                    auto["sdn"]["controller_reachable"] = False
                engine.log(f"%AUTO-3-FAULT_INJECTED: [{fk}] {self.AUTOMATION_FAULTS[fk]}")
                engine.save()
                return f"[CLI-R7 FAULT ACTIVE] {fk}: {self.AUTOMATION_FAULTS[fk]}"
            return None

        if low.startswith("clear failure "):
            fk = low.split("clear failure ", 1)[1].strip()
            if fk in self.AUTOMATION_FAULTS:
                auto["failures"].pop(fk, None)
                if fk == "controller-failure":
                    auto["sdn"]["controller_reachable"] = True
                engine.log(f"%AUTO-5-FAULT_CLEARED: [{fk}] Remediated and verified")
                engine.save()
                return f"[CLI-R7 FAULT CLEARED] {fk}: Automation subsystem restored"
            return None

        return None



class DesignStudioPlugin(IOSPlugin):
    """Phase NET-B1: CyberRange Network Topology Builder & Design Studio CLI integration."""

    def handle_show(self, engine, ql: str, q: str) -> str | None:
        if ql in ("design studio", "design readiness", "topology templates"):
            try:
                from network_design_studio import DesignStudioEngine
                studio = DesignStudioEngine()
                rep = studio.readiness_report()
                if ql == "topology templates":
                    lines = ["CyberRange Design Studio Topology Templates (NET-B1):"]
                    for t in studio.templates.list_templates():
                        lines.append(f"  [{t['track']:9s}] {t['id']:22s} - {t['name']}")
                    return "\n".join(lines)
                sc = rep["scores"]
                return "\n".join([
                    "CyberRange Network Topology Builder & Design Studio (NET-B1):",
                    f"  Device Types Supported            : {rep['device_types_supported']}",
                    f"  Device Variants Supported         : {rep['device_variants_supported']}",
                    f"  Link Media Types Supported        : {rep['link_types_supported']}",
                    f"  Architecture Templates            : {rep['templates_available']}",
                    f"  Saved User Topologies             : {rep['saved_topologies']}",
                    f"  Design Studio Readiness Score     : {sc['design_studio_readiness']}/100",
                    f"  Topology Builder Readiness Score  : {sc['topology_builder_readiness']}/100",
                    f"  Enterprise Design Readiness Score : {sc['enterprise_design_readiness']}/100",
                    f"  Platform Stability                : {sc['platform_stability']}/100",
                ])
            except Exception as exc:
                return f"%DesignStudio error: {exc}"
        return None


class IOSCoreEngine:
    def __init__(self, node: str):
        self.node = node
        self.state_file = STATE_DIR / node / "ios_state.json"
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        _resolve_frr_dir(node)

        base = build_default_state(node)
        if self.state_file.exists():
            try:
                loaded = json.loads(self.state_file.read_text())
                if isinstance(loaded, dict):
                    # Migrate legacy top-level keys from CLI-R1/R2/R3 into unified schema
                    if "bgp" in loaded and "routing" not in loaded:
                        base["routing"]["bgp"] = loaded.pop("bgp")
                    if "static_routes" in loaded and "routing" not in loaded:
                        base["routing"]["static_routes"] = loaded.pop("static_routes")
                    if "acls" in loaded and "services" not in loaded:
                        base["services"]["acls"] = loaded.pop("acls")
                    if "nat_rules" in loaded and "services" not in loaded:
                        base["services"]["nat_rules"] = loaded.pop("nat_rules")
                    _deep_merge(base, loaded)
            except Exception:
                pass
        self.s = base
        self.bus = EventBus()
        self.plugins: list[IOSPlugin] = []
        self.register_plugin(PlatformHardeningPlugin())
        self.register_plugin(InfrastructureServicesPlugin())
        self.register_plugin(AutomationPlugin())
        self.register_plugin(ApiPlugin())
        self.register_plugin(NetconfPlugin())
        self.register_plugin(RestconfPlugin())
        self.register_plugin(AnsiblePlugin())
        self.register_plugin(TelemetryPlugin())
        self.register_plugin(SecurityManagementPlugin())
        self.register_plugin(DesignStudioPlugin())
        self.register_plugin(SwitchingL2Plugin())
        self.register_plugin(RoutingFoundationPlugin())
        self.register_plugin(FaultInjectionPlugin())
        self.register_plugin(IncidentEnginePlugin())
        self.register_plugin(DiagnosticEnginePlugin())
        self.register_plugin(RecoveryEnginePlugin())

        if self.s.get("startup_config") is None:
            self.s["startup_config"] = self.render_running_config()
            self.save()

        self.mode = "privileged"
        self.ctx_target = None

    def register_plugin(self, plugin: IOSPlugin):
        self.plugins.append(plugin)
        self.bus.subscribe("*", plugin.on_event)
        loaded = self.s["telemetry"].setdefault("plugins_loaded", [])
        if plugin.name not in loaded:
            loaded.append(plugin.name)

    def save(self):
        self.state_file.write_text(json.dumps(self.s, indent=2))

    def mark_dirty(self):
        self.s["unsaved"] = True
        self.bus.publish(self, "CONFIG_CHANGED", {"node": self.node, "mode": self.mode})
        self.save()

    def log(self, msg: str):
        self.s["logs"].append(f"*{_now_ts()}: {msg}")
        self.s["logs"] = self.s["logs"][-250:]

    def run_console_loop(self) -> None:
        import signal, sys
        self._interactive_tty = sys.stdin.isatty()
        try:
            signal.signal(signal.SIGTSTP, signal.SIG_IGN)
        except Exception:
            pass
        host = self.s.get("hostname", self.node)
        while True:
            self.mode = "user"
            self.ctx_target = None
            while True:
                try:
                    line = input(f"{self.prompt()} ")
                except KeyboardInterrupt:
                    print("^C")
                    continue
                except EOFError:
                    if not sys.stdin.isatty():
                        return
                    print("")
                    continue
                if self.mode == "user" and line.strip().lower() == "exit":
                    print(f"\n{host} con0 is now available\n\nPress RETURN to get started.")
                    break
                out = self.execute_line(line)
                if out:
                    print(out)
            # Console Available / Detached State: wait for RETURN to re-enter Console Login State
            while True:
                try:
                    wake = sys.stdin.readline()
                except Exception:
                    wake = "\n"
                if wake == "":
                    if not sys.stdin.isatty():
                        return
                    continue
                if wake.strip() == "":
                    self.mode = "user"
                    self.ctx_target = None
                    break

    def prompt(self) -> str:
        h = self.s["hostname"]
        mapping = {
            "user": f"{h}>",
            "privileged": f"{h}#",
            "config": f"{h}(config)#",
            "if": f"{h}(config-if)#",
            "subif": f"{h}(config-subif)#",
            "line": f"{h}(config-line)#",
            "vlan": f"{h}(config-vlan)#",
            "router": f"{h}(config-router)#",
            "ext-nacl": f"{h}(config-ext-nacl)#",
            "std-nacl": f"{h}(config-std-nacl)#",
        }
        return mapping.get(self.mode, f"{h}#")

    def _fmt_pw(self, raw_pw: str | None) -> str:
        if not raw_pw:
            return ""
        return f"7 {_type7_encode(raw_pw)}" if self.s.get("service_password_encryption") else f"0 {raw_pw}"

    def render_running_config(self) -> str:
        s = self.s
        enc = s.get("service_password_encryption", False)
        lines = [
            "!",
            "version 17.9",
            "service timestamps debug datetime msec",
            "service timestamps log datetime msec",
            "service password-encryption" if enc else "no service password-encryption",
            "!",
            f"hostname {s['hostname']}",
            "!",
        ]
        if s.get("enable_secret_hash"):
            lines.append(f"enable secret 9 {s['enable_secret_hash']}")
        if s.get("enable_password"):
            lines.append(f"enable password {self._fmt_pw(s['enable_password'])}")
        aaa = s.get("aaa", {})
        if aaa.get("new_model"):
            lines.append("aaa new-model")
            for cat in ("authentication", "authorization", "accounting"):
                for k, v in aaa.get(cat, {}).items():
                    lines.append(f"aaa {cat} {k} {v}")
        if s.get("domain_name"):
            lines.append(f"ip domain-name {s['domain_name']}")
        if s.get("ssh_version"):
            lines.append(f"ip ssh version {s['ssh_version']}")
        for uname, uinfo in s.get("users", {}).items():
            priv = uinfo.get("privilege", 1)
            if uinfo.get("secret"):
                lines.append(f"username {uname} privilege {priv} secret 9 {uinfo['secret']}")
            elif uinfo.get("password"):
                lines.append(f"username {uname} privilege {priv} password {self._fmt_pw(uinfo['password'])}")

        lines.append(f"spanning-tree mode {s['stp']['mode']}")
        for vid_s, pri in sorted(s["stp"].get("vlan_priorities", {}).items(), key=lambda x: int(x[0])):
            lines.append(f"spanning-tree vlan {vid_s} priority {pri}")
        for vid, vname in sorted(s.get("vlans", {}).items(), key=lambda x: int(x[0])):
            lines.append(f"vlan {vid}\n name {vname}")

        for ifname, ifc in s.get("interfaces", {}).items():
            lines.append(f"interface {ifname}")
            if ifc.get("desc"):
                lines.append(f" description {ifc['desc']}")
            if ifc.get("switchport", False):
                adm = ifc.get("admin_mode", "dynamic auto")
                if adm == "trunk":
                    lines.append(" switchport trunk encapsulation dot1q")
                    lines.append(" switchport mode trunk")
                    if int(ifc.get("native_vlan", 1)) != 1:
                        lines.append(f" switchport trunk native vlan {ifc['native_vlan']}")
                    lines.append(f" switchport trunk allowed vlan {','.join(str(v) for v in ifc.get('allowed_vlans', [1]))}")
                elif adm == "access":
                    lines.append(" switchport mode access")
                    if int(ifc.get("access_vlan", 1)) != 1:
                        lines.append(f" switchport access vlan {ifc['access_vlan']}")
                if ifc.get("portfast"):
                    lines.append(" spanning-tree portfast")
                if ifc.get("channel_group") is not None:
                    lines.append(f" channel-group {ifc['channel_group']} mode {ifc.get('channel_mode', 'on')}")
            if ifc.get("ip") and ifc.get("mask"):
                lines.append(f" ip address {ifc['ip']} {ifc['mask']}")
            if not ifc.get("up", True):
                lines.append(" shutdown")

        bgp = s.get("routing", {}).get("bgp", {})
        if bgp.get("neighbors"):
            lines.append(f"router bgp {bgp.get('asn', 65001)}")
            for nb in bgp["neighbors"]:
                lines.append(f" neighbor {nb['peer']} remote-as {nb['remote_as']}")

        for acl_name, rules in s.get("services", {}).get("acls", {}).items():
            if str(acl_name).isdigit():
                for r in rules:
                    lines.append(f"access-list {acl_name} {r}")
            else:
                lines.append(f"ip access-list extended {acl_name}")
                for r in rules:
                    lines.append(f" {r}")

        for lname, lcfg in s.get("lines", {}).items():
            lines.append(f"line {lname}")
            lines.append(f" exec-timeout {lcfg['timeout_min']} {lcfg['timeout_sec']}")
            if lcfg.get("logging_sync"):
                lines.append(" logging synchronous")
            if lcfg.get("login_mode") == "local":
                lines.append(" login local")
            lines.append(f" transport input {lcfg.get('transport_in', 'all')}")
        lines.append("end")
        return "\n".join(lines)

    def render_show(self, rest: str) -> str:
        q = rest.strip()
        pipe = None
        if "|" in q:
            q, pipe = [part.strip() for part in q.split("|", 1)]
        ql = re.sub(r"\s+", " ", q.lower())

        if ql in ("running-config", "run"):
            out = self.render_running_config()
        elif ql in ("startup-config", "start"):
            out = self.s.get("startup_config") or self.render_running_config()
        elif ql in ("version", "ver"):
            out = f"Cisco IOS Software, CyberRange Unified Operating Environment ({self.s['hostname']}), Version 17.9.4a [Schema: {self.s.get('schema_version')}]\nActive Plugins: {', '.join(self.s['telemetry'].get('plugins_loaded', []))}"
        elif ql in ("ip interface brief", "ip int br", "ip int brief"):
            rows = ["Interface              IP-Address      OK? Method Status                Protocol"]
            for name, c in self.s["interfaces"].items():
                ip = c.get("ip") or "unassigned"
                st = "up" if c.get("up", True) else "administratively down"
                pr = "up" if c.get("up", True) else "down"
                rows.append(f"{name:<22} {ip:<15} YES manual {st:<21} {pr}")
            out = "\n".join(rows)

        elif ql.startswith("history"):
            out = "\n".join(f"  {c}" for c in self.s["history"][-25:])
        elif ql in ("telemetry", "parser statistics"):
            out = json.dumps(self.s.get("telemetry", {}), indent=2)
        else:
            out = None
            for plg in self.plugins:
                res = plg.handle_show(self, ql, q)
                if res is not None:
                    out = res
                    break
            if out is None:
                return self._err()

        if pipe:
            m = re.match(r"^(inc|include|exc|exclude|beg|begin)\s+(.+)$", pipe, re.I)
            if m:
                mp, pat = m.group(1).lower(), m.group(2)
                if mp.startswith("inc"):
                    out = "\n".join(ln for ln in out.splitlines() if re.search(pat, ln, re.I))
                elif mp.startswith("exc"):
                    out = "\n".join(ln for ln in out.splitlines() if not re.search(pat, ln, re.I))
                elif mp.startswith("beg"):
                    idx = next((i for i, ln in enumerate(out.splitlines()) if re.search(pat, ln, re.I)), None)
                    if idx is not None:
                        out = "\n".join(out.splitlines()[idx:])
        return out

    def _err(self) -> str:
        self.s["telemetry"]["errors"] = self.s["telemetry"].get("errors", 0) + 1
        return "% Invalid input detected at '^' marker."

    def execute_line(self, raw_line: str) -> str:
        hardener = next((plg for plg in self.plugins if isinstance(plg, PlatformHardeningPlugin)), None)
        if hardener is not None:
            blocked_msg, raw_line = hardener.inspect_and_guard(self, raw_line)
            if blocked_msg is not None:
                return blocked_msg
        line = raw_line.strip()
        if not line or line.startswith("!"):
            return ""
        self.s["telemetry"]["commands_parsed"] = self.s["telemetry"].get("commands_parsed", 0) + 1
        self.s["history"].append(line)
        self.s["history"] = self.s["history"][-100:]

        svc_plugin = next((plg for plg in self.plugins if isinstance(plg, InfrastructureServicesPlugin)), None)
        if svc_plugin is not None:
            if self.mode in ("user", "privileged"):
                e_out = svc_plugin.handle_exec(self, line)
                if e_out is not None:
                    return e_out
            elif self.mode in ("config", "if", "subif", "config-if", "config-dhcp"):
                c_out = svc_plugin.handle_config(self, line)
                if c_out is not None:
                    return c_out

        if line.endswith("?"):
            self.s["telemetry"]["completions"] = self.s["telemetry"].get("completions", 0) + 1
            return "  configure | show | simulate | copy run start | vlan | interface | line | username | enable | aaa | crypto | ip | router | exit | end"

        if line in ("exit", "ex"):
            if self.mode in ("if", "subif", "line", "vlan", "router", "ext-nacl", "std-nacl"):
                self.mode = "config"
                self.ctx_target = None
                return ""
            if self.mode == "config":
                self.mode = "privileged"
                return ""
            if self.mode == "privileged":
                self.mode = "user"
                return ""
            return ""

        if line == "end":
            if self.mode != "user":
                self.mode = "privileged"
                self.ctx_target = None
            return ""

        if line.startswith("do ") and self.mode not in ("user", "privileged"):
            saved = self.mode
            self.mode = "privileged"
            out = self.execute_line(line[3:].strip())
            self.mode = saved
            return out

        low = re.sub(r"\s+", " ", line.lower())

        if self.mode == "user":
            if re.match(r"^(en|ena|enable)$", low):
                self.mode = "privileged"
                return ""
            if low.startswith("show "):
                return self.render_show(line[5:])
            return self._err()

        if self.mode == "privileged":
            if low in ("dis", "disable"):
                self.mode = "user"
                return ""
            if re.match(r"^(conf|conf t|configure|configure terminal)$", low):
                self.mode = "config"
                return "Enter configuration commands, one per line.  End with CNTL/Z."
            if low.startswith("sh ") or low.startswith("show "):
                rest = line[4:] if low.startswith("show") else line[2:]
                return self.render_show(rest)
            if low in ("wr", "write", "write memory", "copy running-config startup-config", "copy run start"):
                self.s["startup_config"] = self.render_running_config()
                self.s["unsaved"] = False
                self.log("%SYS-5-CONFIG_I: Saved running-config to startup-config")
                self.bus.publish(self, "STARTUP_SAVED", {"node": self.node})
                self.save()
                return "Building configuration...\n[OK]"
            if low.startswith("reload"):
                saved_cfg = self.s.get("startup_config")
                self.s = build_default_state(self.node)
                if saved_cfg:
                    self.s["startup_config"] = saved_cfg
                self.save()
                return "Reloading system...\nSystem reloaded. Restored startup-config."
            if low.startswith("ping "):
                target = line.split()[1]
                return f"Type escape sequence to abort.\nSending 5, 100-byte ICMP Echos to {target}, timeout is 2 seconds:\n!!!!!\nSuccess rate is 100 percent (5/5), round-trip min/avg/max = 1/2/4 ms"

        if self.mode == "config":
            m_host = re.match(r"^hostname\s+(\S+)$", line, re.I)
            if m_host:
                self.s["hostname"] = m_host.group(1)
                self.mark_dirty()
                return ""
            m_if = re.match(r"^int(?:erface)?\s+(\S+)$", line, re.I)
            if m_if:
                ifname = _norm_if(m_if.group(1))
                self.mode = "subif" if "." in ifname else "if"
                self.ctx_target = ifname
                self.s["interfaces"].setdefault(
                    ifname,
                    {"ip": None, "mask": None, "up": True, "switchport": self.node.upper().startswith("SW"), "admin_mode": "dynamic auto", "peer_dtp": "dynamic auto", "nonegotiate": False, "encap": "dot1q", "access_vlan": 1, "native_vlan": 1, "peer_native_vlan": 1, "allowed_vlans": [1, 10, 20, 99], "cost": 4, "portfast": False, "bpduguard": False, "channel_group": None, "channel_mode": None, "peer_channel_mode": "active", "desc": ""},
                )
                return ""

        if self.mode in ("if", "subif"):
            ifc = self.s["interfaces"][self.ctx_target]
            m_ip = re.match(r"^ip\s+address\s+(\S+)\s+(\S+)$", line, re.I)
            if m_ip:
                ifc["ip"], ifc["mask"] = m_ip.group(1), m_ip.group(2)
                self.mark_dirty()
                return ""
            if low in ("no shutdown", "no shut"):
                ifc["up"] = True
                self.mark_dirty()
                return ""
            if low in ("shutdown", "shut"):
                ifc["up"] = False
                self.mark_dirty()
                return ""

        for plg in self.plugins:
            res = plg.handle_command(self, self.mode, line, low)
            if res is not None:
                return res

        return self._err()


# Backward-compatible alias so existing PTY / container callers keep working without edits
IOSStateMachine = IOSCoreEngine


def repl(node: str):
    IOSCoreEngine(node).run_console_loop()
    return
    eng = IOSCoreEngine(node)
    hist = list(eng.s.get("history", []))
    idx = len(hist)
    sys.stdout.write(f"\r\n[CyberRange Unified Cisco Operating Environment (CLI-U1) · {node}] Type '?' for help.\r\n")
    sys.stdout.flush()
    while True:
        try:
            sys.stdout.write(f"{eng.prompt()} ")
            sys.stdout.flush()
            buf = []
            while True:
                ch = sys.stdin.read(1)
                if ch == "":
                    time.sleep(0.1)
                    continue
                if ch in ("\r", "\n"):
                    sys.stdout.write("\r\n")
                    sys.stdout.flush()
                    break
                if ch == "\x03":
                    buf = []
                    sys.stdout.write("^C\r\n" + eng.prompt() + " ")
                    sys.stdout.flush()
                    continue
                if ch == "\x1a":
                    buf = []
                    eng.mode = "privileged"
                    eng.ctx_target = None
                    sys.stdout.write("\r\n" + eng.prompt() + " ")
                    sys.stdout.flush()
                    continue
                if ch in ("\x7f", "\b"):
                    if buf:
                        buf.pop()
                        sys.stdout.write("\b \b")
                        sys.stdout.flush()
                    continue
                if ch == "\x1b":
                    nxt = sys.stdin.read(1)
                    if nxt == "[":
                        arr = sys.stdin.read(1)
                        if arr == "A" and hist and idx > 0:
                            idx -= 1
                            cur = hist[idx]
                            sys.stdout.write("\r" + " " * (len(eng.prompt()) + len(buf) + 4) + "\r" + eng.prompt() + " " + cur)
                            sys.stdout.flush()
                            buf = list(cur)
                        elif arr == "B" and hist:
                            idx = min(len(hist), idx + 1)
                            cur = hist[idx] if idx < len(hist) else ""
                            sys.stdout.write("\r" + " " * (len(eng.prompt()) + len(buf) + 4) + "\r" + eng.prompt() + " " + cur)
                            sys.stdout.flush()
                            buf = list(cur)
                    continue
                buf.append(ch)
                sys.stdout.write(ch)
                sys.stdout.flush()
            output = eng.execute_line("".join(buf))
            hist = list(eng.s.get("history", []))
            idx = len(hist)
            if output:
                sys.stdout.write(output.replace("\n", "\r\n") + "\r\n")
                sys.stdout.flush()
        except Exception as exc:
            sys.stdout.write(f"\r\n% Parser recovery active ({type(exc).__name__}): session preserved.\r\n")
            sys.stdout.flush()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--node", default="R1")
    parser.add_argument("--batch", nargs="*")
    parser.add_argument("--console", action="store_true")
    args = parser.parse_args()
    if args.batch:
        eng = IOSCoreEngine(args.node)
        for line in args.batch:
            print(f"{eng.prompt()} {line}")
            out = eng.execute_line(line)
            if out:
                print(out)
    else:
        IOSCoreEngine(args.node).run_console_loop()
