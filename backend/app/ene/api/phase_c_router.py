from __future__ import annotations

from typing import Any, Dict, List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import get_current_user
from app.db.session import get_db
from app.ene.engines.hsrp_engine import HSRPEngine
from app.ene.engines.nat_engine import NATEngine
from app.ene.engines.ospf_engine import OSPFEngine
from app.ene.repositories.phase_c_repositories import (
    HSRPRepository,
    NATRepository,
    OSPFRepository,
)
from app.ene.schemas.phase_c_schemas import (
    EngineDiagnosticsReport,
    EngineVerificationAssertion,
    EngineVerificationReport,
    HSRPGatewayResolutionRequest,
    HSRPGatewayResolutionResponse,
    HSRPMemberEntry,
    HSRPStateResponse,
    NATStateResponse,
    NATTranslationRequest,
    NATTranslationResponse,
    OSPFNeighborEntry,
    OSPFNeighborFSMState,
    OSPFRouteResolutionRequest,
    OSPFRouteResolutionResponse,
    OSPFStateResponse,
    PhaseCFaultSignature,
    PhaseCPipelineResponse,
    ShowIPNATPoolResponse,
    ShowIPNATStatisticsResponse,
    ShowIPNATTranslationsResponse,
    ShowIPOSPFDatabaseResponse,
    ShowIPOSPFInterfaceResponse,
    ShowIPOSPFNeighborResponse,
    ShowIPRouteOSPFResponse,
    ShowStandbyBriefResponse,
    ShowStandbyResponse,
)
from app.ene.services.phase_c_orchestrator import PhaseCOrchestratorService

phase_c_router = APIRouter(prefix="/ene", tags=["ENE Phase C: OSPF, HSRP & NAT"])


# ==============================================================================
# Unified Phase C Reconciliation
# ==============================================================================

@phase_c_router.post(
    "/sessions/{session_id}/phase-c/reconcile",
    response_model=PhaseCPipelineResponse,
)
async def reconcile_phase_c_engines(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    orch = PhaseCOrchestratorService(db)
    try:
        ospf, hsrp, nat, faults = await orch.reconcile_phase_c(session_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc

    return PhaseCPipelineResponse(
        session_id=session_id,
        snapshot_revision=ospf.snapshot_revision,
        ospf=OSPFStateResponse.model_validate(ospf),
        hsrp=HSRPStateResponse.model_validate(hsrp),
        nat=NATStateResponse.model_validate(nat),
        all_fault_signatures=faults,
    )


# ==============================================================================
# /api/v1/ene/ospf — Status, State, Verify, Diagnostics, Events & IOS Show
# ==============================================================================

@phase_c_router.get("/ospf/{session_id}/status")
async def get_ospf_status(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> Dict[str, Any]:
    state = await OSPFRepository(db).get_latest(session_id)
    if not state:
        return {"session_id": str(session_id), "initialized": False, "converged": False}
    full_count = sum(1 for n in state.neighbors_json if n.get("state") == OSPFNeighborFSMState.FULL.value)
    return {
        "session_id": str(session_id),
        "initialized": True,
        "converged": state.converged,
        "spf_runs": state.spf_runs,
        "total_neighbors": len(state.neighbors_json),
        "full_adjacencies": full_count,
        "installed_routes": len(state.spf_routes_json),
        "fault_count": len(state.fault_signatures_json),
    }


@phase_c_router.get("/ospf/{session_id}/state", response_model=OSPFStateResponse)
async def get_ospf_state(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    state = await OSPFRepository(db).get_latest(session_id)
    if not state:
        raise HTTPException(status_code=404, detail="OSPF state not initialized for session.")
    return state


@phase_c_router.post("/ospf/{session_id}/verify", response_model=EngineVerificationReport)
async def verify_ospf(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    state = await OSPFRepository(db).get_latest(session_id)
    if not state:
        raise HTTPException(status_code=404, detail="OSPF state not initialized for session.")
    non_full = [n for n in state.neighbors_json if n.get("state") != OSPFNeighborFSMState.FULL.value]
    assertions = [
        EngineVerificationAssertion(
            assertion="All configured OSPF neighbors reached FULL adjacency",
            passed=len(non_full) == 0 and len(state.neighbors_json) > 0,
            actual_value=len(state.neighbors_json) - len(non_full),
            expected_value=len(state.neighbors_json),
        ),
        EngineVerificationAssertion(
            assertion="Zero critical OSPF configuration faults detected",
            passed=len(state.fault_signatures_json) == 0,
            actual_value=len(state.fault_signatures_json),
            expected_value=0,
        ),
        EngineVerificationAssertion(
            assertion="SPF algorithm installed inter-router OSPF routes",
            passed=len(state.spf_routes_json) > 0,
            actual_value=len(state.spf_routes_json),
            expected_value=">= 1",
        ),
    ]
    passed_cnt = sum(1 for a in assertions if a.passed)
    return EngineVerificationReport(
        session_id=session_id,
        engine="OSPF",
        healthy=passed_cnt == len(assertions),
        passed_count=passed_cnt,
        total_count=len(assertions),
        assertions=assertions,
    )


@phase_c_router.get("/ospf/{session_id}/diagnostics", response_model=EngineDiagnosticsReport)
async def diagnostics_ospf(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    state = await OSPFRepository(db).get_latest(session_id)
    faults = [PhaseCFaultSignature.model_validate(f) for f in (state.fault_signatures_json if state else [])]
    status_val = "CRITICAL" if any(f.severity == "CRITICAL" for f in faults) else ("DEGRADED" if faults else "HEALTHY")
    return EngineDiagnosticsReport(
        session_id=session_id,
        engine="OSPF",
        status=status_val,  # type: ignore[arg-type]
        fault_count=len(faults),
        faults=faults,
        events=state.events_json if state else [],
    )


@phase_c_router.get("/ospf/{session_id}/events")
async def events_ospf(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> List[Dict[str, Any]]:
    state = await OSPFRepository(db).get_latest(session_id)
    return state.events_json if state else []


@phase_c_router.get("/ospf/{session_id}/show/neighbor", response_model=ShowIPOSPFNeighborResponse)
async def show_ip_ospf_neighbor(
    session_id: UUID,
    node_name: Optional[str] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    state = await OSPFRepository(db).get_latest(session_id)
    raw = state.neighbors_json if state else []
    filtered = [OSPFNeighborEntry.model_validate(n) for n in raw if not node_name or n["local_node"] == node_name]
    return ShowIPOSPFNeighborResponse(session_id=session_id, node_name=node_name, neighbors=filtered)


@phase_c_router.get("/ospf/{session_id}/show/interface", response_model=ShowIPOSPFInterfaceResponse)
async def show_ip_ospf_interface(
    session_id: UUID,
    node_name: Optional[str] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    state = await OSPFRepository(db).get_latest(session_id)
    ifs = list(state.interfaces_json.values()) if state else []
    if node_name:
        ifs = [i for i in ifs if i["node_name"] == node_name]
    return ShowIPOSPFInterfaceResponse(session_id=session_id, node_name=node_name, interfaces=ifs)


@phase_c_router.get("/ospf/{session_id}/show/database", response_model=ShowIPOSPFDatabaseResponse)
async def show_ip_ospf_database(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    state = await OSPFRepository(db).get_latest(session_id)
    return ShowIPOSPFDatabaseResponse(session_id=session_id, lsdb=state.lsdb_json if state else {})


@phase_c_router.get("/ospf/{session_id}/show/route", response_model=ShowIPRouteOSPFResponse)
async def show_ip_route_ospf(
    session_id: UUID,
    node_name: Optional[str] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    state = await OSPFRepository(db).get_latest(session_id)
    routes = state.spf_routes_json if state else []
    if node_name:
        routes = [r for r in routes if r["node"] == node_name]
    return ShowIPRouteOSPFResponse(session_id=session_id, node_name=node_name, routes=routes)


@phase_c_router.post("/ospf/{session_id}/resolve-route", response_model=OSPFRouteResolutionResponse)
async def resolve_ospf_route(
    session_id: UUID,
    body: OSPFRouteResolutionRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return await OSPFEngine(db).resolve_route(session_id, body)


# ==============================================================================
# /api/v1/ene/hsrp — Status, State, Verify, Diagnostics, Events & IOS Show
# ==============================================================================

@phase_c_router.get("/hsrp/{session_id}/status")
async def get_hsrp_status(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> Dict[str, Any]:
    state = await HSRPRepository(db).get_latest(session_id)
    if not state:
        return {"session_id": str(session_id), "initialized": False}
    return {
        "session_id": str(session_id),
        "initialized": True,
        "group_count": len(state.groups_json),
        "member_count": len(state.members_json),
        "fault_count": len(state.fault_signatures_json),
    }


@phase_c_router.get("/hsrp/{session_id}/state", response_model=HSRPStateResponse)
async def get_hsrp_state(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    state = await HSRPRepository(db).get_latest(session_id)
    if not state:
        raise HTTPException(status_code=404, detail="HSRP state not initialized for session.")
    return state


@phase_c_router.post("/hsrp/{session_id}/verify", response_model=EngineVerificationReport)
async def verify_hsrp(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    state = await HSRPRepository(db).get_latest(session_id)
    if not state:
        raise HTTPException(status_code=404, detail="HSRP state not initialized for session.")
    groups = list(state.groups_json.values())
    all_have_active = all(g.get("active_router") is not None for g in groups) and len(groups) > 0
    assertions = [
        EngineVerificationAssertion(
            assertion="Every HSRP group elected an Active gateway",
            passed=all_have_active,
            actual_value=sum(1 for g in groups if g.get("active_router")),
            expected_value=len(groups),
        ),
        EngineVerificationAssertion(
            assertion="Zero HSRP VIP/priority/tracking faults detected",
            passed=len(state.fault_signatures_json) == 0,
            actual_value=len(state.fault_signatures_json),
            expected_value=0,
        ),
    ]
    passed_cnt = sum(1 for a in assertions if a.passed)
    return EngineVerificationReport(
        session_id=session_id,
        engine="HSRP",
        healthy=passed_cnt == len(assertions),
        passed_count=passed_cnt,
        total_count=len(assertions),
        assertions=assertions,
    )


@phase_c_router.get("/hsrp/{session_id}/diagnostics", response_model=EngineDiagnosticsReport)
async def diagnostics_hsrp(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    state = await HSRPRepository(db).get_latest(session_id)
    faults = [PhaseCFaultSignature.model_validate(f) for f in (state.fault_signatures_json if state else [])]
    status_val = "CRITICAL" if any(f.severity == "CRITICAL" for f in faults) else ("DEGRADED" if faults else "HEALTHY")
    return EngineDiagnosticsReport(
        session_id=session_id,
        engine="HSRP",
        status=status_val,  # type: ignore[arg-type]
        fault_count=len(faults),
        faults=faults,
        events=state.events_json if state else [],
    )


@phase_c_router.get("/hsrp/{session_id}/events")
async def events_hsrp(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> List[Dict[str, Any]]:
    state = await HSRPRepository(db).get_latest(session_id)
    return state.events_json if state else []


@phase_c_router.get("/hsrp/{session_id}/show/standby", response_model=ShowStandbyResponse)
async def show_standby(
    session_id: UUID,
    node_name: Optional[str] = Query(default=None),
    vlan_id: Optional[int] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    state = await HSRPRepository(db).get_latest(session_id)
    members = [HSRPMemberEntry.model_validate(m) for m in (state.members_json if state else [])]
    if node_name:
        members = [m for m in members if m.node_name == node_name]
    if vlan_id is not None:
        members = [m for m in members if m.vlan_id == vlan_id]
    return ShowStandbyResponse(session_id=session_id, node_name=node_name, members=members)


@phase_c_router.get("/hsrp/{session_id}/show/standby-brief", response_model=ShowStandbyBriefResponse)
async def show_standby_brief(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    state = await HSRPRepository(db).get_latest(session_id)
    brief = [
        {
            "node": m["node_name"],
            "interface": m["interface"],
            "grp": m["group_id"],
            "pri": m["effective_priority"],
            "p": "P" if m["preempt"] else "-",
            "state": m["state"],
            "active": m["active_router"] or "unknown",
            "standby": m["standby_router"] or "unknown",
            "virtual_ip": m["virtual_ip"],
        }
        for m in (state.members_json if state else [])
    ]
    return ShowStandbyBriefResponse(session_id=session_id, brief=brief)


@phase_c_router.post("/hsrp/{session_id}/resolve-gateway", response_model=HSRPGatewayResolutionResponse)
async def resolve_hsrp_gateway(
    session_id: UUID,
    body: HSRPGatewayResolutionRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    return await HSRPEngine(db).resolve_active_gateway(session_id, body)


# ==============================================================================
# /api/v1/ene/nat — Status, State, Verify, Diagnostics, Events & IOS Show
# ==============================================================================

@phase_c_router.get("/nat/{session_id}/status")
async def get_nat_status(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> Dict[str, Any]:
    state = await NATRepository(db).get_by_session(session_id)
    if not state:
        return {"session_id": str(session_id), "initialized": False}
    return {
        "session_id": str(session_id),
        "initialized": True,
        "rule_count": len(state.rules_json),
        "pool_count": len(state.pools_json),
        "active_translations": len(state.translations_json),
        "fault_count": len(state.fault_signatures_json),
    }


@phase_c_router.get("/nat/{session_id}/state", response_model=NATStateResponse)
async def get_nat_state(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    state = await NATRepository(db).get_by_session(session_id)
    if not state:
        raise HTTPException(status_code=404, detail="NAT state not initialized for session.")
    return state


@phase_c_router.post("/nat/{session_id}/verify", response_model=EngineVerificationReport)
async def verify_nat(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    state = await NATRepository(db).get_by_session(session_id)
    if not state:
        raise HTTPException(status_code=404, detail="NAT state not initialized for session.")
    assertions = [
        EngineVerificationAssertion(
            assertion="NAT rules and inside/outside interface roles are valid",
            passed=len(state.fault_signatures_json) == 0 and len(state.rules_json) > 0,
            actual_value=len(state.fault_signatures_json),
            expected_value=0,
        ),
        EngineVerificationAssertion(
            assertion="Active NAT translations recorded",
            passed=len(state.translations_json) > 0,
            actual_value=len(state.translations_json),
            expected_value=">= 1",
        ),
    ]
    passed_cnt = sum(1 for a in assertions if a.passed)
    return EngineVerificationReport(
        session_id=session_id,
        engine="NAT",
        healthy=passed_cnt == len(assertions),
        passed_count=passed_cnt,
        total_count=len(assertions),
        assertions=assertions,
    )


@phase_c_router.get("/nat/{session_id}/diagnostics", response_model=EngineDiagnosticsReport)
async def diagnostics_nat(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    state = await NATRepository(db).get_by_session(session_id)
    faults = [PhaseCFaultSignature.model_validate(f) for f in (state.fault_signatures_json if state else [])]
    status_val = "CRITICAL" if any(f.severity == "CRITICAL" for f in faults) else ("DEGRADED" if faults else "HEALTHY")
    return EngineDiagnosticsReport(
        session_id=session_id,
        engine="NAT",
        status=status_val,  # type: ignore[arg-type]
        fault_count=len(faults),
        faults=faults,
        events=state.events_json if state else [],
    )


@phase_c_router.get("/nat/{session_id}/events")
async def events_nat(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
) -> List[Dict[str, Any]]:
    state = await NATRepository(db).get_by_session(session_id)
    return state.events_json if state else []


@phase_c_router.get("/nat/{session_id}/show/translations", response_model=ShowIPNATTranslationsResponse)
async def show_ip_nat_translations(
    session_id: UUID,
    node_name: Optional[str] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    state = await NATRepository(db).get_by_session(session_id)
    trans = state.translations_json if state else []
    if node_name:
        trans = [t for t in trans if t["node_name"] == node_name]
    return ShowIPNATTranslationsResponse(session_id=session_id, node_name=node_name, translations=trans)


@phase_c_router.get("/nat/{session_id}/show/statistics", response_model=ShowIPNATStatisticsResponse)
async def show_ip_nat_statistics(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    state = await NATRepository(db).get_by_session(session_id)
    return ShowIPNATStatisticsResponse(session_id=session_id, statistics=state.statistics_json if state else {})


@phase_c_router.get("/nat/{session_id}/show/pool", response_model=ShowIPNATPoolResponse)
async def show_ip_nat_pool(
    session_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    state = await NATRepository(db).get_by_session(session_id)
    return ShowIPNATPoolResponse(session_id=session_id, pools=state.pools_json if state else {})


@phase_c_router.post("/nat/{session_id}/translate", response_model=NATTranslationResponse)
async def translate_nat_packet(
    session_id: UUID,
    body: NATTranslationRequest,
    db: AsyncSession = Depends(get_db),
    current_user=Depends(get_current_user),
):
    resp = await NATEngine(db).translate_packet(session_id, body)
    await db.commit()
    return resp
