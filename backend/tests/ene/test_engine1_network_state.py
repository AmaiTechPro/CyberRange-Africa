from __future__ import annotations

import uuid
import pytest
from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.domain import Base
from app.ene.engines.config_registry_engine import ConfigurationRegistryEngine
from app.ene.engines.network_state_engine import NetworkStateEngine


@pytest.mark.asyncio
async def test_engine1_derives_connected_and_static_rib_from_engine0(
    db_session: AsyncSession, sample_session_id: uuid.UUID
) -> None:
    await db_session.execute(insert(Base.metadata.tables["lab_sessions"]).values(id=sample_session_id))
    await db_session.commit()

    engine0 = ConfigurationRegistryEngine(db_session)
    engine1 = NetworkStateEngine(db_session)

    await engine0.initialize_device(
        session_id=sample_session_id,
        node_name="EDGE-R1",
        startup_config_text=(
            "!\nhostname EDGE-R1\n"
            "interface GigabitEthernet0/0\n ip address 192.168.10.1 255.255.255.0\n no shutdown\n!\n"
            "ip route 0.0.0.0 0.0.0.0 192.168.10.254\n"
            "end\n"
        ),
    )
    snap = await engine1.reconcile_session(session_id=sample_session_id, trigger_source="unit_test")
    assert snap.revision == 1
    assert len(snap.devices) == 1

    dev = snap.devices[0]
    prefixes = {r["prefix"]: r["protocol"] for r in dev.rib_json}
    assert prefixes["192.168.10.0/24"] == "C"
    assert prefixes["0.0.0.0/0"] == "S*"
