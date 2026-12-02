from __future__ import annotations

from typing import Optional
from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.models.phase_c_models import ENEHSRPState, ENENATState, ENEOSPFState


class OSPFRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_latest(self, session_id: UUID) -> Optional[ENEOSPFState]:
        stmt = (
            select(ENEOSPFState)
            .where(ENEOSPFState.session_id == session_id)
            .order_by(desc(ENEOSPFState.snapshot_revision))
            .limit(1)
        )
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def get_by_revision(self, session_id: UUID, revision: int) -> Optional[ENEOSPFState]:
        stmt = select(ENEOSPFState).where(
            ENEOSPFState.session_id == session_id,
            ENEOSPFState.snapshot_revision == revision,
        )
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def save(self, state: ENEOSPFState) -> ENEOSPFState:
        self.db.add(state)
        await self.db.flush()
        await self.db.refresh(state)
        return state


class HSRPRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_latest(self, session_id: UUID) -> Optional[ENEHSRPState]:
        stmt = (
            select(ENEHSRPState)
            .where(ENEHSRPState.session_id == session_id)
            .order_by(desc(ENEHSRPState.snapshot_revision))
            .limit(1)
        )
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def get_by_revision(self, session_id: UUID, revision: int) -> Optional[ENEHSRPState]:
        stmt = select(ENEHSRPState).where(
            ENEHSRPState.session_id == session_id,
            ENEHSRPState.snapshot_revision == revision,
        )
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def save(self, state: ENEHSRPState) -> ENEHSRPState:
        self.db.add(state)
        await self.db.flush()
        await self.db.refresh(state)
        return state


class NATRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_session(self, session_id: UUID) -> Optional[ENENATState]:
        stmt = select(ENENATState).where(ENENATState.session_id == session_id)
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def save(self, state: ENENATState) -> ENENATState:
        self.db.add(state)
        await self.db.flush()
        await self.db.refresh(state)
        return state
