from __future__ import annotations

import asyncio
import importlib
from typing import Any, Dict, List

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.academy.models.academy_models import (
    AcademyCheatSheet,
    AcademyDomain,
    AcademyDomainExam,
    AcademyFlashcard,
    AcademyGuidedLab,
    AcademyInterviewQuestion,
    AcademyKnowledgeCheck,
    AcademyLearningObjective,
    AcademyLesson,
    AcademyLessonSection,
    AcademyTroubleshootingLab,
)
from app.db.session import AsyncSessionLocal


def _prefix(sec: str, title: str) -> str:
    t = (title or "").strip()
    return t if t.upper().startswith(f"{sec}:") else f"{sec}: {t}"


async def seed_all_domain_1(db: AsyncSession) -> Dict[str, Any]:
    # Delete existing DOMAIN_1 cleanly (cascades only DOMAIN_1 rows; DOMAIN_2 is untouched)
    await db.execute(delete(AcademyDomain).where(AcademyDomain.code == "DOMAIN_1"))
    await db.commit()

    # 1. Run S1 first (it creates DOMAIN_1 itself when absent), then S2..S4
    for idx in range(1, 5):
        sec = f"D1-S{idx}"
        dom = (await db.execute(select(AcademyDomain).where(AcademyDomain.code == "DOMAIN_1"))).scalar_one_or_none()
        before_les = set((await db.execute(select(AcademyLesson.id).where(AcademyLesson.domain_id == dom.id))).scalars().all()) if dom else set()
        before_gl = set((await db.execute(select(AcademyGuidedLab.id).where(AcademyGuidedLab.domain_id == dom.id))).scalars().all()) if dom else set()
        before_tl = set((await db.execute(select(AcademyTroubleshootingLab.id).where(AcademyTroubleshootingLab.domain_id == dom.id))).scalars().all()) if dom else set()
        before_fc = set((await db.execute(select(AcademyFlashcard.id).where(AcademyFlashcard.domain_id == dom.id))).scalars().all()) if dom else set()

        mod = importlib.import_module(f"app.academy.seeds.seed_d1_s{idx}")
        fn = getattr(mod, f"seed_domain_1_section_{idx}")
        await fn(db)
        await db.flush()
        dom = (await db.execute(select(AcademyDomain).where(AcademyDomain.code == "DOMAIN_1"))).scalar_one()
        dom.title = "Domain 1: Network Fundamentals"

        new_lessons = (
            await db.execute(
                select(AcademyLesson)
                .where(AcademyLesson.domain_id == dom.id, ~AcademyLesson.id.in_(before_les))
                .order_by(AcademyLesson.display_order)
            )
        ).scalars().all()
        for row in new_lessons:
            row.title = _prefix(sec, row.title)

        anchor = new_lessons[0] if new_lessons else None

        new_gls = (
            await db.execute(select(AcademyGuidedLab).where(AcademyGuidedLab.domain_id == dom.id, ~AcademyGuidedLab.id.in_(before_gl)))
        ).scalars().all()
        for i, row in enumerate(new_gls):
            row.title = _prefix(sec, row.title)
            if row.lesson_id is None and new_lessons:
                row.lesson_id = new_lessons[i % len(new_lessons)].id

        new_tls = (
            await db.execute(select(AcademyTroubleshootingLab).where(AcademyTroubleshootingLab.domain_id == dom.id, ~AcademyTroubleshootingLab.id.in_(before_tl)))
        ).scalars().all()
        for i, row in enumerate(new_tls):
            row.title = _prefix(sec, row.title)
            if row.lesson_id is None and new_lessons:
                row.lesson_id = new_lessons[i % len(new_lessons)].id

        new_fcs = (
            await db.execute(select(AcademyFlashcard).where(AcademyFlashcard.domain_id == dom.id, ~AcademyFlashcard.id.in_(before_fc)))
        ).scalars().all()
        for i, row in enumerate(new_fcs):
            tags = list(row.tags_json or [])
            if sec not in tags:
                tags.insert(0, sec)
            row.tags_json = tags
            if row.lesson_id is None and new_lessons:
                row.lesson_id = new_lessons[i % len(new_lessons)].id

        await db.commit()

    # 2. Import S5 bundle generator (splits unified 'labs' list into guided vs troubleshooting)
    s5_mod = importlib.import_module("app.academy.seeds.seed_d1_s5")
    s5_bundle = dict(s5_mod.build_d1_s5_bundle())
    unified_labs = s5_bundle.get("labs", [])
    s5_bundle["guided_labs"] = [
        lb for lb in unified_labs if "troubleshoot" not in str(lb.get("kind", lb.get("type", lb.get("id", "")))).lower()
    ]
    s5_bundle["troubleshooting_labs"] = [
        lb for lb in unified_labs if "troubleshoot" in str(lb.get("kind", lb.get("type", lb.get("id", "")))).lower()
    ]
    await _ingest_structured_section(db, dom.id, "D1-S5", s5_bundle)

    # 3. Import S6..S12 module constants
    for idx in range(6, 13):
        sec = f"D1-S{idx}"
        pfx = f"D1_S{idx}"
        mod = importlib.import_module(f"app.academy.seeds.seed_d1_s{idx}")
        bundle = {
            "lessons": getattr(mod, f"{pfx}_LESSONS", []),
            "guided_labs": getattr(mod, f"{pfx}_GUIDED_LABS", []),
            "troubleshooting_labs": getattr(mod, f"{pfx}_TROUBLESHOOTING_LABS", []),
            "flashcards": getattr(mod, f"{pfx}_FLASHCARDS", []),
            "knowledge_checks": getattr(mod, f"{pfx}_KNOWLEDGE_CHECKS", []),
            "interview_questions": getattr(mod, f"{pfx}_INTERVIEW_PREP", []),
            "cheat_sheets": getattr(mod, f"{pfx}_CHEAT_SHEETS", []),
            "section_quiz": getattr(mod, f"{pfx}_SECTION_QUIZ", []),
        }
        await _ingest_structured_section(db, dom.id, sec, bundle)

    await db.commit()
    return {"status": "ok", "domain": "DOMAIN_1"}


async def _ingest_structured_section(db: AsyncSession, domain_id: Any, sec: str, bundle: Dict[str, Any]) -> None:
    lessons_raw: List[Dict[str, Any]] = bundle.get("lessons", [])
    created_lessons: List[AcademyLesson] = []

    for i, item in enumerate(lessons_raw, start=1):
        title = item.get("title") or item.get("name") or f"Lesson {i}"
        slug = item.get("slug") or f"{sec.lower()}-l{i:02d}"
        summary = item.get("summary") or item.get("objective") or f"{sec} core engineering lesson: {title}"
        lesson = AcademyLesson(
            domain_id=domain_id,
            slug=slug,
            title=_prefix(sec, title),
            summary=summary,
            estimated_minutes=int(item.get("estimated_minutes", 20)),
            display_order=i,
            is_published=True,
        )
        db.add(lesson)
        await db.flush()
        db.add(
            AcademyLessonSection(
                lesson_id=lesson.id,
                section_type="CONCEPT",
                title=_prefix(sec, title),
                content_markdown=item.get("content_markdown") or f"### {title}\n\n{summary}",
                diagrams_json=item.get("diagrams_json") or [],
                cli_examples_json=item.get("cli_examples_json") or [],
                display_order=1,
            )
        )
        created_lessons.append(lesson)

    anchor_lesson = created_lessons[0] if created_lessons else None

    for i, gl in enumerate(bundle.get("guided_labs", []), start=1):
        title = gl.get("title") or gl.get("name") or f"Guided Lab {i}"
        obj = gl.get("objective") or gl.get("description") or title
        les = created_lessons[(i - 1) % len(created_lessons)] if created_lessons else None
        db.add(
            AcademyGuidedLab(
                domain_id=domain_id,
                lesson_id=les.id if les else None,
                title=_prefix(sec, title),
                topology_template_json=gl.get("topology_template_json") or {"devices": ["R1", "SW1", "PC1"], "objective": obj},
                step_by_step_tasks_json=gl.get("step_by_step_tasks_json")
                or [{"step": 1, "instruction": obj, "verification": "show running-config"}],
                pfve_assertions_json=gl.get("pfve_assertions_json") or [{"check": "connectivity", "expected": "PASS"}],
                estimated_minutes=int(gl.get("estimated_minutes", 25)),
                xp_reward=int(gl.get("xp_reward", 100)),
                display_order=i,
            )
        )

    for i, tl in enumerate(bundle.get("troubleshooting_labs", []), start=1):
        title = tl.get("title") or tl.get("name") or f"Troubleshooting Lab {i}"
        ticket = tl.get("ticket_description") or tl.get("symptom") or tl.get("objective") or title
        les = created_lessons[(i - 1) % len(created_lessons)] if created_lessons else None
        db.add(
            AcademyTroubleshootingLab(
                domain_id=domain_id,
                lesson_id=les.id if les else None,
                title=_prefix(sec, title),
                ticket_description=ticket,
                topology_template_json=tl.get("topology_template_json") or {"devices": ["R1", "SW1", "PC1"]},
                fault_codes_json=tl.get("fault_codes_json") or [f"{sec}-FAULT-{i:02d}"],
                difficulty="ASSOCIATE",
                xp_reward=int(tl.get("xp_reward", 150)),
                display_order=i,
            )
        )

    for i, fc in enumerate(bundle.get("flashcards", []), start=1):
        front = fc.get("front_prompt") or fc.get("front") or fc.get("question") or f"{sec} Concept #{i}"
        back = fc.get("back_answer") or fc.get("back") or fc.get("answer") or "Verified CCNA 200-301 standard."
        les = created_lessons[(i - 1) % len(created_lessons)] if created_lessons else None
        db.add(
            AcademyFlashcard(
                domain_id=domain_id,
                lesson_id=les.id if les else None,
                front_prompt=front,
                back_answer=back,
                cli_syntax_hint=fc.get("cli_syntax_hint") or fc.get("cli_hint"),
                tags_json=[sec, "ccna-v2"],
                display_order=i,
            )
        )

    kcs = bundle.get("knowledge_checks") or bundle.get("section_quiz") or []
    for i, kc in enumerate(kcs[:40], start=1):
        les = created_lessons[(i - 1) % len(created_lessons)] if created_lessons else anchor_lesson
        if not les:
            continue
        opts = kc.get("options_json") or [
            {"key": "A", "text": kc.get("correct_answer", "Verified Cisco IOS behavior")},
            {"key": "B", "text": "Default unconfigured interface state"},
            {"key": "C", "text": "Legacy RIPv1 broadcast fallback"},
            {"key": "D", "text": "Administrative shutdown override"},
        ]
        db.add(
            AcademyKnowledgeCheck(
                lesson_id=les.id,
                question_type="SINGLE_CHOICE",
                prompt=kc.get("prompt") or f"{sec} Check #{i}",
                options_json=opts,
                correct_answers_json=kc.get("correct_answers_json") or ["A"],
                difficulty="ASSOCIATE",
                display_order=i,
            )
        )

    for i, iq in enumerate(bundle.get("interview_questions", [])[:15], start=1):
        db.add(
            AcademyInterviewQuestion(
                domain_id=domain_id,
                question=f"[{sec}] " + (iq.get("question") or f"Explain {sec} architecture #{i}"),
                ideal_answer=iq.get("ideal_answer") or iq.get("answer") or "Detailed CCNA engineering explanation.",
                key_talking_points_json=iq.get("key_talking_points_json") or [sec, "Verification CLI"],
                follow_up_probes_json=iq.get("follow_up_probes_json") or ["How would you verify this in IOS?"],
                seniority_level="NOC_L1_L2",
                display_order=i,
            )
        )

    for i, cs in enumerate(bundle.get("cheat_sheets", []), start=1):
        db.add(
            AcademyCheatSheet(
                domain_id=domain_id,
                title=_prefix(sec, cs.get("title") or f"Quick Reference {i}"),
                category="QUICK_REFERENCE",
                content_markdown=cs.get("content_markdown") or f"### {sec}: {cs.get('title', 'Reference')}",
                reference_tables_json=cs.get("reference_tables_json") or [],
                ios_commands_json=cs.get("ios_commands_json") or [],
            )
        )


if __name__ == "__main__":
    async def _main():
        async with AsyncSessionLocal() as db:
            res = await seed_all_domain_1(db)
            print(res)
    asyncio.run(_main())
