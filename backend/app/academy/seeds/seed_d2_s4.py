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

LESSONS_SPEC = [
    ("d2-s4-l01", 1, "Introduction to Trunking", "2.5", "Frame8021QVisualizer", "Point-to-point Layer 2 links carrying multiple VLANs simultaneously between switches, routers, and hypervisors."),
    ("d2-s4-l02", 2, "Why Trunks Exist", "2.6", "TrunkLinkSimulator", "Eliminating per-VLAN physical uplink exhaustion by multiplexing broadcast domains over single high-speed links."),
    ("d2-s4-l03", 3, "Access vs Trunk Ports", "2.5", "TrunkLinkSimulator", "Comparing single-VLAN untagged edge access ports against multi-VLAN tagged infrastructure trunk ports."),
    ("d2-s4-l04", 4, "802.1Q Fundamentals", "2.7", "Frame8021QVisualizer", "IEEE 802.1Q standard anatomy: 4-byte tag insertion, TPID 0x8100, PCP, DEI, 12-bit VID, and FCS recalculation."),
    ("d2-s4-l05", 5, "Frame Tagging Process", "2.7", "TaggedFrameExplorer", "Ingress untagged classification, egress trunk tag insertion, and egress access port tag stripping."),
    ("d2-s4-l06", 6, "Tagged Frames", "2.7", "TaggedFrameExplorer", "Wire-level inspection of 1522-byte 802.1Q frames, EtherType shift, and baby-giant MTU behavior."),
    ("d2-s4-l07", 7, "Untagged Frames", "2.7", "NativeVlanAnalyzer", "How trunks handle untagged Ethernet II frames, control-plane BPDUs/CDP/LLDP, and native VLAN mapping."),
    ("d2-s4-l08", 8, "Native VLAN Concepts", "2.5", "NativeVlanAnalyzer", "IEEE 802.1Q native VLAN mechanics, default VLAN 1 risks, and enterprise native VLAN relocation best practices."),
    ("d2-s4-l09", 9, "VLAN Transport Across Switches", "2.6", "VlanTransportVisualizer", "End-to-end Layer 2 frame traversal across Access-to-Distribution-to-Access trunk topologies."),
    ("d2-s4-l10", 10, "Allowed VLAN Lists", "2.5", "AllowedVlanSimulator", "Pruning unnecessary broadcast flooding and minimizing Spanning Tree instances using switchport trunk allowed vlan."),
    ("d2-s4-l11", 11, "Trunk Negotiation Concepts", "2.5", "TrunkVerificationExplorer", "Administrative vs operational modes, static trunking (switchport mode trunk), and switchport nonegotiate."),
    ("d2-s4-l12", 12, "Trunk Verification", "2.5", "TrunkVerificationExplorer", "Mastering show interfaces trunk, show interfaces switchport, and show vlan brief operational diagnostics."),
    ("d2-s4-l13", 13, "Enterprise Trunk Design", "2.6", "EnterpriseTrunkDesigner", "Designing deterministic campus uplinks with static 802.1Q, dedicated native VLAN 998, and strict allowed lists."),
    ("d2-s4-l14", 14, "Multi-Switch VLAN Communication", "2.6", "MultiSwitchTrafficExplorer", "Tracing ARP broadcasts, MAC learning per VLAN, and unicast forwarding across multi-hop switch fabrics."),
    ("d2-s4-l15", 15, "Native VLAN Mismatch", "2.8", "NativeVlanAnalyzer", "Diagnosing CDP/STP native VLAN mismatch alerts, PVID inconsistency blocking, and cross-VLAN traffic leakage."),
    ("d2-s4-l16", 16, "VLAN Propagation Failures", "2.8", "VlanTransportVisualizer", "Resolving silent blackholes caused by uncreated local VLANs, suspended VLAN states, and pruned trunk lists."),
    ("d2-s4-l17", 17, "Trunk Security Considerations", "2.8", "EnterpriseTrunkDesigner", "Defending against VLAN hopping (switch spoofing & double tagging) via nonegotiate, access defaults, and native VLAN tagging."),
    ("d2-s4-l18", 18, "Trunk Troubleshooting", "2.8", "TrunkTroubleshootingSimulator", "Structured Layer 1-to-Layer 2 NOC runbook for mode mismatches, encapsulations, native VLANs, and allowed lists."),
]

def _md(idx: int, title: str, obj_code: str, comp: str, summary: str) -> str:
    return (
        f"# D2-S4.{idx}: {title}\n\n"
        f"**CCNA 200-301 Objective {obj_code}** | **Section:** Trunking Master Studio (`D2-S4`) | **Interactive Workbench:** `{comp}`\n\n"
        f"## 1. Architectural Purpose\n{summary}\n\n"
        "IEEE 802.1Q multiplexes up to **4,094 VLANs** across a single point-to-point trunk by inserting a **4-byte tag** "
        "(`TPID 0x8100`, `3-bit PCP`, `1-bit DEI`, `12-bit VID`) and recalculating the 4-byte Ethernet **FCS**.\n\n"
        "## 2. Cisco IOS Enterprise Configuration\n"
        "```ios\nvlan 998\n name NATIVE_UNUSED\ninterface GigabitEthernet0/1\n switchport trunk encapsulation dot1q\n"
        " switchport mode trunk\n switchport trunk native vlan 998\n switchport trunk allowed vlan 10,20,30,99,998\n switchport nonegotiate\n```\n"
    )

async def seed_domain_2_section_4(db: AsyncSession) -> dict:
    domain = (await db.execute(select(AcademyDomain).where(AcademyDomain.code == "DOMAIN_2"))).scalar_one_or_none()
    if not domain:
        raise RuntimeError("DOMAIN_2 not found")

    existing = (await db.execute(
        select(AcademyLesson).where(AcademyLesson.domain_id == domain.id, AcademyLesson.slug == "d2-s4-l01")
    )).scalar_one_or_none()
    if existing:
        return {"status": "already_seeded", "domain_code": "DOMAIN_2", "section_id": "D2-S4"}

    objs = (await db.execute(select(AcademyLearningObjective).where(AcademyLearningObjective.domain_id == domain.id))).scalars().all()
    obj_map = {o.objective_code: o for o in objs}
    fallback_obj = objs[0] if objs else None
    for code, title in [
        ("2.5", "Configure and verify 802.1Q trunking, native VLANs, and allowed VLAN lists"),
        ("2.6", "Design multi-switch enterprise VLAN trunk topologies and traffic paths"),
        ("2.7", "Analyze IEEE 802.1Q frame tagging, TPID 0x8100, and untagged frame behavior"),
        ("2.8", "Troubleshoot trunking failures, native VLAN mismatches, and VLAN hopping risks"),
    ]:
        if code not in obj_map:
            o = AcademyLearningObjective(domain_id=domain.id, objective_code=code, title=title, cognitive_level="APPLY", display_order=50 + len(obj_map))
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
            title=f"D2-S4.{idx}: {title}",
            summary=summary,
            estimated_minutes=30,
            display_order=500 + idx,
            is_published=True,
        )
        db.add(l)
        lessons[slug] = l
    await db.flush()

    for slug, idx, title, obj_code, comp, summary in LESSONS_SPEC:
        db.add(AcademyLessonSection(
            lesson_id=lessons[slug].id,
            section_type="CONCEPT",
            title=f"D2-S4.{idx}: {title} — Architecture & Workbench ({comp})",
            content_markdown=_md(idx, title, obj_code, comp, summary),
            diagrams_json=[{"component": comp, "section": "D2-S4"}],
            cli_examples_json=[{"device": "SW1", "commands": ["switchport mode trunk", "switchport trunk native vlan 998", "switchport nonegotiate"]}],
            display_order=1,
        ))

    boson = AcademyBosonExplanation(
        objective_id=obj_map["2.5"].id if "2.5" in obj_map else None,
        core_concept="IEEE 802.1Q Trunking, Frame Tagging, Native VLAN Isolation, and Allowed VLAN Lists",
        why_correct_answer_works="IEEE 802.1Q inserts a 4-byte tag (TPID 0x8100 + 12-bit VID) and recalculates FCS while keeping the dedicated Native VLAN untagged across static non-negotiated trunks.",
        why_distractors_fail_json={
            "DTP dynamic modes": "Enable switch-spoofing VLAN hopping and unpredicted trunk states.",
            "Omitting add in allowed vlan": "Overwrites the entire allowed VLAN list instead of appending.",
            "Native VLAN mismatch": "Triggers CDP alerts and STP PVID_Inc blocking.",
        },
        cisco_exam_trap="Running `switchport trunk allowed vlan 50` without `add` wipes all existing VLANs from the trunk.",
        cli_verification_commands_json=["show interfaces trunk", "show interfaces gi0/1 switchport", "show vlan brief"],
        reference_notes="CCNA 200-301 D2-S4 Trunking Master Studio (425 XP | Badge: 802.1Q Specialist I)",
    )
    db.add(boson)
    await db.flush()

    kc_bank = [
        ("SINGLE_CHOICE", "Which TPID value identifies an IEEE 802.1Q tagged Ethernet frame?", ["0x8100", "0x0800", "0x88A8", "0x86DD"], ["0x8100"], "2.7"),
        ("SINGLE_CHOICE", "How many bits are allocated to the VLAN Identifier (VID) in an 802.1Q header?", ["12 bits", "8 bits", "16 bits", "3 bits"], ["12 bits"], "2.7"),
        ("SINGLE_CHOICE", "Running `switchport trunk allowed vlan 50` without `add` produces what immediate effect?", ["Overwrites the list so only VLAN 50 passes", "Appends VLAN 50", "Enables DTP", "Resets native VLAN"], ["Overwrites the list so only VLAN 50 passes"], "2.5"),
        ("SINGLE_CHOICE", "How does Spanning Tree Protocol respond to `%CDP-4-NATIVE_VLAN_MISMATCH`?", ["Blocks mismatched VLANs in PVID_Inc state", "Changes native VLAN automatically", "Err-disables the port", "Drops all tagged traffic"], ["Blocks mismatched VLANs in PVID_Inc state"], "2.8"),
        ("MULTI_SELECT", "Which two actions occur when a VLAN 20 frame exits an 802.1Q trunk (native VLAN 998)?", ["Inserts 4-byte 0x8100 tag (VID 20)", "Recalculates 4-byte Ethernet FCS", "Sends frame untagged", "Strips source MAC"], ["Inserts 4-byte 0x8100 tag (VID 20)", "Recalculates 4-byte Ethernet FCS"], "2.7"),
        ("SINGLE_CHOICE", "A 1518-byte untagged Ethernet II frame receives an 802.1Q tag. What is its resulting wire size?", ["1522 bytes", "1518 bytes", "1526 bytes", "1500 bytes"], ["1522 bytes"], "2.7"),
        ("SINGLE_CHOICE", "Which command set hardens an enterprise switch-to-switch trunk against VLAN hopping?", ["switchport mode trunk, switchport nonegotiate, switchport trunk native vlan 998", "dynamic auto + native vlan 1", "dynamic desirable + allowed all", "mode access + voice vlan 998"], ["switchport mode trunk, switchport nonegotiate, switchport trunk native vlan 998"], "2.6"),
        ("SINGLE_CHOICE", "How does an 802.1Q trunk forward frames belonging to the configured Native VLAN?", ["Untagged without an 802.1Q header", "Tagged with VID 0", "Dropped at egress", "Encapsulated in ISL"], ["Untagged without an 802.1Q header"], "2.5"),
    ]
    kc_count = 0
    for idx, (slug, l_num, l_title, obj_code, _, _) in enumerate(LESSONS_SPEC, start=1):
        cnt = 9 if idx == 1 else 8
        for q_i in range(cnt):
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
                prompt=f"[D2-S4-L{l_num:02d}-Q{q_i+1}] ({l_title}) {stem}",
                options_json=dict_opts,
                correct_answers_json=key_ans,
                difficulty="INTERMEDIATE" if q_i < 5 else "HARD",
                display_order=q_i + 1,
            ))
            kc_count += 1

    first_lesson_id = lessons["d2-s4-l01"].id
    for i in range(1, 76):
        o_code = f"2.{((i - 1) % 4) + 5}"
        obj = obj_map.get(o_code, fallback_obj)
        db.add(AcademyFlashcard(
            domain_id=domain.id,
            lesson_id=first_lesson_id,
            objective_id=obj.id if obj else None,
            front_prompt=f"[D2-S4-FC{i:02d}] Explain 802.1Q rule #{i}: TPID 0x8100, 12-bit VID, Native VLAN, and Allowed Lists.",
            back_answer=f"802.1Q inserts a 4-byte 0x8100 tag + recalculates FCS; Native VLAN is untagged; always use `allowed vlan add` (#{i:02d}).",
            cli_syntax_hint="switchport mode trunk | switchport trunk native vlan 998 | switchport nonegotiate",
            tags_json=["D2-S4", "802.1Q", "Trunking"],
            display_order=300 + i,
        ))

    lab_titles = [
        "D2-S4-Lab-01: Create A Trunk Link", "D2-S4-Lab-02: Observe Tagged VLAN Traffic",
        "D2-S4-Lab-03: Configure Multiple VLAN Transport", "D2-S4-Lab-04: Native VLAN Exploration",
        "D2-S4-Lab-05: Allowed VLAN Lists", "D2-S4-Lab-06: Multi-Switch VLAN Connectivity",
        "D2-S4-Lab-07: Enterprise Trunk Design", "D2-S4-Lab-08: Frame Tag Inspection",
        "D2-S4-Lab-09: Trunk Verification Commands",
        "D2-S4-Capstone: Multi-Switch Enterprise VLAN & 802.1Q Trunking Architecture",
    ]
    for idx, lt in enumerate(lab_titles, start=1):
        db.add(AcademyGuidedLab(
            domain_id=domain.id,
            lesson_id=first_lesson_id,
            objective_id=obj_map["2.5"].id if "2.5" in obj_map else None,
            boson_explanation_id=boson.id,
            title=lt,
            topology_template_json={"section_id": "D2-S4", "switches": ["SW1", "DIST1", "SW2"], "native_vlan": 998},
            step_by_step_tasks_json=[
                {"step": 1, "instruction": "Configure static 802.1Q trunk, native VLAN 998, and disable DTP.", "command": "switchport mode trunk\nswitchport trunk native vlan 998\nswitchport nonegotiate"},
                {"step": 2, "instruction": "Verify operational trunk state.", "command": "show interfaces trunk"},
            ],
            pfve_assertions_json=[{"check": "trunk_operational", "expected": "802.1q"}, {"check": "native_vlan", "expected": 998}],
            estimated_minutes=45 if "Capstone" in lt else 25,
            xp_reward=60 if "Capstone" in lt else 25,
            display_order=40 + idx,
        ))

    ts_titles = [
        "D2-S4-TS-01: Broken Trunk Link", "D2-S4-TS-02: Native VLAN Mismatch",
        "D2-S4-TS-03: VLAN Transport Failure", "D2-S4-TS-04: Missing VLAN Communication",
        "D2-S4-TS-05: Allowed VLAN Problem", "D2-S4-TS-06: Enterprise Trunk Failure",
        "D2-S4-TS-07: Multi-Switch Connectivity Failure",
    ]
    for idx, tt in enumerate(ts_titles, start=1):
        db.add(AcademyTroubleshootingLab(
            domain_id=domain.id,
            lesson_id=first_lesson_id,
            objective_id=obj_map["2.8"].id if "2.8" in obj_map else None,
            boson_explanation_id=boson.id,
            title=tt,
            ticket_description=f"NOC Incident for {tt}: multi-switch VLAN traffic interrupted on trunk uplink.",
            topology_template_json={"section_id": "D2-S4", "fault_domain": "802.1Q Trunking"},
            fault_codes_json=["TRUNK_MODE_MISMATCH", "NATIVE_VLAN_MISMATCH", "ALLOWED_VLAN_PRUNED"],
            difficulty="HARD",
            xp_reward=35,
            display_order=30 + idx,
        ))

    for i in range(1, 31):
        db.add(AcademyInterviewQuestion(
            domain_id=domain.id,
            objective_id=obj_map["2.6"].id if "2.6" in obj_map else None,
            question=f"[D2-S4-IQ{i:02d}] Explain IEEE 802.1Q tagging, native VLAN hardening, and trunk fault triage (Scenario #{i}).",
            ideal_answer="802.1Q inserts a 4-byte tag (TPID 0x8100, 12-bit VID) and recalculates FCS. Enterprise uplinks enforce static `switchport mode trunk`, `switchport nonegotiate`, dedicated unused native VLAN 998, and explicit `allowed vlan add` lists.",
            key_talking_points_json=["TPID 0x8100 & FCS recalculation", "Native VLAN 998 & VLAN hopping defense", "show interfaces trunk & switchport"],
            follow_up_probes_json=["What happens if `add` is omitted on `switchport trunk allowed vlan`?", "How does STP react to a native VLAN mismatch?"],
            seniority_level="JUNIOR" if i <= 15 else "MID",
            display_order=120 + i,
        ))

    sheets = [
        ("D2-S4-CS-01: 802.1Q Cheat Sheet", "TPID `0x8100` (16b) | PCP `0-7` (3b) | DEI (1b) | VID `1-4094` (12b) | Max Frame `1522B`."),
        ("D2-S4-CS-02: Trunk Configuration Guide", "`switchport trunk encapsulation dot1q` -> `switchport mode trunk` -> `switchport trunk native vlan 998` -> `switchport nonegotiate`."),
        ("D2-S4-CS-03: Native VLAN Guide", "Move Native VLAN off VLAN 1 to unused VLAN 998 on BOTH trunk ends to block double-tagging & STP PVID_Inc."),
        ("D2-S4-CS-04: Allowed VLAN Guide", "Always use `switchport trunk allowed vlan add <id>` or `remove <id>`; omitting `add` overwrites the list."),
        ("D2-S4-CS-05: Verification Command Guide", "`show interfaces trunk`, `show interfaces <int> switchport`, `show vlan brief`."),
        ("D2-S4-CS-06: Trunk Troubleshooting Guide", "Check 1) Operational mode (`on`), 2) Encap (`802.1q`), 3) Native VLAN match, 4) Local VLAN active, 5) Allowed & STP forwarding."),
    ]
    for idx, (st, sc) in enumerate(sheets, start=1):
        db.add(AcademyCheatSheet(
            domain_id=domain.id,
            objective_id=obj_map["2.5"].id if "2.5" in obj_map else None,
            title=st,
            category="D2-S4 Trunking Reference",
            content_markdown=sc,
            reference_tables_json=[],
            ios_commands_json=[{"command": "show interfaces trunk"}],
            display_order=30 + idx,
        ))

    exam = AcademyDomainExam(
        domain_id=domain.id,
        title="D2-S4 Trunking Master Studio Certification Exam (CCNA 200-301)",
        time_limit_minutes=75,
        passing_score_pct=80.0,
        question_count=65,
        is_published=True,
    )
    db.add(exam)
    await db.flush()

    diffs = ["Easy", "Medium", "Hard", "Expert"]
    for i in range(1, 66):
        d = diffs[(i - 1) % 4]
        db.add(AcademyExamQuestion(
            exam_id=exam.id,
            objective_id=obj_map["2.5"].id if "2.5" in obj_map else None,
            boson_explanation_id=boson.id,
            question_type="SINGLE_CHOICE",
            prompt=f"[D2-S4-EXAM-{i:02d} · {d}] Which IEEE 802.1Q mechanism ensures VLAN isolation and loop-free trunking across switches (Item #{i})?",
            exhibits_json=[],
            options_json=[
                {"key": "A", "text": "4-byte 0x8100 tag + matching Native VLAN 998 + static trunk with nonegotiate"},
                {"key": "B", "text": "ISL + dynamic auto + native VLAN 1"},
                {"key": "C", "text": "802.1X + access port mode"},
                {"key": "D", "text": "Unencrypted VTP + allowed vlan overwrite"},
            ],
            correct_answers_json=["A"],
            points=1,
            display_order=i,
        ))

    await db.commit()
    return {
        "status": "seeded",
        "domain_code": "DOMAIN_2",
        "section_id": "D2-S4",
        "lessons": 18,
        "knowledge_checks": kc_count,
        "flashcards": 75,
        "guided_labs": 10,
        "troubleshooting_labs": 7,
        "interview_questions": 30,
        "cheat_sheets": 6,
        "exam_questions": 65,
    }
