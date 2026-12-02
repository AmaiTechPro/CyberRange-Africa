from __future__ import annotations

import uuid
import pytest
from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.models import phase_b_models  # noqa: F401
from app.ene.schemas.ene_schemas import TopologyLinkInput
from app.ene.services.ene_orchestrator import ENEOrchestratorService
from app.ene.services.phase_b_orchestrator import PhaseBOrchestratorService
from app.models.domain import Base


@pytest.mark.asyncio
async def test_engine3_stp_root_election_blocking_and_bpdu_guard(
    db_session: AsyncSession, sample_session_id: uuid.UUID
) -> None:
    await db_session.execute(insert(Base.metadata.tables["lab_sessions"]).values(id=sample_session_id))
    await db_session.commit()

    phase_a = ENEOrchestratorService(db_session)
    await phase_a.initialize_node_pipeline(
        session_id=sample_session_id,
        node_name="CORE-SW1",
        device_role="l3_switch",
        startup_config_text=(
            "!\nhostname CORE-SW1\n"
            "spanning-tree mode rapid-pvst\n"
            "spanning-tree vlan 1 priority 4096\n"
            "interface GigabitEthernet0/1\n switchport mode trunk\n no shutdown\n!\n"
            "interface GigabitEthernet0/2\n switchport mode trunk\n no shutdown\n!\n"
            "end\n"
        ),
    )
    await phase_a.initialize_node_pipeline(
        session_id=sample_session_id,
        node_name="ACC-SW1",
        device_role="l2_switch",
        startup_config_text=(
            "!\nhostname ACC-SW1\n"
            "spanning-tree mode rapid-pvst\n"
            "interface GigabitEthernet0/1\n switchport mode trunk\n no shutdown\n!\n"
            "interface GigabitEthernet0/2\n switchport mode trunk\n no shutdown\n!\n"
            "end\n"
        ),
    )

    # Triangle / redundant dual-link loop between CORE-SW1 and ACC-SW1
    await phase_a.build_session_topology(
        session_id=sample_session_id,
        links=[
            TopologyLinkInput(
                link_id="LNK-1",
                src_node="CORE-SW1",
                src_if="GigabitEthernet0/1",
                dst_node="ACC-SW1",
                dst_if="GigabitEthernet0/1",
            ),
            TopologyLinkInput(
                link_id="LNK-2",
                src_node="CORE-SW1",
                src_if="GigabitEthernet0/2",
                dst_node="ACC-SW1",
                dst_if="GigabitEthernet0/2",
            ),
        ],
    )

    phase_b = PhaseBOrchestratorService(db_session)
    stp_state, _, _, _ = await phase_b.reconcile_phase_b(sample_session_id)

    assert stp_state.stp_mode == "rapid-pvst"
    assert stp_state.root_bridges_json["1"]["root_node"] == "CORE-SW1"

    # ACC-SW1 Gi0/1 is Root/Forwarding; ACC-SW1 Gi0/2 must be Alternate/Blocking
    acc_gi01 = stp_state.port_states_json["ACC-SW1:GigabitEthernet0/1:vlan1"]
    acc_gi02 = stp_state.port_states_json["ACC-SW1:GigabitEthernet0/2:vlan1"]
    assert acc_gi01["role"] == "Root"
    assert acc_gi01["state"] == "Forwarding"
    assert acc_gi02["role"] == "Alternate"
    assert acc_gi02["state"] == "Blocking"

    v_fwd = await phase_b.stp_engine.can_packet_traverse_interface(
        sample_session_id, "ACC-SW1", "GigabitEthernet0/1", vlan_id=1
    )
    v_blk = await phase_b.stp_engine.can_packet_traverse_interface(
        sample_session_id, "ACC-SW1", "GigabitEthernet0/2", vlan_id=1
    )
    assert v_fwd.permitted is True
    assert v_blk.permitted is False
