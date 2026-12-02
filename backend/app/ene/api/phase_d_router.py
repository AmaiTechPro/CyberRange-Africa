from __future__ import annotations

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.db.session import get_db
from app.ene.engines.packet_flow_engine import PacketFlowEngine
from app.ene.repositories.phase_d_repositories import PacketFlowRepository
from app.ene.schemas.phase_d_schemas import (
    PacketExplainRequest,
    PacketExplainResponse,
    PacketFlowStateResponse,
    PacketTraceRequest,
    PacketTraceResponse,
    PacketVerificationRequest,
    PacketVerificationResponse,
)

phase_d_router = APIRouter(prefix="/ene/packetflow", tags=["ENE Phase D: Packet Flow Visualization Engine"])


@phase_d_router.post("/trace", response_model=PacketTraceResponse)
async def run_packet_trace(
    body: PacketTraceRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    engine = PacketFlowEngine(db)
    try:
        return await engine.execute_trace(body)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@phase_d_router.get("/state/{session_id}", response_model=PacketFlowStateResponse)
async def get_packet_flow_state(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    state = await PacketFlowRepository(db).get_state_by_session(session_id)
    if not state:
        raise HTTPException(status_code=404, detail="No Packet Flow state found for session.")
    return state


@phase_d_router.post("/explain", response_model=PacketExplainResponse)
async def explain_packet_trace(
    body: PacketExplainRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    engine = PacketFlowEngine(db)
    try:
        return await engine.explain_trace(body)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@phase_d_router.post("/verify", response_model=PacketVerificationResponse)
async def verify_packet_flow_assertions(
    body: PacketVerificationRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    engine = PacketFlowEngine(db)
    try:
        return await engine.verify_packet_assertions(body)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@phase_d_router.get("/history/{session_id}", response_model=List[PacketTraceResponse])
async def get_packet_trace_history(
    session_id: UUID,
    limit: int = Query(default=25, ge=1, le=200),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return await PacketFlowEngine(db).get_trace_history(session_id, limit=limit)
