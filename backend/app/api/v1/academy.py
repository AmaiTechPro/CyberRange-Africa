from datetime import date, datetime, timedelta
import uuid
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.db.session import get_db
from app.models.domain import (
    User, UserRole, CourseModule, ModuleProgress, LabTemplate,
    LabSession, SessionStatus, Badge, UserBadge, DailyStreak,
    LabAssignment, Certificate, CourseInstructorAssignment, StudentCourseEnrollment,
    AcademicTrack, AcademyCourse, TrackInstructorAssignment
)

router = APIRouter(prefix="/academy", tags=["ccna-academy"])


async def touch_user_streak(db: AsyncSession, user_id) -> DailyStreak:
    today_str = date.today().isoformat()
    yesterday_str = (date.today() - timedelta(days=1)).isoformat()
    streak = (await db.execute(select(DailyStreak).where(DailyStreak.user_id == user_id))).scalars().first()
    if not streak:
        streak = DailyStreak(user_id=user_id, current_streak=1, longest_streak=1, last_activity_date=today_str)
        db.add(streak)
        await db.flush()
        return streak
    if streak.last_activity_date == today_str:
        return streak
    if streak.last_activity_date == yesterday_str:
        streak.current_streak += 1
        streak.longest_streak = max(streak.longest_streak, streak.current_streak)
    else:
        streak.current_streak = 1
    streak.last_activity_date = today_str
    return streak


async def award_badge_if_missing(db: AsyncSession, user_id, badge_code: str):
    badge = (await db.execute(select(Badge).where(Badge.code == badge_code))).scalars().first()
    if not badge:
        return
    exists = (await db.execute(select(UserBadge).where(UserBadge.user_id == user_id, UserBadge.badge_id == badge.id))).scalars().first()
    if not exists:
        db.add(UserBadge(user_id=user_id, badge_id=badge.id))


async def compute_user_readiness(db: AsyncSession, user: User) -> dict:
    mods = (await db.execute(select(CourseModule).order_by(CourseModule.module_number))).scalars().all()
    prog_map = {p.module_id: p for p in (await db.execute(select(ModuleProgress).where(ModuleProgress.user_id == user.id))).scalars().all()}
    all_labs = (await db.execute(select(LabTemplate).where(LabTemplate.is_published == True))).scalars().all()
    completed_ids = {
        s.template_id for s in (
            await db.execute(select(LabSession).where(LabSession.user_id == user.id, LabSession.status == SessionStatus.COMPLETED))
        ).scalars().all()
    }

    guided_labs = [l for l in all_labs if (l.topology_spec or {}).get("lab_type") != "troubleshooting" and l.slug != "ccna-final-enterprise-capstone"]
    ts_labs = [l for l in all_labs if (l.topology_spec or {}).get("lab_type") == "troubleshooting"]
    cap_lab = next((l for l in all_labs if l.slug == "ccna-final-enterprise-capstone"), None)

    modules_passed = sum(1 for m in mods if prog_map.get(m.id) and prog_map[m.id].quiz_passed)
    quiz_scores = [prog_map[m.id].quiz_score for m in mods if prog_map.get(m.id) and prog_map[m.id].quiz_score > 0]
    avg_quiz = round(sum(quiz_scores) / len(quiz_scores), 1) if quiz_scores else 0.0

    guided_done = sum(1 for l in guided_labs if l.id in completed_ids)
    ts_done = sum(1 for l in ts_labs if l.id in completed_ids)
    cap_done = bool(cap_lab and cap_lab.id in completed_ids)

    readiness = round(
        0.25 * ((modules_passed / max(1, len(mods))) * 100)
        + 0.35 * ((guided_done / max(1, len(guided_labs))) * 100)
        + 0.20 * avg_quiz
        + 0.15 * ((ts_done / max(1, len(ts_labs))) * 100)
        + 0.05 * (100.0 if cap_done else 0.0)
    )

    return {
        "readiness_pct": min(100, readiness),
        "modules_passed": modules_passed,
        "total_modules": len(mods),
        "guided_labs_completed": guided_done,
        "total_guided_labs": len(guided_labs),
        "troubleshooting_completed": ts_done,
        "total_troubleshooting": len(ts_labs),
        "avg_quiz_score": avg_quiz,
        "capstone_completed": cap_done,
    }


@router.get("/overview")
async def get_academy_overview(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    streak = await touch_user_streak(db, user.id)
    await db.commit()

    mods = (await db.execute(select(CourseModule).order_by(CourseModule.module_number))).scalars().all()
    prog_map = {p.module_id: p for p in (await db.execute(select(ModuleProgress).where(ModuleProgress.user_id == user.id))).scalars().all()}
    all_labs = (await db.execute(select(LabTemplate).where(LabTemplate.is_published == True))).scalars().all()
    completed_ids = {
        s.template_id for s in (
            await db.execute(select(LabSession).where(LabSession.user_id == user.id, LabSession.status == SessionStatus.COMPLETED))
        ).scalars().all()
    }

    ts_labs = sorted([l for l in all_labs if (l.topology_spec or {}).get("lab_type") == "troubleshooting"], key=lambda x: x.slug)
    daily_lab = ts_labs[date.today().toordinal() % len(ts_labs)] if ts_labs else None

    badges_res = await db.execute(
        select(Badge, UserBadge.awarded_at).join(UserBadge, UserBadge.badge_id == Badge.id).where(UserBadge.user_id == user.id)
    )
    earned_badges = [{"code": b.code, "name": b.name, "description": b.description, "awarded_at": aw.isoformat()} for b, aw in badges_res.all()]

    assignments = [
        {"id": str(a.id), "lab_slug": a.lab_slug, "lab_title": a.lab_title, "due_note": a.due_note}
        for a in (await db.execute(select(LabAssignment).where(LabAssignment.student_id == user.id).order_by(desc(LabAssignment.created_at)))).scalars().all()
    ]

    module_cards = []
    for m in mods:
        mp = prog_map.get(m.id)
        mod_labs = [l for l in all_labs if (l.topology_spec or {}).get("module_number") == m.module_number]
        module_cards.append({
            "module_number": m.module_number,
            "slug": m.slug,
            "title": m.title,
            "summary": m.summary,
            "topics": m.topics_json,
            "visual_diagram_type": m.visual_diagram_type,
            "learn_completed": mp.learn_completed if mp else False,
            "watch_completed": mp.watch_completed if mp else False,
            "quiz_score": mp.quiz_score if mp else 0,
            "quiz_passed": mp.quiz_passed if mp else False,
            "labs_completed": sum(1 for l in mod_labs if l.id in completed_ids),
            "labs_total": len(mod_labs),
            "xp_reward": m.xp_reward,
        })

    readiness = await compute_user_readiness(db, user)
    level = (user.xp_points // 500) + 1
    return {
        "student": {
            "full_name": user.full_name,
            "xp_points": user.xp_points,
            "level": level,
            "current_streak": streak.current_streak,
            "longest_streak": streak.longest_streak,
        },
        "readiness": readiness,
        "daily_challenge": {
            "slug": daily_lab.slug,
            "title": daily_lab.title,
            "description": daily_lab.description,
            "difficulty": daily_lab.difficulty,
            "completed": daily_lab.id in completed_ids,
            "xp_bonus": 150,
        } if daily_lab else None,
        "badges": earned_badges,
        "assignments": assignments,
        "modules": module_cards,
    }


@router.get("/modules/{module_number}")
async def get_module_detail(module_number: int, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    from app.api.v1.billing import user_has_curriculum_access
    if module_number > 2:
        has_access = await user_has_curriculum_access(
            db, user, track_slug="networking", course_slug="ccna-200-301"
        )
        if not has_access:
            raise HTTPException(
                status_code=402,
                detail="Explorer preview covers Modules 1–2. Upgrade to Track Pass, CyberRange Pro, or redeem a Nexus Pro Solutions pass to unlock the full curriculum.",
            )
    mod = (await db.execute(select(CourseModule).where(CourseModule.module_number == module_number))).scalars().first()
    if not mod:
        raise HTTPException(status_code=404, detail="Module not found")
    mp = (await db.execute(select(ModuleProgress).where(ModuleProgress.user_id == user.id, ModuleProgress.module_id == mod.id))).scalars().first()
    all_labs = (await db.execute(select(LabTemplate).where(LabTemplate.is_published == True))).scalars().all()
    completed_ids = {
        s.template_id for s in (
            await db.execute(select(LabSession).where(LabSession.user_id == user.id, LabSession.status == SessionStatus.COMPLETED))
        ).scalars().all()
    }
    mod_labs = [
        {"id": str(l.id), "slug": l.slug, "title": l.title, "description": l.description, "difficulty": l.difficulty, "completed": l.id in completed_ids}
        for l in all_labs if (l.topology_spec or {}).get("module_number") == module_number
    ]
    ts_all = [l for l in all_labs if (l.topology_spec or {}).get("lab_type") == "troubleshooting"]
    ts_idx = (module_number - 1) % max(1, len(ts_all))
    related_ts = [
        {"id": str(l.id), "slug": l.slug, "title": l.title, "description": l.description, "difficulty": l.difficulty, "completed": l.id in completed_ids}
        for l in ts_all[ts_idx : ts_idx + 2]
    ]
    return {
        "module_number": mod.module_number,
        "slug": mod.slug,
        "title": mod.title,
        "summary": mod.summary,
        "topics": mod.topics_json,
        "learn_content_md": mod.learn_content_md,
        "visual_diagram_type": mod.visual_diagram_type,
        "watch_walkthrough": mod.watch_walkthrough_json,
        "quiz_questions": [{"index": i, "q": q["q"], "options": q["options"]} for i, q in enumerate(mod.quiz_questions_json or [])],
        "passing_score": mod.passing_score,
        "xp_reward": mod.xp_reward,
        "progress": {
            "learn_completed": mp.learn_completed if mp else False,
            "watch_completed": mp.watch_completed if mp else False,
            "quiz_score": mp.quiz_score if mp else 0,
            "quiz_passed": mp.quiz_passed if mp else False,
        },
        "labs": mod_labs,
        "troubleshooting_labs": related_ts,
    }


class StageCompletePayload(BaseModel):
    stage: str


@router.post("/modules/{module_number}/stage")
async def complete_module_stage(module_number: int, payload: StageCompletePayload, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    mod = (await db.execute(select(CourseModule).where(CourseModule.module_number == module_number))).scalars().first()
    if not mod:
        raise HTTPException(status_code=404, detail="Module not found")
    mp = (await db.execute(select(ModuleProgress).where(ModuleProgress.user_id == user.id, ModuleProgress.module_id == mod.id))).scalars().first()
    if not mp:
        mp = ModuleProgress(user_id=user.id, module_id=mod.id)
        db.add(mp)
    xp_earned = 0
    if payload.stage == "learn" and not mp.learn_completed:
        mp.learn_completed = True
        xp_earned = 50
    elif payload.stage == "watch" and not mp.watch_completed:
        mp.watch_completed = True
        xp_earned = 50
    mp.updated_at = datetime.utcnow()
    user.xp_points += xp_earned
    await touch_user_streak(db, user.id)
    await db.commit()
    return {"status": "ok", "xp_earned": xp_earned, "total_xp": user.xp_points}


class QuizSubmitPayload(BaseModel):
    answers: list[int]


@router.post("/modules/{module_number}/quiz")
async def submit_module_quiz(module_number: int, payload: QuizSubmitPayload, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    mod = (await db.execute(select(CourseModule).where(CourseModule.module_number == module_number))).scalars().first()
    if not mod:
        raise HTTPException(status_code=404, detail="Module not found")
    questions = mod.quiz_questions_json or []
    correct = 0
    breakdown = []
    for idx, q in enumerate(questions):
        chosen = payload.answers[idx] if idx < len(payload.answers) else -1
        is_right = chosen == q["answer"]
        if is_right:
            correct += 1
        breakdown.append({"is_correct": is_right, "rationale": q.get("rationale", "")})
    score_pct = round((correct / max(1, len(questions))) * 100)
    passed = score_pct >= mod.passing_score
    mp = (await db.execute(select(ModuleProgress).where(ModuleProgress.user_id == user.id, ModuleProgress.module_id == mod.id))).scalars().first()
    if not mp:
        mp = ModuleProgress(user_id=user.id, module_id=mod.id)
        db.add(mp)
    first_pass = passed and not mp.quiz_passed
    mp.quiz_score = max(mp.quiz_score, score_pct)
    if passed:
        mp.quiz_passed = True
    mp.updated_at = datetime.utcnow()
    xp_earned = mod.xp_reward if first_pass else (25 if passed else 0)
    user.xp_points += xp_earned
    badge_map = {1: "CCNA_INITIATE", 2: "SUBNET_SNIPER", 3: "IOS_NINJA", 5: "VLAN_ARCHITECT", 8: "STP_GUARDIAN", 11: "OSPF_NEIGHBOR", 14: "NAT_GATEKEEPER"}
    if passed and module_number in badge_map:
        await award_badge_if_missing(db, user.id, badge_map[module_number])
    await touch_user_streak(db, user.id)
    await db.commit()
    return {"score": score_pct, "passed": passed, "xp_earned": xp_earned, "breakdown": breakdown}


@router.get("/troubleshooting")
async def list_troubleshooting_labs(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    from app.api.v1.billing import user_has_curriculum_access
    if not await user_has_curriculum_access(db, user, track_slug="networking", course_slug="ccna-200-301"):
        raise HTTPException(status_code=402, detail="Troubleshooting NOC tickets require Track Pass, CyberRange Pro, or a Nexus Pro Solutions enrolment.")
    all_labs = (await db.execute(select(LabTemplate).where(LabTemplate.is_published == True).order_by(LabTemplate.slug))).scalars().all()
    completed_ids = {
        s.template_id for s in (
            await db.execute(select(LabSession).where(LabSession.user_id == user.id, LabSession.status == SessionStatus.COMPLETED))
        ).scalars().all()
    }
    tickets = [
        {"id": str(l.id), "slug": l.slug, "title": l.title, "description": l.description, "difficulty": l.difficulty, "completed": l.id in completed_ids}
        for l in all_labs if (l.topology_spec or {}).get("lab_type") == "troubleshooting"
    ]
    return {"total": len(tickets), "completed": sum(1 for t in tickets if t["completed"]), "tickets": tickets}


@router.get("/capstone")
async def get_enterprise_capstone(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    from app.api.v1.billing import user_has_curriculum_access
    if not await user_has_curriculum_access(db, user, track_slug="networking", course_slug="ccna-200-301"):
        raise HTTPException(status_code=402, detail="Enterprise Capstone verification requires Track Pass, CyberRange Pro, or a Nexus Pro Solutions enrolment.")
    cap = (await db.execute(select(LabTemplate).where(LabTemplate.slug == "ccna-final-enterprise-capstone"))).scalars().first()
    if not cap:
        raise HTTPException(status_code=404, detail="Capstone not found")
    done = (await db.execute(select(LabSession).where(LabSession.user_id == user.id, LabSession.template_id == cap.id, LabSession.status == SessionStatus.COMPLETED))).scalars().first()
    return {"id": str(cap.id), "slug": cap.slug, "title": cap.title, "description": cap.description, "instructions_md": cap.instructions_md, "max_points": cap.max_points, "completed": bool(done)}


@router.get("/leaderboard")
async def get_academy_leaderboard(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    users = (await db.execute(select(User).where(User.is_active == True).order_by(desc(User.xp_points)).limit(25))).scalars().all()
    streaks = {s.user_id: s for s in (await db.execute(select(DailyStreak))).scalars().all()}
    certs = (await db.execute(select(Certificate))).scalars().all()
    cert_counts = {}
    for c in certs:
        cert_counts[c.user_id] = cert_counts.get(c.user_id, 0) + 1
    board = [
        {
            "rank": idx,
            "user_id": str(u.id),
            "full_name": u.full_name,
            "country": u.country,
            "xp_points": u.xp_points,
            "level": (u.xp_points // 500) + 1,
            "streak": streaks[u.id].current_streak if u.id in streaks else 0,
            "certificates": cert_counts.get(u.id, 0),
            "is_me": u.id == user.id,
        }
        for idx, u in enumerate(users, start=1)
    ]
    return {"leaderboard": board}


@router.get("/instructor/cohort")
async def get_instructor_cohort(db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role not in (UserRole.INSTRUCTOR, UserRole.ADMIN):
        raise HTTPException(status_code=403, detail="Instructor or Admin privileges required")
    students = (await db.execute(select(User).where(User.role == UserRole.STUDENT).order_by(desc(User.xp_points)))).scalars().all()
    all_labs = (await db.execute(select(LabTemplate).where(LabTemplate.is_published == True).order_by(LabTemplate.title))).scalars().all()
    all_mods = (await db.execute(select(CourseModule).order_by(CourseModule.module_number))).scalars().all()
    rows = []
    for s in students:
        r = await compute_user_readiness(db, s)
        rows.append({"id": str(s.id), "full_name": s.full_name, "email": s.email, "xp_points": s.xp_points, "level": (s.xp_points // 500) + 1, **r})
    return {
        "students": rows,
        "labs": [{"slug": l.slug, "title": l.title} for l in all_labs],
        "modules": [{"module_number": m.module_number, "title": m.title} for m in all_mods],
    }


class AssignLabPayload(BaseModel):
    student_id: str
    lab_slug: str
    due_note: str = "Assigned CCNA Practical"


@router.post("/instructor/assign")
async def instructor_assign_lab(payload: AssignLabPayload, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role not in (UserRole.INSTRUCTOR, UserRole.ADMIN):
        raise HTTPException(status_code=403, detail="Instructor or Admin privileges required")
    lab = (await db.execute(select(LabTemplate).where(LabTemplate.slug == payload.lab_slug))).scalars().first()
    if not lab:
        raise HTTPException(status_code=404, detail="Lab not found")
    db.add(LabAssignment(student_id=uuid.UUID(payload.student_id), assigned_by=user.id, lab_slug=lab.slug, lab_title=lab.title, due_note=payload.due_note))
    await db.commit()
    return {"status": "assigned"}


class CustomExamQuestionPayload(BaseModel):
    module_number: int
    question: str
    options: list[str]
    answer_index: int
    rationale: str = "Instructor custom assessment item."


@router.post("/instructor/custom-exam")
async def instructor_add_exam_question(payload: CustomExamQuestionPayload, db: AsyncSession = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role not in (UserRole.INSTRUCTOR, UserRole.ADMIN):
        raise HTTPException(status_code=403, detail="Instructor or Admin privileges required")
    mod = (await db.execute(select(CourseModule).where(CourseModule.module_number == payload.module_number))).scalars().first()
    if not mod:
        raise HTTPException(status_code=404, detail="Module not found")
    qs = list(mod.quiz_questions_json or [])
    qs.append({"q": payload.question, "options": payload.options, "answer": payload.answer_index, "rationale": payload.rationale})
    mod.quiz_questions_json = qs
    await db.commit()
    return {"status": "added"}


class CourseInstructorSelectPayload(BaseModel):
    instructor_id: uuid.UUID


@router.get("/courses/{course_slug}/instructors")
async def list_course_instructors(
    course_slug: str,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    assigns = (
        await db.execute(
            select(CourseInstructorAssignment)
            .where(CourseInstructorAssignment.course_slug == course_slug)
            .order_by(CourseInstructorAssignment.is_default.desc(), CourseInstructorAssignment.created_at.asc())
        )
    ).scalars().all()

    instructors = []
    seen_ids = set()
    for a in assigns:
        inst = (await db.execute(select(User).where(User.id == a.instructor_id))).scalar_one_or_none()
        if inst and inst.is_active and str(inst.id) not in seen_ids:
            seen_ids.add(str(inst.id))
            instructors.append({
                "id": str(inst.id),
                "full_name": inst.full_name,
                "email": inst.email,
                "bio": inst.instructor_bio or "CCNA & Enterprise Networking Lead Instructor",
                "is_default": a.is_default,
            })

    # Always ensure Brian David Amai (or primary platform Admin) is available as default if none assigned
    if not instructors:
        lead = (
            await db.execute(
                select(User)
                .where(User.role == UserRole.ADMIN, User.is_active.is_(True))
                .order_by(User.created_at.asc())
            )
        ).scalars().first()
        if lead:
            instructors.append({
                "id": str(lead.id),
                "full_name": lead.full_name,
                "email": lead.email,
                "bio": lead.instructor_bio or "Lead Network Architect & Academic Director",
                "is_default": True,
            })

    enr = (
        await db.execute(
            select(StudentCourseEnrollment).where(
                StudentCourseEnrollment.user_id == user.id,
                StudentCourseEnrollment.course_slug == course_slug,
            )
        )
    ).scalar_one_or_none()

    selected_id = str(enr.instructor_id) if enr else (instructors[0]["id"] if instructors else None)
    return {
        "course_slug": course_slug,
        "selected_instructor_id": selected_id,
        "instructors": instructors,
    }


@router.post("/courses/{course_slug}/enroll")
async def select_course_instructor(
    course_slug: str,
    payload: CourseInstructorSelectPayload,
    db: AsyncSession = Depends(get_db),
    user: User = Depends(get_current_user),
):
    inst = (await db.execute(select(User).where(User.id == payload.instructor_id))).scalar_one_or_none()
    if not inst or not inst.is_active:
        raise HTTPException(status_code=404, detail="Selected instructor not found")
    is_valid_instructor = (
        inst.role == UserRole.ADMIN
        or (inst.role == UserRole.INSTRUCTOR and getattr(inst, "instructor_status", "none") == "approved")
    )
    if not is_valid_instructor:
        raise HTTPException(status_code=400, detail="Selected user is not an approved instructor")

    enr = (
        await db.execute(
            select(StudentCourseEnrollment).where(
                StudentCourseEnrollment.user_id == user.id,
                StudentCourseEnrollment.course_slug == course_slug,
            )
        )
    ).scalar_one_or_none()
    if enr:
        enr.instructor_id = inst.id
    else:
        db.add(
            StudentCourseEnrollment(
                user_id=user.id,
                course_slug=course_slug,
                instructor_id=inst.id,
            )
        )
    await db.commit()
    return {"status": "enrolled", "course_slug": course_slug, "instructor_id": str(inst.id), "instructor_name": inst.full_name}


@router.get("/tracks")
async def list_public_tracks_and_courses(db: AsyncSession = Depends(get_db)):
    tracks = (
        await db.execute(
            select(AcademicTrack)
            .where(AcademicTrack.is_active.is_(True))
            .order_by(AcademicTrack.display_order.asc(), AcademicTrack.created_at.asc())
        )
    ).scalars().all()
    courses = (
        await db.execute(
            select(AcademyCourse)
            .where(AcademyCourse.is_active.is_(True))
            .order_by(AcademyCourse.created_at.asc())
        )
    ).scalars().all()
    all_modules = (await db.execute(select(CourseModule))).scalars().all()
    published_labs = (
        await db.execute(select(LabTemplate).where(LabTemplate.is_published.is_(True)))
    ).scalars().all()
    track_assigns = (await db.execute(select(TrackInstructorAssignment))).scalars().all()
    users = (await db.execute(select(User).where(User.is_active.is_(True)))).scalars().all()
    user_map = {u.id: u for u in users}

    def count_course_modules(course_slug: str) -> int:
        has_course_col = any(hasattr(m, "course_slug") for m in all_modules)
        if has_course_col:
            matched = [m for m in all_modules if getattr(m, "course_slug", None) == course_slug]
            if matched:
                return len(matched)
        if "ccna" in course_slug.lower():
            return len(all_modules)
        return 0

    def count_course_labs(course_slug: str, track_slug: str) -> int:
        has_course_col = any(hasattr(l, "course_slug") for l in published_labs)
        if has_course_col:
            matched = [l for l in published_labs if getattr(l, "course_slug", None) == course_slug]
            if matched:
                return len(matched)
        if "ccna" in course_slug.lower():
            return len(published_labs)
        cat_matches = [
            l for l in published_labs
            if track_slug.split("-")[0] in (l.category.value if hasattr(l.category, "value") else str(l.category)).lower()
        ]
        return len(cat_matches)

    result = []
    for t in tracks:
        t_courses = [
            {
                "id": str(c.id),
                "slug": c.slug,
                "track_slug": c.track_slug,
                "title": c.title,
                "code": c.code,
                "description": c.description,
                "route_path": c.route_path,
                "module_count": count_course_modules(c.slug),
                "lab_count": count_course_labs(c.slug, t.slug),
            }
            for c in courses
            if c.track_slug == t.slug
        ]
        faculty = []
        for ta in track_assigns:
            if ta.track_slug == t.slug and ta.instructor_id in user_map:
                u = user_map[ta.instructor_id]
                faculty.append({"id": str(u.id), "full_name": u.full_name, "bio": u.instructor_bio or "Approved Track Faculty"})
        result.append({
            "id": str(t.id),
            "slug": t.slug,
            "title": t.title,
            "code": t.code,
            "description": t.description,
            "courses": t_courses,
            "faculty": faculty,
        })
    return {"tracks": result, "total_published_labs": len(published_labs)}
