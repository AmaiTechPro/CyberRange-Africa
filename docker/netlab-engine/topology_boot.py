#!/usr/bin/env python3
import json
import os
import shutil
import subprocess
from pathlib import Path

STATE_ROOT = Path("/var/lib/netlab")
FRR_ETC = Path("/etc/frr")

DEFAULT_TOPOLOGY = {
    "nodes": [
        {"id": "R1", "hostname": "R1", "role": "router", "startup_config": []},
        {"id": "SW1", "hostname": "SW1", "role": "switch", "startup_config": []},
        {"id": "PC1", "hostname": "PC1", "role": "pc", "startup_config": []},
    ],
    "links": [
        {"id": "L1", "source_node": "R1", "source_if": "Gi0/0", "target_node": "SW1", "target_if": "Gi0/1", "link_type": "trunk"},
        {"id": "L2", "source_node": "SW1", "source_if": "Gi0/2", "target_node": "PC1", "target_if": "eth0", "link_type": "access"},
    ],
}

ROUTER_ROLES = {
    "router", "isr", "isr4321", "isr4331", "isr4351", "enterprise_router",
    "edge_router", "isp_router", "bgp_router", "mpls_router", "dmvpn_hub",
    "dmvpn_spoke", "branch_router", "core_router", "pe_router", "p_router",
    "rr_router", "route_reflector", "mpls_core", "bgp_edge", "carrier_gateway",
    "virtual_router", "gre_router", "tunnel_hub", "ipsec_gateway",
    "remote_access_gateway", "wan_cloud", "isp_cloud", "mpls_cloud",
    "frame_relay_cloud", "metro_ethernet_cloud", "site_to_site_cloud",
    "provider_edge", "provider_core", "load_balancer"
}

L3_SWITCH_ROLES = {
    "l3_switch", "multilayer_switch", "distribution_switch", "core_switch",
    "catalyst_3560", "catalyst_3850", "catalyst_9300", "spine_switch", "leaf_switch"
}

L2_SWITCH_ROLES = {
    "switch", "l2_switch", "access_switch", "catalyst_2960", "carrier_switch"
}

FIREWALL_ROLES = {
    "firewall", "asa", "asa_5505", "asa_5506", "asa_5510", "asa_5525",
    "ngfw", "perimeter_firewall", "branch_firewall", "zone_firewall",
    "security_appliance", "vpn_concentrator"
}

WLC_ROLES = {
    "wlc", "cisco_wlc", "wlc_9800", "wireless_router", "home_router",
    "lightweight_ap", "autonomous_ap", "ap"
}

LINUX_HOST_ROLES = {
    "linux_host", "netconf_controller", "restconf_controller",
    "ansible_controller", "python_host", "automation_gateway",
    "telemetry_collector", "container_host", "hypervisor", "storage_node",
    "ids", "ips", "cybersecurity_sensor", "soc_collector", "siem_node"
}


def run(cmd: list[str], check: bool = False) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, text=True, capture_output=True, check=check)


def netns_run(ns: str, cmd: list[str], check: bool = False) -> subprocess.CompletedProcess:
    return run(["ip", "netns", "exec", ns] + cmd, check=check)


def normalize_if(if_name: str) -> str:
    return (
        if_name.replace("GigabitEthernet", "Gi")
        .replace("FastEthernet", "Fa")
        .replace("TenGigabitEthernet", "Te")
        .replace("Loopback", "Lo")
        .replace("Tunnel", "Tu")
        .replace("Port-channel", "Po")
        .replace("Serial", "Se")
        .replace("Management", "Mgmt")
        .replace("/", "_")
    )


def load_topology() -> dict:
    raw = os.environ.get("TOPOLOGY_JSON", "").strip()
    if raw:
        return json.loads(raw)
    topo_path = Path("/etc/netlab/topology.json")
    if topo_path.exists():
        return json.loads(topo_path.read_text())
    return DEFAULT_TOPOLOGY


def setup_frr_namespace(ns: str, hostname: str):
    ns_dir = FRR_ETC / ns
    ns_dir.mkdir(parents=True, exist_ok=True)
    daemons_cfg = (
        "zebra=yes\n"
        "bgpd=yes\n"
        "ospfd=yes\n"
        "ospf6d=yes\n"
        "eigrpd=yes\n"
        "ldpd=yes\n"
        "bfdd=yes\n"
        "staticd=yes\n"
        "nhrpd=yes\n"
        "vtysh_enable=yes\n"
    )
    (ns_dir / "daemons").write_text(daemons_cfg)
    (ns_dir / "vtysh.conf").write_text(f"service integrated-vtysh-config\nhostname {hostname}\n")
    (ns_dir / "frr.conf").write_text(f"frr defaults traditional\nhostname {hostname}\nlog syslog informational\n!\nline vty\n!\n")
    shutil.chown(ns_dir, user="frr", group="frr")
    for f in ns_dir.iterdir():
        shutil.chown(f, user="frr", group="frr")

    run_dir = Path(f"/var/run/frr/{ns}")
    run_dir.mkdir(parents=True, exist_ok=True)
    shutil.chown(run_dir, user="frr", group="frr")

    daemons = [
        ["/usr/lib/frr/zebra", "-N", ns, "-d", "-A", "127.0.0.1"],
        ["/usr/lib/frr/staticd", "-N", ns, "-d", "-A", "127.0.0.1"],
        ["/usr/lib/frr/ospfd", "-N", ns, "-d", "-A", "127.0.0.1"],
        ["/usr/lib/frr/ospf6d", "-N", ns, "-d", "-A", "127.0.0.1"],
        ["/usr/lib/frr/eigrpd", "-N", ns, "-d", "-A", "127.0.0.1"],
        ["/usr/lib/frr/bgpd", "-N", ns, "-d", "-A", "127.0.0.1"],
        ["/usr/lib/frr/bfdd", "-N", ns, "-d", "-A", "127.0.0.1"],
    ]
    for d in daemons:
        if Path(d[0]).exists():
            run(d)


def compile_topology(topo: dict):
    STATE_ROOT.mkdir(parents=True, exist_ok=True)
    nodes = topo.get("nodes", [])
    links = topo.get("links", [])

    for node in nodes:
        ns = node["id"]
        hostname = node.get("hostname", ns)
        role = node.get("role", "router").lower()

        run(["ip", "netns", "del", ns])
        run(["ip", "netns", "add", ns], check=True)
        netns_run(ns, ["ip", "link", "set", "lo", "up"])

        node_state_dir = STATE_ROOT / ns
        node_state_dir.mkdir(parents=True, exist_ok=True)
        (node_state_dir / "meta.json").write_text(json.dumps(node, indent=2))

        if role in ROUTER_ROLES or role in L3_SWITCH_ROLES or role in FIREWALL_ROLES:
            netns_run(ns, ["sysctl", "-w", "net.ipv4.ip_forward=1"])
            netns_run(ns, ["sysctl", "-w", "net.ipv6.conf.all.forwarding=1"])
            netns_run(ns, ["sysctl", "-w", "net.mpls.platform_labels=1048575"])
            setup_frr_namespace(ns, hostname)
        elif role in L2_SWITCH_ROLES:
            netns_run(ns, ["ip", "link", "add", "name", "br0", "type", "bridge", "vlan_filtering", "1", "stp_state", "1"])
            netns_run(ns, ["ip", "link", "set", "br0", "up"])

    for idx, link in enumerate(links):
        src_ns = link["source_node"]
        dst_ns = link["target_node"]
        src_if = normalize_if(link["source_if"])
        dst_if = normalize_if(link["target_if"])
        tmp_a = f"veth{idx}a"
        tmp_b = f"veth{idx}b"

        run(["ip", "link", "del", tmp_a])
        run(["ip", "link", "add", tmp_a, "type", "veth", "peer", "name", tmp_b], check=True)
        run(["ip", "link", "set", tmp_a, "netns", src_ns, "name", src_if], check=True)
        run(["ip", "link", "set", tmp_b, "netns", dst_ns, "name", dst_if], check=True)

        netns_run(src_ns, ["ip", "link", "set", src_if, "up"])
        netns_run(dst_ns, ["ip", "link", "set", dst_if, "up"])

        for ns_id, if_n in ((src_ns, src_if), (dst_ns, dst_if)):
            meta = json.loads((STATE_ROOT / ns_id / "meta.json").read_text())
            if meta.get("role", "").lower() in L2_SWITCH_ROLES:
                netns_run(ns_id, ["ip", "link", "set", if_n, "master", "br0"])
                netns_run(ns_id, ["bridge", "vlan", "add", "dev", if_n, "vid", "1", "pvid", "untagged"])

        delay_ms = link.get("delay_ms", 0)
        loss_pct = link.get("loss_pct", 0)
        if delay_ms or loss_pct:
            netem_args = ["tc", "qdisc", "add", "dev", src_if, "root", "netem"]
            if delay_ms:
                netem_args += ["delay", f"{delay_ms}ms"]
            if loss_pct:
                netem_args += ["loss", f"{loss_pct}%"]
            netns_run(src_ns, netem_args)

    for node in nodes:
        ns = node["id"]
        role = node.get("role", "router").lower()
        if role not in LINUX_HOST_ROLES:
            startup_cmds = node.get("startup_config", [])
            startup_file = STATE_ROOT / ns / "startup_cmds.txt"
            startup_file.write_text("\n".join(startup_cmds))
            run(["/usr/local/bin/cisco_shell", "--node", ns, "--init"])


if __name__ == "__main__":
    topology = load_topology()
    compile_topology(topology)
    print(f"[netlab-engine] Compiled {len(topology.get('nodes', []))} nodes and {len(topology.get('links', []))} links.")
