from __future__ import annotations

from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.db.session import get_db
from app.ene.engines.acl_engine import ACLEngine
from app.ene.engines.dhcp_engine import DHCPEngine
from app.ene.engines.stp_engine import STPEngine
from app.ene.repositories.phase_b_repositories import (
    ACLRepository,
    DHCPRepository,
    STPRepository,
)
from app.ene.schemas.phase_b_schemas import (
    ACLPacketEvalRequest,
    ACLPacketEvalResponse,
    ACLStateResponse,
    DHCPBindingEntry,
    DHCPDORARequest,
    DHCPDORAResponse,
    DHCPStateResponse,
    ENEFaultSignature,
    PacketFlowVerdict,
    PhaseBPipelineResponse,
    ShowAccessListsResponse,
    ShowIPDHCPBindingResponse,
    ShowIPDHCPPoolResponse,
    ShowIPDHCPServerStatsResponse,
    ShowSpanningTreeResponse,
    ShowSpanningTreeRootResponse,
    STPPortDetail,
    STPStateResponse,
    STPTraversalQuery,
)
from app.ene.services.phase_b_orchestrator import PhaseBOrchestratorService

phase_b_router = APIRouter(prefix="/ene", tags=["ENE Phase B: STP, DHCP & ACL"])


# ==============================================================================
# Unified Phase B Reconciliation & Fault Signature Endpoints
# ==============================================================================

@phase_b_router.post(
    "/sessions/{session_id}/phase-b/reconcile",
    response_model=PhaseBPipelineResponse,
)
async def reconcile_phase_b_engines(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    orch = PhaseBOrchestratorService(db)
    try:
        stp, dhcp, acl, faults = await orch.reconcile_phase_b(session_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return PhaseBPipelineResponse(
        session_id=session_id,
        snapshot_revision=stp.snapshot_revision,
        stp=STPStateResponse.model_validate(stp),
        dhcp=DHCPStateResponse.model_validate(dhcp),
        acl=ACLStateResponse.model_validate(acl),
        all_fault_signatures=faults,
    )


@phase_b_router.get(
    "/sessions/{session_id}/fault-signatures",
    response_model=List[ENEFaultSignature],
)
async def get_all_phase_b_fault_signatures(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return (
        await STPEngine(db).collect_fault_signatures(session_id)
        + await DHCPEngine(db).collect_fault_signatures(session_id)
        + await ACLEngine(db).collect_fault_signatures(session_id)
    )


# ==============================================================================
# Engine 3: STP IOS Show & Packet-Flow Verdict Endpoints
# ==============================================================================

@phase_b_router.get(
    "/sessions/{session_id}/stp/show/spanning-tree",
    response_model=ShowSpanningTreeResponse,
)
async def show_spanning_tree(
    session_id: UUID,
    node_name: str = Query(...),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return await STPEngine(db).build_show_spanning_tree(session_id, node_name)


@phase_b_router.get(
    "/sessions/{session_id}/stp/show/spanning-tree/vlan/{vlan_id}",
    response_model=ShowSpanningTreeResponse,
)
async def show_spanning_tree_vlan(
    session_id: UUID,
    vlan_id: int,
    node_name: str = Query(...),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return await STPEngine(db).build_show_spanning_tree(session_id, node_name, vlan_filter=vlan_id)


@phase_b_router.get(
    "/sessions/{session_id}/stp/show/spanning-tree/root",
    response_model=ShowSpanningTreeRootResponse,
)
async def show_spanning_tree_root(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return await STPEngine(db).build_show_spanning_tree_root(session_id)


@phase_b_router.get(
    "/sessions/{session_id}/stp/show/spanning-tree/interface",
    response_model=List[STPPortDetail],
)
async def show_spanning_tree_interface(
    session_id: UUID,
    node_name: str = Query(...),
    interface: str = Query(...),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    stp = await STPRepository(db).get_latest(session_id)
    if not stp:
        return []
    prefix = f"{node_name}:{interface}:vlan"
    return [
        STPPortDetail.model_validate(v)
        for k, v in sorted(stp.port_states_json.items())
        if k.startswith(prefix)
    ]


@phase_b_router.post(
    "/sessions/{session_id}/stp/verdict/traverse",
    response_model=PacketFlowVerdict,
)
async def stp_can_traverse_interface(
    session_id: UUID,
    body: STPTraversalQuery,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return await STPEngine(db).can_packet_traverse_interface(
        session_id=session_id,
        node_name=body.node_name,
        interface=body.interface,
        vlan_id=body.vlan_id,
    )


# ==============================================================================
# Engine 4: DHCP IOS Show & DORA Simulation Endpoints
# ==============================================================================

@phase_b_router.get(
    "/sessions/{session_id}/dhcp/show/ip-dhcp-binding",
    response_model=ShowIPDHCPBindingResponse,
)
async def show_ip_dhcp_binding(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    state = await DHCPRepository(db).get_by_session(session_id)
    if not state:
        return ShowIPDHCPBindingResponse(session_id=session_id)
    return ShowIPDHCPBindingResponse(
        session_id=session_id,
        bindings=[DHCPBindingEntry.model_validate(b) for b in state.bindings_json],
    )


@phase_b_router.get(
    "/sessions/{session_id}/dhcp/show/ip-dhcp-pool",
    response_model=ShowIPDHCPPoolResponse,
)
async def show_ip_dhcp_pool(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    state = await DHCPRepository(db).get_by_session(session_id)
    return ShowIPDHCPPoolResponse(
        session_id=session_id,
        pools=state.pools_json if state else {},
    )


@phase_b_router.get(
    "/sessions/{session_id}/dhcp/show/ip-dhcp-server-statistics",
    response_model=ShowIPDHCPServerStatsResponse,
)
async def show_ip_dhcp_server_statistics(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    state = await DHCPRepository(db).get_by_session(session_id)
    return ShowIPDHCPServerStatsResponse(
        session_id=session_id,
        statistics=state.statistics_json if state else {},
    )


@phase_b_router.post(
    "/sessions/{session_id}/dhcp/simulate/dora",
    response_model=DHCPDORAResponse,
)
async def simulate_dhcp_dora(
    session_id: UUID,
    body: DHCPDORARequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    resp = await DHCPEngine(db).simulate_dora(session_id, body)
    await db.commit()
    return resp


# ==============================================================================
# Engine 5: ACL IOS Show & Packet Evaluation Endpoints
# ==============================================================================

@phase_b_router.get(
    "/sessions/{session_id}/acl/show/access-lists",
    response_model=ShowAccessListsResponse,
)
async def show_access_lists(
    session_id: UUID,
    node_name: str = Query(...),
    acl_name: Optional[str] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    state = await ACLRepository(db).get_by_session(session_id)
    acls = state.node_acls_json.get(node_name, {}) if state else {}
    if acl_name:
        acls = {k: v for k, v in acls.items() if k == acl_name}
    return ShowAccessListsResponse(
        session_id=session_id,
        node_name=node_name,
        access_lists=acls,
    )


@phase_b_router.post(
    "/sessions/{session_id}/acl/evaluate",
    response_model=ACLPacketEvalResponse,
)
async def evaluate_acl_packet(
    session_id: UUID,
    body: ACLPacketEvalRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    resp = await ACLEngine(db).evaluate_packet(session_id, body)
    await db.commit()
    return resp
