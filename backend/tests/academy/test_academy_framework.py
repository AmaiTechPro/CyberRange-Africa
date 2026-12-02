from __future__ import annotations

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.academy.models import academy_models  # noqa: F401
from app.academy.repositories.academy_repository import AcademyRepository
from app.academy.schemas.academy_schemas import DomainCreate
from app.academy.services.academy_service import AcademyService


@pytest.mark.asyncio
async def test_academy_domain_framework_empty_bundle_structure(db_session: AsyncSession) -> None:
    repo = AcademyRepository(db_session)
    from app.academy.models.academy_models import AcademyDomain

    dom = await repo.save(
        AcademyDomain(
            **DomainCreate(
                code="DOMAIN_1",
                title="Domain 1: Network Fundamentals",
                exam_weight_pct=20.0,
                is_published=False,
            ).model_dump()
        )
    )
    await db_session.commit()

    bundle = await AcademyService(db_session).get_domain_bundle("DOMAIN_1")
    assert bundle.domain.id == dom.id
    assert bundle.domain.code == "DOMAIN_1"
    assert bundle.objectives == []
    assert bundle.lessons == []
    assert bundle.flashcards == []
    assert bundle.guided_labs == []
    assert bundle.troubleshooting_labs == []
    assert bundle.interview_questions == []
    assert bundle.cheat_sheets == []
    assert bundle.exams == []
