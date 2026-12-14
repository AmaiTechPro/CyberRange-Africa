import hashlib
import secrets
from datetime import datetime
from typing import Optional
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.domain import (
    Certificate, LabSession, LabTemplate, SessionStatus, User,
    StudentCourseEnrollment, CourseInstructorAssignment
)

router = APIRouter(prefix="/certificates", tags=["Certificates & Credentials"])

DEFAULT_LEAD_INSTRUCTOR_NAME = "Prof. Brian David Amai"
DEFAULT_LEAD_INSTRUCTOR_ROLE = "Instructor"


async def resolve_instructor_for_user(
    db: AsyncSession,
    user_id: UUID,
    course_slug: Optional[str] = None,
    lab_template_id: Optional[UUID] = None,
) -> tuple[str, str]:
    # 1. Check student's chosen course enrollment instructor
    target_slug = course_slug or "ccna-v2"
    enr = (
        await db.execute(
            select(StudentCourseEnrollment).where(
                StudentCourseEnrollment.user_id == user_id,
                StudentCourseEnrollment.course_slug == target_slug,
            )
        )
    ).scalars().first()
    if enr:
        inst = (await db.execute(select(User).where(User.id == enr.instructor_id))).scalar_one_or_none()
        if inst and inst.is_active:
            return inst.full_name, DEFAULT_LEAD_INSTRUCTOR_ROLE

    # 2. Check lab template's assigned instructor
    if lab_template_id:
        tmpl = (await db.execute(select(LabTemplate).where(LabTemplate.id == lab_template_id))).scalar_one_or_none()
        if tmpl and getattr(tmpl, "instructor_id", None):
            inst = (await db.execute(select(User).where(User.id == tmpl.instructor_id))).scalar_one_or_none()
            if inst and inst.is_active:
                return inst.full_name, DEFAULT_LEAD_INSTRUCTOR_ROLE

    # 3. Check default assigned instructor for the course
    assign = (
        await db.execute(
            select(CourseInstructorAssignment)
            .where(CourseInstructorAssignment.course_slug == target_slug)
            .order_by(CourseInstructorAssignment.is_default.desc(), CourseInstructorAssignment.created_at.asc())
        )
    ).scalars().first()
    if assign:
        inst = (await db.execute(select(User).where(User.id == assign.instructor_id))).scalar_one_or_none()
        if inst and inst.is_active:
            return inst.full_name, DEFAULT_LEAD_INSTRUCTOR_ROLE

    return DEFAULT_LEAD_INSTRUCTOR_NAME, DEFAULT_LEAD_INSTRUCTOR_ROLE


def serialize_certificate(cert: Certificate, email_verified: bool = True) -> dict:
    raw_unlocked = bool(getattr(cert, "is_unlocked", False))
    unlocked = raw_unlocked and bool(email_verified)
    masked_num = cert.certificate_number if unlocked else f"{cert.certificate_number[:9]}••••••••"
    return {
        "id": str(cert.id),
        "certificate_number": masked_num,
        "credential_type": cert.credential_type,
        "lab_template_id": str(cert.lab_template_id) if cert.lab_template_id else None,
        "course_slug": cert.course_slug,
        "recipient_name": cert.recipient_name,
        "credential_title": cert.credential_title,
        "category": cert.category,
        "score": cert.score,
        "max_points": cert.max_points,
        "instructor_name": getattr(cert, "instructor_name", None) or DEFAULT_LEAD_INSTRUCTOR_NAME,
        "instructor_role": getattr(cert, "instructor_role", None) or DEFAULT_LEAD_INSTRUCTOR_ROLE,
        "issuer_name": cert.issuer_name,
        "issuer_role": cert.issuer_role,
        "academy_name": cert.academy_name,
        "is_unlocked": unlocked,
        "requires_email_verification": not bool(email_verified),
        "issued_at": cert.issued_at.isoformat() if cert.issued_at else None,
    }


async def issue_certificate_for_completion(
    db: AsyncSession,
    user: User,
    credential_title: str,
    category: str,
    score: int,
    max_points: int,
    credential_type: str = "lab",
    lab_template_id: Optional[UUID] = None,
    course_slug: Optional[str] = None,
) -> Certificate:
    """Idempotently issue a verifiable certificate with Option B dual sign-off."""
    stmt = select(Certificate).where(
        Certificate.user_id == user.id,
        Certificate.credential_type == credential_type,
    )
    if lab_template_id:
        stmt = stmt.where(Certificate.lab_template_id == lab_template_id)
    elif course_slug:
        stmt = stmt.where(Certificate.course_slug == course_slug)

    existing = (await db.execute(stmt)).scalars().first()
    if existing:
        if score > existing.score:
            existing.score = score
            existing.issued_at = datetime.utcnow()
        existing.recipient_name = user.full_name
        return existing

    inst_name, inst_role = await resolve_instructor_for_user(
        db, user.id, course_slug=course_slug, lab_template_id=lab_template_id
    )
    year = datetime.utcnow().year
    cert_num = f"CRA-{year}-{secrets.token_hex(4).upper()}"
    cert = Certificate(
        certificate_number=cert_num,
        user_id=user.id,
        credential_type=credential_type,
        lab_template_id=lab_template_id,
        course_slug=course_slug,
        recipient_name=user.full_name,
        credential_title=credential_title,
        category=category,
        score=score,
        max_points=max_points,
        instructor_name=inst_name,
        instructor_role=inst_role,
        issuer_name=settings.ACADEMY_ISSUER_NAME,
        issuer_role=settings.ACADEMY_ISSUER_ROLE,
        academy_name=settings.ACADEMY_NAME,
        is_unlocked=(
            user.role.value in ("admin", "instructor")
            or (getattr(user, "plan_tier", "explorer") in ("pro_monthly", "pro_quarterly", "cohort_seat", "track_pass")
                and (getattr(user, "plan_expires_at", None) is None or user.plan_expires_at > datetime.utcnow()))
        ),
        issued_at=datetime.utcnow(),
    )
    db.add(cert)
    await db.flush()
    return cert


@router.get("/me")
async def list_my_certificates(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    res = await db.execute(
        select(Certificate)
        .where(Certificate.user_id == user.id)
        .order_by(Certificate.issued_at.desc())
    )
    is_verified = bool(getattr(user, "email_verified", False))
    return [serialize_certificate(c, email_verified=is_verified) for c in res.scalars().all()]


def build_credential_entailment(cert: Certificate, lab_desc: Optional[str] = None) -> dict:
    cat = (cert.category or "").lower()
    slug = (cert.course_slug or "").lower()
    if "ccna" in slug or "network" in cat:
        skills = [
            "IPv4 & IPv6 Subnetting",
            "VLAN Trunking & STP",
            "OSPF & BGP Dynamic Routing",
            "ACLs, NAT & Edge Security",
            "Enterprise Network Troubleshooting",
        ]
        summary = lab_desc or (
            "Completed structured certification-aligned modules and live containerized network engineering labs "
            "with automated state verification."
        )
    elif "cyber" in cat or "sec" in cat or "soc" in cat:
        skills = [
            "Packet Capture & Traffic Forensics",
            "Linux Host Hardening",
            "Intrusion Triage & Defense",
            "Access Control & Threat Mitigation",
        ]
        summary = lab_desc or (
            "Demonstrated practical defensive security and incident triage proficiency inside isolated ephemeral sandboxes."
        )
    elif "cloud" in cat or "auto" in cat or "devops" in cat:
        skills = [
            "Linux Container & Namespace Isolation",
            "Infrastructure Automation & Scripting",
            "Service Diagnostics & Telemetry",
        ]
        summary = lab_desc or (
            "Executed hands-on cloud-native and automation workflows verified through automated runtime assertions."
        )
    else:
        skills = [
            "Hands-On Container Lab Execution",
            "CLI Diagnostics & Configuration",
            "Automated State Verification",
        ]
        summary = lab_desc or (
            "Verified practical completion of interactive CyberRange engineering exercises and automated assessments."
        )
    return {"summary": summary, "skills": skills}


@router.get("/verify/{certificate_number}")
async def verify_certificate_public(
    certificate_number: str,
    holder_name: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    clean_num = certificate_number.strip().upper()
    res = await db.execute(
        select(Certificate).where(Certificate.certificate_number == clean_num)
    )
    cert = res.scalar_one_or_none()
    if not cert:
        raise HTTPException(status_code=404, detail="Certificate ID not found in registry")
    owner = (await db.execute(select(User).where(User.id == cert.user_id))).scalar_one_or_none()
    owner_verified = bool(getattr(owner, "email_verified", False)) if owner else False
    if not bool(getattr(cert, "is_unlocked", False)) or not owner_verified:
        raise HTTPException(
            status_code=403,
            detail="Credential pending official issuance — verified email and unlock required for public registry verification",
        )

    lab_desc = None
    if cert.lab_template_id:
        tmpl = (
            await db.execute(select(LabTemplate).where(LabTemplate.id == cert.lab_template_id))
        ).scalar_one_or_none()
        if tmpl:
            lab_desc = getattr(tmpl, "description", None)

    entailment = build_credential_entailment(cert, lab_desc=lab_desc)
    issued_iso = cert.issued_at.isoformat() if cert.issued_at else ""
    fingerprint_raw = f"{cert.certificate_number}|{cert.recipient_name}|{cert.credential_title}|{issued_iso}|{cert.score}/{cert.max_points}"
    registry_hash = hashlib.sha256(fingerprint_raw.encode("utf-8")).hexdigest()

    name_match = None
    if holder_name and holder_name.strip():
        query_tokens = [t for t in holder_name.strip().lower().split() if t]
        actual_lower = (cert.recipient_name or "").lower()
        name_match = all(tok in actual_lower for tok in query_tokens)

    serialized = serialize_certificate(cert, email_verified=True)
    return {
        "valid": True,
        "status": "ACTIVE",
        "name_match": name_match,
        "holder_identity_verified": True,
        "delivery_partner": "Nexus Pro Solutions",
        "registry_sha256": registry_hash,
        "entailment": entailment,
        "certificate": serialized,
    }


@router.get("/transcript")
async def get_student_transcript(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    certs_res = await db.execute(
        select(Certificate)
        .where(Certificate.user_id == user.id)
        .order_by(Certificate.issued_at.asc())
    )
    is_verified = bool(getattr(user, "email_verified", False))
    certs = [serialize_certificate(c, email_verified=is_verified) for c in certs_res.scalars().all()]

    sess_res = await db.execute(
        select(LabSession, LabTemplate)
        .join(LabTemplate, LabSession.template_id == LabTemplate.id)
        .where(LabSession.user_id == user.id)
        .order_by(LabSession.started_at.desc())
    )
    records = []
    seen_templates = set()
    for sess, tmpl in sess_res.all():
        if tmpl.id in seen_templates and sess.status != SessionStatus.COMPLETED:
            continue
        seen_templates.add(tmpl.id)
        matching_cert = next((c for c in certs if c["lab_template_id"] == str(tmpl.id)), None)
        inst_name, _ = await resolve_instructor_for_user(db, user.id, lab_template_id=tmpl.id)
        records.append({
            "session_id": str(sess.id),
            "title": tmpl.title,
            "category": tmpl.category.value if hasattr(tmpl.category, "value") else str(tmpl.category),
            "difficulty": tmpl.difficulty,
            "status": sess.status.value if hasattr(sess.status, "value") else str(sess.status),
            "score": sess.score,
            "max_points": tmpl.max_points,
            "duration_minutes": getattr(tmpl, "duration_minutes", 60),
            "instructor_name": (matching_cert["instructor_name"] if matching_cert else inst_name),
            "started_at": sess.started_at.isoformat() if sess.started_at else None,
            "completed_at": (matching_cert["issued_at"] if matching_cert else (sess.started_at.isoformat() if sess.started_at else None)),
            "is_unlocked": bool(matching_cert["is_unlocked"]) if matching_cert else False,
            "certificate_number": matching_cert["certificate_number"] if matching_cert else None,
        })

    return {
        "student": {
            "full_name": user.full_name,
            "email": user.email,
            "country": user.country,
            "role": user.role.value,
            "plan_tier": getattr(user, "plan_tier", "explorer"),
            "email_verified": is_verified,
            "xp_points": user.xp_points,
        },
        "academy": {
            "name": settings.ACADEMY_NAME,
            "issuer_name": settings.ACADEMY_ISSUER_NAME,
            "issuer_role": settings.ACADEMY_ISSUER_ROLE,
        },
        "certificates": certs,
        "records": records,
    }
