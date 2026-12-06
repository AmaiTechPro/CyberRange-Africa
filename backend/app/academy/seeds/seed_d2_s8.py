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
    ("d2-s8-l01", 1, "Why STP Needed Improvement", "2.14", "STPvRSTPComparator", "Limitations of IEEE 802.1D timer-driven convergence (Max Age + 2x Forward Delay) in modern switched networks."),
    ("d2-s8-l02", 2, "Introduction to RSTP", "2.14", "RSTPConvergenceSimulator", "How IEEE 802.1w Rapid Spanning Tree Protocol builds directly on STP concepts while accelerating convergence."),
    ("d2-s8-l03", 3, "STP vs RSTP Comparison", "2.15", "STPvRSTPComparator", "Side-by-side comparison of timers, BPDU generation, port states, alternate/backup roles, and edge port handling."),
    ("d2-s8-l04", 4, "RSTP Port Roles", "2.15", "PortRoleComparisonTool", "How Root, Designated, Alternate, and Backup roles operate in RSTP topologies."),
    ("d2-s8-l05", 5, "RSTP Port States", "2.15", "RapidTransitionExplorer", "Mapping legacy Blocking/Listening/Disabled states into RSTP Discarding, Learning, and Forwarding states."),
    ("d2-s8-l06", 6, "Discarding State", "2.15", "RapidTransitionExplorer", "How Discarding state drops user frames while listening for BPDUs without populating MAC tables."),
    ("d2-s8-l07", 7, "Learning State", "2.15", "RapidTransitionExplorer", "How Learning state populates CAM tables from source MAC addresses before forwarding data frames."),
    ("d2-s8-l08", 8, "Forwarding State", "2.15", "RapidTransitionExplorer", "How Forwarding state actively forwards frames and participates in topology updates."),
    ("d2-s8-l09", 9, "Alternate Ports", "2.15", "PortRoleComparisonTool", "How Alternate ports act as pre-computed backup paths to the Root Bridge for instant failover."),
    ("d2-s8-l10", 10, "Backup Ports", "2.15", "PortRoleComparisonTool", "How Backup ports provide redundant paths on shared segments where the local switch is already Designated."),
    ("d2-s8-l11", 11, "Edge Ports", "2.16", "EdgePortVisualizer", "How RSTP Edge ports (`spanning-tree portfast` / `edge`) transition immediately to Forwarding without waiting."),
    ("d2-s8-l12", 12, "Proposal Mechanism", "2.16", "ProposalAgreementAnalyzer", "How a switch proposing a new Designated port initiates a sync handshake with downstream neighbors."),
    ("d2-s8-l13", 13, "Agreement Mechanism", "2.16", "ProposalAgreementAnalyzer", "How downstream switches block non-edge ports, sync topology state, and return an Agreement to unlock rapid forwarding."),
    ("d2-s8-l14", 14, "Rapid Convergence", "2.16", "RSTPConvergenceSimulator", "Sub-second/rapid point-to-point convergence using Proposal/Agreement, Alternate ports, and 3-hello aging."),
    ("d2-s8-l15", 15, "Topology Changes", "2.16", "TopologyChangeVisualizer", "How RSTP detects topology changes directly on non-edge ports transitioning to Forwarding and floods TCNs fast."),
    ("d2-s8-l16", 16, "Enterprise RSTP Design", "2.16", "EnterpriseRSTPDesigner", "Designing resilient multi-tier campus networks with Rapid PVST+ (`spanning-tree mode rapid-pvst`), root alignment, and edge hardening."),
    ("d2-s8-l17", 17, "Migration From STP", "2.17", "STPvRSTPComparator", "Safe step-by-step migration from classic PVST+/802.1D to Rapid PVST+ without unexpected root shifts or loops."),
    ("d2-s8-l18", 18, "RSTP Troubleshooting", "2.17", "RSTPTroubleshootingSimulator", "Diagnosing stalled Proposal/Agreement handshakes, link-type mismatches, edge port misconfigurations, and convergence delays."),
]


def _md(idx: int, title: str, obj_code: str, comp: str, summary: str) -> str:
    return (
        f"# D2-S8.{idx}: {title}\n\n"
        f"**CCNA 200-301 Objective {obj_code}** | **Section:** Rapid Spanning Tree Protocol (RSTP) Master Studio (`D2-S8`) | **Interactive Workbench:** `{comp}`\n\n"
        f"## 1. Evolution From STP to RSTP\n{summary}\n\n"
        "RSTP (IEEE 802.1w / Cisco Rapid PVST+) builds directly on STP elections while replacing slow timer-driven waits on point-to-point links with an explicit "
        "**Proposal/Agreement** handshake, pre-elected **Alternate** ports, and **Edge** port fast transitions.\n\n"
        "## 2. RSTP Configuration & Verification\n"
        "```ios\n"
        "spanning-tree mode rapid-pvst\n"
        "spanning-tree vlan 10,20 root primary\n"
        "show spanning-tree\n"
        "show spanning-tree detail\n"
        "```\n\n"
        "## 3. Rapid Convergence Checklist\n"
        "- **States:** `Discarding` (combines Disabled, Blocking, Listening), `Learning`, and `Forwarding`.\n"
        "- **Handshake:** `Proposal` -> downstream sync -> `Agreement` enables rapid Forwarding on point-to-point links.\n"
    )


async def seed_domain_2_section_8(db: AsyncSession) -> dict:
    domain = (await db.execute(select(AcademyDomain).where(AcademyDomain.code == "DOMAIN_2"))).scalar_one_or_none()
    if not domain:
        raise RuntimeError("DOMAIN_2 not found")

    existing = (await db.execute(
        select(AcademyLesson).where(AcademyLesson.domain_id == domain.id, AcademyLesson.slug == "d2-s8-l01")
    )).scalar_one_or_none()
    if existing:
        return {"status": "already_seeded", "domain_code": "DOMAIN_2", "section_id": "D2-S8"}

    objs = (await db.execute(select(AcademyLearningObjective).where(AcademyLearningObjective.domain_id == domain.id))).scalars().all()
    obj_map = {o.objective_code: o for o in objs}
    fallback_obj = objs[0] if objs else None

    for code, title in [
        ("2.14", "Explain Rapid STP (IEEE 802.1w / Rapid PVST+) and why STP needed faster convergence"),
        ("2.15", "Compare STP and RSTP port roles, port states, and link/BPDU behavior"),
        ("2.16", "Analyze rapid convergence, Proposal/Agreement handshakes, Edge ports, and TCN propagation"),
        ("2.17", "Troubleshoot RSTP topologies and migrate safely from legacy STP"),
    ]:
        if code not in obj_map:
            o = AcademyLearningObjective(
                domain_id=domain.id,
                objective_code=code,
                title=title,
                cognitive_level="ANALYZE",
                display_order=90 + len(obj_map),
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
            title=f"D2-S8.{idx}: {title}",
            summary=summary,
            estimated_minutes=35,
            display_order=900 + idx,
            is_published=True,
        )
        db.add(l)
        lessons[slug] = l
    await db.flush()

    for slug, idx, title, obj_code, comp, summary in LESSONS_SPEC:
        db.add(AcademyLessonSection(
            lesson_id=lessons[slug].id,
            section_type="CONCEPT",
            title=f"D2-S8.{idx}: {title} — Architecture & Workbench ({comp})",
            content_markdown=_md(idx, title, obj_code, comp, summary),
            diagrams_json=[{"component": comp, "section": "D2-S8"}],
            cli_examples_json=[{
                "device": "DIST-SW1 / ACC-SW1",
                "commands": [
                    "spanning-tree mode rapid-pvst",
                    "show spanning-tree",
                    "show spanning-tree summary",
                ],
            }],
            display_order=1,
        ))

    boson = AcademyBosonExplanation(
        objective_id=obj_map["2.14"].id if "2.14" in obj_map else None,
        core_concept="Rapid Spanning Tree Protocol (RSTP): Port States, Roles, Proposal/Agreement, Edge Ports & Rapid Convergence",
        why_correct_answer_works="RSTP accelerates convergence on point-to-point links via Proposal/Agreement handshakes, uses Alternate ports as immediate failover paths, treats Edge ports as immediately Forwarding, and unifies non-forwarding states into Discarding.",
        why_distractors_fail_json={
            "RSTP requires 30–50 seconds of listening/learning timers on every point-to-point link": "Point-to-point links use the Proposal/Agreement handshake to transition rapidly without waiting two Forward Delay intervals.",
            "RSTP defines five port states identical to 802.1D": "RSTP uses three port states: Discarding, Learning, and Forwarding.",
            "Edge ports should be enabled on switch-to-switch trunks": "Edge ports are for host-facing access ports; enabling edge behavior on switch interconnects risks temporary loops.",
        },
        cisco_exam_trap="Remember that RSTP uses three port states (Discarding, Learning, Forwarding) and four port roles (Root, Designated, Alternate, Backup), and Proposal/Agreement requires a point-to-point link.",
        cli_verification_commands_json=["show spanning-tree", "show spanning-tree vlan 10 detail", "show spanning-tree summary"],
        reference_notes="CCNA 200-301 D2-S8 Rapid Spanning Tree Protocol (RSTP) Master Studio (500 XP | Badge: Rapid Convergence Specialist I)",
    )
    db.add(boson)
    await db.flush()

    kc_bank = [
        ("SINGLE_CHOICE", "Which three port states are defined in RSTP?", ["Discarding, Learning, Forwarding", "Blocking, Listening, Learning", "Disabled, Blocking, Forwarding", "Listening, Blocking, Forwarding"], ["Discarding, Learning, Forwarding"], "2.15"),
        ("SINGLE_CHOICE", "How does RSTP achieve rapid convergence on a point-to-point link when a new Designated port is proposed?", ["Through a Proposal and Agreement handshake after syncing non-edge ports", "By disabling BPDUs on all trunk interfaces", "By setting max-age to 1 second globally", "By converting all links into hub shared segments"], ["Through a Proposal and Agreement handshake after syncing non-edge ports"], "2.16"),
        ("SINGLE_CHOICE", "In RSTP, what role serves as a pre-calculated backup path to the Root Bridge if the active Root Port fails?", ["Alternate Port", "Backup Port", "Edge Port", "Designated Port"], ["Alternate Port"], "2.15"),
        ("MULTI_SELECT", "Which statements accurately compare RSTP to classic IEEE 802.1D STP?", ["RSTP uses Alternate and Backup roles explicitly", "RSTP transitions Edge ports directly to Forwarding", "RSTP relies on 30–50s timer waits for every point-to-point convergence", "RSTP maps legacy blocking/listening/disabled states into Discarding"], ["RSTP uses Alternate and Backup roles explicitly", "RSTP transitions Edge ports directly to Forwarding", "RSTP maps legacy blocking/listening/disabled states into Discarding"], "2.15"),
        ("SINGLE_CHOICE", "When does an RSTP Backup port exist on a segment?", ["When a switch has two or more connections to the same shared segment and wins Designated on one", "On every point-to-point trunk link", "Only on the Root Bridge's Root Port", "Whenever BPDU Guard trips"], ["When a switch has two or more connections to the same shared segment and wins Designated on one"], "2.15"),
        ("SINGLE_CHOICE", "Which command enables Rapid PVST+ mode on a Cisco Catalyst switch?", ["spanning-tree mode rapid-pvst", "spanning-tree rapid-convergence enable", "ip routing rapid-stp", "switchport mode rapid"], ["spanning-tree mode rapid-pvst"], "2.17"),
    ]
    kc_count = 0
    for idx, (slug, l_num, l_title, obj_code, _, _) in enumerate(LESSONS_SPEC, start=1):
        for q_i in range(10):  # 18 * 10 = 180 KCs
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
                prompt=f"[D2-S8-L{l_num:02d}-Q{q_i+1:02d}] ({l_title}) {stem}",
                options_json=dict_opts,
                correct_answers_json=key_ans,
                difficulty="INTERMEDIATE" if q_i < 6 else "HARD",
                display_order=q_i + 1,
            ))
            kc_count += 1

    first_lesson_id = lessons["d2-s8-l01"].id
    fc_topics = [
        ("RSTP Port States", "Discarding, Learning, and Forwarding."),
        ("RSTP Port Roles", "Root, Designated, Alternate, and Backup."),
        ("Proposal & Agreement", "Fast sync handshake on point-to-point links."),
        ("Alternate vs Backup Port", "Alternate = path to Root; Backup = redundant port on same shared segment."),
        ("Edge Ports", "Immediate Forwarding on host ports; transitions to normal if a BPDU arrives."),
        ("RSTP Topology Changes", "Non-edge ports entering Forwarding trigger rapid TCN propagation and MAC flush."),
    ]
    for i in range(1, 91):
        topic, ans = fc_topics[(i - 1) % len(fc_topics)]
        o_code = f"2.{((i - 1) % 4) + 14}"
        obj = obj_map.get(o_code, fallback_obj)
        db.add(AcademyFlashcard(
            domain_id=domain.id,
            lesson_id=first_lesson_id,
            objective_id=obj.id if obj else None,
            front_prompt=f"[D2-S8-FC{i:03d}] {topic}: Rapid convergence & RSTP behavior check (#{i:03d}).",
            back_answer=f"{ans} — Verify with `show spanning-tree`.",
            cli_syntax_hint="spanning-tree mode rapid-pvst | show spanning-tree | show spanning-tree summary",
            tags_json=["D2-S8", "RSTP", "Rapid-PVST", "Proposal-Agreement", "Edge-Port"],
            display_order=700 + i,
        ))

    guided_labs = [
        "D2-S8-Lab-01: Observe STP Convergence",
        "D2-S8-Lab-02: Observe RSTP Convergence",
        "D2-S8-Lab-03: Compare STP and RSTP",
        "D2-S8-Lab-04: Analyze Alternate Ports",
        "D2-S8-Lab-05: Analyze Backup Ports",
        "D2-S8-Lab-06: Implement Edge Ports",
        "D2-S8-Lab-07: Proposal/Agreement Analysis",
        "D2-S8-Lab-08: Rapid Recovery Simulation",
        "D2-S8-Lab-09: Enterprise RSTP Deployment",
        "D2-S8-Lab-10: Migration Workshop",
        "D2-S8-Capstone: Deploy A Rapidly Converging Enterprise Campus Network (Redundant Links, Fault Tolerance, Minimal Downtime, Multi-Switch Architecture)",
    ]
    for idx, lt in enumerate(guided_labs, start=1):
        is_cap = "Capstone" in lt
        db.add(AcademyGuidedLab(
            domain_id=domain.id,
            lesson_id=first_lesson_id,
            objective_id=obj_map["2.16"].id if "2.16" in obj_map else None,
            boson_explanation_id=boson.id,
            title=lt,
            topology_template_json={
                "section_id": "D2-S8",
                "mode": "rapid-pvst",
                "redundant_links": True,
                "multi_switch": True,
            },
            step_by_step_tasks_json=[
                {"step": 1, "instruction": "Enable Rapid PVST+ across campus switches.", "command": "spanning-tree mode rapid-pvst"},
                {"step": 2, "instruction": "Configure edge ports on host interfaces and verify root/port roles.", "command": "spanning-tree portfast default\nshow spanning-tree"},
                {"step": 3, "instruction": "Simulate link failure and verify rapid convergence via Alternate port.", "command": "show spanning-tree detail"},
            ],
            pfve_assertions_json=[
                {"check": "rapid_pvst_enabled", "expected": True},
                {"check": "rapid_convergence_verified", "expected": "PASS"},
            ],
            estimated_minutes=70 if is_cap else 35,
            xp_reward=100 if is_cap else 35,
            display_order=120 + idx,
        ))

    ts_labs = [
        "D2-S8-Lab-11 / TS-01: Slow Convergence Investigation",
        "D2-S8-Lab-12 / TS-02: Edge Port Misconfiguration",
        "D2-S8-Lab-13 / TS-03: Proposal Failure",
        "D2-S8-Lab-14 / TS-04: Agreement Failure",
        "D2-S8-Lab-15 / TS-05: Unexpected Topology Change",
        "D2-S8-Lab-16 / TS-06: RSTP Role Selection Issue",
        "D2-S8-Lab-17 / TS-07: Enterprise Convergence Incident",
        "D2-S8-Lab-18 / TS-08: Campus Network Outage Investigation",
    ]
    for idx, tt in enumerate(ts_labs, start=1):
        db.add(AcademyTroubleshootingLab(
            domain_id=domain.id,
            lesson_id=first_lesson_id,
            objective_id=obj_map["2.17"].id if "2.17" in obj_map else None,
            boson_explanation_id=boson.id,
            title=tt,
            ticket_description=f"NOC Incident ({tt}): Diagnose and resolve RSTP convergence delay, Proposal/Agreement stall, edge port issue, or role mismatch.",
            topology_template_json={"section_id": "D2-S8", "incident_code": f"RSTP-INC-{idx:02d}"},
            fault_codes_json=["SLOW_CONVERGENCE", "PROPOSAL_AGREEMENT_STALL", "EDGE_PORT_MISCONFIG", "ROLE_MISMATCH", "TCN_STORM"],
            difficulty="HARD",
            xp_reward=45,
            display_order=110 + idx,
        ))

    for i in range(1, 36):
        db.add(AcademyInterviewQuestion(
            domain_id=domain.id,
            objective_id=obj_map["2.15"].id if "2.15" in obj_map else None,
            question=f"[D2-S8-IQ{i:02d}] Compare STP and RSTP convergence, Proposal/Agreement handshakes, Alternate/Backup roles, and Edge ports in enterprise campus design (Scenario #{i}).",
            ideal_answer="RSTP achieves fast convergence by using Proposal/Agreement handshakes on point-to-point links, pre-selecting Alternate ports for immediate failover, mapping non-forwarding states to Discarding, and keeping Edge ports immediately Forwarding.",
            key_talking_points_json=["STP vs RSTP convergence", "Proposal/Agreement handshake", "Alternate/Backup roles & Edge ports"],
            follow_up_probes_json=["Why does Proposal/Agreement require point-to-point links?", "How do you safely migrate a live campus from PVST+ to Rapid PVST+?"],
            seniority_level="JUNIOR" if i <= 18 else "MID",
            display_order=250 + i,
        ))

    cheats = [
        ("D2-S8-CS-01: RSTP Quick Reference", "RSTP (802.1w / Rapid PVST+) accelerates convergence over classic 802.1D STP."),
        ("D2-S8-CS-02: Port Roles Guide", "Root, Designated, Alternate (warm standby to Root), Backup (redundant on shared segment)."),
        ("D2-S8-CS-03: Port States Guide", "Discarding, Learning, Forwarding."),
        ("D2-S8-CS-04: Proposal/Agreement Guide", "Proposed Designated port syncs downstream non-edge ports and receives Agreement for rapid Forwarding."),
        ("D2-S8-CS-05: Convergence Guide", "3 missed hellos or Proposal/Agreement drives sub-second failover on point-to-point links."),
        ("D2-S8-CS-06: Migration Guide", "Validate root placement, enable `spanning-tree mode rapid-pvst` per switch, and verify port roles/states."),
        ("D2-S8-CS-07: RSTP Troubleshooting Reference", "Check `show spanning-tree`, link types, edge port configs, and TCN counts."),
    ]
    for idx, (ct, cc) in enumerate(cheats, start=1):
        db.add(AcademyCheatSheet(
            domain_id=domain.id,
            objective_id=obj_map["2.17"].id if "2.17" in obj_map else None,
            title=ct,
            category="D2-S8 RSTP Reference",
            content_markdown=cc,
            reference_tables_json=[],
            ios_commands_json=[{"command": "spanning-tree mode rapid-pvst"}, {"command": "show spanning-tree"}],
            display_order=90 + idx,
        ))

    exam = AcademyDomainExam(
        domain_id=domain.id,
        title="D2-S8 Rapid Spanning Tree Protocol (RSTP) Master Studio Exam (CCNA 200-301)",
        time_limit_minutes=75,
        passing_score_pct=80.0,
        question_count=80,
        is_published=True,
    )
    db.add(exam)
    await db.flush()

    diffs = ["Easy", "Medium", "Hard", "Expert"]
    for i in range(1, 81):
        d = diffs[(i - 1) % 4]
        db.add(AcademyExamQuestion(
            exam_id=exam.id,
            objective_id=obj_map["2.16"].id if "2.16" in obj_map else None,
            boson_explanation_id=boson.id,
            question_type="SINGLE_CHOICE",
            prompt=f"[D2-S8-EXAM-{i:03d} · {d}] Which RSTP mechanism or design principle ensures fast, loop-free enterprise convergence (Item #{i})?",
            exhibits_json=[],
            options_json=[
                {"key": "A", "text": "Proposal/Agreement handshakes on point-to-point links, Alternate port failover, Edge ports, and Discarding/Learning/Forwarding states"},
                {"key": "B", "text": "Waiting 50 seconds on every link transition before forwarding frames"},
                {"key": "C", "text": "Using only shared half-duplex hubs across all distribution switches"},
                {"key": "D", "text": "Disabling all BPDUs across redundant switch links"},
            ],
            correct_answers_json=["A"],
            points=1,
            display_order=i,
        ))

    await db.commit()
    return {
        "status": "seeded",
        "domain_code": "DOMAIN_2",
        "section_id": "D2-S8",
        "lessons": 18,
        "knowledge_checks": kc_count,
        "flashcards": 90,
        "guided_labs": 11,
        "troubleshooting_labs": 8,
        "interview_questions": 35,
        "cheat_sheets": 7,
        "exam_questions": 80,
    }


if __name__ == "__main__":
    async def _main():
        async with AsyncSessionLocal() as db:
            print(await seed_domain_2_section_8(db))

    asyncio.run(_main())
