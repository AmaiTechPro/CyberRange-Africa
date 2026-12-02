from __future__ import annotations

import hashlib
import ipaddress
import json
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.contracts.engine_interfaces import NetworkStateEngineInterface
from app.ene.models.ene_models import ENEDeviceState, ENENetworkSnapshot
from app.ene.repositories.ene_repositories import (
    ConfigRegistryRepository,
    NetworkStateRepository,
)
from app.ene.schemas.ene_schemas import DeviceRuntimeInput


def _derive_connected_routes(
    node_name: str, interfaces: Dict[str, Any], static_routes: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    rib: List[Dict[str, Any]] = []
    for if_name, idata in interfaces.items():
        if not idata.get("admin_up", True):
            continue
        ipv4_spec = idata.get("ipv4")
        if ipv4_spec:
            parts = ipv4_spec.split()
            try:
                net = (
                    ipaddress.IPv4Interface(f"{parts[0]}/{parts[1]}").network
                    if len(parts) == 2
                    else ipaddress.IPv4Interface(parts[0]).network
                )
                rib.append(
                    {
                        "node": node_name,
                        "prefix": str(net),
                        "protocol": "C",
                        "ad": 0,
                        "metric": 0,
                        "next_hop": "directly connected",
                        "out_if": if_name,
                    }
                )
            except ValueError:
                pass

    for sr in static_routes:
        try:
            net = ipaddress.IPv4Network(f"{sr['prefix']}/{sr['mask']}", strict=False)
            rib.append(
                {
                    "node": node_name,
                    "prefix": str(net),
                    "protocol": "S*" if str(net) == "0.0.0.0/0" else "S",
                    "ad": sr.get("ad", 1),
                    "metric": 0,
                    "next_hop": sr["next_hop"],
                    "out_if": "resolved-via-fib",
                }
            )
        except ValueError:
            pass
    return rib


class NetworkStateEngine(NetworkStateEngineInterface):
    """
    Engine 1: Network State Engine.
    Reads declarative running-config from Engine 0 and merges it with live
    NetLab/FRR runtime telemetry (FIB/RIB, ARP, MAC, neighbors) into immutable snapshots.
    """

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.config_repo = ConfigRegistryRepository(db)
        self.state_repo = NetworkStateRepository(db)

    async def reconcile_session(
        self,
        session_id: UUID,
        trigger_source: str,
        runtime_devices: Optional[List[DeviceRuntimeInput]] = None,
    ) -> ENENetworkSnapshot:
        registries = await self.config_repo.list_by_session(session_id)
        runtime_map: Dict[str, DeviceRuntimeInput] = {
            d.node_name: d for d in (runtime_devices or [])
        }

        all_nodes = sorted(set([r.node_name for r in registries] + list(runtime_map.keys())))
        reg_map = {r.node_name: r for r in registries}

        snapshot_rev = await self.state_repo.next_snapshot_revision(session_id)
        global_rib: List[Dict[str, Any]] = []
        device_models: List[ENEDeviceState] = []

        for node in all_nodes:
            reg = reg_map.get(node)
            rt = runtime_map.get(node)

            parsed_cfg = reg.parsed_running_json if reg else {}
            cfg_hash = reg.running_hash if reg else "uninitialized"
            role = reg.device_role if reg else (rt.device_role if rt else "router")

            # Merge declarative interface intent with operational runtime telemetry
            merged_interfaces: Dict[str, Any] = dict(parsed_cfg.get("interfaces", {}))
            if rt:
                for if_name, rt_if in rt.interfaces.items():
                    base_if = dict(merged_interfaces.get(if_name, {}))
                    base_if.update(rt_if)
                    merged_interfaces[if_name] = base_if

            for if_name, idata in merged_interfaces.items():
                admin_up = bool(idata.get("admin_up", True))
                idata.setdefault("oper_up", admin_up)

            derived_rib = _derive_connected_routes(
                node, merged_interfaces, parsed_cfg.get("static_routes", [])
            )
            effective_rib = rt.rib if (rt and rt.rib) else derived_rib
            effective_fib = (
                rt.fib
                if (rt and rt.fib)
                else [
                    {
                        "prefix": r["prefix"],
                        "next_hop": r["next_hop"],
                        "out_if": r["out_if"],
                    }
                    for r in effective_rib
                ]
            )

            global_rib.extend(effective_rib)
            device_models.append(
                ENEDeviceState(
                    node_name=node,
                    device_role=role,
                    config_running_hash=cfg_hash,
                    interfaces_json=merged_interfaces,
                    rib_json=effective_rib,
                    fib_json=effective_fib,
                    arp_table_json=dict(rt.arp_table) if rt else {},
                    mac_table_json=list(rt.mac_table) if rt else [],
                    protocol_runtime_json=dict(rt.protocol_runtime) if rt else {},
                )
            )

        checksum_payload = json.dumps(
            {
                "devices": [
                    {
                        "node": d.node_name,
                        "cfg": d.config_running_hash,
                        "rib": d.rib_json,
                    }
                    for d in device_models
                ]
            },
            sort_keys=True,
        )
        checksum = hashlib.sha256(checksum_payload.encode("utf-8")).hexdigest()

        snapshot = ENENetworkSnapshot(
            session_id=session_id,
            revision=snapshot_rev,
            trigger_source=trigger_source,
            convergence_status="CONVERGED",
            global_rib_json=global_rib,
            state_checksum=checksum,
        )
        return await self.state_repo.save_snapshot(snapshot, device_models)

    async def get_latest_snapshot(self, session_id: UUID) -> Optional[ENENetworkSnapshot]:
        return await self.state_repo.get_latest_snapshot(session_id)
