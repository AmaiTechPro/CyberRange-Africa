import hashlib
import hmac
import secrets
from datetime import datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Request
from pydantic import BaseModel, EmailStr
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import get_current_user, get_optional_current_user
from app.db.session import get_db
from app.models.domain import (
    AcademyCourse,
    AuditLog,
    Certificate,
    CourseInstructorAssignment,
    NexusClaimAuditLog,
    NexusEnrolmentGrant,
    StudentCourseEnrollment,
    User,
    UserRole,
)

router = APIRouter(prefix="/nexus", tags=["Nexus Pro Solutions Provisioning"])


def _hash_token(raw_token: str) -> str:
    return hashlib.sha256(raw_token.strip().encode("utf-8")).hexdigest()


def _mask_email(email: str) -> str:
    if "@" not in email:
        return "***"
    local, domain = email.split("@", 1)
    if len(local) <= 2:
        masked_local = local[0] + "***"
    else:
        masked_local = local[:2] + "***" + local[-1]
    return f"{masked_local}@{domain}"


def _verify_nexus_hmac(raw_body: bytes, signature_header: Optional[str], timestamp_header: Optional[str]) -> None:
    secret = (settings.NEXUS_PROVISIONING_SECRET or "").strip()
    if not secret or secret == "CHANGE_ME_NEXUS_HMAC_SECRET_2026":
        raise HTTPException(status_code=503, detail="Nexus provisioning secret is not configured on server.")
    if not signature_header:
        raise HTTPException(status_code=401, detail="Missing X-Nexus-Signature header.")

    if timestamp_header:
        try:
            ts = int(timestamp_header)
            now_ts = int(datetime.utcnow().timestamp())
            if abs(now_ts - ts) > 300:
                raise HTTPException(status_code=401, detail="Stale X-Nexus-Timestamp outside 5-minute window.")
        except ValueError:
            raise HTTPException(status_code=401, detail="Invalid X-Nexus-Timestamp.")

    signed_payload = f"{timestamp_header}.".encode("utf-8") + raw_body if timestamp_header else raw_body
    expected = hmac.new(secret.encode("utf-8"), signed_payload, hashlib.sha256).hexdigest()
    provided = signature_header.replace("sha256=", "").strip()

    if not hmac.compare_digest(expected, provided):
        raise HTTPException(status_code=401, detail="Invalid HMAC signature.")


class NexusProvisionPayload(BaseModel):
    external_order_id: str
    allowed_email: EmailStr
    student_full_name: Optional[str] = None
    course_slug: str = "ccna-200-301"
    track_slug: str = "networking"
    grant_tier: str = "track_pass"  # track_pass | pro_monthly | pro_quarterly
    duration_days: int = 90
    bonus_compute_minutes: int = 900
    token_ttl_hours: int = 72
    metadata: Optional[dict] = None


class NexusClaimPayload(BaseModel):
    token: str


@router.post("/provision")
async def provision_nexus_grant(
    request: Request,
    x_nexus_signature: Optional[str] = Header(None, alias="X-Nexus-Signature"),
    x_nexus_timestamp: Optional[str] = Header(None, alias="X-Nexus-Timestamp"),
    db: AsyncSession = Depends(get_db),
):
    raw_body = await request.body()
    _verify_nexus_hmac(raw_body, x_nexus_signature, x_nexus_timestamp)

    payload = NexusProvisionPayload.model_validate_json(raw_body)
    clean_order_id = payload.external_order_id.strip()
    clean_email = payload.allowed_email.strip().lower()

    existing = (
        await db.execute(
            select(NexusEnrolmentGrant).where(NexusEnrolmentGrant.external_order_id == clean_order_id)
        )
    ).scalar_one_or_none()

    if existing:
        if existing.status == "claimed":
            return {
                "status": "already_claimed",
                "grant_id": str(existing.id),
                "external_order_id": existing.external_order_id,
                "allowed_email_masked": _mask_email(existing.allowed_email),
                "claimed_at": existing.claimed_at.isoformat() if existing.claimed_at else None,
            }
        # Rotate fresh single-use claim token on idempotent re-provision while still pending
        raw_token = f"nx_live_{secrets.token_urlsafe(32)}"
        existing.token_hash = _hash_token(raw_token)
        existing.allowed_email = clean_email
        existing.expires_at = datetime.utcnow() + timedelta(hours=max(1, payload.token_ttl_hours))
        existing.status = "pending"
        db.add(
            NexusClaimAuditLog(
                grant_id=existing.id,
                attempted_email=clean_email,
                event_type="GRANT_TOKEN_ROTATED",
                ip_address=request.client.host if request.client else None,
                details_json={"external_order_id": clean_order_id},
            )
        )
        await db.commit()
        claim_url = f"{settings.FRONTEND_PUBLIC_URL.rstrip('/')}/enrol/claim?token={raw_token}"
        return {
            "status": "reissued",
            "grant_id": str(existing.id),
            "external_order_id": existing.external_order_id,
            "claim_token": raw_token,
            "claim_url": claim_url,
            "expires_at": existing.expires_at.isoformat(),
        }

    raw_token = f"nx_live_{secrets.token_urlsafe(32)}"
    expires_at = datetime.utcnow() + timedelta(hours=max(1, payload.token_ttl_hours))
    grant = NexusEnrolmentGrant(
        external_order_id=clean_order_id,
        token_hash=_hash_token(raw_token),
        allowed_email=clean_email,
        student_full_name=(payload.student_full_name or "").strip() or None,
        course_slug=payload.course_slug.strip().lower(),
        track_slug=payload.track_slug.strip().lower(),
        grant_tier=payload.grant_tier.strip().lower(),
        duration_days=max(1, payload.duration_days),
        bonus_compute_minutes=max(0, payload.bonus_compute_minutes),
        status="pending",
        expires_at=expires_at,
        metadata_json=payload.metadata or {},
    )
    db.add(grant)
    await db.flush()

    db.add(
        NexusClaimAuditLog(
            grant_id=grant.id,
            attempted_email=clean_email,
            event_type="GRANT_PROVISIONED",
            ip_address=request.client.host if request.client else None,
            details_json={
                "external_order_id": clean_order_id,
                "course_slug": grant.course_slug,
                "track_slug": grant.track_slug,
            },
        )
    )
    await db.commit()

    claim_url = f"{settings.FRONTEND_PUBLIC_URL.rstrip('/')}/enrol/claim?token={raw_token}"
    return {
        "status": "provisioned",
        "grant_id": str(grant.id),
        "external_order_id": grant.external_order_id,
        "claim_token": raw_token,
        "claim_url": claim_url,
        "expires_at": expires_at.isoformat(),
    }


@router.get("/claim/preview")
async def preview_nexus_grant(
    token: str,
    db: AsyncSession = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    if not token or len(token.strip()) < 16:
        raise HTTPException(status_code=400, detail="Invalid enrolment claim token.")
    token_hash = _hash_token(token)
    grant = (
        await db.execute(select(NexusEnrolmentGrant).where(NexusEnrolmentGrant.token_hash == token_hash))
    ).scalar_one_or_none()
    if not grant:
        raise HTTPException(status_code=404, detail="Enrolment pass not found or invalid link.")

    now = datetime.utcnow()
    effective_status = grant.status
    if effective_status == "pending" and grant.expires_at < now:
        effective_status = "expired"

    course = (
        await db.execute(select(AcademyCourse).where(AcademyCourse.slug == grant.course_slug))
    ).scalar_one_or_none()

    masked = _mask_email(grant.allowed_email)
    email_matches: Optional[bool] = None
    if current_user is not None:
        email_matches = current_user.email.strip().lower() == grant.allowed_email.strip().lower()

    return {
        "status": effective_status,
        "external_order_id": grant.external_order_id,
        "masked_email": masked,
        "allowed_email_masked": masked,
        "email_matches": email_matches,
        "student_full_name": grant.student_full_name,
        "course_slug": grant.course_slug,
        "course_title": course.title if course else grant.course_slug.upper(),
        "route_path": course.route_path if course else "/academy/ccna-v2",
        "track_slug": grant.track_slug,
        "grant_tier": grant.grant_tier,
        "duration_days": grant.duration_days,
        "bonus_compute_minutes": grant.bonus_compute_minutes,
        "expires_at": grant.expires_at.isoformat(),
    }


@router.post("/claim")
async def redeem_nexus_grant(
    payload: NexusClaimPayload,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    client_ip = request.client.host if request.client else None
    user_email = current_user.email.strip().lower()

    if not payload.token or len(payload.token.strip()) < 16:
        raise HTTPException(status_code=400, detail="Malformed enrolment token.")

    token_hash = _hash_token(payload.token)
    grant = (
        await db.execute(select(NexusEnrolmentGrant).where(NexusEnrolmentGrant.token_hash == token_hash))
    ).scalar_one_or_none()

    if not grant:
        db.add(
            NexusClaimAuditLog(
                attempted_by_user_id=current_user.id,
                attempted_email=user_email,
                event_type="REJECTED_INVALID_TOKEN",
                ip_address=client_ip,
                details_json={},
            )
        )
        await db.commit()
        raise HTTPException(status_code=404, detail="Invalid enrolment pass link.")

    if grant.status == "claimed":
        db.add(
            NexusClaimAuditLog(
                grant_id=grant.id,
                attempted_by_user_id=current_user.id,
                attempted_email=user_email,
                event_type="REJECTED_ALREADY_CLAIMED",
                ip_address=client_ip,
                details_json={"claimed_by_user_id": str(grant.claimed_by_user_id)},
            )
        )
        await db.commit()
        if grant.claimed_by_user_id == current_user.id:
            return {
                "status": "already_claimed_by_you",
                "course_slug": grant.course_slug,
                "track_slug": grant.track_slug,
                "route_path": "/academy/ccna-v2",
                "message": "This enrolment pass is already active on your account.",
            }
        raise HTTPException(
            status_code=409,
            detail="This Nexus Pro Solutions enrolment link has already been redeemed.",
        )

    if grant.status == "revoked":
        db.add(
            NexusClaimAuditLog(
                grant_id=grant.id,
                attempted_by_user_id=current_user.id,
                attempted_email=user_email,
                event_type="REJECTED_REVOKED",
                ip_address=client_ip,
                details_json={},
            )
        )
        await db.commit()
        raise HTTPException(status_code=410, detail="This enrolment pass has been revoked by the issuer.")

    now = datetime.utcnow()
    if grant.expires_at < now:
        grant.status = "expired"
        db.add(
            NexusClaimAuditLog(
                grant_id=grant.id,
                attempted_by_user_id=current_user.id,
                attempted_email=user_email,
                event_type="REJECTED_EXPIRED",
                ip_address=client_ip,
                details_json={"expires_at": grant.expires_at.isoformat()},
            )
        )
        await db.commit()
        raise HTTPException(status_code=410, detail="This enrolment pass has expired. Contact Nexus Pro Solutions support for a reissue.")

    # Strict Email-Bound Identity Lock
    if user_email != grant.allowed_email.strip().lower():
        db.add(
            NexusClaimAuditLog(
                grant_id=grant.id,
                attempted_by_user_id=current_user.id,
                attempted_email=user_email,
                event_type="REJECTED_EMAIL_MISMATCH",
                ip_address=client_ip,
                details_json={"expected_masked": _mask_email(grant.allowed_email)},
            )
        )
        await db.commit()
        raise HTTPException(
            status_code=403,
            detail="Please sign in with your registered student email address to activate this pass.",
        )

    # Atomic single-use claim & entitlement provisioning
    grant.status = "claimed"
    grant.claimed_by_user_id = current_user.id
    grant.claimed_at = now

    tracks = list(current_user.unlocked_tracks or [])
    if grant.track_slug and grant.track_slug not in tracks:
        tracks.append(grant.track_slug)
    current_user.unlocked_tracks = tracks

    if grant.grant_tier in ("pro_monthly", "pro_quarterly", "cohort_seat"):
        current_user.plan_tier = grant.grant_tier
    elif current_user.plan_tier == "explorer":
        current_user.plan_tier = "track_pass"

    base_exp = current_user.plan_expires_at if (current_user.plan_expires_at and current_user.plan_expires_at > now) else now
    current_user.plan_expires_at = base_exp + timedelta(days=grant.duration_days)
    current_user.bonus_compute_minutes = int(current_user.bonus_compute_minutes or 0) + int(grant.bonus_compute_minutes or 0)

    # Unlock certificates in the granted track
    cert_stmt = update(Certificate).where(Certificate.user_id == current_user.id)
    if grant.grant_tier not in ("pro_monthly", "pro_quarterly", "cohort_seat") and grant.track_slug:
        cert_stmt = cert_stmt.where(Certificate.category == grant.track_slug)
    await db.execute(cert_stmt.values(is_unlocked=True))

    # Create or preserve StudentCourseEnrollment linked to default/lead instructor
    enr = (
        await db.execute(
            select(StudentCourseEnrollment).where(
                StudentCourseEnrollment.user_id == current_user.id,
                StudentCourseEnrollment.course_slug == grant.course_slug,
            )
        )
    ).scalar_one_or_none()
    if not enr:
        default_assign = (
            await db.execute(
                select(CourseInstructorAssignment)
                .where(CourseInstructorAssignment.course_slug == grant.course_slug)
                .order_by(CourseInstructorAssignment.is_default.desc(), CourseInstructorAssignment.created_at.asc())
            )
        ).scalars().first()
        instructor_id = default_assign.instructor_id if default_assign else None
        if not instructor_id:
            lead = (
                await db.execute(
                    select(User)
                    .where(User.role == UserRole.ADMIN, User.is_active.is_(True))
                    .order_by(User.created_at.asc())
                )
            ).scalars().first()
            instructor_id = lead.id if lead else current_user.id
        db.add(
            StudentCourseEnrollment(
                user_id=current_user.id,
                course_slug=grant.course_slug,
                instructor_id=instructor_id,
            )
        )

    course = (
        await db.execute(select(AcademyCourse).where(AcademyCourse.slug == grant.course_slug))
    ).scalar_one_or_none()
    route_path = course.route_path if course else "/academy/ccna-v2"

    db.add(
        NexusClaimAuditLog(
            grant_id=grant.id,
            attempted_by_user_id=current_user.id,
            attempted_email=user_email,
            event_type="CLAIMED_SUCCESS",
            ip_address=client_ip,
            details_json={
                "external_order_id": grant.external_order_id,
                "course_slug": grant.course_slug,
                "track_slug": grant.track_slug,
                "bonus_compute_minutes": grant.bonus_compute_minutes,
            },
        )
    )
    db.add(
        AuditLog(
            user_id=current_user.id,
            action="NEXUS_ENROLMENT_CLAIMED",
            resource=f"nexus_grant:{grant.external_order_id}",
            ip_address=client_ip,
            metadata_json={
                "course_slug": grant.course_slug,
                "track_slug": grant.track_slug,
                "duration_days": grant.duration_days,
                "bonus_compute_minutes": grant.bonus_compute_minutes,
            },
        )
    )
    await db.commit()

    return {
        "status": "claimed",
        "external_order_id": grant.external_order_id,
        "course_slug": grant.course_slug,
        "course_title": course.title if course else grant.course_slug.upper(),
        "track_slug": grant.track_slug,
        "route_path": route_path,
        "bonus_compute_minutes": grant.bonus_compute_minutes,
        "plan_expires_at": current_user.plan_expires_at.isoformat(),
        "message": "Your Nexus Pro Solutions course access and lab compute minutes are now active.",
    }


class NexusClaimByIdPayload(BaseModel):
    grant_id: str


async def _execute_grant_activation(
    grant: NexusEnrolmentGrant,
    current_user: User,
    client_ip: Optional[str],
    db: AsyncSession,
) -> dict:
    user_email = current_user.email.strip().lower()
    if grant.status == "claimed":
        if grant.claimed_by_user_id == current_user.id:
            return {
                "status": "already_claimed_by_you",
                "course_slug": grant.course_slug,
                "track_slug": grant.track_slug,
                "route_path": "/academy/ccna-v2",
                "message": "This enrolment pass is already active on your account.",
            }
        raise HTTPException(status_code=409, detail="This enrolment link has already been redeemed.")

    if grant.status == "revoked":
        raise HTTPException(status_code=410, detail="This enrolment pass has been revoked by the issuer.")

    now = datetime.utcnow()
    if grant.expires_at < now:
        grant.status = "expired"
        await db.commit()
        raise HTTPException(status_code=410, detail="This enrolment pass has expired. Contact Nexus Pro Solutions support for a reissue.")

    if user_email != grant.allowed_email.strip().lower():
        raise HTTPException(
            status_code=403,
            detail="Please sign in with your registered student email address to activate this pass.",
        )

    grant.status = "claimed"
    grant.claimed_by_user_id = current_user.id
    grant.claimed_at = now

    tracks = list(current_user.unlocked_tracks or [])
    if grant.track_slug and grant.track_slug not in tracks:
        tracks.append(grant.track_slug)
    current_user.unlocked_tracks = tracks

    if grant.grant_tier in ("pro_monthly", "pro_quarterly", "cohort_seat"):
        current_user.plan_tier = grant.grant_tier
    elif current_user.plan_tier == "explorer":
        current_user.plan_tier = "track_pass"

    base_exp = current_user.plan_expires_at if (current_user.plan_expires_at and current_user.plan_expires_at > now) else now
    current_user.plan_expires_at = base_exp + timedelta(days=grant.duration_days)
    current_user.bonus_compute_minutes = int(current_user.bonus_compute_minutes or 0) + int(grant.bonus_compute_minutes or 0)

    cert_stmt = update(Certificate).where(Certificate.user_id == current_user.id)
    if grant.grant_tier not in ("pro_monthly", "pro_quarterly", "cohort_seat") and grant.track_slug:
        cert_stmt = cert_stmt.where(Certificate.category == grant.track_slug)
    await db.execute(cert_stmt.values(is_unlocked=True))

    enr = (
        await db.execute(
            select(StudentCourseEnrollment).where(
                StudentCourseEnrollment.user_id == current_user.id,
                StudentCourseEnrollment.course_slug == grant.course_slug,
            )
        )
    ).scalar_one_or_none()
    if not enr:
        default_assign = (
            await db.execute(
                select(CourseInstructorAssignment)
                .where(CourseInstructorAssignment.course_slug == grant.course_slug)
                .order_by(CourseInstructorAssignment.is_default.desc(), CourseInstructorAssignment.created_at.asc())
            )
        ).scalars().first()
        instructor_id = default_assign.instructor_id if default_assign else None
        if not instructor_id:
            lead = (
                await db.execute(
                    select(User)
                    .where(User.role == UserRole.ADMIN, User.is_active.is_(True))
                    .order_by(User.created_at.asc())
                )
            ).scalars().first()
            instructor_id = lead.id if lead else current_user.id
        db.add(
            StudentCourseEnrollment(
                user_id=current_user.id,
                course_slug=grant.course_slug,
                instructor_id=instructor_id,
            )
        )

    course = (
        await db.execute(select(AcademyCourse).where(AcademyCourse.slug == grant.course_slug))
    ).scalar_one_or_none()
    route_path = course.route_path if course else "/academy/ccna-v2"

    db.add(
        NexusClaimAuditLog(
            grant_id=grant.id,
            attempted_by_user_id=current_user.id,
            attempted_email=user_email,
            event_type="CLAIMED_SUCCESS",
            ip_address=client_ip,
            details_json={
                "external_order_id": grant.external_order_id,
                "course_slug": grant.course_slug,
                "track_slug": grant.track_slug,
                "bonus_compute_minutes": grant.bonus_compute_minutes,
            },
        )
    )
    db.add(
        AuditLog(
            user_id=current_user.id,
            action="NEXUS_ENROLMENT_CLAIMED",
            resource=f"nexus_grant:{grant.external_order_id}",
            ip_address=client_ip,
            metadata_json={
                "course_slug": grant.course_slug,
                "track_slug": grant.track_slug,
                "duration_days": grant.duration_days,
                "bonus_compute_minutes": grant.bonus_compute_minutes,
            },
        )
    )
    await db.commit()

    return {
        "status": "claimed",
        "external_order_id": grant.external_order_id,
        "course_slug": grant.course_slug,
        "course_title": course.title if course else grant.course_slug.upper(),
        "track_slug": grant.track_slug,
        "route_path": route_path,
        "bonus_compute_minutes": grant.bonus_compute_minutes,
        "plan_expires_at": current_user.plan_expires_at.isoformat(),
        "message": "Your Nexus Pro Solutions course access and lab compute minutes are now active.",
    }


@router.get("/pending")
async def list_pending_nexus_grants(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    now = datetime.utcnow()
    user_email = current_user.email.strip().lower()
    grants = (
        await db.execute(
            select(NexusEnrolmentGrant)
            .where(
                NexusEnrolmentGrant.allowed_email == user_email,
                NexusEnrolmentGrant.status == "pending",
                NexusEnrolmentGrant.expires_at > now,
            )
            .order_by(NexusEnrolmentGrant.created_at.desc())
        )
    ).scalars().all()

    items = []
    for g in grants:
        course = (
            await db.execute(select(AcademyCourse).where(AcademyCourse.slug == g.course_slug))
        ).scalar_one_or_none()
        items.append(
            {
                "grant_id": str(g.id),
                "external_order_id": g.external_order_id,
                "course_slug": g.course_slug,
                "course_title": course.title if course else g.course_slug.upper(),
                "route_path": course.route_path if course else "/academy/ccna-v2",
                "track_slug": g.track_slug,
                "duration_days": g.duration_days,
                "bonus_compute_minutes": g.bonus_compute_minutes,
                "expires_at": g.expires_at.isoformat(),
                "created_at": g.created_at.isoformat() if g.created_at else None,
            }
        )
    return {"pending_grants": items}


@router.post("/claim-by-id")
async def redeem_nexus_grant_by_id(
    payload: NexusClaimByIdPayload,
    request: Request,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    import uuid as _uuid
    client_ip = request.client.host if request.client else None
    try:
        gid = _uuid.UUID(payload.grant_id.strip())
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid grant identifier.")

    grant = (
        await db.execute(select(NexusEnrolmentGrant).where(NexusEnrolmentGrant.id == gid))
    ).scalar_one_or_none()
    if not grant:
        raise HTTPException(status_code=404, detail="Enrolment pass not found.")

    return await _execute_grant_activation(grant, current_user, client_ip, db)
