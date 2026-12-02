from __future__ import annotations

import ipaddress
from typing import Any, Dict, List, Optional, Tuple
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.ene.contracts.phase_b_interfaces import ACLEngineInterface
from app.ene.models.ene_models import ENENetworkSnapshot
from app.ene.models.phase_b_models import ENEACLState
from app.ene.repositories.ene_repositories import ConfigRegistryRepository
from app.ene.repositories.phase_b_repositories import ACLRepository
from app.ene.schemas.phase_b_schemas import (
    ACLPacketEvalRequest,
    ACLPacketEvalResponse,
    ENEFaultSignature,
    FaultSeverity,
    PacketFlowVerdict,
)


def _wildcard_match(ip_str: str, rule_ip: str, wildcard: str) -> bool:
    try:
        ip_int = int(ipaddress.IPv4Address(ip_str))
        net_int = int(ipaddress.IPv4Address(rule_ip))
        wc_int = int(ipaddress.IPv4Address(wildcard))
        return (ip_int & ~wc_int) == (net_int & ~wc_int)
    except ValueError:
        return False


def _parse_address_operand(tokens: List[str], idx: int) -> Tuple[str, str, int]:
    """Parses 'any', 'host <ip>', or '<ip> <wildcard>' starting at tokens[idx]."""
    tok = tokens[idx].lower()
    if tok == "any":
        return "0.0.0.0", "255.255.255.255", idx + 1
    if tok == "host" and idx + 1 < len(tokens):
        return tokens[idx + 1], "0.0.0.0", idx + 2
    if idx + 1 < len(tokens):
        return tokens[idx], tokens[idx + 1], idx + 2
    return tokens[idx], "0.0.0.0", idx + 1


def _parse_port_operand(tokens: List[str], idx: int) -> Tuple[Optional[Tuple[str, int, Optional[int]]], int]:
    if idx >= len(tokens):
        return None, idx
    op = tokens[idx].lower()
    port_map = {"www": 80, "http": 80, "https": 443, "ssh": 22, "telnet": 23, "domain": 53, "dns": 53, "ftp": 21}

    def _p(val: str) -> int:
        return port_map.get(val.lower(), int(val)) if val.lower() in port_map or val.isdigit() else -1

    if op in ("eq", "gt", "lt", "neq") and idx + 1 < len(tokens):
        return (op, _p(tokens[idx + 1]), None), idx + 2
    if op == "range" and idx + 2 < len(tokens):
        return ("range", _p(tokens[idx + 1]), _p(tokens[idx + 2])), idx + 3
    return None, idx


def _port_matches(actual: Optional[int], cond: Optional[Tuple[str, int, Optional[int]]]) -> bool:
    if cond is None:
        return True
    if actual is None:
        return False
    op, p1, p2 = cond
    if op == "eq":
        return actual == p1
    if op == "neq":
        return actual != p1
    if op == "gt":
        return actual > p1
    if op == "lt":
        return actual < p1
    if op == "range" and p2 is not None:
        return p1 <= actual <= p2
    return False


class ACLEngine(ACLEngineInterface):
    """
    Engine 5: Access Control List Engine.
    Supports Standard, Extended, and Named IPv4 ACLs (IPv6-ready structure) with
    top-down first-match evaluation, explicit implicit deny any any, hit counters,
    and troubleshooting fault signature detection.
    """

    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.acl_repo = ACLRepository(db)
        self.cfg_repo = ConfigRegistryRepository(db)

    def _parse_ace(self, acl_name: str, seq: int, raw_rule: str) -> Dict[str, Any]:
        tokens = raw_rule.strip().split()
        idx = 0
        if tokens and tokens[0].isdigit():
            seq = int(tokens[0])
            idx = 1

        action = tokens[idx].lower() if idx < len(tokens) else "deny"
        idx += 1

        is_standard = acl_name.isdigit() and (1 <= int(acl_name) <= 99 or 1300 <= int(acl_name) <= 1999)
        if is_standard:
            src_ip, src_wc, _ = _parse_address_operand(tokens, idx)
            return {
                "seq": seq,
                "action": action,
                "protocol": "ip",
                "src_ip": src_ip,
                "src_wc": src_wc,
                "src_port": None,
                "dst_ip": "0.0.0.0",
                "dst_wc": "255.255.255.255",
                "dst_port": None,
                "established": False,
                "raw": raw_rule.strip(),
            }

        protocol = tokens[idx].lower() if idx < len(tokens) else "ip"
        idx += 1
        src_ip, src_wc, idx = _parse_address_operand(tokens, idx)
        src_port, idx = _parse_port_operand(tokens, idx)
        dst_ip, dst_wc, idx = _parse_address_operand(tokens, idx)
        dst_port, idx = _parse_port_operand(tokens, idx)
        established = "established" in [t.lower() for t in tokens[idx:]]

        return {
            "seq": seq,
            "action": action,
            "protocol": protocol,
            "src_ip": src_ip,
            "src_wc": src_wc,
            "src_port": src_port,
            "dst_ip": dst_ip,
            "dst_wc": dst_wc,
            "dst_port": dst_port,
            "established": established,
            "raw": raw_rule.strip(),
        }

    async def sync_acl_state(
        self,
        session_id: UUID,
        snapshot: ENENetworkSnapshot,
    ) -> ENEACLState:
        existing = await self.acl_repo.get_by_session(session_id)
        registries = await self.cfg_repo.list_by_session(session_id)

        node_acls: Dict[str, Any] = {}
        interface_bindings: Dict[str, Any] = {}
        hit_counters: Dict[str, Any] = dict(existing.hit_counters_json) if existing else {}
        faults: List[ENEFaultSignature] = []

        for reg in registries:
            parsed = reg.parsed_running_json
            acls_for_node: Dict[str, List[Dict[str, Any]]] = {}

            for acl_name, entries in parsed.get("acls", {}).items():
                parsed_entries: List[Dict[str, Any]] = []
                has_permit = False
                for i, entry in enumerate(entries, start=1):
                    ace = self._parse_ace(acl_name, i * 10, entry["rule"])
                    counter_key = f"{reg.node_name}:{acl_name}:{ace['seq']}"
                    ace["matches"] = hit_counters.get(counter_key, 0)
                    if ace["action"] == "permit":
                        has_permit = True
                    parsed_entries.append(ace)

                    # Detect host/subnet mask inversion mistake (e.g., 255.255.255.0 used as wildcard)
                    if ace["src_wc"].startswith("255.255.") or ace["dst_wc"].startswith("255.255."):
                        faults.append(
                            ENEFaultSignature(
                                engine="ACL",
                                fault_code="ACL_WRONG_WILDCARD_MASK",
                                severity=FaultSeverity.WARNING,
                                node_name=reg.node_name,
                                summary=f"Subnet mask used instead of wildcard mask in ACL {acl_name} ({ace['raw']})",
                                root_cause="Cisco IOS ACLs require inverse wildcard bits (0.0.0.255 for /24), not subnet masks (255.255.255.0).",
                                remediation_hint=f"Invert wildcard bits in ACL '{acl_name}' on {reg.node_name}.",
                                ccna_objective="5.6 Configure and verify access control lists",
                            )
                        )

                if parsed_entries and not has_permit:
                    faults.append(
                        ENEFaultSignature(
                            engine="ACL",
                            fault_code="ACL_MISSING_PERMIT_STATEMENT",
                            severity=FaultSeverity.CRITICAL,
                            node_name=reg.node_name,
                            summary=f"ACL '{acl_name}' on {reg.node_name} has no permit entries; implicit deny blocks all traffic",
                            root_cause="Every Cisco ACL ends with an implicit 'deny ip any any'. Without at least one permit ACE, 100% of traffic is dropped.",
                            remediation_hint=f"Add an explicit 'permit' ACE to ACL '{acl_name}' on {reg.node_name}.",
                            ccna_objective="5.6 Configure and verify access control lists",
                        )
                    )

                acls_for_node[acl_name] = parsed_entries

            node_acls[reg.node_name] = acls_for_node

            # Record interface bindings and detect unbound ACL references
            node_ifs: Dict[str, Any] = {}
            for if_name, idata in parsed.get("interfaces", {}).items():
                acl_in = idata.get("acl_in")
                acl_out = idata.get("acl_out")
                if acl_in or acl_out:
                    node_ifs[if_name] = {"in": acl_in, "out": acl_out}
                for direction, ref_acl in (("in", acl_in), ("out", acl_out)):
                    if ref_acl and ref_acl not in acls_for_node:
                        faults.append(
                            ENEFaultSignature(
                                engine="ACL",
                                fault_code="ACL_UNDEFINED_REFERENCE",
                                severity=FaultSeverity.WARNING,
                                node_name=reg.node_name,
                                interface=if_name,
                                summary=f"Interface {reg.node_name}:{if_name} binds undefined ACL '{ref_acl}' ({direction})",
                                root_cause="In Cisco IOS, applying an undefined ACL permits all traffic without filtering.",
                                remediation_hint=f"Define ACL '{ref_acl}' on {reg.node_name}.",
                                ccna_objective="5.6 Configure and verify access control lists",
                            )
                        )
            interface_bindings[reg.node_name] = node_ifs

        state = existing or ENEACLState(session_id=session_id)
        state.snapshot_revision = snapshot.revision
        state.node_acls_json = node_acls
        state.interface_bindings_json = interface_bindings
        state.hit_counters_json = hit_counters
        state.fault_signatures_json = [f.model_dump(mode="json") for f in faults]

        return await self.acl_repo.save(state)

    async def evaluate_packet(
        self,
        session_id: UUID,
        request: ACLPacketEvalRequest,
    ) -> ACLPacketEvalResponse:
        state = await self.acl_repo.get_by_session(session_id)
        if not state:
            return ACLPacketEvalResponse(
                node_name=request.node_name,
                verdict=PacketFlowVerdict(
                    engine="ACL",
                    permitted=True,
                    action="PERMIT_NO_ACL_STATE",
                    reason="No ACL state initialized for session.",
                ),
            )

        acl_name = request.acl_name
        if not acl_name and request.interface and request.direction:
            acl_name = (
                state.interface_bindings_json.get(request.node_name, {})
                .get(request.interface, {})
                .get(request.direction)
            )

        if not acl_name:
            return ACLPacketEvalResponse(
                node_name=request.node_name,
                verdict=PacketFlowVerdict(
                    engine="ACL",
                    permitted=True,
                    action="PERMIT_NO_ACL_BOUND",
                    reason="No ACL applied to target interface/direction.",
                ),
            )

        entries = state.node_acls_json.get(request.node_name, {}).get(acl_name)
        if entries is None:
            return ACLPacketEvalResponse(
                node_name=request.node_name,
                acl_name=acl_name,
                verdict=PacketFlowVerdict(
                    engine="ACL",
                    permitted=True,
                    action="PERMIT_UNDEFINED_ACL",
                    reason=f"ACL '{acl_name}' is not defined on {request.node_name} (IOS permits by default).",
                ),
            )

        hit_counters = dict(state.hit_counters_json)
        evaluated: List[Dict[str, Any]] = []

        for ace in entries:
            proto_ok = ace["protocol"] in ("ip", request.protocol.lower())
            src_ok = _wildcard_match(request.src_ip, ace["src_ip"], ace["src_wc"])
            dst_ok = _wildcard_match(request.dst_ip, ace["dst_ip"], ace["dst_wc"])
            sport_ok = _port_matches(request.src_port, tuple(ace["src_port"]) if ace["src_port"] else None)
            dport_ok = _port_matches(request.dst_port, tuple(ace["dst_port"]) if ace["dst_port"] else None)
            est_ok = (not ace["established"]) or request.tcp_established

            matched = proto_ok and src_ok and dst_ok and sport_ok and dport_ok and est_ok
            evaluated.append({"seq": ace["seq"], "raw": ace["raw"], "matched": matched})

            if matched:
                counter_key = f"{request.node_name}:{acl_name}:{ace['seq']}"
                if request.increment_counters:
                    hit_counters[counter_key] = hit_counters.get(counter_key, 0) + 1
                    ace["matches"] = hit_counters[counter_key]
                    state.hit_counters_json = hit_counters
                    await self.acl_repo.save(state)

                permitted = ace["action"] == "permit"
                return ACLPacketEvalResponse(
                    node_name=request.node_name,
                    acl_name=acl_name,
                    evaluated_entries=evaluated,
                    verdict=PacketFlowVerdict(
                        engine="ACL",
                        permitted=permitted,
                        action="PERMIT" if permitted else "DENY_EXPLICIT_ACE",
                        reason=f"Matched ACE {ace['seq']} ({ace['raw']}) in ACL '{acl_name}'.",
                        matched_rule_or_state=ace["raw"],
                        metadata={"seq": ace["seq"], "matches": ace.get("matches", 1)},
                    ),
                )

        # Implicit deny any any at bottom of every ACL
        implicit_key = f"{request.node_name}:{acl_name}:implicit_deny"
        if request.increment_counters:
            hit_counters[implicit_key] = hit_counters.get(implicit_key, 0) + 1
            state.hit_counters_json = hit_counters
            await self.acl_repo.save(state)

        return ACLPacketEvalResponse(
            node_name=request.node_name,
            acl_name=acl_name,
            evaluated_entries=evaluated,
            verdict=PacketFlowVerdict(
                engine="ACL",
                permitted=False,
                action="DENY_IMPLICIT",
                reason=f"No ACE matched in ACL '{acl_name}'; dropped by implicit deny any any.",
                matched_rule_or_state="deny ip any any (implicit)",
                metadata={"implicit_matches": hit_counters.get(implicit_key, 1)},
            ),
        )

    async def evaluate_packet_flow(self, session_id: UUID, **kwargs) -> PacketFlowVerdict:
        req = ACLPacketEvalRequest(**kwargs)
        resp = await self.evaluate_packet(session_id, req)
        return resp.verdict

    async def collect_fault_signatures(self, session_id: UUID) -> List[ENEFaultSignature]:
        state = await self.acl_repo.get_by_session(session_id)
        if not state:
            return []
        return [ENEFaultSignature.model_validate(f) for f in state.fault_signatures_json]
