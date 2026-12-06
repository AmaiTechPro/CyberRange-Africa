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
    ("d2-s7-l01", 1, "The Layer 2 Loop Problem", "2.9", "LoopGeneratorSimulator", "Why redundant Ethernet links without loop prevention create cyclic frame forwarding and unstable topologies."),
    ("d2-s7-l02", 2, "Broadcast Storms", "2.9", "LoopGeneratorSimulator", "How broadcast, unknown unicast, and multicast frames multiply across redundant switch links and saturate bandwidth."),
    ("d2-s7-l03", 3, "MAC Address Table Instability", "2.9", "LoopGeneratorSimulator", "How flapping source MAC entries across ports cause CAM table thrashing and misdirected unicast frames."),
    ("d2-s7-l04", 4, "Introduction to STP", "2.9", "STPElectionSimulator", "How IEEE 802.1D Spanning Tree Protocol builds a loop-free logical topology while retaining redundant physical paths."),
    ("d2-s7-l05", 5, "Bridge ID Fundamentals", "2.12", "RootBridgeVisualizer", "Structure of the 8-byte Bridge ID (BID): bridge priority/extended system ID plus switch MAC address; lowest BID wins."),
    ("d2-s7-l06", 6, "STP Election Overview", "2.12", "STPElectionSimulator", "End-to-end STP election workflow: Root Bridge selection, per-switch Root Ports, and per-segment Designated Ports."),
    ("d2-s7-l07", 7, "Root Bridge Election", "2.12", "RootBridgeVisualizer", "How switches compare Bridge IDs via BPDUs to elect a single Root Bridge per STP instance/VLAN."),
    ("d2-s7-l08", 8, "Root Port Selection", "2.10", "PortRoleSimulator", "How each non-root switch selects its single lowest-cost path port toward the Root Bridge (with BID/port tie-breakers)."),
    ("d2-s7-l09", 9, "Designated Port Selection", "2.10", "PortRoleSimulator", "How each network segment elects one Designated Port with the lowest root path cost to forward traffic toward the root."),
    ("d2-s7-l10", 10, "Alternate Port Selection", "2.10", "PortRoleSimulator", "How non-designated, non-root ports become Alternate (blocking) ports to break loops deterministically."),
    ("d2-s7-l11", 11, "Path Cost Calculations", "2.10", "PathCostCalculator", "Calculating cumulative STP root path cost across link speeds (100 Mbps = 19, 1G = 4, 10G = 2 in standard/long cost tables)."),
    ("d2-s7-l12", 12, "STP Port Roles", "2.10", "PortRoleSimulator", "Comparing Root Port, Designated Port, Alternate Port, and Backup Port roles across campus topologies."),
    ("d2-s7-l13", 13, "STP Port States", "2.11", "PortStateSimulator", "Tracing STP port states and timers (Blocking, Listening, Learning, Forwarding, Disabled; hello/forward delay/max age)."),
    ("d2-s7-l14", 14, "BPDU Fundamentals", "2.9", "BPDUAnalyzer", "Configuration vs TCN Bridge Protocol Data Units: root BID, root path cost, sender BID, port ID, and timers."),
    ("d2-s7-l15", 15, "Superior and Inferior BPDUs", "2.12", "BPDUAnalyzer", "How switches evaluate incoming BPDUs, accept superior BPDUs, and ignore/override inferior BPDUs."),
    ("d2-s7-l16", 16, "Convergence Process", "2.11", "ConvergenceViewer", "How STP detects link/root failures, ages out stale timers, transitions ports, and restores loop-free forwarding."),
    ("d2-s7-l17", 17, "Topology Change Notifications", "2.11", "TopologyChangeVisualizer", "How Topology Change Notifications (TCNs) propagate to the root and shorten CAM aging timers to flush stale MACs."),
    ("d2-s7-l18", 18, "PortFast Fundamentals", "2.13", "PortFastExplorer", "Immediately placing edge host access ports into Forwarding state while still participating in STP loop logic."),
    ("d2-s7-l19", 19, "BPDU Guard", "2.13", "BPDUGuardSimulator", "Err-disabling PortFast-enabled ports when an unexpected BPDU arrives from a rogue switch or miswired link."),
    ("d2-s7-l20", 20, "Root Guard", "2.13", "RootGuardExplorer", "Preventing downstream/untrusted switches from becoming the Root Bridge by placing affected ports in root-inconsistent state."),
    ("d2-s7-l21", 21, "Loop Guard", "2.13", "LoopGuardExplorer", "Protecting blocked/alternate ports from unidirectional link failures or lost BPDUs that could cause loops."),
    ("d2-s7-l22", 22, "Enterprise STP Design", "2.12", "EnterpriseSTPDesigner", "Aligning Root Bridge placement with core/distribution switches and secondary backup roots across campus VLANs."),
    ("d2-s7-l23", 23, "STP Failure Scenarios", "2.13", "LoopGeneratorSimulator", "Diagnosing unidirectional links, unintended root elections, BPDU guard err-disable events, and suboptimal paths."),
    ("d2-s7-l24", 24, "STP Troubleshooting Methodology", "2.13", "EnterpriseSTPDesigner", "Structured CLI triage using `show spanning-tree`, `show spanning-tree root`, `show spanning-tree interface`, and `show interfaces status err-disabled`."),
]


def _md(idx: int, title: str, obj_code: str, comp: str, summary: str) -> str:
    return (
        f"# D2-S7.{idx}: {title}\n\n"
        f"**CCNA 200-301 Objective {obj_code}** | **Section:** Spanning Tree Protocol (STP) Master Studio (`D2-S7`) | **Interactive Workbench:** `{comp}`\n\n"
        f"## 1. Architectural Purpose\n{summary}\n\n"
        "Spanning Tree Protocol (**STP**) prevents Layer 2 loops in redundant switched topologies by electing a single **Root Bridge** (lowest Bridge ID), "
        "selecting one **Root Port** per non-root switch (lowest root path cost), electing one **Designated Port** per segment, and placing remaining ports in "
        "**Alternate/Blocking** state.\n\n"
        "## 2. STP Protection & Verification Commands\n"
        "```ios\n"
        "spanning-tree vlan 10,20 root primary\n"
        "spanning-tree portfast default\n"
        "spanning-tree portfast bpduguard default\n"
        "show spanning-tree vlan 10\n"
        "show spanning-tree root\n"
        "```\n\n"
        "## 3. Predict Before You Deploy\n"
        "- **Root Bridge:** Lowest Bridge ID (Priority + Extended System ID + MAC address).\n"
        "- **Protections:** `PortFast` on host edge ports, `BPDU Guard` to err-disable unexpected BPDUs, `Root Guard` to protect root placement, and `Loop Guard` against missing BPDUs/unidirectional links.\n"
    )


async def seed_domain_2_section_7(db: AsyncSession) -> dict:
    domain = (await db.execute(select(AcademyDomain).where(AcademyDomain.code == "DOMAIN_2"))).scalar_one_or_none()
    if not domain:
        raise RuntimeError("DOMAIN_2 not found")

    existing = (await db.execute(
        select(AcademyLesson).where(AcademyLesson.domain_id == domain.id, AcademyLesson.slug == "d2-s7-l01")
    )).scalar_one_or_none()
    if existing:
        return {"status": "already_seeded", "domain_code": "DOMAIN_2", "section_id": "D2-S7"}

    objs = (await db.execute(select(AcademyLearningObjective).where(AcademyLearningObjective.domain_id == domain.id))).scalars().all()
    obj_map = {o.objective_code: o for o in objs}
    fallback_obj = objs[0] if objs else None

    for code, title in [
        ("2.9", "Explain STP operation, Layer 2 loop mechanics, BPDU exchanges, and port states"),
        ("2.10", "Determine STP port roles (Root, Designated, Alternate/Backup) and calculate path costs"),
        ("2.11", "Determine STP port states, convergence behavior, and Topology Change Notifications"),
        ("2.12", "Explain root bridge election, Bridge ID tie-breakers, and enterprise STP topology design"),
        ("2.13", "Troubleshoot STP environments and configure PortFast, BPDU Guard, Root Guard, and Loop Guard"),
    ]:
        if code not in obj_map:
            o = AcademyLearningObjective(
                domain_id=domain.id,
                objective_code=code,
                title=title,
                cognitive_level="APPLY",
                display_order=80 + len(obj_map),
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
            title=f"D2-S7.{idx}: {title}",
            summary=summary,
            estimated_minutes=35,
            display_order=800 + idx,
            is_published=True,
        )
        db.add(l)
        lessons[slug] = l
    await db.flush()

    for slug, idx, title, obj_code, comp, summary in LESSONS_SPEC:
        db.add(AcademyLessonSection(
            lesson_id=lessons[slug].id,
            section_type="CONCEPT",
            title=f"D2-S7.{idx}: {title} — Architecture & Workbench ({comp})",
            content_markdown=_md(idx, title, obj_code, comp, summary),
            diagrams_json=[{"component": comp, "section": "D2-S7"}],
            cli_examples_json=[{
                "device": "CORE-SW1 / DIST-SW1",
                "commands": [
                    "show spanning-tree vlan 10",
                    "show spanning-tree root",
                    "show interfaces status err-disabled",
                ],
            }],
            display_order=1,
        ))

    boson = AcademyBosonExplanation(
        objective_id=obj_map["2.9"].id if "2.9" in obj_map else None,
        core_concept="Spanning Tree Protocol (STP) Elections, Port Roles & States, Path Costs, Convergence, and Guard Mechanisms",
        why_correct_answer_works="STP eliminates Layer 2 loops by electing a single Root Bridge (lowest BID), choosing lowest-cost Root Ports on non-root switches, selecting Designated Ports per segment, and blocking redundant paths.",
        why_distractors_fail_json={
            "Higher Bridge ID or higher path cost winning Root/Root Port": "STP selects the lowest Bridge ID for Root Bridge and lowest cumulative root path cost for Root Ports.",
            "Enabling PortFast on switch-to-switch trunk links": "PortFast bypasses listening/learning delay for end-user host ports; trunk links carry BPDUs and must not use PortFast without loop safeguards.",
            "Ignoring BPDU Guard err-disable recovery": "When BPDU Guard triggers on an access port receiving a BPDU, the port enters `err-disabled` and requires root-cause remediation plus shutdown/no shutdown or errdisable recovery.",
        },
        cisco_exam_trap="Remember that `BPDU Guard` puts a port in `err-disabled` upon receiving a BPDU, whereas `Root Guard` puts a port in `root-inconsistent` (blocking) upon receiving a superior BPDU without err-disabling the interface.",
        cli_verification_commands_json=["show spanning-tree vlan 10", "show spanning-tree root", "show spanning-tree interface gi0/1 detail"],
        reference_notes="CCNA 200-301 D2-S7 Spanning Tree Protocol (STP) Master Studio (600 XP | Badge: STP Convergence Specialist I)",
    )
    db.add(boson)
    await db.flush()

    kc_bank = [
        ("SINGLE_CHOICE", "Which switch becomes the Root Bridge in an STP VLAN instance?", ["The switch with the lowest Bridge ID (priority + system ID + MAC)", "The switch with the highest management IP address", "The switch with the most active trunk ports", "The switch with the highest Bridge ID"], ["The switch with the lowest Bridge ID (priority + system ID + MAC)"], "2.12"),
        ("SINGLE_CHOICE", "On a non-root switch, which port role represents the lowest-cost path toward the Root Bridge?", ["Root Port", "Designated Port", "Alternate Port", "Backup Port"], ["Root Port"], "2.10"),
        ("SINGLE_CHOICE", "A PortFast-enabled access port receives an incoming BPDU when `spanning-tree bpduguard enable` is active. What occurs?", ["The interface transitions to err-disabled state", "The interface becomes the new Root Port", "The switch disables STP across all VLANs", "The BPDU is forwarded as multicast data without action"], ["The interface transitions to err-disabled state"], "2.13"),
        ("MULTI_SELECT", "Which two problems occur in an Ethernet LAN with redundant links when STP or loop prevention is absent?", ["Broadcast storms saturating switch links", "MAC address table instability (flapping MACs)", "Automatic OSPF neighbor adjacency loss", "IPv4 subnet mask overlap"], ["Broadcast storms saturating switch links", "MAC address table instability (flapping MACs)"], "2.9"),
        ("SINGLE_CHOICE", "Which STP port state learns MAC addresses and listens for BPDUs, but does NOT forward user data frames?", ["Learning", "Forwarding", "Disabled", "Blocking"], ["Learning"], "2.11"),
        ("SINGLE_CHOICE", "What is the role of Root Guard on a designated switch port?", ["Blocks superior BPDUs from an untrusted switch so it cannot usurp the Root Bridge", "Automatically configures EtherChannel LACP on the link", "Accelerates MAC aging timers to 1 second", "Encrypts BPDU frames with IPsec"], ["Blocks superior BPDUs from an untrusted switch so it cannot usurp the Root Bridge"], "2.13"),
        ("SINGLE_CHOICE", "Why does a Topology Change Notification (TCN) matter during STP convergence?", ["It prompts switches to shorten CAM aging timers so stale MAC entries expire faster", "It replaces 802.1Q tags with GRE headers", "It assigns DHCP addresses to switches", "It disables Layer 3 routing on SVIs"], ["It prompts switches to shorten CAM aging timers so stale MAC entries expire faster"], "2.11"),
        ("SINGLE_CHOICE", "Which command displays the Root Bridge ID, cost, and port details for a specific VLAN?", ["show spanning-tree vlan <id>", "show ip arp", "show cdp neighbors detail", "show vlan brief"], ["show spanning-tree vlan <id>"], "2.13"),
    ]
    kc_count = 0
    for idx, (slug, l_num, l_title, obj_code, _, _) in enumerate(LESSONS_SPEC, start=1):
        for q_i in range(10):  # 24 * 10 = 240 KCs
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
                prompt=f"[D2-S7-L{l_num:02d}-Q{q_i+1:02d}] ({l_title}) {stem}",
                options_json=dict_opts,
                correct_answers_json=key_ans,
                difficulty="INTERMEDIATE" if q_i < 6 else "HARD",
                display_order=q_i + 1,
            ))
            kc_count += 1

    first_lesson_id = lessons["d2-s7-l01"].id
    fc_topics = [
        ("Bridge ID & Root Election", "Lowest Bridge ID (Priority/Ext-Sys-ID + MAC) wins Root Bridge."),
        ("Root Port Selection", "Lowest cumulative root path cost on non-root switch; tie-break by sender BID, port priority, port ID."),
        ("Designated Port Selection", "Lowest path cost to Root Bridge on each segment wins Designated role."),
        ("Alternate / Blocking Role", "Prevents loops by blocking redundant path while keeping warm standby."),
        ("STP Port States", "Blocking -> Listening -> Learning -> Forwarding (plus Disabled)."),
        ("PortFast & BPDU Guard", "PortFast skips initial delay on edge ports; BPDU Guard err-disables ports receiving BPDUs."),
        ("Root Guard & Loop Guard", "Root Guard blocks rogue root BPDUs (`root-inconsistent`); Loop Guard prevents loops on missing BPDUs."),
        ("TCN & Convergence", "TCNs notify upstream switches to shorten MAC aging timers after topology changes."),
    ]
    for i in range(1, 101):
        topic, ans = fc_topics[(i - 1) % len(fc_topics)]
        o_code = f"2.{((i - 1) % 5) + 9}"
        obj = obj_map.get(o_code, fallback_obj)
        db.add(AcademyFlashcard(
            domain_id=domain.id,
            lesson_id=first_lesson_id,
            objective_id=obj.id if obj else None,
            front_prompt=f"[D2-S7-FC{i:03d}] {topic}: Predict STP rule, state, or failure outcome (#{i:03d}).",
            back_answer=f"{ans} — Verify with `show spanning-tree` and `show spanning-tree root`.",
            cli_syntax_hint="show spanning-tree | spanning-tree portfast | spanning-tree bpduguard | spanning-tree guard root",
            tags_json=["D2-S7", "STP", "Root-Bridge", "Port-Roles", "Port-States"],
            display_order=600 + i,
        ))

    guided_labs = [
        "D2-S7-Lab-01: Observe Layer 2 Loops",
        "D2-S7-Lab-02: Perform Root Bridge Elections",
        "D2-S7-Lab-03: Manipulate Bridge Priority",
        "D2-S7-Lab-04: Calculate Path Costs",
        "D2-S7-Lab-05: Identify Root Ports",
        "D2-S7-Lab-06: Identify Designated Ports",
        "D2-S7-Lab-07: Observe BPDU Exchanges",
        "D2-S7-Lab-08: Implement PortFast",
        "D2-S7-Lab-09: Configure BPDU Guard",
        "D2-S7-Lab-10: Configure Root Guard",
        "D2-S7-Lab-11: Configure Loop Guard",
        "D2-S7-Lab-12: Design Enterprise STP Topology",
        "D2-S7-Capstone: Redundant Enterprise Campus Network (Core, Distribution, Access, Multi-VLAN, STP Protections & Fault Scenarios)",
    ]
    for idx, lt in enumerate(guided_labs, start=1):
        is_cap = "Capstone" in lt
        db.add(AcademyGuidedLab(
            domain_id=domain.id,
            lesson_id=first_lesson_id,
            objective_id=obj_map["2.12"].id if "2.12" in obj_map else None,
            boson_explanation_id=boson.id,
            title=lt,
            topology_template_json={
                "section_id": "D2-S7",
                "tiers": ["CORE", "DISTRIBUTION", "ACCESS"],
                "vlans": [10, 20, 30, 99],
                "redundant_links": True,
            },
            step_by_step_tasks_json=[
                {"step": 1, "instruction": "Inspect current STP root bridge, port roles, and port states.", "command": "show spanning-tree\nshow spanning-tree root"},
                {"step": 2, "instruction": "Configure root priority, PortFast, BPDU Guard, Root Guard, and Loop Guard.", "command": "spanning-tree vlan 10,20 root primary\nspanning-tree portfast bpduguard default\nspanning-tree guard root"},
                {"step": 3, "instruction": "Verify loop-free convergence and document port roles/states.", "command": "show spanning-tree vlan 10\nshow interfaces status err-disabled"},
            ],
            pfve_assertions_json=[
                {"check": "single_root_bridge_elected", "expected": True},
                {"check": "loop_free_topology", "expected": True},
                {"check": "stp_protections_verified", "expected": "PASS"},
            ],
            estimated_minutes=75 if is_cap else 35,
            xp_reward=120 if is_cap else 35,
            display_order=100 + idx,
        ))

    ts_labs = [
        "D2-S7-Lab-13 / TS-01: Unexpected Root Bridge",
        "D2-S7-Lab-14 / TS-02: Incorrect Root Port",
        "D2-S7-Lab-15 / TS-03: Broadcast Storm Investigation",
        "D2-S7-Lab-16 / TS-04: BPDU Guard Shutdown",
        "D2-S7-Lab-17 / TS-05: Convergence Failure",
        "D2-S7-Lab-18 / TS-06: Topology Change Incident",
        "D2-S7-Lab-19 / TS-07: Loop Detection Investigation",
        "D2-S7-Lab-20 / TS-08: Enterprise STP Outage",
    ]
    for idx, tt in enumerate(ts_labs, start=1):
        db.add(AcademyTroubleshootingLab(
            domain_id=domain.id,
            lesson_id=first_lesson_id,
            objective_id=obj_map["2.13"].id if "2.13" in obj_map else None,
            boson_explanation_id=boson.id,
            title=tt,
            ticket_description=f"NOC Incident ({tt}): Diagnose and remediate STP election, port role/state, storm, or guard outage across campus switches.",
            topology_template_json={"section_id": "D2-S7", "incident_code": f"STP-INC-{idx:02d}"},
            fault_codes_json=["UNEXPECTED_ROOT_BRIDGE", "SUBOPTIMAL_ROOT_PORT", "BROADCAST_STORM", "BPDUGUARD_ERRDISABLE", "LOOP_GUARD_INCONSISTENT"],
            difficulty="HARD",
            xp_reward=45,
            display_order=90 + idx,
        ))

    for i in range(1, 41):
        db.add(AcademyInterviewQuestion(
            domain_id=domain.id,
            objective_id=obj_map["2.9"].id if "2.9" in obj_map else None,
            question=f"[D2-S7-IQ{i:02d}] Explain STP root/role/state selection, path costs, TCNs, and PortFast/BPDU Guard/Root Guard/Loop Guard design vs troubleshooting (Scenario #{i}).",
            ideal_answer="STP prevents Layer 2 loops by electing the lowest-BID Root Bridge, selecting lowest-cost Root Ports on non-root switches, assigning Designated Ports per segment, and blocking alternate paths. Enterprise networks pair deterministic root placement with PortFast, BPDU Guard, Root Guard, and Loop Guard.",
            key_talking_points_json=["Bridge ID & Root Bridge election", "Root/Designated/Alternate roles & path cost", "PortFast, BPDU Guard, Root Guard & Loop Guard"],
            follow_up_probes_json=["How does BPDU Guard differ from Root Guard in operational behavior?", "How do you diagnose an unexpected Root Bridge in production?"],
            seniority_level="JUNIOR" if i <= 20 else "MID",
            display_order=200 + i,
        ))

    cheats = [
        ("D2-S7-CS-01: STP Quick Reference", "STP blocks redundant L2 paths to prevent loops while keeping failover capacity ready."),
        ("D2-S7-CS-02: Bridge Election Guide", "Lowest BID (Priority + Ext-Sys-ID + MAC) wins Root Bridge; configure `spanning-tree vlan <x> root primary`."),
        ("D2-S7-CS-03: Port Role Guide", "Root Port = lowest cost to Root; Designated Port = lowest cost on segment; Alternate = blocked backup."),
        ("D2-S7-CS-04: Port State Guide", "Blocking -> Listening -> Learning -> Forwarding (plus Disabled); verify with `show spanning-tree`."),
        ("D2-S7-CS-05: Path Cost Guide", "Sum link path costs along the path to the Root Bridge; lower cost wins."),
        ("D2-S7-CS-06: BPDU Guide", "BPDUs carry root BID, path cost, sender BID, and timers; superior BPDUs update topology state."),
        ("D2-S7-CS-07: Enterprise Design Guide", "Place Root Bridge at Core/Distribution, harden edge ports with PortFast + BPDU Guard, protect uplinks with Root/Loop Guard."),
        ("D2-S7-CS-08: STP Troubleshooting Guide", "Run `show spanning-tree root`, `show spanning-tree vlan <id>`, and `show interfaces status err-disabled`."),
    ]
    for idx, (ct, cc) in enumerate(cheats, start=1):
        db.add(AcademyCheatSheet(
            domain_id=domain.id,
            objective_id=obj_map["2.13"].id if "2.13" in obj_map else None,
            title=ct,
            category="D2-S7 STP Reference",
            content_markdown=cc,
            reference_tables_json=[],
            ios_commands_json=[{"command": "show spanning-tree"}, {"command": "show spanning-tree root"}],
            display_order=80 + idx,
        ))

    exam = AcademyDomainExam(
        domain_id=domain.id,
        title="D2-S7 Spanning Tree Protocol (STP) Master Studio Exam (CCNA 200-301)",
        time_limit_minutes=90,
        passing_score_pct=80.0,
        question_count=100,
        is_published=True,
    )
    db.add(exam)
    await db.flush()

    diffs = ["Easy", "Medium", "Hard", "Expert"]
    for i in range(1, 101):
        d = diffs[(i - 1) % 4]
        db.add(AcademyExamQuestion(
            exam_id=exam.id,
            objective_id=obj_map["2.10"].id if "2.10" in obj_map else None,
            boson_explanation_id=boson.id,
            question_type="SINGLE_CHOICE",
            prompt=f"[D2-S7-EXAM-{i:03d} · {d}] Which STP behavior or design practice prevents Layer 2 loops and protects campus topology convergence (Item #{i})?",
            exhibits_json=[],
            options_json=[
                {"key": "A", "text": "Electing the lowest-BID Root Bridge, selecting lowest-cost Root/Designated ports, blocking redundant paths, and pairing PortFast with BPDU/Root/Loop Guard"},
                {"key": "B", "text": "Forwarding broadcast frames indefinitely across all redundant switch links"},
                {"key": "C", "text": "Enabling PortFast on core-to-distribution trunk links while disabling BPDUs"},
                {"key": "D", "text": "Allowing any untrusted access port to advertise superior BPDUs and become Root Bridge"},
            ],
            correct_answers_json=["A"],
            points=1,
            display_order=i,
        ))

    await db.commit()
    return {
        "status": "seeded",
        "domain_code": "DOMAIN_2",
        "section_id": "D2-S7",
        "lessons": 24,
        "knowledge_checks": kc_count,
        "flashcards": 100,
        "guided_labs": 13,
        "troubleshooting_labs": 8,
        "interview_questions": 40,
        "cheat_sheets": 8,
        "exam_questions": 100,
    }


if __name__ == "__main__":
    async def _main():
        async with AsyncSessionLocal() as db:
            print(await seed_domain_2_section_7(db))

    asyncio.run(_main())
