from __future__ import annotations

from typing import Any, Dict, List

from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.contracts.phase_e_interfaces import AnalyticsEngineInterface
from app.ene.models.phase_e_models import ENEStudentReadiness, ENETroubleshootingScenario
from app.ene.repositories.phase_e_repositories import TroubleshootingRepository
from app.ene.schemas.phase_e_schemas import SkillRating, StudentReadinessResponse


def _compute_skill_rating(total_xp: int) -> SkillRating:
    if total_xp >= 2500:
        return SkillRating.CCNA_MASTER
    if total_xp >= 1200:
        return SkillRating.SENIOR_ENGINEER
    if total_xp >= 500:
        return SkillRating.ASSOCIATE_ENGINEER
    if total_xp >= 150:
        return SkillRating.TECHNICIAN
    return SkillRating.APPRENTICE


class AnalyticsEngine(AnalyticsEngineInterface):
    """
    Engine 10E: Longitudinal CCNA Readiness & Weak-Area Analytics Engine.
    Tracks OSPF, ACL, DHCP, STP, HSRP, and NAT readiness scores, average resolution
    time, error frequency, and certification readiness index.
    """

    TRACKED_TECHS = ("OSPF", "ACL", "DHCP", "STP", "HSRP", "NAT")

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = TroubleshootingRepository(db)

    async def record_attempt_metrics(
        self,
        student_id: str,
        scenario: ENETroubleshootingScenario,
        passed: bool,
        score_pct: float,
        xp_awarded: int,
        resolution_seconds: float,
        remaining_faults: List[Dict[str, Any]],
    ) -> ENEStudentReadiness:
        row = await self.repo.get_readiness(student_id)
        if not row:
            row = ENEStudentReadiness(
                student_id=student_id,
                total_xp=0,
                skill_rating=SkillRating.APPRENTICE.value,
                scenarios_completed=0,
                avg_resolution_seconds=0.0,
                overall_readiness_pct=0.0,
                technology_scores_json={t: 50.0 for t in self.TRACKED_TECHS},
                error_frequency_json={},
                weak_areas_json=[],
            )

        row.total_xp += xp_awarded
        row.skill_rating = _compute_skill_rating(row.total_xp).value

        prev_n = row.scenarios_completed
        if passed:
            row.scenarios_completed = prev_n + 1
            row.avg_resolution_seconds = round(
                ((row.avg_resolution_seconds * prev_n) + resolution_seconds) / row.scenarios_completed, 2
            )

        tech_scores = dict(row.technology_scores_json or {t: 50.0 for t in self.TRACKED_TECHS})
        err_freq = dict(row.error_frequency_json or {})

        for f in scenario.injected_faults_json:
            tech = f.get("technology", "OSPF")
            if tech == "LAYER1":
                tech = "STP"
            if tech in tech_scores:
                old_val = float(tech_scores[tech])
                tech_scores[tech] = round((old_val * 0.6) + (score_pct * 0.4), 2)

        for rf in remaining_faults:
            code = rf.get("fault_code", "UNKNOWN")
            err_freq[code] = err_freq.get(code, 0) + 1

        weak = [t for t, sc in tech_scores.items() if float(sc) < 75.0]
        overall = round(sum(float(v) for v in tech_scores.values()) / len(self.TRACKED_TECHS), 2)

        row.technology_scores_json = tech_scores
        row.error_frequency_json = err_freq
        row.weak_areas_json = weak
        row.overall_readiness_pct = overall

        return await self.repo.save_readiness(row)

    async def get_student_readiness(self, student_id: str) -> StudentReadinessResponse:
        row = await self.repo.get_readiness(student_id)
        if not row:
            return StudentReadinessResponse(
                student_id=student_id,
                total_xp=0,
                skill_rating=SkillRating.APPRENTICE,
                scenarios_completed=0,
                avg_resolution_seconds=0.0,
                overall_readiness_pct=0.0,
                ospf_readiness=0.0,
                acl_readiness=0.0,
                dhcp_readiness=0.0,
                stp_readiness=0.0,
                hsrp_readiness=0.0,
                nat_readiness=0.0,
                weak_areas=list(self.TRACKED_TECHS),
                most_common_errors={},
            )

        ts = row.technology_scores_json
        return StudentReadinessResponse(
            student_id=row.student_id,
            total_xp=row.total_xp,
            skill_rating=SkillRating(row.skill_rating),
            scenarios_completed=row.scenarios_completed,
            avg_resolution_seconds=row.avg_resolution_seconds,
            overall_readiness_pct=row.overall_readiness_pct,
            ospf_readiness=float(ts.get("OSPF", 0.0)),
            acl_readiness=float(ts.get("ACL", 0.0)),
            dhcp_readiness=float(ts.get("DHCP", 0.0)),
            stp_readiness=float(ts.get("STP", 0.0)),
            hsrp_readiness=float(ts.get("HSRP", 0.0)),
            nat_readiness=float(ts.get("NAT", 0.0)),
            weak_areas=row.weak_areas_json,
            most_common_errors=row.error_frequency_json,
        )
