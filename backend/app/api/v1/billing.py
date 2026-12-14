import hashlib
import hmac
import secrets
from datetime import datetime, timedelta
from typing import Optional
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, Header, HTTPException, Request
from jose import JWTError, jwt
from pydantic import BaseModel
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.domain import (
    AuditLog,
    Certificate,
    LabSession,
    PaymentTransaction,
    PromoVoucher,
    LabTemplate,
    TrackInstructorAssignment,
    User,
    UserRole,
)

router = APIRouter(prefix="/billing", tags=["Billing & Monetization"])

PLAN_CATALOG = {
    "explorer": {
        "code": "explorer",
        "name": "Explorer (Free)",
        "billing_type": "free",
        "kes": 0,
        "usd": 0,
        "monthly_compute_minutes": 15,
        "highlights": [
            "Introductory theory modules & conceptual lessons across all 5 domains",
            "Interactive sandbox lab preview & knowledge-check quizzes",
            "Leaderboard XP & watermarked certificate preview",
        ],
    },
    "cert_unlock": {
        "code": "cert_unlock",
        "name": "Single Certificate Unlock",
        "billing_type": "one_time",
        "kes": 450,
        "usd": 4,
        "monthly_compute_minutes": 0,
        "highlights": [
            "Unlocks 1 earned Lab or Course Certificate permanently",
            "Official high-res PDF download issued by CyberRange Learning Center",
            "Permanent public /verify/{id} credential URL & LinkedIn badge",
        ],
    },
    "track_pass": {
        "code": "track_pass",
        "name": "Academic Track Pass (60 Days)",
        "billing_type": "one_time",
        "kes": 1800,
        "usd": 15,
        "monthly_compute_minutes": 900,
        "highlights": [
            "Complete access to all theory modules, quizzes & guided labs in 1 chosen track",
            "60-day full-track mastery window with automated practical grading",
            "All Lab & Master Course PDF Certificates unlocked for that track",
        ],
    },
    "pro_monthly": {
        "code": "pro_monthly",
        "name": "CyberRange Pro (Monthly)",
        "billing_type": "recurring_monthly",
        "kes": 2500,
        "usd": 20,
        "monthly_compute_minutes": 3600,
        "highlights": [
            "Unlimited access to all 5 Academic Tracks (Networking, Security, Automation, Cloud & AI/ML)",
            "Multi-node topologies, Troubleshooting & Capstone Labs",
            "Unlimited official PDF Certificates + automated rubric verification",
        ],
    },
    "pro_quarterly": {
        "code": "pro_quarterly",
        "name": "CyberRange Pro (3-Month Sprint)",
        "billing_type": "recurring_quarterly",
        "kes": 6500,
        "usd": 52,
        "monthly_compute_minutes": 3600,
        "highlights": [
            "Save 13% — 90 days of unrestricted access across all 5 Academic Tracks",
            "All Academic Tracks, Capstone Labs & Priority Container Queue",
            "Unlimited official PDF Certificates + priority sandbox queue",
        ],
    },
    "cohort_seat": {
        "code": "cohort_seat",
        "name": "University / Bootcamp Cohort Seat",
        "billing_type": "recurring_monthly",
        "kes": 1500,
        "usd": 12,
        "monthly_compute_minutes": 3600,
        "highlights": [
            "Full multi-domain curriculum access + scheduled cohort exam windows",
            "Dedicated Instructor Console grading & bulk verification",
            "Institutional credential badge & cohort analytics",
        ],
    },
}


def get_effective_tier(user: User) -> str:
    if user.role in (UserRole.ADMIN, UserRole.INSTRUCTOR):
        return "pro_monthly"
    tier = getattr(user, "plan_tier", "explorer") or "explorer"
    expires = getattr(user, "plan_expires_at", None)
    if tier not in ("explorer",) and expires and expires < datetime.utcnow():
        return "explorer"
    return tier


async def get_user_compute_usage(db: AsyncSession, user: User) -> dict:
    tier = get_effective_tier(user)
    base_quota = PLAN_CATALOG.get(tier, PLAN_CATALOG["explorer"])["monthly_compute_minutes"]
    bonus = int(getattr(user, "bonus_compute_minutes", 0) or 0)
    total_quota = base_quota + bonus

    month_start = datetime.utcnow().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    res = await db.execute(
        select(LabSession).where(
            LabSession.user_id == user.id,
            LabSession.started_at >= month_start,
        )
    )
    sessions = res.scalars().all()
    now = datetime.utcnow()
    used_mins = 0.0
    for s in sessions:
        end_t = s.terminated_at or now
        if s.started_at and end_t > s.started_at:
            used_mins += min((end_t - s.started_at).total_seconds() / 60.0, 240.0)

    used_rounded = round(used_mins, 1)
    remaining = max(0.0, round(total_quota - used_rounded, 1))
    return {
        "effective_tier": tier,
        "tier_name": PLAN_CATALOG.get(tier, PLAN_CATALOG["explorer"])["name"],
        "plan_expires_at": user.plan_expires_at.isoformat() if getattr(user, "plan_expires_at", None) else None,
        "unlocked_tracks": list(getattr(user, "unlocked_tracks", None) or []),
        "used_minutes": used_rounded,
        "quota_minutes": total_quota,
        "remaining_minutes": remaining,
        "is_unlimited": user.role in (UserRole.ADMIN, UserRole.INSTRUCTOR),
    }


class CheckoutInitRequest(BaseModel):
    product_code: str
    currency: str = "KES"  # KES or USD
    certificate_id: Optional[UUID] = None
    track_slug: Optional[str] = None
    voucher_code: Optional[str] = None


class VoucherValidateRequest(BaseModel):
    code: str
    product_code: str
    currency: str = "KES"
    track_slug: Optional[str] = None


async def _evaluate_voucher(
    db: AsyncSession,
    raw_code: Optional[str],
    product_code: str,
    currency: str,
    track_slug: Optional[str] = None,
) -> tuple[Optional[PromoVoucher], float, float, str]:
    product = PLAN_CATALOG.get(product_code)
    if not product or product_code == "explorer":
        raise HTTPException(status_code=400, detail="Invalid purchasable product selected.")

    curr = currency.upper() if currency else "KES"
    if curr not in ("KES", "USD"):
        curr = "KES"

    original_major = float(product["kes"] if curr == "KES" else product["usd"])
    if not raw_code or not raw_code.strip():
        return None, original_major, 0.0, ""

    norm_code = raw_code.strip().upper()
    voucher = (
        await db.execute(select(PromoVoucher).where(PromoVoucher.code == norm_code))
    ).scalar_one_or_none()

    if not voucher or not voucher.is_active:
        raise HTTPException(status_code=400, detail="Invalid or inactive promo voucher code.")

    if voucher.expires_at and voucher.expires_at < datetime.utcnow():
        raise HTTPException(status_code=400, detail="This promo voucher has expired.")

    if voucher.max_uses is not None and int(voucher.used_count or 0) >= int(voucher.max_uses):
        raise HTTPException(status_code=400, detail="This promo voucher has reached its redemption limit.")

    scope = (voucher.target_scope or "all").strip().lower()
    norm_track = (track_slug or "").strip().lower()
    plan_scopes = {"track_pass", "pro_monthly", "pro_quarterly", "cert_unlock"}

    if scope != "all":
        if scope in plan_scopes:
            if product_code != scope:
                raise HTTPException(
                    status_code=400,
                    detail=f"Voucher {norm_code} applies only to {PLAN_CATALOG[scope]['name']}.",
                )
        else:
            # Specific track scope (e.g. 'networking', 'cybersecurity', 'automation', 'cloud', 'ai_ml')
            if product_code != "track_pass" or norm_track != scope:
                raise HTTPException(
                    status_code=400,
                    detail=f"Voucher {norm_code} applies only to the {scope.replace('_', ' ').title()} Track Pass.",
                )

    if voucher.discount_type == "percent":
        pct = max(0, min(100, int(voucher.percent_off or 0)))
        discount_major = round(original_major * (pct / 100.0), 2)
        label = f"{pct}% OFF"
    else:
        fixed_val = float(voucher.fixed_amount_kes if curr == "KES" else voucher.fixed_amount_usd)
        discount_major = min(original_major, max(0.0, fixed_val))
        label = f"KES {int(discount_major):,} OFF" if curr == "KES" else f"${discount_major:g} OFF"

    return voucher, original_major, discount_major, label


async def _fulfill_transaction(db: AsyncSession, tx: PaymentTransaction, gateway_payload: dict) -> None:
    if tx.status == "success":
        return
    tx.status = "success"
    tx.paid_at = datetime.utcnow()
    tx.gateway_response = gateway_payload

    user = (await db.execute(select(User).where(User.id == tx.user_id))).scalar_one_or_none()
    if not user:
        return

    now = datetime.utcnow()
    if tx.product_code == "cert_unlock" and tx.target_certificate_id:
        await db.execute(
            update(Certificate)
            .where(Certificate.id == tx.target_certificate_id, Certificate.user_id == user.id)
            .values(is_unlocked=True)
        )
    elif tx.product_code == "track_pass":
        tracks = list(user.unlocked_tracks or [])
        if tx.target_track_slug and tx.target_track_slug not in tracks:
            tracks.append(tx.target_track_slug)
        user.unlocked_tracks = tracks
        if user.plan_tier == "explorer":
            user.plan_tier = "track_pass"
        base_exp = user.plan_expires_at if (user.plan_expires_at and user.plan_expires_at > now) else now
        user.plan_expires_at = base_exp + timedelta(days=60)
        user.bonus_compute_minutes = int(user.bonus_compute_minutes or 0) + 900
        # Unlock certificates in this track
        stmt = update(Certificate).where(Certificate.user_id == user.id)
        if tx.target_track_slug:
            stmt = stmt.where(Certificate.category == tx.target_track_slug)
        await db.execute(stmt.values(is_unlocked=True))
    elif tx.product_code in ("pro_monthly", "pro_quarterly", "cohort_seat"):
        days = 90 if tx.product_code == "pro_quarterly" else 30
        user.plan_tier = tx.product_code
        base_exp = user.plan_expires_at if (user.plan_expires_at and user.plan_expires_at > now) else now
        user.plan_expires_at = base_exp + timedelta(days=days)
        # Unlock all user certificates under Pro/Cohort
        await db.execute(
            update(Certificate).where(Certificate.user_id == user.id).values(is_unlocked=True)
        )

    if getattr(tx, "voucher_code", None):
        v_obj = (
            await db.execute(select(PromoVoucher).where(PromoVoucher.code == tx.voucher_code))
        ).scalar_one_or_none()
        if v_obj:
            v_obj.used_count = int(v_obj.used_count or 0) + 1

    db.add(
        AuditLog(
            user_id=user.id,
            action="BILLING_PAYMENT_CONFIRMED",
            resource=f"tx:{tx.reference}",
            metadata_json={
                "product_code": tx.product_code,
                "currency": tx.currency,
                "amount_minor": tx.amount_minor,
                "voucher_code": getattr(tx, "voucher_code", None),
                "discount_minor": getattr(tx, "discount_minor", 0),
            },
        )
    )




async def user_has_curriculum_access(
    db: AsyncSession,
    user: User,
    track_slug: str | None = "networking",
    course_slug: str | None = None,
) -> bool:
    if user.role in (UserRole.ADMIN, UserRole.INSTRUCTOR):
        return True
    tier = get_effective_tier(user)
    if tier in ("pro_monthly", "pro_quarterly", "cohort_seat"):
        return True
    unlocked = {str(t).strip().lower() for t in (getattr(user, "unlocked_tracks", None) or [])}
    if track_slug and track_slug.strip().lower() in unlocked:
        return True
    if "all" in unlocked:
        return True
    from app.models.domain import StudentCourseEnrollment, AcademyCourse
    if course_slug:
        enr = (
            await db.execute(
                select(StudentCourseEnrollment).where(
                    StudentCourseEnrollment.user_id == user.id,
                    StudentCourseEnrollment.course_slug == course_slug,
                )
            )
        ).scalar_one_or_none()
        if enr:
            return True
    if track_slug:
        # Check if user is enrolled in any course belonging to this track
        enr_track = (
            await db.execute(
                select(StudentCourseEnrollment)
                .join(AcademyCourse, AcademyCourse.slug == StudentCourseEnrollment.course_slug)
                .where(
                    StudentCourseEnrollment.user_id == user.id,
                    AcademyCourse.track_slug == track_slug.strip().lower(),
                )
            )
        ).scalars().first()
        if enr_track:
            return True
    return False


@router.get("/entitlement")
async def get_billing_entitlement(
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    from app.models.domain import StudentCourseEnrollment
    usage = await get_user_compute_usage(db, user)
    enrs = (
        await db.execute(
            select(StudentCourseEnrollment.course_slug).where(StudentCourseEnrollment.user_id == user.id)
        )
    ).scalars().all()
    tier = usage["effective_tier"]
    is_global_pro = usage["is_unlimited"] or tier in ("pro_monthly", "pro_quarterly", "cohort_seat")
    return {
        **usage,
        "enrolled_courses": list(enrs),
        "has_global_curriculum_access": is_global_pro,
    }


@router.get("/plans")
async def list_billing_plans(
    db: AsyncSession = Depends(get_db),
    authorization: Optional[str] = Header(default=None),
):
    entitlement = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1].strip()
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
            user_id = payload.get("sub")
            if user_id:
                user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
                if user and getattr(user, "is_active", True):
                    entitlement = await get_user_compute_usage(db, user)
        except JWTError:
            entitlement = None

    return {
        "plans": list(PLAN_CATALOG.values()),
        "entitlement": entitlement,
        "paystack_configured": bool(settings.PAYSTACK_SECRET_KEY),
    }


@router.post("/vouchers/validate")
async def validate_promo_voucher(
    payload: VoucherValidateRequest,
    db: AsyncSession = Depends(get_db),
):
    curr = payload.currency.upper() if payload.currency else "KES"
    if curr not in ("KES", "USD"):
        curr = "KES"
    voucher, original_major, discount_major, label = await _evaluate_voucher(
        db, payload.code, payload.product_code, curr, payload.track_slug
    )
    if not voucher:
        raise HTTPException(status_code=400, detail="Enter a promo voucher code.")
    final_major = max(0.0, round(original_major - discount_major, 2))
    return {
        "valid": True,
        "code": voucher.code,
        "description": voucher.description,
        "target_scope": voucher.target_scope,
        "discount_type": voucher.discount_type,
        "discount_label": label,
        "currency": curr,
        "original_major": original_major,
        "discount_major": discount_major,
        "final_major": final_major,
    }


@router.post("/initialize")
async def initialize_checkout(
    payload: CheckoutInitRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    product = PLAN_CATALOG.get(payload.product_code)
    if not product or payload.product_code == "explorer":
        raise HTTPException(status_code=400, detail="Invalid purchasable product selected.")

    curr = payload.currency.upper()
    if curr not in ("KES", "USD"):
        curr = "KES"

    voucher, original_major, discount_major, discount_label = await _evaluate_voucher(
        db, payload.voucher_code, payload.product_code, curr, payload.track_slug
    )
    final_major = max(0.0, round(original_major - discount_major, 2))
    amount_minor = int(round(final_major * 100))
    discount_minor = int(round(discount_major * 100))
    reference = f"CR-{datetime.utcnow().strftime('%Y%m%d')}-{secrets.token_hex(5).upper()}"

    attributed_instructor_id = None
    if payload.certificate_id:
        cert_obj = (await db.execute(select(Certificate).where(Certificate.id == payload.certificate_id))).scalar_one_or_none()
        if cert_obj and cert_obj.lab_template_id:
            tpl_obj = (await db.execute(select(LabTemplate).where(LabTemplate.id == cert_obj.lab_template_id))).scalar_one_or_none()
            if tpl_obj and tpl_obj.instructor_id:
                attributed_instructor_id = tpl_obj.instructor_id
        if not attributed_instructor_id and cert_obj and cert_obj.category:
            tia = (await db.execute(select(TrackInstructorAssignment).where(TrackInstructorAssignment.track_slug == cert_obj.category))).scalars().first()
            if tia:
                attributed_instructor_id = tia.instructor_id
    elif payload.track_slug:
        tia = (await db.execute(select(TrackInstructorAssignment).where(TrackInstructorAssignment.track_slug == payload.track_slug))).scalars().first()
        if tia:
            attributed_instructor_id = tia.instructor_id

    tx = PaymentTransaction(
        reference=reference,
        user_id=user.id,
        product_code=payload.product_code,
        currency=curr,
        amount_minor=amount_minor,
        target_certificate_id=payload.certificate_id,
        target_track_slug=payload.track_slug,
        instructor_id=attributed_instructor_id,
        voucher_code=voucher.code if voucher else None,
        discount_minor=discount_minor,
        status="pending",
    )
    db.add(tx)
    await db.commit()

    origin = request.headers.get("origin") or settings.FRONTEND_PUBLIC_URL
    callback_url = f"{origin}/pricing?reference={reference}"

    # 100% Free Voucher Instant Activation (no Paystack gateway charge needed when total is 0)
    if amount_minor == 0 and voucher:
        await _fulfill_transaction(
            db,
            tx,
            {
                "mode": "voucher_100_percent_activation",
                "voucher_code": voucher.code,
                "discount_label": discount_label,
            },
        )
        await db.commit()
        return {
            "mode": "voucher_free_instant",
            "reference": reference,
            "authorization_url": callback_url,
            "message": f"{product['name']} activated immediately with promo voucher {voucher.code} ({discount_label})!",
        }

    # Live Paystack Checkout when secret key is configured
    if settings.PAYSTACK_SECRET_KEY:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(
                "https://api.paystack.co/transaction/initialize",
                headers={
                    "Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY}",
                    "Content-Type": "application/json",
                },
                json={
                    "email": user.email,
                    "amount": amount_minor,
                    "currency": curr,
                    "reference": reference,
                    "callback_url": callback_url,
                    "metadata": {
                        "user_id": str(user.id),
                        "product_code": payload.product_code,
                        "certificate_id": str(payload.certificate_id) if payload.certificate_id else None,
                        "track_slug": payload.track_slug,
                        "voucher_code": voucher.code if voucher else None,
                        "discount_minor": discount_minor,
                    },
                },
            )
            data = resp.json()
            if not resp.is_success or not data.get("status"):
                raise HTTPException(status_code=502, detail=data.get("message", "Paystack initialization failed."))
            return {
                "mode": "live_paystack",
                "reference": reference,
                "authorization_url": data["data"]["authorization_url"],
            }

    # Sandbox / Instant Activation Mode when PAYSTACK_SECRET_KEY is not yet set in .env
    await _fulfill_transaction(db, tx, {"mode": "sandbox_instant_activation", "note": "PAYSTACK_SECRET_KEY not set"})
    await db.commit()
    return {
        "mode": "sandbox_instant",
        "reference": reference,
        "authorization_url": callback_url,
        "message": f"{product['name']} activated immediately (Sandbox mode — add PAYSTACK_SECRET_KEY in .env for live M-Pesa/Card checkout).",
    }


@router.get("/verify/{reference}")
async def verify_payment_reference(
    reference: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    tx = (
        await db.execute(
            select(PaymentTransaction).where(
                PaymentTransaction.reference == reference,
                PaymentTransaction.user_id == user.id,
            )
        )
    ).scalar_one_or_none()
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction reference not found.")

    if tx.status == "success":
        return {"status": "success", "product_code": tx.product_code, "reference": tx.reference}

    if settings.PAYSTACK_SECRET_KEY:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(
                f"https://api.paystack.co/transaction/verify/{reference}",
                headers={"Authorization": f"Bearer {settings.PAYSTACK_SECRET_KEY}"},
            )
            body = resp.json()
            if resp.is_success and body.get("data", {}).get("status") == "success":
                await _fulfill_transaction(db, tx, body.get("data", {}))
                await db.commit()
                return {"status": "success", "product_code": tx.product_code, "reference": tx.reference}

    return {"status": tx.status, "product_code": tx.product_code, "reference": tx.reference}


@router.post("/webhook")
async def paystack_webhook(
    request: Request,
    x_paystack_signature: Optional[str] = Header(default=None),
    db: AsyncSession = Depends(get_db),
):
    raw_body = await request.body()
    if settings.PAYSTACK_SECRET_KEY:
        computed = hmac.new(
            settings.PAYSTACK_SECRET_KEY.encode("utf-8"),
            raw_body,
            hashlib.sha512,
        ).hexdigest()
        if not x_paystack_signature or not hmac.compare_digest(computed, x_paystack_signature):
            raise HTTPException(status_code=401, detail="Invalid Paystack webhook signature.")

    event = await request.json()
    if event.get("event") == "charge.success":
        ref = event.get("data", {}).get("reference")
        if ref:
            tx = (await db.execute(select(PaymentTransaction).where(PaymentTransaction.reference == ref))).scalar_one_or_none()
            if tx:
                await _fulfill_transaction(db, tx, event.get("data", {}))
                await db.commit()
    return {"received": True}
