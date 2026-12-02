from __future__ import annotations

import random
import uuid
from typing import List, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.contracts.phase_e_interfaces import FaultEngineInterface
from app.ene.engines.fault_catalog import FAULT_CATALOG
from app.ene.repositories.ene_repositories import (
    ConfigRegistryRepository,
    NetworkStateRepository,
    TopologyRepository,
)
from app.ene.schemas.ene_schemas import TopologyLinkInput
from app.ene.schemas.phase_e_schemas import (
    FaultCatalogCode,
    FaultInjectionRequest,
    InjectedFaultRecord,
    RootCauseCorrelationReport,
    TroubleshootingTechnology,
)
from app.ene.services.ene_orchestrator import ENEOrchestratorService
from app.ene.services.phase_b_orchestrator import PhaseBOrchestratorService
from app.ene.services.phase_c_orchestrator import PhaseCOrchestratorService


class FaultEngine(FaultEngineInterface):
    """
    Engine 10A: Fault Injection & Detection Engine.
    Injects realistic Layer 1, Layer 2 (STP/VLAN/Trunk), DHCP, ACL, OSPF, HSRP, and NAT
    faults into live session configs/topology and re-reconciles Phases A -> B -> C.
    """

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    def _select_fault_codes(self, request: FaultInjectionRequest) -> List[FaultCatalogCode]:
        if request.fault_types:
            return request.fault_types

        pool = list(FAULT_CATALOG.values())
        if request.technology:
            pool = [b for b in pool if b.technology == request.technology]
        if request.ccna_domain:
            pool = [b for b in pool if b.ccna_domain == request.ccna_domain]
        if not pool:
            pool = list(FAULT_CATALOG.values())

        k = min(request.fault_count, len(pool))
        chosen = random.sample(pool, k=k)
        return [b.code for b in chosen]

    async def inject_faults(self, request: FaultInjectionRequest) -> List[InjectedFaultRecord]:
        session_id = request.session_id
        snap = await NetworkStateRepository(self.db).get_latest_snapshot(session_id)
        if not snap:
            raise ValueError(f"No Phase A Network Snapshot found for session '{session_id}'.")
        topo = await TopologyRepository(self.db).get_graph_by_session(session_id)

        selected_codes = self._select_fault_codes(request)
        phase_a = ENEOrchestratorService(self.db)
        records: List[InjectedFaultRecord] = []

        for code in selected_codes:
            bp = FAULT_CATALOG[code]
            target_dev = None
            if request.target_node:
                target_dev = next((d for d in snap.devices if d.node_name == request.target_node), None)

            if not target_dev:
                # Pick most relevant device by role
                if bp.technology == TroubleshootingTechnology.STP:
                    target_dev = next((d for d in snap.devices if "switch" in d.device_role), snap.devices[0])
                elif bp.technology in (
                    TroubleshootingTechnology.OSPF,
                    TroubleshootingTechnology.NAT,
                    TroubleshootingTechnology.ACL,
                    TroubleshootingTechnology.DHCP,
                ):
                    target_dev = next((d for d in snap.devices if d.device_role == "router"), snap.devices[0])
                else:
                    target_dev = snap.devices[0]

            node_name = target_dev.node_name
            if_names = [k for k in target_dev.interfaces_json.keys() if not k.lower().startswith("lo")]
            target_if = request.target_interface or (if_names[0] if if_names else "GigabitEthernet0/0")
            cmds: List[str] = []

            if code == FaultCatalogCode.L1_INTERFACE_SHUTDOWN:
                cmds = [f"interface {target_if}", "shutdown"]
            elif code == FaultCatalogCode.L1_CABLE_DISCONNECT and topo and topo.links:
                lk = topo.links[0]
                updated_links = [
                    TopologyLinkInput(
                        link_id=l.link_id,
                        src_node=l.src_node,
                        src_if=l.src_if,
                        dst_node=l.dst_node,
                        dst_if=l.dst_if,
                        admin_up=(False if l.link_id == lk.link_id else l.admin_up),
                    )
                    for l in topo.links
                ]
                await phase_a.build_session_topology(session_id, updated_links)
                node_name = lk.src_node
                target_if = lk.src_if
            elif code == FaultCatalogCode.L1_WRONG_SPEED:
                cmds = [f"interface {target_if}", "speed 10"]
            elif code == FaultCatalogCode.L1_WRONG_DUPLEX:
                cmds = [f"interface {target_if}", "duplex half"]
            elif code == FaultCatalogCode.L2_WRONG_VLAN:
                cmds = [f"interface {target_if}", "switchport mode access", "switchport access vlan 999"]
            elif code == FaultCatalogCode.L2_MISSING_VLAN:
                cmds = [f"interface {target_if}", "switchport mode access", "switchport access vlan 777"]
            elif code == FaultCatalogCode.L2_WRONG_TRUNK:
                cmds = [f"interface {target_if}", "switchport mode trunk", "switchport trunk allowed vlan 999"]
            elif code == FaultCatalogCode.L2_WRONG_NATIVE_VLAN:
                cmds = [f"interface {target_if}", "switchport mode trunk", "switchport trunk native vlan 99"]
            elif code == FaultCatalogCode.L2_STP_ROOT_ISSUE:
                cmds = ["spanning-tree vlan 1 priority 61440", "spanning-tree vlan 10 priority 61440"]
            elif code == FaultCatalogCode.L2_ETHERCHANNEL_MISMATCH:
                cmds = [f"interface {target_if}", "channel-group 1 mode passive"]
            elif code == FaultCatalogCode.L2_BPDU_GUARD_VIOLATION:
                cmds = [f"interface {target_if}", "spanning-tree portfast", "spanning-tree bpduguard enable"]
            elif code == FaultCatalogCode.DHCP_WRONG_POOL:
                cmds = ["ip dhcp pool FAULT_POOL", "network 198.18.0.0 255.255.255.0", "default-router 198.18.0.1"]
            elif code == FaultCatalogCode.DHCP_WRONG_GATEWAY:
                cmds = ["ip dhcp pool FAULT_GW_POOL", "network 10.10.10.0 255.255.255.0", "default-router 10.99.99.1"]
            elif code == FaultCatalogCode.DHCP_WRONG_EXCLUDED_RANGE:
                cmds = ["ip dhcp excluded-address 10.10.10.1 10.10.10.254"]
            elif code == FaultCatalogCode.DHCP_POOL_EXHAUSTION:
                cmds = ["ip dhcp pool EXHAUSTED_POOL", "network 10.250.250.0 255.255.255.252", "default-router 10.250.250.1", "ip dhcp excluded-address 10.250.250.1 10.250.250.2"]
            elif code == FaultCatalogCode.DHCP_WRONG_HELPER_ADDRESS:
                cmds = [f"interface {target_if}", "ip helper-address 192.0.2.254"]
            elif code == FaultCatalogCode.ACL_WRONG_DIRECTION:
                cmds = ["ip access-list extended BLOCK_ALL", "deny ip any any", f"interface {target_if}", "ip access-group BLOCK_ALL in"]
            elif code == FaultCatalogCode.ACL_WRONG_WILDCARD_MASK:
                cmds = ["ip access-list extended BAD_WC", "permit ip 10.10.10.0 255.255.255.0 any", f"interface {target_if}", "ip access-group BAD_WC in"]
            elif code in (FaultCatalogCode.ACL_MISSING_PERMIT, FaultCatalogCode.ACL_IMPLICIT_DENY):
                cmds = ["ip access-list extended STRICT_DENY", "deny tcp any any eq 23", f"interface {target_if}", "ip access-group STRICT_DENY in"]
            elif code == FaultCatalogCode.ACL_MISSING_DENY:
                cmds = ["ip access-list extended OPEN_ALL", "permit ip any any", f"interface {target_if}", "ip access-group OPEN_ALL in"]
            elif code == FaultCatalogCode.OSPF_AREA_MISMATCH:
                cmds = ["router ospf 1", "no network 172.16.0.0 0.0.0.3 area 0", "network 0.0.0.0 255.255.255.255 area 51"]
            elif code == FaultCatalogCode.OSPF_ROUTER_ID_DUPLICATE:
                cmds = ["router ospf 1", "router-id 10.255.255.1"]
            elif code == FaultCatalogCode.OSPF_HELLO_MISMATCH:
                cmds = [f"interface {target_if}", "ip ospf hello-interval 25"]
            elif code == FaultCatalogCode.OSPF_DEAD_TIMER_MISMATCH:
                cmds = [f"interface {target_if}", "ip ospf dead-interval 99"]
            elif code == FaultCatalogCode.OSPF_NETWORK_STATEMENT_MISSING:
                cmds = ["router ospf 1", "network 198.51.100.0 0.0.0.255 area 0"]
            elif code == FaultCatalogCode.OSPF_PASSIVE_INTERFACE_ERROR:
                cmds = ["router ospf 1", "passive-interface default"]
            elif code == FaultCatalogCode.OSPF_MTU_MISMATCH:
                cmds = [f"interface {target_if}", "ip mtu 1400"]
            elif code == FaultCatalogCode.HSRP_WRONG_VIP:
                cmds = [f"interface {target_if}", "standby 10 ip 10.10.99.254"]
            elif code == FaultCatalogCode.HSRP_WRONG_PRIORITY:
                cmds = [f"interface {target_if}", "standby 10 priority 50"]
            elif code == FaultCatalogCode.HSRP_MISSING_PREEMPT:
                cmds = [f"interface {target_if}", "no standby 10 preempt"]
            elif code == FaultCatalogCode.HSRP_INTERFACE_TRACKING_FAILURE:
                cmds = [f"interface {target_if}", f"standby 10 track {target_if} decrement 60"]
            elif code == FaultCatalogCode.HSRP_SPLIT_BRAIN:
                cmds = [f"interface {target_if}", "standby 10 ip 10.10.10.1"]
            elif code == FaultCatalogCode.NAT_MISSING_INSIDE_INTERFACE:
                cmds = [f"interface {target_if}", "no ip nat inside"]
            elif code == FaultCatalogCode.NAT_MISSING_OUTSIDE_INTERFACE:
                wan_if = if_names[-1] if if_names else target_if
                target_if = wan_if
                cmds = [f"interface {wan_if}", "no ip nat outside"]
            elif code == FaultCatalogCode.NAT_WRONG_ACL:
                cmds = ["ip nat inside source list 99 interface GigabitEthernet0/1 overload"]
            elif code == FaultCatalogCode.NAT_WRONG_POOL:
                cmds = ["ip nat inside source list 10 pool NON_EXISTENT_POOL overload"]
            elif code == FaultCatalogCode.NAT_MISSING_OVERLOAD:
                cmds = ["ip nat pool SMALL_POOL 203.0.113.10 203.0.113.10 netmask 255.255.255.252", "ip nat inside source list 10 pool SMALL_POOL"]

            if cmds:
                await phase_a.apply_cli_commands(session_id, node_name, cmds)

            records.append(
                InjectedFaultRecord(
                    fault_id=uuid.uuid4(),
                    fault_type=code,
                    technology=bp.technology,
                    ccna_domain=bp.ccna_domain,
                    ccna_objective=bp.ccna_objective,
                    affected_devices=[node_name],
                    affected_interface=target_if,
                    injected_commands=cmds,
                    expected_symptoms=bp.symptoms,
                    expected_investigation=bp.investigation_commands,
                    expected_fixes=bp.expected_fixes,
                    expected_verification=bp.verification_commands,
                )
            )

        # Re-converge Phase B and Phase C so all runtime states reflect the injected fault(s)
        await PhaseBOrchestratorService(self.db).reconcile_phase_b(session_id)
        await PhaseCOrchestratorService(self.db).reconcile_phase_c(session_id)
        return records

    async def detect_faults(self, session_id: UUID) -> RootCauseCorrelationReport:
        from app.ene.engines.root_cause_engine import RootCauseEngine

        return await RootCauseEngine(self.db).correlate_root_cause(session_id)
