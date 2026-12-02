from fastapi import WebSocket
from app.api.v1.terminal import bridge_terminal_websocket as _multi_node_bridge

async def bridge_terminal_websocket(websocket: WebSocket, container_id: str, session_id: str, node: str | None = None):
    await _multi_node_bridge(websocket=websocket, container_id=container_id, session_id=session_id, node=node)
