from __future__ import annotations

from typing import List, Optional
from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.models.phase_d_models import ENEPacketFlowState, ENEPacketTrace


class PacketFlowRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def save_trace(self, trace: ENEPacketTrace) -> ENEPacketTrace:
        self.db.add(trace)
        await self.db.flush()
        await self.db.refresh(trace)
        return trace

    async def get_trace_by_id(self, trace_id: UUID) -> Optional[ENEPacketTrace]:
        stmt = select(ENEPacketTrace).where(ENEPacketTrace.id == trace_id)
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def list_traces_by_session(self, session_id: UUID, limit: int = 25) -> List[ENEPacketTrace]:
        stmt = (
            select(ENEPacketTrace)
            .where(ENEPacketTrace.session_id == session_id)
            .order_by(desc(ENEPacketTrace.created_at))
            .limit(limit)
        )
        res = await self.db.execute(stmt)
        return list(res.scalars().all())

    async def get_state_by_session(self, session_id: UUID) -> Optional[ENEPacketFlowState]:
        stmt = select(ENEPacketFlowState).where(ENEPacketFlowState.session_id == session_id)
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def save_state(self, state: ENEPacketFlowState) -> ENEPacketFlowState:
        self.db.add(state)
        await self.db.flush()
        await self.db.refresh(state)
        return state
