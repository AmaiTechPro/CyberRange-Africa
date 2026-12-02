from __future__ import annotations

from typing import List, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.academy.models.academy_models import (
    AcademyBosonExplanation,
    AcademyCheatSheet,
    AcademyDomain,
    AcademyDomainExam,
    AcademyExamQuestion,
    AcademyFlashcard,
    AcademyGuidedLab,
    AcademyInterviewQuestion,
    AcademyKnowledgeCheck,
    AcademyLearningObjective,
    AcademyLesson,
    AcademyLessonSection,
    AcademyStudentDomainProgress,
    AcademyTroubleshootingLab,
)


class AcademyRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def save(self, entity):
        self.db.add(entity)
        await self.db.flush()
        await self.db.refresh(entity)
        return entity

    async def get_domain_by_code(self, code: str) -> Optional[AcademyDomain]:
        stmt = (
            select(AcademyDomain)
            .where(AcademyDomain.code == code)
            .options(selectinload(AcademyDomain.objectives))
        )
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def get_domain_by_id(self, domain_id: UUID) -> Optional[AcademyDomain]:
        stmt = select(AcademyDomain).where(AcademyDomain.id == domain_id)
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def list_lessons_with_details(self, domain_id: UUID) -> List[AcademyLesson]:
        stmt = (
            select(AcademyLesson)
            .where(AcademyLesson.domain_id == domain_id)
            .options(
                selectinload(AcademyLesson.sections),
                selectinload(AcademyLesson.knowledge_checks),
            )
            .order_by(AcademyLesson.display_order)
        )
        res = await self.db.execute(stmt)
        return list(res.scalars().all())

    async def get_lesson_detail(self, lesson_id: UUID) -> Optional[AcademyLesson]:
        stmt = (
            select(AcademyLesson)
            .where(AcademyLesson.id == lesson_id)
            .options(
                selectinload(AcademyLesson.sections),
                selectinload(AcademyLesson.knowledge_checks),
            )
        )
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def get_knowledge_check(self, check_id: UUID) -> Optional[AcademyKnowledgeCheck]:
        stmt = (
            select(AcademyKnowledgeCheck)
            .where(AcademyKnowledgeCheck.id == check_id)
            .options(selectinload(AcademyKnowledgeCheck.boson_explanation))
        )
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def list_flashcards(self, domain_id: UUID) -> List[AcademyFlashcard]:
        stmt = (
            select(AcademyFlashcard)
            .where(AcademyFlashcard.domain_id == domain_id)
            .order_by(AcademyFlashcard.display_order)
        )
        res = await self.db.execute(stmt)
        return list(res.scalars().all())

    async def list_guided_labs(self, domain_id: UUID) -> List[AcademyGuidedLab]:
        stmt = (
            select(AcademyGuidedLab)
            .where(AcademyGuidedLab.domain_id == domain_id)
            .order_by(AcademyGuidedLab.display_order)
        )
        res = await self.db.execute(stmt)
        return list(res.scalars().all())

    async def list_troubleshooting_labs(self, domain_id: UUID) -> List[AcademyTroubleshootingLab]:
        stmt = (
            select(AcademyTroubleshootingLab)
            .where(AcademyTroubleshootingLab.domain_id == domain_id)
            .order_by(AcademyTroubleshootingLab.display_order)
        )
        res = await self.db.execute(stmt)
        return list(res.scalars().all())

    async def list_interview_questions(self, domain_id: UUID) -> List[AcademyInterviewQuestion]:
        stmt = (
            select(AcademyInterviewQuestion)
            .where(AcademyInterviewQuestion.domain_id == domain_id)
            .order_by(AcademyInterviewQuestion.display_order)
        )
        res = await self.db.execute(stmt)
        return list(res.scalars().all())

    async def list_cheat_sheets(self, domain_id: UUID) -> List[AcademyCheatSheet]:
        stmt = (
            select(AcademyCheatSheet)
            .where(AcademyCheatSheet.domain_id == domain_id)
            .order_by(AcademyCheatSheet.display_order)
        )
        res = await self.db.execute(stmt)
        return list(res.scalars().all())

    async def list_domain_exams(self, domain_id: UUID) -> List[AcademyDomainExam]:
        stmt = (
            select(AcademyDomainExam)
            .where(AcademyDomainExam.domain_id == domain_id)
            .options(selectinload(AcademyDomainExam.questions))
        )
        res = await self.db.execute(stmt)
        return list(res.scalars().all())

    async def get_domain_exam(self, exam_id: UUID) -> Optional[AcademyDomainExam]:
        stmt = (
            select(AcademyDomainExam)
            .where(AcademyDomainExam.id == exam_id)
            .options(
                selectinload(AcademyDomainExam.questions).selectinload(
                    AcademyExamQuestion.boson_explanation
                )
            )
        )
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def get_or_create_progress(
        self, student_id: str, domain_id: UUID
    ) -> AcademyStudentDomainProgress:
        stmt = select(AcademyStudentDomainProgress).where(
            AcademyStudentDomainProgress.student_id == student_id,
            AcademyStudentDomainProgress.domain_id == domain_id,
        )
        res = await self.db.execute(stmt)
        row = res.scalar_one_or_none()
        if not row:
            row = AcademyStudentDomainProgress(student_id=student_id, domain_id=domain_id)
            self.db.add(row)
            await self.db.flush()
            await self.db.refresh(row)
        return row
