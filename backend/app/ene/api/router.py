from __future__ import annotations

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.db.session import get_db
from app.ene.repositories.ene_repositories import (
    ConfigRegistryRepository,
    NetworkStateRepository,
    TopologyRepository,
)
from app.ene.schemas.ene_schemas import (
    CommandHistoryResponse,
    ConfigApplyCommandRequest,
    ConfigCommitRequest,
    ConfigInitializeNodeRequest,
    ConfigRegistryResponse,
    ConfigReloadRequest,
    ConfigRevisionResponse,
    ConfigRollbackRequest,
    ENEPipelineExecutionResponse,
    NetworkSnapshotResponse,
    ReconcileNetworkStateRequest,
    TopologyBuildRequest,
    TopologyGraphResponse,
    TopologyLinkToggleRequest,
)
from app.ene.services.ene_orchestrator import ENEOrchestratorService

router = APIRouter(prefix="/ene", tags=["Enterprise Networking Engine"])


# ==============================================================================
# Engine 0: Configuration Registry Endpoints
# ==============================================================================

@router.post(
    "/sessions/{session_id}/config/nodes",
    response_model=ENEPipelineExecutionResponse,
    status_code=status.HTTP_201_CREATED,
)
async def initialize_device_config(
    session_id: UUID,
    body: ConfigInitializeNodeRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    orch = ENEOrchestratorService(db)
    reg, snap, topo = await orch.initialize_node_pipeline(
        session_id=session_id,
        node_name=body.node_name,
        device_role=body.device_role,
        startup_config_text=body.startup_config_text,
    )
    return ENEPipelineExecutionResponse(
        session_id=session_id,
        trigger="config_initialized",
        config_registry=ConfigRegistryResponse.model_validate(reg),
        snapshot=NetworkSnapshotResponse.model_validate(snap),
        topology=TopologyGraphResponse.model_validate(topo),
    )


@router.get(
    "/sessions/{session_id}/config/nodes",
    response_model=List[ConfigRegistryResponse],
)
async def list_session_device_configs(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    repo = ConfigRegistryRepository(db)
    return await repo.list_by_session(session_id)


@router.get(
    "/sessions/{session_id}/config/nodes/{node_name}",
    response_model=ConfigRegistryResponse,
)
async def get_device_config(
    session_id: UUID,
    node_name: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    repo = ConfigRegistryRepository(db)
    reg = await repo.get_by_session_and_node(session_id, node_name)
    if not reg:
        raise HTTPException(status_code=404, detail=f"Config registry not found for '{node_name}'.")
    return reg


@router.get(
    "/sessions/{session_id}/config/nodes/{node_name}/revisions",
    response_model=List[ConfigRevisionResponse],
)
async def get_device_config_revisions(
    session_id: UUID,
    node_name: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    repo = ConfigRegistryRepository(db)
    reg = await repo.get_by_session_and_node(session_id, node_name)
    if not reg:
        raise HTTPException(status_code=404, detail=f"Config registry not found for '{node_name}'.")
    return reg.revisions


@router.get(
    "/sessions/{session_id}/config/nodes/{node_name}/history",
    response_model=List[CommandHistoryResponse],
)
async def get_device_command_history(
    session_id: UUID,
    node_name: str,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    repo = ConfigRegistryRepository(db)
    reg = await repo.get_by_session_and_node(session_id, node_name)
    if not reg:
        raise HTTPException(status_code=404, detail=f"Config registry not found for '{node_name}'.")
    return reg.commands


@router.post(
    "/sessions/{session_id}/config/nodes/{node_name}/commands",
    response_model=ENEPipelineExecutionResponse,
)
async def apply_ios_commands(
    session_id: UUID,
    node_name: str,
    body: ConfigApplyCommandRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    orch = ENEOrchestratorService(db)
    reg, snap, topo = await orch.apply_cli_pipeline(
        session_id=session_id,
        node_name=node_name,
        commands=body.commands,
        cli_mode=body.cli_mode,
        actor=body.actor,
    )
    return ENEPipelineExecutionResponse(
        session_id=session_id,
        trigger="cli_commit",
        config_registry=ConfigRegistryResponse.model_validate(reg),
        snapshot=NetworkSnapshotResponse.model_validate(snap),
        topology=TopologyGraphResponse.model_validate(topo),
    )


@router.post(
    "/sessions/{session_id}/config/nodes/{node_name}/write-memory",
    response_model=ConfigRevisionResponse,
)
async def copy_running_to_startup(
    session_id: UUID,
    node_name: str,
    body: ConfigCommitRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    orch = ENEOrchestratorService(db)
    return await orch.commit_startup_config(
        session_id=session_id,
        node_name=node_name,
        actor=body.actor,
        label=body.label,
    )


@router.post(
    "/sessions/{session_id}/config/nodes/{node_name}/reload",
    response_model=ENEPipelineExecutionResponse,
)
async def reload_device(
    session_id: UUID,
    node_name: str,
    body: ConfigReloadRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    orch = ENEOrchestratorService(db)
    reg, snap, topo = await orch.reload_node_pipeline(
        session_id=session_id, node_name=node_name, actor=body.actor
    )
    return ENEPipelineExecutionResponse(
        session_id=session_id,
        trigger="device_reload",
        config_registry=ConfigRegistryResponse.model_validate(reg),
        snapshot=NetworkSnapshotResponse.model_validate(snap),
        topology=TopologyGraphResponse.model_validate(topo),
    )


@router.post(
    "/sessions/{session_id}/config/nodes/{node_name}/rollback",
    response_model=ENEPipelineExecutionResponse,
)
async def rollback_device_config(
    session_id: UUID,
    node_name: str,
    body: ConfigRollbackRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    orch = ENEOrchestratorService(db)
    try:
        reg, snap, topo = await orch.rollback_node_pipeline(
            session_id=session_id,
            node_name=node_name,
            target_revision=body.target_revision,
            actor=body.actor,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return ENEPipelineExecutionResponse(
        session_id=session_id,
        trigger=f"rollback_rev_{body.target_revision}",
        config_registry=ConfigRegistryResponse.model_validate(reg),
        snapshot=NetworkSnapshotResponse.model_validate(snap),
        topology=TopologyGraphResponse.model_validate(topo),
    )


# ==============================================================================
# Engine 1: Network State Endpoints
# ==============================================================================

@router.get(
    "/sessions/{session_id}/state/latest",
    response_model=NetworkSnapshotResponse,
)
async def get_latest_network_snapshot(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    repo = NetworkStateRepository(db)
    snap = await repo.get_latest_snapshot(session_id)
    if not snap:
        raise HTTPException(status_code=404, detail="No network state snapshot recorded yet.")
    return snap


@router.post(
    "/sessions/{session_id}/state/reconcile",
    response_model=ENEPipelineExecutionResponse,
)
async def reconcile_runtime_telemetry(
    session_id: UUID,
    body: ReconcileNetworkStateRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    orch = ENEOrchestratorService(db)
    snap, topo = await orch.ingest_runtime_telemetry(
        session_id=session_id,
        trigger_source=body.trigger_source,
        runtime_devices=body.runtime_devices,
    )
    return ENEPipelineExecutionResponse(
        session_id=session_id,
        trigger=body.trigger_source,
        config_registry=None,
        snapshot=NetworkSnapshotResponse.model_validate(snap),
        topology=TopologyGraphResponse.model_validate(topo),
    )


# ==============================================================================
# Engine 2: Topology Endpoints
# ==============================================================================

@router.get(
    "/sessions/{session_id}/topology",
    response_model=TopologyGraphResponse,
)
async def get_session_topology(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    repo = TopologyRepository(db)
    graph = await repo.get_graph_by_session(session_id)
    if not graph:
        raise HTTPException(status_code=404, detail="Topology graph not initialized for session.")
    return graph


@router.post(
    "/sessions/{session_id}/topology",
    response_model=TopologyGraphResponse,
)
async def build_session_topology(
    session_id: UUID,
    body: TopologyBuildRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    orch = ENEOrchestratorService(db)
    return await orch.build_session_topology(session_id=session_id, links=body.links)


@router.patch(
    "/sessions/{session_id}/topology/links/{link_id}",
    response_model=TopologyGraphResponse,
)
async def toggle_topology_link(
    session_id: UUID,
    link_id: str,
    body: TopologyLinkToggleRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    orch = ENEOrchestratorService(db)
    try:
        return await orch.toggle_topology_link(
            session_id=session_id, link_id=link_id, admin_up=body.admin_up
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
