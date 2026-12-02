from __future__ import annotations

from typing import List

from app.ene.contracts.phase_d_interfaces import ExplanationEngineInterface
from app.ene.schemas.phase_d_schemas import (
    CCNALearningSummary,
    PacketFinalVerdict,
    PacketTraceHop,
    PacketTraceRequest,
    ProtocolVisualizationsBundle,
    TraceDetailMode,
)


class ExplanationEngine(ExplanationEngineInterface):
    """
    Generates Boson ExSim / Cisco NetAcad / Packet Tracer Simulation style explanations
    tailored to BASIC, CCNA, or EXPERT detail modes.
    """

    def build_learning_summary(
        self,
        request: PacketTraceRequest,
        verdict: PacketFinalVerdict,
        hops: List[PacketTraceHop],
        visuals: ProtocolVisualizationsBundle,
    ) -> CCNALearningSummary:
        path_chain = " -> ".join(h.device for h in hops) if hops else request.source_node
        step_notes: List[str] = []

        for h in hops:
            if request.trace_mode == TraceDetailMode.BASIC:
                step_notes.append(f"Hop {h.hop_number} ({h.device}): {h.final_forwarding_action} — {h.explanation}")
            elif request.trace_mode == TraceDetailMode.CCNA:
                step_notes.append(
                    f"Hop {h.hop_number} [{h.device} | In:{h.ingress_interface or 'Local'} Out:{h.egress_interface or 'Deliver'} | TTL:{h.ttl}]: "
                    f"{h.explanation} (Route: {h.routing_decision} | ACL: {h.acl_decision} | NAT: {h.nat_decision})"
                )
            else:
                step_notes.append(
                    f"Hop {h.hop_number} [{h.device} | MAC:{h.mac_address} | {h.source_ip}->{h.destination_ip} | TTL:{h.ttl}]: "
                    f"{h.explanation} | STP={h.stp_decision} | HSRP={h.hsrp_decision} | ACL={h.acl_decision} | "
                    f"RIB={h.routing_decision} | NAT={h.nat_decision} | FIB={h.expert_details}"
                )

        if verdict == PacketFinalVerdict.DELIVERED:
            what = (
                f"{request.protocol.value} traffic from {request.source_node} ({hops[0].source_ip if hops else request.source_ip}) "
                f"successfully reached {request.destination_target} ({hops[-1].destination_ip if hops else request.destination_ip}) "
                f"across path: {path_chain}."
            )
            why_parts = [h.explanation for h in hops if h.explanation]
            why = " ".join(why_parts[-3:]) if why_parts else "Every Layer 2 and Layer 3 forwarding check succeeded."
            objective = "3.1 Interpret the components of routing table & 3.4/4.1 Enterprise forwarding pipeline"
            commands = [
                "show ip route",
                "show ip ospf neighbor",
                "show standby brief",
                "show ip nat translations",
                "show access-lists",
            ]
            mistakes = [
                "Assuming return traffic works without verifying NAT inside/outside interface roles or reverse routes.",
                "Forgetting that standard ACLs filter only by source IP and must be placed close to the destination.",
            ]
            tips = [
                "Verify end-to-end reachability hop-by-hop: ARP/Gateway -> STP Trunk -> ACL -> Routing Table -> NAT.",
            ]
        elif verdict == PacketFinalVerdict.DROPPED_ACL:
            drop_hop = next((h for h in hops if h.final_forwarding_action == "DROPPED"), hops[-1] if hops else None)
            what = f"{request.protocol.value} packet was dropped by an Access Control List on {drop_hop.device if drop_hop else 'router'}."
            why = drop_hop.explanation if drop_hop else "Traffic matched an explicit deny ACE or hit the implicit 'deny ip any any'."
            objective = "5.6 Configure and verify access control lists"
            commands = [
                "show access-lists",
                "show ip interface <interface>",
                "show running-config | section access-list",
            ]
            mistakes = [
                "Forgetting the invisible implicit 'deny ip any any' at the end of every Cisco ACL.",
                "Using a subnet mask (255.255.255.0) instead of an inverse wildcard mask (0.0.0.255).",
                "Applying the ACL in the wrong direction ('in' vs 'out') on the interface.",
            ]
            tips = [
                "Inspect hit counters via 'show access-lists' to see which exact ACE sequence number matched the packet.",
            ]
        elif verdict == PacketFinalVerdict.DROPPED_STP:
            drop_hop = next((h for h in hops if h.final_forwarding_action == "DROPPED"), hops[-1] if hops else None)
            what = f"Layer 2 frame was blocked by Spanning Tree Protocol on {drop_hop.device if drop_hop else 'switch'}."
            why = drop_hop.explanation if drop_hop else "Port is in STP Blocking or Err-Disabled state to prevent a Layer 2 loop."
            objective = "2.5 Describe the need for and basic operations of Rapid PVST+ Spanning Tree Protocol"
            commands = [
                "show spanning-tree",
                "show spanning-tree vlan <id>",
                "show interfaces status err-disabled",
            ]
            mistakes = [
                "Enabling 'spanning-tree portfast' on an inter-switch trunk with BPDU Guard active, causing immediate err-disable.",
            ]
            tips = [
                "Check 'show spanning-tree root' to confirm the intended core switch holds the lowest Bridge ID.",
            ]
        elif verdict == PacketFinalVerdict.DROPPED_NO_ROUTE:
            drop_hop = next((h for h in hops if h.final_forwarding_action == "DROPPED"), hops[-1] if hops else None)
            what = f"Router {drop_hop.device if drop_hop else 'L3 device'} dropped the packet because no matching route exists in the RIB."
            why = drop_hop.explanation if drop_hop else "Neither a connected, static, OSPF, nor default (0.0.0.0/0) route matched the destination IP."
            objective = "3.1 Interpret the components of routing table & 3.4 Configure and verify single area OSPFv2"
            commands = [
                "show ip route",
                "show ip ospf neighbor",
                "show ip ospf database",
                "show ip protocols",
            ]
            mistakes = [
                "Mismatched OSPF Area IDs, Hello/Dead timers, or passive-interface configured on a transit link.",
                "Forgetting 'default-information originate' on the edge router.",
            ]
            tips = [
                "Verify OSPF neighbors are in FULL state before troubleshooting missing OSPF routes.",
            ]
        elif verdict == PacketFinalVerdict.DROPPED_HSRP:
            what = "Packet could not reach a valid First-Hop Redundancy gateway."
            why = "No HSRP Active router is available or the Virtual IP is misconfigured."
            objective = "3.5 Describe the purpose, functions, and concepts of first hop redundancy protocols"
            commands = ["show standby", "show standby brief", "show track"]
            mistakes = ["Configuring different Virtual IPs or group numbers across HSRP peers, or omitting 'preempt'."]
            tips = ["Verify both Active and Standby states appear in 'show standby brief'."]
        elif verdict == PacketFinalVerdict.FAILED_DHCP:
            what = "Client failed to obtain an IPv4 lease via the DHCP DORA process."
            why = "DHCP pool is exhausted, missing, or 'ip helper-address' relay is misconfigured."
            objective = "4.3 Configure and verify DHCP client and relay"
            commands = ["show ip dhcp pool", "show ip dhcp binding", "show ip dhcp server statistics"]
            mistakes = ["Forgetting 'ip helper-address' on the client-facing router/SVI when the DHCP server is on another subnet."]
            tips = ["Check pool utilization and excluded address ranges."]
        elif verdict == PacketFinalVerdict.TTL_EXPIRED:
            what = "Packet was discarded because IPv4 Time-To-Live (TTL) decremented to 0."
            why = "A routing loop or excessive hop count exhausted the packet's TTL."
            objective = "3.1 Interpret the components of routing table"
            commands = ["traceroute <destination>", "show ip route"]
            mistakes = ["Conflicting static default routes pointing back and forth between two routers."]
            tips = ["Inspect the hop sequence for repeating router pairs."]
        else:
            what = f"Packet trace completed with verdict {verdict.value}."
            why = hops[-1].explanation if hops else "Trace terminated."
            objective = "1.0 Network Fundamentals & 3.0 IP Connectivity"
            commands = ["show running-config", "show ip interface brief"]
            mistakes = ["Interface shutdown or missing IP address assignment."]
            tips = ["Verify Layer 1/2 interface status ('up/up') across all links."]

        return CCNALearningSummary(
            what_happened=what,
            why_it_happened=why,
            related_ccna_objective=objective,
            related_cisco_commands=commands,
            common_exam_mistakes=mistakes,
            troubleshooting_tips=tips,
            step_by_step_notes=step_notes,
        )
