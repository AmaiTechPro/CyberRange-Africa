from __future__ import annotations

import uuid
import pytest
from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.domain import Base
from app.ene.schemas.ene_schemas import TopologyLinkInput
from app.ene.services.ene_orchestrator import ENEOrchestratorService


@pytest.mark.asyncio
async def test_engine2_builds_l2_l3_graph_and_toggles_link_state(
    db_session: AsyncSession, sample_session_id: uuid.UUID
) -> None:
    await db_session.execute(insert(Base.metadata.tables["lab_sessions"]).values(id=sample_session_id))
    await db_session.commit()

    orch = ENEOrchestratorService(db_session)
    await orch.initialize_node_pipeline(
        session_id=sample_session_id,
        node_name="CORE-SW1",
        device_role="l3_switch",
        startup_config_text="!\nhostname CORE-SW1\ninterface GigabitEthernet0/1\n switchport mode trunk\n switchport trunk native vlan 99\n!\nend\n",
    )
    await orch.initialize_node_pipeline(
        session_id=sample_session_id,
        node_name="ACC-SW1",
        device_role="l2_switch",
        startup_config_text="!\nhostname ACC-SW1\ninterface GigabitEthernet0/1\n switchport mode trunk\n switchport trunk native vlan 1\n!\nend\n",
    )

    graph = await orch.build_session_topology(
        session_id=sample_session_id,
        links=[
            TopologyLinkInput(
                link_id="LNK-CORE1-ACC1",
                src_node="CORE-SW1",
                src_if="GigabitEthernet0/1",
                dst_node="ACC-SW1",
                dst_if="GigabitEthernet0/1",
            )
        ],
    )
    assert len(graph.links) == 1
    assert graph.links[0].oper_up is True
    assert graph.links[0].l2_attributes_json["native_vlan_mismatch"] is True

    toggled = await orch.toggle_topology_link(
        session_id=sample_session_id, link_id="LNK-CORE1-ACC1", admin_up=False
    )
    assert toggled.links[0].admin_up is False
    assert toggled.links[0].oper_up is False
