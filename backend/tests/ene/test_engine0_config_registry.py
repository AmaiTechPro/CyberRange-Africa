from __future__ import annotations

import uuid
import pytest
from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.domain import Base
from app.ene.engines.config_registry_engine import ConfigurationRegistryEngine


@pytest.mark.asyncio
async def test_engine0_running_vs_startup_reload_and_rollback(
    db_session: AsyncSession, sample_session_id: uuid.UUID
) -> None:
    await db_session.execute(insert(Base.metadata.tables["lab_sessions"]).values(id=sample_session_id))
    await db_session.commit()

    engine0 = ConfigurationRegistryEngine(db_session)

    # 1. Initialize R1 with clean startup-config
    reg = await engine0.initialize_device(
        session_id=sample_session_id,
        node_name="R1",
        device_role="router",
        startup_config_text="!\nhostname R1\ninterface GigabitEthernet0/0\n ip address 10.0.0.1 255.255.255.252\n no shutdown\n!\nend\n",
    )
    assert reg.is_dirty is False
    assert reg.running_hash == reg.startup_hash
    assert reg.current_revision == 1

    # 2. Apply CLI commands -> mutates running-config ONLY (is_dirty becomes True)
    reg = await engine0.apply_commands(
        session_id=sample_session_id,
        node_name="R1",
        commands=[
            "interface Loopback0",
            "ip address 1.1.1.1 255.255.255.255",
            "router ospf 1",
            "router-id 1.1.1.1",
            "network 10.0.0.0 0.0.0.3 area 0",
        ],
    )
    assert reg.is_dirty is True
    assert "1.1.1.1" in reg.running_config_text
    assert "1.1.1.1" not in reg.startup_config_text
    assert reg.current_revision == 2

    # 3. Reload discards unsaved running-config and restores startup-config
    reg = await engine0.reload_device(session_id=sample_session_id, node_name="R1")
    assert reg.is_dirty is False
    assert "1.1.1.1" not in reg.running_config_text
    assert reg.running_hash == reg.startup_hash

    # 4. Rollback to revision 2 restores OSPF & Loopback0, then write memory commits to NVRAM
    reg = await engine0.rollback_to_revision(
        session_id=sample_session_id, node_name="R1", target_revision=2
    )
    assert reg.is_dirty is True
    assert "1.1.1.1" in reg.running_config_text

    await engine0.copy_running_to_startup(session_id=sample_session_id, node_name="R1")
    refreshed = await engine0.repo.get_by_session_and_node(sample_session_id, "R1")
    assert refreshed is not None
    assert refreshed.is_dirty is False
    assert "1.1.1.1" in refreshed.startup_config_text
