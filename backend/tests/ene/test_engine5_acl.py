from __future__ import annotations

import uuid
import pytest
from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.models import phase_b_models  # noqa: F401
from app.ene.schemas.phase_b_schemas import ACLPacketEvalRequest
from app.ene.services.ene_orchestrator import ENEOrchestratorService
from app.ene.services.phase_b_orchestrator import PhaseBOrchestratorService
from app.models.domain import Base


@pytest.mark.asyncio
async def test_engine5_acl_top_down_first_match_and_implicit_deny(
    db_session: AsyncSession, sample_session_id: uuid.UUID
) -> None:
    await db_session.execute(insert(Base.metadata.tables["lab_sessions"]).values(id=sample_session_id))
    await db_session.commit()

    phase_a = ENEOrchestratorService(db_session)
    await phase_a.initialize_node_pipeline(
        session_id=sample_session_id,
        node_name="EDGE-R1",
        device_role="router",
        startup_config_text=(
            "!\nhostname EDGE-R1\n"
            "interface GigabitEthernet0/1\n ip address 10.10.10.1 255.255.255.0\n ip access-group CORP_IN in\n no shutdown\n!\n"
            "ip access-list extended CORP_IN\n"
            " permit tcp 10.10.10.0 0.0.0.255 any eq 443\n"
            " deny tcp 10.10.10.0 0.0.0.255 any eq 23\n"
            "!\n"
            "end\n"
        ),
    )

    phase_b = PhaseBOrchestratorService(db_session)
    await phase_b.reconcile_phase_b(sample_session_id)

    # 1. HTTPS allowed by ACE 10
    res_https = await phase_b.acl_engine.evaluate_packet(
        sample_session_id,
        ACLPacketEvalRequest(
            node_name="EDGE-R1",
            interface="GigabitEthernet0/1",
            direction="in",
            protocol="tcp",
            src_ip="10.10.10.50",
            dst_ip="8.8.8.8",
            dst_port=443,
        ),
    )
    assert res_https.verdict.permitted is True
    assert res_https.verdict.action == "PERMIT"

    # 2. ICMP ping dropped by implicit deny any any
    res_icmp = await phase_b.acl_engine.evaluate_packet(
        sample_session_id,
        ACLPacketEvalRequest(
            node_name="EDGE-R1",
            interface="GigabitEthernet0/1",
            direction="in",
            protocol="icmp",
            src_ip="10.10.10.50",
            dst_ip="8.8.8.8",
        ),
    )
    assert res_icmp.verdict.permitted is False
    assert res_icmp.verdict.action == "DENY_IMPLICIT"
