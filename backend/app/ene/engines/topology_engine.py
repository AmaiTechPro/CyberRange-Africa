from __future__ import annotations

import ipaddress
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.contracts.engine_interfaces import TopologyEngineInterface
from app.ene.models.ene_models import (
    ENENetworkSnapshot,
    ENETopologyGraph,
    ENETopologyLink,
)
from app.ene.repositories.ene_repositories import TopologyRepository
from app.ene.schemas.ene_schemas import TopologyLinkInput


class TopologyEngine(TopologyEngineInterface):
    """
    Engine 2: Topology Engine.
    Maintains the multi-layer network graph (L1 physical links, L2 VLAN broadcast domains,
    and L3 IP subnets) derived from Engine 1's Network State Snapshot.
    """

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = TopologyRepository(db)

    async def rebuild_topology(
        self,
        session_id: UUID,
        snapshot: ENENetworkSnapshot,
        explicit_links: Optional[List[TopologyLinkInput]] = None,
    ) -> ENETopologyGraph:
        existing_graph = await self.repo.get_graph_by_session(session_id)
        device_ifs: Dict[str, Dict[str, Any]] = {
            d.node_name: d.interfaces_json for d in snapshot.devices
        }

        link_specs: List[TopologyLinkInput] = []
        if explicit_links is not None:
            link_specs = explicit_links
        elif existing_graph:
            link_specs = [
                TopologyLinkInput(
                    link_id=lk.link_id,
                    src_node=lk.src_node,
                    src_if=lk.src_if,
                    dst_node=lk.dst_node,
                    dst_if=lk.dst_if,
                    admin_up=lk.admin_up,
                    l2_attributes=dict(lk.l2_attributes_json),
                    l3_attributes=dict(lk.l3_attributes_json),
                )
                for lk in existing_graph.links
            ]

        adjacency: Dict[str, List[Dict[str, Any]]] = {d.node_name: [] for d in snapshot.devices}
        broadcast_domains: Dict[str, List[str]] = {}
        l3_subnets: Dict[str, List[str]] = {}
        link_models: List[ENETopologyLink] = []

        # Compute L2 VLAN broadcast domains & L3 subnet memberships from device interfaces
        for node_name, ifs in device_ifs.items():
            for if_name, idata in ifs.items():
                if not idata.get("admin_up", True):
                    continue
                sw_mode = idata.get("switchport_mode", "routed")
                if sw_mode == "access":
                    vid = str(idata.get("access_vlan", 1))
                    broadcast_domains.setdefault(f"VLAN_{vid}", []).append(f"{node_name}:{if_name}")
                elif sw_mode == "trunk":
                    native_vid = str(idata.get("native_vlan", 1))
                    broadcast_domains.setdefault(f"VLAN_{native_vid}", []).append(f"{node_name}:{if_name}")
                elif idata.get("encapsulation_dot1q") is not None:
                    vid = str(idata["encapsulation_dot1q"])
                    broadcast_domains.setdefault(f"VLAN_{vid}", []).append(f"{node_name}:{if_name}")

                ipv4_spec = idata.get("ipv4")
                if ipv4_spec:
                    parts = ipv4_spec.split()
                    try:
                        net = (
                            ipaddress.IPv4Interface(f"{parts[0]}/{parts[1]}").network
                            if len(parts) == 2
                            else ipaddress.IPv4Interface(parts[0]).network
                        )
                        l3_subnets.setdefault(str(net), []).append(f"{node_name}:{if_name}")
                    except ValueError:
                        pass

        # Evaluate physical/logical link oper_up from both endpoint interface states
        for spec in link_specs:
            src_if_state = device_ifs.get(spec.src_node, {}).get(spec.src_if, {})
            dst_if_state = device_ifs.get(spec.dst_node, {}).get(spec.dst_if, {})

            src_up = src_if_state.get("admin_up", True) and src_if_state.get("oper_up", True)
            dst_up = dst_if_state.get("admin_up", True) and dst_if_state.get("oper_up", True)
            oper_up = bool(spec.admin_up and src_up and dst_up)

            l2_attrs = dict(spec.l2_attributes)
            if src_if_state.get("switchport_mode") == "trunk" and dst_if_state.get("switchport_mode") == "trunk":
                src_native = src_if_state.get("native_vlan", 1)
                dst_native = dst_if_state.get("native_vlan", 1)
                l2_attrs["native_vlan_mismatch"] = src_native != dst_native

            adjacency.setdefault(spec.src_node, []).append(
                {
                    "link_id": spec.link_id,
                    "local_if": spec.src_if,
                    "peer_node": spec.dst_node,
                    "peer_if": spec.dst_if,
                    "oper_up": oper_up,
                }
            )
            adjacency.setdefault(spec.dst_node, []).append(
                {
                    "link_id": spec.link_id,
                    "local_if": spec.dst_if,
                    "peer_node": spec.src_node,
                    "peer_if": spec.src_if,
                    "oper_up": oper_up,
                }
            )

            link_models.append(
                ENETopologyLink(
                    link_id=spec.link_id,
                    src_node=spec.src_node,
                    src_if=spec.src_if,
                    dst_node=spec.dst_node,
                    dst_if=spec.dst_if,
                    admin_up=spec.admin_up,
                    oper_up=oper_up,
                    l2_attributes_json=l2_attrs,
                    l3_attributes_json=dict(spec.l3_attributes),
                )
            )

        graph = existing_graph or ENETopologyGraph(session_id=session_id)
        graph.snapshot_revision = snapshot.revision
        graph.adjacency_json = adjacency
        graph.broadcast_domains_json = broadcast_domains
        graph.l3_subnets_json = l3_subnets

        return await self.repo.save_graph(graph, link_models)

    async def set_link_admin_state(
        self,
        session_id: UUID,
        link_id: str,
        admin_up: bool,
    ) -> ENETopologyGraph:
        graph = await self.repo.get_graph_by_session(session_id)
        if not graph:
            raise ValueError(f"Topology graph not initialized for session '{session_id}'.")

        found = False
        updated_specs: List[TopologyLinkInput] = []
        for lk in graph.links:
            is_target = lk.link_id == link_id
            if is_target:
                found = True
            updated_specs.append(
                TopologyLinkInput(
                    link_id=lk.link_id,
                    src_node=lk.src_node,
                    src_if=lk.src_if,
                    dst_node=lk.dst_node,
                    dst_if=lk.dst_if,
                    admin_up=admin_up if is_target else lk.admin_up,
                    l2_attributes=dict(lk.l2_attributes_json),
                    l3_attributes=dict(lk.l3_attributes_json),
                )
            )

        if not found:
            raise ValueError(f"Topology link '{link_id}' not found.")

        # Re-evaluate oper_up using latest snapshot state
        from app.ene.repositories.ene_repositories import NetworkStateRepository

        latest_snap = await NetworkStateRepository(self.db).get_latest_snapshot(session_id)
        if not latest_snap:
            raise ValueError(f"No network snapshot exists for session '{session_id}'.")

        return await self.rebuild_topology(session_id, latest_snap, explicit_links=updated_specs)
