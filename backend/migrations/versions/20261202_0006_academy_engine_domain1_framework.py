"""Create Academy Engine curriculum framework tables for Domain 1

Revision ID: 20261202_0006_academy_d1
Revises: 20261202_0005_ene_phase_e
Create Date: 2026-12-03 00:30:00.000000
"""

from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20261202_0006_academy_d1"
down_revision: Union[str, None] = "20261202_0005_ene_phase_e"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Curriculum Domains (e.g., Domain 1: Network Fundamentals)
    op.create_table(
        "academy_domains",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("code", sa.String(length=32), nullable=False, unique=True),
        sa.Column("title", sa.String(length=200), nullable=False),
        sa.Column("exam_weight_pct", sa.Float(), nullable=False, server_default="20.0"),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("is_published", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )

    # 2. CCNA Learning Objectives (e.g., 1.1, 1.2, 1.3 ...)
    op.create_table(
        "academy_learning_objectives",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("domain_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("objective_code", sa.String(length=32), nullable=False, unique=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("cognitive_level", sa.String(length=32), nullable=False, server_default="UNDERSTAND"),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="1"),
        sa.ForeignKeyConstraint(["domain_id"], ["academy_domains.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_academy_objectives_domain_id", "academy_learning_objectives", ["domain_id"])

    # 3. Lessons
    op.create_table(
        "academy_lessons",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("domain_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("objective_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("slug", sa.String(length=160), nullable=False, unique=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("summary", sa.Text(), nullable=True),
        sa.Column("estimated_minutes", sa.Integer(), nullable=False, server_default="20"),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("is_published", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["domain_id"], ["academy_domains.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["objective_id"], ["academy_learning_objectives.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_academy_lessons_domain_id", "academy_lessons", ["domain_id"])

    # 4. Lesson Sections
    op.create_table(
        "academy_lesson_sections",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("lesson_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("section_type", sa.String(length=32), nullable=False, server_default="CONCEPT"),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("content_markdown", sa.Text(), nullable=False, server_default=""),
        sa.Column("diagrams_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("cli_examples_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="1"),
        sa.ForeignKeyConstraint(["lesson_id"], ["academy_lessons.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_academy_sections_lesson_id", "academy_lesson_sections", ["lesson_id"])

    # 5. Boson-Style Explanations (Reusable across Knowledge Checks, Labs & Domain Exams)
    op.create_table(
        "academy_boson_explanations",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("objective_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("core_concept", sa.Text(), nullable=False, server_default=""),
        sa.Column("why_correct_answer_works", sa.Text(), nullable=False, server_default=""),
        sa.Column("why_distractors_fail_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("cisco_exam_trap", sa.Text(), nullable=True),
        sa.Column("cli_verification_commands_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("reference_notes", sa.Text(), nullable=True),
        sa.ForeignKeyConstraint(["objective_id"], ["academy_learning_objectives.id"], ondelete="SET NULL"),
    )

    # 6. Knowledge Checks (Inline & End-of-Lesson Assessments)
    op.create_table(
        "academy_knowledge_checks",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("lesson_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("objective_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("boson_explanation_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("question_type", sa.String(length=32), nullable=False, server_default="SINGLE_CHOICE"),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("options_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("correct_answers_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("difficulty", sa.String(length=24), nullable=False, server_default="ASSOCIATE"),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="1"),
        sa.ForeignKeyConstraint(["lesson_id"], ["academy_lessons.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["objective_id"], ["academy_learning_objectives.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["boson_explanation_id"], ["academy_boson_explanations.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_academy_checks_lesson_id", "academy_knowledge_checks", ["lesson_id"])

    # 7. Flashcards (Active Recall / Spaced Repetition Cards)
    op.create_table(
        "academy_flashcards",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("domain_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("lesson_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("objective_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("front_prompt", sa.Text(), nullable=False),
        sa.Column("back_answer", sa.Text(), nullable=False),
        sa.Column("cli_syntax_hint", sa.String(length=255), nullable=True),
        sa.Column("tags_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="1"),
        sa.ForeignKeyConstraint(["domain_id"], ["academy_domains.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["lesson_id"], ["academy_lessons.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["objective_id"], ["academy_learning_objectives.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_academy_flashcards_domain_id", "academy_flashcards", ["domain_id"])

    # 8. Guided Labs (Linked to ENE Simulator Topologies & PFVE Verification)
    op.create_table(
        "academy_guided_labs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("domain_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("lesson_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("objective_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("boson_explanation_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("topology_template_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("step_by_step_tasks_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("pfve_assertions_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("estimated_minutes", sa.Integer(), nullable=False, server_default="30"),
        sa.Column("xp_reward", sa.Integer(), nullable=False, server_default="100"),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="1"),
        sa.ForeignKeyConstraint(["domain_id"], ["academy_domains.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["lesson_id"], ["academy_lessons.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["objective_id"], ["academy_learning_objectives.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["boson_explanation_id"], ["academy_boson_explanations.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_academy_guided_labs_domain_id", "academy_guided_labs", ["domain_id"])

    # 9. Troubleshooting Labs (Linked to ENE Engine 10 Fault Catalog & TSE Scenarios)
    op.create_table(
        "academy_troubleshooting_labs",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("domain_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("lesson_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("objective_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("boson_explanation_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("ticket_description", sa.Text(), nullable=False, server_default=""),
        sa.Column("topology_template_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="{}"),
        sa.Column("fault_codes_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("difficulty", sa.String(length=24), nullable=False, server_default="ASSOCIATE"),
        sa.Column("xp_reward", sa.Integer(), nullable=False, server_default="150"),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="1"),
        sa.ForeignKeyConstraint(["domain_id"], ["academy_domains.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["lesson_id"], ["academy_lessons.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["objective_id"], ["academy_learning_objectives.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["boson_explanation_id"], ["academy_boson_explanations.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_academy_ts_labs_domain_id", "academy_troubleshooting_labs", ["domain_id"])

    # 10. Technical Interview Questions (Junior Network Engineer / NOC Readiness)
    op.create_table(
        "academy_interview_questions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("domain_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("objective_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("question", sa.Text(), nullable=False),
        sa.Column("ideal_answer", sa.Text(), nullable=False),
        sa.Column("key_talking_points_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("follow_up_probes_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("seniority_level", sa.String(length=32), nullable=False, server_default="NOC_L1_L2"),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="1"),
        sa.ForeignKeyConstraint(["domain_id"], ["academy_domains.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["objective_id"], ["academy_learning_objectives.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_academy_interviews_domain_id", "academy_interview_questions", ["domain_id"])

    # 11. Cheat Sheets (Quick-Reference Tables, Binary/Subnet Charts, Header Diagrams & IOS Commands)
    op.create_table(
        "academy_cheat_sheets",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("domain_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("objective_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("category", sa.String(length=64), nullable=False, server_default="QUICK_REFERENCE"),
        sa.Column("content_markdown", sa.Text(), nullable=False, server_default=""),
        sa.Column("reference_tables_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("ios_commands_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="1"),
        sa.ForeignKeyConstraint(["domain_id"], ["academy_domains.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["objective_id"], ["academy_learning_objectives.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_academy_cheatsheets_domain_id", "academy_cheat_sheets", ["domain_id"])

    # 12. Domain Exams & Exam Question Bank
    op.create_table(
        "academy_domain_exams",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("domain_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("time_limit_minutes", sa.Integer(), nullable=False, server_default="45"),
        sa.Column("passing_score_pct", sa.Float(), nullable=False, server_default="82.5"),
        sa.Column("question_count", sa.Integer(), nullable=False, server_default="30"),
        sa.Column("is_published", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.ForeignKeyConstraint(["domain_id"], ["academy_domains.id"], ondelete="CASCADE"),
    )
    op.create_index("ix_academy_exams_domain_id", "academy_domain_exams", ["domain_id"])

    op.create_table(
        "academy_exam_questions",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("exam_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("objective_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("boson_explanation_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("question_type", sa.String(length=32), nullable=False, server_default="SINGLE_CHOICE"),
        sa.Column("prompt", sa.Text(), nullable=False),
        sa.Column("exhibits_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("options_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("correct_answers_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("points", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("display_order", sa.Integer(), nullable=False, server_default="1"),
        sa.ForeignKeyConstraint(["exam_id"], ["academy_domain_exams.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["objective_id"], ["academy_learning_objectives.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["boson_explanation_id"], ["academy_boson_explanations.id"], ondelete="SET NULL"),
    )
    op.create_index("ix_academy_exam_questions_exam_id", "academy_exam_questions", ["exam_id"])

    # 13. Student Domain Progress & Item-Level Mastery Tracking
    op.create_table(
        "academy_student_domain_progress",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True, nullable=False),
        sa.Column("student_id", sa.String(length=128), nullable=False),
        sa.Column("domain_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("completed_lesson_ids_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("completed_section_ids_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("passed_check_ids_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("mastered_flashcard_ids_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("completed_guided_lab_ids_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("completed_ts_lab_ids_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("reviewed_interview_ids_json", postgresql.JSONB(astext_type=sa.Text()), nullable=False, server_default="[]"),
        sa.Column("best_exam_score_pct", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("exam_passed", sa.Boolean(), nullable=False, server_default=sa.text("false")),
        sa.Column("domain_completion_pct", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("total_xp_earned", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["domain_id"], ["academy_domains.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("student_id", "domain_id", name="uq_academy_student_domain_progress"),
    )
    op.create_index("ix_academy_progress_student_id", "academy_student_domain_progress", ["student_id"])


def downgrade() -> None:
    op.drop_table("academy_student_domain_progress")
    op.drop_table("academy_exam_questions")
    op.drop_table("academy_domain_exams")
    op.drop_table("academy_cheat_sheets")
    op.drop_table("academy_interview_questions")
    op.drop_table("academy_troubleshooting_labs")
    op.drop_table("academy_guided_labs")
    op.drop_table("academy_flashcards")
    op.drop_table("academy_knowledge_checks")
    op.drop_table("academy_boson_explanations")
    op.drop_table("academy_lesson_sections")
    op.drop_table("academy_lessons")
    op.drop_table("academy_learning_objectives")
    op.drop_table("academy_domains")
