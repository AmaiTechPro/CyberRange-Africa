from uuid import UUID
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.db.session import get_db
from app.models.domain import User, LabTemplate, LabSession, LabCategory, SessionStatus, AuditLog, Badge, UserBadge
from app.schemas.schemas import LabTemplateCreate, LabTemplateOut, LabSessionOut
from app.core.security import get_current_user, require_instructor
from app.core.config import settings
from app.services.lab_orchestrator import orchestrator
from app.services.grading_engine import grading_engine

router = APIRouter(prefix="/labs", tags=["Labs & Orchestration"])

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

@router.post("/sessions/start/{template_id}", response_model=LabSessionOut)
async def start_lab_session(
    template_id: UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user)
):
    # Enforce max concurrent containers per student
    active_count_q = await db.execute(
        select(func.count(LabSession.id)).where(
            LabSession.user_id == user.id,
            LabSession.status == SessionStatus.RUNNING
        )
    )
    if active_count_q.scalar() >= settings.MAX_CONCURRENT_LABS_PER_USER:
        raise HTTPException(status_code=429, detail="Maximum concurrent active lab sessions reached.")

    tpl_q = await db.execute(select(LabTemplate).where(LabTemplate.id == template_id))
    template = tpl_q.scalar_one_or_none()
    if not template:
        raise HTTPException(status_code=404, detail="Lab template not found")

    session = LabSession(
        user_id=user.id,
        template_id=template.id,
        status=SessionStatus.PROVISIONING,
        expires_at=func.now()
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

        # Award category mastery badge if available
        badge_res = await db.execute(select(Badge).where(Badge.category == template.category))
        badge = badge_res.scalar_one_or_none()
        if badge:
            existing_ub = await db.execute(
                select(UserBadge).where(UserBadge.user_id == user.id, UserBadge.badge_id == badge.id)
            )
            if not existing_ub.scalar_one_or_none():
                db.add(UserBadge(user_id=user.id, badge_id=badge.id))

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