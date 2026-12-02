from __future__ import annotations

from typing import Optional
from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.models.phase_b_models import ENEACLState, ENEDHCPState, ENESTPState


class STPRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_latest(self, session_id: UUID) -> Optional[ENESTPState]:
        stmt = (
            select(ENESTPState)
            .where(ENESTPState.session_id == session_id)
            .order_by(desc(ENESTPState.snapshot_revision))
            .limit(1)
        )
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def get_by_revision(self, session_id: UUID, revision: int) -> Optional[ENESTPState]:
        stmt = select(ENESTPState).where(
            ENESTPState.session_id == session_id,
            ENESTPState.snapshot_revision == revision,
        )
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def save(self, state: ENESTPState) -> ENESTPState:
        self.db.add(state)
        await self.db.flush()
        await self.db.refresh(state)
        return state


class DHCPRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_session(self, session_id: UUID) -> Optional[ENEDHCPState]:
        stmt = select(ENEDHCPState).where(ENEDHCPState.session_id == session_id)
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def save(self, state: ENEDHCPState) -> ENEDHCPState:
        self.db.add(state)
        await self.db.flush()
        await self.db.refresh(state)
        return state


class ACLRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_session(self, session_id: UUID) -> Optional[ENEACLState]:
        stmt = select(ENEACLState).where(ENEACLState.session_id == session_id)
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def save(self, state: ENEACLState) -> ENEACLState:
        self.db.add(state)
        await self.db.flush()
        await self.db.refresh(state)
        return state
