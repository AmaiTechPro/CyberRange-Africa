# backend/app/api/v1/admin.py
import shutil
from datetime import datetime
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.db.session import get_db
from app.models.domain import User, UserRole, LabSession, SessionStatus, AuditLog
from app.core.security import require_admin
from app.services.lab_orchestrator import orchestrator

router = APIRouter(prefix="/admin", tags=["Admin"])

# Azure Standard_B2als_v2 (indiasouthcentral) ~$0.0416/hr + 30GB SSD ~$2.40/mo (~$0.0033/hr)
AZURE_STUDENT_CREDIT_USD = 100.00
VM_HOURLY_RATE_USD = 0.0449
VM_BOOT_TIMESTAMP = datetime.utcnow()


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

    # Calculate total historical lab compute minutes across all sessions
    all_sessions_res = await db.execute(
        select(LabSession.started_at, LabSession.terminated_at, LabSession.status)
    )
    now = datetime.utcnow()
    total_lab_minutes = 0.0
    for started_at, terminated_at, status in all_sessions_res.all():
        end_time = terminated_at or (now if status == SessionStatus.RUNNING else started_at)
        if end_time and started_at and end_time > started_at:
            total_lab_minutes += (end_time - started_at).total_seconds() / 60.0

    uptime_hours = max((now - VM_BOOT_TIMESTAMP).total_seconds() / 3600.0, 0.01)
    session_uptime_cost = round(uptime_hours * VM_HOURLY_RATE_USD, 4)

    users = (
        await db.execute(select(User).order_by(User.created_at.desc()).limit(50))
    ).scalars().all()
    logs = (
        await db.execute(select(AuditLog).order_by(AuditLog.created_at.desc()).limit(50))
    ).scalars().all()

    return {
        "current_admin_id": str(current_admin.id),
        "running_containers": len(active_sessions),
        "telemetry": _get_host_telemetry(),
        "credit_summary": {
            "total_credit_usd": AZURE_STUDENT_CREDIT_USD,
            "vm_sku": "Standard_B2als_v2 (2 vCPU / 4 GB RAM)",
            "region": "indiasouthcentral",
            "hourly_rate_usd": VM_HOURLY_RATE_USD,
            "current_uptime_hours": round(uptime_hours, 2),
            "current_uptime_cost_usd": session_uptime_cost,
            "total_lab_compute_minutes": round(total_lab_minutes, 1),
            "estimated_remaining_hours": int(AZURE_STUDENT_CREDIT_USD / VM_HOURLY_RATE_USD),
        },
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
