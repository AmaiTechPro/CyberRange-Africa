from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


# ==============================================================================
# Enums for Academy Content Types & Cognitive Levels
# ==============================================================================

class CognitiveLevel(str, Enum):
    REMEMBER = "REMEMBER"
    UNDERSTAND = "UNDERSTAND"
    APPLY = "APPLY"
    ANALYZE = "ANALYZE"
    TROUBLESHOOT = "TROUBLESHOOT"


class LessonSectionType(str, Enum):
    CONCEPT = "CONCEPT"
    ARCHITECTURE_DIAGRAM = "ARCHITECTURE_DIAGRAM"
    CLI_WALKTHROUGH = "CLI_WALKTHROUGH"
    PACKET_ANATOMY = "PACKET_ANATOMY"
    EXAM_STRATEGY = "EXAM_STRATEGY"


class AssessmentQuestionType(str, Enum):
    SINGLE_CHOICE = "SINGLE_CHOICE"
    MULTI_SELECT = "MULTI_SELECT"
    CLI_COMMAND_FILL = "CLI_COMMAND_FILL"
    DRAG_DROP_MATCH = "DRAG_DROP_MATCH"
    SIMLET_EXHIBIT = "SIMLET_EXHIBIT"
    SCENARIO_BASED = "SCENARIO_BASED"


class ProgressArtifactType(str, Enum):
    LESSON = "LESSON"
    SECTION = "SECTION"
    KNOWLEDGE_CHECK = "KNOWLEDGE_CHECK"
    FLASHCARD = "FLASHCARD"
    GUIDED_LAB = "GUIDED_LAB"
    TROUBLESHOOTING_LAB = "TROUBLESHOOTING_LAB"
    INTERVIEW_QUESTION = "INTERVIEW_QUESTION"


# ==============================================================================
# Core Curriculum Schemas (Create + Read Contracts)
# ==============================================================================

class DomainCreate(BaseModel):
    code: str
    title: str
    exam_weight_pct: float = 20.0
    description: Optional[str] = None
    display_order: int = 1
    is_published: bool = False


class DomainRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    code: str
    title: str
    exam_weight_pct: float
    description: Optional[str] = None
    display_order: int
    is_published: bool
    created_at: datetime


class LearningObjectiveCreate(BaseModel):
    domain_id: UUID
    objective_code: str
    title: str
    cognitive_level: CognitiveLevel = CognitiveLevel.UNDERSTAND
    display_order: int = 1


class LearningObjectiveRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    domain_id: UUID
    objective_code: str
    title: str
    cognitive_level: CognitiveLevel
    display_order: int


class BosonExplanationCreate(BaseModel):
    objective_id: Optional[UUID] = None
    core_concept: str
    why_correct_answer_works: str
    why_distractors_fail_json: Dict[str, str] = Field(default_factory=dict)
    cisco_exam_trap: Optional[str] = None
    cli_verification_commands_json: List[str] = Field(default_factory=list)
    reference_notes: Optional[str] = None


class BosonExplanationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    objective_id: Optional[UUID] = None
    core_concept: str
    why_correct_answer_works: str
    why_distractors_fail_json: Dict[str, str] = Field(default_factory=dict)
    cisco_exam_trap: Optional[str] = None
    cli_verification_commands_json: List[str] = Field(default_factory=list)
    reference_notes: Optional[str] = None


class LessonSectionCreate(BaseModel):
    lesson_id: UUID
    section_type: LessonSectionType = LessonSectionType.CONCEPT
    title: str
    content_markdown: str = ""
    diagrams_json: List[Dict[str, Any]] = Field(default_factory=list)
    cli_examples_json: List[Dict[str, Any]] = Field(default_factory=list)
    display_order: int = 1


class LessonSectionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    lesson_id: UUID
    section_type: LessonSectionType
    title: str
    content_markdown: str
    diagrams_json: List[Dict[str, Any]] = Field(default_factory=list)
    cli_examples_json: List[Dict[str, Any]] = Field(default_factory=list)
    display_order: int


class KnowledgeCheckOption(BaseModel):
    key: str
    text: str


class KnowledgeCheckCreate(BaseModel):
    lesson_id: UUID
    objective_id: Optional[UUID] = None
    boson_explanation_id: Optional[UUID] = None
    question_type: AssessmentQuestionType = AssessmentQuestionType.SINGLE_CHOICE
    prompt: str
    options_json: List[KnowledgeCheckOption] = Field(default_factory=list)
    correct_answers_json: List[str] = Field(default_factory=list)
    difficulty: str = "ASSOCIATE"
    display_order: int = 1


class KnowledgeCheckRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    lesson_id: UUID
    objective_id: Optional[UUID] = None
    boson_explanation_id: Optional[UUID] = None
    question_type: AssessmentQuestionType
    prompt: str
    options_json: List[Dict[str, Any]] = Field(default_factory=list)
    difficulty: str
    display_order: int


class LessonCreate(BaseModel):
    domain_id: UUID
    objective_id: Optional[UUID] = None
    slug: str
    title: str
    summary: Optional[str] = None
    estimated_minutes: int = 20
    display_order: int = 1
    is_published: bool = False


class LessonDetailRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    domain_id: UUID
    objective_id: Optional[UUID] = None
    slug: str
    title: str
    summary: Optional[str] = None
    estimated_minutes: int
    display_order: int
    is_published: bool
    sections: List[LessonSectionRead] = Field(default_factory=list)
    knowledge_checks: List[KnowledgeCheckRead] = Field(default_factory=list)


class FlashcardCreate(BaseModel):
    domain_id: UUID
    lesson_id: Optional[UUID] = None
    objective_id: Optional[UUID] = None
    front_prompt: str
    back_answer: str
    cli_syntax_hint: Optional[str] = None
    tags_json: List[str] = Field(default_factory=list)
    display_order: int = 1


class FlashcardRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    domain_id: UUID
    lesson_id: Optional[UUID] = None
    objective_id: Optional[UUID] = None
    front_prompt: str
    back_answer: str
    cli_syntax_hint: Optional[str] = None
    tags_json: List[str] = Field(default_factory=list)
    display_order: int


class GuidedLabCreate(BaseModel):
    domain_id: UUID
    lesson_id: Optional[UUID] = None
    objective_id: Optional[UUID] = None
    boson_explanation_id: Optional[UUID] = None
    title: str
    topology_template_json: Dict[str, Any] = Field(default_factory=dict)
    step_by_step_tasks_json: List[Dict[str, Any]] = Field(default_factory=list)
    pfve_assertions_json: List[Dict[str, Any]] = Field(default_factory=list)
    estimated_minutes: int = 30
    xp_reward: int = 100
    display_order: int = 1


class GuidedLabRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    domain_id: UUID
    lesson_id: Optional[UUID] = None
    objective_id: Optional[UUID] = None
    boson_explanation_id: Optional[UUID] = None
    title: str
    topology_template_json: Dict[str, Any] = Field(default_factory=dict)
    step_by_step_tasks_json: List[Dict[str, Any]] = Field(default_factory=list)
    pfve_assertions_json: List[Dict[str, Any]] = Field(default_factory=list)
    estimated_minutes: int
    xp_reward: int
    display_order: int


class TroubleshootingLabCreate(BaseModel):
    domain_id: UUID
    lesson_id: Optional[UUID] = None
    objective_id: Optional[UUID] = None
    boson_explanation_id: Optional[UUID] = None
    title: str
    ticket_description: str = ""
    topology_template_json: Dict[str, Any] = Field(default_factory=dict)
    fault_codes_json: List[str] = Field(default_factory=list)
    difficulty: str = "ASSOCIATE"
    xp_reward: int = 150
    display_order: int = 1


class TroubleshootingLabRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    domain_id: UUID
    lesson_id: Optional[UUID] = None
    objective_id: Optional[UUID] = None
    boson_explanation_id: Optional[UUID] = None
    title: str
    ticket_description: str
    topology_template_json: Dict[str, Any] = Field(default_factory=dict)
    fault_codes_json: List[str] = Field(default_factory=list)
    difficulty: str
    xp_reward: int
    display_order: int


class InterviewQuestionCreate(BaseModel):
    domain_id: UUID
    objective_id: Optional[UUID] = None
    question: str
    ideal_answer: str
    key_talking_points_json: List[str] = Field(default_factory=list)
    follow_up_probes_json: List[str] = Field(default_factory=list)
    seniority_level: str = "NOC_L1_L2"
    display_order: int = 1


class InterviewQuestionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    domain_id: UUID
    objective_id: Optional[UUID] = None
    question: str
    ideal_answer: str
    key_talking_points_json: List[str] = Field(default_factory=list)
    follow_up_probes_json: List[str] = Field(default_factory=list)
    seniority_level: str
    display_order: int


class CheatSheetCreate(BaseModel):
    domain_id: UUID
    objective_id: Optional[UUID] = None
    title: str
    category: str = "QUICK_REFERENCE"
    content_markdown: str = ""
    reference_tables_json: List[Dict[str, Any]] = Field(default_factory=list)
    ios_commands_json: List[Dict[str, str]] = Field(default_factory=list)
    display_order: int = 1


class CheatSheetRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    domain_id: UUID
    objective_id: Optional[UUID] = None
    title: str
    category: str
    content_markdown: str
    reference_tables_json: List[Dict[str, Any]] = Field(default_factory=list)
    ios_commands_json: List[Dict[str, str]] = Field(default_factory=list)
    display_order: int


class DomainExamCreate(BaseModel):
    domain_id: UUID
    title: str
    time_limit_minutes: int = 45
    passing_score_pct: float = 82.5
    question_count: int = 30
    is_published: bool = False


class ExamQuestionCreate(BaseModel):
    exam_id: UUID
    objective_id: Optional[UUID] = None
    boson_explanation_id: Optional[UUID] = None
    question_type: AssessmentQuestionType = AssessmentQuestionType.SINGLE_CHOICE
    prompt: str
    exhibits_json: List[Dict[str, Any]] = Field(default_factory=list)
    options_json: List[KnowledgeCheckOption] = Field(default_factory=list)
    correct_answers_json: List[str] = Field(default_factory=list)
    points: float = 1.0
    display_order: int = 1


class ExamQuestionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    exam_id: UUID
    objective_id: Optional[UUID] = None
    question_type: AssessmentQuestionType
    prompt: str
    exhibits_json: List[Dict[str, Any]] = Field(default_factory=list)
    options_json: List[Dict[str, Any]] = Field(default_factory=list)
    points: float
    display_order: int


class DomainExamDetailRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    domain_id: UUID
    title: str
    time_limit_minutes: int
    passing_score_pct: float
    question_count: int
    is_published: bool
    questions: List[ExamQuestionRead] = Field(default_factory=list)


# ==============================================================================
# Assessment Submission & Student Progress Tracking Contracts
# ==============================================================================

class KnowledgeCheckSubmission(BaseModel):
    student_id: str
    check_id: UUID
    selected_answers: List[str] = Field(default_factory=list)


class KnowledgeCheckEvaluationResult(BaseModel):
    check_id: UUID
    correct: bool
    correct_answers: List[str]
    boson_explanation: Optional[BosonExplanationRead] = None


class DomainExamSubmission(BaseModel):
    student_id: str
    exam_id: UUID
    answers: Dict[str, List[str]] = Field(default_factory=dict)  # question_id -> selected option keys


class ExamItemReview(BaseModel):
    question_id: UUID
    correct: bool
    selected_answers: List[str]
    correct_answers: List[str]
    boson_explanation: Optional[BosonExplanationRead] = None


class DomainExamEvaluationResult(BaseModel):
    exam_id: UUID
    student_id: str
    score_pct: float
    passing_score_pct: float
    passed: bool
    earned_points: float
    total_points: float
    item_reviews: List[ExamItemReview] = Field(default_factory=list)


class ProgressUpdateRequest(BaseModel):
    student_id: str
    domain_id: UUID
    artifact_type: ProgressArtifactType
    artifact_id: UUID
    xp_delta: int = 0


class StudentDomainProgressRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    student_id: str
    domain_id: UUID
    completed_lesson_ids_json: List[str] = Field(default_factory=list)
    completed_section_ids_json: List[str] = Field(default_factory=list)
    passed_check_ids_json: List[str] = Field(default_factory=list)
    mastered_flashcard_ids_json: List[str] = Field(default_factory=list)
    completed_guided_lab_ids_json: List[str] = Field(default_factory=list)
    completed_ts_lab_ids_json: List[str] = Field(default_factory=list)
    reviewed_interview_ids_json: List[str] = Field(default_factory=list)
    best_exam_score_pct: float
    exam_passed: bool
    domain_completion_pct: float
    total_xp_earned: int
    updated_at: datetime


class DomainCurriculumBundle(BaseModel):
    """Unified delivery payload containing all structural containers for a Domain."""

    domain: DomainRead
    objectives: List[LearningObjectiveRead] = Field(default_factory=list)
    lessons: List[LessonDetailRead] = Field(default_factory=list)
    flashcards: List[FlashcardRead] = Field(default_factory=list)
    guided_labs: List[GuidedLabRead] = Field(default_factory=list)
    troubleshooting_labs: List[TroubleshootingLabRead] = Field(default_factory=list)
    interview_questions: List[InterviewQuestionRead] = Field(default_factory=list)
    cheat_sheets: List[CheatSheetRead] = Field(default_factory=list)
    exams: List[DomainExamDetailRead] = Field(default_factory=list)
