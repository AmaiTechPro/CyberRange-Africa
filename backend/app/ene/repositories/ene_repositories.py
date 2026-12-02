from __future__ import annotations

from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.ene.models.ene_models import (
    ENECommandHistory,
    ENEConfigRegistry,
    ENEConfigRevision,
    ENEDeviceState,
    ENENetworkSnapshot,
    ENETopologyGraph,
    ENETopologyLink,
)


class ConfigRegistryRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_by_session_and_node(
        self, session_id: UUID, node_name: str
    ) -> Optional[ENEConfigRegistry]:
        stmt = (
            select(ENEConfigRegistry)
            .where(
                ENEConfigRegistry.session_id == session_id,
                ENEConfigRegistry.node_name == node_name,
            )
            .options(
                selectinload(ENEConfigRegistry.revisions),
                selectinload(ENEConfigRegistry.commands),
            )
        )
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def list_by_session(self, session_id: UUID) -> List[ENEConfigRegistry]:
        stmt = (
            select(ENEConfigRegistry)
            .where(ENEConfigRegistry.session_id == session_id)
            .order_by(ENEConfigRegistry.node_name.asc())
        )
        res = await self.db.execute(stmt)
        return list(res.scalars().all())

    async def save_registry(self, registry: ENEConfigRegistry) -> ENEConfigRegistry:
        self.db.add(registry)
        await self.db.flush()
        await self.db.refresh(registry)
        return registry

    async def add_revision(self, revision: ENEConfigRevision) -> ENEConfigRevision:
        self.db.add(revision)
        await self.db.flush()
        await self.db.refresh(revision)
        return revision

    async def get_revision(
        self, registry_id: UUID, revision_number: int
    ) -> Optional[ENEConfigRevision]:
        stmt = select(ENEConfigRevision).where(
            ENEConfigRevision.registry_id == registry_id,
            ENEConfigRevision.revision_number == revision_number,
        )
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def next_command_sequence(self, registry_id: UUID) -> int:
        stmt = select(func.coalesce(func.max(ENECommandHistory.sequence_num), 0)).where(
            ENECommandHistory.registry_id == registry_id
        )
        res = await self.db.execute(stmt)
        return int(res.scalar_one()) + 1

    async def append_command(self, entry: ENECommandHistory) -> ENECommandHistory:
        self.db.add(entry)
        await self.db.flush()
        return entry


class NetworkStateRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def next_snapshot_revision(self, session_id: UUID) -> int:
        stmt = select(func.coalesce(func.max(ENENetworkSnapshot.revision), 0)).where(
            ENENetworkSnapshot.session_id == session_id
        )
        res = await self.db.execute(stmt)
        return int(res.scalar_one()) + 1

    async def get_latest_snapshot(self, session_id: UUID) -> Optional[ENENetworkSnapshot]:
        stmt = (
            select(ENENetworkSnapshot)
            .where(ENENetworkSnapshot.session_id == session_id)
            .order_by(desc(ENENetworkSnapshot.revision))
            .limit(1)
            .options(selectinload(ENENetworkSnapshot.devices))
        )
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def save_snapshot(
        self,
        snapshot: ENENetworkSnapshot,
        devices: List[ENEDeviceState],
    ) -> ENENetworkSnapshot:
        snapshot.devices = devices
        self.db.add(snapshot)
        await self.db.flush()
        stmt = (
            select(ENENetworkSnapshot)
            .where(ENENetworkSnapshot.id == snapshot.id)
            .options(selectinload(ENENetworkSnapshot.devices))
        )
        res = await self.db.execute(stmt)
        return res.scalar_one()


class TopologyRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def get_graph_by_session(self, session_id: UUID) -> Optional[ENETopologyGraph]:
        stmt = (
            select(ENETopologyGraph)
            .where(ENETopologyGraph.session_id == session_id)
            .options(selectinload(ENETopologyGraph.links))
        )
        res = await self.db.execute(stmt)
        return res.scalar_one_or_none()

    async def save_graph(
        self,
        graph: ENETopologyGraph,
        links: Optional[List[ENETopologyLink]] = None,
    ) -> ENETopologyGraph:
        if links is not None:
            graph.links = links
        self.db.add(graph)
        await self.db.flush()
        stmt = (
            select(ENETopologyGraph)
            .where(ENETopologyGraph.id == graph.id)
            .options(selectinload(ENETopologyGraph.links))
        )
        res = await self.db.execute(stmt)
        return res.scalar_one()
