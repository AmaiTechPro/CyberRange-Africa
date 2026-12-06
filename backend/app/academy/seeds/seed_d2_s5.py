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
    ("d2-s5-l01", 1, "Introduction to DTP", "2.5", "DTPNegotiationSimulator", "Cisco proprietary Layer 2 point-to-point protocol automating trunk negotiation and encapsulation agreement between Catalyst switches."),
    ("d2-s5-l02", 2, "Why DTP Exists", "2.5", "TrunkFormationSimulator", "Historical plug-and-play campus provisioning rationale before automated configuration management and strict security hardening."),
    ("d2-s5-l03", 3, "DTP Fundamentals", "2.5", "DTPPacketAnalyzer", "Wire-level DTP mechanics: multicast destination MAC 01-00-0C-CC-CC-CC, 30-second periodic advertisement interval, and 300-second hold timer."),
    ("d2-s5-l04", 4, "Access Mode", "2.6", "SwitchPortStateExplorer", "Unconditional static access behavior (switchport mode access): forces non-trunking state and ignores remote DTP trunk requests."),
    ("d2-s5-l05", 5, "Trunk Mode", "2.6", "SwitchPortStateExplorer", "Unconditional static trunking (switchport mode trunk): forces permanent trunk state while continuing to transmit DTP frames unless nonegotiate is configured."),
    ("d2-s5-l06", 6, "Dynamic Auto", "2.6", "DTPNegotiationSimulator", "Passive DTP listening mode: becomes a trunk only if the remote neighbor actively initiates negotiation via trunk or dynamic desirable."),
    ("d2-s5-l07", 7, "Dynamic Desirable", "2.6", "DTPNegotiationSimulator", "Active DTP initiation mode: transmits periodic DTP advertisements to convert compatible neighbors into trunks."),
    ("d2-s5-l08", 8, "Nonegotiate", "2.7", "EnterpriseDTPPlanner", "Silencing DTP frame generation on static trunk or access interfaces via switchport nonegotiate to eliminate switch-spoofing attack surfaces."),
    ("d2-s5-l09", 9, "Trunk Negotiation Process", "2.7", "TrunkNegotiationVisualizer", "Step-by-step finite state machine transition from Administrative Mode to Operational Mode upon DTP TLV exchange."),
    ("d2-s5-l10", 10, "DTP Packet Exchange", "2.7", "DTPPacketAnalyzer", "Dissecting DTP Domain, Status, Type (802.1Q vs ISL), and Neighbor TLVs across point-to-point switch links."),
    ("d2-s5-l11", 11, "Mode Compatibility Matrix", "2.6", "ModeCompatibilityMatrixExplorer", "Complete 5x5 administrative mode matrix predicting trunk formation, access fallback, and administrative mismatch states."),
    ("d2-s5-l12", 12, "Successful Negotiation Scenarios", "2.7", "TrunkFormationSimulator", "Analyzing Trunk/Trunk, Trunk/Desirable, Trunk/Auto, Desirable/Desirable, and Desirable/Auto convergence paths."),
    ("d2-s5-l13", 13, "Failed Negotiation Scenarios", "2.8", "DTPTroubleshootingSimulator", "Root-cause analysis of Auto/Auto access fallback, Trunk/Access blackholes, and nonegotiate + dynamic auto deadlocks."),
    ("d2-s5-l14", 14, "Enterprise Trunk Deployment", "2.7", "EnterpriseDTPPlanner", "Production campus standard: static 802.1Q trunking, switchport nonegotiate, unused Native VLAN 998, and explicit allowed VLAN lists."),
    ("d2-s5-l15", 15, "DTP Security Considerations", "2.8", "EnterpriseDTPPlanner", "Preventing rogue switch spoofing and double-tagging VLAN hopping attacks by hardening all edge and uplink ports."),
    ("d2-s5-l16", 16, "DTP Troubleshooting", "2.8", "DTPTroubleshootingSimulator", "NOC diagnostic workflow using show interfaces switchport, show dtp interface, and show interfaces trunk."),
]


def _md(idx: int, title: str, obj_code: str, comp: str, summary: str) -> str:
    return (
        f"# D2-S5.{idx}: {title}\n\n"
        f"**CCNA 200-301 Objective {obj_code}** | **Section:** Dynamic Trunking Protocol (DTP) Master Studio (`D2-S5`) | **Interactive Workbench:** `{comp}`\n\n"
        f"## 1. Architectural Purpose\n{summary}\n\n"
        "Dynamic Trunking Protocol (**DTP**) operates over point-to-point links using destination multicast MAC **`01-00-0C-CC-CC-CC`** "
        "with a **30-second** advertisement timer and **300-second** hold timer. DTP negotiates both operational trunk state and "
        "encapsulation type (`IEEE 802.1Q` vs legacy `ISL`).\n\n"
        "## 2. DTP Mode Compatibility & Hardening Rules\n"
        "- **Dynamic Auto + Dynamic Auto** -> Both remain **Static Access** (neither initiates negotiation).\n"
        "- **Dynamic Desirable + Dynamic Auto / Desirable / Trunk** -> Forms an **802.1Q Trunk**.\n"
        "- **Trunk + Dynamic Auto (with `switchport nonegotiate` on Trunk)** -> **Fails to form trunk** because DTP advertisements are suppressed.\n"
        "- **Trunk + Access** -> **Mismatched / Broken Link** (one side tags frames, the other expects untagged access frames).\n\n"
        "## 3. Enterprise Cisco IOS Standard\n"
        "```ios\ninterface GigabitEthernet0/1\n switchport trunk encapsulation dot1q\n switchport mode trunk\n"
        " switchport trunk native vlan 998\n switchport trunk allowed vlan 10,20,30,998\n switchport nonegotiate\n```\n"
    )


async def seed_domain_2_section_5(db: AsyncSession) -> dict:
    domain = (await db.execute(select(AcademyDomain).where(AcademyDomain.code == "DOMAIN_2"))).scalar_one_or_none()
    if not domain:
        raise RuntimeError("DOMAIN_2 not found")

    existing = (await db.execute(
        select(AcademyLesson).where(AcademyLesson.domain_id == domain.id, AcademyLesson.slug == "d2-s5-l01")
    )).scalar_one_or_none()
    if existing:
        return {"status": "already_seeded", "domain_code": "DOMAIN_2", "section_id": "D2-S5"}

    objs = (await db.execute(select(AcademyLearningObjective).where(AcademyLearningObjective.domain_id == domain.id))).scalars().all()
    obj_map = {o.objective_code: o for o in objs}
    fallback_obj = objs[0] if objs else None

    for code, title in [
        ("2.5", "Explain DTP operation, multicast addressing, timers, and encapsulation negotiation"),
        ("2.6", "Compare DTP trunk negotiation modes and predict 5x5 compatibility matrix outcomes"),
        ("2.7", "Analyze trunk establishment, DTP TLV packet exchange, and enterprise nonegotiate hardening"),
        ("2.8", "Troubleshoot DTP mode mismatches, Auto/Auto failures, and switch-spoofing VLAN hopping"),
    ]:
        if code not in obj_map:
            o = AcademyLearningObjective(
                domain_id=domain.id,
                objective_code=code,
                title=title,
                cognitive_level="APPLY",
                display_order=60 + len(obj_map),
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
            title=f"D2-S5.{idx}: {title}",
            summary=summary,
            estimated_minutes=25,
            display_order=600 + idx,
            is_published=True,
        )
        db.add(l)
        lessons[slug] = l
    await db.flush()

    for slug, idx, title, obj_code, comp, summary in LESSONS_SPEC:
        db.add(AcademyLessonSection(
            lesson_id=lessons[slug].id,
            section_type="CONCEPT",
            title=f"D2-S5.{idx}: {title} — Architecture & Workbench ({comp})",
            content_markdown=_md(idx, title, obj_code, comp, summary),
            diagrams_json=[{"component": comp, "section": "D2-S5"}],
            cli_examples_json=[{
                "device": "SW1",
                "commands": [
                    "show interfaces gigabitEthernet 0/1 switchport",
                    "show dtp interface gigabitEthernet 0/1",
                    "show interfaces trunk",
                ],
            }],
            display_order=1,
        ))

    boson = AcademyBosonExplanation(
        objective_id=obj_map["2.5"].id if "2.5" in obj_map else None,
        core_concept="Dynamic Trunking Protocol (DTP) Mode Negotiation, Compatibility Matrix, and Enterprise Hardening",
        why_correct_answer_works="DTP negotiates trunk links only when at least one side actively initiates negotiation (dynamic desirable or trunk without nonegotiate) and neither side is locked to static access.",
        why_distractors_fail_json={
            "Dynamic Auto + Dynamic Auto": "Both ports remain passive listeners; neither sends initiating DTP advertisements, so both settle into static access.",
            "Trunk + nonegotiate paired with Dynamic Auto": "switchport nonegotiate stops DTP transmission, leaving the Dynamic Auto neighbor in access mode.",
            "Leaving DTP active on edge ports": "Allows an attacker running Yersinia/Scapy to spoof a switch and negotiate an unauthorized trunk (VLAN hopping).",
        },
        cisco_exam_trap="Modern Catalyst switches (e.g., 2960-X/9200) default to `dynamic auto`, whereas older switches (e.g., 2950/3550) defaulted to `dynamic desirable`. Two modern switches connected out-of-the-box with Auto/Auto will NOT form a trunk.",
        cli_verification_commands_json=["show dtp interface gi0/1", "show interfaces gi0/1 switchport", "show interfaces trunk"],
        reference_notes="CCNA 200-301 D2-S5 Dynamic Trunking Protocol (DTP) Master Studio (300 XP | Badge: Trunk Negotiation Specialist I)",
    )
    db.add(boson)
    await db.flush()

    kc_bank = [
        ("SINGLE_CHOICE", "Two Cisco Catalyst switches are connected via Gi0/1 with both ports set to `switchport mode dynamic auto`. What is the operational state of the link?", ["Static access on both switches", "802.1Q trunk on both switches", "Err-disabled due to DTP mismatch", "One side trunk, one side access"], ["Static access on both switches"], "2.6"),
        ("SINGLE_CHOICE", "Which destination multicast MAC address is used by Cisco DTP frames?", ["01-00-0C-CC-CC-CC", "01-80-C2-00-00-00", "01-00-5E-00-00-05", "FF-FF-FF-FF-FF-FF"], ["01-00-0C-CC-CC-CC"], "2.5"),
        ("SINGLE_CHOICE", "SW1 is configured with `switchport mode trunk` and `switchport nonegotiate`. SW2 is configured with `switchport mode dynamic auto`. What happens?", ["Trunk fails to form; SW2 remains access while SW1 operates as trunk", "802.1Q trunk forms within 30 seconds", "Both switches fall back to static access", "SW1 enters err-disabled state"], ["Trunk fails to form; SW2 remains access while SW1 operates as trunk"], "2.7"),
        ("MULTI_SELECT", "Which two interface configurations on SW2 will successfully form a trunk with SW1 when SW1 is set to `switchport mode dynamic auto`?", ["switchport mode trunk (without nonegotiate)", "switchport mode dynamic desirable", "switchport mode dynamic auto", "switchport mode access"], ["switchport mode trunk (without nonegotiate)", "switchport mode dynamic desirable"], "2.6"),
        ("SINGLE_CHOICE", "What is the primary security risk of leaving DTP enabled (`dynamic auto` or `dynamic desirable`) on user-facing access ports?", ["Switch-spoofing VLAN hopping attack", "OSPF route poisoning", "ARP cache exhaustion only", "BGP session hijacking"], ["Switch-spoofing VLAN hopping attack"], "2.8"),
        ("SINGLE_CHOICE", "Which command disables DTP frame generation on a statically configured trunk port?", ["switchport nonegotiate", "no cdp enable", "spanning-tree bpduguard enable", "switchport mode dynamic auto"], ["switchport nonegotiate"], "2.7"),
        ("SINGLE_CHOICE", "What is the default DTP advertisement timer and hold timer on a Cisco Catalyst switch?", ["30 seconds advertisement / 300 seconds hold", "10 seconds advertisement / 30 seconds hold", "60 seconds advertisement / 180 seconds hold", "2 seconds advertisement / 20 seconds hold"], ["30 seconds advertisement / 300 seconds hold"], "2.5"),
        ("SINGLE_CHOICE", "In `show interfaces gi0/1 switchport`, you see `Administrative Mode: trunk` and `Negotiation of Trunking: Off`. Which configuration is applied?", ["switchport mode trunk and switchport nonegotiate", "switchport mode dynamic desirable", "switchport mode dynamic auto", "switchport mode access"], ["switchport mode trunk and switchport nonegotiate"], "2.8"),
    ]
    kc_count = 0
    for idx, (slug, l_num, l_title, obj_code, _, _) in enumerate(LESSONS_SPEC, start=1):
        for q_i in range(8):
            qt, stem, opts, ans, b_obj = kc_bank[(q_i + idx) % len(kc_bank)]
            keys = ["A", "B", "C", "D", "E", "F"]
            dict_opts = [{"key": keys[i], "text": txt} for i, txt in enumerate(opts)]
            key_ans = [keys[opts.index(a)] for a in ans if a in opts]
            obj = obj_map.get(b_obj, fallback_obj)
            db.add(AcademyKnowledgeCheck(
                lesson_id=lessons[slug].id,
                objective_id=obj.id if obj else None,
                boson_explanation_id=boson.id,
                question_type=qt,
                prompt=f"[D2-S5-L{l_num:02d}-Q{q_i+1}] ({l_title}) {stem}",
                options_json=dict_opts,
                correct_answers_json=key_ans,
                difficulty="INTERMEDIATE" if q_i < 5 else "HARD",
                display_order=q_i + 1,
            ))
            kc_count += 1

    first_lesson_id = lessons["d2-s5-l01"].id
    fc_topics = [
        ("DTP Multicast MAC & Timers", "01-00-0C-CC-CC-CC | Hello/Advertisement: 30s | Hold/Timeout: 300s"),
        ("Dynamic Auto + Dynamic Auto", "Result: Static Access on both ends (passive + passive = no trunk)"),
        ("Dynamic Desirable + Dynamic Auto", "Result: 802.1Q Trunk (active initiator converts passive listener)"),
        ("Trunk + Nonegotiate + Dynamic Auto", "Result: Trunk FAILS (nonegotiate suppresses DTP frames)"),
        ("Trunk + Access Mismatch", "Result: Broken connectivity (tagged frames dropped on access port)"),
        ("Enterprise Trunk Hardening Standard", "switchport trunk encapsulation dot1q + switchport mode trunk + switchport nonegotiate"),
    ]
    for i in range(1, 61):
        topic, ans = fc_topics[(i - 1) % len(fc_topics)]
        o_code = f"2.{((i - 1) % 4) + 5}"
        obj = obj_map.get(o_code, fallback_obj)
        db.add(AcademyFlashcard(
            domain_id=domain.id,
            lesson_id=first_lesson_id,
            objective_id=obj.id if obj else None,
            front_prompt=f"[D2-S5-FC{i:02d}] {topic}: Predict DTP state transition and verification output (#{i:02d}).",
            back_answer=f"{ans} — Verify via `show interfaces switchport` and `show dtp interface`.",
            cli_syntax_hint="switchport mode trunk | switchport nonegotiate | show dtp interface",
            tags_json=["D2-S5", "DTP", "Trunk-Negotiation"],
            display_order=400 + i,
        ))

    lab_titles = [
        "D2-S5-Lab-01: Explore DTP Modes",
        "D2-S5-Lab-02: Configure Dynamic Auto",
        "D2-S5-Lab-03: Configure Dynamic Desirable",
        "D2-S5-Lab-04: Observe Trunk Negotiation",
        "D2-S5-Lab-05: Build DTP Compatibility Matrix",
        "D2-S5-Lab-06: Establish Trunks Automatically",
        "D2-S5-Lab-07: Disable DTP with Nonegotiate",
        "D2-S5-Lab-08: Enterprise Trunk Deployment",
        "D2-S5-Capstone: Campus Multi-Switch DTP Deployment & Hardening",
    ]
    for idx, lt in enumerate(lab_titles, start=1):
        is_cap = "Capstone" in lt
        db.add(AcademyGuidedLab(
            domain_id=domain.id,
            lesson_id=first_lesson_id,
            objective_id=obj_map["2.6"].id if "2.6" in obj_map else None,
            boson_explanation_id=boson.id,
            title=lt,
            topology_template_json={
                "section_id": "D2-S5",
                "switches": ["CORE-SW1", "DIST-SW1", "DIST-SW2", "ACC-SW1"],
                "native_vlan": 998,
                "dtp_policy": "nonegotiate_on_trunks",
            },
            step_by_step_tasks_json=[
                {"step": 1, "instruction": "Inspect administrative and operational trunk negotiation state.", "command": "show interfaces gi0/1 switchport\nshow dtp interface gi0/1"},
                {"step": 2, "instruction": "Harden uplink trunks with static 802.1Q, Native VLAN 998, and switchport nonegotiate.", "command": "switchport trunk encapsulation dot1q\nswitchport mode trunk\nswitchport trunk native vlan 998\nswitchport nonegotiate"},
                {"step": 3, "instruction": "Verify operational trunking and confirm Negotiation of Trunking is Off.", "command": "show interfaces trunk\nshow interfaces gi0/1 switchport"},
            ],
            pfve_assertions_json=[
                {"check": "operational_mode", "expected": "trunk"},
                {"check": "negotiation_of_trunking", "expected": "Off"},
                {"check": "native_vlan", "expected": 998},
            ],
            estimated_minutes=50 if is_cap else 25,
            xp_reward=75 if is_cap else 25,
            display_order=60 + idx,
        ))

    ts_titles = [
        "D2-S5-TS-01: Trunk Not Forming",
        "D2-S5-TS-02: Auto/Auto Failure",
        "D2-S5-TS-03: Mode Mismatch Investigation",
        "D2-S5-TS-04: Unexpected Trunk Formation",
        "D2-S5-TS-05: DTP Security Incident",
        "D2-S5-TS-06: Enterprise Trunk Troubleshooting",
    ]
    for idx, tt in enumerate(ts_titles, start=1):
        db.add(AcademyTroubleshootingLab(
            domain_id=domain.id,
            lesson_id=first_lesson_id,
            objective_id=obj_map["2.8"].id if "2.8" in obj_map else None,
            boson_explanation_id=boson.id,
            title=tt,
            ticket_description=f"NOC Incident for {tt}: Resolve DTP negotiation failure, unexpected trunking, or nonegotiate mismatch across campus uplinks.",
            topology_template_json={"section_id": "D2-S5", "fault_domain": "DTP Negotiation"},
            fault_codes_json=["DTP_AUTO_AUTO_FALLBACK", "DTP_NONEGOTIATE_MISMATCH", "DTP_SWITCH_SPOOFING_EXPOSURE"],
            difficulty="HARD",
            xp_reward=35,
            display_order=50 + idx,
        ))

    for i in range(1, 26):
        db.add(AcademyInterviewQuestion(
            domain_id=domain.id,
            objective_id=obj_map["2.5"].id if "2.5" in obj_map else None,
            question=f"[D2-S5-IQ{i:02d}] Explain DTP mode negotiation logic, Auto/Auto behavior, nonegotiate traps, and switch-spoofing mitigation (Scenario #{i}).",
            ideal_answer="DTP negotiates trunks using 01-00-0C-CC-CC-CC every 30s when at least one port actively initiates (dynamic desirable or trunk without nonegotiate). Enterprises configure `switchport mode trunk` + `switchport nonegotiate` on uplinks and `switchport mode access` on edge ports to block VLAN hopping.",
            key_talking_points_json=["01-00-0C-CC-CC-CC multicast & 30s/300s timers", "Auto+Auto=Access & Desirable+Auto=Trunk", "switchport nonegotiate & VLAN hopping mitigation"],
            follow_up_probes_json=["What happens when Trunk + nonegotiate connects to Dynamic Auto?", "Why do modern Catalyst switches default to dynamic auto?"],
            seniority_level="JUNIOR" if i <= 13 else "MID",
            display_order=120 + i,
        ))

    sheets = [
        ("D2-S5-CS-01: DTP Quick Reference", "Multicast MAC `01-00-0C-CC-CC-CC` | Hello `30s` | Hold `300s` | Negotiates trunk state + 802.1Q/ISL encapsulation."),
        ("D2-S5-CS-02: Mode Compatibility Guide", "`Auto + Auto = Access` | `Desirable + Auto/Desirable/Trunk = Trunk` | `Trunk + Access = Broken Mismatch`."),
        ("D2-S5-CS-03: Negotiation Matrix", "5x5 matrix covering `trunk`, `dynamic desirable`, `dynamic auto`, `access`, and `nonegotiate` interactions."),
        ("D2-S5-CS-04: Trunk Formation Guide", "Never pair `switchport mode trunk` + `switchport nonegotiate` with `dynamic auto` on the peer switch."),
        ("D2-S5-CS-05: Enterprise Best Practices", "Uplinks: `mode trunk` + `nonegotiate` + `native vlan 998`. Edge ports: `mode access` + `portfast` + `bpduguard`."),
        ("D2-S5-CS-06: DTP Troubleshooting Guide", "Run `show interfaces <int> switchport` and `show dtp interface <int>` to compare Administrative vs Operational mode."),
    ]
    for idx, (st, sc) in enumerate(sheets, start=1):
        db.add(AcademyCheatSheet(
            domain_id=domain.id,
            objective_id=obj_map["2.5"].id if "2.5" in obj_map else None,
            title=st,
            category="D2-S5 DTP Reference",
            content_markdown=sc,
            reference_tables_json=[],
            ios_commands_json=[{"command": "show dtp interface gi0/1"}, {"command": "show interfaces gi0/1 switchport"}],
            display_order=50 + idx,
        ))

    exam = AcademyDomainExam(
        domain_id=domain.id,
        title="D2-S5 Dynamic Trunking Protocol (DTP) Master Studio Exam (CCNA 200-301)",
        time_limit_minutes=60,
        passing_score_pct=80.0,
        question_count=50,
        is_published=True,
    )
    db.add(exam)
    await db.flush()

    diffs = ["Easy", "Medium", "Hard", "Expert"]
    for i in range(1, 51):
        d = diffs[(i - 1) % 4]
        db.add(AcademyExamQuestion(
            exam_id=exam.id,
            objective_id=obj_map["2.6"].id if "2.6" in obj_map else None,
            boson_explanation_id=boson.id,
            question_type="SINGLE_CHOICE",
            prompt=f"[D2-S5-EXAM-{i:02d} · {d}] Which DTP configuration guarantees deterministic 802.1Q trunking while preventing rogue switch-spoofing negotiation (Item #{i})?",
            exhibits_json=[],
            options_json=[
                {"key": "A", "text": "switchport trunk encapsulation dot1q + switchport mode trunk + switchport nonegotiate on both ends"},
                {"key": "B", "text": "switchport mode dynamic auto on both ends"},
                {"key": "C", "text": "switchport mode trunk + switchport nonegotiate on SW1 and dynamic auto on SW2"},
                {"key": "D", "text": "switchport mode access on SW1 and switchport mode dynamic desirable on SW2"},
            ],
            correct_answers_json=["A"],
            points=1,
            display_order=i,
        ))

    await db.commit()
    return {
        "status": "seeded",
        "domain_code": "DOMAIN_2",
        "section_id": "D2-S5",
        "lessons": 16,
        "knowledge_checks": kc_count,
        "flashcards": 60,
        "guided_labs": 9,
        "troubleshooting_labs": 6,
        "interview_questions": 25,
        "cheat_sheets": 6,
        "exam_questions": 50,
    }


if __name__ == "__main__":
    async def _main():
        async with AsyncSessionLocal() as db:
            print(await seed_domain_2_section_5(db))

    asyncio.run(_main())
