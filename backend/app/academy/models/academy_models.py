from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.domain import Base


class AcademyDomain(Base):
    """Top-level CCNA Blueprint Domain (e.g., Domain 1: Network Fundamentals)."""

    __tablename__ = "academy_domains"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    exam_weight_pct: Mapped[float] = mapped_column(Float, default=20.0, nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    display_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    track_slug: Mapped[str] = mapped_column(String(80), default="networking", nullable=False)
    course_slug: Mapped[Optional[str]] = mapped_column(String(120), nullable=True)
    is_free_preview_domain: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    free_preview_lessons: Mapped[int] = mapped_column(Integer, default=2, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    objectives: Mapped[List["AcademyLearningObjective"]] = relationship(
        back_populates="domain", cascade="all, delete-orphan", order_by="AcademyLearningObjective.display_order"
    )
    lessons: Mapped[List["AcademyLesson"]] = relationship(
        back_populates="domain", cascade="all, delete-orphan", order_by="AcademyLesson.display_order"
    )


class AcademyLearningObjective(Base):
    """Official CCNA Exam Objective within a Domain (e.g., 1.1 through 1.13)."""

    __tablename__ = "academy_learning_objectives"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    domain_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_domains.id", ondelete="CASCADE"), index=True, nullable=False
    )
    objective_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    cognitive_level: Mapped[str] = mapped_column(String(32), default="UNDERSTAND", nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    domain: Mapped["AcademyDomain"] = relationship(back_populates="objectives")


class AcademyLesson(Base):
    """Structured Curriculum Lesson mapped to a Domain and Learning Objective."""

    __tablename__ = "academy_lessons"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    domain_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_domains.id", ondelete="CASCADE"), index=True, nullable=False
    )
    objective_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_learning_objectives.id", ondelete="SET NULL"), nullable=True
    )
    slug: Mapped[str] = mapped_column(String(160), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    summary: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=20, nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    domain: Mapped["AcademyDomain"] = relationship(back_populates="lessons")
    sections: Mapped[List["AcademyLessonSection"]] = relationship(
        back_populates="lesson", cascade="all, delete-orphan", order_by="AcademyLessonSection.display_order"
    )
    knowledge_checks: Mapped[List["AcademyKnowledgeCheck"]] = relationship(
        back_populates="lesson", cascade="all, delete-orphan", order_by="AcademyKnowledgeCheck.display_order"
    )


class AcademyLessonSection(Base):
    """Ordered instructional block within a Lesson (Concept, Architecture Diagram, CLI Walkthrough, Deep Dive)."""

    __tablename__ = "academy_lesson_sections"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lesson_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_lessons.id", ondelete="CASCADE"), index=True, nullable=False
    )
    section_type: Mapped[str] = mapped_column(String(32), default="CONCEPT", nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    content_markdown: Mapped[str] = mapped_column(Text, default="", nullable=False)
    diagrams_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    cli_examples_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    lesson: Mapped["AcademyLesson"] = relationship(back_populates="sections")


class AcademyBosonExplanation(Base):
    """Boson ExSim-grade technical rationale explaining correct logic, distractor flaws, exam traps & CLI verification."""

    __tablename__ = "academy_boson_explanations"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    objective_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_learning_objectives.id", ondelete="SET NULL"), nullable=True
    )
    core_concept: Mapped[str] = mapped_column(Text, default="", nullable=False)
    why_correct_answer_works: Mapped[str] = mapped_column(Text, default="", nullable=False)
    why_distractors_fail_json: Mapped[Dict[str, str]] = mapped_column(JSONB, default=dict, nullable=False)
    cisco_exam_trap: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    cli_verification_commands_json: Mapped[List[str]] = mapped_column(JSONB, default=list, nullable=False)
    reference_notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class AcademyKnowledgeCheck(Base):
    """Formative check question attached to a Lesson with Boson-style explanation link."""

    __tablename__ = "academy_knowledge_checks"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lesson_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_lessons.id", ondelete="CASCADE"), index=True, nullable=False
    )
    objective_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_learning_objectives.id", ondelete="SET NULL"), nullable=True
    )
    boson_explanation_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_boson_explanations.id", ondelete="SET NULL"), nullable=True
    )
    question_type: Mapped[str] = mapped_column(String(32), default="SINGLE_CHOICE", nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    options_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    correct_answers_json: Mapped[List[str]] = mapped_column(JSONB, default=list, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(24), default="ASSOCIATE", nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    lesson: Mapped["AcademyLesson"] = relationship(back_populates="knowledge_checks")
    boson_explanation: Mapped[Optional["AcademyBosonExplanation"]] = relationship()


class AcademyFlashcard(Base):
    """Active-recall flashcard for Domain/Lesson/Objective mastery."""

    __tablename__ = "academy_flashcards"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    domain_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_domains.id", ondelete="CASCADE"), index=True, nullable=False
    )
    lesson_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_lessons.id", ondelete="SET NULL"), nullable=True
    )
    objective_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_learning_objectives.id", ondelete="SET NULL"), nullable=True
    )
    front_prompt: Mapped[str] = mapped_column(Text, nullable=False)
    back_answer: Mapped[str] = mapped_column(Text, nullable=False)
    cli_syntax_hint: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    tags_json: Mapped[List[str]] = mapped_column(JSONB, default=list, nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)


class AcademyGuidedLab(Base):
    """Hands-on Guided Lab blueprint backed by ENE Simulator + PFVE Packet Flow Assertions."""

    __tablename__ = "academy_guided_labs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    domain_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_domains.id", ondelete="CASCADE"), index=True, nullable=False
    )
    lesson_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_lessons.id", ondelete="SET NULL"), nullable=True
    )
    objective_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_learning_objectives.id", ondelete="SET NULL"), nullable=True
    )
    boson_explanation_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_boson_explanations.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    topology_template_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    step_by_step_tasks_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    pfve_assertions_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    estimated_minutes: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    xp_reward: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    boson_explanation: Mapped[Optional["AcademyBosonExplanation"]] = relationship()


class AcademyTroubleshootingLab(Base):
    """Break-Fix Troubleshooting Lab blueprint backed by ENE Engine 10 (TSE) Fault Catalog."""

    __tablename__ = "academy_troubleshooting_labs"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    domain_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_domains.id", ondelete="CASCADE"), index=True, nullable=False
    )
    lesson_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_lessons.id", ondelete="SET NULL"), nullable=True
    )
    objective_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_learning_objectives.id", ondelete="SET NULL"), nullable=True
    )
    boson_explanation_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_boson_explanations.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    ticket_description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    topology_template_json: Mapped[Dict[str, Any]] = mapped_column(JSONB, default=dict, nullable=False)
    fault_codes_json: Mapped[List[str]] = mapped_column(JSONB, default=list, nullable=False)
    difficulty: Mapped[str] = mapped_column(String(24), default="ASSOCIATE", nullable=False)
    xp_reward: Mapped[int] = mapped_column(Integer, default=150, nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    boson_explanation: Mapped[Optional["AcademyBosonExplanation"]] = relationship()


class AcademyInterviewQuestion(Base):
    """NOC / Junior Network Engineer technical interview question with rubric & follow-ups."""

    __tablename__ = "academy_interview_questions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    domain_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_domains.id", ondelete="CASCADE"), index=True, nullable=False
    )
    objective_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_learning_objectives.id", ondelete="SET NULL"), nullable=True
    )
    question: Mapped[str] = mapped_column(Text, nullable=False)
    ideal_answer: Mapped[str] = mapped_column(Text, nullable=False)
    key_talking_points_json: Mapped[List[str]] = mapped_column(JSONB, default=list, nullable=False)
    follow_up_probes_json: Mapped[List[str]] = mapped_column(JSONB, default=list, nullable=False)
    seniority_level: Mapped[str] = mapped_column(String(32), default="NOC_L1_L2", nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)


class AcademyCheatSheet(Base):
    """Structured Quick-Reference Cheat Sheet (tables, header layouts, binary/subnet charts, CLI summaries)."""

    __tablename__ = "academy_cheat_sheets"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    domain_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_domains.id", ondelete="CASCADE"), index=True, nullable=False
    )
    objective_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_learning_objectives.id", ondelete="SET NULL"), nullable=True
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(64), default="QUICK_REFERENCE", nullable=False)
    content_markdown: Mapped[str] = mapped_column(Text, default="", nullable=False)
    reference_tables_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    ios_commands_json: Mapped[List[Dict[str, str]]] = mapped_column(JSONB, default=list, nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)


class AcademyDomainExam(Base):
    """Summative Domain Certification Readiness Exam."""

    __tablename__ = "academy_domain_exams"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    domain_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_domains.id", ondelete="CASCADE"), index=True, nullable=False
    )
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    time_limit_minutes: Mapped[int] = mapped_column(Integer, default=45, nullable=False)
    passing_score_pct: Mapped[float] = mapped_column(Float, default=82.5, nullable=False)
    question_count: Mapped[int] = mapped_column(Integer, default=30, nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)

    questions: Mapped[List["AcademyExamQuestion"]] = relationship(
        back_populates="exam", cascade="all, delete-orphan", order_by="AcademyExamQuestion.display_order"
    )


class AcademyExamQuestion(Base):
    """Summative Exam Item with optional CLI/Topology exhibits and Boson-style explanation."""

    __tablename__ = "academy_exam_questions"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    exam_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_domain_exams.id", ondelete="CASCADE"), index=True, nullable=False
    )
    objective_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_learning_objectives.id", ondelete="SET NULL"), nullable=True
    )
    boson_explanation_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_boson_explanations.id", ondelete="SET NULL"), nullable=True
    )
    question_type: Mapped[str] = mapped_column(String(32), default="SINGLE_CHOICE", nullable=False)
    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    exhibits_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    options_json: Mapped[List[Dict[str, Any]]] = mapped_column(JSONB, default=list, nullable=False)
    correct_answers_json: Mapped[List[str]] = mapped_column(JSONB, default=list, nullable=False)
    points: Mapped[float] = mapped_column(Float, default=1.0, nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, default=1, nullable=False)

    exam: Mapped["AcademyDomainExam"] = relationship(back_populates="questions")
    boson_explanation: Mapped[Optional["AcademyBosonExplanation"]] = relationship()


class AcademyStudentDomainProgress(Base):
    """Per-student mastery ledger across all Domain 1 curriculum artifacts."""

    __tablename__ = "academy_student_domain_progress"
    __table_args__ = (
        UniqueConstraint("student_id", "domain_id", name="uq_academy_student_domain_progress"),
    )

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    student_id: Mapped[str] = mapped_column(String(128), index=True, nullable=False)
    domain_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("academy_domains.id", ondelete="CASCADE"), nullable=False
    )

    completed_lesson_ids_json: Mapped[List[str]] = mapped_column(JSONB, default=list, nullable=False)
    completed_section_ids_json: Mapped[List[str]] = mapped_column(JSONB, default=list, nullable=False)
    passed_check_ids_json: Mapped[List[str]] = mapped_column(JSONB, default=list, nullable=False)
    mastered_flashcard_ids_json: Mapped[List[str]] = mapped_column(JSONB, default=list, nullable=False)
    completed_guided_lab_ids_json: Mapped[List[str]] = mapped_column(JSONB, default=list, nullable=False)
    completed_ts_lab_ids_json: Mapped[List[str]] = mapped_column(JSONB, default=list, nullable=False)
    reviewed_interview_ids_json: Mapped[List[str]] = mapped_column(JSONB, default=list, nullable=False)

    best_exam_score_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    exam_passed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    domain_completion_pct: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    total_xp_earned: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )
