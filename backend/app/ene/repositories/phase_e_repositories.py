from __future__ import annotations

from typing import List, Optional
from uuid import UUID

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.models.phase_e_models import (
    ENEStudentReadiness,
    ENETroubleshootingAttempt,
    ENETroubleshootingScenario,
)


class TroubleshootingRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def save_scenario(self, scenario: ENETroubleshootingScenario) -> ENETroubleshootingScenario:
        self.db.add(scenario)
        await self.db.flush()
        await self.db.refresh(scenario)
        return scenario

    async def get_scenario(self, scenario_id: UUID) -> Optional[ENETroubleshootingScenario]:
        stmt = select(ENETroubleshootingScenario).where(ENETroubleshootingScenario.id == scenario_id)
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def get_latest_scenario_for_session(self, session_id: UUID) -> Optional[ENETroubleshootingScenario]:
        stmt = (
            select(ENETroubleshootingScenario)
            .where(ENETroubleshootingScenario.session_id == session_id)
            .order_by(desc(ENETroubleshootingScenario.created_at))
            .limit(1)
        )
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def save_attempt(self, attempt: ENETroubleshootingAttempt) -> ENETroubleshootingAttempt:
        self.db.add(attempt)
        await self.db.flush()
        await self.db.refresh(attempt)
        return attempt

    async def list_attempts_by_student(self, student_id: str) -> List[ENETroubleshootingAttempt]:
        stmt = (
            select(ENETroubleshootingAttempt)
            .where(ENETroubleshootingAttempt.student_id == student_id)
            .order_by(desc(ENETroubleshootingAttempt.created_at))
        )
        res = await self.db.execute(stmt)
        return list(res.scalars().all())

    async def list_attempts_by_scenario(self, scenario_id: UUID) -> List[ENETroubleshootingAttempt]:
        stmt = select(ENETroubleshootingAttempt).where(ENETroubleshootingAttempt.scenario_id == scenario_id)
        res = await self.db.execute(stmt)
        return list(res.scalars().all())

    async def get_readiness(self, student_id: str) -> Optional[ENEStudentReadiness]:
        stmt = select(ENEStudentReadiness).where(ENEStudentReadiness.student_id == student_id)
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def save_readiness(self, readiness: ENEStudentReadiness) -> ENEStudentReadiness:
        self.db.add(readiness)
        await self.db.flush()
        await self.db.refresh(readiness)
        return readiness
