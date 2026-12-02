from __future__ import annotations

import hashlib
import ipaddress
from collections import deque
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.contracts.phase_d_interfaces import FlowProcessorInterface
from app.ene.engines.acl_engine import ACLEngine
from app.ene.engines.dhcp_engine import DHCPEngine
from app.ene.engines.hsrp_engine import HSRPEngine
from app.ene.engines.nat_engine import NATEngine
from app.ene.engines.ospf_engine import OSPFEngine
from app.ene.engines.stp_engine import STPEngine
from app.ene.models.ene_models import ENEDeviceState, ENENetworkSnapshot, ENETopologyGraph
from app.ene.repositories.ene_repositories import NetworkStateRepository, TopologyRepository
from app.ene.schemas.phase_b_schemas import ACLPacketEvalRequest, DHCPDORARequest
from app.ene.schemas.phase_c_schemas import (
    HSRPGatewayResolutionRequest,
    NATTranslationRequest,
    OSPFRouteResolutionRequest,
)
from app.ene.schemas.phase_d_schemas import (
    ARPVisualizationPanel,
    OverlayColor,
    PacketFinalVerdict,
    PacketTraceHop,
    PacketTraceRequest,
    ProtocolVisualizationsBundle,
    SupportedPacketProtocol,
    TopologyLinkOverlay,
    TopologyNodeOverlay,
    TopologyOverlayBundle,
)


def _node_mac(node_name: str, if_name: str = "eth0") -> str:
    h = hashlib.sha1(f"{node_name}:{if_name}".encode("utf-8")).hexdigest()[:12]
    return f"{h[0:4]}.{h[4:8]}.{h[8:12]}"


def _default_ports_for_protocol(proto: SupportedPacketProtocol, src_port: Optional[int], dst_port: Optional[int]) -> Tuple[Optional[int], Optional[int], str]:
    if proto == SupportedPacketProtocol.HTTP:
        return src_port or 51200, dst_port or 80, "tcp"
    if proto == SupportedPacketProtocol.HTTPS:
        return src_port or 51201, dst_port or 443, "tcp"
    if proto == SupportedPacketProtocol.SSH:
        return src_port or 51202, dst_port or 22, "tcp"
    if proto == SupportedPacketProtocol.DNS:
        return src_port or 51203, dst_port or 53, "udp"
    if proto == SupportedPacketProtocol.DHCP:
        return src_port or 68, dst_port or 67, "udp"
    if proto == SupportedPacketProtocol.TCP:
        return src_port or 50000, dst_port or 80, "tcp"
    if proto == SupportedPacketProtocol.UDP:
        return src_port or 50001, dst_port or 53, "udp"
    if proto == SupportedPacketProtocol.ICMP:
        return None, None, "icmp"
    return src_port, dst_port, "ip"


class FlowProcessor(FlowProcessorInterface):
    """
    Simulates real Cisco Packet Tracer / IOS packet traversal hop-by-hop across:
      - Access Switches (STP Port State & VLAN tagging)
      - ARP & HSRP Active Gateway Resolution (Virtual IP -> Virtual MAC -> Active Router)
      - Inbound & Outbound ACL Evaluation (Top-down first-match + implicit deny)
      - Connected / Static / OSPF SPF Longest-Prefix-Match Routing + TTL decrement
      - Inside->Outside NAT / PAT Overload translation
    """

    def __init__(self, db: AsyncSession, arp_cache: Optional[Dict[str, str]] = None) -> None:
        self.db = db
        self.arp_cache: Dict[str, str] = dict(arp_cache or {})
        self.stp_engine = STPEngine(db)
        self.dhcp_engine = DHCPEngine(db)
        self.acl_engine = ACLEngine(db)
        self.ospf_engine = OSPFEngine(db)
        self.hsrp_engine = HSRPEngine(db)
        self.nat_engine = NATEngine(db)

    def _find_link_between(
        self, topology: ENETopologyGraph, node_a: str, node_b: str
    ) -> Optional[Tuple[str, str, str]]:
        """Returns (link_id, a_if, b_if) for an operational link connecting node_a and node_b."""
        for lk in topology.links:
            if not lk.oper_up:
                continue
            if lk.src_node == node_a and lk.dst_node == node_b:
                return lk.link_id, lk.src_if, lk.dst_if
            if lk.dst_node == node_a and lk.src_node == node_b:
                return lk.link_id, lk.dst_if, lk.src_if
        return None

    def _shortest_l2_path(
        self,
        topology: ENETopologyGraph,
        devices_by_name: Dict[str, ENEDeviceState],
        start_node: str,
        target_node: str,
    ) -> List[str]:
        """Finds hop path from start_node to target_node across operational links."""
        if start_node == target_node:
            return [start_node]
        visited = {start_node}
        q: deque[List[str]] = deque([[start_node]])
        while q:
            path = q.popleft()
            curr = path[-1]
            for lk in topology.links:
                if not lk.oper_up:
                    continue
                nxt = None
                if lk.src_node == curr:
                    nxt = lk.dst_node
                elif lk.dst_node == curr:
                    nxt = lk.src_node
                if not nxt or nxt in visited:
                    continue
                if nxt == target_node:
                    return path + [nxt]
                dev = devices_by_name.get(nxt)
                if dev and dev.device_role in ("l2_switch", "l3_switch", "switch"):
                    visited.add(nxt)
                    q.append(path + [nxt])
        return [start_node]

    def _resolve_node_for_ip(
        self, devices: List[ENEDeviceState], ip_str: str
    ) -> Optional[Tuple[str, str, str]]:
        """Returns (node_name, interface_name, subnet_cidr) if ip_str is configured on a device interface."""
        try:
            target = ipaddress.IPv4Address(ip_str)
        except ValueError:
            return None
        for dev in devices:
            for if_name, idata in dev.interfaces_json.items():
                if not idata.get("admin_up", True) or not idata.get("ipv4"):
                    continue
                parts = idata["ipv4"].split()
                iface_obj = (
                    ipaddress.IPv4Interface(f"{parts[0]}/{parts[1]}")
                    if len(parts) == 2
                    else ipaddress.IPv4Interface(parts[0])
                )
                if iface_obj.ip == target:
                    return dev.node_name, if_name, str(iface_obj.network)
        return None

    def _resolve_directly_connected_subnet(
        self, dev: ENEDeviceState, dst_ip: str
    ) -> Optional[Tuple[str, str]]:
        """Returns (egress_interface, subnet_cidr) if dst_ip belongs to a connected interface on dev."""
        try:
            target = ipaddress.IPv4Address(dst_ip)
        except ValueError:
            return None
        for if_name, idata in dev.interfaces_json.items():
            if not idata.get("admin_up", True) or not idata.get("ipv4"):
                continue
            parts = idata["ipv4"].split()
            iface_obj = (
                ipaddress.IPv4Interface(f"{parts[0]}/{parts[1]}")
                if len(parts) == 2
                else ipaddress.IPv4Interface(parts[0])
            )
            if target in iface_obj.network:
                return if_name, str(iface_obj.network)
        return None

    async def simulate_flow(
        self, request: PacketTraceRequest
    ) -> tuple[
        PacketFinalVerdict,
        str,
        str,
        str,
        List[PacketTraceHop],
        ProtocolVisualizationsBundle,
        TopologyOverlayBundle,
    ]:
        session_id = request.session_id
        snapshot = await NetworkStateRepository(self.db).get_latest_snapshot(session_id)
        if not snapshot:
            raise ValueError(f"No Phase A Network Snapshot found for session '{session_id}'.")
        topology = await TopologyRepository(self.db).get_graph_by_session(session_id)
        if not topology:
            raise ValueError(f"No Phase A Topology Graph found for session '{session_id}'.")

        devices_by_name: Dict[str, ENEDeviceState] = {d.node_name: d for d in snapshot.devices}
        src_dev = devices_by_name.get(request.source_node)

        # Resolve Source IP (explicit, configured on source_node, or via DHCP DORA if protocol==DHCP)
        cur_src_ip = request.source_ip
        if not cur_src_ip and src_dev:
            for idata in src_dev.interfaces_json.values():
                if idata.get("ipv4"):
                    cur_src_ip = idata["ipv4"].split()[0].split("/")[0]
                    break
        cur_src_ip = cur_src_ip or "0.0.0.0"

        # Resolve Destination IP (from node name or direct IP literal)
        dst_dev = devices_by_name.get(request.destination_target)
        cur_dst_ip = request.destination_ip
        if not cur_dst_ip and dst_dev:
            for idata in dst_dev.interfaces_json.values():
                if idata.get("ipv4"):
                    cur_dst_ip = idata["ipv4"].split()[0].split("/")[0]
                    break
        if not cur_dst_ip:
            cur_dst_ip = request.destination_target if "." in request.destination_target else "8.8.8.8"

        src_port, dst_port, l4_proto = _default_ports_for_protocol(
            request.protocol, request.src_port, request.dst_port
        )

        hops: List[PacketTraceHop] = []
        node_overlays: List[TopologyNodeOverlay] = []
        link_overlays: List[TopologyLinkOverlay] = []
        visuals = ProtocolVisualizationsBundle()
        ttl = request.initial_ttl

        # ------------------------------------------------------------------
        # Special Control-Plane Trace: DHCP DORA Simulation
        # ------------------------------------------------------------------
        if request.protocol == SupportedPacketProtocol.DHCP:
            # Find first connected switch/router
            adj_node = request.source_node
            adj_if = "Vlan1"
            for lk in topology.links:
                if lk.oper_up and lk.src_node == request.source_node:
                    adj_node, adj_if = lk.dst_node, lk.dst_if
                    break
                if lk.oper_up and lk.dst_node == request.source_node:
                    adj_node, adj_if = lk.src_node, lk.src_if
                    break

            dora = await self.dhcp_engine.simulate_dora(
                session_id,
                DHCPDORARequest(
                    client_node=request.source_node,
                    client_mac=request.source_mac or _node_mac(request.source_node),
                    ingress_switch_or_router=adj_node,
                    ingress_interface=adj_if,
                    vlan_id=request.source_vlan,
                ),
            )
            visuals.dhcp = dora.model_dump(mode="json")
            for idx, step in enumerate(dora.dora_trace, start=1):
                hops.append(
                    PacketTraceHop(
                        hop_number=idx,
                        device=adj_node if idx in (2, 4) else request.source_node,
                        device_role="dhcp_participant",
                        ingress_interface=adj_if,
                        egress_interface=adj_if,
                        vlan=request.source_vlan,
                        mac_address=step.src_mac,
                        source_ip=step.src_ip,
                        destination_ip=step.dst_ip,
                        src_port=68 if step.step in ("DISCOVER", "REQUEST") else 67,
                        dst_port=67 if step.step in ("DISCOVER", "REQUEST") else 68,
                        ttl=ttl,
                        routing_decision="Broadcast / Relay Agent",
                        nat_decision="N/A",
                        acl_decision="Permitted",
                        stp_decision="Forwarding",
                        hsrp_decision="N/A",
                        final_forwarding_action="FORWARDED" if dora.success else "DROPPED",
                        overlay_color=OverlayColor.YELLOW if step.step in ("DISCOVER", "REQUEST") else OverlayColor.GREEN,
                        explanation=step.detail,
                        expert_details=step.model_dump(mode="json"),
                    )
                )
            verdict = PacketFinalVerdict.DELIVERED if dora.success else PacketFinalVerdict.FAILED_DHCP
            result_str = (
                f"DHCP DORA completed: assigned {dora.assigned_ip} (GW {dora.default_gateway})."
                if dora.success
                else dora.verdict.reason
            )
            node_overlays.append(
                TopologyNodeOverlay(
                    node_name=request.source_node,
                    color=OverlayColor.GREEN if dora.success else OverlayColor.RED,
                    badge=dora.assigned_ip or "DHCP FAIL",
                    status="SOURCE",
                )
            )
            return verdict, result_str, cur_src_ip, cur_dst_ip, hops, visuals, TopologyOverlayBundle(nodes=node_overlays, links=link_overlays)

        # ------------------------------------------------------------------
        # Step 1: Source Host Hop & ARP / HSRP Gateway Resolution
        # ------------------------------------------------------------------
        src_mac = request.source_mac or _node_mac(request.source_node)
        hops.append(
            PacketTraceHop(
                hop_number=1,
                device=request.source_node,
                device_role=src_dev.device_role if src_dev else "endpoint",
                ingress_interface=None,
                egress_interface="eth0",
                vlan=request.source_vlan,
                mac_address=src_mac,
                source_ip=cur_src_ip,
                destination_ip=cur_dst_ip,
                src_port=src_port,
                dst_port=dst_port,
                ttl=ttl,
                routing_decision="Originate frame toward Default Gateway or local subnet",
                nat_decision="None",
                acl_decision="None",
                stp_decision="Edge PortFast",
                hsrp_decision="Pending ARP/HSRP resolution" if request.gateway_ip else "Direct",
                final_forwarding_action="FORWARDED",
                overlay_color=OverlayColor.GREEN,
                explanation=f"{request.source_node} ({cur_src_ip}) encapsulates {request.protocol.value} packet destined for {cur_dst_ip}.",
            )
        )
        node_overlays.append(
            TopologyNodeOverlay(
                node_name=request.source_node,
                color=OverlayColor.GREEN,
                badge=f"SRC {cur_src_ip}",
                status="SOURCE",
            )
        )

        # Determine first-hop L3 gateway node (via HSRP VIP or direct gateway IP)
        first_l3_node: Optional[str] = None
        gateway_mac: Optional[str] = None
        used_hsrp = False

        if request.gateway_ip:
            hsrp_res = await self.hsrp_engine.resolve_active_gateway(
                session_id,
                HSRPGatewayResolutionRequest(
                    host_ip=cur_src_ip,
                    gateway_vip=request.gateway_ip,
                    vlan_id=request.source_vlan,
                ),
            )
            if hsrp_res.resolved and hsrp_res.resolved_active_gateway:
                first_l3_node = hsrp_res.resolved_active_gateway
                gateway_mac = hsrp_res.virtual_mac
                used_hsrp = True
                visuals.hsrp = hsrp_res.model_dump(mode="json")
            else:
                owner = self._resolve_node_for_ip(snapshot.devices, request.gateway_ip)
                if owner:
                    first_l3_node = owner[0]
                    gateway_mac = _node_mac(owner[0], owner[1])
                else:
                    # ARP failed for gateway IP
                    visuals.arp = ARPVisualizationPanel(
                        triggered=True,
                        target_ip=request.gateway_ip,
                        cache_hit=False,
                        steps=[
                            {"step": "ARP_REQUEST", "detail": f"Who has {request.gateway_ip}? Tell {cur_src_ip}"},
                            {"step": "ARP_TIMEOUT", "detail": f"No ARP Reply received for gateway {request.gateway_ip}"},
                        ],
                    )
                    return (
                        PacketFinalVerdict.FAILED_ARP,
                        f"ARP resolution failed for default gateway {request.gateway_ip}.",
                        cur_src_ip,
                        cur_dst_ip,
                        hops,
                        visuals,
                        TopologyOverlayBundle(nodes=node_overlays, links=link_overlays),
                    )

            # Populate ARP visualization panel
            cache_hit = request.gateway_ip in self.arp_cache
            self.arp_cache[request.gateway_ip] = gateway_mac or _node_mac(first_l3_node)
            visuals.arp = ARPVisualizationPanel(
                triggered=True,
                target_ip=request.gateway_ip,
                resolved_mac=self.arp_cache[request.gateway_ip],
                cache_hit=cache_hit,
                steps=(
                    [{"step": "ARP_CACHE_HIT", "detail": f"{request.gateway_ip} -> {self.arp_cache[request.gateway_ip]} found in ARP cache"}]
                    if cache_hit
                    else [
                        {"step": "ARP_BROADCAST", "detail": f"{request.source_node} floods ARP Request: Who has {request.gateway_ip}?"},
                        {"step": "ARP_REPLY", "detail": f"{first_l3_node} replies with {'HSRP Virtual ' if used_hsrp else ''}MAC {self.arp_cache[request.gateway_ip]}"},
                        {"step": "ARP_CACHE_LEARN", "detail": f"Learned {request.gateway_ip} -> {self.arp_cache[request.gateway_ip]}"},
                    ]
                ),
            )

        # If source_node itself is a router/L3 switch, start L3 forwarding directly on it
        if src_dev and src_dev.device_role in ("router", "l3_switch"):
            first_l3_node = request.source_node

        # ------------------------------------------------------------------
        # Step 2: Layer 2 Switching Path (Source -> First L3 Gateway) with STP Checks
        # ------------------------------------------------------------------
        if first_l3_node and first_l3_node != request.source_node:
            l2_hops = self._shortest_l2_path(topology, devices_by_name, request.source_node, first_l3_node)
            for idx in range(len(l2_hops) - 1):
                curr_n = l2_hops[idx]
                next_n = l2_hops[idx + 1]
                link_info = self._find_link_between(topology, curr_n, next_n)
                link_id = link_info[0] if link_info else None
                out_if = link_info[1] if link_info else "GigabitEthernet0/1"
                in_if = link_info[2] if link_info else "GigabitEthernet0/1"

                # Check STP traversal on switch ports
                for chk_node, chk_if in ((curr_n, out_if), (next_n, in_if)):
                    cdev = devices_by_name.get(chk_node)
                    if cdev and cdev.device_role in ("l2_switch", "l3_switch", "switch"):
                        stp_v = await self.stp_engine.can_packet_traverse_interface(
                            session_id, chk_node, chk_if, vlan_id=request.source_vlan
                        )
                        visuals.stp = stp_v.model_dump(mode="json")
                        if not stp_v.permitted:
                            hops.append(
                                PacketTraceHop(
                                    hop_number=len(hops) + 1,
                                    device=chk_node,
                                    device_role=cdev.device_role,
                                    ingress_interface=chk_if,
                                    egress_interface=None,
                                    vlan=request.source_vlan,
                                    mac_address=gateway_mac or _node_mac(chk_node, chk_if),
                                    source_ip=cur_src_ip,
                                    destination_ip=cur_dst_ip,
                                    src_port=src_port,
                                    dst_port=dst_port,
                                    ttl=ttl,
                                    routing_decision="Layer 2 Switching",
                                    nat_decision="None",
                                    acl_decision="N/A",
                                    stp_decision=stp_v.reason,
                                    hsrp_decision="N/A",
                                    final_forwarding_action="DROPPED",
                                    overlay_color=OverlayColor.RED,
                                    explanation=f"Frame dropped at {chk_node}:{chk_if} because {stp_v.reason}",
                                )
                            )
                            node_overlays.append(
                                TopologyNodeOverlay(node_name=chk_node, color=OverlayColor.RED, badge="STP BLOCK", status="DROPPED_HERE")
                            )
                            link_overlays.append(
                                TopologyLinkOverlay(
                                    link_id=link_id, src_node=curr_n, src_if=out_if, dst_node=next_n, dst_if=in_if,
                                    color=OverlayColor.RED, label="STP Blocked"
                                )
                            )
                            return (
                                PacketFinalVerdict.DROPPED_STP,
                                f"Packet dropped by STP on {chk_node}:{chk_if}.",
                                cur_src_ip,
                                cur_dst_ip,
                                hops,
                                visuals,
                                TopologyOverlayBundle(nodes=node_overlays, links=link_overlays),
                            )

                link_overlays.append(
                    TopologyLinkOverlay(
                        link_id=link_id,
                        src_node=curr_n,
                        src_if=out_if,
                        dst_node=next_n,
                        dst_if=in_if,
                        color=OverlayColor.PURPLE if (used_hsrp and next_n == first_l3_node) else OverlayColor.GREEN,
                        label=f"VLAN {request.source_vlan}" + (" -> HSRP Active" if (used_hsrp and next_n == first_l3_node) else ""),
                    )
                )

                # Record intermediate L2 switch hop
                next_dev = devices_by_name.get(next_n)
                if next_dev and next_dev.device_role in ("l2_switch", "switch"):
                    hops.append(
                        PacketTraceHop(
                            hop_number=len(hops) + 1,
                            device=next_n,
                            device_role=next_dev.device_role,
                            ingress_interface=in_if,
                            egress_interface="Trunk/Uplink",
                            vlan=request.source_vlan,
                            mac_address=gateway_mac or _node_mac(next_n, in_if),
                            source_ip=cur_src_ip,
                            destination_ip=cur_dst_ip,
                            src_port=src_port,
                            dst_port=dst_port,
                            ttl=ttl,
                            routing_decision="MAC Table Lookup (L2 Frame Switch)",
                            nat_decision="None",
                            acl_decision="None",
                            stp_decision="Forwarding",
                            hsrp_decision="Forwarding toward HSRP vMAC" if used_hsrp else "N/A",
                            final_forwarding_action="FORWARDED",
                            overlay_color=OverlayColor.GREEN,
                            explanation=f"{next_n} switches Ethernet frame on VLAN {request.source_vlan} toward {first_l3_node}.",
                        )
                    )
                    node_overlays.append(
                        TopologyNodeOverlay(node_name=next_n, color=OverlayColor.GREEN, badge=f"VLAN {request.source_vlan}", status="TRANSIT")
                    )

        # ------------------------------------------------------------------
        # Step 3: Multi-Hop Layer 3 Routing Loop (Ingress ACL -> RIB/OSPF -> Egress ACL -> NAT)
        # ------------------------------------------------------------------
        current_router = first_l3_node
        ingress_if: Optional[str] = f"Vlan{request.source_vlan}" if used_hsrp else None
        visited_routers: set[str] = set()

        while current_router:
            if current_router in visited_routers:
                return (
                    PacketFinalVerdict.TTL_EXPIRED,
                    f"Routing loop detected revisiting {current_router}.",
                    cur_src_ip,
                    cur_dst_ip,
                    hops,
                    visuals,
                    TopologyOverlayBundle(nodes=node_overlays, links=link_overlays),
                )
            visited_routers.add(current_router)
            rdev = devices_by_name.get(current_router)
            if not rdev:
                break

            ttl -= 1
            if ttl <= 0:
                hops.append(
                    PacketTraceHop(
                        hop_number=len(hops) + 1,
                        device=current_router,
                        device_role=rdev.device_role,
                        ingress_interface=ingress_if,
                        vlan=request.source_vlan,
                        mac_address=_node_mac(current_router),
                        source_ip=cur_src_ip,
                        destination_ip=cur_dst_ip,
                        src_port=src_port,
                        dst_port=dst_port,
                        ttl=0,
                        routing_decision="TTL Expired",
                        nat_decision="None",
                        acl_decision="None",
                        stp_decision="N/A",
                        hsrp_decision="N/A",
                        final_forwarding_action="DROPPED",
                        overlay_color=OverlayColor.RED,
                        explanation=f"{current_router} dropped packet because IPv4 TTL reached 0.",
                    )
                )
                return (
                    PacketFinalVerdict.TTL_EXPIRED,
                    f"TTL expired at {current_router}.",
                    cur_src_ip,
                    cur_dst_ip,
                    hops,
                    visuals,
                    TopologyOverlayBundle(nodes=node_overlays, links=link_overlays),
                )

            # 3A. Inbound ACL check on ingress_if
            acl_in_summary = "No inbound ACL"
            hop_color = OverlayColor.PURPLE if (used_hsrp and current_router == first_l3_node) else OverlayColor.GREEN
            if ingress_if:
                acl_in = await self.acl_engine.evaluate_packet(
                    session_id,
                    ACLPacketEvalRequest(
                        node_name=current_router,
                        interface=ingress_if,
                        direction="in",
                        protocol=l4_proto,
                        src_ip=cur_src_ip,
                        dst_ip=cur_dst_ip,
                        src_port=src_port,
                        dst_port=dst_port,
                        tcp_established=request.tcp_established,
                    ),
                )
                if acl_in.acl_name:
                    visuals.acl = acl_in.model_dump(mode="json")
                    acl_in_summary = f"Inbound ACL {acl_in.acl_name}: {acl_in.verdict.action}"
                    hop_color = OverlayColor.ORANGE
                    if not acl_in.verdict.permitted:
                        hops.append(
                            PacketTraceHop(
                                hop_number=len(hops) + 1,
                                device=current_router,
                                device_role=rdev.device_role,
                                ingress_interface=ingress_if,
                                vlan=request.source_vlan,
                                mac_address=_node_mac(current_router, ingress_if),
                                source_ip=cur_src_ip,
                                destination_ip=cur_dst_ip,
                                src_port=src_port,
                                dst_port=dst_port,
                                ttl=ttl,
                                routing_decision="Aborted before routing (dropped on ingress)",
                                nat_decision="None",
                                acl_decision=acl_in.verdict.reason,
                                stp_decision="N/A",
                                hsrp_decision="Active Gateway" if (used_hsrp and current_router == first_l3_node) else "N/A",
                                final_forwarding_action="DROPPED",
                                overlay_color=OverlayColor.RED,
                                explanation=f"Inbound ACL {acl_in.acl_name} on {current_router}:{ingress_if} denied traffic: {acl_in.verdict.reason}",
                            )
                        )
                        node_overlays.append(
                            TopologyNodeOverlay(node_name=current_router, color=OverlayColor.RED, badge="ACL DENY", status="DROPPED_HERE")
                        )
                        return (
                            PacketFinalVerdict.DROPPED_ACL,
                            f"Packet denied by inbound ACL '{acl_in.acl_name}' on {current_router}:{ingress_if}.",
                            cur_src_ip,
                            cur_dst_ip,
                            hops,
                            visuals,
                            TopologyOverlayBundle(nodes=node_overlays, links=link_overlays),
                        )

            # 3B. Check if destination IP belongs to this router itself or a directly connected subnet
            local_owner = self._resolve_node_for_ip(snapshot.devices, cur_dst_ip)
            if local_owner and local_owner[0] == current_router:
                hops.append(
                    PacketTraceHop(
                        hop_number=len(hops) + 1,
                        device=current_router,
                        device_role=rdev.device_role,
                        ingress_interface=ingress_if,
                        egress_interface=local_owner[1],
                        mac_address=_node_mac(current_router, local_owner[1]),
                        source_ip=cur_src_ip,
                        destination_ip=cur_dst_ip,
                        src_port=src_port,
                        dst_port=dst_port,
                        ttl=ttl,
                        routing_decision=f"Local IP ({local_owner[1]})",
                        nat_decision="None",
                        acl_decision=acl_in_summary,
                        stp_decision="N/A",
                        hsrp_decision="Active Gateway" if (used_hsrp and current_router == first_l3_node) else "N/A",
                        final_forwarding_action="DELIVERED",
                        overlay_color=OverlayColor.GREEN,
                        explanation=f"Packet delivered to local interface {local_owner[1]} ({cur_dst_ip}) on {current_router}.",
                    )
                )
                node_overlays.append(
                    TopologyNodeOverlay(node_name=current_router, color=OverlayColor.GREEN, badge="DELIVERED", status="DESTINATION")
                )
                return (
                    PacketFinalVerdict.DELIVERED,
                    f"Delivered to {current_router}:{local_owner[1]} ({cur_dst_ip}).",
                    cur_src_ip,
                    cur_dst_ip,
                    hops,
                    visuals,
                    TopologyOverlayBundle(nodes=node_overlays, links=link_overlays),
                )

            connected = self._resolve_directly_connected_subnet(rdev, cur_dst_ip)
            out_if: Optional[str] = None
            next_hop_ip: Optional[str] = None
            route_desc = ""

            if connected:
                out_if, conn_cidr = connected
                route_desc = f"Connected subnet {conn_cidr} via {out_if}"
            else:
                ospf_rt = await self.ospf_engine.resolve_route(
                    session_id,
                    OSPFRouteResolutionRequest(node_name=current_router, destination_ip=cur_dst_ip),
                )
                if ospf_rt.resolved and ospf_rt.outgoing_interface:
                    visuals.ospf = ospf_rt.model_dump(mode="json")
                    out_if = ospf_rt.outgoing_interface
                    next_hop_ip = ospf_rt.next_hop
                    route_desc = f"OSPF ({ospf_rt.route_type}) {ospf_rt.selected_route} via {next_hop_ip} ({out_if}), cost {ospf_rt.metric}"
                else:
                    hops.append(
                        PacketTraceHop(
                            hop_number=len(hops) + 1,
                            device=current_router,
                            device_role=rdev.device_role,
                            ingress_interface=ingress_if,
                            mac_address=_node_mac(current_router),
                            source_ip=cur_src_ip,
                            destination_ip=cur_dst_ip,
                            src_port=src_port,
                            dst_port=dst_port,
                            ttl=ttl,
                            routing_decision=f"No route to {cur_dst_ip} in RIB",
                            nat_decision="None",
                            acl_decision=acl_in_summary,
                            stp_decision="N/A",
                            hsrp_decision="Active Gateway" if (used_hsrp and current_router == first_l3_node) else "N/A",
                            final_forwarding_action="DROPPED",
                            overlay_color=OverlayColor.RED,
                            explanation=f"{current_router} dropped packet: no connected, static, or OSPF route matches {cur_dst_ip}.",
                        )
                    )
                    node_overlays.append(
                        TopologyNodeOverlay(node_name=current_router, color=OverlayColor.RED, badge="NO ROUTE", status="DROPPED_HERE")
                    )
                    return (
                        PacketFinalVerdict.DROPPED_NO_ROUTE,
                        f"Dropped on {current_router}: no route to {cur_dst_ip}.",
                        cur_src_ip,
                        cur_dst_ip,
                        hops,
                        visuals,
                        TopologyOverlayBundle(nodes=node_overlays, links=link_overlays),
                    )

            # 3C. Outbound ACL evaluation on out_if
            acl_out_summary = "No outbound ACL"
            if out_if:
                acl_out = await self.acl_engine.evaluate_packet(
                    session_id,
                    ACLPacketEvalRequest(
                        node_name=current_router,
                        interface=out_if,
                        direction="out",
                        protocol=l4_proto,
                        src_ip=cur_src_ip,
                        dst_ip=cur_dst_ip,
                        src_port=src_port,
                        dst_port=dst_port,
                        tcp_established=request.tcp_established,
                    ),
                )
                if acl_out.acl_name:
                    visuals.acl = acl_out.model_dump(mode="json")
                    acl_out_summary = f"Outbound ACL {acl_out.acl_name}: {acl_out.verdict.action}"
                    hop_color = OverlayColor.ORANGE
                    if not acl_out.verdict.permitted:
                        hops.append(
                            PacketTraceHop(
                                hop_number=len(hops) + 1,
                                device=current_router,
                                device_role=rdev.device_role,
                                ingress_interface=ingress_if,
                                egress_interface=out_if,
                                mac_address=_node_mac(current_router, out_if),
                                source_ip=cur_src_ip,
                                destination_ip=cur_dst_ip,
                                src_port=src_port,
                                dst_port=dst_port,
                                ttl=ttl,
                                routing_decision=route_desc,
                                nat_decision="Aborted (denied by outbound ACL)",
                                acl_decision=acl_out.verdict.reason,
                                stp_decision="N/A",
                                hsrp_decision="N/A",
                                final_forwarding_action="DROPPED",
                                overlay_color=OverlayColor.RED,
                                explanation=f"Outbound ACL {acl_out.acl_name} on {current_router}:{out_if} denied traffic: {acl_out.verdict.reason}",
                            )
                        )
                        node_overlays.append(
                            TopologyNodeOverlay(node_name=current_router, color=OverlayColor.RED, badge="ACL DENY", status="DROPPED_HERE")
                        )
                        return (
                            PacketFinalVerdict.DROPPED_ACL,
                            f"Packet denied by outbound ACL '{acl_out.acl_name}' on {current_router}:{out_if}.",
                            cur_src_ip,
                            cur_dst_ip,
                            hops,
                            visuals,
                            TopologyOverlayBundle(nodes=node_overlays, links=link_overlays),
                        )

            # 3D. NAT Translation (Inside -> Outside boundary)
            nat_summary = "No NAT translation"
            if ingress_if and out_if:
                nat_res = await self.nat_engine.translate_packet(
                    session_id,
                    NATTranslationRequest(
                        node_name=current_router,
                        ingress_interface=ingress_if,
                        egress_interface=out_if,
                        protocol=l4_proto,
                        src_ip=cur_src_ip,
                        src_port=src_port or 5000,
                        dst_ip=cur_dst_ip,
                        dst_port=dst_port or 80,
                    ),
                )
                if nat_res.translated:
                    visuals.nat = nat_res.model_dump(mode="json")
                    nat_summary = f"{nat_res.nat_type}: {nat_res.before_nat} -> {nat_res.after_nat}"
                    cur_src_ip = nat_res.after_nat.split(":")[0]
                    if ":" in nat_res.after_nat:
                        src_port = int(nat_res.after_nat.split(":")[1])
                    hop_color = OverlayColor.BLUE
                elif nat_res.verdict.action == "NAT_POOL_EXHAUSTED":
                    hops.append(
                        PacketTraceHop(
                            hop_number=len(hops) + 1,
                            device=current_router,
                            device_role=rdev.device_role,
                            ingress_interface=ingress_if,
                            egress_interface=out_if,
                            mac_address=_node_mac(current_router, out_if),
                            source_ip=cur_src_ip,
                            destination_ip=cur_dst_ip,
                            src_port=src_port,
                            dst_port=dst_port,
                            ttl=ttl,
                            routing_decision=route_desc,
                            nat_decision=nat_res.verdict.reason,
                            acl_decision=acl_out_summary,
                            stp_decision="N/A",
                            hsrp_decision="N/A",
                            final_forwarding_action="DROPPED",
                            overlay_color=OverlayColor.RED,
                            explanation=nat_res.verdict.reason,
                        )
                    )
                    return (
                        PacketFinalVerdict.DROPPED_NAT,
                        nat_res.verdict.reason,
                        cur_src_ip,
                        cur_dst_ip,
                        hops,
                        visuals,
                        TopologyOverlayBundle(nodes=node_overlays, links=link_overlays),
                    )

            hsrp_note = (
                f"HSRP VIP {request.gateway_ip} active on {current_router}"
                if (used_hsrp and current_router == first_l3_node)
                else "N/A"
            )
            hops.append(
                PacketTraceHop(
                    hop_number=len(hops) + 1,
                    device=current_router,
                    device_role=rdev.device_role,
                    ingress_interface=ingress_if,
                    egress_interface=out_if,
                    vlan=request.source_vlan if current_router == first_l3_node else None,
                    mac_address=_node_mac(current_router, out_if or "eth0"),
                    source_ip=cur_src_ip,
                    destination_ip=cur_dst_ip,
                    src_port=src_port,
                    dst_port=dst_port,
                    ttl=ttl,
                    routing_decision=route_desc,
                    nat_decision=nat_summary,
                    acl_decision=f"{acl_in_summary} | {acl_out_summary}",
                    stp_decision="N/A",
                    hsrp_decision=hsrp_note,
                    final_forwarding_action="FORWARDED",
                    overlay_color=hop_color,
                    explanation=f"{current_router} forwards packet via {route_desc}. ({nat_summary})",
                    expert_details={"rib_selected": route_desc, "nat": nat_summary, "ttl_after_decrement": ttl},
                )
            )
            node_overlays.append(
                TopologyNodeOverlay(
                    node_name=current_router,
                    color=hop_color,
                    badge="NAT" if hop_color == OverlayColor.BLUE else ("HSRP ACTIVE" if hop_color == OverlayColor.PURPLE else "ROUTED"),
                    status="NAT_BOUNDARY" if hop_color == OverlayColor.BLUE else ("HSRP_ACTIVE" if hop_color == OverlayColor.PURPLE else "TRANSIT"),
                )
            )

            # Advance to Next-Hop Router or Target Destination Host
            if next_hop_ip:
                nh_owner = self._resolve_node_for_ip(snapshot.devices, next_hop_ip)
                if nh_owner:
                    next_router, next_in_if, _ = nh_owner
                    lk = self._find_link_between(topology, current_router, next_router)
                    link_overlays.append(
                        TopologyLinkOverlay(
                            link_id=lk[0] if lk else None,
                            src_node=current_router,
                            src_if=out_if,
                            dst_node=next_router,
                            dst_if=next_in_if,
                            color=hop_color,
                            label=f"OSPF Next-Hop {next_hop_ip}",
                        )
                    )
                    current_router = next_router
                    ingress_if = next_in_if
                    continue

            # Directly connected egress interface -> check if destination host node is attached or external WAN
            target_owner = self._resolve_node_for_ip(snapshot.devices, cur_dst_ip)
            if target_owner:
                dst_node_name, dst_if_name, _ = target_owner
                lk = self._find_link_between(topology, current_router, dst_node_name)
                link_overlays.append(
                    TopologyLinkOverlay(
                        link_id=lk[0] if lk else None,
                        src_node=current_router,
                        src_if=out_if,
                        dst_node=dst_node_name,
                        dst_if=dst_if_name,
                        color=OverlayColor.GREEN,
                        label="Final Delivery",
                    )
                )
                hops.append(
                    PacketTraceHop(
                        hop_number=len(hops) + 1,
                        device=dst_node_name,
                        device_role=devices_by_name[dst_node_name].device_role,
                        ingress_interface=dst_if_name,
                        mac_address=_node_mac(dst_node_name, dst_if_name),
                        source_ip=cur_src_ip,
                        destination_ip=cur_dst_ip,
                        src_port=src_port,
                        dst_port=dst_port,
                        ttl=ttl,
                        routing_decision="Endpoint Reception",
                        nat_decision="None",
                        acl_decision="None",
                        stp_decision="N/A",
                        hsrp_decision="N/A",
                        final_forwarding_action="DELIVERED",
                        overlay_color=OverlayColor.GREEN,
                        explanation=f"Destination {dst_node_name} ({cur_dst_ip}) received the {request.protocol.value} packet.",
                    )
                )
                node_overlays.append(
                    TopologyNodeOverlay(node_name=dst_node_name, color=OverlayColor.GREEN, badge="DELIVERED", status="DESTINATION")
                )
                return (
                    PacketFinalVerdict.DELIVERED,
                    f"Packet delivered to {dst_node_name} ({cur_dst_ip}).",
                    cur_src_ip,
                    cur_dst_ip,
                    hops,
                    visuals,
                    TopologyOverlayBundle(nodes=node_overlays, links=link_overlays),
                )

            # External WAN destination (e.g., 8.8.8.8 / Internet Web Server) exited WAN interface cleanly
            hops.append(
                PacketTraceHop(
                    hop_number=len(hops) + 1,
                    device=request.destination_target,
                    device_role="external_destination",
                    ingress_interface="WAN",
                    mac_address="0000.0000.ffff",
                    source_ip=cur_src_ip,
                    destination_ip=cur_dst_ip,
                    src_port=src_port,
                    dst_port=dst_port,
                    ttl=ttl,
                    routing_decision="Delivered via WAN / Internet",
                    nat_decision="Translated Inside Global source" if cur_src_ip != (request.source_ip or "") else "None",
                    acl_decision="None",
                    stp_decision="N/A",
                    hsrp_decision="N/A",
                    final_forwarding_action="DELIVERED",
                    overlay_color=OverlayColor.GREEN,
                    explanation=f"External destination {request.destination_target} ({cur_dst_ip}) reached from source {cur_src_ip}.",
                )
            )
            node_overlays.append(
                TopologyNodeOverlay(node_name=request.destination_target, color=OverlayColor.GREEN, badge="DELIVERED", status="DESTINATION")
            )
            return (
                PacketFinalVerdict.DELIVERED,
                f"Packet delivered to external target {request.destination_target} ({cur_dst_ip}) as {cur_src_ip}.",
                cur_src_ip,
                cur_dst_ip,
                hops,
                visuals,
                TopologyOverlayBundle(nodes=node_overlays, links=link_overlays),
            )

        return (
            PacketFinalVerdict.UNKNOWN,
            "Unable to resolve forwarding path from source node.",
            cur_src_ip,
            cur_dst_ip,
            hops,
            visuals,
            TopologyOverlayBundle(nodes=node_overlays, links=link_overlays),
        )
