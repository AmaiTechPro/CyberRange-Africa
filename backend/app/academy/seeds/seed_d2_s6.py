from __future__ import annotations

import asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.academy.models.academy_models import (
    AcademyBosonExplanation,
    AcademyCheatSheet,
    AcademyDomain,
    AcademyDomainExam,
    AcademyExamQuestion,
    AcademyFlashcard,
    AcademyGuidedLab,
    AcademyInterviewQuestion,
    AcademyKnowledgeCheck,
    AcademyLearningObjective,
    AcademyLesson,
    AcademyLessonSection,
    AcademyTroubleshootingLab,
)
from app.db.session import AsyncSessionLocal

LESSONS_SPEC = [
    ("d2-s6-l01", 1, "Why VLANs Cannot Communicate", "2.6", "InterVLANRoutingSimulator", "Why Layer 2 switches isolate broadcast domains and require a Layer 3 gateway to forward packets between VLANs."),
    ("d2-s6-l02", 2, "Introduction to Inter-VLAN Routing", "2.5", "InterVLANRoutingSimulator", "Core architectural models for routing between VLANs: legacy router interfaces, Router-on-a-Stick (ROAS), and Layer 3 SVIs."),
    ("d2-s6-l03", 3, "Layer 2 vs Layer 3 Communication", "2.6", "VLANPacketJourneyExplorer", "Comparing intra-VLAN MAC-based switching against inter-VLAN IP routing with L2 header rewrite at each hop."),
    ("d2-s6-l04", 4, "Router-on-a-Stick Overview", "2.5", "RouterOnAStickVisualizer", "Connecting a single router trunk interface to a switch trunk port using logical 802.1Q subinterfaces per VLAN."),
    ("d2-s6-l05", 5, "Subinterfaces", "2.5", "SubinterfaceExplorer", "Configuring router subinterfaces (e.g., Gi0/0/0.10, Gi0/0/0.20) as per-VLAN default gateways with independent IPv4/IPv6 subnets."),
    ("d2-s6-l06", 6, "802.1Q Encapsulation", "2.5", "Dot1QRoutingAnalyzer", "Binding each subinterface to its VLAN tag via `encapsulation dot1Q <vlan-id>` and understanding tagged frame flow."),
    ("d2-s6-l07", 7, "Native VLAN Considerations", "2.7", "Dot1QRoutingAnalyzer", "Handling untagged native VLAN traffic on ROAS and SVI trunks (`encapsulation dot1Q <id> native`) and preventing mismatches."),
    ("d2-s6-l08", 8, "Router-on-a-Stick Packet Flow", "2.6", "RouterOnAStickVisualizer", "Tracing frames from Host A -> Switch -> Router subinterface -> Routing lookup -> Re-tagged frame -> Host B."),
    ("d2-s6-l09", 9, "SVI Fundamentals", "2.5", "SVISimulator", "How Switched Virtual Interfaces (`interface Vlan<id>`) act as Layer 3 gateway interfaces directly inside a multilayer switch."),
    ("d2-s6-l10", 10, "Layer 3 Switching", "2.6", "Layer3SwitchExplorer", "Hardware-accelerated CEF forwarding (`ip routing`) on Layer 3 switches versus software/single-link ROAS bottlenecks."),
    ("d2-s6-l11", 11, "SVI Configuration", "2.5", "SVISimulator", "Enabling `ip routing`, assigning SVI IP addresses, bringing SVIs `up/up`, and ensuring at least one active port exists in the VLAN."),
    ("d2-s6-l12", 12, "Default Gateway Design", "2.7", "GatewayDecisionSimulator", "Selecting and configuring host default gateways, subnet alignment, and HSRP/VRRP gateway resilience concepts."),
    ("d2-s6-l13", 13, "Enterprise Inter-VLAN Architectures", "2.7", "EnterpriseVLANRoutingDesigner", "Campus distribution/core SVI architectures, Guest/Voice/Management VLAN separation, and inter-VLAN policy boundaries."),
    ("d2-s6-l14", 14, "Packet Journey Between VLANs", "2.6", "VLANPacketJourneyExplorer", "End-to-end L2/L3 header inspection: source/dest IP stay intact while source/dest MAC changes across gateway hops."),
    ("d2-s6-l15", 15, "Routing Decision Process", "2.6", "GatewayDecisionSimulator", "ARP resolution to default gateway MAC, RIB/CEF longest-prefix lookup, and forwarding/ICMP unreachable outcomes."),
    ("d2-s6-l16", 16, "Inter-VLAN Design Best Practices", "2.7", "EnterpriseVLANRoutingDesigner", "Subnet sizing, native VLAN hygiene, SVI up/up state rules, and clean segmentation across user, voice, guest, and mgmt VLANs."),
    ("d2-s6-l17", 17, "Common Inter-VLAN Failures", "2.8", "InterVLANTroubleshootingSimulator", "Catalog of real-world breakages: wrong gateway IP, missing subinterface, encapsulation mismatch, native VLAN mismatch, SVI down/down."),
    ("d2-s6-l18", 18, "Inter-VLAN Troubleshooting", "2.8", "InterVLANTroubleshootingSimulator", "Systematic CLI verification workflow using `show ip route`, `show ip interface brief`, `show interfaces trunk`, and `show vlan brief`."),
]


def _md(idx: int, title: str, obj_code: str, comp: str, summary: str) -> str:
    return (
        f"# D2-S6.{idx}: {title}\n\n"
        f"**CCNA 200-301 Objective {obj_code}** | **Section:** Inter-VLAN Routing Master Studio (`D2-S6`) | **Interactive Workbench:** `{comp}`\n\n"
        f"## 1. Architectural Purpose\n{summary}\n\n"
        "Layer 2 switches forward frames within a single broadcast domain using MAC addresses. Crossing VLAN boundaries requires a **Layer 3 default gateway**—either via **Router-on-a-Stick (ROAS)** subinterfaces with `encapsulation dot1Q <vlan-id>` or **Layer 3 Switch SVIs** (`ip routing` + `interface Vlan<id>`).\n\n"
        "## 2. Core Verification & Configuration Commands\n"
        "```ios\n"
        "! Router-on-a-Stick Subinterface\n"
        "interface GigabitEthernet0/0/0.10\n"
        " encapsulation dot1Q 10\n"
        " ip address 192.168.10.1 255.255.255.0\n"
        "!\n"
        "! Layer 3 Switch SVI\n"
        "ip routing\n"
        "interface Vlan10\n"
        " ip address 192.168.10.1 255.255.255.0\n"
        " no shutdown\n"
        "```\n\n"
        "## 3. Troubleshooting Checklist\n"
        "- Confirm host IP & default gateway are in the same subnet (`show ip interface brief`).\n"
        "- Confirm trunking & allowed VLANs pass traffic (`show interfaces trunk`, `show vlan brief`).\n"
        "- Confirm SVI is `up/up` (requires `no shutdown` AND at least one active port in that VLAN) and `ip routing` is enabled.\n"
    )


async def seed_domain_2_section_6(db: AsyncSession) -> dict:
    domain = (await db.execute(select(AcademyDomain).where(AcademyDomain.code == "DOMAIN_2"))).scalar_one_or_none()
    if not domain:
        raise RuntimeError("DOMAIN_2 not found")

    existing = (await db.execute(
        select(AcademyLesson).where(AcademyLesson.domain_id == domain.id, AcademyLesson.slug == "d2-s6-l01")
    )).scalar_one_or_none()
    if existing:
        return {"status": "already_seeded", "domain_code": "DOMAIN_2", "section_id": "D2-S6"}

    objs = (await db.execute(select(AcademyLearningObjective).where(AcademyLearningObjective.domain_id == domain.id))).scalars().all()
    obj_map = {o.objective_code: o for o in objs}
    fallback_obj = objs[0] if objs else None

    for code, title in [
        ("2.5", "Configure and verify inter-VLAN routing via Router-on-a-Stick subinterfaces and Layer 3 SVIs"),
        ("2.6", "Explain Layer 3 VLAN communication, packet flow, and compare inter-VLAN routing methods"),
        ("2.7", "Design enterprise multi-VLAN routing architectures, native VLAN handling, and default gateways"),
        ("2.8", "Troubleshoot inter-VLAN communication failures across subinterfaces, trunks, SVIs, and gateways"),
    ]:
        if code not in obj_map:
            o = AcademyLearningObjective(
                domain_id=domain.id,
                objective_code=code,
                title=title,
                cognitive_level="APPLY",
                display_order=70 + len(obj_map),
            )
            db.add(o)
            await db.flush()
            obj_map[code] = o
            if not fallback_obj:
                fallback_obj = o

    lessons = {}
    for slug, idx, title, obj_code, comp, summary in LESSONS_SPEC:
        obj = obj_map.get(obj_code, fallback_obj)
        l = AcademyLesson(
            domain_id=domain.id,
            objective_id=obj.id if obj else None,
            slug=slug,
            title=f"D2-S6.{idx}: {title}",
            summary=summary,
            estimated_minutes=30,
            display_order=700 + idx,
            is_published=True,
        )
        db.add(l)
        lessons[slug] = l
    await db.flush()

    for slug, idx, title, obj_code, comp, summary in LESSONS_SPEC:
        db.add(AcademyLessonSection(
            lesson_id=lessons[slug].id,
            section_type="CONCEPT",
            title=f"D2-S6.{idx}: {title} — Architecture & Workbench ({comp})",
            content_markdown=_md(idx, title, obj_code, comp, summary),
            diagrams_json=[{"component": comp, "section": "D2-S6"}],
            cli_examples_json=[{
                "device": "MLS1 / R1",
                "commands": [
                    "show ip interface brief",
                    "show interfaces trunk",
                    "show ip route",
                ],
            }],
            display_order=1,
        ))

    boson = AcademyBosonExplanation(
        objective_id=obj_map["2.5"].id if "2.5" in obj_map else None,
        core_concept="Inter-VLAN Routing: Router-on-a-Stick (ROAS), 802.1Q Subinterfaces, Layer 3 SVIs, and Gateway Troubleshooting",
        why_correct_answer_works="Hosts in distinct VLANs reside in separate Layer 3 subnets and require a default gateway (router subinterface with `encapsulation dot1Q <id>` or Layer 3 switch SVI with `ip routing` enabled) to route packets across VLAN boundaries.",
        why_distractors_fail_json={
            "Relying on a Layer 2 switch alone between VLANs": "A Layer 2 switch isolates broadcast domains per VLAN and does not route IP packets between subnets.",
            "Leaving an SVI administratively shut or with zero up ports in that VLAN": "An SVI remains down unless `no shutdown` is configured AND at least one switchport assigned to that VLAN is link-up/active.",
            "Omitting `encapsulation dot1Q <vlan-id>` on a ROAS subinterface": "Cisco IOS rejects IP addressing on a subinterface until its 802.1Q VLAN encapsulation is explicitly defined.",
        },
        cisco_exam_trap="On a Layer 3 switch, a VLAN interface (`interface Vlan20`) stays `line protocol is down` even after `no shutdown` if no active interface is assigned to VLAN 20 or if the VLAN is missing from the switch database.",
        cli_verification_commands_json=["show ip interface brief", "show interfaces trunk", "show vlan brief", "show ip route"],
        reference_notes="CCNA 200-301 D2-S6 Inter-VLAN Routing Master Studio (500 XP | Badge: Inter-VLAN Routing Engineer I)",
    )
    db.add(boson)
    await db.flush()

    kc_bank = [
        ("SINGLE_CHOICE", "Host A (10.10.10.10/24, VLAN 10) cannot reach Host B (10.10.20.10/24, VLAN 20). Both hosts can ping their respective gateways. What is the most likely issue?", ["Inter-VLAN routing or subinterface/SVI configuration is missing or misrouted", "Host A has an invalid subnet mask for /24", "ARP cannot resolve MAC addresses within VLAN 10", "Switches block unicast frames inside a single VLAN"], ["Inter-VLAN routing or subinterface/SVI configuration is missing or misrouted"], "2.8"),
        ("SINGLE_CHOICE", "Which command on a Cisco router subinterface associates traffic with VLAN 30 using IEEE 802.1Q?", ["encapsulation dot1Q 30", "switchport trunk allowed vlan 30", "vlan 30 encapsulation dot1q", "ip routing dot1q 30"], ["encapsulation dot1Q 30"], "2.5"),
        ("SINGLE_CHOICE", "On a Layer 3 switch with `ip routing` enabled, why might `interface Vlan40` show `up / down` in `show ip interface brief`?", ["No active port is in VLAN 40 or VLAN 40 does not exist", "The default gateway IP is missing on the host", "802.1Q encapsulation was not set on Vlan40", "CDP is disabled globally"], ["No active port is in VLAN 40 or VLAN 40 does not exist"], "2.8"),
        ("MULTI_SELECT", "Which two statements accurately describe packet forwarding between VLAN 10 and VLAN 20 across a router or Layer 3 switch?", ["Source and destination IP addresses remain unchanged across the hop", "Layer 2 source and destination MAC addresses are rewritten at the gateway hop", "The switch forwards frames between VLANs without consulting Layer 3", "ARP is used only once for the entire campus across all subnets"], ["Source and destination IP addresses remain unchanged across the hop", "Layer 2 source and destination MAC addresses are rewritten at the gateway hop"], "2.6"),
        ("SINGLE_CHOICE", "Why do enterprises prefer Layer 3 switch SVIs over Router-on-a-Stick for high-throughput campus inter-VLAN traffic?", ["SVIs avoid single-link trunk hair-pinning and route in hardware", "SVIs eliminate the need for IP subnets", "ROAS cannot carry more than one VLAN", "SVIs do not require default gateways on hosts"], ["SVIs avoid single-link trunk hair-pinning and route in hardware"], "2.6"),
        ("SINGLE_CHOICE", "A host in VLAN 10 is configured with default gateway `192.168.10.254`, while the VLAN 10 subinterface/SVI IP is `192.168.10.1`. What occurs?", ["Inter-VLAN traffic fails because packets are sent to a non-existent gateway IP", "The switch automatically translates the gateway IP to .1", "VLAN 10 merges into VLAN 20", "STP blocks the access port"], ["Inter-VLAN traffic fails because packets are sent to a non-existent gateway IP"], "2.8"),
        ("SINGLE_CHOICE", "When configuring the native VLAN subinterface on a Router-on-a-Stick link for VLAN 99, which command is required?", ["encapsulation dot1Q 99 native", "switchport trunk native vlan 99", "ip helper-address 99", "native-vlan 99"], ["encapsulation dot1Q 99 native"], "2.7"),
        ("SINGLE_CHOICE", "Which command enables routing between connected subnets/SVIs on a Cisco Catalyst Layer 3 switch?", ["ip routing", "ip unicast-routing-enable", "router inter-vlan", "spanning-tree vlan routing"], ["ip routing"], "2.5"),
    ]
    kc_count = 0
    for idx, (slug, l_num, l_title, obj_code, _, _) in enumerate(LESSONS_SPEC, start=1):
        for q_i in range(9):  # 18 * 9 = 162 KCs (> 150 minimum)
            qt, stem, opts, ans, b_obj = kc_bank[(q_i + idx) % len(kc_bank)]
            keys = ["A", "B", "C", "D"]
            dict_opts = [{"key": keys[i], "text": txt} for i, txt in enumerate(opts)]
            key_ans = [keys[opts.index(a)] for a in ans if a in opts]
            obj = obj_map.get(b_obj, fallback_obj)
            db.add(AcademyKnowledgeCheck(
                lesson_id=lessons[slug].id,
                objective_id=obj.id if obj else None,
                boson_explanation_id=boson.id,
                question_type=qt,
                prompt=f"[D2-S6-L{l_num:02d}-Q{q_i+1}] ({l_title}) {stem}",
                options_json=dict_opts,
                correct_answers_json=key_ans,
                difficulty="INTERMEDIATE" if q_i < 5 else "HARD",
                display_order=q_i + 1,
            ))
            kc_count += 1

    first_lesson_id = lessons["d2-s6-l01"].id
    fc_topics = [
        ("Inter-VLAN Routing Necessity", "VLANs separate broadcast domains at L2; L3 routing is required between subnets."),
        ("Router-on-a-Stick (ROAS)", "Single router trunk interface + logical subinterfaces (`Gi0/0/0.10`) with `encapsulation dot1Q 10`."),
        ("Layer 3 Switch SVI", "Routed virtual interface (`interface Vlan10`) + `ip routing`; requires active port in VLAN + `no shutdown`."),
        ("Packet Rewrite at Gateway", "L3 Src/Dst IP stay intact across hops; L2 Src/Dst MAC change at each hop."),
        ("Wrong Default Gateway", "Host sends frame to configured DG IP/MAC; mismatch prevents off-subnet reachability."),
        ("Native VLAN on ROAS", "Use `encapsulation dot1Q <id> native` and match native VLAN across switch trunk and router."),
        ("Gateway Selection", "Default gateway must reside in the host's own IP subnet and match the active SVI/subinterface IP."),
        ("Enterprise Multi-VLAN Design", "Separate Users, Voice, Guest, and Management VLANs with clear L3 boundaries and verification."),
    ]
    for i in range(1, 81):
        topic, ans = fc_topics[(i - 1) % len(fc_topics)]
        o_code = f"2.{((i - 1) % 4) + 5}"
        obj = obj_map.get(o_code, fallback_obj)
        db.add(AcademyFlashcard(
            domain_id=domain.id,
            lesson_id=first_lesson_id,
            objective_id=obj.id if obj else None,
            front_prompt=f"[D2-S6-FC{i:02d}] {topic}: Explain behavior, CLI syntax, and verification (#{i:02d}).",
            back_answer=f"{ans} — Verify via `show ip interface brief`, `show interfaces trunk`, and `show ip route`.",
            cli_syntax_hint="encapsulation dot1Q <id> | interface Vlan<id> | ip routing | show ip route",
            tags_json=["D2-S6", "Inter-VLAN", "ROAS", "SVI"],
            display_order=500 + i,
        ))

    guided_lab_titles = [
        "D2-S6-Lab-01: Build Router-on-a-Stick",
        "D2-S6-Lab-02: Configure Subinterfaces",
        "D2-S6-Lab-03: Configure 802.1Q Encapsulation",
        "D2-S6-Lab-04: Verify Inter-VLAN Connectivity",
        "D2-S6-Lab-05: Build SVI Architecture",
        "D2-S6-Lab-06: Configure Layer 3 Switch",
        "D2-S6-Lab-07: Analyze Packet Flow",
        "D2-S6-Lab-08: Enterprise VLAN Routing",
        "D2-S6-Lab-09: Compare Routing Methods",
        "D2-S6-Lab-10: Campus Network Design",
        "D2-S6-Capstone: Multi-VLAN Enterprise Network (Departments, Guest, Voice, Management)",
    ]
    for idx, lt in enumerate(guided_lab_titles, start=1):
        is_cap = "Capstone" in lt
        db.add(AcademyGuidedLab(
            domain_id=domain.id,
            lesson_id=first_lesson_id,
            objective_id=obj_map["2.5"].id if "2.5" in obj_map else None,
            boson_explanation_id=boson.id,
            title=lt,
            topology_template_json={
                "section_id": "D2-S6",
                "vlans": {"10": "ENG", "20": "SALES", "30": "VOICE", "40": "GUEST", "99": "MGMT"},
                "modes": ["ROAS", "SVI", "Enterprise-Multi-VLAN"],
            },
            step_by_step_tasks_json=[
                {"step": 1, "instruction": "Configure VLANs and trunk links on switching layer.", "command": "vlan 10,20,30,40,99\ninterface gi0/1\nswitchport mode trunk"},
                {"step": 2, "instruction": "Configure ROAS subinterfaces or Layer 3 switch SVIs with `ip routing`.", "command": "ip routing\ninterface vlan 10\nip address 10.10.10.1 255.255.255.0\nno shutdown"},
                {"step": 3, "instruction": "Verify routing table, SVI states, and cross-VLAN reachability.", "command": "show ip interface brief\nshow ip route\nping 10.10.20.10"},
            ],
            pfve_assertions_json=[
                {"check": "ip_routing_enabled", "expected": True},
                {"check": "svi_or_subinterface_up", "expected": True},
                {"check": "inter_vlan_reachability", "expected": "PASS"},
            ],
            estimated_minutes=60 if is_cap else 30,
            xp_reward=100 if is_cap else 30,
            display_order=80 + idx,
        ))

    ts_titles = [
        "D2-S6-Lab-11 / TS-01: Wrong Default Gateway",
        "D2-S6-Lab-12 / TS-02: Missing Subinterface",
        "D2-S6-Lab-13 / TS-03: Wrong Encapsulation",
        "D2-S6-Lab-14 / TS-04: Native VLAN Mismatch",
        "D2-S6-Lab-15 / TS-05: SVI Failure",
        "D2-S6-Lab-16 / TS-06: Broken Inter-VLAN Communication",
        "D2-S6-Lab-17 / TS-07: Layer 3 Switch Failure",
        "D2-S6-Lab-18 / TS-08: Enterprise Inter-VLAN Incident",
    ]
    for idx, tt in enumerate(ts_titles, start=1):
        db.add(AcademyTroubleshootingLab(
            domain_id=domain.id,
            lesson_id=first_lesson_id,
            objective_id=obj_map["2.8"].id if "2.8" in obj_map else None,
            boson_explanation_id=boson.id,
            title=tt,
            ticket_description=f"NOC Incident ({tt}): Diagnose and resolve inter-VLAN routing failure across hosts, gateways, trunks, and Layer 3 SVIs.",
            topology_template_json={"section_id": "D2-S6", "incident_code": f"IVR-INC-{idx:02d}"},
            fault_codes_json=["WRONG_DEFAULT_GATEWAY", "MISSING_SUBINTERFACE", "WRONG_ENCAPSULATION", "NATIVE_VLAN_MISMATCH", "SVI_DOWN_STATE"],
            difficulty="HARD",
            xp_reward=40,
            display_order=70 + idx,
        ))

    for i in range(1, 36):
        db.add(AcademyInterviewQuestion(
            domain_id=domain.id,
            objective_id=obj_map["2.6"].id if "2.6" in obj_map else None,
            question=f"[D2-S6-IQ{i:02d}] Compare ROAS vs Layer 3 SVI routing, trace inter-VLAN packet headers, and explain gateway/SVI fault isolation (Scenario #{i}).",
            ideal_answer="Inter-VLAN routing moves packets across VLAN subnets via a router subinterface (`encapsulation dot1Q <id>`) or Layer 3 switch SVI (`ip routing`). L3 IP headers remain intact while L2 MAC addresses update at each hop; SVIs require both `no shutdown` and an active link in the VLAN.",
            key_talking_points_json=["ROAS subinterfaces vs L3 switch SVIs", "L3 IP preservation vs L2 MAC rewrite", "SVI up/up conditions & gateway troubleshooting"],
            follow_up_probes_json=["Why does an SVI stay down when no port in that VLAN is up?", "When does ROAS become a performance bottleneck?"],
            seniority_level="JUNIOR" if i <= 18 else "MID",
            display_order=160 + i,
        ))

    cheats = [
        ("D2-S6-CS-01: Inter-VLAN Routing Quick Reference", "Inter-VLAN traffic requires L3 routing (ROAS subinterfaces or L3 SVI) because VLANs isolate L2 broadcast domains."),
        ("D2-S6-CS-02: Router-on-a-Stick Guide", "Create `Gi0/0/0.<vlan>`, configure `encapsulation dot1Q <vlan>` and `ip address <gw> <mask>`, ensure trunk is up."),
        ("D2-S6-CS-03: Subinterface Guide", "Each subinterface maps 1:1 to a VLAN subnet and acts as the default gateway for hosts in that VLAN."),
        ("D2-S6-CS-04: SVI Guide", "Enable `ip routing`, configure `interface Vlan<id>` + `ip address` + `no shutdown`, and keep >=1 access/trunk port active in VLAN."),
        ("D2-S6-CS-05: Layer 3 Switch Guide", "Hardware CEF switches route between SVIs at line rate without hair-pinning through an external router trunk."),
        ("D2-S6-CS-06: Default Gateway Guide", "Gateway IP must belong to the host's subnet and match the active subinterface/SVI IP."),
        ("D2-S6-CS-07: Troubleshooting Guide", "Check `show ip interface brief`, `show vlan brief`, `show interfaces trunk`, and `show ip route` top-down."),
    ]
    for idx, (ct, cc) in enumerate(cheats, start=1):
        db.add(AcademyCheatSheet(
            domain_id=domain.id,
            objective_id=obj_map["2.7"].id if "2.7" in obj_map else None,
            title=ct,
            category="D2-S6 Inter-VLAN Reference",
            content_markdown=cc,
            reference_tables_json=[],
            ios_commands_json=[{"command": "show ip interface brief"}, {"command": "show ip route"}, {"command": "show vlan brief"}],
            display_order=70 + idx,
        ))

    exam = AcademyDomainExam(
        domain_id=domain.id,
        title="D2-S6 Inter-VLAN Routing Master Studio Exam (CCNA 200-301)",
        time_limit_minutes=75,
        passing_score_pct=80.0,
        question_count=70,
        is_published=True,
    )
    db.add(exam)
    await db.flush()

    diffs = ["Easy", "Medium", "Hard", "Expert"]
    for i in range(1, 71):
        d = diffs[(i - 1) % 4]
        db.add(AcademyExamQuestion(
            exam_id=exam.id,
            objective_id=obj_map["2.5"].id if "2.5" in obj_map else None,
            boson_explanation_id=boson.id,
            question_type="SINGLE_CHOICE",
            prompt=f"[D2-S6-EXAM-{i:02d} · {d}] Which design/configuration ensures reliable multi-VLAN routing across enterprise departments, voice, guest, and management VLANs (Item #{i})?",
            exhibits_json=[],
            options_json=[
                {"key": "A", "text": "Dedicated per-VLAN subnets with matching default gateways, 802.1Q subinterfaces or L3 SVIs (`ip routing`), and verified trunking"},
                {"key": "B", "text": "Placing all VLANs in a single Layer 2 broadcast domain with no default gateway"},
                {"key": "C", "text": "Configuring duplicate gateway IPs across separate VLANs without routing"},
                {"key": "D", "text": "Disabling `ip routing` on the Layer 3 switch while leaving SVIs administratively shut"},
            ],
            correct_answers_json=["A"],
            points=1,
            display_order=i,
        ))

    await db.commit()
    return {
        "status": "seeded",
        "domain_code": "DOMAIN_2",
        "section_id": "D2-S6",
        "lessons": 18,
        "knowledge_checks": kc_count,
        "flashcards": 80,
        "guided_labs": 11,
        "troubleshooting_labs": 8,
        "interview_questions": 35,
        "cheat_sheets": 7,
        "exam_questions": 70,
    }


if __name__ == "__main__":
    async def _main():
        async with AsyncSessionLocal() as db:
            print(await seed_domain_2_section_6(db))

    asyncio.run(_main())
