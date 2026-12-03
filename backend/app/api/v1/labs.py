from datetime import datetime
from uuid import UUID
from typing import List, Optional
import aiodocker
from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.db.session import get_db
from app.models.domain import User, LabTemplate, LabSession, LabCategory, SessionStatus, AuditLog, Badge, UserBadge
from app.schemas.schemas import LabTemplateCreate, LabTemplateOut, LabSessionOut
from app.core.security import get_current_user, require_instructor
from app.core.config import settings
from app.services.lab_orchestrator import orchestrator
from app.services.grading_engine import grading_engine
from app.api.v1.certificates import issue_certificate_for_completion, serialize_certificate
from app.api.v1.billing import get_user_compute_usage

router = APIRouter(prefix="/labs", tags=["Labs & Orchestration"])


async def _reconcile_user_sessions(db: AsyncSession, user_id: UUID) -> List[LabSession]:
    """Verify RUNNING/PROVISIONING sessions actually have live Docker containers; auto-close dead ones."""
    res = await db.execute(
        select(LabSession)
        .where(
            LabSession.user_id == user_id,
            LabSession.status.in_([SessionStatus.RUNNING, SessionStatus.PROVISIONING]),
        )
        .order_by(LabSession.started_at.desc())
    )
    sessions = list(res.scalars().all())
    if not sessions:
        return []

    docker = aiodocker.Docker(url=settings.DOCKER_HOST)
    alive_sessions: List[LabSession] = []
    dirty = False
    try:
        for s in sessions:
            is_alive = False
            if s.container_id:
                try:
                    c = await docker.containers.get(s.container_id)
                    info = await c.show()
                    is_alive = bool(info.get("State", {}).get("Running"))
                except Exception:
                    is_alive = False
            if is_alive:
                alive_sessions.append(s)
            else:
                s.status = SessionStatus.TERMINATED
                s.terminated_at = datetime.utcnow()
                dirty = True
    finally:
        await docker.close()

    if dirty:
        await db.commit()
    return alive_sessions


@router.get("/templates", response_model=List[LabTemplateOut])
async def list_labs(
    category: Optional[LabCategory] = None,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(get_current_user)
):
    stmt = select(LabTemplate).where(LabTemplate.is_published == True)
    if category:
        stmt = stmt.where(LabTemplate.category == category)
    result = await db.execute(stmt)
    return result.scalars().all()


@router.post("/templates", response_model=LabTemplateOut)
async def create_custom_lab(
    payload: LabTemplateCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    instructor: User = Depends(require_instructor)
):
    lab = LabTemplate(**payload.model_dump(), created_by=instructor.id)
    db.add(lab)
    db.add(AuditLog(
        user_id=instructor.id,
        action="LAB_TEMPLATE_CREATED",
        resource=f"lab:{payload.slug}",
        ip_address=request.client.host if request.client else None
    ))
    await db.commit()
    await db.refresh(lab)
    return lab


@router.get("/sessions/active")
async def get_active_sessions(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user)
):
    alive = await _reconcile_user_sessions(db, user.id)
    if not alive:
        return []
    tpl_ids = [s.template_id for s in alive]
    tpl_res = await db.execute(select(LabTemplate).where(LabTemplate.id.in_(tpl_ids)))
    tpl_map = {t.id: t for t in tpl_res.scalars().all()}
    return [
        {
            "id": str(s.id),
            "template_id": str(s.template_id),
            "template_title": tpl_map[s.template_id].title if s.template_id in tpl_map else "Active Lab",
            "template_slug": tpl_map[s.template_id].slug if s.template_id in tpl_map else "",
            "status": s.status.value,
            "score": s.score,
            "started_at": s.started_at.isoformat() if s.started_at else None,
            "expires_at": s.expires_at.isoformat() if s.expires_at else None,
        }
        for s in alive
    ]


@router.post("/sessions/start/{template_id}", response_model=LabSessionOut)
async def start_lab_session(
    template_id: UUID,
    request: Request,
    force_replace: bool = Query(default=False),
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user)
):
    # 0. Enforce monthly container compute quota for non-staff learners
    usage = await get_user_compute_usage(db, user)
    if not usage["is_unlimited"] and usage["remaining_minutes"] <= 0:
        raise HTTPException(
            status_code=402,
            detail=f"Monthly lab compute quota exhausted ({usage['used_minutes']}/{usage['quota_minutes']} mins used on {usage['tier_name']}). Upgrade to a Track Pass or CyberRange Pro at /pricing to launch more topologies.",
        )

    alive_sessions = await _reconcile_user_sessions(db, user.id)

    # 1. If the student already has a live session for THIS exact lab, resume it immediately
    for existing in alive_sessions:
        if existing.template_id == template_id:
            return existing

    # 2. If at concurrency limit, either auto-terminate old session (when force_replace=true) or return 409
    if len(alive_sessions) >= settings.MAX_CONCURRENT_LABS_PER_USER:
        if force_replace:
            for old_session in alive_sessions:
                await orchestrator.terminate_session(old_session)
            await db.commit()
        else:
            raise HTTPException(
                status_code=409,
                detail="You already have an active lab running. Resume it or terminate it to launch a new topology."
            )

    tpl_q = await db.execute(select(LabTemplate).where(LabTemplate.id == template_id))
    template = tpl_q.scalar_one_or_none()
    if not template:
        raise HTTPException(status_code=404, detail="Lab template not found")

    session = LabSession(
        user_id=user.id,
        template_id=template.id,
        status=SessionStatus.PROVISIONING,
        expires_at=datetime.utcnow()
    )
    db.add(session)
    await db.flush()

    try:
        session = await orchestrator.provision_session(session, template)
    except Exception as e:
        session.status = SessionStatus.FAILED
        await db.commit()
        raise HTTPException(status_code=500, detail=f"Container provisioning failed: {str(e)}")

    db.add(AuditLog(
        user_id=user.id,
        action="LAB_SESSION_STARTED",
        resource=f"session:{session.id}",
        ip_address=request.client.host if request.client else None,
        metadata_json={"template": template.slug}
    ))
    await db.commit()
    await db.refresh(session)
    return session


@router.get("/sessions/{session_id}", response_model=LabSessionOut)
async def get_session(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user)
):
    res = await db.execute(select(LabSession).where(LabSession.id == session_id, LabSession.user_id == user.id))
    session = res.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return session


@router.post("/sessions/{session_id}/grade", response_model=LabSessionOut)
async def grade_lab_session(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user)
):
    res = await db.execute(select(LabSession).where(LabSession.id == session_id, LabSession.user_id == user.id))
    session = res.scalar_one_or_none()
    if not session or session.status != SessionStatus.RUNNING:
        raise HTTPException(status_code=400, detail="Active running session required for grading")

    tpl_res = await db.execute(select(LabTemplate).where(LabTemplate.id == session.template_id))
    template = tpl_res.scalar_one()

    report = await grading_engine.evaluate_session(session, template)
    previous_score = session.score
    session.score = report["total_score"]
    session.grading_details = report

    if report["passed_all"]:
        session.status = SessionStatus.COMPLETED
        xp_delta = max(0, session.score - previous_score)
        user.xp_points += xp_delta

        badge_res = await db.execute(select(Badge).where(Badge.category == template.category))
        badge = badge_res.scalar_one_or_none()
        if badge:
            existing_ub = await db.execute(
                select(UserBadge).where(UserBadge.user_id == user.id, UserBadge.badge_id == badge.id)
            )
            if not existing_ub.scalar_one_or_none():
                db.add(UserBadge(user_id=user.id, badge_id=badge.id))

        cert = await issue_certificate_for_completion(
            db=db,
            user=user,
            credential_title=template.title,
            category=template.category.value if hasattr(template.category, "value") else str(template.category),
            score=session.score,
            max_points=template.max_points,
            credential_type="lab",
            lab_template_id=template.id,
        )
        details = dict(session.grading_details or {})
        details["certificate"] = serialize_certificate(cert)
        session.grading_details = details

    await db.commit()
    await db.refresh(session)
    return session


@router.post("/sessions/{session_id}/stop", response_model=LabSessionOut)
async def stop_lab_session(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user)
):
    res = await db.execute(select(LabSession).where(LabSession.id == session_id, LabSession.user_id == user.id))
    session = res.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    await orchestrator.terminate_session(session)
    await db.commit()
    await db.refresh(session)
    return session
