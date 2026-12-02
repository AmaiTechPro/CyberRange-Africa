from __future__ import annotations

import ipaddress
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Set
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.contracts.phase_b_interfaces import DHCPEngineInterface
from app.ene.models.ene_models import ENENetworkSnapshot, ENETopologyGraph
from app.ene.models.phase_b_models import ENEDHCPState
from app.ene.repositories.ene_repositories import ConfigRegistryRepository
from app.ene.repositories.phase_b_repositories import DHCPRepository
from app.ene.schemas.phase_b_schemas import (
    DHCPDORARequest,
    DHCPDORAResponse,
    DHCPDORAStep,
    ENEFaultSignature,
    FaultSeverity,
    PacketFlowVerdict,
)


def _expand_excluded_ips(excluded_specs: List[str]) -> Set[str]:
    excluded: Set[str] = set()
    for spec in excluded_specs:
        parts = spec.split()
        try:
            if len(parts) == 1:
                excluded.add(str(ipaddress.IPv4Address(parts[0])))
            elif len(parts) == 2:
                start = int(ipaddress.IPv4Address(parts[0]))
                end = int(ipaddress.IPv4Address(parts[1]))
                if end >= start and (end - start) <= 4096:
                    for ip_int in range(start, end + 1):
                        excluded.add(str(ipaddress.IPv4Address(ip_int)))
        except ValueError:
            continue
    return excluded


class DHCPEngine(DHCPEngineInterface):
    """
    Engine 4: DHCP Server, Relay Agent & Lease Engine.
    Models pools, excluded-address ranges, DORA handshake (Discover -> Offer -> Request -> Ack),
    ip helper-address relay forwarding, pool utilization, and fault detection
    (pool exhaustion, overlapping pools, wrong default-router, relay misconfiguration).
    """

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.dhcp_repo = DHCPRepository(db)
        self.cfg_repo = ConfigRegistryRepository(db)

    async def sync_dhcp_state(
        self,
        session_id: UUID,
        snapshot: ENENetworkSnapshot,
        topology: ENETopologyGraph,
    ) -> ENEDHCPState:
        existing = await self.dhcp_repo.get_by_session(session_id)
        registries = await self.cfg_repo.list_by_session(session_id)

        pools: Dict[str, Any] = {}
        excluded_specs: List[str] = []
        relay_agents: Dict[str, Any] = {}
        faults: List[ENEFaultSignature] = []

        # Collect server IP addresses across all routers/L3 switches for relay target verification
        server_ips: Dict[str, str] = {}
        for dev in snapshot.devices:
            for if_name, idata in dev.interfaces_json.items():
                if not idata.get("admin_up", True):
                    continue
                ipv4_spec = idata.get("ipv4")
                if ipv4_spec:
                    ip_only = ipv4_spec.split()[0].split("/")[0]
                    server_ips[ip_only] = f"{dev.node_name}:{if_name}"

        for reg in registries:
            parsed = reg.parsed_running_json
            excluded_specs.extend(parsed.get("dhcp_excluded", []))

            for pool_name, pdata in parsed.get("dhcp_pools", {}).items():
                net_spec = pdata.get("network")
                cidr = None
                total_usable = 0
                if net_spec:
                    parts = net_spec.split()
                    try:
                        net = (
                            ipaddress.IPv4Network(f"{parts[0]}/{parts[1]}", strict=False)
                            if len(parts) == 2
                            else ipaddress.IPv4Network(parts[0], strict=False)
                        )
                        cidr = str(net)
                        total_usable = max(net.num_addresses - 2, 0)
                    except ValueError:
                        pass

                pool_key = f"{reg.node_name}:{pool_name}"
                pools[pool_key] = {
                    "server_node": reg.node_name,
                    "pool_name": pool_name,
                    "network_cidr": cidr,
                    "default_router": pdata.get("default_router"),
                    "dns_server": pdata.get("dns_server"),
                    "total_usable_hosts": total_usable,
                    "leased_count": 0,
                    "utilization_pct": 0.0,
                }

                # Check wrong default-router (outside pool subnet)
                gw = pdata.get("default_router")
                if cidr and gw:
                    try:
                        net_obj = ipaddress.IPv4Network(cidr)
                        gw_ip = ipaddress.IPv4Address(gw.split()[0])
                        if gw_ip not in net_obj or gw_ip in (net_obj.network_address, net_obj.broadcast_address):
                            faults.append(
                                ENEFaultSignature(
                                    engine="DHCP",
                                    fault_code="DHCP_WRONG_DEFAULT_GATEWAY",
                                    severity=FaultSeverity.CRITICAL,
                                    node_name=reg.node_name,
                                    summary=f"DHCP pool '{pool_name}' has invalid default-router {gw} for subnet {cidr}",
                                    root_cause=f"Default gateway {gw} does not belong to usable host range of {cidr}.",
                                    remediation_hint=f"Set 'default-router' inside {cidr} under 'ip dhcp pool {pool_name}'.",
                                    ccna_objective="4.3 Configure and verify DHCP client and relay",
                                )
                            )
                    except ValueError:
                        pass

            # Collect ip helper-address relays
            for if_name, idata in parsed.get("interfaces", {}).items():
                helpers = idata.get("dhcp_helper", [])
                if helpers:
                    relay_key = f"{reg.node_name}:{if_name}"
                    relay_agents[relay_key] = {
                        "node_name": reg.node_name,
                        "interface": if_name,
                        "ipv4": idata.get("ipv4"),
                        "helper_addresses": helpers,
                    }
                    for helper_ip in helpers:
                        if helper_ip not in server_ips:
                            faults.append(
                                ENEFaultSignature(
                                    engine="DHCP",
                                    fault_code="DHCP_RELAY_MISCONFIGURATION",
                                    severity=FaultSeverity.CRITICAL,
                                    node_name=reg.node_name,
                                    interface=if_name,
                                    summary=f"ip helper-address {helper_ip} on {reg.node_name}:{if_name} points to non-existent server IP",
                                    root_cause=f"No active interface in the topology owns DHCP server IP {helper_ip}.",
                                    remediation_hint=f"Verify DHCP server interface IP and update 'ip helper-address' on {reg.node_name}:{if_name}.",
                                    ccna_objective="4.3 Configure and verify DHCP client and relay",
                                )
                            )

        # Detect overlapping pools
        pool_items = list(pools.items())
        for i in range(len(pool_items)):
            for j in range(i + 1, len(pool_items)):
                k1, p1 = pool_items[i]
                k2, p2 = pool_items[j]
                if p1["network_cidr"] and p2["network_cidr"]:
                    n1 = ipaddress.IPv4Network(p1["network_cidr"])
                    n2 = ipaddress.IPv4Network(p2["network_cidr"])
                    if n1.overlaps(n2):
                        faults.append(
                            ENEFaultSignature(
                                engine="DHCP",
                                fault_code="DHCP_OVERLAPPING_POOLS",
                                severity=FaultSeverity.WARNING,
                                node_name=p1["server_node"],
                                summary=f"Overlapping DHCP pools detected: {k1} ({n1}) and {k2} ({n2})",
                                root_cause="Two DHCP pools serve overlapping IPv4 ranges, risking duplicate IP conflicts.",
                                remediation_hint="Configure distinct, non-overlapping subnets or exclude overlapping ranges.",
                                ccna_objective="4.3 Configure and verify DHCP client and relay",
                            )
                        )

        excluded_ips = _expand_excluded_ips(excluded_specs)
        bindings: List[Dict[str, Any]] = list(existing.bindings_json) if existing else []

        # Recompute pool utilization & detect exhaustion
        for pkey, pdata in pools.items():
            if not pdata["network_cidr"]:
                continue
            net = ipaddress.IPv4Network(pdata["network_cidr"])
            excluded_in_pool = sum(1 for ip in excluded_ips if ipaddress.IPv4Address(ip) in net)
            active_in_pool = sum(
                1 for b in bindings if b.get("pool_name") == pkey and b.get("status") == "ACTIVE"
            )
            allocatable = max(pdata["total_usable_hosts"] - excluded_in_pool, 0)
            pdata["leased_count"] = active_in_pool
            pdata["allocatable_hosts"] = allocatable
            pdata["utilization_pct"] = (
                round((active_in_pool / allocatable) * 100.0, 2) if allocatable > 0 else 100.0
            )
            if allocatable == 0 or active_in_pool >= allocatable:
                faults.append(
                    ENEFaultSignature(
                        engine="DHCP",
                        fault_code="DHCP_POOL_EXHAUSTION",
                        severity=FaultSeverity.CRITICAL,
                        node_name=pdata["server_node"],
                        summary=f"DHCP pool '{pkey}' has 0 available addresses remaining",
                        root_cause="All usable host addresses in the pool are either leased or excluded.",
                        remediation_hint="Expand subnet mask or reduce 'ip dhcp excluded-address' range.",
                        ccna_objective="4.3 Configure and verify DHCP client and relay",
                    )
                )

        stats = dict(existing.statistics_json) if existing else {
            "discovers": 0,
            "offers": 0,
            "requests": 0,
            "acks": 0,
            "naks": 0,
            "relayed_requests": 0,
        }
        stats["active_bindings"] = sum(1 for b in bindings if b.get("status") == "ACTIVE")
        stats["expired_bindings"] = sum(1 for b in bindings if b.get("status") == "EXPIRED")

        state = existing or ENEDHCPState(session_id=session_id)
        state.snapshot_revision = snapshot.revision
        state.pools_json = pools
        state.excluded_ranges_json = [{"spec": s} for s in excluded_specs]
        state.bindings_json = bindings
        state.relay_agents_json = relay_agents
        state.statistics_json = stats
        state.fault_signatures_json = [f.model_dump(mode="json") for f in faults]

        return await self.dhcp_repo.save(state)

    async def simulate_dora(
        self,
        session_id: UUID,
        request: DHCPDORARequest,
    ) -> DHCPDORAResponse:
        state = await self.dhcp_repo.get_by_session(session_id)
        if not state or not state.pools_json:
            verdict = PacketFlowVerdict(
                engine="DHCP",
                permitted=False,
                action="DHCP_FAIL_NO_SERVER",
                reason="No DHCP server pools configured in session.",
            )
            return DHCPDORAResponse(success=False, verdict=verdict)

        stats = dict(state.statistics_json)
        stats["discovers"] = stats.get("discovers", 0) + 1

        trace: List[DHCPDORAStep] = [
            DHCPDORAStep(
                step="DISCOVER",
                src_ip="0.0.0.0",
                dst_ip="255.255.255.255",
                src_mac=request.client_mac,
                detail=f"Client {request.client_node} broadcasts DHCPDISCOVER on VLAN {request.vlan_id}",
            )
        ]

        # Check if ingress interface has a relay agent (ip helper-address) or direct local pool
        relay_key = f"{request.ingress_switch_or_router}:{request.ingress_interface}"
        relay_info = state.relay_agents_json.get(relay_key)
        via_relay = False
        giaddr: Optional[str] = None
        target_subnet: Optional[ipaddress.IPv4Network] = None

        if relay_info and relay_info.get("ipv4"):
            parts = relay_info["ipv4"].split()
            iface_obj = (
                ipaddress.IPv4Interface(f"{parts[0]}/{parts[1]}")
                if len(parts) == 2
                else ipaddress.IPv4Interface(parts[0])
            )
            giaddr = str(iface_obj.ip)
            target_subnet = iface_obj.network
            via_relay = True
            stats["relayed_requests"] = stats.get("relayed_requests", 0) + 1

        # Match pool either by relay giaddr subnet or first matching configured pool
        matched_pool_key: Optional[str] = None
        matched_pool: Optional[Dict[str, Any]] = None
        for pkey, pdata in state.pools_json.items():
            if not pdata.get("network_cidr"):
                continue
            pnet = ipaddress.IPv4Network(pdata["network_cidr"])
            if target_subnet and pnet == target_subnet:
                matched_pool_key = pkey
                matched_pool = pdata
                break
            if not target_subnet:
                matched_pool_key = pkey
                matched_pool = pdata
                break

        if not matched_pool or not matched_pool_key:
            stats["naks"] = stats.get("naks", 0) + 1
            state.statistics_json = stats
            await self.dhcp_repo.save(state)
            verdict = PacketFlowVerdict(
                engine="DHCP",
                permitted=False,
                action="DHCP_FAIL_NO_MATCHING_POOL",
                reason="No DHCP pool matches client broadcast domain or relay giaddr.",
            )
            return DHCPDORAResponse(success=False, dora_trace=trace, verdict=verdict)

        net = ipaddress.IPv4Network(matched_pool["network_cidr"])
        excluded_ips = _expand_excluded_ips([e["spec"] for e in state.excluded_ranges_json])
        used_ips = {b["ip_address"] for b in state.bindings_json if b.get("status") == "ACTIVE"}
        if matched_pool.get("default_router"):
            used_ips.add(matched_pool["default_router"].split()[0])

        # Reuse existing active lease for same MAC if present
        existing_binding = next(
            (
                b
                for b in state.bindings_json
                if b["client_mac"] == request.client_mac
                and b["pool_name"] == matched_pool_key
                and b["status"] == "ACTIVE"
            ),
            None,
        )

        offered_ip: Optional[str] = existing_binding["ip_address"] if existing_binding else None
        if not offered_ip:
            for host in net.hosts():
                h_str = str(host)
                if h_str not in excluded_ips and h_str not in used_ips:
                    offered_ip = h_str
                    break

        if not offered_ip:
            stats["naks"] = stats.get("naks", 0) + 1
            state.statistics_json = stats
            await self.dhcp_repo.save(state)
            verdict = PacketFlowVerdict(
                engine="DHCP",
                permitted=False,
                action="DHCP_FAIL_POOL_EXHAUSTED",
                reason=f"Pool '{matched_pool_key}' ({net}) is exhausted.",
            )
            return DHCPDORAResponse(success=False, pool_name=matched_pool_key, dora_trace=trace, verdict=verdict)

        server_id = matched_pool.get("default_router") or str(next(net.hosts()))
        stats["offers"] = stats.get("offers", 0) + 1
        stats["requests"] = stats.get("requests", 0) + 1
        stats["acks"] = stats.get("acks", 0) + 1

        trace.extend(
            [
                DHCPDORAStep(
                    step="OFFER",
                    src_ip=server_id,
                    dst_ip=giaddr or "255.255.255.255",
                    src_mac=request.client_mac,
                    via_relay=via_relay,
                    giaddr=giaddr,
                    offered_ip=offered_ip,
                    gateway=matched_pool.get("default_router"),
                    dns_server=matched_pool.get("dns_server"),
                    detail=f"DHCP Server ({matched_pool['server_node']}) offers {offered_ip}/{net.prefixlen}",
                ),
                DHCPDORAStep(
                    step="REQUEST",
                    src_ip="0.0.0.0",
                    dst_ip="255.255.255.255",
                    src_mac=request.client_mac,
                    via_relay=via_relay,
                    giaddr=giaddr,
                    offered_ip=offered_ip,
                    detail=f"Client {request.client_node} requests lease for {offered_ip}",
                ),
                DHCPDORAStep(
                    step="ACK",
                    src_ip=server_id,
                    dst_ip=giaddr or offered_ip,
                    src_mac=request.client_mac,
                    via_relay=via_relay,
                    giaddr=giaddr,
                    offered_ip=offered_ip,
                    gateway=matched_pool.get("default_router"),
                    dns_server=matched_pool.get("dns_server"),
                    detail=f"DHCP Server commits lease {offered_ip} to {request.client_mac}",
                ),
            ]
        )

        if not existing_binding:
            expires = (datetime.now(timezone.utc) + timedelta(seconds=request.lease_seconds)).isoformat()
            bindings = list(state.bindings_json)
            bindings.append(
                {
                    "ip_address": offered_ip,
                    "client_mac": request.client_mac,
                    "client_node": request.client_node,
                    "pool_name": matched_pool_key,
                    "lease_expires_at": expires,
                    "status": "ACTIVE",
                }
            )
            state.bindings_json = bindings

        stats["active_bindings"] = sum(1 for b in state.bindings_json if b.get("status") == "ACTIVE")
        state.statistics_json = stats
        await self.dhcp_repo.save(state)

        verdict = PacketFlowVerdict(
            engine="DHCP",
            permitted=True,
            action="DHCP_LEASE_BOUND",
            reason=f"Host {request.client_node} obtained {offered_ip}/{net.prefixlen} via DORA.",
            matched_rule_or_state=matched_pool_key,
            metadata={"via_relay": via_relay, "giaddr": giaddr},
        )
        return DHCPDORAResponse(
            success=True,
            assigned_ip=offered_ip,
            subnet_mask=str(net.netmask),
            default_gateway=matched_pool.get("default_router"),
            dns_server=matched_pool.get("dns_server"),
            pool_name=matched_pool_key,
            dora_trace=trace,
            verdict=verdict,
        )

    async def evaluate_packet_flow(self, session_id: UUID, **kwargs) -> PacketFlowVerdict:
        req = DHCPDORARequest(**kwargs)
        resp = await self.simulate_dora(session_id, req)
        return resp.verdict

    async def collect_fault_signatures(self, session_id: UUID) -> List[ENEFaultSignature]:
        state = await self.dhcp_repo.get_by_session(session_id)
        if not state:
            return []
        return [ENEFaultSignature.model_validate(f) for f in state.fault_signatures_json]
