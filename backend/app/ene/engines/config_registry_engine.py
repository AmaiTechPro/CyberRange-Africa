from __future__ import annotations

import hashlib
import re
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.contracts.engine_interfaces import ConfigurationRegistryInterface
from app.ene.models.ene_models import (
    ENECommandHistory,
    ENEConfigRegistry,
    ENEConfigRevision,
)
from app.ene.repositories.ene_repositories import ConfigRegistryRepository
from app.ene.schemas.ene_schemas import ParsedIOSConfig


def _sha256(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


class ConfigurationRegistryEngine(ConfigurationRegistryInterface):
    """
    Engine 0: Configuration Registry Engine.
    Maintains strict separation between declarative Cisco IOS-XE configuration
    (running-config, startup-config, NVRAM commits, command history, rollbacks)
    and operational runtime state handled by Engine 1.
    """

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = ConfigRegistryRepository(db)

    def parse_ios_config(self, raw_text: str, default_hostname: str = "Router") -> ParsedIOSConfig:
        parsed = ParsedIOSConfig(hostname=default_hostname)
        context: str = "global"
        current_id: Optional[str] = None

        for raw_line in raw_text.splitlines():
            line = raw_line.strip()
            if not line or line.startswith("!"):
                if line == "!":
                    context = "global"
                    current_id = None
                continue

            if line == "exit" or line == "end":
                context = "global"
                current_id = None
                continue

            # Global stanzas
            if line.startswith("hostname "):
                parsed.hostname = line.split(maxsplit=1)[1]
                context = "global"
                continue
            if line == "no ip routing":
                parsed.ip_routing = False
                continue
            if line == "ip routing":
                parsed.ip_routing = True
                continue

            # Interface block
            if line.startswith("interface "):
                if_name = line.split(maxsplit=1)[1]
                context = "interface"
                current_id = if_name
                parsed.interfaces.setdefault(
                    if_name,
                    {
                        "admin_up": True,
                        "ipv4": None,
                        "ipv6": [],
                        "switchport_mode": "routed",
                        "access_vlan": 1,
                        "native_vlan": 1,
                        "allowed_vlans": "1-4094",
                        "encapsulation_dot1q": None,
                        "nat_role": None,
                        "acl_in": None,
                        "acl_out": None,
                        "dhcp_helper": [],
                        "hsrp": {},
                        "ospf_area": None,
                        "ospf_network_type": None,
                    },
                )
                continue

            # VLAN block
            if line.startswith("vlan "):
                vlan_str = line.split(maxsplit=1)[1]
                if vlan_str.isdigit():
                    vid = int(vlan_str)
                    context = "vlan"
                    current_id = str(vid)
                    parsed.vlans.setdefault(vid, {"name": f"VLAN{vid:04d}", "state": "active"})
                continue

            # OSPF block
            if line.startswith("router ospf "):
                pid = line.split()[2]
                context = "ospf"
                current_id = pid
                parsed.ospf.setdefault(pid, {"router_id": None, "networks": [], "passive_interfaces": []})
                continue

            # EIGRP block
            if line.startswith("router eigrp "):
                asn = line.split()[2]
                context = "eigrp"
                current_id = asn
                parsed.eigrp.setdefault(asn, {"networks": [], "no_auto_summary": True})
                continue

            # BGP block
            if line.startswith("router bgp "):
                asn = line.split()[2]
                context = "bgp"
                current_id = asn
                parsed.bgp.setdefault(asn, {"router_id": None, "neighbors": {}, "networks": []})
                continue

            # DHCP Pool block
            if line.startswith("ip dhcp pool "):
                pool = line.split("ip dhcp pool ", 1)[1]
                context = "dhcp"
                current_id = pool
                parsed.dhcp_pools.setdefault(pool, {"network": None, "default_router": None, "dns_server": None})
                continue

            if line.startswith("ip dhcp excluded-address "):
                parsed.dhcp_excluded.append(line.split("ip dhcp excluded-address ", 1)[1])
                continue

            # Route-map block
            if line.startswith("route-map "):
                parts = line.split()
                rm_name = parts[1]
                action = parts[2] if len(parts) > 2 else "permit"
                seq = int(parts[3]) if len(parts) > 3 and parts[3].isdigit() else 10
                context = "route-map"
                current_id = f"{rm_name}:{seq}"
                parsed.route_maps.setdefault(rm_name, []).append(
                    {"seq": seq, "action": action, "matches": [], "sets": []}
                )
                continue

            # Object-group block
            if line.startswith("object-group "):
                og_key = line.split("object-group ", 1)[1]
                context = "object-group"
                current_id = og_key
                parsed.object_groups.setdefault(og_key, {"entries": []})
                continue

            # Static route
            if line.startswith("ip route "):
                parts = line.split()
                if len(parts) >= 5:
                    parsed.static_routes.append(
                        {
                            "prefix": parts[2],
                            "mask": parts[3],
                            "next_hop": parts[4],
                            "ad": int(parts[5]) if len(parts) > 5 and parts[5].isdigit() else 1,
                        }
                    )
                continue

            # Standard / Extended ACLs
            if line.startswith("access-list "):
                parts = line.split(maxsplit=2)
                if len(parts) >= 3:
                    parsed.acls.setdefault(parts[1], []).append({"rule": parts[2]})
                continue
            if line.startswith("ip access-list "):
                parts = line.split()
                acl_name = parts[-1]
                context = "named-acl"
                current_id = acl_name
                parsed.acls.setdefault(acl_name, [])
                continue

            # NAT statements
            if line.startswith("ip nat "):
                parsed.nat_rules.append({"statement": line})
                continue

            # Sub-context statements
            if context == "interface" and current_id:
                iface = parsed.interfaces[current_id]
                if line == "shutdown":
                    iface["admin_up"] = False
                elif line == "no shutdown":
                    iface["admin_up"] = True
                elif line.startswith("ip address "):
                    iface["ipv4"] = line.split("ip address ", 1)[1]
                elif line.startswith("ipv6 address "):
                    iface["ipv6"].append(line.split("ipv6 address ", 1)[1])
                elif line.startswith("switchport mode "):
                    iface["switchport_mode"] = line.split("switchport mode ", 1)[1]
                elif line.startswith("switchport access vlan "):
                    iface["access_vlan"] = int(line.split()[-1])
                elif line.startswith("switchport trunk native vlan "):
                    iface["native_vlan"] = int(line.split()[-1])
                elif line.startswith("switchport trunk allowed vlan "):
                    iface["allowed_vlans"] = line.split("switchport trunk allowed vlan ", 1)[1]
                elif line.startswith("encapsulation dot1Q "):
                    iface["encapsulation_dot1q"] = int(line.split()[-1])
                elif line == "ip nat inside":
                    iface["nat_role"] = "inside"
                elif line == "ip nat outside":
                    iface["nat_role"] = "outside"
                elif line.startswith("ip access-group "):
                    parts = line.split()
                    if len(parts) >= 4 and parts[3] == "in":
                        iface["acl_in"] = parts[2]
                    elif len(parts) >= 4 and parts[3] == "out":
                        iface["acl_out"] = parts[2]
                elif line.startswith("ip helper-address "):
                    iface["dhcp_helper"].append(line.split()[-1])
                elif line.startswith("standby "):
                    m = re.match(r"standby\s+(\d+)\s+(.+)", line)
                    if m:
                        grp = m.group(1)
                        iface["hsrp"].setdefault(grp, []).append(m.group(2))
                elif line.startswith("ip ospf ") and " area " in line:
                    iface["ospf_area"] = line.split(" area ")[-1].strip()
                elif line.startswith("ip ospf network "):
                    iface["ospf_network_type"] = line.split("ip ospf network ", 1)[1]
                continue

            if context == "vlan" and current_id:
                vid = int(current_id)
                if line.startswith("name "):
                    parsed.vlans[vid]["name"] = line.split("name ", 1)[1]
                continue

            if context == "ospf" and current_id:
                ospf_proc = parsed.ospf[current_id]
                if line.startswith("router-id "):
                    ospf_proc["router_id"] = line.split()[-1]
                elif line.startswith("network "):
                    ospf_proc["networks"].append(line.split("network ", 1)[1])
                elif line.startswith("passive-interface "):
                    ospf_proc["passive_interfaces"].append(line.split()[-1])
                continue

            if context == "dhcp" and current_id:
                pool = parsed.dhcp_pools[current_id]
                if line.startswith("network "):
                    pool["network"] = line.split("network ", 1)[1]
                elif line.startswith("default-router "):
                    pool["default_router"] = line.split("default-router ", 1)[1]
                elif line.startswith("dns-server "):
                    pool["dns_server"] = line.split("dns-server ", 1)[1]
                continue

            if context == "named-acl" and current_id:
                parsed.acls[current_id].append({"rule": line})
                continue

            if context == "route-map" and current_id:
                rm_name, seq_str = current_id.split(":")
                seq_num = int(seq_str)
                for entry in parsed.route_maps.get(rm_name, []):
                    if entry["seq"] == seq_num:
                        if line.startswith("match "):
                            entry["matches"].append(line)
                        elif line.startswith("set "):
                            entry["sets"].append(line)
                continue

            if context == "object-group" and current_id:
                parsed.object_groups[current_id]["entries"].append(line)
                continue

            parsed.raw_unparsed_lines.append(line)

        return parsed

    def render_ios_config(self, parsed: ParsedIOSConfig) -> str:
        lines: List[str] = ["!", f"hostname {parsed.hostname}", "!"]
        if not parsed.ip_routing:
            lines.append("no ip routing")

        for excl in parsed.dhcp_excluded:
            lines.append(f"ip dhcp excluded-address {excl}")

        for pool_name, pool in parsed.dhcp_pools.items():
            lines.append(f"ip dhcp pool {pool_name}")
            if pool.get("network"):
                lines.append(f" network {pool['network']}")
            if pool.get("default_router"):
                lines.append(f" default-router {pool['default_router']}")
            if pool.get("dns_server"):
                lines.append(f" dns-server {pool['dns_server']}")
            lines.append("!")

        for vid, vdata in sorted(parsed.vlans.items()):
            lines.append(f"vlan {vid}")
            lines.append(f" name {vdata.get('name', f'VLAN{vid:04d}')}")
            lines.append("!")

        for if_name, iface in parsed.interfaces.items():
            lines.append(f"interface {if_name}")
            if iface.get("encapsulation_dot1q") is not None:
                lines.append(f" encapsulation dot1Q {iface['encapsulation_dot1q']}")
            if iface.get("switchport_mode") != "routed":
                lines.append(f" switchport mode {iface['switchport_mode']}")
                if iface.get("switchport_mode") == "access":
                    lines.append(f" switchport access vlan {iface.get('access_vlan', 1)}")
                elif iface.get("switchport_mode") == "trunk":
                    lines.append(f" switchport trunk native vlan {iface.get('native_vlan', 1)}")
                    lines.append(f" switchport trunk allowed vlan {iface.get('allowed_vlans', '1-4094')}")
            if iface.get("ipv4"):
                lines.append(f" ip address {iface['ipv4']}")
            for v6 in iface.get("ipv6", []):
                lines.append(f" ipv6 address {v6}")
            if iface.get("nat_role") in ("inside", "outside"):
                lines.append(f" ip nat {iface['nat_role']}")
            if iface.get("acl_in"):
                lines.append(f" ip access-group {iface['acl_in']} in")
            if iface.get("acl_out"):
                lines.append(f" ip access-group {iface['acl_out']} out")
            for helper in iface.get("dhcp_helper", []):
                lines.append(f" ip helper-address {helper}")
            for grp, stmts in iface.get("hsrp", {}).items():
                for st in stmts:
                    lines.append(f" standby {grp} {st}")
            if iface.get("ospf_network_type"):
                lines.append(f" ip ospf network {iface['ospf_network_type']}")
            if iface.get("ospf_area") is not None:
                lines.append(f" ip ospf 1 area {iface['ospf_area']}")
            lines.append(" no shutdown" if iface.get("admin_up", True) else " shutdown")
            lines.append("!")

        for pid, odata in parsed.ospf.items():
            lines.append(f"router ospf {pid}")
            if odata.get("router_id"):
                lines.append(f" router-id {odata['router_id']}")
            for passive in odata.get("passive_interfaces", []):
                lines.append(f" passive-interface {passive}")
            for net in odata.get("networks", []):
                lines.append(f" network {net}")
            lines.append("!")

        for sr in parsed.static_routes:
            ad_part = f" {sr['ad']}" if sr.get("ad", 1) != 1 else ""
            lines.append(f"ip route {sr['prefix']} {sr['mask']} {sr['next_hop']}{ad_part}")

        for nat_rule in parsed.nat_rules:
            lines.append(nat_rule["statement"])

        for acl_name, entries in parsed.acls.items():
            if acl_name.isdigit():
                for e in entries:
                    lines.append(f"access-list {acl_name} {e['rule']}")
            else:
                lines.append(f"ip access-list extended {acl_name}")
                for e in entries:
                    lines.append(f" {e['rule']}")
                lines.append("!")

        for rm_name, entries in parsed.route_maps.items():
            for entry in entries:
                lines.append(f"route-map {rm_name} {entry['action']} {entry['seq']}")
                for m in entry.get("matches", []):
                    lines.append(f" {m}")
                for s in entry.get("sets", []):
                    lines.append(f" {s}")
                lines.append("!")

        lines.append("end")
        return "\n".join(lines) + "\n"

    async def initialize_device(
        self,
        session_id: UUID,
        node_name: str,
        device_role: str = "router",
        startup_config_text: str = "",
    ) -> ENEConfigRegistry:
        existing = await self.repo.get_by_session_and_node(session_id, node_name)
        if existing:
            return existing

        base_text = startup_config_text.strip() or f"!\nhostname {node_name}\n!\nend\n"
        parsed = self.parse_ios_config(base_text, default_hostname=node_name)
        canonical_text = self.render_ios_config(parsed)
        cfg_hash = _sha256(canonical_text)

        registry = ENEConfigRegistry(
            session_id=session_id,
            node_name=node_name,
            device_role=device_role,
            running_config_text=canonical_text,
            startup_config_text=canonical_text,
            parsed_running_json=parsed.model_dump(),
            parsed_startup_json=parsed.model_dump(),
            running_hash=cfg_hash,
            startup_hash=cfg_hash,
            is_dirty=False,
            current_revision=1,
        )
        registry = await self.repo.save_registry(registry)

        initial_rev = ENEConfigRevision(
            registry_id=registry.id,
            revision_number=1,
            target_store="STARTUP",
            action_label="Initial boot startup-config",
            config_text=canonical_text,
            parsed_config_json=parsed.model_dump(),
            config_hash=cfg_hash,
            created_by="system",
        )
        await self.repo.add_revision(initial_rev)
        return registry

    async def apply_commands(
        self,
        session_id: UUID,
        node_name: str,
        commands: List[str],
        cli_mode: str = "config",
        actor: str = "student",
    ) -> ENEConfigRegistry:
        registry = await self.repo.get_by_session_and_node(session_id, node_name)
        if not registry:
            registry = await self.initialize_device(session_id, node_name)

        seq = await self.repo.next_command_sequence(registry.id)
        for cmd in commands:
            clean_cmd = cmd.strip()
            if not clean_cmd:
                continue
            await self.repo.append_command(
                ENECommandHistory(
                    registry_id=registry.id,
                    sequence_num=seq,
                    cli_mode=cli_mode,
                    command_text=clean_cmd,
                    accepted=True,
                    actor=actor,
                )
            )
            seq += 1

        # Re-parse combined running-config + newly applied IOS configuration lines
        base_lines = [
            ln for ln in registry.running_config_text.splitlines() if ln.strip() != "end"
        ]
        merged_raw = "\n".join(base_lines + commands + ["end"])
        parsed = self.parse_ios_config(merged_raw, default_hostname=node_name)
        rendered = self.render_ios_config(parsed)
        new_hash = _sha256(rendered)

        registry.running_config_text = rendered
        registry.parsed_running_json = parsed.model_dump()
        registry.running_hash = new_hash
        registry.is_dirty = registry.running_hash != registry.startup_hash
        registry.current_revision += 1

        registry = await self.repo.save_registry(registry)
        await self.repo.add_revision(
            ENEConfigRevision(
                registry_id=registry.id,
                revision_number=registry.current_revision,
                target_store="RUNNING",
                action_label=f"CLI update ({len(commands)} commands)",
                config_text=rendered,
                parsed_config_json=parsed.model_dump(),
                config_hash=new_hash,
                created_by=actor,
            )
        )
        return registry

    async def copy_running_to_startup(
        self,
        session_id: UUID,
        node_name: str,
        actor: str = "student",
        label: str = "write memory",
    ) -> ENEConfigRevision:
        registry = await self.repo.get_by_session_and_node(session_id, node_name)
        if not registry:
            registry = await self.initialize_device(session_id, node_name)

        registry.startup_config_text = registry.running_config_text
        registry.parsed_startup_json = dict(registry.parsed_running_json)
        registry.startup_hash = registry.running_hash
        registry.is_dirty = False
        registry.current_revision += 1
        await self.repo.save_registry(registry)

        return await self.repo.add_revision(
            ENEConfigRevision(
                registry_id=registry.id,
                revision_number=registry.current_revision,
                target_store="STARTUP",
                action_label=label,
                config_text=registry.startup_config_text,
                parsed_config_json=registry.parsed_startup_json,
                config_hash=registry.startup_hash,
                created_by=actor,
            )
        )

    async def reload_device(
        self,
        session_id: UUID,
        node_name: str,
        actor: str = "student",
    ) -> ENEConfigRegistry:
        registry = await self.repo.get_by_session_and_node(session_id, node_name)
        if not registry:
            return await self.initialize_device(session_id, node_name)

        registry.running_config_text = registry.startup_config_text
        registry.parsed_running_json = dict(registry.parsed_startup_json)
        registry.running_hash = registry.startup_hash
        registry.is_dirty = False
        registry.current_revision += 1
        registry = await self.repo.save_registry(registry)

        await self.repo.add_revision(
            ENEConfigRevision(
                registry_id=registry.id,
                revision_number=registry.current_revision,
                target_store="RUNNING",
                action_label="reload (restored startup-config)",
                config_text=registry.running_config_text,
                parsed_config_json=registry.parsed_running_json,
                config_hash=registry.running_hash,
                created_by=actor,
            )
        )
        return registry

    async def rollback_to_revision(
        self,
        session_id: UUID,
        node_name: str,
        target_revision: int,
        actor: str = "student",
    ) -> ENEConfigRegistry:
        registry = await self.repo.get_by_session_and_node(session_id, node_name)
        if not registry:
            raise ValueError(f"Device '{node_name}' not found in configuration registry.")

        rev = await self.repo.get_revision(registry.id, target_revision)
        if not rev:
            raise ValueError(f"Revision {target_revision} not found for '{node_name}'.")

        registry.running_config_text = rev.config_text
        registry.parsed_running_json = dict(rev.parsed_config_json)
        registry.running_hash = rev.config_hash
        registry.is_dirty = registry.running_hash != registry.startup_hash
        registry.current_revision += 1
        registry = await self.repo.save_registry(registry)

        await self.repo.add_revision(
            ENEConfigRevision(
                registry_id=registry.id,
                revision_number=registry.current_revision,
                target_store="RUNNING",
                action_label=f"rollback to revision {target_revision}",
                config_text=registry.running_config_text,
                parsed_config_json=registry.parsed_running_json,
                config_hash=registry.running_hash,
                created_by=actor,
            )
        )
        return registry
