# backend/app/api/v1/admin.py
import shutil
from datetime import datetime
from typing import Optional
from uuid import UUID
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, delete
from sqlalchemy.orm import selectinload

from app.db.session import get_db
from app.models.domain import (
    User, UserRole, LabSession, SessionStatus, AuditLog,
    LabTemplate, CourseInstructorAssignment, StudentCourseEnrollment
)
from app.core.security import require_admin
from app.core.rate_limit import redis_client
from app.services.lab_orchestrator import orchestrator

router = APIRouter(prefix="/admin", tags=["Admin"])

AZURE_STUDENT_CREDIT_USD = 100.00
VM_HOURLY_RATE_USD = 0.0449
VM_BOOT_TIMESTAMP = datetime.utcnow()

MANAGED_COURSES = [
    {"slug": "ccna-v2", "title": "CCNA 200-301 V2 Enterprise Curriculum (6 Domains · 55 Sections)"},
    {"slug": "ccna-v1", "title": "CCNA 200-301 V1 Core Track"},
    {"slug": "capstone", "title": "Enterprise Network Architecture Capstone"},
]


class CreditSyncPayload(BaseModel):
    actual_used_usd: float = Field(..., ge=0.0, le=100.0)


class CourseInstructorAssignPayload(BaseModel):
    course_slug: str
    instructor_id: UUID
    is_default: bool = False


class LabInstructorAssignPayload(BaseModel):
    instructor_id: Optional[UUID] = None


def _get_host_telemetry() -> dict:
    mem_total_mb, mem_avail_mb = 0, 0
    try:
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemTotal:"):
                    mem_total_mb = int(line.split()[1]) // 1024
                elif line.startswith("MemAvailable:"):
                    mem_avail_mb = int(line.split()[1]) // 1024
    except Exception:
        pass

    disk = shutil.disk_usage("/")
    return {
        "ram_used_mb": max(mem_total_mb - mem_avail_mb, 0),
        "ram_total_mb": mem_total_mb,
        "disk_used_gb": round(disk.used / (1024**3), 2),
        "disk_total_gb": round(disk.total / (1024**3), 2),
    }


@router.get("/overview")
async def admin_overview(
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    active_res = await db.execute(
        select(LabSession)
        .options(selectinload(LabSession.user), selectinload(LabSession.template))
        .where(LabSession.status.in_([SessionStatus.RUNNING, SessionStatus.PROVISIONING]))
        .order_by(LabSession.started_at.desc())
    )
    active_sessions = active_res.scalars().all()

    now = datetime.utcnow()
    all_sessions_res = await db.execute(
        select(LabSession.started_at, LabSession.terminated_at, LabSession.status)
    )
    total_lab_minutes = 0.0
    for started_at, terminated_at, status in all_sessions_res.all():
        end_time = terminated_at or (now if status == SessionStatus.RUNNING else started_at)
        if end_time and started_at and end_time > started_at:
            total_lab_minutes += (end_time - started_at).total_seconds() / 60.0

    earliest_log = (await db.execute(select(func.min(AuditLog.created_at)))).scalar()
    first_seen = earliest_log or VM_BOOT_TIMESTAMP
    total_tracked_hours = max((now - first_seen).total_seconds() / 3600.0, 0.01)
    estimated_used_usd = round(total_tracked_hours * VM_HOURLY_RATE_USD, 4)

    calibrated_raw = await redis_client.get("admin:azure_calibrated_used_usd")
    calibrated_at = await redis_client.get("admin:azure_calibrated_at")
    if calibrated_raw is not None and calibrated_at is not None:
        base_used = float(calibrated_raw)
        base_dt = datetime.fromisoformat(calibrated_at.decode() if isinstance(calibrated_at, bytes) else calibrated_at)
        delta_hours = max((now - base_dt).total_seconds() / 3600.0, 0.0)
        used_usd = round(base_used + (delta_hours * VM_HOURLY_RATE_USD), 4)
        source_label = "Calibrated + Live Burn"
    else:
        used_usd = estimated_used_usd
        source_label = "Telemetry Estimate"

    remaining_usd = round(max(AZURE_STUDENT_CREDIT_USD - used_usd, 0.0), 4)
    remaining_hours = int(remaining_usd / VM_HOURLY_RATE_USD)

    users = (
        await db.execute(select(User).order_by(User.created_at.desc()).limit(100))
    ).scalars().all()
    user_map = {str(u.id): u for u in users}

    pending_instructors = [
        {
            "id": str(u.id),
            "email": u.email,
            "full_name": u.full_name,
            "country": u.country,
            "bio": u.instructor_bio or "No specialization summary provided.",
            "created_at": u.created_at,
        }
        for u in users
        if getattr(u, "instructor_status", "none") == "pending"
    ]

    approved_instructors = [
        {
            "id": str(u.id),
            "email": u.email,
            "full_name": u.full_name,
            "role": u.role.value,
            "bio": u.instructor_bio or ("Lead Network Architect & Academic Director" if u.role == UserRole.ADMIN else "Approved Track Instructor"),
        }
        for u in users
        if u.is_active and (
            u.role == UserRole.ADMIN
            or (u.role == UserRole.INSTRUCTOR and getattr(u, "instructor_status", "none") == "approved")
        )
    ]

    assigns = (
        await db.execute(
            select(CourseInstructorAssignment).order_by(
                CourseInstructorAssignment.is_default.desc(),
                CourseInstructorAssignment.created_at.asc(),
            )
        )
    ).scalars().all()

    enrollments = (await db.execute(select(StudentCourseEnrollment))).scalars().all()

    courses_payload = []
    for c in MANAGED_COURSES:
        c_assigns = [a for a in assigns if a.course_slug == c["slug"]]
        assigned_list = []
        for a in c_assigns:
            u = user_map.get(str(a.instructor_id))
            if u:
                assigned_list.append({
                    "assignment_id": str(a.id),
                    "instructor_id": str(u.id),
                    "full_name": u.full_name,
                    "email": u.email,
                    "is_default": a.is_default,
                })
        if not assigned_list and approved_instructors:
            default_lead = next((x for x in approved_instructors if x["role"] == "admin"), approved_instructors[0])
            assigned_list.append({
                "assignment_id": "default",
                "instructor_id": default_lead["id"],
                "full_name": default_lead["full_name"],
                "email": default_lead["email"],
                "is_default": True,
            })

        enrolled_count = sum(1 for e in enrollments if e.course_slug == c["slug"])
        courses_payload.append({
            "slug": c["slug"],
            "title": c["title"],
            "enrolled_students": enrolled_count,
            "assigned_instructors": assigned_list,
        })

    labs = (
        await db.execute(select(LabTemplate).order_by(LabTemplate.created_at.desc()).limit(60))
    ).scalars().all()
    default_lead = next((x for x in approved_instructors if x["role"] == "admin"), approved_instructors[0] if approved_instructors else None)

    labs_payload = []
    for lb in labs:
        inst_id = str(lb.instructor_id) if getattr(lb, "instructor_id", None) else (default_lead["id"] if default_lead else None)
        inst_user = user_map.get(inst_id) if inst_id else None
        labs_payload.append({
            "id": str(lb.id),
            "slug": lb.slug,
            "title": lb.title,
            "category": lb.category.value if hasattr(lb.category, "value") else str(lb.category),
            "difficulty": lb.difficulty,
            "is_published": lb.is_published,
            "instructor_id": inst_id,
            "instructor_name": inst_user.full_name if inst_user else (default_lead["full_name"] if default_lead else "Brian David Amai"),
        })

    logs = (
        await db.execute(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(50))
    ).scalars().all()

    return {
        "current_admin_id": str(current_admin.id),
        "running_containers": len(active_sessions),
        "telemetry": _get_host_telemetry(),
        "credit_summary": {
            "original_credit_usd": AZURE_STUDENT_CREDIT_USD,
            "used_credit_usd": used_usd,
            "remaining_credit_usd": remaining_usd,
            "percent_used": round((used_usd / AZURE_STUDENT_CREDIT_USD) * 100, 2),
            "source_label": source_label,
            "vm_sku": "Standard_B2als_v2 (2 vCPU / 4 GB RAM)",
            "region": "indiasouthcentral",
            "hourly_rate_usd": VM_HOURLY_RATE_USD,
            "total_lab_compute_minutes": round(total_lab_minutes, 1),
            "estimated_remaining_hours": remaining_hours,
        },
        "pending_instructors": pending_instructors,
        "approved_instructors": approved_instructors,
        "courses": courses_payload,
        "labs": labs_payload,
        "active_sessions": [
            {
                "id": str(s.id),
                "user_name": s.user.full_name if s.user else "Unknown",
                "user_email": s.user.email if s.user else "Unknown",
                "lab_title": s.template.title if s.template else "Custom Lab",
                "container_id": (s.container_id or "")[:12],
                "status": s.status.value,
                "score": s.score,
                "started_at": s.started_at,
                "expires_at": s.expires_at,
            }
            for s in active_sessions
        ],
        "users": [
            {
                "id": str(u.id),
                "email": u.email,
                "full_name": u.full_name,
                "role": u.role.value,
                "instructor_status": getattr(u, "instructor_status", "none"),
                "is_active": u.is_active,
            }
            for u in users
        ],
        "audit_logs": [
            {
                "id": str(l.id),
                "action": l.action,
                "resource": l.resource,
                "ip": l.ip_address,
                "at": l.created_at,
            }
            for l in logs
        ],
    }


@router.post("/instructors/{user_id}/review")
async def review_instructor_application(
    user_id: UUID,
    decision: str,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    if decision not in ("approve", "reject"):
        raise HTTPException(status_code=400, detail="Decision must be 'approve' or 'reject'")

    res = await db.execute(select(User).where(User.id == user_id))
    target = res.scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=404, detail="Applicant not found")

    if decision == "approve":
        target.role = UserRole.INSTRUCTOR
        target.instructor_status = "approved"
        action_name = "INSTRUCTOR_APPROVED"
    else:
        target.role = UserRole.STUDENT
        target.instructor_status = "rejected"
        action_name = "INSTRUCTOR_REJECTED"

    db.add(
        AuditLog(
            user_id=current_admin.id,
            action=action_name,
            resource=f"user:{target.email}",
            ip_address=request.client.host if request.client else None,
        )
    )
    await db.commit()
    return {"status": target.instructor_status, "user_id": str(target.id)}


@router.post("/courses/assign-instructor")
async def assign_course_instructor(
    payload: CourseInstructorAssignPayload,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    course_meta = next((c for c in MANAGED_COURSES if c["slug"] == payload.course_slug), None)
    if not course_meta:
        raise HTTPException(status_code=404, detail="Course slug not found")

    inst = (await db.execute(select(User).where(User.id == payload.instructor_id))).scalar_one_or_none()
    if not inst or not inst.is_active:
        raise HTTPException(status_code=404, detail="Instructor user not found")
    if inst.role != UserRole.ADMIN and not (
        inst.role == UserRole.INSTRUCTOR and getattr(inst, "instructor_status", "none") == "approved"
    ):
        raise HTTPException(status_code=400, detail="User must be an approved instructor or admin")

    existing = (
        await db.execute(
            select(CourseInstructorAssignment).where(
                CourseInstructorAssignment.course_slug == payload.course_slug,
                CourseInstructorAssignment.instructor_id == payload.instructor_id,
            )
        )
    ).scalar_one_or_none()

    if existing:
        existing.is_default = payload.is_default
    else:
        db.add(
            CourseInstructorAssignment(
                course_slug=payload.course_slug,
                course_title=course_meta["title"],
                instructor_id=payload.instructor_id,
                is_default=payload.is_default,
            )
        )

    db.add(
        AuditLog(
            user_id=current_admin.id,
            action="COURSE_INSTRUCTOR_ASSIGNED",
            resource=f"{payload.course_slug}->{inst.email}",
            ip_address=request.client.host if request.client else None,
        )
    )
    await db.commit()
    return {"status": "assigned"}


@router.delete("/courses/{course_slug}/instructors/{instructor_id}")
async def remove_course_instructor(
    course_slug: str,
    instructor_id: UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    await db.execute(
        delete(CourseInstructorAssignment).where(
            CourseInstructorAssignment.course_slug == course_slug,
            CourseInstructorAssignment.instructor_id == instructor_id,
        )
    )
    db.add(
        AuditLog(
            user_id=current_admin.id,
            action="COURSE_INSTRUCTOR_REMOVED",
            resource=f"{course_slug}:{instructor_id}",
            ip_address=request.client.host if request.client else None,
        )
    )
    await db.commit()
    return {"status": "removed"}


@router.patch("/labs/{lab_id}/instructor")
async def assign_lab_instructor(
    lab_id: UUID,
    payload: LabInstructorAssignPayload,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    lab = (await db.execute(select(LabTemplate).where(LabTemplate.id == lab_id))).scalar_one_or_none()
    if not lab:
        raise HTTPException(status_code=404, detail="Lab template not found")

    lab.instructor_id = payload.instructor_id
    db.add(
        AuditLog(
            user_id=current_admin.id,
            action="LAB_INSTRUCTOR_ASSIGNED",
            resource=f"lab:{lab.slug}->{payload.instructor_id or 'default'}",
            ip_address=request.client.host if request.client else None,
        )
    )
    await db.commit()
    return {"status": "updated"}


@router.post("/credit/sync")
async def sync_azure_credit(
    payload: CreditSyncPayload,
    request: Request,
    current_admin: User = Depends(require_admin),
    db: AsyncSession = Depends(get_db),
):
    await redis_client.set("admin:azure_calibrated_used_usd", str(payload.actual_used_usd))
    await redis_client.set("admin:azure_calibrated_at", datetime.utcnow().isoformat())
    db.add(
        AuditLog(
            user_id=current_admin.id,
            action="AZURE_CREDIT_CALIBRATED",
            resource=f"used_usd:{payload.actual_used_usd:.2f}",
            ip_address=request.client.host if request.client else None,
        )
    )
    await db.commit()
    return {"status": "calibrated", "used_usd": payload.actual_used_usd}


@router.patch("/users/{user_id}/role")
async def update_user_role(
    user_id: UUID,
    role: UserRole,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    if user_id == current_admin.id:
        db.add(
            AuditLog(
                user_id=current_admin.id,
                action="BLOCKED_SELF_ROLE_CHANGE",
                resource=f"user:{current_admin.email}",
                ip_address=request.client.host if request.client else None,
            )
        )
        await db.commit()
        raise HTTPException(
            status_code=400,
            detail="Self-role modification is blocked to prevent accidental admin lockout.",
        )

    res = await db.execute(select(User).where(User.id == user_id))
    target = res.scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")

    if target.role == UserRole.ADMIN and role != UserRole.ADMIN:
        admin_count = (
            await db.execute(
                select(func.count(User.id)).where(
                    User.role == UserRole.ADMIN, User.is_active.is_(True)
                )
            )
        ).scalar() or 0
        if admin_count <= 1:
            raise HTTPException(
                status_code=400,
                detail="Cannot demote the last active platform administrator.",
            )

    old_role = target.role.value
    target.role = role
    if role == UserRole.INSTRUCTOR:
        target.instructor_status = "approved"
    db.add(
        AuditLog(
            user_id=current_admin.id,
            action="USER_ROLE_UPDATED",
            resource=f"user:{target.email} ({old_role}->{role.value})",
            ip_address=request.client.host if request.client else None,
        )
    )
    await db.commit()
    return {"status": "updated", "role": target.role.value}


@router.post("/sessions/{session_id}/terminate")
async def force_terminate_session(
    session_id: UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    res = await db.execute(select(LabSession).where(LabSession.id == session_id))
    session = res.scalar_one_or_none()
    if not session:
        raise HTTPException(status_code=404, detail="Lab session not found")

    if session.status in (SessionStatus.TERMINATED, SessionStatus.COMPLETED):
        return {"status": "already_stopped"}

    await orchestrator.terminate_session(session)
    db.add(
        AuditLog(
            user_id=current_admin.id,
            action="ADMIN_FORCE_TERMINATED_LAB",
            resource=f"session:{session.id}",
            ip_address=request.client.host if request.client else None,
        )
    )
    await db.commit()
    return {"status": "terminated", "session_id": str(session.id)}
