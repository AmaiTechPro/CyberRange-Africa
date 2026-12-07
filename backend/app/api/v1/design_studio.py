from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict, List, Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

for _cand in (Path(__file__).resolve().parents[3] / "scripts", Path(__file__).resolve().parents[4] / "scripts"):
    if _cand.exists() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))

from network_design_studio import DesignStudioEngine

router = APIRouter(prefix="/design-studio", tags=["Network Design Studio (NET-B1)"])
studio = DesignStudioEngine()


class CreateTopologyRequest(BaseModel):
    name: str = "Untitled Enterprise Network"
    track: str = "CCNP"
    description: str = ""


class AddDeviceRequest(BaseModel):
    device_type: str = "router"
    hostname: Optional[str] = None
    variant: Optional[str] = None
    x: Optional[float] = None
    y: Optional[float] = None
    site: str = "HQ"
    tier: str = "core"
    routing_domain: str = "ospf-0"


class CreateLinkRequest(BaseModel):
    source_node: str
    target_node: str
    link_type: str = "copper_straight"
    source_if: Optional[str] = None
    target_if: Optional[str] = None
    vlan: Optional[int] = None
    allowed_vlans: Optional[str] = None
    channel_group: Optional[int] = None


class VlsmRequirement(BaseModel):
    name: str
    hosts: int


class VlsmRequest(BaseModel):
    base_cidr: str = "172.16.0.0/20"
    requirements: List[VlsmRequirement]


class DeployTemplateRequest(BaseModel):
    template_id: str
    name: Optional[str] = None
    auto_provision: bool = True


@router.get("/catalog")
async def get_catalog() -> Dict[str, Any]:
    return {
        "device_types": studio.device_library.list_device_types(),
        "variants": studio.device_library.list_variants(),
        "templates": studio.templates.list_templates(),
        "readiness": studio.readiness_report(),
    }


@router.get("/topologies")
async def list_topologies() -> Dict[str, Any]:
    return {"topologies": studio.persistence.list_saved()}


@router.post("/topologies")
async def create_topology(payload: CreateTopologyRequest) -> Dict[str, Any]:
    topo = studio.create_topology(name=payload.name, track=payload.track, description=payload.description)
    studio.persistence.save(topo, bump_version=False)
    return topo


@router.post("/topologies/from-template")
async def create_from_template(payload: DeployTemplateRequest) -> Dict[str, Any]:
    try:
        return studio.deploy_from_template(
            template_id=payload.template_id,
            name=payload.name,
            auto_provision=payload.auto_provision,
        )
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.get("/topologies/{topology_id}")
async def get_topology(topology_id: str) -> Dict[str, Any]:
    try:
        return studio.get_topology(topology_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/topologies/{topology_id}/devices")
async def add_device(topology_id: str, payload: AddDeviceRequest) -> Dict[str, Any]:
    try:
        topo = studio.get_topology(topology_id)
        node = studio.canvas_engine.add_device(
            topo,
            device_type=payload.device_type,
            hostname=payload.hostname,
            variant=payload.variant,
            x=payload.x,
            y=payload.y,
            site=payload.site,
            tier=payload.tier,
            routing_domain=payload.routing_domain,
        )
        studio.persistence.save(topo)
        return {"node": node, "topology": topo}
    except (FileNotFoundError, KeyError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/topologies/{topology_id}/links")
async def create_link(topology_id: str, payload: CreateLinkRequest) -> Dict[str, Any]:
    try:
        topo = studio.get_topology(topology_id)
        link = studio.connection_engine.create_link(
            topo,
            source_node=payload.source_node,
            target_node=payload.target_node,
            link_type=payload.link_type,
            source_if=payload.source_if,
            target_if=payload.target_if,
            vlan=payload.vlan,
            allowed_vlans=payload.allowed_vlans,
            channel_group=payload.channel_group,
        )
        studio.persistence.save(topo)
        return {"link": link, "topology": topo}
    except (FileNotFoundError, KeyError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/topologies/{topology_id}/auto-address")
async def auto_address(topology_id: str) -> Dict[str, Any]:
    topo = studio.get_topology(topology_id)
    pools = studio.addressing.auto_assign_topology(topo)
    studio.persistence.save(topo)
    return {"addressing": pools, "topology": topo}


@router.post("/topologies/{topology_id}/validate")
async def validate_topology(topology_id: str) -> Dict[str, Any]:
    topo = studio.get_topology(topology_id)
    return studio.validator.validate(topo)


@router.post("/topologies/{topology_id}/provision")
async def provision_topology(topology_id: str) -> Dict[str, Any]:
    topo = studio.get_topology(topology_id)
    res = studio.provisioning.provision_topology(topo)
    studio.persistence.save(topo)
    return res


@router.post("/topologies/{topology_id}/layout")
async def auto_layout(topology_id: str, mode: str = "hierarchical") -> Dict[str, Any]:
    topo = studio.get_topology(topology_id)
    studio.canvas_engine.auto_layout(topo, mode=mode)
    studio.persistence.save(topo)
    return topo


@router.get("/topologies/{topology_id}/export/{fmt}")
async def export_topology(topology_id: str, fmt: str) -> Dict[str, Any]:
    topo = studio.get_topology(topology_id)
    f = fmt.lower()
    if f == "native":
        return {"format": "native", "content": studio.exporter.export_native(topo)}
    if f == "json":
        return {"format": "json", "content": studio.exporter.export_json(topo)}
    if f == "yaml":
        return {"format": "yaml", "content": studio.exporter.export_yaml(topo)}
    if f in ("svg", "diagram"):
        return {"format": "svg", "content": studio.exporter.export_diagram_svg(topo)}
    if f == "blueprint":
        return {"format": "blueprint", "content": studio.exporter.export_blueprint(topo)}
    raise HTTPException(status_code=400, detail=f"Unsupported export format '{fmt}'.")


@router.post("/topologies/{topology_id}/academy/{artifact_type}")
async def generate_academy_artifact(topology_id: str, artifact_type: str) -> Dict[str, Any]:
    topo = studio.get_topology(topology_id)
    a = artifact_type.lower()
    if a == "lab":
        return studio.academy.generate_lab(topo)
    if a == "scenario":
        return studio.academy.generate_scenario(topo)
    if a == "troubleshooting":
        return studio.academy.generate_troubleshooting_case(topo)
    if a == "assessment":
        return studio.academy.generate_assessment(topo)
    if a == "capstone":
        return studio.academy.generate_capstone(topo)
    raise HTTPException(status_code=400, detail=f"Unsupported artifact type '{artifact_type}'.")


@router.post("/addressing/vlsm")
async def plan_vlsm(payload: VlsmRequest) -> Dict[str, Any]:
    try:
        return studio.addressing.plan_vlsm(
            payload.base_cidr, [r.model_dump() for r in payload.requirements]
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
