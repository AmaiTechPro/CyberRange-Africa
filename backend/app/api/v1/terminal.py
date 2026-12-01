# backend/app/api/v1/terminal.py
from uuid import UUID
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query, Depends
from jose import jwt, JWTError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.config import settings
from app.db.session import get_db
from app.models.domain import LabSession, SessionStatus
from app.services.terminal_bridge import bridge_terminal_websocket

router = APIRouter(tags=["Terminal WebSocket"])

@router.websocket("/ws/terminal/{session_id}")
async def terminal_ws(
    websocket: WebSocket,
    session_id: UUID,
    token: str = Query(...),
    db: AsyncSession = Depends(get_db)
):
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        user_id = payload.get("sub")
        if not user_id:
            await websocket.close(code=4401)
            return
    except JWTError:
        await websocket.close(code=4401)
        return

    res = await db.execute(
        select(LabSession).where(
            LabSession.id == session_id,
            LabSession.user_id == user_id,
            LabSession.status == SessionStatus.RUNNING
        )
    )
    session = res.scalar_one_or_none()
    if not session or not session.container_id:
        await websocket.close(code=4404)
        return

    await websocket.accept()
    try:
        await bridge_terminal_websocket(websocket, session.container_id, str(session.id))
    except WebSocketDisconnect:
        pass