from __future__ import annotations

import ipaddress
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.contracts.phase_c_interfaces import NATEngineInterface
from app.ene.engines.acl_engine import ACLEngine
from app.ene.models.ene_models import ENENetworkSnapshot
from app.ene.models.phase_c_models import ENENATState
from app.ene.repositories.ene_repositories import ConfigRegistryRepository
from app.ene.repositories.phase_c_repositories import NATRepository
from app.ene.schemas.phase_b_schemas import ACLPacketEvalRequest, FaultSeverity, PacketFlowVerdict
from app.ene.schemas.phase_c_schemas import (
    NATTranslationRequest,
    NATTranslationResponse,
    PhaseCFaultSignature,
)


class NATEngine(NATEngineInterface):
    """
    Engine 8: Network Address Translation Engine.
    Supports Static NAT, Dynamic NAT (pool-based), and PAT Overload (interface or pool),
    modeling Inside Local, Inside Global, Outside Local, Outside Global, ACL matching,
    translation table persistence, hit counters, and CCNA fault signatures.
    """

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.nat_repo = NATRepository(db)
        self.cfg_repo = ConfigRegistryRepository(db)
        self.acl_engine = ACLEngine(db)

    def _parse_nat_statement(self, node_name: str, stmt: str) -> Dict[str, Any]:
        tokens = stmt.strip().split()
        # ip nat pool <name> <start-ip> <end-ip> netmask <mask>
        if len(tokens) >= 8 and tokens[2] == "pool":
            start_ip = tokens[4]
            end_ip = tokens[5]
            total = max(int(ipaddress.IPv4Address(end_ip)) - int(ipaddress.IPv4Address(start_ip)) + 1, 0)
            return {
                "kind": "POOL",
                "node_name": node_name,
                "pool_name": tokens[3],
                "start_ip": start_ip,
                "end_ip": end_ip,
                "netmask": tokens[7],
                "total_ips": total,
            }

        # ip nat inside source static <inside-local> <inside-global>
        if len(tokens) >= 7 and tokens[2:5] == ["inside", "source", "static"]:
            return {
                "kind": "STATIC",
                "node_name": node_name,
                "inside_local": tokens[5],
                "inside_global": tokens[6],
                "raw": stmt.strip(),
            }

        # ip nat inside source list <acl> interface <if> [overload]
        if len(tokens) >= 8 and tokens[2:5] == ["inside", "source", "list"] and tokens[6] == "interface":
            return {
                "kind": "DYNAMIC_INTERFACE",
                "node_name": node_name,
                "acl_name": tokens[5],
                "outside_interface": tokens[7],
                "overload": "overload" in [t.lower() for t in tokens],
                "raw": stmt.strip(),
            }

        # ip nat inside source list <acl> pool <pool> [overload]
        if len(tokens) >= 8 and tokens[2:5] == ["inside", "source", "list"] and tokens[6] == "pool":
            return {
                "kind": "DYNAMIC_POOL",
                "node_name": node_name,
                "acl_name": tokens[5],
                "pool_name": tokens[7],
                "overload": "overload" in [t.lower() for t in tokens],
                "raw": stmt.strip(),
            }

        return {"kind": "RAW", "node_name": node_name, "raw": stmt.strip()}

    async def sync_nat_state(
        self,
        session_id: UUID,
        snapshot: ENENetworkSnapshot,
    ) -> ENENATState:
        existing = await self.nat_repo.get_by_session(session_id)
        registries = await self.cfg_repo.list_by_session(session_id)

        interface_roles: Dict[str, Dict[str, str]] = {}
        pools: Dict[str, Any] = {}
        rules: List[Dict[str, Any]] = []
        faults: List[PhaseCFaultSignature] = []
        events: List[Dict[str, Any]] = []

        for reg in registries:
            parsed = reg.parsed_running_json
            node_roles: Dict[str, str] = {}
            for if_name, idata in parsed.get("interfaces", {}).items():
                if idata.get("nat_role") in ("inside", "outside"):
                    node_roles[if_name] = idata["nat_role"]
            interface_roles[reg.node_name] = node_roles

            node_rules: List[Dict[str, Any]] = []
            for r in parsed.get("nat_rules", []):
                item = self._parse_nat_statement(reg.node_name, r["statement"])
                if item["kind"] == "POOL":
                    pools[f"{reg.node_name}:{item['pool_name']}"] = item
                else:
                    node_rules.append(item)
                    rules.append(item)

            if node_rules:
                has_inside = "inside" in node_roles.values()
                has_outside = "outside" in node_roles.values()
                if not has_inside:
                    faults.append(
                        PhaseCFaultSignature(
                            engine="NAT",
                            fault_code="NAT_MISSING_INSIDE_INTERFACE",
                            severity=FaultSeverity.CRITICAL,
                            node_name=reg.node_name,
                            summary=f"NAT rules configured on {reg.node_name} without any 'ip nat inside' interface",
                            root_cause="Cisco IOS NAT requires at least one LAN-facing interface marked 'ip nat inside'.",
                            remediation_hint=f"Configure 'ip nat inside' on the internal interface(s) of {reg.node_name}.",
                            ccna_objective="4.1 Configure and verify inside source NAT using static and pools",
                        )
                    )
                if not has_outside:
                    faults.append(
                        PhaseCFaultSignature(
                            engine="NAT",
                            fault_code="NAT_MISSING_OUTSIDE_INTERFACE",
                            severity=FaultSeverity.CRITICAL,
                            node_name=reg.node_name,
                            summary=f"NAT rules configured on {reg.node_name} without any 'ip nat outside' interface",
                            root_cause="Cisco IOS NAT requires at least one WAN-facing interface marked 'ip nat outside'.",
                            remediation_hint=f"Configure 'ip nat outside' on the WAN interface of {reg.node_name}.",
                            ccna_objective="4.1 Configure and verify inside source NAT using static and pools",
                        )
                    )

                defined_acls = set(parsed.get("acls", {}).keys())
                for nr in node_rules:
                    acl_ref = nr.get("acl_name")
                    if acl_ref and acl_ref not in defined_acls:
                        faults.append(
                            PhaseCFaultSignature(
                                engine="NAT",
                                fault_code="NAT_ACL_MISMATCH_OR_UNDEFINED",
                                severity=FaultSeverity.CRITICAL,
                                node_name=reg.node_name,
                                summary=f"NAT rule on {reg.node_name} references undefined ACL '{acl_ref}'",
                                root_cause="No packets match an undefined NAT ACL, resulting in zero address translations.",
                                remediation_hint=f"Create ACL '{acl_ref}' permitting the inside local subnet on {reg.node_name}.",
                                ccna_objective="4.1 Configure and verify inside source NAT using static and pools",
                            )
                        )
                    pool_ref = nr.get("pool_name")
                    if pool_ref and f"{reg.node_name}:{pool_ref}" not in pools:
                        faults.append(
                            PhaseCFaultSignature(
                                engine="NAT",
                                fault_code="NAT_WRONG_OR_UNDEFINED_POOL",
                                severity=FaultSeverity.CRITICAL,
                                node_name=reg.node_name,
                                summary=f"NAT rule on {reg.node_name} references undefined NAT pool '{pool_ref}'",
                                root_cause="The 'ip nat inside source list ... pool' name does not match any 'ip nat pool' definition.",
                                remediation_hint=f"Define 'ip nat pool {pool_ref} ...' or fix the pool name on {reg.node_name}.",
                                ccna_objective="4.1 Configure and verify inside source NAT using static and pools",
                            )
                        )

        # Pre-populate static NAT entries in translation table
        translations: List[Dict[str, Any]] = [
            t for t in (existing.translations_json if existing else []) if t.get("nat_type") != "STATIC"
        ]
        for rule in rules:
            if rule["kind"] == "STATIC":
                translations.insert(
                    0,
                    {
                        "node_name": rule["node_name"],
                        "nat_type": "STATIC",
                        "protocol": "ip",
                        "inside_local": rule["inside_local"],
                        "inside_global": rule["inside_global"],
                        "outside_local": "---",
                        "outside_global": "---",
                        "hits": 0,
                        "status": "ACTIVE",
                    },
                )

        stats = {
            "total_translations": len(translations),
            "static_translations": sum(1 for t in translations if t.get("nat_type") == "STATIC"),
            "dynamic_translations": sum(1 for t in translations if t.get("nat_type") != "STATIC"),
            "hits": existing.statistics_json.get("hits", 0) if existing else 0,
            "misses": existing.statistics_json.get("misses", 0) if existing else 0,
        }

        state = existing or ENENATState(session_id=session_id)
        state.snapshot_revision = snapshot.revision
        state.interface_roles_json = interface_roles
        state.pools_json = pools
        state.rules_json = rules
        state.translations_json = translations
        state.statistics_json = stats
        state.events_json = events
        state.fault_signatures_json = [f.model_dump(mode="json") for f in faults]

        return await self.nat_repo.save(state)

    async def translate_packet(
        self,
        session_id: UUID,
        request: NATTranslationRequest,
    ) -> NATTranslationResponse:
        state = await self.nat_repo.get_by_session(session_id)
        before_str = f"{request.src_ip}:{request.src_port}"

        if not state:
            return NATTranslationResponse(
                translated=False,
                before_nat=before_str,
                after_nat=before_str,
                verdict=PacketFlowVerdict(
                    engine="NAT",
                    permitted=True,
                    action="NO_NAT_CONFIGURED",
                    reason="No NAT state configured in session.",
                ),
            )

        roles = state.interface_roles_json.get(request.node_name, {})
        in_role = roles.get(request.ingress_interface)
        out_role = roles.get(request.egress_interface)
        stats = dict(state.statistics_json)

        # Check wrong translation direction (outside -> inside without static mapping)
        if in_role == "outside" and out_role == "inside":
            static_rev = next(
                (
                    t
                    for t in state.translations_json
                    if t["node_name"] == request.node_name
                    and t["nat_type"] == "STATIC"
                    and t["inside_global"] == request.dst_ip
                ),
                None,
            )
            if static_rev:
                after_dst = f"{static_rev['inside_local']}:{request.dst_port}"
                stats["hits"] = stats.get("hits", 0) + 1
                state.statistics_json = stats
                await self.nat_repo.save(state)
                return NATTranslationResponse(
                    translated=True,
                    nat_type="UNTRANSLATE",
                    before_nat=f"{request.dst_ip}:{request.dst_port}",
                    after_nat=after_dst,
                    inside_local=static_rev["inside_local"],
                    inside_global=static_rev["inside_global"],
                    outside_local=request.src_ip,
                    outside_global=request.src_ip,
                    verdict=PacketFlowVerdict(
                        engine="NAT",
                        permitted=True,
                        action="NAT_OUTSIDE_TO_INSIDE_UNTRANSLATED",
                        reason=f"Static NAT untranslated destination {request.dst_ip} -> {static_rev['inside_local']}.",
                    ),
                )

            stats["misses"] = stats.get("misses", 0) + 1
            state.statistics_json = stats
            await self.nat_repo.save(state)
            return NATTranslationResponse(
                translated=False,
                before_nat=before_str,
                after_nat=before_str,
                verdict=PacketFlowVerdict(
                    engine="NAT",
                    permitted=True,
                    action="NAT_BYPASSED_OUTSIDE_TO_INSIDE",
                    reason="Unsolicited outside-to-inside flow has no static NAT mapping.",
                ),
            )

        if in_role != "inside" or out_role != "outside":
            stats["misses"] = stats.get("misses", 0) + 1
            state.statistics_json = stats
            await self.nat_repo.save(state)
            return NATTranslationResponse(
                translated=False,
                before_nat=before_str,
                after_nat=before_str,
                verdict=PacketFlowVerdict(
                    engine="NAT",
                    permitted=True,
                    action="NAT_NOT_APPLICABLE_ROLES",
                    reason=f"Interfaces {request.ingress_interface} ({in_role}) -> {request.egress_interface} ({out_role}) do not form an inside->outside NAT boundary.",
                ),
            )

        node_rules = [r for r in state.rules_json if r["node_name"] == request.node_name]

        # 1. Static NAT match (highest priority)
        for rule in node_rules:
            if rule["kind"] == "STATIC" and rule["inside_local"] == request.src_ip:
                after_str = f"{rule['inside_global']}:{request.src_port}"
                stats["hits"] = stats.get("hits", 0) + 1
                state.statistics_json = stats
                await self.nat_repo.save(state)
                return NATTranslationResponse(
                    translated=True,
                    nat_type="STATIC",
                    before_nat=before_str,
                    after_nat=after_str,
                    inside_local=f"{request.src_ip}:{request.src_port}",
                    inside_global=after_str,
                    outside_local=f"{request.dst_ip}:{request.dst_port}",
                    outside_global=f"{request.dst_ip}:{request.dst_port}",
                    verdict=PacketFlowVerdict(
                        engine="NAT",
                        permitted=True,
                        action="NAT_STATIC_TRANSLATED",
                        reason=f"Static NAT translated {request.src_ip} -> {rule['inside_global']}.",
                        matched_rule_or_state=rule["raw"],
                    ),
                )

        # 2. Dynamic NAT / PAT Overload rules evaluated against ACL Engine
        for rule in node_rules:
            if rule["kind"] not in ("DYNAMIC_INTERFACE", "DYNAMIC_POOL"):
                continue

            acl_eval = await self.acl_engine.evaluate_packet(
                session_id,
                ACLPacketEvalRequest(
                    node_name=request.node_name,
                    acl_name=rule["acl_name"],
                    protocol=request.protocol,
                    src_ip=request.src_ip,
                    dst_ip=request.dst_ip,
                    src_port=request.src_port,
                    dst_port=request.dst_port,
                    increment_counters=True,
                ),
            )
            if not acl_eval.verdict.permitted:
                continue

            # Determine Inside Global IP
            global_ip: Optional[str] = None
            if rule["kind"] == "DYNAMIC_INTERFACE":
                # Resolve WAN outside interface IP from latest snapshot
                from app.ene.repositories.ene_repositories import NetworkStateRepository

                snap = await NetworkStateRepository(self.db).get_latest_snapshot(session_id)
                if snap:
                    dev = next((d for d in snap.devices if d.node_name == request.node_name), None)
                    if dev:
                        out_if_data = dev.interfaces_json.get(rule["outside_interface"], {})
                        if out_if_data.get("ipv4"):
                            global_ip = out_if_data["ipv4"].split()[0].split("/")[0]
            elif rule["kind"] == "DYNAMIC_POOL":
                pool = state.pools_json.get(f"{request.node_name}:{rule['pool_name']}")
                if pool:
                    start_int = int(ipaddress.IPv4Address(pool["start_ip"]))
                    end_int = int(ipaddress.IPv4Address(pool["end_ip"]))
                    allocated_ips = {
                        t["inside_global"].split(":")[0]
                        for t in state.translations_json
                        if t["node_name"] == request.node_name and t["nat_type"] == "DYNAMIC"
                    }
                    if rule.get("overload"):
                        global_ip = pool["start_ip"]
                    else:
                        for ip_i in range(start_int, end_int + 1):
                            cand = str(ipaddress.IPv4Address(ip_i))
                            if cand not in allocated_ips:
                                global_ip = cand
                                break
                        if not global_ip:
                            faults = list(state.fault_signatures_json)
                            faults.append(
                                PhaseCFaultSignature(
                                    engine="NAT",
                                    fault_code="NAT_POOL_EXHAUSTION",
                                    severity=FaultSeverity.CRITICAL,
                                    node_name=request.node_name,
                                    summary=f"Dynamic NAT pool '{rule['pool_name']}' on {request.node_name} is exhausted",
                                    root_cause="All public IPs in the dynamic NAT pool are allocated without 'overload' (PAT) enabled.",
                                    remediation_hint=f"Append 'overload' to 'ip nat inside source list {rule['acl_name']} pool {rule['pool_name']} overload'.",
                                    ccna_objective="4.1 Configure and verify inside source NAT using static and pools",
                                ).model_dump(mode="json")
                            )
                            state.fault_signatures_json = faults
                            stats["misses"] = stats.get("misses", 0) + 1
                            state.statistics_json = stats
                            await self.nat_repo.save(state)
                            return NATTranslationResponse(
                                translated=False,
                                before_nat=before_str,
                                after_nat=before_str,
                                verdict=PacketFlowVerdict(
                                    engine="NAT",
                                    permitted=False,
                                    action="NAT_POOL_EXHAUSTED",
                                    reason=f"NAT pool '{rule['pool_name']}' exhausted and overload is disabled.",
                                ),
                            )

            if not global_ip:
                continue

            is_overload = bool(rule.get("overload"))
            translated_port = (1024 + (len(state.translations_json) % 60000)) if is_overload else request.src_port
            after_str = f"{global_ip}:{translated_port}"
            nat_mode = "PAT_OVERLOAD" if is_overload else "DYNAMIC"

            translations = list(state.translations_json)
            translations.append(
                {
                    "node_name": request.node_name,
                    "nat_type": nat_mode,
                    "protocol": request.protocol,
                    "inside_local": before_str,
                    "inside_global": after_str,
                    "outside_local": f"{request.dst_ip}:{request.dst_port}",
                    "outside_global": f"{request.dst_ip}:{request.dst_port}",
                    "hits": 1,
                    "status": "ACTIVE",
                    "created_at": datetime.now(timezone.utc).isoformat(),
                }
            )
            stats["hits"] = stats.get("hits", 0) + 1
            stats["total_translations"] = len(translations)
            stats["dynamic_translations"] = sum(1 for t in translations if t.get("nat_type") != "STATIC")

            state.translations_json = translations
            state.statistics_json = stats
            await self.nat_repo.save(state)

            return NATTranslationResponse(
                translated=True,
                nat_type=nat_mode,  # type: ignore[arg-type]
                before_nat=before_str,
                after_nat=after_str,
                inside_local=before_str,
                inside_global=after_str,
                outside_local=f"{request.dst_ip}:{request.dst_port}",
                outside_global=f"{request.dst_ip}:{request.dst_port}",
                verdict=PacketFlowVerdict(
                    engine="NAT",
                    permitted=True,
                    action=f"NAT_{nat_mode}_TRANSLATED",
                    reason=f"{nat_mode} translated {before_str} -> {after_str}.",
                    matched_rule_or_state=rule["raw"],
                ),
            )

        stats["misses"] = stats.get("misses", 0) + 1
        state.statistics_json = stats
        await self.nat_repo.save(state)
        return NATTranslationResponse(
            translated=False,
            before_nat=before_str,
            after_nat=before_str,
            verdict=PacketFlowVerdict(
                engine="NAT",
                permitted=True,
                action="NAT_NO_RULE_MATCHED",
                reason=f"Source {request.src_ip} did not match any NAT ACL or static mapping on {request.node_name}.",
            ),
        )

    async def collect_fault_signatures(self, session_id: UUID) -> List[PhaseCFaultSignature]:
        state = await self.nat_repo.get_by_session(session_id)
        if not state:
            return []
        return [PhaseCFaultSignature.model_validate(f) for f in state.fault_signatures_json]
