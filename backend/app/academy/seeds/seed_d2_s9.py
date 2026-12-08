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
    ("d2-s9-l01", 1, "Why EtherChannel Exists", "2.4", "EtherChannelBundleSimulator", "Single link bottlenecks, STP blocking redundant parallel links, and why EtherChannel aggregates links into one logical bundle."),
    ("d2-s9-l02", 2, "Port-Channel and Member Interfaces", "2.4", "EtherChannelBundleSimulator", "Logical Port-channel interface architecture, member interface binding via channel-group, and configuration inheritance."),
    ("d2-s9-l03", 3, "Bandwidth Aggregation and Redundancy", "2.4", "EtherChannelBundleSimulator", "Multi-flow bandwidth scaling and sub-second member-link failover without full STP topology reconvergence."),
    ("d2-s9-l04", 4, "LACP Active and Passive Modes", "2.4", "LACPProtocolAnalyzer", "IEEE 802.3ad / 802.1AX Link Aggregation Control Protocol active/passive negotiation, system priority, and port priority."),
    ("d2-s9-l05", 5, "PAgP Desirable and Auto Modes", "2.4", "LACPProtocolAnalyzer", "Cisco-proprietary Port Aggregation Protocol desirable/auto negotiation states, timers, and compatibility rules."),
    ("d2-s9-l06", 6, "Static EtherChannel Mode On", "2.4", "EtherChannelBundleSimulator", "Unnegotiated mode on bundles, deterministic forwarding behavior, operational risks, and enterprise restrictions."),
    ("d2-s9-l07", 7, "LACP vs PAgP vs Static Comparison", "2.4", "LACPProtocolAnalyzer", "Comparing standards compliance, negotiation safety, compatibility matrices, and enterprise deployment patterns."),
    ("d2-s9-l08", 8, "Load Balancing Hash Algorithms", "2.4", "LoadBalanceHashExplorer", "How src-mac, dst-mac, src-ip, dst-ip, src-dst-ip, and port-based hashes map flows across physical members."),
    ("d2-s9-l09", 9, "Flow Distribution and Hash Skew", "2.4", "LoadBalanceHashExplorer", "Analyzing per-flow stickiness, diagnosing uneven member utilization, and tuning port-channel load-balance policies."),
    ("d2-s9-l10", 10, "STP Interaction with Port-Channels", "2.4", "STPPortChannelVisualizer", "How STP/RSTP evaluates Port-channels as single logical ports for Root, Designated, and Alternate/Blocking roles."),
    ("d2-s9-l11", 11, "Layer 2 Access EtherChannels", "2.4", "L2EtherChannelConfigurator", "Configuring switchport mode access Port-channels for server/host uplink aggregation and verifying SU/P state."),
    ("d2-s9-l12", 12, "Layer 2 802.1Q Trunk EtherChannels", "2.4", "L2EtherChannelConfigurator", "Configuring 802.1Q trunk Port-channels with allowed VLAN lists, native VLAN alignment, and DTP nonegotiate."),
    ("d2-s9-l13", 13, "Layer 3 Routed Port-Channels", "2.4", "L3RoutedPortChannelLab", "Configuring no switchport routed Port-channels with IPv4/IPv6 addressing and routing adjacencies (RU/P state)."),
    ("d2-s9-l14", 14, "Enterprise Campus, Core & Distribution Design", "2.4", "EnterpriseEtherChannelDesigner", "Designing redundant EtherChannel topologies across Campus Core, Distribution, Access, Server, Data Center, and WLC layers."),
    ("d2-s9-l15", 15, "EtherChannel Security & Trunk Hardening", "2.4", "EtherChannelSecurityLab", "Mitigating unauthorized links, switch spoofing, DTP manipulation, and STP guard interactions on Port-channels."),
    ("d2-s9-l16", 16, "Automating EtherChannel with Ansible", "2.4", "EtherChannelAutomationLab", "Declarative Infrastructure-as-Code provisioning and auditing of LACP Port-channels using Ansible ios_config."),
    ("d2-s9-l17", 17, "Verification Show Commands Mastery", "2.4", "EtherChannelVerificationLab", "Interpreting show etherchannel summary, show etherchannel port-channel, show interfaces trunk, and show spanning-tree."),
    ("d2-s9-l18", 18, "Troubleshooting EtherChannel Faults", "2.4", "EtherChannelTroubleshootingLab", "Diagnosing speed/duplex, trunk/VLAN, LACP active/passive, port-security, MTU, and L3 routed Port-channel faults."),
]


def _md(idx: int, title: str, obj_code: str, comp: str, summary: str) -> str:
    return (
        f"# D2-S9.{idx}: {title}\n\n"
        f"**CCNA 200-301 Objective {obj_code}** | **Section:** EtherChannel Master Studio (`D2-S9`) | **Interactive Workbench:** `{comp}`\n\n"
        f"## 1. Architectural Concept\n{summary}\n\n"
        "EtherChannel bundles parallel physical links into one logical `Port-channel` interface (`Po1`–`Po4096`). "
        "STP treats the entire Port-channel as a single logical bridge port, eliminating STP blocking across parallel member links "
        "while distributing flows deterministically via hash algorithms (`src-dst-ip`, `src-dst-mac`, or port-based hashes).\n\n"
        "## 2. Configuration & Verification\n"
        "```ios\n"
        "interface range GigabitEthernet0/1 - 2\n"
        " channel-group 1 mode active\n"
        " switchport trunk encapsulation dot1q\n"
        " switchport mode trunk\n"
        " switchport trunk allowed vlan 10,20,30\n"
        "interface Port-channel1\n"
        " switchport trunk encapsulation dot1q\n"
        " switchport mode trunk\n"
        " switchport trunk allowed vlan 10,20,30\n"
        "show etherchannel summary\n"
        "show interfaces trunk\n"
        "```\n\n"
        "## 3. Operational Checklist\n"
        "- **LACP (IEEE 802.3ad / 802.1AX):** `active` + `active` or `active` + `passive` forms a bundle; `passive` + `passive` stays down.\n"
        "- **PAgP (Cisco):** `desirable` + `desirable` or `desirable` + `auto` forms a bundle; `auto` + `auto` stays down.\n"
        "- **Flags:** `SU` = Layer 2 in-use, `RU` = Layer 3 in-use, `P` = bundled in port-channel, `I` = stand-alone.\n"
    )


async def seed_domain_2_section_9(db: AsyncSession) -> dict:
    domain = (await db.execute(select(AcademyDomain).where(AcademyDomain.code == "DOMAIN_2"))).scalar_one_or_none()
    if not domain:
        raise RuntimeError("DOMAIN_2 not found")

    existing = (await db.execute(
        select(AcademyLesson).where(AcademyLesson.domain_id == domain.id, AcademyLesson.slug == "d2-s9-l01")
    )).scalar_one_or_none()
    if existing:
        return {"status": "already_seeded", "domain_code": "DOMAIN_2", "section_id": "D2-S9"}

    objs = (await db.execute(select(AcademyLearningObjective).where(AcademyLearningObjective.domain_id == domain.id))).scalars().all()
    obj_map = {o.objective_code: o for o in objs}
    fallback_obj = objs[0] if objs else None

    if "2.4" not in obj_map:
        o = AcademyLearningObjective(
            domain_id=domain.id,
            objective_code="2.4",
            title="Configure and verify Layer 2/Layer 3 EtherChannel (LACP)",
            cognitive_level="ANALYZE",
            display_order=90 + len(obj_map),
        )
        db.add(o)
        await db.flush()
        obj_map["2.4"] = o
        if not fallback_obj:
            fallback_obj = o

    lessons = {}
    for slug, idx, title, obj_code, comp, summary in LESSONS_SPEC:
        obj = obj_map.get(obj_code, fallback_obj)
        l = AcademyLesson(
            domain_id=domain.id,
            objective_id=obj.id if obj else None,
            slug=slug,
            title=f"D2-S9.{idx}: {title}",
            summary=summary,
            estimated_minutes=35,
            display_order=1000 + idx,
            is_published=True,
        )
        db.add(l)
        lessons[slug] = l
    await db.flush()

    for slug, idx, title, obj_code, comp, summary in LESSONS_SPEC:
        db.add(AcademyLessonSection(
            lesson_id=lessons[slug].id,
            section_type="CONCEPT",
            title=f"D2-S9.{idx}: {title} — Architecture & Workbench ({comp})",
            content_markdown=_md(idx, title, obj_code, comp, summary),
            diagrams_json=[{"component": comp, "section": "D2-S9"}],
            cli_examples_json=[{
                "device": "DIST-SW1 / ACC-SW1",
                "commands": [
                    "interface range GigabitEthernet0/1 - 2",
                    "channel-group 1 mode active",
                    "show etherchannel summary",
                    "show interfaces trunk",
                ],
            }],
            display_order=1,
        ))

    boson = AcademyBosonExplanation(
        objective_id=obj_map["2.4"].id if "2.4" in obj_map else None,
        core_concept="EtherChannel (LACP, PAgP, Static Mode On), Flow Hash Load Balancing, STP Logical Port Behavior & Troubleshooting",
        why_correct_answer_works="EtherChannel bundles matching physical links into one logical Port-channel (SU/RU) so STP evaluates a single logical link while flows distribute deterministically across bundled (P) member ports.",
        why_distractors_fail_json={
            "Two LACP passive ports form an active EtherChannel bundle": "LACP passive only responds to incoming LACP PDUs; at least one side must be configured as active.",
            "STP blocks individual member links inside a healthy Port-channel": "STP operates on the logical Port-channel interface as a whole rather than blocking individual bundled members.",
            "EtherChannel splits packets of a single TCP session round-robin across links": "Load balancing hashes packet/frame header fields per flow so frames within the same flow stay on one physical member link in order.",
        },
        cisco_exam_trap="Verify that speed, duplex, switchport mode (access/trunk), allowed VLANs, and native VLAN match across all member interfaces, and never pair LACP passive+passive or PAgP auto+auto.",
        cli_verification_commands_json=[
            "show etherchannel summary",
            "show etherchannel port-channel",
            "show interfaces port-channel",
            "show interfaces trunk",
            "show spanning-tree",
        ],
        reference_notes="CCNA 200-301 D2-S9 EtherChannel Master Studio (350 XP | Badge: Link Aggregation Engineer)",
    )
    db.add(boson)
    await db.flush()

    kc_bank = [
        ("SINGLE_CHOICE", "Which LACP mode combination successfully negotiates an EtherChannel bundle?", ["active on one switch and passive on the peer", "passive on both switches", "auto on one switch and passive on the peer", "on on one switch and active on the peer"], ["active on one switch and passive on the peer"], "2.4"),
        ("SINGLE_CHOICE", "In `show etherchannel summary`, which flags indicate an operational Layer 2 Port-channel with bundled member interfaces?", ["SU on the Port-channel and P on member ports", "SD on the Port-channel and I on member ports", "RU on the Port-channel and H on member ports", "RD on the Port-channel and w on member ports"], ["SU on the Port-channel and P on member ports"], "2.4"),
        ("SINGLE_CHOICE", "How does Spanning Tree Protocol (STP) view a healthy 4-link EtherChannel bundle?", ["As a single logical Port-channel interface with an aggregated path cost", "As four separate links where three are placed in Blocking/Discarding state", "STP is automatically disabled across the entire VLAN", "Each member port runs an independent Root Port election"], ["As a single logical Port-channel interface with an aggregated path cost"], "2.4"),
        ("MULTI_SELECT", "Which interface parameters must match across all member ports in an EtherChannel bundle?", ["Speed and duplex", "Switchport mode (access or trunk)", "Allowed VLANs and native VLAN on trunks", "Unique IP addresses on every Layer 2 member port"], ["Speed and duplex", "Switchport mode (access or trunk)", "Allowed VLANs and native VLAN on trunks"], "2.4"),
        ("SINGLE_CHOICE", "Why does EtherChannel distribute traffic per flow using a hash algorithm instead of per-packet round-robin?", ["To prevent out-of-order packet delivery within a single transport flow", "Because Cisco IOS cannot read Layer 2 MAC headers", "To force all flows onto the lowest-numbered physical port", "Because LACP disables hashing on trunk links"], ["To prevent out-of-order packet delivery within a single transport flow"], "2.4"),
        ("SINGLE_CHOICE", "Which command sequence converts a Port-channel and its members into a Layer 3 routed EtherChannel?", ["no switchport on member ports and Port-channel, channel-group <id> mode active, and ip address on Port-channel", "switchport mode routed on Port-channel only", "ip routing on each member interface without a Port-channel", "channel-protocol routed mode on"], ["no switchport on member ports and Port-channel, channel-group <id> mode active, and ip address on Port-channel"], "2.4"),
    ]
    kc_count = 0
    for idx, (slug, l_num, l_title, obj_code, _, _) in enumerate(LESSONS_SPEC, start=1):
        for q_i in range(10):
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
                prompt=f"[D2-S9-L{l_num:02d}-Q{q_i+1:02d}] ({l_title}) {stem}",
                options_json=dict_opts,
                correct_answers_json=key_ans,
                difficulty="INTERMEDIATE" if q_i < 6 else "HARD",
                display_order=q_i + 1,
            ))
            kc_count += 1

    first_lesson_id = lessons["d2-s9-l01"].id
    fc_topics = [
        ("LACP Modes (IEEE 802.3ad)", "active + active or active + passive forms a bundle; passive + passive fails to negotiate."),
        ("PAgP Modes (Cisco)", "desirable + desirable or desirable + auto forms a bundle; auto + auto fails to negotiate."),
        ("Port-Channel Status Flags", "SU = Layer 2 in-use, RU = Layer 3 in-use, P = bundled in port-channel, I = stand-alone."),
        ("STP & Port-Channel", "STP treats Port-channel as one logical link; single member failure keeps PoX forwarding."),
        ("Load Balancing Hash", "Per-flow hashing (src-mac, dst-mac, src-ip, dst-ip, src-dst-ip, port) prevents out-of-order frames."),
        ("Layer 3 EtherChannel", "Requires 'no switchport' on member ports and Port-channel interface, plus IP address on PoX."),
    ]
    for i in range(1, 91):
        topic, ans = fc_topics[(i - 1) % len(fc_topics)]
        obj = obj_map.get("2.4", fallback_obj)
        db.add(AcademyFlashcard(
            domain_id=domain.id,
            lesson_id=first_lesson_id,
            objective_id=obj.id if obj else None,
            front_prompt=f"[D2-S9-FC{i:03d}] {topic}: EtherChannel architecture & CLI check (#{i:03d}).",
            back_answer=f"{ans} — Verify with `show etherchannel summary`.",
            cli_syntax_hint="channel-group 1 mode active | show etherchannel summary | show interfaces trunk",
            tags_json=["D2-S9", "EtherChannel", "LACP", "PAgP", "Port-Channel"],
            display_order=800 + i,
        ))

    guided_labs = [
        "D2-S9-Lab-01: Guided Basic LACP Trunk EtherChannel",
        "D2-S9-Lab-02: PAgP Desirable/Auto Negotiation Lab",
        "D2-S9-Lab-03: Layer 2 Access Port-Channel Configuration",
        "D2-S9-Lab-04: Layer 3 Routed Port-Channel Configuration",
        "D2-S9-Lab-05: Load-Balancing Hash Distribution Lab",
        "D2-S9-Lab-06: STP Interaction & Member Link Failover Lab",
        "D2-S9-Lab-07: Independent Unassisted LACP EtherChannel Build",
        "D2-S9-Lab-08: Challenge Redundant Enterprise Distribution Layer",
        "D2-S9-Lab-09: EtherChannel Security & Trunk Hardening Lab",
        "D2-S9-Lab-10: Ansible Automated Port-Channel Deployment",
        "D2-S9-Capstone: Enterprise Campus EtherChannel Design (Access, Distribution, Core L3, Trunks, STP & Verification)",
    ]
    for idx, lt in enumerate(guided_labs, start=1):
        is_cap = "Capstone" in lt
        db.add(AcademyGuidedLab(
            domain_id=domain.id,
            lesson_id=first_lesson_id,
            objective_id=obj_map["2.4"].id if "2.4" in obj_map else None,
            boson_explanation_id=boson.id,
            title=lt,
            topology_template_json={
                "section_id": "D2-S9",
                "protocol": "lacp",
                "redundant_links": True,
                "multi_switch": True,
            },
            step_by_step_tasks_json=[
                {"step": 1, "instruction": "Inspect baseline interfaces and configure LACP active channel-group on member links.", "command": "interface range GigabitEthernet0/1 - 2\nchannel-group 1 mode active"},
                {"step": 2, "instruction": "Configure Port-channel trunk/access or L3 routed parameters consistently.", "command": "interface Port-channel1\nswitchport mode trunk\nswitchport trunk allowed vlan 10,20,30"},
                {"step": 3, "instruction": "Verify SU/RU bundle status, P member flags, trunk VLANs, and STP forwarding.", "command": "show etherchannel summary\nshow interfaces trunk\nshow spanning-tree"},
            ],
            pfve_assertions_json=[
                {"check": "port_channel_up", "expected": "SU"},
                {"check": "members_bundled", "expected": "P"},
            ],
            estimated_minutes=70 if is_cap else 35,
            xp_reward=100 if is_cap else 35,
            display_order=140 + idx,
        ))

    ts_labs = [
        "D2-S9-Lab-11 / TS-01: Speed & Duplex Mismatch Investigation",
        "D2-S9-Lab-12 / TS-02: LACP Passive + Passive Deadlock",
        "D2-S9-Lab-13 / TS-03: LACP vs PAgP Protocol Mismatch",
        "D2-S9-Lab-14 / TS-04: Trunk Mode & Allowed VLAN Mismatch",
        "D2-S9-Lab-15 / TS-05: Native VLAN Mismatch on Port-Channel",
        "D2-S9-Lab-16 / TS-06: Port Security & BPDU Guard Err-Disabled Bundle",
        "D2-S9-Lab-17 / TS-07: Skewed Load-Balancing Hash Hotspot",
        "D2-S9-Lab-18 / TS-08: Multi-Fault Enterprise Distribution Outage",
    ]
    for idx, tt in enumerate(ts_labs, start=1):
        db.add(AcademyTroubleshootingLab(
            domain_id=domain.id,
            lesson_id=first_lesson_id,
            objective_id=obj_map["2.4"].id if "2.4" in obj_map else None,
            boson_explanation_id=boson.id,
            title=tt,
            ticket_description=f"NOC Incident ({tt}): Diagnose and resolve EtherChannel negotiation failure, member suspension, VLAN mismatch, or STP interaction fault.",
            topology_template_json={"section_id": "D2-S9", "incident_code": f"EC-INC-{idx:02d}"},
            fault_codes_json=["SPEED_DUPLEX_MISMATCH", "LACP_PASSIVE_PAIR", "ALLOWED_VLAN_MISMATCH", "NATIVE_VLAN_MISMATCH", "L3_NOSWITCHPORT_MISSING"],
            difficulty="HARD",
            xp_reward=45,
            display_order=130 + idx,
        ))

    for i in range(1, 36):
        db.add(AcademyInterviewQuestion(
            domain_id=domain.id,
            objective_id=obj_map["2.4"].id if "2.4" in obj_map else None,
            question=f"[D2-S9-IQ{i:02d}] Explain LACP vs PAgP negotiation, per-flow load-balancing hashes, STP interaction with Port-channels, and how you diagnose a non-bundled member port (Scenario #{i}).",
            ideal_answer="EtherChannel aggregates parallel links into a single logical Port-channel so STP treats it as one link while per-flow hashing distributes traffic. Verify with 'show etherchannel summary' for SU/RU and 'P' flags, and check speed, duplex, trunk mode, allowed/native VLANs, and active/passive modes.",
            key_talking_points_json=["LACP active/passive vs PAgP desirable/auto", "Per-flow hashing & STP single-port view", "Member consistency & show etherchannel summary"],
            follow_up_probes_json=["Why does static 'mode on' carry higher risk than LACP?", "How does a single member link failure affect STP convergence?"],
            seniority_level="JUNIOR" if i <= 18 else "MID",
            display_order=300 + i,
        ))

    cheats = [
        ("D2-S9-CS-01: EtherChannel Protocols & Modes Matrix", "LACP (active/passive), PAgP (desirable/auto), Static (on). Passive+passive and auto+auto never form bundles."),
        ("D2-S9-CS-02: Show EtherChannel Summary Flags", "S=Layer 2, R=Layer 3, U=In use, D=Down, P=Bundled in port-channel, I=Stand-alone, H=Hot-standby."),
        ("D2-S9-CS-03: Layer 2 Trunk & Access Port-Channel Template", "Configure matching channel-group and switchport trunk/access settings on both member interfaces and Port-channel."),
        ("D2-S9-CS-04: Layer 3 Routed Port-Channel Template", "Configure 'no switchport' on member interfaces and Port-channel, then assign IP address on Port-channel."),
        ("D2-S9-CS-05: Load-Balancing Hash Selection Guide", "Use 'port-channel load-balance src-dst-ip' or port-based hashes to prevent single-link flow skew."),
        ("D2-S9-CS-06: STP & Port-Channel Interaction Guide", "STP elects Root/Designated/Alternate on the logical Port-channel interface; member failover avoids full reconvergence."),
        ("D2-S9-CS-07: 15-Fault EtherChannel Troubleshooting Checklist", "Check speed, duplex, mode, allowed VLANs, native VLAN, LACP/PAgP state, MTU, and STP guards."),
    ]
    for idx, (ct, cc) in enumerate(cheats, start=1):
        db.add(AcademyCheatSheet(
            domain_id=domain.id,
            objective_id=obj_map["2.4"].id if "2.4" in obj_map else None,
            title=ct,
            category="D2-S9 EtherChannel Reference",
            content_markdown=cc,
            reference_tables_json=[],
            ios_commands_json=[
                {"command": "show etherchannel summary"},
                {"command": "show etherchannel port-channel"},
                {"command": "show interfaces trunk"},
                {"command": "show spanning-tree"},
            ],
            display_order=110 + idx,
        ))

    exam = AcademyDomainExam(
        domain_id=domain.id,
        title="D2-S9 EtherChannel Master Studio Exam (CCNA 200-301)",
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
            objective_id=obj_map["2.4"].id if "2.4" in obj_map else None,
            boson_explanation_id=boson.id,
            question_type="SINGLE_CHOICE",
            prompt=f"[D2-S9-EXAM-{i:03d} · {d}] Which EtherChannel design, protocol negotiation, or verification principle ensures resilient enterprise link aggregation (Item #{i})?",
            exhibits_json=[],
            options_json=[
                {"key": "A", "text": "LACP active/passive negotiation with matching speed, duplex, VLANs, per-flow hashing, and single-interface STP evaluation"},
                {"key": "B", "text": "Pairing LACP passive on both switches so neither sends LACP PDUs"},
                {"key": "C", "text": "Mixing static mode on with LACP active to speed up failover"},
                {"key": "D", "text": "Enabling BPDU Guard on inter-switch trunk Port-channels"},
            ],
            correct_answers_json=["A"],
            points=1,
            display_order=i,
        ))

    await db.commit()
    return {
        "status": "seeded",
        "domain_code": "DOMAIN_2",
        "section_id": "D2-S9",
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
            print(await seed_domain_2_section_9(db))

    asyncio.run(_main())
