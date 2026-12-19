import enum
import uuid
from datetime import datetime
from sqlalchemy import (
    Column, String, Boolean, DateTime, Integer, ForeignKey,
    Text, Enum, JSON, UniqueConstraint
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship, declarative_base

Base = declarative_base()

class UserRole(str, enum.Enum):
    STUDENT = "student"
    INSTRUCTOR = "instructor"
    ADMIN = "admin"

class LabCategory(str, enum.Enum):
    NETWORKING = "networking"
    CYBERSECURITY = "cybersecurity"
    LINUX = "linux"
    CLOUD = "cloud"
    SOC = "soc"

class SessionStatus(str, enum.Enum):
    PROVISIONING = "provisioning"
    RUNNING = "running"
    COMPLETED = "completed"
    TERMINATED = "terminated"
    FAILED = "failed"

class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(150), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(Enum(UserRole), default=UserRole.STUDENT, nullable=False)
    country = Column(String(100), default="Global")
    is_active = Column(Boolean, default=True, nullable=False)
    email_verified = Column(Boolean, default=False, nullable=False)
    email_verified_at = Column(DateTime, nullable=True)
    instructor_status = Column(String(32), default="none", nullable=False)
    instructor_bio = Column(Text, nullable=True)
    requested_tracks = Column(JSON, default=list, nullable=False)
    xp_points = Column(Integer, default=0, nullable=False)
    plan_tier = Column(String(32), default="explorer", nullable=False)
    plan_expires_at = Column(DateTime, nullable=True)
    unlocked_tracks = Column(JSON, default=list, nullable=False)
    bonus_compute_minutes = Column(Integer, default=0, nullable=False)
    session_version = Column(Integer, default=1, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    sessions = relationship("LabSession", back_populates="user")
    badges = relationship("UserBadge", back_populates="user")
    certificates = relationship("Certificate", back_populates="user")
    audit_logs = relationship("AuditLog", back_populates="user")

class LabTemplate(Base):
    __tablename__ = "lab_templates"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug = Column(String(120), unique=True, index=True, nullable=False)
    title = Column(String(200), nullable=False)
    description = Column(Text, nullable=False)
    category = Column(Enum(LabCategory), nullable=False, index=True)
    difficulty = Column(String(50), default="Intermediate")
    docker_image = Column(String(255), nullable=False)
    # Multi-container topology definition (e.g., attacker + target DVWA/JuiceShop/FRR)
    topology_spec = Column(JSON, default=dict, nullable=False)
    instructions_md = Column(Text, nullable=False)
    # List of grading checks: [{"id": "c1", "type": "exec", "cmd": "...", "expected": "...", "points": 50}]
    grading_rubric = Column(JSON, default=list, nullable=False)
    ttl_minutes = Column(Integer, default=60, nullable=False)
    max_points = Column(Integer, default=100, nullable=False)
    cpu_limit = Column(String(20), default="0.5")
    memory_limit = Column(String(20), default="512m")
    network_isolated = Column(Boolean, default=True, nullable=False)
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    instructor_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    is_published = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    sessions = relationship("LabSession", back_populates="template")

class LabSession(Base):
    __tablename__ = "lab_sessions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    template_id = Column(UUID(as_uuid=True), ForeignKey("lab_templates.id"), nullable=False)
    container_id = Column(String(128), nullable=True)
    network_id = Column(String(128), nullable=True)
    auxiliary_containers = Column(JSON, default=list)  # Secondary target containers (e.g., DVWA, Wazuh)
    status = Column(Enum(SessionStatus), default=SessionStatus.PROVISIONING, nullable=False)
    score = Column(Integer, default=0, nullable=False)
    grading_details = Column(JSON, default=dict)
    started_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    last_activity_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    terminated_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="sessions")
    template = relationship("LabTemplate", back_populates="sessions")

class Badge(Base):
    __tablename__ = "badges"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code = Column(String(80), unique=True, nullable=False)
    name = Column(String(120), nullable=False)
    description = Column(String(255), nullable=False)
    category = Column(Enum(LabCategory), nullable=True)
    icon = Column(String(64), default="shield")

class UserBadge(Base):
    __tablename__ = "user_badges"
    __table_args__ = (UniqueConstraint("user_id", "badge_id", name="uq_user_badge"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    badge_id = Column(UUID(as_uuid=True), ForeignKey("badges.id"), nullable=False)
    awarded_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="badges")
    badge = relationship("Badge")

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True, index=True)
    action = Column(String(120), nullable=False, index=True)
    resource = Column(String(255), nullable=False)
    ip_address = Column(String(64), nullable=True)
    metadata_json = Column(JSON, default=dict)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)

    user = relationship("User", back_populates="audit_logs")

class Certificate(Base):
    __tablename__ = "certificates"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    certificate_number = Column(String(40), unique=True, index=True, nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    credential_type = Column(String(32), default="lab", nullable=False)  # "lab" or future "course"
    lab_template_id = Column(UUID(as_uuid=True), ForeignKey("lab_templates.id"), nullable=True)
    course_slug = Column(String(120), nullable=True)
    recipient_name = Column(String(150), nullable=False)
    credential_title = Column(String(250), nullable=False)
    category = Column(String(64), default="networking", nullable=False)
    score = Column(Integer, default=100, nullable=False)
    max_points = Column(Integer, default=100, nullable=False)
    instructor_name = Column(String(150), default="Brian David Amai", nullable=False)
    instructor_role = Column(String(150), default="Instructor", nullable=False)
    issuer_name = Column(String(150), default="Academic Director", nullable=False)
    issuer_role = Column(String(150), default="CyberRange Learning Center", nullable=False)
    academy_name = Column(String(150), default="CyberRange Learning Center", nullable=False)
    is_unlocked = Column(Boolean, default=False, nullable=False)
    issued_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    user = relationship("User", back_populates="certificates")

class CourseModule(Base):
    __tablename__ = "course_modules"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    module_number = Column(Integer, unique=True, index=True, nullable=False)
    slug = Column(String(120), unique=True, nullable=False)
    title = Column(String(200), nullable=False)
    track = Column(String(80), default="CCNA 200-301", nullable=False)
    summary = Column(Text, nullable=False)
    topics_json = Column(JSON, default=list, nullable=False)
    learn_content_md = Column(Text, nullable=False)
    visual_diagram_type = Column(String(64), default="osi_tcpip", nullable=False)
    watch_walkthrough_json = Column(JSON, default=list, nullable=False)
    quiz_questions_json = Column(JSON, default=list, nullable=False)
    passing_score = Column(Integer, default=80, nullable=False)
    xp_reward = Column(Integer, default=250, nullable=False)


class ModuleProgress(Base):
    __tablename__ = "module_progress"
    __table_args__ = (UniqueConstraint("user_id", "module_id", name="uq_user_module_progress"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    module_id = Column(UUID(as_uuid=True), ForeignKey("course_modules.id"), nullable=False, index=True)
    learn_completed = Column(Boolean, default=False, nullable=False)
    watch_completed = Column(Boolean, default=False, nullable=False)
    quiz_score = Column(Integer, default=0, nullable=False)
    quiz_passed = Column(Boolean, default=False, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class DailyStreak(Base):
    __tablename__ = "daily_streaks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), unique=True, nullable=False, index=True)
    current_streak = Column(Integer, default=1, nullable=False)
    longest_streak = Column(Integer, default=1, nullable=False)
    last_activity_date = Column(String(20), nullable=False)
    daily_challenge_completed_date = Column(String(20), nullable=True)


class LabAssignment(Base):
    __tablename__ = "lab_assignments"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    assigned_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    lab_slug = Column(String(120), nullable=False)
    lab_title = Column(String(200), nullable=False)
    due_note = Column(String(120), default="Required CCNA Practical", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class CourseInstructorAssignment(Base):
    __tablename__ = "course_instructor_assignments"
    __table_args__ = (UniqueConstraint("course_slug", "instructor_id", name="uq_course_instructor"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    course_slug = Column(String(120), nullable=False, index=True)
    course_title = Column(String(200), nullable=False)
    instructor_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    is_default = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class StudentCourseEnrollment(Base):
    __tablename__ = "student_course_enrollments"
    __table_args__ = (UniqueConstraint("user_id", "course_slug", name="uq_student_course_enrollment"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    course_slug = Column(String(120), nullable=False, index=True)
    instructor_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    enrolled_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class AcademicTrack(Base):
    __tablename__ = "academic_tracks"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug = Column(String(120), unique=True, nullable=False, index=True)
    title = Column(String(150), nullable=False)
    code = Column(String(64), nullable=False, default="TRACK")
    description = Column(Text, nullable=False, default="")
    display_order = Column(Integer, default=1, nullable=False)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class AcademyCourse(Base):
    __tablename__ = "academy_courses"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug = Column(String(120), unique=True, nullable=False, index=True)
    track_slug = Column(String(120), ForeignKey("academic_tracks.slug"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    code = Column(String(64), nullable=False, default="COURSE")
    description = Column(Text, nullable=False, default="")
    route_path = Column(String(255), nullable=False, default="/academy/ccna-v2")
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class TrackInstructorAssignment(Base):
    __tablename__ = "track_instructor_assignments"
    __table_args__ = (UniqueConstraint("track_slug", "instructor_id", name="uq_track_instructor"),)

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    track_slug = Column(String(120), ForeignKey("academic_tracks.slug"), nullable=False, index=True)
    instructor_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class PaymentTransaction(Base):
    __tablename__ = "payment_transactions"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    reference = Column(String(100), unique=True, index=True, nullable=False)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    product_code = Column(String(64), nullable=False)  # cert_unlock, track_pass, pro_monthly, pro_quarterly, cohort_seat
    currency = Column(String(8), default="KES", nullable=False)
    amount_minor = Column(Integer, nullable=False)  # Amount in kobo/cents (e.g., 45000 = KES 450.00)
    target_certificate_id = Column(UUID(as_uuid=True), nullable=True)
    target_track_slug = Column(String(120), nullable=True)
    instructor_id = Column(UUID(as_uuid=True), nullable=True)
    voucher_code = Column(String(64), nullable=True)
    discount_minor = Column(Integer, default=0, nullable=False)
    status = Column(String(32), default="pending", nullable=False)  # pending, success, failed
    gateway_response = Column(JSON, default=dict, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    paid_at = Column(DateTime, nullable=True)


class NexusEnrolmentGrant(Base):
    __tablename__ = "nexus_enrolment_grants"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    external_order_id = Column(String(120), unique=True, nullable=False, index=True)
    token_hash = Column(String(128), unique=True, nullable=False, index=True)
    allowed_email = Column(String(255), nullable=False, index=True)
    student_full_name = Column(String(150), nullable=True)
    course_slug = Column(String(120), nullable=False, default="ccna-200-301", index=True)
    track_slug = Column(String(120), nullable=False, default="networking", index=True)
    grant_tier = Column(String(32), nullable=False, default="track_pass")
    duration_days = Column(Integer, nullable=False, default=90)
    bonus_compute_minutes = Column(Integer, nullable=False, default=900)
    status = Column(String(32), nullable=False, default="pending", index=True)  # pending | claimed | revoked | expired
    claimed_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    claimed_at = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=False)
    metadata_json = Column(JSON, default=dict, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class NexusClaimAuditLog(Base):
    __tablename__ = "nexus_claim_audit_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    grant_id = Column(UUID(as_uuid=True), ForeignKey("nexus_enrolment_grants.id"), nullable=True, index=True)
    attempted_by_user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    attempted_email = Column(String(255), nullable=True)
    event_type = Column(String(64), nullable=False, index=True)
    ip_address = Column(String(64), nullable=True)
    details_json = Column(JSON, default=dict, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)


class AccountActionToken(Base):
    __tablename__ = "account_action_tokens"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    purpose = Column(String(32), nullable=False, index=True)  # verify_email | reset_password
    token_hash = Column(String(128), unique=True, index=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    used_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class PromoVoucher(Base):
    __tablename__ = "promo_vouchers"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code = Column(String(64), unique=True, index=True, nullable=False)
    description = Column(String(255), nullable=True)
    # 'all', 'track_pass', 'pro_monthly', 'pro_quarterly', 'cert_unlock', or specific track slug ('networking', 'cybersecurity', 'automation', 'cloud', 'ai_ml')
    target_scope = Column(String(80), default="all", nullable=False)
    discount_type = Column(String(16), default="percent", nullable=False)  # 'percent' | 'fixed'
    percent_off = Column(Integer, default=0, nullable=False)
    fixed_amount_kes = Column(Integer, default=0, nullable=False)
    fixed_amount_usd = Column(Integer, default=0, nullable=False)
    max_uses = Column(Integer, nullable=True)
    used_count = Column(Integer, default=0, nullable=False)
    expires_at = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)


class AnnouncementLog(Base):
    __tablename__ = "announcement_logs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    send_type = Column(String(32), default="announcement", nullable=False)  # announcement | free_invite | paid_invite
    subject = Column(String(255), nullable=False)
    message = Column(Text, nullable=True)
    audience_type = Column(String(32), default="all_users", nullable=False)  # all_users | plan | selected_users | custom_emails
    target_plan = Column(String(64), nullable=True)
    featured_track = Column(String(120), nullable=True)
    promo_code = Column(String(64), nullable=True)
    recipient_count = Column(Integer, default=0, nullable=False)
    sent_count = Column(Integer, default=0, nullable=False)
    created_by = Column(UUID(as_uuid=True), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
