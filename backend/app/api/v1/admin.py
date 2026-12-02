# backend/app/api/v1/admin.py
import shutil
from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import selectinload

from app.db.session import get_db
from app.models.domain import User, UserRole, LabSession, SessionStatus, AuditLog
from app.core.security import require_admin
from app.core.rate_limit import redis_client
from app.services.lab_orchestrator import orchestrator

router = APIRouter(prefix="/admin", tags=["Admin"])

AZURE_STUDENT_CREDIT_USD = 100.00
# Standard_B2als_v2 ($0.0416/hr) + 30GB Managed SSD (~$0.0033/hr)
VM_HOURLY_RATE_USD = 0.0449
VM_BOOT_TIMESTAMP = datetime.utcnow()


class CreditSyncPayload(BaseModel):
    actual_used_usd: float = Field(..., ge=0.0, le=100.0)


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

    # Estimate cumulative active platform hours from earliest audit event or calibrated baseline
    earliest_log = (await db.execute(select(func.min(AuditLog.created_at)))).scalar()
    first_seen = earliest_log or VM_BOOT_TIMESTAMP
    total_tracked_hours = max((now - first_seen).total_seconds() / 3600.0, 0.01)
    estimated_used_usd = round(total_tracked_hours * VM_HOURLY_RATE_USD, 4)

    # Check if admin calibrated actual Azure Portal spend in Redis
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
