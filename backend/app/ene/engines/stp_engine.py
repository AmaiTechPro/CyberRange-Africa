from __future__ import annotations

import hashlib
import heapq
from typing import Any, Dict, List, Optional, Set, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.contracts.phase_b_interfaces import STPEngineInterface
from app.ene.models.ene_models import ENENetworkSnapshot, ENETopologyGraph
from app.ene.models.phase_b_models import ENESTPState
from app.ene.repositories.ene_repositories import ConfigRegistryRepository
from app.ene.repositories.phase_b_repositories import STPRepository
from app.ene.schemas.phase_b_schemas import (
    ENEFaultSignature,
    FaultSeverity,
    PacketFlowVerdict,
    ShowSpanningTreeResponse,
    ShowSpanningTreeRootResponse,
    STPPortDetail,
    STPPortRole,
    STPPortState,
    STPVlanSummary,
)


def _deterministic_mac(node_name: str) -> str:
    digest = hashlib.sha1(node_name.encode("utf-8")).hexdigest()[:12]
    return f"{digest[0:4]}.{digest[4:8]}.{digest[8:12]}"


def _interface_stp_cost(if_name: str) -> int:
    lower = if_name.lower()
    if lower.startswith("ten") or lower.startswith("te"):
        return 2
    if lower.startswith("gig") or lower.startswith("gi"):
        return 4
    if lower.startswith("fast") or lower.startswith("fa"):
        return 19
    if lower.startswith("port-channel") or lower.startswith("po"):
        return 3
    return 19


def _parse_allowed_vlans(spec: Any) -> Set[int]:
    if isinstance(spec, list):
        return {int(v) for v in spec}
    if not isinstance(spec, str) or spec.strip() in ("all", "1-4094", ""):
        return {1}
    result: Set[int] = set()
    for token in spec.split(","):
        token = token.strip()
        if "-" in token:
            a, b = token.split("-", 1)
            if a.isdigit() and b.isdigit():
                result.update(range(int(a), int(b) + 1))
        elif token.isdigit():
            result.add(int(token))
    return result or {1}


class STPEngine(STPEngineInterface):
    """
    Engine 3: Spanning Tree Protocol Engine (PVST+, Rapid-PVST+, MST-ready).
    Computes per-VLAN Root Bridge election, shortest Root Path Cost trees,
    Root/Designated/Alternate/Disabled port roles, BPDU Guard err-disable violations,
    PortFast misuse on inter-switch trunks, and Native VLAN mismatch loop hazards.
    """

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.stp_repo = STPRepository(db)
        self.cfg_repo = ConfigRegistryRepository(db)

    def _extract_stp_directives(self, raw_lines: List[str]) -> Dict[str, Any]:
        mode = "pvst"
        vlan_priorities: Dict[int, int] = {}
        global_bpduguard_default = False
        port_overrides: Dict[str, Dict[str, Any]] = {}

        current_if: Optional[str] = None
        for raw in raw_lines:
            line = raw.strip()
            if line.startswith("interface "):
                current_if = line.split(maxsplit=1)[1]
                port_overrides.setdefault(current_if, {})
                continue
            if line in ("!", "exit", "end"):
                current_if = None
                continue

            if line.startswith("spanning-tree mode "):
                mode = line.split("spanning-tree mode ", 1)[1].strip()
            elif line == "spanning-tree portfast bpduguard default":
                global_bpduguard_default = True
            elif line.startswith("spanning-tree vlan ") and " priority " in line:
                parts = line.split()
                # spanning-tree vlan 10 priority 4096
                try:
                    vlans = _parse_allowed_vlans(parts[2])
                    prio = int(parts[-1])
                    for v in vlans:
                        vlan_priorities[v] = prio
                except (IndexError, ValueError):
                    pass
            elif line.startswith("spanning-tree vlan ") and " root primary" in line:
                parts = line.split()
                for v in _parse_allowed_vlans(parts[2]):
                    vlan_priorities[v] = 24576
            elif line.startswith("spanning-tree vlan ") and " root secondary" in line:
                parts = line.split()
                for v in _parse_allowed_vlans(parts[2]):
                    vlan_priorities[v] = 28672

            if current_if:
                po = port_overrides[current_if]
                if line == "spanning-tree portfast":
                    po["portfast"] = True
                elif line == "spanning-tree bpduguard enable":
                    po["bpdu_guard"] = True
                elif line == "spanning-tree bpduguard disable":
                    po["bpdu_guard"] = False
                elif line.startswith("spanning-tree cost "):
                    val = line.split()[-1]
                    if val.isdigit():
                        po["cost"] = int(val)
                elif line.startswith("spanning-tree port-priority "):
                    val = line.split()[-1]
                    if val.isdigit():
                        po["priority"] = int(val)

        return {
            "mode": mode,
            "vlan_priorities": vlan_priorities,
            "global_bpduguard_default": global_bpduguard_default,
            "port_overrides": port_overrides,
        }

    async def converge_stp(
        self,
        session_id: UUID,
        snapshot: ENENetworkSnapshot,
        topology: ENETopologyGraph,
    ) -> ENESTPState:
        previous_stp = await self.stp_repo.get_latest(session_id)
        registries = {r.node_name: r for r in await self.cfg_repo.list_by_session(session_id)}

        switches: Dict[str, Any] = {}
        stp_directives: Dict[str, Dict[str, Any]] = {}
        active_vlans: Set[int] = {1}
        stp_mode = "pvst"

        for dev in snapshot.devices:
            if dev.device_role in ("l2_switch", "l3_switch", "switch"):
                switches[dev.node_name] = dev
                reg = registries.get(dev.node_name)
                raw_unparsed = reg.parsed_running_json.get("raw_unparsed_lines", []) if reg else []
                raw_full = reg.running_config_text.splitlines() if reg else raw_unparsed
                directives = self._extract_stp_directives(raw_full)
                stp_directives[dev.node_name] = directives
                if directives["mode"] != "pvst":
                    stp_mode = directives["mode"]

                if reg:
                    for vid_str in reg.parsed_running_json.get("vlans", {}).keys():
                        if str(vid_str).isdigit():
                            active_vlans.add(int(vid_str))

                for if_name, idata in dev.interfaces_json.items():
                    if idata.get("switchport_mode") == "access":
                        active_vlans.add(int(idata.get("access_vlan", 1)))
                    elif idata.get("switchport_mode") == "trunk":
                        active_vlans.add(int(idata.get("native_vlan", 1)))
                        active_vlans.update(_parse_allowed_vlans(idata.get("allowed_vlans", "1")))

        events: List[Dict[str, Any]] = []
        faults: List[ENEFaultSignature] = []
        err_disabled_ports: Set[Tuple[str, str]] = set()

        # Detect inter-switch link hazards: Native VLAN mismatch, PortFast misuse & BPDU Guard trips
        switch_links = [
            lk
            for lk in topology.links
            if lk.src_node in switches and lk.dst_node in switches
        ]

        for lk in switch_links:
            if lk.l2_attributes_json.get("native_vlan_mismatch"):
                faults.append(
                    ENEFaultSignature(
                        engine="STP",
                        fault_code="STP_NATIVE_VLAN_MISMATCH",
                        severity=FaultSeverity.WARNING,
                        node_name=lk.src_node,
                        interface=lk.src_if,
                        summary=f"Native VLAN mismatch on trunk {lk.src_node}:{lk.src_if} <-> {lk.dst_node}:{lk.dst_if}",
                        root_cause="802.1Q untagged PVST+ BPDUs leak across mismatched native VLANs, causing STP port-inconsistent blocking or bridging loops.",
                        remediation_hint=f"Align 'switchport trunk native vlan' on {lk.src_node}:{lk.src_if} and {lk.dst_node}:{lk.dst_if}.",
                        ccna_objective="2.2 Configure and verify interswitch connectivity (Trunking & Native VLAN)",
                    )
                )

            for node_a, if_a, peer_node, peer_if in (
                (lk.src_node, lk.src_if, lk.dst_node, lk.dst_if),
                (lk.dst_node, lk.dst_if, lk.src_node, lk.src_if),
            ):
                dir_a = stp_directives.get(node_a, {})
                po_a = dir_a.get("port_overrides", {}).get(if_a, {})
                if_state_a = switches[node_a].interfaces_json.get(if_a, {})
                portfast_on = bool(po_a.get("portfast", False))
                bpduguard_on = po_a.get("bpdu_guard")
                if bpduguard_on is None:
                    bpduguard_on = bool(dir_a.get("global_bpduguard_default", False) and portfast_on)

                if portfast_on and lk.oper_up:
                    if bpduguard_on:
                        err_disabled_ports.add((node_a, if_a))
                        events.append(
                            {
                                "type": "BPDU_GUARD_VIOLATION",
                                "node": node_a,
                                "interface": if_a,
                                "peer": f"{peer_node}:{peer_if}",
                                "action": "err-disabled",
                            }
                        )
                        faults.append(
                            ENEFaultSignature(
                                engine="STP",
                                fault_code="STP_BPDU_GUARD_ERR_DISABLED",
                                severity=FaultSeverity.CRITICAL,
                                node_name=node_a,
                                interface=if_a,
                                summary=f"BPDU Guard put {node_a}:{if_a} into err-disabled state",
                                root_cause=f"PortFast+BPDU Guard interface {node_a}:{if_a} received BPDUs from switch {peer_node}:{peer_if}.",
                                remediation_hint=f"Remove 'spanning-tree portfast' on inter-switch link {node_a}:{if_a}, then run 'shutdown' and 'no shutdown'.",
                                ccna_objective="2.5 Describe the need for and basic operations of Rapid PVST+ Spanning Tree Protocol",
                            )
                        )
                    else:
                        faults.append(
                            ENEFaultSignature(
                                engine="STP",
                                fault_code="STP_PORTFAST_MISUSE",
                                severity=FaultSeverity.WARNING,
                                node_name=node_a,
                                interface=if_a,
                                summary=f"PortFast enabled on inter-switch link {node_a}:{if_a}",
                                root_cause="PortFast bypasses Listening/Learning states on an inter-switch link, creating transient Layer 2 bridging loops.",
                                remediation_hint=f"Configure 'no spanning-tree portfast' on {node_a}:{if_a}.",
                                ccna_objective="2.5 Describe the need for and basic operations of Rapid PVST+ Spanning Tree Protocol",
                            )
                        )

        vlan_topologies: Dict[str, Any] = {}
        root_bridges: Dict[str, Any] = {}
        port_states_index: Dict[str, Any] = {}

        for vid in sorted(active_vlans):
            # 1. Determine Bridge ID per switch for this VLAN
            bridge_ids: Dict[str, Tuple[int, str, str]] = {}
            for sw_name in switches:
                prio_map = stp_directives.get(sw_name, {}).get("vlan_priorities", {})
                base_prio = prio_map.get(vid, 32768)
                sys_id_ext = base_prio + vid
                mac = _deterministic_mac(sw_name)
                bid_str = f"{sys_id_ext}.{mac}"
                bridge_ids[sw_name] = (sys_id_ext, mac, bid_str)

            if not bridge_ids:
                continue

            root_node = min(bridge_ids.keys(), key=lambda n: (bridge_ids[n][0], bridge_ids[n][1]))
            root_prio, _, root_bid = bridge_ids[root_node]
            root_bridges[str(vid)] = {
                "vlan_id": vid,
                "root_node": root_node,
                "root_bridge_id": root_bid,
                "root_priority": root_prio,
            }

            if previous_stp:
                prev_root = previous_stp.root_bridges_json.get(str(vid), {}).get("root_node")
                if prev_root and prev_root != root_node:
                    events.append(
                        {
                            "type": "ROOT_BRIDGE_CHANGED",
                            "vlan_id": vid,
                            "previous_root": prev_root,
                            "new_root": root_node,
                        }
                    )

            # 2. Dijkstra Shortest Root Path Cost from Root Bridge across active switch links carrying VLAN
            dist: Dict[str, int] = {sw: (0 if sw == root_node else 10**9) for sw in switches}
            root_port_by_sw: Dict[str, Tuple[str, str, int]] = {}  # sw -> (local_if, link_id, cost)

            pq: List[Tuple[int, Tuple[int, str], str]] = [
                (0, (bridge_ids[root_node][0], bridge_ids[root_node][1]), root_node)
            ]
            while pq:
                cur_cost, _, u = heapq.heappop(pq)
                if cur_cost > dist[u]:
                    continue
                for lk in switch_links:
                    if not lk.oper_up:
                        continue
                    if (lk.src_node, lk.src_if) in err_disabled_ports or (lk.dst_node, lk.dst_if) in err_disabled_ports:
                        continue
                    if lk.src_node == u:
                        v, u_if, v_if = lk.dst_node, lk.src_if, lk.dst_if
                    elif lk.dst_node == u:
                        v, u_if, v_if = lk.src_node, lk.dst_if, lk.src_if
                    else:
                        continue

                    # Verify VLAN is allowed on both trunk/access endpoints
                    u_if_data = switches[u].interfaces_json.get(u_if, {})
                    v_if_data = switches[v].interfaces_json.get(v_if, {})
                    if not self._interface_carries_vlan(u_if_data, vid) or not self._interface_carries_vlan(v_if_data, vid):
                        continue

                    po_v = stp_directives.get(v, {}).get("port_overrides", {}).get(v_if, {})
                    step_cost = int(po_v.get("cost") or _interface_stp_cost(v_if))
                    cand_cost = cur_cost + step_cost

                    if cand_cost < dist[v]:
                        dist[v] = cand_cost
                        root_port_by_sw[v] = (v_if, lk.link_id, step_cost)
                        heapq.heappush(pq, (cand_cost, (bridge_ids[v][0], bridge_ids[v][1]), v))
                    elif cand_cost == dist[v] and v in root_port_by_sw:
                        # Tie-break by lowest sender BID then lowest local port name
                        existing_if, _, _ = root_port_by_sw[v]
                        if v_if < existing_if:
                            root_port_by_sw[v] = (v_if, lk.link_id, step_cost)

            # 3. Assign Port Roles & States on every switch interface for this VLAN
            vlan_ports: List[STPPortDetail] = []
            for sw_name, dev in switches.items():
                sw_root_port = root_port_by_sw.get(sw_name, (None, None, 0))[0]
                for idx, (if_name, idata) in enumerate(sorted(dev.interfaces_json.items()), start=1):
                    if idata.get("switchport_mode") == "routed":
                        continue
                    if not self._interface_carries_vlan(idata, vid):
                        continue

                    po = stp_directives.get(sw_name, {}).get("port_overrides", {}).get(if_name, {})
                    cost = int(po.get("cost") or _interface_stp_cost(if_name))
                    port_prio = int(po.get("priority", 128))
                    portfast = bool(po.get("portfast", False))
                    bpdu_guard = bool(po.get("bpdu_guard", False))

                    if (sw_name, if_name) in err_disabled_ports:
                        role = STPPortRole.DISABLED
                        state = STPPortState.ERR_DISABLED
                    elif not idata.get("admin_up", True) or not idata.get("oper_up", True):
                        role = STPPortRole.DISABLED
                        state = STPPortState.DISABLED
                    else:
                        # Check if connected to another switch
                        peer_link = next(
                            (
                                lk
                                for lk in switch_links
                                if (lk.src_node == sw_name and lk.src_if == if_name)
                                or (lk.dst_node == sw_name and lk.dst_if == if_name)
                            ),
                            None,
                        )
                        if peer_link is None:
                            # Access/edge port -> Designated / Forwarding
                            role = STPPortRole.DESIGNATED
                            state = STPPortState.FORWARDING
                        elif sw_name == root_node:
                            role = STPPortRole.DESIGNATED
                            state = STPPortState.FORWARDING
                        elif if_name == sw_root_port:
                            role = STPPortRole.ROOT
                            state = STPPortState.FORWARDING
                        else:
                            peer_node = peer_link.dst_node if peer_link.src_node == sw_name else peer_link.src_node
                            peer_if = peer_link.dst_if if peer_link.src_node == sw_name else peer_link.src_if
                            peer_rp = root_port_by_sw.get(peer_node, (None, None, 0))[0]

                            if peer_if == peer_rp:
                                # Upstream switch uses this segment to reach peer's Root Port -> Designated
                                role = STPPortRole.DESIGNATED
                                state = STPPortState.FORWARDING
                            else:
                                # Non-root redundant segment: lowest Root Path Cost (tie-break BID) is Designated; other is Alternate/Blocking
                                my_tuple = (dist[sw_name], bridge_ids[sw_name][0], bridge_ids[sw_name][1])
                                peer_tuple = (dist[peer_node], bridge_ids[peer_node][0], bridge_ids[peer_node][1])
                                if my_tuple < peer_tuple:
                                    role = STPPortRole.DESIGNATED
                                    state = STPPortState.FORWARDING
                                else:
                                    role = STPPortRole.ALTERNATE
                                    state = STPPortState.BLOCKING

                    detail = STPPortDetail(
                        node_name=sw_name,
                        interface=if_name,
                        vlan_id=vid,
                        role=role,
                        state=state,
                        cost=cost,
                        priority=port_prio,
                        port_id=f"{port_prio}.{idx}",
                        portfast=portfast,
                        bpdu_guard=bpdu_guard,
                    )
                    vlan_ports.append(detail)
                    port_states_index[f"{sw_name}:{if_name}:vlan{vid}"] = detail.model_dump(mode="json")

            vlan_topologies[str(vid)] = {
                "vlan_id": vid,
                "stp_mode": stp_mode,
                "root_node": root_node,
                "root_bridge_id": root_bid,
                "ports": [p.model_dump(mode="json") for p in vlan_ports],
            }

        events.append({"type": "STP_CONVERGED", "mode": stp_mode, "vlans": sorted(active_vlans)})

        existing = await self.stp_repo.get_by_revision(session_id, snapshot.revision)
        if existing:
            existing.stp_mode = stp_mode
            existing.vlan_topologies_json = vlan_topologies
            existing.port_states_json = port_states_index
            existing.root_bridges_json = root_bridges
            existing.events_json = events
            existing.fault_signatures_json = [f.model_dump(mode="json") for f in faults]
            existing.converged = True
            return await self.stp_repo.save(existing)

        stp_state = ENESTPState(
            session_id=session_id,
            snapshot_revision=snapshot.revision,
            stp_mode=stp_mode,
            vlan_topologies_json=vlan_topologies,
            port_states_json=port_states_index,
            root_bridges_json=root_bridges,
            events_json=events,
            fault_signatures_json=[f.model_dump(mode="json") for f in faults],
            converged=True,
        )
        return await self.stp_repo.save(stp_state)

    @staticmethod
    def _interface_carries_vlan(idata: Dict[str, Any], vlan_id: int) -> bool:
        mode = idata.get("switchport_mode", "routed")
        if mode == "access":
            return int(idata.get("access_vlan", 1)) == vlan_id
        if mode == "trunk":
            return vlan_id in _parse_allowed_vlans(idata.get("allowed_vlans", "1-4094"))
        return False

    async def can_packet_traverse_interface(
        self,
        session_id: UUID,
        node_name: str,
        interface: str,
        vlan_id: int = 1,
    ) -> PacketFlowVerdict:
        stp = await self.stp_repo.get_latest(session_id)
        if not stp:
            return PacketFlowVerdict(
                engine="STP",
                permitted=True,
                action="FORWARD",
                reason="No STP state active for session; defaulting to forwarding.",
            )

        key = f"{node_name}:{interface}:vlan{vlan_id}"
        port_entry = stp.port_states_json.get(key)
        if not port_entry:
            # Routed port or non-switch device
            return PacketFlowVerdict(
                engine="STP",
                permitted=True,
                action="FORWARD",
                reason=f"Interface {node_name}:{interface} is not STP-managed on VLAN {vlan_id}.",
            )

        state = port_entry["state"]
        role = port_entry["role"]
        permitted = state == STPPortState.FORWARDING.value
        return PacketFlowVerdict(
            engine="STP",
            permitted=permitted,
            action="FORWARD" if permitted else "DROP_STP_BLOCK",
            reason=f"STP {stp.stp_mode.upper()} VLAN {vlan_id}: {node_name}:{interface} is {role} ({state}).",
            matched_rule_or_state=f"{role}/{state}",
            metadata=port_entry,
        )

    async def evaluate_packet_flow(self, session_id: UUID, **kwargs) -> PacketFlowVerdict:
        return await self.can_packet_traverse_interface(
            session_id=session_id,
            node_name=kwargs["node_name"],
            interface=kwargs["interface"],
            vlan_id=int(kwargs.get("vlan_id", 1)),
        )

    async def collect_fault_signatures(self, session_id: UUID) -> List[ENEFaultSignature]:
        stp = await self.stp_repo.get_latest(session_id)
        if not stp:
            return []
        return [ENEFaultSignature.model_validate(f) for f in stp.fault_signatures_json]

    async def build_show_spanning_tree(
        self, session_id: UUID, node_name: str, vlan_filter: Optional[int] = None
    ) -> ShowSpanningTreeResponse:
        stp = await self.stp_repo.get_latest(session_id)
        if not stp:
            return ShowSpanningTreeResponse(session_id=session_id, node_name=node_name, stp_mode="pvst")

        vlans_out: List[STPVlanSummary] = []
        for vid_str, vdata in sorted(stp.vlan_topologies_json.items(), key=lambda item: int(item[0])):
            vid = int(vid_str)
            if vlan_filter is not None and vid != vlan_filter:
                continue
            node_ports = [
                STPPortDetail.model_validate(p)
                for p in vdata.get("ports", [])
                if p["node_name"] == node_name
            ]
            if not node_ports and vdata.get("root_node") != node_name:
                continue
            root_ports = [p for p in node_ports if p.role == STPPortRole.ROOT]
            root_cost = root_ports[0].cost if root_ports else 0
            vlans_out.append(
                STPVlanSummary(
                    vlan_id=vid,
                    stp_mode=stp.stp_mode,
                    root_bridge_node=vdata["root_node"],
                    root_bridge_id=vdata["root_bridge_id"],
                    root_priority=stp.root_bridges_json.get(vid_str, {}).get("root_priority", 32768),
                    root_cost=root_cost,
                    is_local_root=(vdata["root_node"] == node_name),
                    ports=node_ports,
                )
            )
        return ShowSpanningTreeResponse(
            session_id=session_id,
            node_name=node_name,
            stp_mode=stp.stp_mode,
            vlans=vlans_out,
            events=stp.events_json,
        )

    async def build_show_spanning_tree_root(self, session_id: UUID) -> ShowSpanningTreeRootResponse:
        stp = await self.stp_repo.get_latest(session_id)
        if not stp:
            return ShowSpanningTreeRootResponse(session_id=session_id)
        return ShowSpanningTreeRootResponse(
            session_id=session_id,
            roots_by_vlan={int(k): v for k, v in stp.root_bridges_json.items()},
        )
