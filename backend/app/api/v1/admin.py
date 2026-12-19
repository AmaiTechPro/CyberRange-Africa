# backend/app/api/v1/admin.py
import shutil
from datetime import datetime
from typing import Optional, List
from uuid import UUID
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, delete
from sqlalchemy.orm import selectinload

from app.db.session import get_db
from app.models.domain import (
    User, UserRole, LabSession, SessionStatus, AuditLog,
    LabTemplate, CourseInstructorAssignment, StudentCourseEnrollment,
    AcademicTrack, AcademyCourse, TrackInstructorAssignment,
    PaymentTransaction, Certificate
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


class TrackCreatePayload(BaseModel):
    slug: str = Field(..., min_length=2, max_length=120)
    title: str = Field(..., min_length=2, max_length=150)
    code: str = Field(default="DEPT", max_length=64)
    description: str = ""


class CourseCreatePayload(BaseModel):
    slug: str = Field(..., min_length=2, max_length=120)
    track_slug: str
    title: str = Field(..., min_length=2, max_length=200)
    code: str = Field(default="COURSE", max_length=64)
    description: str = ""
    route_path: str = "/academy/ccna-v2"


class InstructorReviewPayload(BaseModel):
    decision: str
    approved_tracks: Optional[List[str]] = None


class InstructorTracksUpdatePayload(BaseModel):
    track_slugs: List[str]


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

    tracks_all = (
        await db.execute(select(AcademicTrack).order_by(AcademicTrack.display_order.asc(), AcademicTrack.created_at.asc()))
    ).scalars().all()
    track_assigns = (await db.execute(select(TrackInstructorAssignment))).scalars().all()
    tracks_by_user: dict[str, list[str]] = {}
    for ta in track_assigns:
        tracks_by_user.setdefault(str(ta.instructor_id), []).append(ta.track_slug)

    pending_instructors = [
        {
            "id": str(u.id),
            "email": u.email,
            "full_name": u.full_name,
            "country": u.country,
            "bio": u.instructor_bio or "No specialization summary provided.",
            "requested_tracks": list(getattr(u, "requested_tracks", None) or []),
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
            "requested_tracks": list(getattr(u, "requested_tracks", None) or []),
            "allocated_tracks": [t.slug for t in tracks_all] if u.role == UserRole.ADMIN else tracks_by_user.get(str(u.id), []),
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

    db_courses = (await db.execute(select(AcademyCourse).order_by(AcademyCourse.created_at.asc()))).scalars().all()
    combined_courses = [
        {"slug": dc.slug, "title": dc.title, "track_slug": dc.track_slug, "code": dc.code, "route_path": dc.route_path}
        for dc in db_courses
    ]
    seen_course_slugs = {c["slug"] for c in combined_courses}
    for mc in MANAGED_COURSES:
        if mc["slug"] not in seen_course_slugs:
            combined_courses.append({**mc, "track_slug": "networking", "code": mc["slug"].upper(), "route_path": "/academy/ccna-v2"})

    courses_payload = []
    for c in combined_courses:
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
            "track_slug": c.get("track_slug", "networking"),
            "code": c.get("code", "COURSE"),
            "route_path": c.get("route_path", "/academy/ccna-v2"),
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
        "tracks": [{"id": str(t.id), "slug": t.slug, "title": t.title, "code": t.code, "description": t.description} for t in tracks_all],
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
                "country": u.country,
                "instructor_status": getattr(u, "instructor_status", "none"),
                "is_active": u.is_active,
                "email_verified": bool(getattr(u, "email_verified", False)),
                "plan_tier": getattr(u, "plan_tier", "explorer"),
                "created_at": u.created_at.isoformat() if u.created_at else None,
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


@router.post("/tracks")
async def create_academic_track(
    payload: TrackCreatePayload,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    slug = payload.slug.strip().lower().replace(" ", "-")
    exists = (await db.execute(select(AcademicTrack).where(AcademicTrack.slug == slug))).scalar_one_or_none()
    if exists:
        raise HTTPException(status_code=400, detail="Track slug already exists")
    track = AcademicTrack(
        slug=slug,
        title=payload.title.strip(),
        code=payload.code.strip().upper(),
        description=payload.description.strip(),
    )
    db.add(track)
    db.add(AuditLog(user_id=current_admin.id, action="TRACK_CREATED", resource=f"track:{slug}", ip_address=request.client.host if request.client else None))
    await db.commit()
    return {"status": "created", "slug": slug}


@router.post("/courses")
async def create_academy_course(
    payload: CourseCreatePayload,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    track = (await db.execute(select(AcademicTrack).where(AcademicTrack.slug == payload.track_slug))).scalar_one_or_none()
    if not track:
        raise HTTPException(status_code=404, detail="Parent Academic Track not found")
    slug = payload.slug.strip().lower().replace(" ", "-")
    exists = (await db.execute(select(AcademyCourse).where(AcademyCourse.slug == slug))).scalar_one_or_none()
    if exists:
        raise HTTPException(status_code=400, detail="Course slug already exists")
    course = AcademyCourse(
        slug=slug,
        track_slug=track.slug,
        title=payload.title.strip(),
        code=payload.code.strip().upper(),
        description=payload.description.strip(),
        route_path=payload.route_path.strip() or "/academy/ccna-v2",
    )
    db.add(course)
    db.add(AuditLog(user_id=current_admin.id, action="COURSE_CREATED", resource=f"{track.slug}/{slug}", ip_address=request.client.host if request.client else None))
    await db.commit()
    return {"status": "created", "slug": slug, "track_slug": track.slug}


@router.post("/instructors/{user_id}/review")
async def review_instructor_application(
    user_id: UUID,
    request: Request,
    decision: Optional[str] = None,
    payload: Optional[InstructorReviewPayload] = None,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    final_decision = (payload.decision if payload else decision) or ""
    if final_decision not in ("approve", "reject"):
        raise HTTPException(status_code=400, detail="Decision must be 'approve' or 'reject'")

    res = await db.execute(select(User).where(User.id == user_id))
    target = res.scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=404, detail="Applicant not found")

    if final_decision == "approve":
        target.role = UserRole.INSTRUCTOR
        target.instructor_status = "approved"
        chosen_tracks = payload.approved_tracks if (payload and payload.approved_tracks is not None) else list(getattr(target, "requested_tracks", None) or [])
        await db.execute(delete(TrackInstructorAssignment).where(TrackInstructorAssignment.instructor_id == target.id))
        for t_slug in dict.fromkeys(chosen_tracks):
            t_exists = (await db.execute(select(AcademicTrack).where(AcademicTrack.slug == t_slug))).scalar_one_or_none()
            if t_exists:
                db.add(TrackInstructorAssignment(track_slug=t_slug, instructor_id=target.id))
        action_name = "INSTRUCTOR_APPROVED"
    else:
        target.role = UserRole.STUDENT
        target.instructor_status = "rejected"
        await db.execute(delete(TrackInstructorAssignment).where(TrackInstructorAssignment.instructor_id == target.id))
        await db.execute(delete(CourseInstructorAssignment).where(CourseInstructorAssignment.instructor_id == target.id))
        action_name = "INSTRUCTOR_DEAPPROVED"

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


@router.put("/instructors/{user_id}/tracks")
async def reallocate_instructor_tracks(
    user_id: UUID,
    payload: InstructorTracksUpdatePayload,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    target = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=404, detail="Instructor not found")
    await db.execute(delete(TrackInstructorAssignment).where(TrackInstructorAssignment.instructor_id == target.id))
    for t_slug in dict.fromkeys(payload.track_slugs):
        t_exists = (await db.execute(select(AcademicTrack).where(AcademicTrack.slug == t_slug))).scalar_one_or_none()
        if t_exists:
            db.add(TrackInstructorAssignment(track_slug=t_slug, instructor_id=target.id))
    db.add(AuditLog(user_id=current_admin.id, action="INSTRUCTOR_TRACKS_REALLOCATED", resource=f"user:{target.email}->{','.join(payload.track_slugs)}", ip_address=request.client.host if request.client else None))
    await db.commit()
    return {"status": "reallocated", "track_slugs": payload.track_slugs}


@router.post("/courses/assign-instructor")
async def assign_course_instructor(
    payload: CourseInstructorAssignPayload,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    db_c = (await db.execute(select(AcademyCourse).where(AcademyCourse.slug == payload.course_slug))).scalar_one_or_none()
    course_meta = {"slug": db_c.slug, "title": db_c.title} if db_c else next((c for c in MANAGED_COURSES if c["slug"] == payload.course_slug), None)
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


# ==============================================================================
# REVENUE LEDGER, INSTRUCTOR PAYOUTS & FULL ENTITLEMENT CRUD
# ==============================================================================

MONTHLY_AZURE_OPERATING_FLOOR_USD = 164.00
MONTHLY_AZURE_OPERATING_FLOOR_KES = 21320.00
INSTRUCTOR_REV_SHARE_RATE = 0.25  # 25% net revenue share to assigned instructor


class ManualTransactionCreatePayload(BaseModel):
    user_email: str
    product_code: str
    currency: str = "KES"
    amount_major: float = Field(..., gt=0)
    reference: Optional[str] = None
    certificate_id: Optional[UUID] = None
    track_slug: Optional[str] = None
    instructor_id: Optional[UUID] = None
    status: str = "success"


class TransactionUpdatePayload(BaseModel):
    status: str  # success, pending, refunded, failed
    note: Optional[str] = None


class CertificateUnlockTogglePayload(BaseModel):
    is_unlocked: bool


class UserEntitlementUpdatePayload(BaseModel):
    plan_tier: str
    extend_days: int = 0
    bonus_compute_minutes: Optional[int] = None
    unlocked_tracks: Optional[List[str]] = None


@router.get("/revenue")
async def get_admin_revenue_ledger(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    from app.api.v1.billing import PLAN_CATALOG, get_effective_tier

    users = (await db.execute(select(User))).scalars().all()
    user_map = {u.id: u for u in users}

    txs = (
        await db.execute(select(PaymentTransaction).order_by(PaymentTransaction.created_at.desc()))
    ).scalars().all()

    certs = (
        await db.execute(select(Certificate).order_by(Certificate.issued_at.desc()))
    ).scalars().all()

    now = datetime.utcnow()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)

    monthly_gross_kes = 0.0
    monthly_gross_usd = 0.0
    all_time_gross_kes = 0.0
    all_time_gross_usd = 0.0

    instructor_acc: dict = {}

    tx_rows = []
    for t in txs:
        major = round((t.amount_minor or 0) / 100.0, 2)
        u = user_map.get(t.user_id)
        inst = user_map.get(t.instructor_id) if t.instructor_id else None

        if t.status == "success":
            kes_equiv = major if t.currency == "KES" else round(major * 130.0, 2)
            usd_equiv = major if t.currency == "USD" else round(major / 130.0, 2)
            all_time_gross_kes += kes_equiv
            all_time_gross_usd += usd_equiv
            if (t.paid_at or t.created_at) >= month_start:
                monthly_gross_kes += kes_equiv
                monthly_gross_usd += usd_equiv

            if inst:
                entry = instructor_acc.setdefault(
                    str(inst.id),
                    {
                        "instructor_id": str(inst.id),
                        "instructor_name": inst.full_name,
                        "instructor_email": inst.email,
                        "transactions_count": 0,
                        "gross_kes": 0.0,
                        "payout_share_kes": 0.0,
                        "payout_share_usd": 0.0,
                    },
                )
                entry["transactions_count"] += 1
                entry["gross_kes"] = round(entry["gross_kes"] + kes_equiv, 2)
                entry["payout_share_kes"] = round(entry["gross_kes"] * INSTRUCTOR_REV_SHARE_RATE, 2)
                entry["payout_share_usd"] = round(entry["payout_share_kes"] / 130.0, 2)

        tx_rows.append(
            {
                "id": str(t.id),
                "reference": t.reference,
                "user_id": str(t.user_id),
                "user_name": u.full_name if u else "Unknown User",
                "user_email": u.email if u else "",
                "product_code": t.product_code,
                "product_name": PLAN_CATALOG.get(t.product_code, {}).get("name", t.product_code),
                "currency": t.currency,
                "amount_major": major,
                "status": t.status,
                "target_certificate_id": str(t.target_certificate_id) if t.target_certificate_id else None,
                "target_track_slug": t.target_track_slug,
                "instructor_name": inst.full_name if inst else "Platform Direct",
                "created_at": t.created_at.isoformat() if t.created_at else None,
                "paid_at": t.paid_at.isoformat() if t.paid_at else None,
            }
        )

    break_even_pct = min(round((monthly_gross_kes / MONTHLY_AZURE_OPERATING_FLOOR_KES) * 100.0, 1), 100.0)

    cert_rows = [
        {
            "id": str(c.id),
            "certificate_number": c.certificate_number,
            "recipient_name": c.recipient_name,
            "user_email": user_map[c.user_id].email if c.user_id in user_map else "",
            "credential_title": c.credential_title,
            "category": c.category,
            "score": c.score,
            "max_points": c.max_points,
            "instructor_name": c.instructor_name,
            "is_unlocked": bool(getattr(c, "is_unlocked", False)),
            "issued_at": c.issued_at.isoformat() if c.issued_at else None,
        }
        for c in certs
    ]

    student_entitlements = [
        {
            "id": str(u.id),
            "full_name": u.full_name,
            "email": u.email,
            "role": u.role.value,
            "plan_tier": get_effective_tier(u),
            "raw_plan_tier": getattr(u, "plan_tier", "explorer"),
            "plan_expires_at": u.plan_expires_at.isoformat() if getattr(u, "plan_expires_at", None) else None,
            "bonus_compute_minutes": int(getattr(u, "bonus_compute_minutes", 0) or 0),
            "unlocked_tracks": list(getattr(u, "unlocked_tracks", None) or []),
        }
        for u in users
        if u.role == UserRole.STUDENT
    ]

    return {
        "metrics": {
            "monthly_gross_kes": round(monthly_gross_kes, 2),
            "monthly_gross_usd": round(monthly_gross_usd, 2),
            "all_time_gross_kes": round(all_time_gross_kes, 2),
            "all_time_gross_usd": round(all_time_gross_usd, 2),
            "operating_floor_kes": MONTHLY_AZURE_OPERATING_FLOOR_KES,
            "operating_floor_usd": MONTHLY_AZURE_OPERATING_FLOOR_USD,
            "break_even_pct": break_even_pct,
            "instructor_share_rate_pct": int(INSTRUCTOR_REV_SHARE_RATE * 100),
        },
        "instructor_payouts": list(instructor_acc.values()),
        "transactions": tx_rows,
        "certificates": cert_rows,
        "student_entitlements": student_entitlements,
    }


@router.post("/transactions")
async def admin_create_manual_transaction(
    payload: ManualTransactionCreatePayload,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    import secrets
    from app.api.v1.billing import _fulfill_transaction

    target_user = (
        await db.execute(select(User).where(func.lower(User.email) == payload.user_email.strip().lower()))
    ).scalar_one_or_none()
    if not target_user:
        raise HTTPException(status_code=404, detail=f"No user found with email {payload.user_email}")

    ref = (payload.reference or "").strip() or f"ADM-{datetime.utcnow().strftime('%Y%m%d')}-{secrets.token_hex(4).upper()}"
    tx = PaymentTransaction(
        reference=ref,
        user_id=target_user.id,
        product_code=payload.product_code,
        currency=payload.currency.upper(),
        amount_minor=int(round(payload.amount_major * 100)),
        target_certificate_id=payload.certificate_id,
        target_track_slug=payload.track_slug,
        instructor_id=payload.instructor_id,
        status="pending",
    )
    db.add(tx)
    await db.flush()

    if payload.status == "success":
        await _fulfill_transaction(
            db,
            tx,
            {"mode": "admin_manual_entry", "recorded_by": current_admin.email},
        )
    else:
        tx.status = payload.status

    db.add(
        AuditLog(
            user_id=current_admin.id,
            action="ADMIN_TRANSACTION_CREATED",
            resource=f"tx:{tx.reference} ({target_user.email})",
            ip_address=request.client.host if request.client else None,
        )
    )
    await db.commit()
    return {"status": "created", "reference": tx.reference}


@router.patch("/transactions/{tx_id}")
async def admin_update_transaction(
    tx_id: UUID,
    payload: TransactionUpdatePayload,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    from sqlalchemy import update
    from app.api.v1.billing import _fulfill_transaction

    tx = (await db.execute(select(PaymentTransaction).where(PaymentTransaction.id == tx_id))).scalar_one_or_none()
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")

    new_status = payload.status.lower().strip()
    if new_status not in ("success", "pending", "refunded", "failed"):
        raise HTTPException(status_code=400, detail="Invalid transaction status")

    if new_status == "success":
        await _fulfill_transaction(
            db,
            tx,
            {"mode": "admin_manual_reconcile", "by": current_admin.email, "note": payload.note or ""},
        )
    else:
        tx.status = new_status
        if new_status in ("refunded", "failed"):
            if tx.product_code == "cert_unlock" and tx.target_certificate_id:
                await db.execute(
                    update(Certificate)
                    .where(Certificate.id == tx.target_certificate_id)
                    .values(is_unlocked=False)
                )
            elif tx.product_code in ("pro_monthly", "pro_quarterly", "cohort_seat", "track_pass"):
                u = (await db.execute(select(User).where(User.id == tx.user_id))).scalar_one_or_none()
                if u:
                    u.plan_tier = "explorer"
                    u.plan_expires_at = None

    db.add(
        AuditLog(
            user_id=current_admin.id,
            action="ADMIN_TRANSACTION_UPDATED",
            resource=f"tx:{tx.reference} -> {new_status}",
            ip_address=request.client.host if request.client else None,
        )
    )
    await db.commit()
    return {"status": "updated", "tx_status": tx.status}


@router.delete("/transactions/{tx_id}")
async def admin_delete_transaction(
    tx_id: UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    tx = (await db.execute(select(PaymentTransaction).where(PaymentTransaction.id == tx_id))).scalar_one_or_none()
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")

    ref = tx.reference
    await db.delete(tx)
    db.add(
        AuditLog(
            user_id=current_admin.id,
            action="ADMIN_TRANSACTION_DELETED",
            resource=f"tx:{ref}",
            ip_address=request.client.host if request.client else None,
        )
    )
    await db.commit()
    return {"status": "deleted", "reference": ref}


@router.patch("/certificates/{cert_id}/unlock")
async def admin_toggle_certificate_unlock(
    cert_id: UUID,
    payload: CertificateUnlockTogglePayload,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    cert = (await db.execute(select(Certificate).where(Certificate.id == cert_id))).scalar_one_or_none()
    if not cert:
        raise HTTPException(status_code=404, detail="Certificate not found")

    cert.is_unlocked = payload.is_unlocked
    db.add(
        AuditLog(
            user_id=current_admin.id,
            action="ADMIN_CERTIFICATE_UNLOCK_OVERRIDE",
            resource=f"cert:{cert.certificate_number} is_unlocked={payload.is_unlocked}",
            ip_address=request.client.host if request.client else None,
        )
    )
    await db.commit()
    return {"status": "updated", "is_unlocked": cert.is_unlocked}


@router.patch("/users/{user_id}/entitlement")
async def admin_update_user_entitlement(
    user_id: UUID,
    payload: UserEntitlementUpdatePayload,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    from datetime import timedelta
    from sqlalchemy import update

    target = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")

    target.plan_tier = payload.plan_tier
    if payload.extend_days > 0:
        now = datetime.utcnow()
        base = target.plan_expires_at if (target.plan_expires_at and target.plan_expires_at > now) else now
        target.plan_expires_at = base + timedelta(days=payload.extend_days)
    elif payload.plan_tier == "explorer":
        target.plan_expires_at = None

    if payload.bonus_compute_minutes is not None:
        target.bonus_compute_minutes = max(0, int(payload.bonus_compute_minutes))

    if payload.unlocked_tracks is not None:
        target.unlocked_tracks = payload.unlocked_tracks

    if payload.plan_tier in ("pro_monthly", "pro_quarterly", "cohort_seat"):
        await db.execute(
            update(Certificate).where(Certificate.user_id == target.id).values(is_unlocked=True)
        )

    db.add(
        AuditLog(
            user_id=current_admin.id,
            action="ADMIN_ENTITLEMENT_UPDATED",
            resource=f"user:{target.email} tier={target.plan_tier}",
            ip_address=request.client.host if request.client else None,
        )
    )
    await db.commit()
    return {"status": "updated", "plan_tier": target.plan_tier}


class AdminCreateUserPayload(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=150)
    email: str = Field(..., min_length=5, max_length=255)
    password: str = Field(..., min_length=8, max_length=128)
    role: str = Field(default="student")
    country: str = Field(default="Kenya", max_length=100)
    email_verified: bool = Field(default=False)
    send_verification_email: bool = Field(default=True)


class AdminUpdateUserPayload(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    email: Optional[str] = Field(default=None, min_length=5, max_length=255)
    role: Optional[str] = None
    country: Optional[str] = None
    is_active: Optional[bool] = None
    email_verified: Optional[bool] = None
    new_password: Optional[str] = Field(default=None, min_length=8, max_length=128)


@router.post("/users")
async def admin_create_user(
    payload: AdminCreateUserPayload,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    from app.core.security import get_password_hash
    from app.core.config import settings
    from app.api.v1.auth import issue_account_action_token
    from app.services.mailer import send_verification_email

    clean_email = payload.email.strip().lower()
    exists = (await db.execute(select(User).where(User.email == clean_email))).scalar_one_or_none()
    if exists:
        raise HTTPException(status_code=400, detail="Email already registered")

    try:
        target_role = UserRole(payload.role.strip().lower())
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid role specified")

    now = datetime.utcnow()
    new_user = User(
        full_name=payload.full_name.strip(),
        email=clean_email,
        hashed_password=get_password_hash(payload.password),
        role=target_role,
        country=payload.country.strip() or "Kenya",
        is_active=True,
        email_verified=payload.email_verified,
        email_verified_at=now if payload.email_verified else None,
        instructor_status="approved" if target_role == UserRole.INSTRUCTOR else "none",
    )
    db.add(new_user)
    await db.flush()

    raw_verify_token = None
    if not payload.email_verified and payload.send_verification_email:
        raw_verify_token = await issue_account_action_token(db, new_user, "verify_email", ttl_minutes=24 * 60)

    db.add(
        AuditLog(
            user_id=current_admin.id,
            action="ADMIN_USER_CREATED",
            resource=f"user:{new_user.email} role={target_role.value}",
            ip_address=request.client.host if request.client else None,
        )
    )
    await db.commit()

    email_sent = False
    if raw_verify_token:
        verify_url = f"{settings.FRONTEND_PUBLIC_URL.rstrip('/')}/verify-email?token={raw_verify_token}"
        email_sent = await send_verification_email(new_user.email, new_user.full_name, verify_url, is_reissue=False)

    return {
        "status": "created",
        "id": str(new_user.id),
        "email": new_user.email,
        "verification_email_sent": email_sent,
    }


@router.patch("/users/{user_id}")
async def admin_update_user(
    user_id: UUID,
    payload: AdminUpdateUserPayload,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    from app.core.security import get_password_hash

    target = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")

    if payload.full_name is not None:
        target.full_name = payload.full_name.strip()

    if payload.email is not None:
        clean_email = payload.email.strip().lower()
        if clean_email != target.email:
            dup = (await db.execute(select(User).where(User.email == clean_email))).scalar_one_or_none()
            if dup:
                raise HTTPException(status_code=400, detail="Another user already owns that email")
            target.email = clean_email

    if payload.country is not None:
        target.country = payload.country.strip() or target.country

    if payload.role is not None and target.id != current_admin.id:
        try:
            target.role = UserRole(payload.role.strip().lower())
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid role")

    if payload.is_active is not None and target.id != current_admin.id:
        target.is_active = bool(payload.is_active)
        if not target.is_active:
            target.session_version = int(getattr(target, "session_version", 1) or 1) + 1

    if payload.email_verified is not None:
        target.email_verified = bool(payload.email_verified)
        target.email_verified_at = datetime.utcnow() if target.email_verified else None

    if payload.new_password:
        target.hashed_password = get_password_hash(payload.new_password)
        target.session_version = int(getattr(target, "session_version", 1) or 1) + 1

    db.add(
        AuditLog(
            user_id=current_admin.id,
            action="ADMIN_USER_UPDATED",
            resource=f"user:{target.email} verified={target.email_verified} active={target.is_active}",
            ip_address=request.client.host if request.client else None,
        )
    )
    await db.commit()
    return {"status": "updated", "email_verified": target.email_verified, "is_active": target.is_active}


@router.post("/users/{user_id}/send-verification")
async def admin_reissue_verification_email(
    user_id: UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    from app.core.config import settings
    from app.api.v1.auth import issue_account_action_token
    from app.services.mailer import send_verification_email

    target = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")

    if getattr(target, "email_verified", False):
        return {"status": "already_verified", "message": f"{target.email} is already verified."}

    raw_token = await issue_account_action_token(db, target, "verify_email", ttl_minutes=24 * 60)
    db.add(
        AuditLog(
            user_id=current_admin.id,
            action="ADMIN_REISSUED_EMAIL_VERIFICATION",
            resource=f"user:{target.email}",
            ip_address=request.client.host if request.client else None,
        )
    )
    await db.commit()

    verify_url = f"{settings.FRONTEND_PUBLIC_URL.rstrip('/')}/verify-email?token={raw_token}"
    sent = await send_verification_email(target.email, target.full_name, verify_url, is_reissue=True)
    if not sent:
        raise HTTPException(
            status_code=503,
            detail="SMTP email delivery failed. Check GMAIL_USER and GMAIL_APP_PASSWORD in server .env.",
        )
    return {"status": "sent", "message": f"Reissued verification link emailed to {target.email}."}


@router.post("/users/{user_id}/send-password-reset")
async def admin_send_password_reset_email(
    user_id: UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    from app.core.config import settings
    from app.api.v1.auth import issue_account_action_token
    from app.services.mailer import send_password_reset_email

    target = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")

    if not getattr(target, "email_verified", False):
        raise HTTPException(
            status_code=400,
            detail="User email is not verified yet. Verify the email or reissue verification first.",
        )

    raw_token = await issue_account_action_token(db, target, "reset_password", ttl_minutes=30)
    db.add(
        AuditLog(
            user_id=current_admin.id,
            action="ADMIN_SENT_PASSWORD_RESET",
            resource=f"user:{target.email}",
            ip_address=request.client.host if request.client else None,
        )
    )
    await db.commit()

    reset_url = f"{settings.FRONTEND_PUBLIC_URL.rstrip('/')}/reset-password?token={raw_token}"
    sent = await send_password_reset_email(target.email, target.full_name, reset_url)
    if not sent:
        raise HTTPException(
            status_code=503,
            detail="SMTP email delivery failed. Check GMAIL_USER and GMAIL_APP_PASSWORD in server .env.",
        )
    return {"status": "sent", "message": f"Password reset link emailed to {target.email}."}


@router.delete("/users/{user_id}")
async def admin_delete_user(
    user_id: UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    if user_id == current_admin.id:
        raise HTTPException(status_code=400, detail="Cannot delete your own active administrator account.")

    target = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not target:
        raise HTTPException(status_code=404, detail="User not found")

    target_email = target.email
    await db.execute(delete(Certificate).where(Certificate.user_id == user_id))
    await db.execute(delete(StudentCourseEnrollment).where(StudentCourseEnrollment.user_id == user_id))
    await db.execute(delete(AuditLog).where(AuditLog.user_id == user_id))
    await db.delete(target)

    db.add(
        AuditLog(
            user_id=current_admin.id,
            action="ADMIN_USER_DELETED",
            resource=f"user:{target_email}",
            ip_address=request.client.host if request.client else None,
        )
    )
    await db.commit()
    return {"status": "deleted", "email": target_email}


class AdminVoucherCreate(BaseModel):
    code: str
    description: Optional[str] = None
    target_scope: str = "all"
    discount_type: str = "percent"  # percent | fixed
    percent_off: int = 0
    fixed_amount_kes: int = 0
    fixed_amount_usd: int = 0
    max_uses: Optional[int] = None
    expires_days: Optional[int] = None


class AdminVoucherReissue(BaseModel):
    expires_days: Optional[int] = 30
    max_uses: Optional[int] = None
    percent_off: Optional[int] = None
    fixed_amount_kes: Optional[int] = None
    fixed_amount_usd: Optional[int] = None


def _serialize_voucher(v):
    return {
        "id": str(v.id),
        "code": v.code,
        "description": v.description,
        "target_scope": v.target_scope,
        "discount_type": v.discount_type,
        "percent_off": v.percent_off,
        "fixed_amount_kes": v.fixed_amount_kes,
        "fixed_amount_usd": v.fixed_amount_usd,
        "max_uses": v.max_uses,
        "used_count": v.used_count,
        "expires_at": v.expires_at.isoformat() if v.expires_at else None,
        "is_active": v.is_active,
        "created_at": v.created_at.isoformat() if v.created_at else None,
    }


@router.get("/vouchers")
async def list_admin_vouchers(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    from app.models.domain import PromoVoucher
    rows = (
        await db.execute(select(PromoVoucher).order_by(PromoVoucher.created_at.desc()))
    ).scalars().all()
    return {"vouchers": [_serialize_voucher(v) for v in rows]}


@router.post("/vouchers")
async def create_admin_voucher(
    payload: AdminVoucherCreate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    from datetime import datetime, timedelta
    from app.models.domain import PromoVoucher

    clean_code = "".join(ch for ch in (payload.code or "").strip().upper() if ch.isalnum() or ch in ("-", "_"))
    if len(clean_code) < 3:
        raise HTTPException(status_code=400, detail="Voucher code must be at least 3 alphanumeric characters.")

    existing = (await db.execute(select(PromoVoucher).where(PromoVoucher.code == clean_code))).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=400, detail=f"Voucher code {clean_code} already exists. Use Reissue on it instead.")

    dtype = payload.discount_type if payload.discount_type in ("percent", "fixed") else "percent"
    pct = max(1, min(100, int(payload.percent_off or 0))) if dtype == "percent" else 0
    kes = max(0, int(payload.fixed_amount_kes or 0)) if dtype == "fixed" else 0
    usd = max(0, int(payload.fixed_amount_usd or 0)) if dtype == "fixed" else 0
    if dtype == "fixed" and kes <= 0 and usd <= 0:
        raise HTTPException(status_code=400, detail="Enter a positive KES or USD discount amount.")

    exp_at = None
    if payload.expires_days and int(payload.expires_days) > 0:
        exp_at = datetime.utcnow() + timedelta(days=int(payload.expires_days))

    v = PromoVoucher(
        code=clean_code,
        description=(payload.description or "").strip() or None,
        target_scope=(payload.target_scope or "all").strip().lower(),
        discount_type=dtype,
        percent_off=pct,
        fixed_amount_kes=kes,
        fixed_amount_usd=usd,
        max_uses=int(payload.max_uses) if (payload.max_uses and int(payload.max_uses) > 0) else None,
        used_count=0,
        expires_at=exp_at,
        is_active=True,
    )
    db.add(v)
    db.add(
        AuditLog(
            user_id=current_admin.id,
            action="ADMIN_VOUCHER_CREATED",
            resource=f"voucher:{clean_code}",
            ip_address=request.client.host if request.client else None,
        )
    )
    await db.commit()
    await db.refresh(v)
    return {"voucher": _serialize_voucher(v)}


@router.post("/vouchers/{voucher_id}/reissue")
async def reissue_admin_voucher(
    voucher_id: UUID,
    payload: AdminVoucherReissue,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    from datetime import datetime, timedelta
    from app.models.domain import PromoVoucher

    v = (await db.execute(select(PromoVoucher).where(PromoVoucher.id == voucher_id))).scalar_one_or_none()
    if not v:
        raise HTTPException(status_code=404, detail="Voucher not found.")

    v.used_count = 0
    v.is_active = True
    if payload.expires_days is not None:
        v.expires_at = datetime.utcnow() + timedelta(days=max(1, int(payload.expires_days))) if int(payload.expires_days) > 0 else None
    if payload.max_uses is not None:
        v.max_uses = int(payload.max_uses) if int(payload.max_uses) > 0 else None
    if payload.percent_off is not None and v.discount_type == "percent":
        v.percent_off = max(1, min(100, int(payload.percent_off)))
    if payload.fixed_amount_kes is not None and v.discount_type == "fixed":
        v.fixed_amount_kes = max(0, int(payload.fixed_amount_kes))
    if payload.fixed_amount_usd is not None and v.discount_type == "fixed":
        v.fixed_amount_usd = max(0, int(payload.fixed_amount_usd))

    db.add(
        AuditLog(
            user_id=current_admin.id,
            action="ADMIN_VOUCHER_REISSUED",
            resource=f"voucher:{v.code}",
            ip_address=request.client.host if request.client else None,
        )
    )
    await db.commit()
    await db.refresh(v)
    return {"voucher": _serialize_voucher(v)}


@router.patch("/vouchers/{voucher_id}/toggle")
async def toggle_admin_voucher(
    voucher_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    from app.models.domain import PromoVoucher
    v = (await db.execute(select(PromoVoucher).where(PromoVoucher.id == voucher_id))).scalar_one_or_none()
    if not v:
        raise HTTPException(status_code=404, detail="Voucher not found.")
    v.is_active = not bool(v.is_active)
    await db.commit()
    await db.refresh(v)
    return {"voucher": _serialize_voucher(v)}


@router.delete("/vouchers/{voucher_id}")
async def delete_admin_voucher(
    voucher_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    from app.models.domain import PromoVoucher
    v = (await db.execute(select(PromoVoucher).where(PromoVoucher.id == voucher_id))).scalar_one_or_none()
    if not v:
        raise HTTPException(status_code=404, detail="Voucher not found.")
    await db.delete(v)
    await db.commit()
    return {"status": "deleted"}


class AdminVoucherUpdate(BaseModel):
    code: Optional[str] = None
    description: Optional[str] = None
    target_scope: Optional[str] = None
    discount_type: Optional[str] = None
    percent_off: Optional[int] = None
    fixed_amount_kes: Optional[int] = None
    fixed_amount_usd: Optional[int] = None
    max_uses: Optional[int] = None
    clear_max_uses: bool = False
    expires_days: Optional[int] = None
    clear_expiry: bool = False
    is_active: Optional[bool] = None


@router.put("/vouchers/{voucher_id}")
async def update_admin_voucher(
    voucher_id: UUID,
    payload: AdminVoucherUpdate,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    from datetime import datetime, timedelta
    from app.models.domain import PromoVoucher

    v = (await db.execute(select(PromoVoucher).where(PromoVoucher.id == voucher_id))).scalar_one_or_none()
    if not v:
        raise HTTPException(status_code=404, detail="Voucher not found.")

    if payload.code is not None:
        clean_code = "".join(ch for ch in payload.code.strip().upper() if ch.isalnum() or ch in ("-", "_"))
        if len(clean_code) < 3:
            raise HTTPException(status_code=400, detail="Voucher code must be at least 3 characters.")
        if clean_code != v.code:
            dup = (await db.execute(select(PromoVoucher).where(PromoVoucher.code == clean_code))).scalar_one_or_none()
            if dup:
                raise HTTPException(status_code=400, detail=f"Voucher code {clean_code} already exists.")
            v.code = clean_code

    if payload.description is not None:
        v.description = payload.description.strip() or None
    if payload.target_scope is not None:
        v.target_scope = payload.target_scope.strip().lower() or "all"
    if payload.discount_type in ("percent", "fixed"):
        v.discount_type = payload.discount_type
    if payload.percent_off is not None:
        v.percent_off = max(0, min(100, int(payload.percent_off)))
    if payload.fixed_amount_kes is not None:
        v.fixed_amount_kes = max(0, int(payload.fixed_amount_kes))
    if payload.fixed_amount_usd is not None:
        v.fixed_amount_usd = max(0, int(payload.fixed_amount_usd))

    if v.discount_type == "percent" and int(v.percent_off or 0) < 1:
        raise HTTPException(status_code=400, detail="Percentage discount must be between 1% and 100%.")
    if v.discount_type == "fixed" and int(v.fixed_amount_kes or 0) <= 0 and int(v.fixed_amount_usd or 0) <= 0:
        raise HTTPException(status_code=400, detail="Fixed discount must have a positive KES or USD value.")

    if payload.clear_max_uses:
        v.max_uses = None
    elif payload.max_uses is not None:
        v.max_uses = int(payload.max_uses) if int(payload.max_uses) > 0 else None

    if payload.clear_expiry:
        v.expires_at = None
    elif payload.expires_days is not None:
        v.expires_at = datetime.utcnow() + timedelta(days=max(1, int(payload.expires_days))) if int(payload.expires_days) > 0 else None

    if payload.is_active is not None:
        v.is_active = bool(payload.is_active)

    db.add(
        AuditLog(
            user_id=current_admin.id,
            action="ADMIN_VOUCHER_UPDATED",
            resource=f"voucher:{v.code}",
            ip_address=request.client.host if request.client else None,
        )
    )
    await db.commit()
    await db.refresh(v)
    return {"voucher": _serialize_voucher(v)}


class AdminAnnouncementSendRequest(BaseModel):
    send_type: str = "announcement"  # announcement | free_invite | paid_invite
    subject: str
    headline: str | None = None
    message: str = ""
    audience_type: str = "all_users"
    role_filter: str = "all"  # "all" | "student" | "instructor"  # all_users | plan | selected_users | custom_emails
    target_plan: str | None = None  # pro_monthly | pro_quarterly | track_pass | cert_unlock
    featured_track: str | None = None
    selected_emails: list[str] = []
    custom_emails_raw: str = ""
    currency: str = "KES"
    # Inline promo code creator (used for paid_invite)
    promo_code: str | None = None
    discount_type: str = "percent"  # percent | fixed
    discount_value: int = 0
    max_uses: int | None = None
    cta_url: str | None = None


PLAN_PRICE_MAP = {
    "pro_monthly": {"name": "Pro Monthly", "kes": 2500, "usd": 20},
    "pro_quarterly": {"name": "Pro Quarterly", "kes": 6500, "usd": 50},
    "track_pass": {"name": "Academic Track Pass", "kes": 1500, "usd": 12},
    "cert_unlock": {"name": "Single Certificate Unlock", "kes": 1000, "usd": 8},
}


@router.get("/announcements")
async def list_admin_announcements(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    from sqlalchemy import text
    from app.models.domain import AnnouncementLog

    await db.execute(
        text(
            """
            CREATE TABLE IF NOT EXISTS announcement_logs (
                id UUID PRIMARY KEY,
                send_type VARCHAR(32) NOT NULL DEFAULT 'announcement',
                subject VARCHAR(255) NOT NULL,
                message TEXT,
                audience_type VARCHAR(32) NOT NULL DEFAULT 'all_users',
                target_plan VARCHAR(64),
                featured_track VARCHAR(120),
                promo_code VARCHAR(64),
                recipient_count INTEGER NOT NULL DEFAULT 0,
                sent_count INTEGER NOT NULL DEFAULT 0,
                created_by UUID,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
    )
    await db.commit()

    rows = (
        await db.execute(select(AnnouncementLog).order_by(AnnouncementLog.created_at.desc()).limit(50))
    ).scalars().all()
    return {
        "announcements": [
            {
                "id": str(r.id),
                "send_type": r.send_type,
                "subject": r.subject,
                "message": r.message,
                "audience_type": r.audience_type,
                "target_plan": r.target_plan,
                "featured_track": r.featured_track,
                "promo_code": r.promo_code,
                "recipient_count": r.recipient_count,
                "sent_count": r.sent_count,
                "created_at": r.created_at.isoformat() if r.created_at else None,
            }
            for r in rows
        ]
    }


@router.post("/announcements/send")
async def send_admin_announcement(
    payload: AdminAnnouncementSendRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_admin: User = Depends(require_admin),
):
    from datetime import datetime
    from urllib.parse import urlencode
    from sqlalchemy import text
    from app.core.config import settings
    from app.models.domain import AnnouncementLog, PromoVoucher
    from app.services.mailer import (
        send_announcement_email,
        send_free_invite_email,
        send_paid_invite_email,
    )

    await db.execute(
        text(
            """
            CREATE TABLE IF NOT EXISTS announcement_logs (
                id UUID PRIMARY KEY,
                send_type VARCHAR(32) NOT NULL DEFAULT 'announcement',
                subject VARCHAR(255) NOT NULL,
                message TEXT,
                audience_type VARCHAR(32) NOT NULL DEFAULT 'all_users',
                target_plan VARCHAR(64),
                featured_track VARCHAR(120),
                promo_code VARCHAR(64),
                recipient_count INTEGER NOT NULL DEFAULT 0,
                sent_count INTEGER NOT NULL DEFAULT 0,
                created_by UUID,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
    )
    await db.commit()

    send_type = payload.send_type if payload.send_type in ("announcement", "free_invite", "paid_invite") else "announcement"
    subject = (payload.subject or "").strip()
    if not subject:
        raise HTTPException(status_code=400, detail="Subject is required.")
    headline = (payload.headline or "").strip() or subject
    target_plan = (payload.target_plan or "pro_monthly").strip().lower()
    currency = "USD" if (payload.currency or "").upper() == "USD" else "KES"

    # Build recipient list: list of (email, real_name_or_empty)
    recipients: dict[str, str] = {}
    if payload.audience_type == "all_users":
        stmt = select(User)
        if payload.role_filter == "student":
            stmt = stmt.where(User.role == UserRole.STUDENT)
        elif payload.role_filter == "instructor":
            stmt = stmt.where(User.role == UserRole.INSTRUCTOR)
        users = (await db.execute(stmt)).scalars().all()
        for u in users:
            if u.email:
                recipients[u.email.strip().lower()] = (u.full_name or "").strip()
    elif payload.audience_type == "selected_users":
        import re
        wanted = {e.strip().lower() for e in (payload.selected_emails or []) if e.strip()}
        if wanted:
            users = (await db.execute(select(User).where(User.email.in_(list(wanted))))).scalars().all()
            found_map = {u.email.strip().lower(): (u.full_name or "").strip() for u in users if u.email}
            for e in wanted:
                recipients[e] = found_map.get(e, "")
        for e in re.split(r"[,;\n\r\s]+", payload.custom_emails_raw or ""):
            clean_e = e.strip().lower()
            if "@" in clean_e and "." in clean_e and clean_e not in recipients:
                recipients[clean_e] = ""
    elif payload.audience_type == "custom_emails":
        import re
        raw_emails = re.split(r"[,;\n\r\s]+", payload.custom_emails_raw or "")
        for e in raw_emails:
            clean_e = e.strip().lower()
            if "@" in clean_e and "." in clean_e:
                recipients[clean_e] = ""
    elif payload.audience_type == "plan":
        users = (await db.execute(select(User))).scalars().all()
        for u in users:
            if u.email:
                recipients[u.email.strip().lower()] = (u.full_name or "").strip()

    if not recipients:
        raise HTTPException(status_code=400, detail="No valid recipients found for the selected audience.")

    # Optional inline promo code upsert (STRICTLY scoped to target_plan, never 'all')
    clean_promo = "".join(ch for ch in (payload.promo_code or "").strip().upper() if ch.isalnum() or ch in ("-", "_"))
    discount_label = ""
    orig_price_label = ""
    final_price_label = ""

    plan_meta = PLAN_PRICE_MAP.get(target_plan, PLAN_PRICE_MAP["pro_monthly"])
    base_amt = plan_meta["usd"] if currency == "USD" else plan_meta["kes"]
    orig_price_label = f"${base_amt}" if currency == "USD" else f"KES {base_amt:,}"
    final_amt = base_amt

    if send_type == "paid_invite" and clean_promo:
        dtype = "fixed" if payload.discount_type == "fixed" else "percent"
        dval = max(0, int(payload.discount_value or 0))
        if dval <= 0:
            raise HTTPException(status_code=400, detail="Enter a positive discount value for the promo code.")
        pct = max(1, min(100, dval)) if dtype == "percent" else 0
        kes = dval if (dtype == "fixed" and currency == "KES") else 0
        usd = dval if (dtype == "fixed" and currency == "USD") else 0

        existing_v = (await db.execute(select(PromoVoucher).where(PromoVoucher.code == clean_promo))).scalar_one_or_none()
        if existing_v:
            existing_v.target_scope = target_plan
            existing_v.discount_type = dtype
            existing_v.percent_off = pct
            existing_v.fixed_amount_kes = kes
            existing_v.fixed_amount_usd = usd
            existing_v.max_uses = int(payload.max_uses) if (payload.max_uses and int(payload.max_uses) > 0) else None
            existing_v.is_active = True
            existing_v.description = f"Invite promo for {plan_meta['name']}"
        else:
            db.add(
                PromoVoucher(
                    code=clean_promo,
                    description=f"Invite promo for {plan_meta['name']}",
                    target_scope=target_plan,
                    discount_type=dtype,
                    percent_off=pct,
                    fixed_amount_kes=kes,
                    fixed_amount_usd=usd,
                    max_uses=int(payload.max_uses) if (payload.max_uses and int(payload.max_uses) > 0) else None,
                    used_count=0,
                    is_active=True,
                )
            )
        await db.commit()

        if dtype == "percent":
            discount_label = f"{pct}%"
            final_amt = 0 if pct >= 100 else round((base_amt * (100 - pct)) / 100, 2) if currency == "USD" else max(1, round((base_amt * (100 - pct)) / 100))
        else:
            discount_label = f"${dval}" if currency == "USD" else f"KES {dval:,}"
            final_amt = max(0, base_amt - dval)

    if final_amt == 0:
        final_price_label = "FREE"
    elif currency == "USD":
        final_price_label = f"${int(final_amt)}" if float(final_amt).is_integer() else f"${final_amt:.2f}"
    else:
        final_price_label = f"KES {int(round(final_amt)):,}"

    base_frontend = (getattr(settings, "FRONTEND_PUBLIC_URL", None) or getattr(settings, "FRONTEND_URL", None) or "https://cyberrange.nexusproacademy.com").rstrip("/")
    sent_count = 0

    for to_email, real_name in recipients.items():
        if send_type == "paid_invite":
            q = {"plan": target_plan, "email": to_email}
            if clean_promo:
                q["promo"] = clean_promo
            if real_name:
                q["name"] = real_name
            checkout_url = f"{base_frontend}/pricing?{urlencode(q)}"
            ok = await send_paid_invite_email(
                to_email=to_email,
                full_name=real_name,
                subject=subject,
                headline=headline,
                personal_note=payload.message,
                plan_name=plan_meta["name"],
                original_price_label=orig_price_label,
                final_price_label=final_price_label,
                discount_label=discount_label,
                promo_code=clean_promo,
                checkout_url=checkout_url,
                featured_track=(payload.featured_track or "").strip(),
            )
        elif send_type == "free_invite":
            target_url = (payload.cta_url or "").strip() or f"{base_frontend}/dashboard"
            ok = await send_free_invite_email(
                to_email=to_email,
                full_name=real_name,
                subject=subject,
                headline=headline,
                personal_note=payload.message,
                cta_url=target_url,
                featured_track=(payload.featured_track or "").strip(),
            )
        else:
            target_url = (payload.cta_url or "").strip() or f"{base_frontend}/dashboard"
            ok = await send_announcement_email(
                to_email=to_email,
                full_name=real_name,
                subject=subject,
                headline=headline,
                message=payload.message,
                cta_url=target_url,
            )
        if ok:
            sent_count += 1

    log = AnnouncementLog(
        send_type=send_type,
        subject=subject,
        message=payload.message,
        audience_type=payload.audience_type,
        target_plan=target_plan if send_type == "paid_invite" else None,
        featured_track=(payload.featured_track or "").strip() or None,
        promo_code=clean_promo or None,
        recipient_count=len(recipients),
        sent_count=sent_count,
        created_by=current_admin.id,
        created_at=datetime.utcnow(),
    )
    db.add(log)
    await db.commit()
    await db.refresh(log)

    return {
        "status": "ok",
        "id": str(log.id),
        "recipient_count": len(recipients),
        "sent_count": sent_count,
        "promo_code": clean_promo or None,
    }


class AdminAnnouncementUpdateRequest(BaseModel):
    subject: str | None = None
    message: str | None = None
    featured_track: str | None = None


@router.patch("/announcements/{log_id}")
async def update_admin_announcement(
    log_id: UUID,
    payload: AdminAnnouncementUpdateRequest,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    from app.models.domain import AnnouncementLog
    row = (await db.execute(select(AnnouncementLog).where(AnnouncementLog.id == log_id))).scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Announcement log not found.")
    if payload.subject is not None:
        row.subject = payload.subject.strip() or row.subject
    if payload.message is not None:
        row.message = payload.message
    if payload.featured_track is not None:
        row.featured_track = payload.featured_track.strip() or None
    await db.commit()
    await db.refresh(row)
    return {
        "announcement": {
            "id": str(row.id),
            "send_type": row.send_type,
            "subject": row.subject,
            "message": row.message,
            "audience_type": row.audience_type,
            "target_plan": row.target_plan,
            "featured_track": row.featured_track,
            "promo_code": row.promo_code,
            "recipient_count": row.recipient_count,
            "sent_count": row.sent_count,
            "created_at": row.created_at.isoformat() if row.created_at else None,
        }
    }


@router.delete("/announcements/{log_id}")
async def delete_admin_announcement(
    log_id: UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_admin),
):
    from app.models.domain import AnnouncementLog
    row = (await db.execute(select(AnnouncementLog).where(AnnouncementLog.id == log_id))).scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Announcement log not found.")
    await db.delete(row)
    await db.commit()
    return {"status": "deleted", "id": str(log_id)}
