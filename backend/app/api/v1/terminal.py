import asyncio
import json
import re
from uuid import UUID
import aiodocker
from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect
from jose import JWTError, jwt
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.rate_limit import redis_client
from app.db.session import get_db
from app.models.domain import LabSession, SessionStatus, User

router = APIRouter(tags=["terminal"])


async def bridge_terminal_websocket(websocket: WebSocket, container_id: str, session_id: str, node: str | None = None):
    docker = aiodocker.Docker(url=settings.DOCKER_HOST)
    try:
        container = await docker.containers.get(container_id)
        safe_node = re.sub(r"[^A-Za-z0-9_-]", "", node or websocket.query_params.get("node", "R1")) or "R1"

        shell_cmd = [
            "/bin/bash",
            "-c",
            f"if [ -x /usr/local/bin/cisco_shell ]; then "
            f"  for i in $(seq 1 20); do [ -d /var/lib/netlab/{safe_node} ] && break; sleep 0.25; done; "
            f"  /usr/local/bin/cisco_shell --node {safe_node}; exec /bin/bash; "
            f"elif [ -x /usr/local/bin/ios_cli ]; then /usr/local/bin/ios_cli; exec /bin/bash; "
            f"elif command -v vtysh >/dev/null 2>&1; then vtysh; exec /bin/bash; "
            f"else exec /bin/bash; fi"
        ]
        exec_instance = await container.exec(
            cmd=shell_cmd,
            stdin=True,
            stdout=True,
            stderr=True,
            tty=True,
            environment=["TERM=xterm-256color"]
        )
        stream = exec_instance.start(detach=False)
        await stream._init()

        async def container_to_ws():
            try:
                while True:
                    msg = await stream.read_out()
                    if msg is None:
                        break
                    await websocket.send_bytes(msg.data)
                    await redis_client.expire(f"lab:heartbeat:{session_id}", settings.INACTIVITY_TIMEOUT_SECONDS)
            except Exception:
                pass

        async def ws_to_container():
            try:
                while True:
                    message = await websocket.receive()
                    if "bytes" in message and message["bytes"] is not None:
                        await stream.write_in(message["bytes"])
                    elif "text" in message and message["text"] is not None:
                        text_data = message["text"]
                        if text_data.startswith('{"type":"resize"'):
                            payload = json.loads(text_data)
                            await exec_instance.resize(h=payload["rows"], w=payload["cols"])
                        else:
                            await stream.write_in(text_data.encode("utf-8"))
                    await redis_client.expire(f"lab:heartbeat:{session_id}", settings.INACTIVITY_TIMEOUT_SECONDS)
            except WebSocketDisconnect:
                pass

        await asyncio.gather(container_to_ws(), ws_to_container())
    finally:
        await docker.close()


@router.websocket("/ws/terminal/{session_id}")
async def terminal_ws_endpoint(
    websocket: WebSocket,
    session_id: str,
    token: str = Query(...),
    node: str | None = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id_str = payload.get("sub")
        if not user_id_str:
            await websocket.close(code=1008)
            return
        user_uuid = UUID(user_id_str)
        session_uuid = UUID(session_id)
    except (JWTError, ValueError):
        await websocket.close(code=1008)
        return

    user = (await db.execute(select(User).where(User.id == user_uuid))).scalar_one_or_none()
    if not user or not user.is_active:
        await websocket.close(code=1008)
        return

    session = (await db.execute(select(LabSession).where(LabSession.id == session_uuid))).scalar_one_or_none()
    if not session or session.user_id != user.id or not session.container_id or session.status != SessionStatus.RUNNING:
        await websocket.close(code=1008)
        return

    await websocket.accept()
    try:
        await bridge_terminal_websocket(
            websocket=websocket,
            container_id=session.container_id,
            session_id=str(session.id),
            node=node,
        )
    except WebSocketDisconnect:
        pass
    except Exception as exc:
        try:
            await websocket.send_text(f"\r\n[Terminal Bridge Error] {exc}\r\n")
        except Exception:
            pass
