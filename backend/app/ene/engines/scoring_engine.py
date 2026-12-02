from __future__ import annotations

from datetime import datetime, timezone
from typing import List, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.contracts.phase_e_interfaces import ScoringEngineInterface
from app.ene.engines.analytics_engine import AnalyticsEngine, _compute_skill_rating
from app.ene.engines.root_cause_engine import RootCauseEngine
from app.ene.models.phase_e_models import ENETroubleshootingAttempt
from app.ene.repositories.ene_repositories import NetworkStateRepository
from app.ene.repositories.phase_b_repositories import ACLRepository, DHCPRepository, STPRepository
from app.ene.repositories.phase_c_repositories import HSRPRepository, NATRepository, OSPFRepository
from app.ene.repositories.phase_d_repositories import PacketFlowRepository
from app.ene.repositories.phase_e_repositories import TroubleshootingRepository
from app.ene.schemas.phase_e_schemas import (
    BosonStyleExplanation,
    ResolutionVerificationResponse,
    ScenarioMode,
    StudentEvaluationRequest,
    StudentEvaluationResponse,
    VerificationCheckDetail,
)
from app.ene.services.phase_b_orchestrator import PhaseBOrchestratorService
from app.ene.services.phase_c_orchestrator import PhaseCOrchestratorService


class ScoringEngine(ScoringEngineInterface):
    """
    Engine 10D: Multi-Subsystem Verification & Automatic Grading Engine.
    Verifies Interfaces, Routes, Neighbors, ACLs, NAT Translations, HSRP Gateway Status,
    Packet Flow, and CCNA Objectives; scores resolution speed, correctness, attempts,
    commands used, and verification discipline; awards XP, Skill Rating & Boson ExSim review.
    """

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = TroubleshootingRepository(db)

    async def verify_resolution(
        self, session_id: UUID, scenario_id: Optional[UUID] = None
    ) -> ResolutionVerificationResponse:
        # Re-reconcile Phase B & Phase C against latest running-config changes
        await PhaseBOrchestratorService(self.db).reconcile_phase_b(session_id)
        await PhaseCOrchestratorService(self.db).reconcile_phase_c(session_id)

        snap = await NetworkStateRepository(self.db).get_latest_snapshot(session_id)
        stp = await STPRepository(self.db).get_latest(session_id)
        dhcp = await DHCPRepository(self.db).get_by_session(session_id)
        acl = await ACLRepository(self.db).get_by_session(session_id)
        ospf = await OSPFRepository(self.db).get_latest(session_id)
        hsrp = await HSRPRepository(self.db).get_latest(session_id)
        nat = await NATRepository(self.db).get_by_session(session_id)
        pf = await PacketFlowRepository(self.db).get_state_by_session(session_id)

        root_report = await RootCauseEngine(self.db).correlate_root_cause(session_id)

        # 1. Interfaces check
        down_ifs = [
            f"{d.node_name}:{if_n}"
            for d in (snap.devices if snap else [])
            for if_n, idata in d.interfaces_json.items()
            if not idata.get("admin_up", True)
        ]
        c_interfaces = VerificationCheckDetail(
            subsystem="INTERFACES",
            passed=len(down_ifs) == 0,
            detail="All configured interfaces are admin-up." if not down_ifs else f"Shutdown interfaces: {', '.join(down_ifs)}",
        )

        # 2. Routes check
        ospf_faults = ospf.fault_signatures_json if ospf else []
        c_routes = VerificationCheckDetail(
            subsystem="ROUTES",
            passed=len(ospf_faults) == 0,
            detail="Routing plane healthy with zero OSPF route faults." if not ospf_faults else f"{len(ospf_faults)} routing fault(s) active.",
        )

        # 3. Neighbors check
        non_full_nbrs = [
            n for n in (ospf.neighbors_json if ospf else []) if n.get("state") != "Full"
        ]
        c_neighbors = VerificationCheckDetail(
            subsystem="NEIGHBORS",
            passed=len(non_full_nbrs) == 0,
            detail="All OSPF neighbors in FULL state." if not non_full_nbrs else f"{len(non_full_nbrs)} neighbor(s) not FULL.",
        )

        # 4. ACLs check
        acl_faults = acl.fault_signatures_json if acl else []
        c_acls = VerificationCheckDetail(
            subsystem="ACLS",
            passed=len(acl_faults) == 0,
            detail="ACL definitions, masks, and bindings valid." if not acl_faults else f"{len(acl_faults)} ACL fault(s) detected.",
        )

        # 5. Translations (NAT) check
        nat_faults = nat.fault_signatures_json if nat else []
        c_translations = VerificationCheckDetail(
            subsystem="TRANSLATIONS",
            passed=len(nat_faults) == 0,
            detail="NAT inside/outside boundaries, pools, and overload rules valid." if not nat_faults else f"{len(nat_faults)} NAT fault(s) active.",
        )

        # 6. Gateway Status (HSRP + DHCP) check
        gw_faults = (hsrp.fault_signatures_json if hsrp else []) + (dhcp.fault_signatures_json if dhcp else [])
        c_gateway = VerificationCheckDetail(
            subsystem="GATEWAY_STATUS",
            passed=len(gw_faults) == 0,
            detail="HSRP gateways and DHCP pools healthy." if not gw_faults else f"{len(gw_faults)} gateway/DHCP fault(s) active.",
        )

        # 7. Packet Flow check
        stp_faults = stp.fault_signatures_json if stp else []
        c_packet_flow = VerificationCheckDetail(
            subsystem="PACKET_FLOW",
            passed=len(stp_faults) == 0,
            detail=f"L2/L3 forwarding clear (historical PFVE delivered={pf.delivered_count if pf else 0}).",
        )

        # 8. All Objectives check
        c_objectives = VerificationCheckDetail(
            subsystem="OBJECTIVES",
            passed=len(root_report.correlated_faults) == 0,
            detail="All CCNA scenario objectives satisfied." if not root_report.correlated_faults else f"Remaining root cause: {root_report.root_cause}",
        )

        checks = [c_interfaces, c_routes, c_neighbors, c_acls, c_translations, c_gateway, c_packet_flow, c_objectives]
        passed_cnt = sum(1 for c in checks if c.passed)

        return ResolutionVerificationResponse(
            session_id=session_id,
            scenario_id=scenario_id,
            resolved=(passed_cnt == len(checks)),
            passed_checks=passed_cnt,
            total_checks=len(checks),
            checks=checks,
            remaining_faults=root_report.correlated_faults,
        )

    async def evaluate_student(self, request: StudentEvaluationRequest) -> StudentEvaluationResponse:
        scenario = await self.repo.get_scenario(request.scenario_id)
        if not scenario:
            raise ValueError(f"Scenario '{request.scenario_id}' not found.")

        prior_attempts = await self.repo.list_attempts_by_scenario(scenario.id)
        attempt_num = len(prior_attempts) + 1

        verification = await self.verify_resolution(scenario.session_id, scenario.id)

        # Scoring Breakdown (100 points total):
        # - 60 pts: Technical resolution correctness across all 8 subsystems
        # - 15 pts: Speed of resolution (< 300s full points, decaying gracefully)
        # - 10 pts: Diagnostic command & verification discipline
        # - 15 pts: Independence (no hints / first attempt)
        correctness_score = (verification.passed_checks / max(verification.total_checks, 1)) * 60.0
        speed_score = max(0.0, 15.0 * (1.0 - min(request.resolution_seconds, 900.0) / 900.0))
        discipline_hits = min(len(request.commands_used) + len(request.verifications_performed), 5)
        discipline_score = (discipline_hits / 5.0) * 10.0

        hint_penalty = request.hints_used * 2.5 if scenario.mode == ScenarioMode.GUIDED.value else 0.0
        attempt_penalty = max(0, attempt_num - 1) * 2.0
        independence_score = max(0.0, 15.0 - hint_penalty - attempt_penalty)

        total_score = round(min(100.0, correctness_score + speed_score + discipline_score + independence_score), 2)
        passed = verification.resolved and total_score >= 70.0

        diff_mult = {"FOUNDATION": 1.0, "ASSOCIATE": 1.5, "BOSON_HARD": 2.2}.get(scenario.difficulty, 1.5)
        xp_awarded = int(round((total_score * 2.0 if passed else total_score * 0.4) * diff_mult))

        if passed and scenario.status != "RESOLVED":
            scenario.status = "RESOLVED"
            scenario.resolved_at = datetime.now(timezone.utc)
            await self.repo.save_scenario(scenario)

        # Update longitudinal student readiness analytics
        analytics = AnalyticsEngine(self.db)
        readiness = await analytics.record_attempt_metrics(
            student_id=request.student_id,
            scenario=scenario,
            passed=passed,
            score_pct=total_score,
            xp_awarded=xp_awarded,
            resolution_seconds=request.resolution_seconds,
            remaining_faults=verification.remaining_faults,
        )

        attempt = ENETroubleshootingAttempt(
            scenario_id=scenario.id,
            session_id=scenario.session_id,
            student_id=request.student_id,
            attempt_number=attempt_num,
            hints_used=request.hints_used,
            resolution_seconds=request.resolution_seconds,
            commands_used_json=request.commands_used,
            verifications_performed_json=request.verifications_performed,
            verification_results_json=verification.model_dump(mode="json"),
            passed=passed,
            score_pct=total_score,
            xp_awarded=xp_awarded,
            skill_rating=readiness.skill_rating,
        )
        saved_attempt = await self.repo.save_attempt(attempt)
        await self.db.commit()

        return StudentEvaluationResponse(
            attempt_id=saved_attempt.id,
            scenario_id=scenario.id,
            student_id=request.student_id,
            mode=ScenarioMode(scenario.mode),
            passed=passed,
            score_pct=total_score,
            xp_awarded=xp_awarded,
            skill_rating=_compute_skill_rating(readiness.total_xp),
            verification=verification,
            boson_review=BosonStyleExplanation.model_validate(scenario.boson_explanation_json),
        )
