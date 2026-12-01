# backend/app/api/v1/analytics.py
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.db.session import get_db
from app.models.domain import User, LabSession, LabTemplate, UserBadge, Badge, SessionStatus
from app.core.security import get_current_user, require_instructor

router = APIRouter(prefix="/analytics", tags=["Analytics"])

@router.get("/student")
async def student_analytics(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    sessions_res = await db.execute(select(LabSession).where(LabSession.user_id == user.id))
    sessions = sessions_res.scalars().all()

    badges_res = await db.execute(
        select(Badge).join(UserBadge, UserBadge.badge_id == Badge.id).where(UserBadge.user_id == user.id)
    )
    badges = badges_res.scalars().all()

    return {
        "xp_points": user.xp_points,
        "completed_labs": sum(1 for s in sessions if s.status == SessionStatus.COMPLETED),
        "active_sessions": [
            {"id": str(s.id), "template_id": str(s.template_id), "expires_at": s.expires_at}
            for s in sessions if s.status == SessionStatus.RUNNING
        ],
        "badges": [{"code": b.code, "name": b.name, "description": b.description} for b in badges]
    }

@router.get("/instructor")
async def instructor_analytics(db: AsyncSession = Depends(get_db), _: User = Depends(require_instructor)):
    total_students = (await db.execute(select(func.count(User.id)))).scalar()
    total_completions = (await db.execute(
        select(func.count(LabSession.id)).where(LabSession.status == SessionStatus.COMPLETED)
    )).scalar()
    avg_score = (await db.execute(select(func.avg(LabSession.score)))).scalar() or 0

    recent_submissions = (await db.execute(
        select(LabSession, User.full_name, LabTemplate.title)
        .join(User, LabSession.user_id == User.id)
        .join(LabTemplate, LabSession.template_id == LabTemplate.id)
        .order_by(LabSession.started_at.desc())
        .limit(20)
    )).all()

    return {
        "total_students": total_students,
        "total_completions": total_completions,
        "average_score": round(float(avg_score), 1),
        "recent_submissions": [
            {
                "session_id": str(row[0].id),
                "student": row[1],
                "lab": row[2],
                "status": row[0].status.value,
                "score": row[0].score
            }
            for row in recent_submissions
        ]
    }