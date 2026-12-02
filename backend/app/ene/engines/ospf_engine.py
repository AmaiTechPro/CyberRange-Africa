from __future__ import annotations

import heapq
import ipaddress
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.contracts.phase_c_interfaces import OSPFEngineInterface
from app.ene.engines.acl_engine import ACLEngine
from app.ene.models.ene_models import ENENetworkSnapshot, ENETopologyGraph
from app.ene.models.phase_c_models import ENEOSPFState
from app.ene.repositories.ene_repositories import ConfigRegistryRepository
from app.ene.repositories.phase_c_repositories import OSPFRepository
from app.ene.schemas.phase_b_schemas import ACLPacketEvalRequest, FaultSeverity, PacketFlowVerdict
from app.ene.schemas.phase_c_schemas import (
    OSPFNeighborEntry,
    OSPFNeighborFSMState,
    OSPFRouteResolutionRequest,
    OSPFRouteResolutionResponse,
    PhaseCFaultSignature,
)


def _wildcard_contains(ip_str: str, net_str: str, wildcard_str: str) -> bool:
    try:
        ip_int = int(ipaddress.IPv4Address(ip_str))
        net_int = int(ipaddress.IPv4Address(net_str))
        wc_int = int(ipaddress.IPv4Address(wildcard_str))
        return (ip_int & ~wc_int) == (net_int & ~wc_int)
    except ValueError:
        return False


def _default_ospf_cost(if_name: str, ref_bw_mbps: int = 100) -> int:
    lower = if_name.lower()
    if lower.startswith("loopback") or lower.startswith("lo"):
        return 1
    if lower.startswith("ten") or lower.startswith("te"):
        bw = 10000
    elif lower.startswith("gig") or lower.startswith("gi"):
        bw = 1000
    elif lower.startswith("fast") or lower.startswith("fa"):
        bw = 100
    elif lower.startswith("serial") or lower.startswith("se"):
        bw = 1544
    else:
        bw = 1000
    return max(1, ref_bw_mbps // bw)


class OSPFEngine(OSPFEngineInterface):
    """
    Engine 6: CCNA Single-Area OSPFv2 (+ OSPFv3 foundations) Engine.
    Models Router-ID election, network wildcard matching, passive interfaces,
    interface costs, default-information originate, neighbor FSM (Down -> Init ->
    2-Way -> ExStart -> Exchange -> Loading -> Full), LSDB, Dijkstra SPF,
    ACL 224.0.0.5 multicast filtering, and fault detection.
    """

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.ospf_repo = OSPFRepository(db)
        self.cfg_repo = ConfigRegistryRepository(db)
        self.acl_engine = ACLEngine(db)

    def _parse_ospf_details(self, raw_lines: List[str], parsed_ospf: Dict[str, Any]) -> Dict[str, Any]:
        proc_details: Dict[str, Dict[str, Any]] = {}
        if_overrides: Dict[str, Dict[str, Any]] = {}
        ipv6_ospf_ifs: Dict[str, Dict[str, Any]] = {}
        current_proc: Optional[str] = None
        current_if: Optional[str] = None

        for pid, pdata in parsed_ospf.items():
            proc_details[pid] = {
                "process_id": pid,
                "router_id": pdata.get("router_id"),
                "networks": list(pdata.get("networks", [])),
                "passive_interfaces": list(pdata.get("passive_interfaces", [])),
                "passive_default": False,
                "no_passive_interfaces": [],
                "default_info_originate": False,
                "default_info_always": False,
                "reference_bandwidth": 100,
            }

        for raw in raw_lines:
            line = raw.strip()
            if line.startswith("router ospf "):
                current_proc = line.split()[2]
                current_if = None
                proc_details.setdefault(
                    current_proc,
                    {
                        "process_id": current_proc,
                        "router_id": None,
                        "networks": [],
                        "passive_interfaces": [],
                        "passive_default": False,
                        "no_passive_interfaces": [],
                        "default_info_originate": False,
                        "default_info_always": False,
                        "reference_bandwidth": 100,
                    },
                )
                continue
            if line.startswith("interface "):
                current_if = line.split(maxsplit=1)[1]
                current_proc = None
                if_overrides.setdefault(current_if, {})
                continue
            if line in ("!", "exit", "end"):
                current_proc = None
                current_if = None
                continue

            if current_proc:
                pd = proc_details[current_proc]
                if line == "passive-interface default":
                    pd["passive_default"] = True
                elif line.startswith("no passive-interface "):
                    pd["no_passive_interfaces"].append(line.split()[-1])
                elif line.startswith("default-information originate"):
                    pd["default_info_originate"] = True
                    if "always" in line:
                        pd["default_info_always"] = True
                elif line.startswith("auto-cost reference-bandwidth "):
                    val = line.split()[-1]
                    if val.isdigit():
                        pd["reference_bandwidth"] = int(val)

            if current_if:
                ov = if_overrides[current_if]
                if line.startswith("ip ospf cost "):
                    val = line.split()[-1]
                    if val.isdigit():
                        ov["cost"] = int(val)
                elif line.startswith("ip ospf hello-interval "):
                    val = line.split()[-1]
                    if val.isdigit():
                        ov["hello"] = int(val)
                elif line.startswith("ip ospf dead-interval "):
                    val = line.split()[-1]
                    if val.isdigit():
                        ov["dead"] = int(val)
                elif line.startswith("ip ospf priority "):
                    val = line.split()[-1]
                    if val.isdigit():
                        ov["priority"] = int(val)
                elif line.startswith("ip mtu ") or line.startswith("mtu "):
                    val = line.split()[-1]
                    if val.isdigit():
                        ov["mtu"] = int(val)
                elif line.startswith("ipv6 ospf ") and " area " in line:
                    parts = line.split()
                    ipv6_ospf_ifs[current_if] = {"process_id": parts[2], "area": parts[4]}

        return {
            "processes": proc_details,
            "if_overrides": if_overrides,
            "ipv6_ospf_ifs": ipv6_ospf_ifs,
        }

    def _select_router_id(
        self, configured_rid: Optional[str], interfaces: Dict[str, Any]
    ) -> Optional[str]:
        if configured_rid:
            return configured_rid
        loopbacks: List[ipaddress.IPv4Address] = []
        physicals: List[ipaddress.IPv4Address] = []
        for if_name, idata in interfaces.items():
            if not idata.get("admin_up", True) or not idata.get("ipv4"):
                continue
            ip_str = idata["ipv4"].split()[0].split("/")[0]
            try:
                ip_obj = ipaddress.IPv4Address(ip_str)
                if if_name.lower().startswith("loopback") or if_name.lower().startswith("lo"):
                    loopbacks.append(ip_obj)
                else:
                    physicals.append(ip_obj)
            except ValueError:
                continue
        if loopbacks:
            return str(max(loopbacks))
        if physicals:
            return str(max(physicals))
        return None

    async def converge_ospf(
        self,
        session_id: UUID,
        snapshot: ENENetworkSnapshot,
        topology: ENETopologyGraph,
    ) -> ENEOSPFState:
        prev_ospf = await self.ospf_repo.get_latest(session_id)
        registries = {r.node_name: r for r in await self.cfg_repo.list_by_session(session_id)}

        processes_out: Dict[str, Any] = {}
        ospf_ifs_out: Dict[str, Dict[str, Any]] = {}
        router_ids: Dict[str, str] = {}
        faults: List[PhaseCFaultSignature] = []
        events: List[Dict[str, Any]] = []

        # 1. Determine OSPF-enabled interfaces & Router IDs per device
        for dev in snapshot.devices:
            reg = registries.get(dev.node_name)
            if not reg:
                continue
            parsed = reg.parsed_running_json
            if not parsed.get("ospf"):
                continue

            extra = self._parse_ospf_details(reg.running_config_text.splitlines(), parsed.get("ospf", {}))
            if extra["ipv6_ospf_ifs"]:
                events.append({"type": "OSPFV3_INTERFACES_DETECTED", "node": dev.node_name, "interfaces": list(extra["ipv6_ospf_ifs"].keys())})

            for pid, pinfo in extra["processes"].items():
                rid = self._select_router_id(pinfo.get("router_id"), dev.interfaces_json)
                if rid:
                    router_ids[dev.node_name] = rid
                    pinfo["effective_router_id"] = rid
                processes_out[f"{dev.node_name}:{pid}"] = pinfo

                matched_any_interface = False
                for if_name, idata in dev.interfaces_json.items():
                    if not idata.get("admin_up", True) or not idata.get("ipv4"):
                        continue
                    parts = idata["ipv4"].split()
                    ip_str = parts[0].split("/")[0]
                    mask_str = parts[1] if len(parts) == 2 else str(ipaddress.IPv4Interface(parts[0]).netmask)
                    cidr = str(ipaddress.IPv4Interface(f"{ip_str}/{mask_str}").network)

                    area: Optional[str] = idata.get("ospf_area")
                    if area is None:
                        for net_stmt in pinfo.get("networks", []):
                            nparts = net_stmt.split()
                            if len(nparts) >= 4 and nparts[2] == "area":
                                if _wildcard_contains(ip_str, nparts[0], nparts[1]):
                                    area = nparts[3]
                                    break

                    if area is not None:
                        matched_any_interface = True
                        ov = extra["if_overrides"].get(if_name, {})
                        is_passive = (
                            (pinfo["passive_default"] and if_name not in pinfo["no_passive_interfaces"])
                            or (if_name in pinfo["passive_interfaces"])
                        )
                        net_type = idata.get("ospf_network_type") or (
                            "LOOPBACK" if if_name.lower().startswith("lo") else "BROADCAST"
                        )
                        default_hello = 10
                        hello = ov.get("hello", default_hello)
                        dead = ov.get("dead", hello * 4)
                        cost = ov.get("cost") or _default_ospf_cost(if_name, pinfo["reference_bandwidth"])
                        mtu = ov.get("mtu", 1500)
                        priority = ov.get("priority", 1)

                        ospf_ifs_out[f"{dev.node_name}:{if_name}"] = {
                            "node_name": dev.node_name,
                            "interface": if_name,
                            "process_id": pid,
                            "router_id": rid,
                            "ip_address": ip_str,
                            "subnet_cidr": cidr,
                            "area": str(area),
                            "network_type": net_type,
                            "cost": cost,
                            "hello_interval": hello,
                            "dead_interval": dead,
                            "mtu": mtu,
                            "priority": priority,
                            "passive": is_passive,
                        }

                if pinfo.get("networks") and not matched_any_interface:
                    faults.append(
                        PhaseCFaultSignature(
                            engine="OSPF",
                            fault_code="OSPF_MISSING_OR_MISMATCHED_NETWORK",
                            severity=FaultSeverity.CRITICAL,
                            node_name=dev.node_name,
                            summary=f"OSPF process {pid} on {dev.node_name} has no active interfaces matching its network statements",
                            root_cause="Configured OSPF 'network' wildcard statements do not match any active up/up interface IPv4 addresses.",
                            remediation_hint=f"Verify interface IP addresses and OSPF 'network <ip> <wildcard> area 0' statements on {dev.node_name}.",
                            ccna_objective="3.4 Configure and verify single area OSPFv2",
                        )
                    )

        # Detect duplicate Router-IDs across topology
        rid_owners: Dict[str, List[str]] = {}
        for node, rid in router_ids.items():
            rid_owners.setdefault(rid, []).append(node)
        for rid, owners in rid_owners.items():
            if len(owners) > 1:
                faults.append(
                    PhaseCFaultSignature(
                        engine="OSPF",
                        fault_code="OSPF_DUPLICATE_ROUTER_ID",
                        severity=FaultSeverity.CRITICAL,
                        node_name=owners[0],
                        summary=f"Duplicate OSPF Router-ID {rid} detected on {', '.join(owners)}",
                        root_cause="OSPF routers with identical Router-IDs reject each other's Hello/DBD packets and fail to form adjacencies.",
                        remediation_hint=f"Configure a unique 'router-id' under 'router ospf' on {owners[1]} and clear OSPF processes.",
                        ccna_objective="3.4 Configure and verify single area OSPFv2",
                    )
                )

        # 2. Evaluate OSPF Neighbor FSM across active topology links
        neighbors: List[OSPFNeighborEntry] = []
        full_adjacencies: List[Tuple[str, str, int, str, str]] = []  # (u, v, cost_u_to_v, u_if, v_ip)

        for lk in topology.links:
            if not lk.oper_up:
                continue
            src_key = f"{lk.src_node}:{lk.src_if}"
            dst_key = f"{lk.dst_node}:{lk.dst_if}"
            if src_key not in ospf_ifs_out or dst_key not in ospf_ifs_out:
                continue

            a = ospf_ifs_out[src_key]
            b = ospf_ifs_out[dst_key]

            for local, peer in ((a, b), (b, a)):
                stall_reason: Optional[str] = None
                fsm_state = OSPFNeighborFSMState.FULL

                # Check ACL Engine interaction: does inbound ACL block OSPF protocol 89 / 224.0.0.5?
                acl_check = await self.acl_engine.evaluate_packet(
                    session_id,
                    ACLPacketEvalRequest(
                        node_name=local["node_name"],
                        interface=local["interface"],
                        direction="in",
                        protocol="89",
                        src_ip=peer["ip_address"],
                        dst_ip="224.0.0.5",
                        increment_counters=False,
                    ),
                )
                if not acl_check.verdict.permitted:
                    fsm_state = OSPFNeighborFSMState.DOWN
                    stall_reason = f"Inbound ACL on {local['node_name']}:{local['interface']} blocks OSPF multicast 224.0.0.5"
                elif local["passive"] or peer["passive"]:
                    fsm_state = OSPFNeighborFSMState.DOWN
                    stall_reason = "Passive interface suppresses OSPF Hello packets"
                    faults.append(
                        PhaseCFaultSignature(
                            engine="OSPF",
                            fault_code="OSPF_PASSIVE_INTERFACE_BLOCKING_ADJACENCY",
                            severity=FaultSeverity.WARNING,
                            node_name=local["node_name"],
                            interface=local["interface"],
                            summary=f"OSPF passive-interface prevents adjacency between {local['node_name']}:{local['interface']} and {peer['node_name']}",
                            root_cause="Interfaces marked passive do not send or process OSPF Hello packets.",
                            remediation_hint=f"Run 'no passive-interface {local['interface']}' under 'router ospf' on {local['node_name']}.",
                            ccna_objective="3.4 Configure and verify single area OSPFv2",
                        )
                    )
                elif local["area"] != peer["area"]:
                    fsm_state = OSPFNeighborFSMState.DOWN
                    stall_reason = f"Area mismatch (local area {local['area']} != peer area {peer['area']})"
                    faults.append(
                        PhaseCFaultSignature(
                            engine="OSPF",
                            fault_code="OSPF_AREA_MISMATCH",
                            severity=FaultSeverity.CRITICAL,
                            node_name=local["node_name"],
                            interface=local["interface"],
                            group_or_area=local["area"],
                            summary=f"OSPF Area mismatch on {local['node_name']}:{local['interface']} (Area {local['area']} vs {peer['area']})",
                            root_cause="Directly connected OSPF interfaces must share the exact same Area ID to form an adjacency.",
                            remediation_hint=f"Align OSPF Area IDs on {local['node_name']}:{local['interface']} and {peer['node_name']}:{peer['interface']}.",
                            ccna_objective="3.4 Configure and verify single area OSPFv2",
                        )
                    )
                elif local["hello_interval"] != peer["hello_interval"] or local["dead_interval"] != peer["dead_interval"]:
                    fsm_state = OSPFNeighborFSMState.DOWN
                    stall_reason = (
                        f"Timer mismatch (local {local['hello_interval']}/{local['dead_interval']}s "
                        f"!= peer {peer['hello_interval']}/{peer['dead_interval']}s)"
                    )
                    faults.append(
                        PhaseCFaultSignature(
                            engine="OSPF",
                            fault_code="OSPF_TIMER_MISMATCH",
                            severity=FaultSeverity.CRITICAL,
                            node_name=local["node_name"],
                            interface=local["interface"],
                            summary=f"OSPF Hello/Dead timer mismatch on {local['node_name']}:{local['interface']}",
                            root_cause="OSPF Hello and Dead intervals must match between neighbors before leaving the Down/Init state.",
                            remediation_hint=f"Match 'ip ospf hello-interval' and 'ip ospf dead-interval' on both ends of {lk.link_id}.",
                            ccna_objective="3.4 Configure and verify single area OSPFv2",
                        )
                    )
                elif local["router_id"] == peer["router_id"]:
                    fsm_state = OSPFNeighborFSMState.DOWN
                    stall_reason = f"Duplicate Router-ID {local['router_id']}"
                elif local["network_type"] != peer["network_type"]:
                    fsm_state = OSPFNeighborFSMState.FULL
                    stall_reason = f"Network type mismatch ({local['network_type']} vs {peer['network_type']}) — SPF route calculation impaired"
                elif local["mtu"] != peer["mtu"]:
                    fsm_state = OSPFNeighborFSMState.EXSTART
                    stall_reason = f"MTU mismatch (local {local['mtu']} != peer {peer['mtu']}) — stuck in ExStart/Exchange"
                    faults.append(
                        PhaseCFaultSignature(
                            engine="OSPF",
                            fault_code="OSPF_MTU_MISMATCH",
                            severity=FaultSeverity.CRITICAL,
                            node_name=local["node_name"],
                            interface=local["interface"],
                            summary=f"OSPF neighbor {peer['node_name']} stuck in ExStart due to MTU mismatch ({local['mtu']} vs {peer['mtu']})",
                            root_cause="Database Description (DBD) packets fail MTU check during ExStart/Exchange.",
                            remediation_hint=f"Align interface MTU or configure 'ip ospf mtu-ignore' on {local['node_name']}:{local['interface']}.",
                            ccna_objective="3.4 Configure and verify single area OSPFv2",
                        )
                    )

                dr_role = "P2P"
                if local["network_type"] == "BROADCAST":
                    local_tuple = (local["priority"], local["router_id"])
                    peer_tuple = (peer["priority"], peer["router_id"])
                    dr_role = "DR" if local_tuple > peer_tuple else "BDR"

                neighbors.append(
                    OSPFNeighborEntry(
                        local_node=local["node_name"],
                        local_interface=local["interface"],
                        neighbor_node=peer["node_name"],
                        neighbor_router_id=peer["router_id"] or "0.0.0.0",
                        neighbor_ip=peer["ip_address"],
                        area=local["area"],
                        state=fsm_state,
                        dr_role=dr_role,  # type: ignore[arg-type]
                        priority=local["priority"],
                        hello_interval=local["hello_interval"],
                        dead_interval=local["dead_interval"],
                        stall_reason=stall_reason,
                    )
                )

                if fsm_state == OSPFNeighborFSMState.FULL and local["network_type"] == peer["network_type"]:
                    full_adjacencies.append(
                        (local["node_name"], peer["node_name"], local["cost"], local["interface"], peer["ip_address"])
                    )

        # 3. Build Type-1 Router LSAs for LSDB & run Dijkstra SPF per OSPF router
        router_lsas: Dict[str, Any] = {}
        for node, rid in router_ids.items():
            node_links = [
                {
                    "interface": info["interface"],
                    "subnet": info["subnet_cidr"],
                    "cost": info["cost"],
                    "area": info["area"],
                }
                for key, info in ospf_ifs_out.items()
                if info["node_name"] == node
            ]
            router_lsas[rid] = {"advertising_router": rid, "node_name": node, "lsa_type": "Router-LSA (Type 1)", "links": node_links}

        spf_routes: List[Dict[str, Any]] = []
        adj_map: Dict[str, List[Tuple[str, int, str, str]]] = {n: [] for n in router_ids}
        for u, v, cost, u_if, v_ip in full_adjacencies:
            adj_map.setdefault(u, []).append((v, cost, u_if, v_ip))

        for src_node in sorted(router_ids.keys()):
            dist: Dict[str, int] = {n: (0 if n == src_node else 10**9) for n in router_ids}
            first_hop: Dict[str, Tuple[str, str]] = {}
            pq: List[Tuple[int, str]] = [(0, src_node)]

            while pq:
                d, u = heapq.heappop(pq)
                if d > dist[u]:
                    continue
                for v, cost, u_if, v_ip in adj_map.get(u, []):
                    nd = d + cost
                    if nd < dist[v]:
                        dist[v] = nd
                        first_hop[v] = first_hop[u] if u != src_node else (u_if, v_ip)
                        heapq.heappush(pq, (nd, v))

            local_subnets = {
                info["subnet_cidr"]
                for info in ospf_ifs_out.values()
                if info["node_name"] == src_node
            }

            for dst_node, total_cost in sorted(dist.items()):
                if dst_node == src_node or total_cost >= 10**9 or dst_node not in first_hop:
                    continue
                out_if, nh_ip = first_hop[dst_node]
                for info in ospf_ifs_out.values():
                    if info["node_name"] == dst_node and info["subnet_cidr"] not in local_subnets:
                        spf_routes.append(
                            {
                                "node": src_node,
                                "prefix": info["subnet_cidr"],
                                "route_type": "O",
                                "ad": 110,
                                "metric": total_cost + info["cost"],
                                "next_hop": nh_ip,
                                "out_if": out_if,
                                "via_router": dst_node,
                            }
                        )

            # Default-information originate propagation
            for pkey, pinfo in processes_out.items():
                if pkey.startswith(f"{src_node}:"):
                    continue
                originator = pkey.split(":")[0]
                if pinfo.get("default_info_originate") and originator in first_hop and dist.get(originator, 10**9) < 10**9:
                    out_if, nh_ip = first_hop[originator]
                    spf_routes.append(
                        {
                            "node": src_node,
                            "prefix": "0.0.0.0/0",
                            "route_type": "O*E2",
                            "ad": 110,
                            "metric": 1,
                            "next_hop": nh_ip,
                            "out_if": out_if,
                            "via_router": originator,
                        }
                    )

        spf_runs = (prev_ospf.spf_runs + 1) if prev_ospf else 1
        events.append({"type": "OSPF_SPF_COMPLETED", "spf_runs": spf_runs, "routes_installed": len(spf_routes)})

        existing = await self.ospf_repo.get_by_revision(session_id, snapshot.revision)
        if existing:
            existing.processes_json = processes_out
            existing.interfaces_json = ospf_ifs_out
            existing.neighbors_json = [n.model_dump(mode="json") for n in neighbors]
            existing.lsdb_json = {"area_0_router_lsas": router_lsas}
            existing.spf_routes_json = spf_routes
            existing.spf_runs = spf_runs
            existing.events_json = events
            existing.fault_signatures_json = [f.model_dump(mode="json") for f in faults]
            existing.converged = True
            return await self.ospf_repo.save(existing)

        state = ENEOSPFState(
            session_id=session_id,
            snapshot_revision=snapshot.revision,
            processes_json=processes_out,
            interfaces_json=ospf_ifs_out,
            neighbors_json=[n.model_dump(mode="json") for n in neighbors],
            lsdb_json={"area_0_router_lsas": router_lsas},
            spf_routes_json=spf_routes,
            spf_runs=spf_runs,
            events_json=events,
            fault_signatures_json=[f.model_dump(mode="json") for f in faults],
            converged=True,
        )
        return await self.ospf_repo.save(state)

    async def resolve_route(
        self,
        session_id: UUID,
        request: OSPFRouteResolutionRequest,
    ) -> OSPFRouteResolutionResponse:
        ospf = await self.ospf_repo.get_latest(session_id)
        if not ospf:
            return OSPFRouteResolutionResponse(
                node_name=request.node_name,
                destination_ip=request.destination_ip,
                resolved=False,
                verdict=PacketFlowVerdict(
                    engine="OSPF",
                    permitted=False,
                    action="NO_OSPF_STATE",
                    reason="No OSPF runtime state available for session.",
                ),
            )

        target_ip = ipaddress.IPv4Address(request.destination_ip.split("/")[0])
        candidates: List[Tuple[int, int, Dict[str, Any]]] = []
        for rt in ospf.spf_routes_json:
            if rt["node"] != request.node_name:
                continue
            net = ipaddress.IPv4Network(rt["prefix"])
            if target_ip in net:
                candidates.append((net.prefixlen, -rt["metric"], rt))

        if not candidates:
            return OSPFRouteResolutionResponse(
                node_name=request.node_name,
                destination_ip=request.destination_ip,
                resolved=False,
                verdict=PacketFlowVerdict(
                    engine="OSPF",
                    permitted=False,
                    action="OSPF_NO_ROUTE",
                    reason=f"No OSPF route on {request.node_name} matches {request.destination_ip}.",
                ),
            )

        # Longest Prefix Match -> lowest metric
        candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
        best = candidates[0][2]
        return OSPFRouteResolutionResponse(
            node_name=request.node_name,
            destination_ip=request.destination_ip,
            resolved=True,
            selected_route=best["prefix"],
            route_type=best["route_type"],
            metric=best["metric"],
            outgoing_interface=best["out_if"],
            next_hop=best["next_hop"],
            verdict=PacketFlowVerdict(
                engine="OSPF",
                permitted=True,
                action="OSPF_ROUTE_SELECTED",
                reason=f"Matched {best['route_type']} {best['prefix']} via {best['next_hop']} ({best['out_if']}), cost {best['metric']}.",
                matched_rule_or_state=best["prefix"],
                metadata=best,
            ),
        )

    async def collect_fault_signatures(self, session_id: UUID) -> List[PhaseCFaultSignature]:
        ospf = await self.ospf_repo.get_latest(session_id)
        if not ospf:
            return []
        return [PhaseCFaultSignature.model_validate(f) for f in ospf.fault_signatures_json]
