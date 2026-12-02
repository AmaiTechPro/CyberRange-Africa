from __future__ import annotations

import ipaddress
import re
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.contracts.phase_c_interfaces import HSRPEngineInterface
from app.ene.models.ene_models import ENENetworkSnapshot, ENETopologyGraph
from app.ene.models.phase_c_models import ENEHSRPState
from app.ene.repositories.ene_repositories import ConfigRegistryRepository
from app.ene.repositories.phase_b_repositories import STPRepository
from app.ene.repositories.phase_c_repositories import HSRPRepository
from app.ene.schemas.phase_b_schemas import FaultSeverity, PacketFlowVerdict
from app.ene.schemas.phase_c_schemas import (
    HSRPFSMState,
    HSRPGatewayResolutionRequest,
    HSRPGatewayResolutionResponse,
    HSRPMemberEntry,
    PhaseCFaultSignature,
)


def _hsrp_virtual_mac(version: int, group_id: int) -> str:
    if version == 2:
        return f"0000.0c9f.f{group_id:03x}"
    return f"0000.0c07.ac{group_id & 0xFF:02x}"


class HSRPEngine(HSRPEngineInterface):
    """
    Engine 7: Hot Standby Router Protocol Engine (HSRPv1 & HSRPv2 foundations).
    Computes Active/Standby elections, Virtual IP & Virtual MAC ownership,
    preemption rules, interface object tracking decrements, STP Layer 2 alignment,
    and fault detection (missing VIP, priority conflicts, tracking failures,
    preemption failures, and split-brain conditions).
    """

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.hsrp_repo = HSRPRepository(db)
        self.cfg_repo = ConfigRegistryRepository(db)
        self.stp_repo = STPRepository(db)

    async def converge_hsrp(
        self,
        session_id: UUID,
        snapshot: ENENetworkSnapshot,
        topology: ENETopologyGraph,
    ) -> ENEHSRPState:
        prev_hsrp = await self.hsrp_repo.get_latest(session_id)
        stp_state = await self.stp_repo.get_latest(session_id)
        registries = {r.node_name: r for r in await self.cfg_repo.list_by_session(session_id)}

        raw_members: List[Dict[str, Any]] = []
        tracking_objects: Dict[str, Any] = {}
        faults: List[PhaseCFaultSignature] = []
        events: List[Dict[str, Any]] = []

        for dev in snapshot.devices:
            reg = registries.get(dev.node_name)
            parsed_ifs = reg.parsed_running_json.get("interfaces", {}) if reg else {}

            for if_name, idata in dev.interfaces_json.items():
                hsrp_stmts_map = idata.get("hsrp") or parsed_ifs.get(if_name, {}).get("hsrp", {})
                if not hsrp_stmts_map:
                    continue

                version = 1
                for raw_line in (reg.running_config_text.splitlines() if reg else []):
                    if raw_line.strip() == "standby version 2":
                        version = 2

                # Extract VLAN ID if SVI (Vlan10) or subinterface (Gi0/0.10)
                vlan_id: Optional[int] = idata.get("encapsulation_dot1q")
                if vlan_id is None and if_name.lower().startswith("vlan"):
                    digits = re.sub(r"\D", "", if_name)
                    if digits.isdigit():
                        vlan_id = int(digits)

                ipv4_spec = idata.get("ipv4", "")
                if_ip = ipv4_spec.split()[0].split("/")[0] if ipv4_spec else "0.0.0.0"
                admin_up = bool(idata.get("admin_up", True) and idata.get("oper_up", True))

                for grp_str, stmts in hsrp_stmts_map.items():
                    if not grp_str.isdigit():
                        continue
                    grp_id = int(grp_str)
                    vip: Optional[str] = None
                    prio = 100
                    preempt = False
                    tracks: List[Dict[str, Any]] = []

                    for st in stmts:
                        parts = st.split()
                        if parts[0] == "ip" and len(parts) >= 2:
                            vip = parts[1]
                        elif parts[0] == "priority" and len(parts) >= 2 and parts[1].isdigit():
                            prio = int(parts[1])
                        elif parts[0] == "preempt":
                            preempt = True
                        elif parts[0] == "track" and len(parts) >= 2:
                            target_if = parts[1]
                            dec = int(parts[3]) if len(parts) >= 4 and parts[2] == "decrement" and parts[3].isdigit() else 10
                            tracked_state = dev.interfaces_json.get(target_if, {})
                            is_up = bool(tracked_state.get("admin_up", True) and tracked_state.get("oper_up", True))
                            tracks.append({"target": target_if, "decrement": dec, "up": is_up})
                            tracking_objects[f"{dev.node_name}:{grp_id}:{target_if}"] = {
                                "node": dev.node_name,
                                "group": grp_id,
                                "target": target_if,
                                "decrement": dec,
                                "up": is_up,
                            }

                    effective_prio = prio
                    for tr in tracks:
                        if not tr["up"]:
                            effective_prio = max(0, effective_prio - tr["decrement"])
                            events.append(
                                {
                                    "type": "HSRP_TRACK_DECREMENT",
                                    "node": dev.node_name,
                                    "group": grp_id,
                                    "target": tr["target"],
                                    "new_priority": effective_prio,
                                }
                            )
                            faults.append(
                                PhaseCFaultSignature(
                                    engine="HSRP",
                                    fault_code="HSRP_TRACKING_FAILURE",
                                    severity=FaultSeverity.WARNING,
                                    node_name=dev.node_name,
                                    interface=if_name,
                                    group_or_area=str(grp_id),
                                    summary=f"HSRP Group {grp_id} on {dev.node_name}:{if_name} decremented priority to {effective_prio} (tracked {tr['target']} down)",
                                    root_cause=f"Tracked uplink interface {tr['target']} on {dev.node_name} is down.",
                                    remediation_hint=f"Restore uplink {tr['target']} on {dev.node_name} to recover HSRP priority {prio}.",
                                    ccna_objective="3.5 Describe the purpose, functions, and concepts of first hop redundancy protocols",
                                )
                            )

                    if not vip:
                        faults.append(
                            PhaseCFaultSignature(
                                engine="HSRP",
                                fault_code="HSRP_MISSING_VIP",
                                severity=FaultSeverity.CRITICAL,
                                node_name=dev.node_name,
                                interface=if_name,
                                group_or_area=str(grp_id),
                                summary=f"HSRP Group {grp_id} on {dev.node_name}:{if_name} has no Virtual IP configured",
                                root_cause="Without 'standby <group> ip <vip>', HSRP remains in Initial/Learn state and cannot forward host gateway traffic.",
                                remediation_hint=f"Configure 'standby {grp_id} ip <virtual-ip>' on {dev.node_name}:{if_name}.",
                                ccna_objective="3.5 Describe the purpose, functions, and concepts of first hop redundancy protocols",
                            )
                        )

                    raw_members.append(
                        {
                            "node_name": dev.node_name,
                            "interface": if_name,
                            "if_ip": if_ip,
                            "vlan_id": vlan_id,
                            "group_id": grp_id,
                            "version": version,
                            "virtual_ip": vip,
                            "virtual_mac": _hsrp_virtual_mac(version, grp_id),
                            "configured_priority": prio,
                            "effective_priority": effective_prio,
                            "preempt": preempt,
                            "admin_up": admin_up,
                            "tracked_objects": tracks,
                        }
                    )

        # Group members by (group_id, vlan_id or virtual_ip)
        grouped: Dict[str, List[Dict[str, Any]]] = {}
        for m in raw_members:
            gkey = f"grp{m['group_id']}:vlan{m['vlan_id'] or 0}"
            grouped.setdefault(gkey, []).append(m)

        # Detect split-brain if trunk link between HSRP switches is down or VLAN blocked by STP
        trunk_down = any(not lk.oper_up for lk in topology.links)

        groups_out: Dict[str, Any] = {}
        members_out: List[HSRPMemberEntry] = []

        for gkey, gmembers in grouped.items():
            # Check VIP mismatch across group peers
            vips = {m["virtual_ip"] for m in gmembers if m["virtual_ip"]}
            if len(vips) > 1:
                faults.append(
                    PhaseCFaultSignature(
                        engine="HSRP",
                        fault_code="HSRP_VIP_MISMATCH",
                        severity=FaultSeverity.CRITICAL,
                        node_name=gmembers[0]["node_name"],
                        group_or_area=str(gmembers[0]["group_id"]),
                        summary=f"Conflicting HSRP Virtual IPs in {gkey}: {', '.join(sorted(vips))}",
                        root_cause="All routers in an HSRP group must share the exact same Virtual IP address.",
                        remediation_hint="Align 'standby <group> ip <vip>' across all participating routers.",
                        ccna_objective="3.5 Describe the purpose, functions, and concepts of first hop redundancy protocols",
                    )
                )

            eligible = [m for m in gmembers if m["admin_up"] and m["virtual_ip"]]
            # Sort eligible by (effective_priority, interface IPv4) descending
            eligible.sort(
                key=lambda m: (
                    m["effective_priority"],
                    int(ipaddress.IPv4Address(m["if_ip"])) if m["if_ip"] != "0.0.0.0" else 0,
                ),
                reverse=True,
            )

            # Check preemption requirement when an existing Active router exists in previous snapshot
            prev_active = prev_hsrp.groups_json.get(gkey, {}).get("active_router") if prev_hsrp else None
            active_member: Optional[Dict[str, Any]] = eligible[0] if eligible else None

            if active_member and prev_active and active_member["node_name"] != prev_active:
                prev_still_up = next((m for m in eligible if m["node_name"] == prev_active), None)
                if prev_still_up and not active_member["preempt"]:
                    # Without preempt, current Active retains role unless it failed/tracked down
                    faults.append(
                        PhaseCFaultSignature(
                            engine="HSRP",
                            fault_code="HSRP_MISSING_PREEMPT",
                            severity=FaultSeverity.WARNING,
                            node_name=active_member["node_name"],
                            interface=active_member["interface"],
                            group_or_area=str(active_member["group_id"]),
                            summary=f"{active_member['node_name']} has higher priority ({active_member['effective_priority']}) than Active {prev_active} but lacks 'preempt'",
                            root_cause="HSRP does not preempt an established Active router unless 'standby <group> preempt' is configured.",
                            remediation_hint=f"Configure 'standby {active_member['group_id']} preempt' on {active_member['node_name']}:{active_member['interface']}.",
                            ccna_objective="3.5 Describe the purpose, functions, and concepts of first hop redundancy protocols",
                        )
                    )
                    active_member = prev_still_up
                    eligible = [active_member] + [m for m in eligible if m["node_name"] != prev_active]

            standby_member: Optional[Dict[str, Any]] = eligible[1] if len(eligible) > 1 else None

            # Check STP alignment: warn if HSRP Active switch is not STP Root for that VLAN
            if active_member and active_member.get("vlan_id") and stp_state:
                vid_str = str(active_member["vlan_id"])
                stp_root = stp_state.root_bridges_json.get(vid_str, {}).get("root_node")
                if stp_root and stp_root != active_member["node_name"]:
                    faults.append(
                        PhaseCFaultSignature(
                            engine="HSRP",
                            fault_code="HSRP_STP_ROOT_SUBOPTIMAL_PATH",
                            severity=FaultSeverity.INFO,
                            node_name=active_member["node_name"],
                            group_or_area=str(active_member["group_id"]),
                            summary=f"HSRP Active ({active_member['node_name']}) differs from STP Root ({stp_root}) for VLAN {vid_str}",
                            root_cause="Host traffic traverses blocked/indirect trunks to reach the HSRP Active gateway when STP Root is on another switch.",
                            remediation_hint=f"Align STP primary root and HSRP Active priority on {active_member['node_name']} for VLAN {vid_str}.",
                            ccna_objective="3.5 Describe the purpose, functions, and concepts of first hop redundancy protocols",
                        )
                    )

            if len(eligible) >= 2 and trunk_down:
                faults.append(
                    PhaseCFaultSignature(
                        engine="HSRP",
                        fault_code="HSRP_SPLIT_BRAIN_ACTIVE_ACTIVE",
                        severity=FaultSeverity.CRITICAL,
                        node_name=eligible[0]["node_name"],
                        group_or_area=str(eligible[0]["group_id"]),
                        summary=f"HSRP split-brain risk on {gkey}: inter-switch link down prevents Hello exchange",
                        root_cause="Loss of Layer 2 Hellos between HSRP peers causes both routers to claim Active ownership of the Virtual IP/MAC.",
                        remediation_hint="Restore the trunk link carrying HSRP Hello multicast packets between peers.",
                        ccna_objective="3.5 Describe the purpose, functions, and concepts of first hop redundancy protocols",
                    )
                )

            active_name = active_member["node_name"] if active_member else None
            standby_name = standby_member["node_name"] if standby_member else None

            if prev_active and active_name and prev_active != active_name:
                events.append(
                    {
                        "type": "HSRP_ACTIVE_CHANGED",
                        "group": gkey,
                        "previous_active": prev_active,
                        "new_active": active_name,
                    }
                )

            groups_out[gkey] = {
                "group_key": gkey,
                "group_id": gmembers[0]["group_id"],
                "vlan_id": gmembers[0]["vlan_id"],
                "virtual_ip": active_member["virtual_ip"] if active_member else gmembers[0]["virtual_ip"],
                "virtual_mac": gmembers[0]["virtual_mac"],
                "active_router": active_name,
                "standby_router": standby_name,
            }

            for m in gmembers:
                if not m["admin_up"] or not m["virtual_ip"]:
                    fsm = HSRPFSMState.INITIAL
                elif active_member and m["node_name"] == active_member["node_name"] and m["interface"] == active_member["interface"]:
                    fsm = HSRPFSMState.ACTIVE
                elif standby_member and m["node_name"] == standby_member["node_name"] and m["interface"] == standby_member["interface"]:
                    fsm = HSRPFSMState.STANDBY
                else:
                    fsm = HSRPFSMState.LISTEN

                members_out.append(
                    HSRPMemberEntry(
                        node_name=m["node_name"],
                        interface=m["interface"],
                        vlan_id=m["vlan_id"],
                        group_id=m["group_id"],
                        version=m["version"],
                        virtual_ip=m["virtual_ip"],
                        virtual_mac=m["virtual_mac"],
                        configured_priority=m["configured_priority"],
                        effective_priority=m["effective_priority"],
                        preempt=m["preempt"],
                        state=fsm,
                        active_router=active_name,
                        standby_router=standby_name,
                        tracked_objects=m["tracked_objects"],
                    )
                )

        existing = await self.hsrp_repo.get_by_revision(session_id, snapshot.revision)
        if existing:
            existing.groups_json = groups_out
            existing.members_json = [m.model_dump(mode="json") for m in members_out]
            existing.tracking_objects_json = tracking_objects
            existing.events_json = events
            existing.fault_signatures_json = [f.model_dump(mode="json") for f in faults]
            return await self.hsrp_repo.save(existing)

        state = ENEHSRPState(
            session_id=session_id,
            snapshot_revision=snapshot.revision,
            groups_json=groups_out,
            members_json=[m.model_dump(mode="json") for m in members_out],
            tracking_objects_json=tracking_objects,
            events_json=events,
            fault_signatures_json=[f.model_dump(mode="json") for f in faults],
        )
        return await self.hsrp_repo.save(state)

    async def resolve_active_gateway(
        self,
        session_id: UUID,
        request: HSRPGatewayResolutionRequest,
    ) -> HSRPGatewayResolutionResponse:
        hsrp = await self.hsrp_repo.get_latest(session_id)
        if not hsrp:
            return HSRPGatewayResolutionResponse(
                host_ip=request.host_ip,
                gateway_vip=request.gateway_vip,
                resolved=False,
                verdict=PacketFlowVerdict(
                    engine="HSRP",
                    permitted=False,
                    action="NO_HSRP_STATE",
                    reason="No HSRP groups configured in session.",
                ),
            )

        for gkey, ginfo in hsrp.groups_json.items():
            if ginfo.get("virtual_ip") == request.gateway_vip:
                if request.vlan_id is not None and ginfo.get("vlan_id") not in (None, request.vlan_id):
                    continue
                active_node = ginfo.get("active_router")
                if not active_node:
                    return HSRPGatewayResolutionResponse(
                        host_ip=request.host_ip,
                        gateway_vip=request.gateway_vip,
                        resolved=False,
                        group_id=ginfo["group_id"],
                        verdict=PacketFlowVerdict(
                            engine="HSRP",
                            permitted=False,
                            action="HSRP_NO_ACTIVE_GATEWAY",
                            reason=f"HSRP Group {ginfo['group_id']} ({request.gateway_vip}) has no Active router.",
                        ),
                    )
                active_member = next(
                    (
                        m
                        for m in hsrp.members_json
                        if m["node_name"] == active_node and m["group_id"] == ginfo["group_id"]
                    ),
                    {},
                )
                return HSRPGatewayResolutionResponse(
                    host_ip=request.host_ip,
                    gateway_vip=request.gateway_vip,
                    resolved=True,
                    group_id=ginfo["group_id"],
                    resolved_active_gateway=active_node,
                    active_interface=active_member.get("interface"),
                    standby_gateway=ginfo.get("standby_router"),
                    virtual_mac=ginfo.get("virtual_mac"),
                    verdict=PacketFlowVerdict(
                        engine="HSRP",
                        permitted=True,
                        action="HSRP_GATEWAY_RESOLVED",
                        reason=f"VIP {request.gateway_vip} resolved to Active gateway {active_node} ({ginfo.get('virtual_mac')}).",
                        matched_rule_or_state=gkey,
                        metadata=ginfo,
                    ),
                )

        return HSRPGatewayResolutionResponse(
            host_ip=request.host_ip,
            gateway_vip=request.gateway_vip,
            resolved=False,
            verdict=PacketFlowVerdict(
                engine="HSRP",
                permitted=False,
                action="HSRP_VIP_NOT_FOUND",
                reason=f"No HSRP group owns Virtual IP {request.gateway_vip}.",
            ),
        )

    async def collect_fault_signatures(self, session_id: UUID) -> List[PhaseCFaultSignature]:
        hsrp = await self.hsrp_repo.get_latest(session_id)
        if not hsrp:
            return []
        return [PhaseCFaultSignature.model_validate(f) for f in hsrp.fault_signatures_json]
