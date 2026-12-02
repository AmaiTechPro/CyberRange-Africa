from __future__ import annotations

from typing import List
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.contracts.phase_e_interfaces import ScenarioGeneratorInterface
from app.ene.engines.fault_catalog import FAULT_CATALOG
from app.ene.engines.fault_engine import FaultEngine
from app.ene.models.phase_e_models import ENETroubleshootingScenario
from app.ene.repositories.phase_e_repositories import TroubleshootingRepository
from app.ene.schemas.phase_e_schemas import (
    BosonStyleExplanation,
    CCNADomain,
    FaultInjectionRequest,
    InjectedFaultRecord,
    ProgressiveHint,
    ScenarioGenerateRequest,
    ScenarioMode,
    TroubleshootingScenarioResponse,
)


class ScenarioGenerator(ScenarioGeneratorInterface):
    """
    Engine 10C: Generates CCNA Troubleshooting Scenarios in GUIDED (5-level progressive hints)
    or EXAM (zero hints, strict scoring) mode with Boson ExSim style post-submission reviews.
    """

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = TroubleshootingRepository(db)
        self.fault_engine = FaultEngine(db)

    def _build_5_tier_hints(self, faults: List[InjectedFaultRecord]) -> List[ProgressiveHint]:
        primary = faults[0]
        bp = FAULT_CATALOG[primary.fault_type]
        return [
            ProgressiveHint(
                level=1,
                title="Hint 1 — General Direction",
                content=f"Start by verifying end-to-end reachability and isolating where packet flow stops. Observed symptom: {bp.symptoms[0]}",
            ),
            ProgressiveHint(
                level=2,
                title="Hint 2 — Affected Technology",
                content=f"The fault resides within {primary.technology.value} ({primary.ccna_domain.value} — {primary.ccna_objective}).",
            ),
            ProgressiveHint(
                level=3,
                title="Hint 3 — Affected Device & Interface",
                content=f"Focus your investigation on device {', '.join(primary.affected_devices)}"
                + (f" interface {primary.affected_interface}." if primary.affected_interface else "."),
            ),
            ProgressiveHint(
                level=4,
                title="Hint 4 — Likely Verification Command",
                content=f"Run '{bp.investigation_commands[0]}' on {primary.affected_devices[0]} to inspect the misconfiguration.",
            ),
            ProgressiveHint(
                level=5,
                title="Hint 5 — Almost Complete Answer",
                content=f"Root cause is '{bp.title}'. Remediation: {bp.expected_fixes[0]}.",
            ),
        ]

    def _build_boson_explanation(self, faults: List[InjectedFaultRecord]) -> BosonStyleExplanation:
        primary = faults[0]
        bp = FAULT_CATALOG[primary.fault_type]
        all_fixes: List[str] = []
        all_verifs: List[str] = []
        all_objectives: List[str] = []
        for f in faults:
            fbp = FAULT_CATALOG[f.fault_type]
            all_fixes.extend(fbp.expected_fixes)
            all_verifs.extend(fbp.verification_commands)
            all_objectives.append(f"{fbp.ccna_domain.value}: {fbp.ccna_objective}")

        return BosonStyleExplanation(
            problem_summary=f"{bp.title} on {', '.join(primary.affected_devices)}",
            root_cause=f"{primary.fault_type.value} ({bp.title})",
            why_root_cause_broke_network=bp.why_it_breaks,
            correct_solution=list(dict.fromkeys(all_fixes)),
            verification_steps=list(dict.fromkeys(all_verifs)),
            why_alternative_fixes_fail=bp.why_alternatives_fail,
            cisco_exam_tips=bp.exam_tips,
            related_objectives=list(dict.fromkeys(all_objectives)),
        )

    def _to_response(self, row: ENETroubleshootingScenario, include_answers: bool = True) -> TroubleshootingScenarioResponse:
        hints = [ProgressiveHint.model_validate(h) for h in row.progressive_hints_json] if row.mode == ScenarioMode.GUIDED.value else []
        return TroubleshootingScenarioResponse(
            id=row.id,
            session_id=row.session_id,
            title=row.title,
            mode=ScenarioMode(row.mode),
            difficulty=row.difficulty,  # type: ignore[arg-type]
            ccna_domain=CCNADomain(row.ccna_domain),
            ccna_objective=row.ccna_objective,
            status=row.status,
            expected_symptoms=row.expected_symptoms_json,
            injected_faults=[InjectedFaultRecord.model_validate(f) for f in row.injected_faults_json] if include_answers else [],
            progressive_hints=hints,
            boson_explanation=BosonStyleExplanation.model_validate(row.boson_explanation_json) if include_answers else None,
            created_at=row.created_at,
            resolved_at=row.resolved_at,
        )

    async def generate_scenario(self, request: ScenarioGenerateRequest) -> TroubleshootingScenarioResponse:
        injected = await self.fault_engine.inject_faults(
            FaultInjectionRequest(
                session_id=request.session_id,
                injection_mode="MULTI_FAULT" if request.fault_count > 1 else "OBJECTIVE",
                fault_types=request.fault_types,
                technology=request.technology,
                ccna_domain=request.ccna_domain,
                fault_count=request.fault_count,
            )
        )

        primary = injected[0]
        bp = FAULT_CATALOG[primary.fault_type]
        title = (
            f"CCNA Troubleshooting Lab: {bp.title}"
            if len(injected) == 1
            else f"Multi-Fault Enterprise Ticket ({len(injected)} Faults — {bp.ccna_domain.value})"
        )

        symptoms: List[str] = []
        investigations: List[str] = []
        fixes: List[dict] = []
        verifications: List[str] = []
        for f in injected:
            symptoms.extend(f.expected_symptoms)
            investigations.extend(f.expected_investigation)
            fixes.append({"fault_id": str(f.fault_id), "fault_type": f.fault_type.value, "fixes": f.expected_fixes})
            verifications.extend(f.expected_verification)

        hints = self._build_5_tier_hints(injected)
        boson = self._build_boson_explanation(injected)

        scenario_row = ENETroubleshootingScenario(
            session_id=request.session_id,
            title=title,
            mode=request.mode.value,
            difficulty=request.difficulty.value,
            ccna_domain=primary.ccna_domain.value,
            ccna_objective=primary.ccna_objective,
            status="ACTIVE",
            injected_faults_json=[f.model_dump(mode="json") for f in injected],
            expected_symptoms_json=list(dict.fromkeys(symptoms)),
            expected_investigation_json=list(dict.fromkeys(investigations)),
            expected_fixes_json=fixes,
            expected_verification_json=list(dict.fromkeys(verifications)),
            progressive_hints_json=[h.model_dump(mode="json") for h in hints],
            boson_explanation_json=boson.model_dump(mode="json"),
        )
        saved = await self.repo.save_scenario(scenario_row)
        await self.db.commit()

        # In EXAM mode, withhold fault answers & hints until submission
        return self._to_response(saved, include_answers=(request.mode == ScenarioMode.GUIDED))

    async def get_progressive_hint(self, scenario_id: UUID, level: int) -> ProgressiveHint:
        scenario = await self.repo.get_scenario(scenario_id)
        if not scenario:
            raise ValueError(f"Scenario '{scenario_id}' not found.")
        if scenario.mode == ScenarioMode.EXAM.value:
            raise PermissionError("Hints are disabled in EXAM mode.")
        if level < 1 or level > 5:
            raise ValueError("Hint level must be between 1 and 5.")
        hints = [ProgressiveHint.model_validate(h) for h in scenario.progressive_hints_json]
        return next(h for h in hints if h.level == level)
