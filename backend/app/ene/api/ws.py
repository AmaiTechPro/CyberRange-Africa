from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.ene.contracts.ws_contracts import (
    ENEWSInboundMessage,
    ENEWSMessageType,
    ENEWSOutboundMessage,
)
from app.ene.repositories.ene_repositories import (
    ConfigRegistryRepository,
    NetworkStateRepository,
    TopologyRepository,
)
from app.ene.services.ene_orchestrator import ENEOrchestratorService

ws_router = APIRouter(prefix="/ene/ws", tags=["ENE WebSocket"])


@ws_router.websocket("/sessions/{session_id}")
async def ene_session_websocket(
    websocket: WebSocket,
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
) -> None:
    await websocket.accept()
    orch = ENEOrchestratorService(db)

    try:
        while True:
            raw_payload = await websocket.receive_json()
            msg = ENEWSInboundMessage.model_validate(raw_payload)

            if msg.type == ENEWSMessageType.REQUEST_STATE_SYNC:
                configs = await ConfigRegistryRepository(db).list_by_session(session_id)
                snap = await NetworkStateRepository(db).get_latest_snapshot(session_id)
                topo = await TopologyRepository(db).get_graph_by_session(session_id)
                out = ENEWSOutboundMessage(
                    type=ENEWSMessageType.STATE_SYNC_PAYLOAD,
                    session_id=session_id,
                    revision=snap.revision if snap else 0,
                    data={
                        "devices": [c.node_name for c in configs],
                        "snapshot_checksum": snap.state_checksum if snap else None,
                        "link_count": len(topo.links) if topo else 0,
                    },
                )
                await websocket.send_json(out.model_dump(mode="json"))

            elif msg.type == ENEWSMessageType.APPLY_CLI_COMMANDS and msg.node_name:
                reg, snap, _ = await orch.apply_cli_pipeline(
                    session_id=session_id,
                    node_name=msg.node_name,
                    commands=msg.commands,
                )
                out = ENEWSOutboundMessage(
                    type=ENEWSMessageType.CONFIG_UPDATED,
                    session_id=session_id,
                    node_name=msg.node_name,
                    revision=snap.revision,
                    data={
                        "is_dirty": reg.is_dirty,
                        "running_hash": reg.running_hash,
                        "snapshot_checksum": snap.state_checksum,
                    },
                )
                await websocket.send_json(out.model_dump(mode="json"))

            elif msg.type == ENEWSMessageType.TOGGLE_LINK and msg.link_id is not None and msg.admin_up is not None:
                topo = await orch.toggle_topology_link(
                    session_id=session_id,
                    link_id=msg.link_id,
                    admin_up=msg.admin_up,
                )
                out = ENEWSOutboundMessage(
                    type=ENEWSMessageType.TOPOLOGY_UPDATED,
                    session_id=session_id,
                    revision=topo.snapshot_revision,
                    data={"link_id": msg.link_id, "admin_up": msg.admin_up},
                )
                await websocket.send_json(out.model_dump(mode="json"))

    except WebSocketDisconnect:
        return
    except Exception as exc:
        err = ENEWSOutboundMessage(
            type=ENEWSMessageType.ERROR,
            session_id=session_id,
            error=str(exc),
        )
        await websocket.send_json(err.model_dump(mode="json"))
