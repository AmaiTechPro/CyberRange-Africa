from __future__ import annotations

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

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
    AcademyTroubleshootingLab,
)
from app.academy.repositories.academy_repository import AcademyRepository
from app.academy.schemas.academy_schemas import (
    BosonExplanationCreate,
    BosonExplanationRead,
    CheatSheetCreate,
    CheatSheetRead,
    DomainCreate,
    DomainCurriculumBundle,
    DomainExamCreate,
    DomainExamDetailRead,
    DomainExamEvaluationResult,
    DomainExamSubmission,
    DomainRead,
    ExamQuestionCreate,
    ExamQuestionRead,
    FlashcardCreate,
    FlashcardRead,
    GuidedLabCreate,
    GuidedLabRead,
    InterviewQuestionCreate,
    InterviewQuestionRead,
    KnowledgeCheckCreate,
    KnowledgeCheckEvaluationResult,
    KnowledgeCheckRead,
    KnowledgeCheckSubmission,
    LearningObjectiveCreate,
    LearningObjectiveRead,
    LessonCreate,
    LessonDetailRead,
    LessonSectionCreate,
    LessonSectionRead,
    ProgressUpdateRequest,
    StudentDomainProgressRead,
    TroubleshootingLabCreate,
    TroubleshootingLabRead,
)
from app.academy.services.academy_service import AcademyService
from app.core.security import get_current_user
from app.db.session import get_db

academy_router = APIRouter(prefix="/academy", tags=["Academy Engine: Curriculum & Mastery"])


# ------------------------------------------------------------------
# Curriculum Structure Authoring Endpoints (Empty Shell Ready for Content)
# ------------------------------------------------------------------

@academy_router.post("/domains", response_model=DomainRead)
async def create_domain(
    body: DomainCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    repo = AcademyRepository(db)
    row = await repo.save(AcademyDomain(**body.model_dump()))
    await db.commit()
    return row


@academy_router.get("/domains/{domain_code}/bundle", response_model=DomainCurriculumBundle)
async def get_domain_curriculum_bundle(
    domain_code: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    from sqlalchemy import select
    from app.api.v1.billing import user_has_curriculum_access

    try:
        bundle = await AcademyService(db).get_domain_bundle(domain_code)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    res = await db.execute(select(AcademyDomain).where(AcademyDomain.code == bundle.domain.code))
    domain_row = res.scalar_one_or_none()
    track_slug = getattr(domain_row, "track_slug", None) or "networking"
    course_slug = getattr(domain_row, "course_slug", None)
    is_preview_domain = bool(
        getattr(domain_row, "is_free_preview_domain", False)
        or getattr(bundle.domain, "display_order", 99) == 1
    )
    preview_limit = max(0, int(getattr(domain_row, "free_preview_lessons", 2) or 0))

    if await user_has_curriculum_access(db, current_user, track_slug=track_slug, course_slug=course_slug):
        return bundle

    if not is_preview_domain or preview_limit <= 0:
        raise HTTPException(
            status_code=402,
            detail="Explorer free preview unlocks introductory lessons in the first domain. Upgrade your plan or redeem an access pass to unlock all modules and practical labs.",
        )

    ordered_lessons = sorted(bundle.lessons or [], key=lambda x: getattr(x, "display_order", 0))
    allowed_lessons = ordered_lessons[:preview_limit]
    allowed_lesson_ids = {getattr(x, "id", None) for x in allowed_lessons}
    allowed_objective_ids = {
        getattr(x, "objective_id", None)
        for x in allowed_lessons
        if getattr(x, "objective_id", None) is not None
    }

    def _in_preview(item) -> bool:
        lid = getattr(item, "lesson_id", None)
        if lid is not None:
            return lid in allowed_lesson_ids
        oid = getattr(item, "objective_id", None)
        if oid is not None and allowed_objective_ids:
            return oid in allowed_objective_ids
        return getattr(item, "display_order", 999) <= preview_limit

    bundle.lessons = allowed_lessons
    bundle.guided_labs = [x for x in (bundle.guided_labs or []) if _in_preview(x)]
    bundle.troubleshooting_labs = [x for x in (bundle.troubleshooting_labs or []) if _in_preview(x)]
    bundle.flashcards = [x for x in (bundle.flashcards or []) if _in_preview(x)]
    bundle.knowledge_checks = [x for x in (bundle.knowledge_checks or []) if _in_preview(x)]
    bundle.interview_questions = [x for x in (bundle.interview_questions or []) if _in_preview(x)]
    bundle.cheat_sheets = [x for x in (bundle.cheat_sheets or []) if _in_preview(x)]
    return bundle


@academy_router.post("/objectives", response_model=LearningObjectiveRead)
async def create_learning_objective(
    body: LearningObjectiveCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    data = body.model_dump()
    data["cognitive_level"] = body.cognitive_level.value
    row = await AcademyRepository(db).save(AcademyLearningObjective(**data))
    await db.commit()
    return row


@academy_router.post("/lessons", response_model=LessonDetailRead)
async def create_lesson(
    body: LessonCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    repo = AcademyRepository(db)
    row = await repo.save(AcademyLesson(**body.model_dump()))
    await db.commit()
    detail = await repo.get_lesson_detail(row.id)
    return detail


@academy_router.get("/lessons/{lesson_id}", response_model=LessonDetailRead)
async def get_lesson(
    lesson_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    detail = await AcademyRepository(db).get_lesson_detail(lesson_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Lesson not found.")
    return detail


@academy_router.post("/sections", response_model=LessonSectionRead)
async def create_lesson_section(
    body: LessonSectionCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    data = body.model_dump()
    data["section_type"] = body.section_type.value
    row = await AcademyRepository(db).save(AcademyLessonSection(**data))
    await db.commit()
    return row


@academy_router.post("/boson-explanations", response_model=BosonExplanationRead)
async def create_boson_explanation(
    body: BosonExplanationCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    row = await AcademyRepository(db).save(AcademyBosonExplanation(**body.model_dump()))
    await db.commit()
    return row


@academy_router.post("/knowledge-checks", response_model=KnowledgeCheckRead)
async def create_knowledge_check(
    body: KnowledgeCheckCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    data = body.model_dump()
    data["question_type"] = body.question_type.value
    row = await AcademyRepository(db).save(AcademyKnowledgeCheck(**data))
    await db.commit()
    return row


@academy_router.post("/flashcards", response_model=FlashcardRead)
async def create_flashcard(
    body: FlashcardCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    row = await AcademyRepository(db).save(AcademyFlashcard(**body.model_dump()))
    await db.commit()
    return row


@academy_router.post("/guided-labs", response_model=GuidedLabRead)
async def create_guided_lab(
    body: GuidedLabCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    row = await AcademyRepository(db).save(AcademyGuidedLab(**body.model_dump()))
    await db.commit()
    return row


@academy_router.post("/troubleshooting-labs", response_model=TroubleshootingLabRead)
async def create_troubleshooting_lab(
    body: TroubleshootingLabCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    row = await AcademyRepository(db).save(AcademyTroubleshootingLab(**body.model_dump()))
    await db.commit()
    return row


@academy_router.post("/interview-questions", response_model=InterviewQuestionRead)
async def create_interview_question(
    body: InterviewQuestionCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    row = await AcademyRepository(db).save(AcademyInterviewQuestion(**body.model_dump()))
    await db.commit()
    return row


@academy_router.post("/cheat-sheets", response_model=CheatSheetRead)
async def create_cheat_sheet(
    body: CheatSheetCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    row = await AcademyRepository(db).save(AcademyCheatSheet(**body.model_dump()))
    await db.commit()
    return row


@academy_router.post("/exams", response_model=DomainExamDetailRead)
async def create_domain_exam(
    body: DomainExamCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    repo = AcademyRepository(db)
    row = await repo.save(AcademyDomainExam(**body.model_dump()))
    await db.commit()
    return await repo.get_domain_exam(row.id)


@academy_router.post("/exam-questions", response_model=ExamQuestionRead)
async def create_exam_question(
    body: ExamQuestionCreate,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    data = body.model_dump()
    data["question_type"] = body.question_type.value
    row = await AcademyRepository(db).save(AcademyExamQuestion(**data))
    await db.commit()
    return row


# ------------------------------------------------------------------
# Assessment Evaluation & Progress Tracking Endpoints
# ------------------------------------------------------------------

@academy_router.post("/knowledge-checks/evaluate", response_model=KnowledgeCheckEvaluationResult)
async def evaluate_knowledge_check(
    body: KnowledgeCheckSubmission,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    try:
        return await AcademyService(db).evaluate_knowledge_check(body)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@academy_router.post("/exams/evaluate", response_model=DomainExamEvaluationResult)
async def evaluate_domain_exam(
    body: DomainExamSubmission,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    try:
        return await AcademyService(db).evaluate_domain_exam(body)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@academy_router.post("/progress", response_model=StudentDomainProgressRead)
async def update_student_progress(
    body: ProgressUpdateRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return await AcademyService(db).record_artifact_completion(body)


@academy_router.get("/progress/{student_id}/{domain_id}", response_model=StudentDomainProgressRead)
async def get_student_progress(
    student_id: str,
    domain_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return await AcademyService(db).get_student_domain_progress(student_id, domain_id)


# ------------------------------------------------------------------
# Direct CCNA V2 Course Lab -> Live NetLab Sandbox Launcher
# ------------------------------------------------------------------

@academy_router.post("/labs/{lab_kind}/{lab_id}/launch")
async def launch_ccna_v2_lab_sandbox(
    lab_kind: str,
    lab_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    from datetime import datetime
    from sqlalchemy import select
    from app.models.domain import AuditLog, LabCategory, LabSession, LabTemplate, SessionStatus
    from app.services.lab_orchestrator import orchestrator
    from app.api.v1.labs import _reconcile_user_sessions
    from app.api.v1.billing import get_user_compute_usage

    # Enforce unified monthly container compute quota across Lab Sandbox & Course Labs
    usage = await get_user_compute_usage(db, current_user)
    if not usage["is_unlimited"] and usage["remaining_minutes"] <= 0:
        raise HTTPException(
            status_code=402,
            detail=f"Monthly lab limit reached for your {usage['tier_name']} plan. Upgrade your plan to continue launching live topologies.",
        )

    kind = lab_kind.strip().lower()
    if kind == "guided":
        res = await db.execute(select(AcademyGuidedLab).where(AcademyGuidedLab.id == lab_id))
        lab = res.scalar_one_or_none()
    elif kind == "troubleshooting":
        res = await db.execute(select(AcademyTroubleshootingLab).where(AcademyTroubleshootingLab.id == lab_id))
        lab = res.scalar_one_or_none()
    else:
        raise HTTPException(status_code=400, detail="lab_kind must be 'guided' or 'troubleshooting'")

    if not lab:
        raise HTTPException(status_code=404, detail="CCNA V2 lab record not found.")

    slug = f"ccna-v2-{kind}-{str(lab.id)[:8]}"
    tpl_res = await db.execute(select(LabTemplate).where(LabTemplate.slug == slug))
    template = tpl_res.scalar_one_or_none()

    if not template:
        raw_topo = getattr(lab, "topology_template_json", None) or {}
        raw_nodes = raw_topo.get("nodes") or [
            {"id": "R1", "name": "R1", "role": "router"},
            {"id": "SW1", "name": "SW1", "role": "switch"},
            {"id": "PC1", "name": "PC1", "role": "pc"},
        ]
        norm_nodes = []
        for idx, n in enumerate(raw_nodes):
            nid = str(n.get("id") or n.get("name") or f"DEV{idx+1}")
            norm_nodes.append({
                "id": nid,
                "hostname": str(n.get("hostname") or n.get("name") or nid),
                "role": str(n.get("role") or ("switch" if "SW" in nid.upper() else ("pc" if "PC" in nid.upper() else "router"))),
                "x": n.get("x", 140 + (idx % 3) * 190),
                "y": n.get("y", 110 + (idx // 3) * 140),
                "startup_config": n.get("startup_config") or [],
            })

        raw_links = raw_topo.get("links") or []
        norm_links = []
        for idx, lk in enumerate(raw_links):
            norm_links.append({
                "id": str(lk.get("id") or f"L{idx+1}"),
                "source_node": str(lk.get("source_node") or lk.get("src") or "R1"),
                "source_if": str(lk.get("source_if") or lk.get("src_if") or "Gi0/0"),
                "target_node": str(lk.get("target_node") or lk.get("dst") or "SW1"),
                "target_if": str(lk.get("target_if") or lk.get("dst_if") or "Gi0/1"),
                "link_type": str(lk.get("link_type") or "trunk"),
            })

        tasks = getattr(lab, "step_by_step_tasks_json", None) or []
        ticket = getattr(lab, "ticket_description", None) or ""
        md_lines = [f"### {lab.title}", ""]
        if ticket:
            md_lines.extend(["**NOC Incident Ticket:**", ticket, ""])
        if tasks:
            md_lines.append("**Lab Tasks:**")
            for idx, t in enumerate(tasks, start=1):
                if isinstance(t, dict):
                    inst = t.get("instruction") or t.get("description") or str(t)
                    cmd_hint = t.get("command") or t.get("cli")
                    md_lines.append(f"{idx}. {inst}" + (f" (`{cmd_hint}`)" if cmd_hint else ""))
                else:
                    md_lines.append(f"{idx}. {t}")

        pfve = getattr(lab, "pfve_assertions_json", None) or []
        xp = int(getattr(lab, "xp_reward", None) or 50)
        per_pts = max(10, xp // max(1, len(pfve)))
        rubric = []
        for idx, a in enumerate(pfve, start=1):
            if isinstance(a, dict):
                rubric.append({
                    "id": f"c{idx}",
                    "node": a.get("node") or (norm_nodes[0]["id"] if norm_nodes else "R1"),
                    "description": a.get("description") or a.get("command") or f"Assertion {idx}",
                    "cmd": f"cat /var/lib/netlab/{a.get('node') or (norm_nodes[0]['id'] if norm_nodes else 'R1')}/state.json 2>/dev/null || true",
                    "expected": str(a.get("expect_contains") or ""),
                    "points": per_pts,
                })
        if not rubric:
            rubric = [{
                "id": "c1",
                "node": norm_nodes[0]["id"] if norm_nodes else "R1",
                "description": "Verify active lab topology state",
                "cmd": "true",
                "expected": "",
                "points": xp,
            }]

        template = LabTemplate(
            slug=slug,
            title=lab.title,
            description=ticket or getattr(lab, "description", None) or getattr(lab, "scenario", None) or f"CCNA V2 {lab.title} Interactive NetLab Topology",
            category=LabCategory.NETWORKING,
            difficulty=str(getattr(lab, "difficulty", None) or "Intermediate"),
            docker_image="cyberrange/netlab-engine:latest",
            topology_spec={"nodes": norm_nodes, "links": norm_links},
            instructions_md="\n".join(md_lines),
            grading_rubric=rubric,
            ttl_minutes=max(45, int(getattr(lab, "estimated_minutes", None) or 60)),
            max_points=sum(r["points"] for r in rubric),
            is_published=True,
        )
        db.add(template)
        await db.flush()

    alive = await _reconcile_user_sessions(db, current_user.id)
    for existing in alive:
        if existing.template_id == template.id:
            return {"session_id": str(existing.id)}

    for old in alive:
        await orchestrator.terminate_session(old)
    await db.commit()

    session = LabSession(
        user_id=current_user.id,
        template_id=template.id,
        status=SessionStatus.PROVISIONING,
        expires_at=datetime.utcnow(),
    )
    db.add(session)
    await db.flush()

    try:
        session = await orchestrator.provision_session(session, template)
    except Exception as exc:
        session.status = SessionStatus.FAILED
        await db.commit()
        raise HTTPException(status_code=500, detail=f"Lab sandbox provisioning failed: {exc}") from exc

    db.add(AuditLog(
        user_id=current_user.id,
        action="LAB_SESSION_STARTED",
        resource=f"lab_session:{session.id} ({slug})",
    ))
    await db.commit()
    await db.refresh(session)
    return {"session_id": str(session.id)}
