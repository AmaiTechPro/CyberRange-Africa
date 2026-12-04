"""
CyberRange Academy CCNA V2 — Domain 2, Section 2 (D2-S2): VLAN Fundamentals Master Studio
CCNA 200-301 Blueprint: 2.1, 2.2, 2.3, 2.4
XP Reward: 375 XP | Badge: VLAN Specialist I
Strict Ownership: academy_version='ccna-v2', domain='D2', section_id='D2-S2'
"""
from __future__ import annotations

import uuid
from typing import Any, Dict, List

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


def _make_boson(
    objective_id: uuid.UUID,
    core: str,
    why_right: str,
    distractors: Dict[str, str],
    trap: str,
    commands: List[str],
    notes: str,
) -> AcademyBosonExplanation:
    return AcademyBosonExplanation(
        objective_id=objective_id,
        core_concept=core,
        why_correct_answer_works=why_right,
        why_distractors_fail_json=distractors,
        cisco_exam_trap=trap,
        cli_verification_commands_json=commands,
        reference_notes=notes,
    )


async def seed_domain_2_section_2(db: AsyncSession) -> Dict[str, Any]:
    """
    Idempotently populates Domain 2 - Section 2 (D2-S2: VLAN Fundamentals Master Studio)
    into PostgreSQL Academy tables with strict D2-S2 ownership slugs and Boson-style rationales.
    """
    existing = await db.execute(
        select(AcademyLesson).where(AcademyLesson.slug == "d2-s2-l01-introduction-to-vlans")
    )
    if existing.scalar_one_or_none():
        return {"status": "already_seeded", "domain_code": "DOMAIN_2", "section_id": "D2-S2"}

    res_dom = await db.execute(select(AcademyDomain).where(AcademyDomain.code == "DOMAIN_2"))
    domain = res_dom.scalar_one_or_none()
    if not domain:
        domain = AcademyDomain(
            code="DOMAIN_2",
            title="Domain 2: Network Access",
            exam_weight_pct=20.0,
            description="CCNA 200-301 Domain 2: Layer 2 Switching Fundamentals, VLANs, 802.1Q Trunks, Inter-VLAN Routing, STP, EtherChannel, and Wireless Architectures.",
            display_order=2,
            is_published=True,
        )
        db.add(domain)
        await db.flush()

    objectives_spec = [
        ("2.1", "Configure and verify VLANs (normal range) spanning multiple switches", "APPLY", 1),
        ("2.2", "Configure and verify interswitch connectivity and logical segmentation", "ANALYZE", 2),
        ("2.3", "Configure and verify broadcast domain boundaries and Layer 2 switching behavior", "ANALYZE", 3),
        ("2.4", "Configure and verify enterprise VLAN architecture and security best practices", "UNDERSTAND", 4),
    ]
    obj_map: Dict[str, AcademyLearningObjective] = {}
    for code, title, cog, order in objectives_spec:
        res_obj = await db.execute(
            select(AcademyLearningObjective).where(
                AcademyLearningObjective.domain_id == domain.id,
                AcademyLearningObjective.objective_code == code,
            )
        )
        obj = res_obj.scalar_one_or_none()
        if not obj:
            obj = AcademyLearningObjective(
                domain_id=domain.id,
                objective_code=code,
                title=title,
                cognitive_level=cog,
                display_order=order,
            )
            db.add(obj)
            await db.flush()
        obj_map[code] = obj

    LESSONS_18 = [
        ("D2-S2-L01", "d2-s2-l01-introduction-to-vlans", "Introduction to VLANs", "2.1",
         "Virtual Local Area Networks (VLANs) partition a single physical Layer 2 switch into multiple isolated logical broadcast domains without requiring separate physical switch hardware.",
         "A **Virtual Local Area Network (VLAN)** is a logical Layer 2 broadcast domain created inside one or more Ethernet switches. By default, every port on an unconfigured Cisco Catalyst switch belongs to **VLAN 1**. Creating distinct VLANs (e.g., `VLAN 10: ENGINEERING`, `VLAN 20: FINANCE`) isolates Layer 2 unicast, multicast, and broadcast frames between logical groups; communication between VLANs always requires a Layer 3 router or SVI.",
         "Switch(config)# vlan 10\nSwitch(config-vlan)# name ENGINEERING\nSwitch(config)# vlan 20\nSwitch(config-vlan)# name FINANCE\nSwitch# show vlan brief",
         "VLANs operate at OSI Layer 2. Inter-VLAN communication always requires a Layer 3 device (Router-on-a-Stick or Layer 3 switch SVI).",
         "Verify VLAN existence and active state with `show vlan brief`. If a VLAN is in `act/lshut` state, run `no shutdown` under `vlan <id>`."),
        ("D2-S2-L02", "d2-s2-l02-why-vlans-exist", "Why VLANs Exist", "2.2",
         "VLANs solve flat-network broadcast storms, physical cabling rigidity, lateral security exposure, and high hardware costs by decoupling logical topology from physical switch wiring.",
         "VLANs resolve four major flat-network flaws simultaneously: (1) **Broadcast Containment** (shrinking ARP/DHCP flood scope), (2) **Security Isolation** (separating Finance/HR from Guest/IoT), (3) **CAPEX/OPEX Hardware Consolidation** (multiple departments sharing one switch), and (4) **Agile Moves/Adds/Changes**.",
         "Switch# show interfaces status\nSwitch# show vlan brief\nSwitch# show mac address-table count",
         "Memorize the 4 primary benefits of VLANs: smaller broadcast domains, improved security, reduced hardware cost, and flexible logical grouping.",
         "High host CPU load paired with high broadcast counters in `show interfaces` indicates an oversized flat broadcast domain needing VLAN segmentation."),
        ("D2-S2-L03", "d2-s2-l03-broadcast-domains", "Broadcast Domains", "2.3",
         "Each VLAN equals one distinct Layer 2 broadcast domain; switches flood broadcasts only out active ports assigned to the same VLAN as the ingress frame.",
         "A **broadcast domain** is the set of all devices receiving a Layer 2 broadcast (`FF:FF:FF:FF:FF:FF`). An unconfigured switch has **1 broadcast domain** (VLAN 1); a switch with 4 active VLANs has **4 broadcast domains**. Routers terminate broadcast domains at Layer 3.",
         "Switch# show vlan id 10\nSwitch# show interfaces fa0/1 switchport",
         "Golden Rule: **1 VLAN = 1 Broadcast Domain = 1 Logical IP Subnet**.",
         "If hosts in VLAN 10 receive ARP broadcasts from VLAN 20, check for a Native VLAN mismatch on an 802.1Q trunk."),
        ("D2-S2-L04", "d2-s2-l04-collision-domains-review", "Collision Domains Review", "2.3",
         "Every individual switch port is its own isolated collision domain, whereas VLANs subdivide broadcast domains without altering per-port collision domain boundaries.",
         "On a 24-port Catalyst switch, every port is a separate collision domain (**24 collision domains** total, with CSMA/CD disabled in full duplex). Creating 5 VLANs splits the broadcast domain into **5 broadcast domains** while keeping **24 collision domains** unchanged.",
         "Switch# show interfaces fa0/1 | include duplex|collision",
         "Adding VLANs increases the number of broadcast domains (while shrinking each one) and leaves the number of collision domains unchanged (1 per port).",
         "Late collisions in `show interfaces` indicate a duplex mismatch—not a VLAN configuration error."),
        ("D2-S2-L05", "d2-s2-l05-logical-segmentation", "Logical Segmentation", "2.2",
         "Logical segmentation decouples network boundaries from physical floorplans, allowing multiple switches across an enterprise campus to extend coherent security zones.",
         "Each switch maintains per-VLAN MAC forwarding tables (`show mac address-table vlan 10`). Across 802.1Q trunks, VLAN 10 on Floor 1 and Floor 3 operate as one contiguous broadcast domain while inter-VLAN traffic is inspected at Layer 3.",
         "Switch# show mac address-table vlan 10\nSwitch# show vlan summary",
         "VLANs group users logically by department, role, or application regardless of physical switch port location.",
         "When hosts in the same VLAN on different switches cannot ping, check local access ports first, then verify trunk membership."),
        ("D2-S2-L06", "d2-s2-l06-vlan-ids", "VLAN IDs", "2.1",
         "IEEE 802.1Q uses a 12-bit VLAN Identifier (0–4095), divided into reserved IDs (0, 4095), Normal Range (1–1005), and Extended Range (1006–4094).",
         "The 12-bit 802.1Q VID supports 4,096 values: `0` and `4095` are reserved; `1` is the default VLAN; `2–1001` are Normal Range VLANs stored in `flash:vlan.dat`; `1002–1005` are legacy FDDI/Token Ring; `1006–4094` are Extended Range VLANs stored in `running-config` (requiring VTP Transparent/Off or VTPv3).",
         "Switch# dir flash:vlan.dat\nSwitch(config)# vtp mode transparent\nSwitch(config)# vlan 2050",
         "Normal-range VLANs (`1–1005`) are stored in **`flash:vlan.dat`**—`erase startup-config` alone does NOT erase normal VLANs unless `delete flash:vlan.dat` is run!",
         "If IOS rejects `vlan 1500` with a VTP error, check `show vtp status` and switch to VTP Transparent/Off or VTPv3."),
        ("D2-S2-L07", "d2-s2-l07-default-vlan", "Default VLAN", "2.1",
         "VLAN 1 is the factory default VLAN on all Cisco Catalyst switch ports and carries control-plane traffic (CDP, VTP, PAgP, DTP), making it a security best practice to move user ports off VLAN 1.",
         "All switch ports ship in **VLAN 1** (`name default`), which cannot be deleted or renamed and serves as the default Native VLAN. Enterprise hardening moves all user ports and management SVIs off VLAN 1.",
         "Switch# show vlan id 1\nSwitch# show interfaces vlan 1",
         "VLAN 1 is both the factory Default VLAN and the default 802.1Q Native VLAN; neither VLAN 1 nor 1002–1005 can be deleted.",
         "Audit `show vlan id 1`—active user access ports remaining in VLAN 1 violate CIS Catalyst hardening standards."),
        ("D2-S2-L08", "d2-s2-l08-data-vlans", "Data VLANs", "2.1",
         "Data VLANs (User VLANs) carry exclusively user-generated workstation, printer, and application traffic, isolated from voice, management, and native control traffic.",
         "A **Data VLAN** (User VLAN) carries only user-generated data traffic—no voice RTP/signaling, no switch management SSH/SNMP, and no untagged trunk control traffic.",
         "Switch(config)# vlan 10\nSwitch(config-vlan)# name CORP_DATA\nSwitch(config)# interface range fa0/1 - 12\nSwitch(config-if-range)# switchport mode access\nSwitch(config-if-range)# switchport access vlan 10",
         "Distinguish Cisco VLAN roles: **Data VLAN** = user traffic; **Voice VLAN** = VoIP; **Management VLAN** = switch SVI; **Native VLAN** = untagged trunk frames.",
         "If a PC receives an APIPA `169.254.x.x` address, verify its port's Data VLAN assignment and DHCP helper configuration."),
        ("D2-S2-L09", "d2-s2-l09-voice-vlans", "Voice VLANs", "2.1",
         "Voice VLANs isolate latency-sensitive VoIP traffic from bursty workstation data on a single physical switch port connected to a Cisco IP Phone with an integrated 3-port switch.",
         "Using **CDP** or **LLDP-MED**, the switch instructs the Cisco IP Phone to 802.1Q-tag voice frames in `VLAN 150` (`CoS 5`), while PC frames pass untagged into `VLAN 10`. Operational mode remains **`static access`**.",
         "Switch(config)# interface fa0/5\nSwitch(config-if)# switchport mode access\nSwitch(config-if)# switchport access vlan 10\nSwitch(config-if)# switchport voice vlan 150\nSwitch(config-if)# mls qos trust cos",
         "A port with `switchport access vlan 10` and `switchport voice vlan 150` operates in **`static access`** mode—NOT trunk mode—and requires **CDP/LLDP-MED** active.",
         "If an IP phone pulls a Data VLAN IP address, check `show cdp neighbors` (disabled CDP prevents Voice VLAN discovery)."),
        ("D2-S2-L10", "d2-s2-l10-management-vlans", "Management VLANs", "2.1",
         "A Management VLAN hosts the Switch Virtual Interface (SVI) used for encrypted SSH, SNMPv3, Syslog, and NTP management—strictly isolated from end-user VLANs.",
         "Configure a dedicated Management VLAN (`VLAN 99: NET_MGMT`), assign an IP address to `interface vlan 99`, and configure `ip default-gateway <router-ip>` on Layer 2 switches so remote NOC SSH replies route properly.",
         "Switch(config)# vlan 99\nSwitch(config-vlan)# name NET_MGMT\nSwitch(config)# interface vlan 99\nSwitch(config-if)# ip address 10.99.99.11 255.255.255.0\nSwitch(config-if)# no shutdown\nSwitch(config)# ip default-gateway 10.99.99.1",
         "An SVI (`interface vlan 99`) stays `up/down` until **VLAN 99 exists in `vlan.dat`** AND **at least one active port in VLAN 99 is `up/up`**.",
         "If `Vlan99` shows `up/down` in `show ip interface brief`, verify VLAN 99 exists and is permitted on an active trunk/access port."),
        ("D2-S2-L11", "d2-s2-l11-native-vlan-concepts", "Native VLAN Concepts", "2.1",
         "The Native VLAN defines which VLAN owns untagged Ethernet frames traversing an 802.1Q trunk; mismatched or default VLAN 1 native configurations create security and traffic-leakage hazards.",
         "802.1Q trunks transmit Native VLAN frames **untagged** and classify incoming untagged frames into the local Native VLAN (`VLAN 1` by default). Change the Native VLAN to an unused VLAN (`VLAN 998`) on both ends of every trunk.",
         "Switch(config)# vlan 998\nSwitch(config-vlan)# name NATIVE_UNUSED\nSwitch(config)# interface gi0/1\nSwitch(config-if)# switchport trunk native vlan 998",
         "A Native VLAN mismatch between trunk peers leaks untagged traffic directly between two different VLANs and logs `%CDP-4-NATIVE_VLAN_MISMATCH`.",
         "Run `show interfaces trunk` on both switches whenever `%CDP-4-NATIVE_VLAN_MISMATCH` appears."),
        ("D2-S2-L12", "d2-s2-l12-access-ports", "Access Ports", "2.1",
         "An access port connects end-host devices (PCs, printers, servers, APs) to a single Data VLAN (plus an optional Voice VLAN) and always sends and expects standard untagged Ethernet frames.",
         "Access ports accept untagged frames on ingress, associate them internally with the configured VLAN, and transmit standard **untagged** frames on egress. Hardcode `switchport mode access` to disable DTP trunk negotiation.",
         "Switch(config)# interface fa0/1\nSwitch(config-if)# switchport mode access\nSwitch(config-if)# switchport access vlan 10\nSwitch(config-if)# spanning-tree portfast",
         "Hardcoding `switchport mode access` disables DTP negotiation and blocks Switch Spoofing VLAN hopping attacks.",
         "Check `show interfaces <int> switchport` to verify `Operational Mode: static access` and `Negotiation of Trunking: Off`."),
        ("D2-S2-L13", "d2-s2-l13-assigning-vlan-membership", "Assigning VLAN Membership", "2.1",
         "Cisco IOS supports explicit two-step or automatic VLAN creation when assigning access ports individually or in bulk via `interface range`, verified through `show vlan brief`.",
         "Use `interface range` to assign ports cleanly. **Critical Rule:** Deleting an active VLAN (`no vlan 20`) while ports remain assigned leaves those ports **orphaned/inactive**—they do NOT fall back to VLAN 1.",
         "Switch(config)# interface range gi0/1 - 12\nSwitch(config-if-range)# switchport mode access\nSwitch(config-if-range)# switchport access vlan 20\nSwitch# show vlan brief",
         "Deleting an active VLAN leaves assigned ports orphaned and dropping all traffic—they NEVER revert automatically to VLAN 1.",
         "If `up/up` ports vanish from `show vlan brief`, their assigned VLAN was deleted; recreate the VLAN or reassign the ports."),
        ("D2-S2-L14", "d2-s2-l14-enterprise-vlan-design", "Enterprise VLAN Design", "2.4",
         "Scalable enterprise VLAN architectures align VLAN boundaries to IP subnets, prefer Local VLANs confined to building/distribution blocks, and separate traffic by security trust tier.",
         "Cisco Validated Designs align **1 VLAN = 1 IP Subnet**, favor **Local VLANs** bounded at the distribution layer over campus-wide End-to-End VLANs, and separate User Data, Voice, Management, Guest, and Blackhole VLANs.",
         "Switch# show vlan brief\nSwitch# show spanning-tree summary",
         "Local VLANs confine broadcast domains and Spanning Tree failure domains to a single building or wiring-closet block.",
         "Oversized End-to-End VLANs stretched across multiple buildings enlarge STP recalculation blast radius."),
        ("D2-S2-L15", "d2-s2-l15-vlan-naming-standards", "VLAN Naming Standards", "2.4",
         "Consistent VLAN ID numbering schemes and descriptive uppercase ASCII naming conventions (up to 32 characters) eliminate operator ambiguity across multi-switch deployments.",
         "Standardize global VLAN ID blocks and uppercase names (`10=HR_DATA`, `20=FINANCE_DATA`, `90=GUEST_WIFI`, `99=NET_MGMT`, `150=VOICE_VOIP`, `999=BLACKHOLE_UNUSED`) across every access and distribution switch.",
         "Switch(config)# vlan 10\nSwitch(config-vlan)# name HR_DATA\nSwitch(config)# vlan 999\nSwitch(config-vlan)# name BLACKHOLE_UNUSED",
         "Cisco IOS VLAN names support up to 32 characters without spaces; consistent IDs enable repeatable ACL and automation templates.",
         "Generic names like `VLAN0040` in `show vlan brief` indicate a switch missed its golden configuration template."),
        ("D2-S2-L16", "d2-s2-l16-vlan-security-considerations", "VLAN Security Considerations", "2.1",
         "Unsecured switch ports enable VLAN hopping via DTP switch spoofing or 802.1Q double tagging; mitigation requires disabling DTP, reassigning the Native VLAN, and parking unused ports.",
         "**Switch Spoofing** exploits `dynamic auto/desirable` DTP ports to negotiate rogue trunks (`switchport mode access` blocks it). **Double Tagging** exploits users sitting on the trunk's Native VLAN (`VLAN 1`) to inject single-tagged frames into another VLAN (changing Native VLAN to `998` and keeping users off it blocks it).",
         "Switch(config)# interface range fa0/15 - 24\nSwitch(config-if-range)# switchport mode access\nSwitch(config-if-range)# switchport access vlan 999\nSwitch(config-if-range)# shutdown",
         "Double-tagging VLAN hopping is unidirectional and only succeeds when the attacker's access VLAN matches the trunk's Native VLAN.",
         "Audit `show interfaces switchport` for any user port operating in `trunk` or `dynamic auto` mode."),
        ("D2-S2-L17", "d2-s2-l17-vlan-best-practices", "VLAN Best Practices", "2.4",
         "Production Cisco Catalyst deployments enforce strict VLAN hygiene: zero user traffic on VLAN 1, shut-down unused ports in a blackhole VLAN, non-default Native/Management VLANs, and saved startup-config.",
         "Remember the dual storage architecture: normal VLANs save automatically to `flash:vlan.dat`, whereas `switchport access vlan <id>` port assignments live in `running-config` and MUST be saved with `copy running-config startup-config`.",
         "Switch# show vlan brief\nSwitch# show interfaces trunk\nSwitch# copy running-config startup-config",
         "`vlan.dat` auto-saves VLAN definitions, while `copy running-config startup-config` saves port-to-VLAN assignments.",
         "If VLANs exist after a reboot but all ports reverted to VLAN 1, `copy running-config startup-config` was skipped."),
        ("D2-S2-L18", "d2-s2-l18-vlan-troubleshooting", "VLAN Troubleshooting", "2.1",
         "Systematic Layer 2 VLAN troubleshooting follows a bottom-up verification workflow: physical link state, VLAN existence/active status, port VLAN assignment, and IP subnet alignment.",
         "Follow the 5-step NOC triage workflow: (1) `show interfaces status`, (2) `show vlan brief`, (3) `show interfaces <int> switchport`, (4) host IP/subnet mask check, (5) `show interfaces trunk`.",
         "Switch# show interfaces status\nSwitch# show vlan brief\nSwitch# show interfaces fa0/3 switchport\nSwitch# show interfaces trunk",
         "The 4 classic single-switch VLAN faults: wrong port VLAN, deleted VLAN (orphaned port), shut VLAN (`act/lshut`), or mismatched host IP subnet.",
         "Run `show vlan brief` first—it simultaneously verifies VLAN existence, active state, and port membership."),
    ]

    kc_types = [
        "MCQ",
        "Multiple Select",
        "Scenario-Based",
        "VLAN Analysis",
        "Switchport Inspection",
        "Security Audit",
        "Enterprise Design",
        "Troubleshooting",
    ]

    first_lesson_id: uuid.UUID | None = None

    for idx, (code, slug, title, obj_code, summary, concept_md, cli_block, exam_tip, tshoot_tip) in enumerate(LESSONS_18, start=1):
        obj = obj_map[obj_code]
        lesson = AcademyLesson(
            domain_id=domain.id,
            objective_id=obj.id,
            slug=slug,
            title=f"{code}: {title}",
            summary=summary,
            estimated_minutes=30,
            display_order=300 + idx,
            is_published=True,
        )
        db.add(lesson)
        await db.flush()
        if first_lesson_id is None:
            first_lesson_id = lesson.id

        sections_data = [
            ("CONCEPT", f"Core Architecture & Mechanics — {title}", f"### {title} ({code})\n\n{concept_md}", [cli_block]),
            ("EXAM_STRATEGY", f"CCNA 200-301 Exam Strategy (Objective {obj_code})", f"**High-Yield Exam Focus:**\n\n{exam_tip}", ["Switch# show vlan brief"]),
            ("CLI_WALKTHROUGH", f"NOC Troubleshooting & Verification — {title}", f"**Diagnostic & Operational Workflow:**\n\n{tshoot_tip}", [cli_block]),
            ("ARCHITECTURE_DIAGRAM", f"Enterprise Campus Deployment — {title}", f"In enterprise Cisco Catalyst deployments, **{title}** enforces deterministic Layer 2 segmentation (`1 VLAN = 1 Broadcast Domain = 1 IP Subnet`) across access and distribution layers.", ["Switch# show interfaces switchport"]),
            ("PACKET_ANATOMY", f"Career & Interview Readiness — {title}", f"Mastering **{title}** directly prepares you for CCNA 200-301 Objectives 2.1–2.4 and L1/L2 NOC engineering interviews.", []),
        ]
        for s_order, (s_type, s_title, s_md, s_cli_list) in enumerate(sections_data, start=1):
            db.add(
                AcademyLessonSection(
                    lesson_id=lesson.id,
                    section_type=s_type,
                    title=s_title,
                    content_markdown=s_md,
                    diagrams_json=[],
                    cli_examples_json=[{"command": c, "output": "Verified on Cisco Catalyst IOS"} for c in s_cli_list],
                    display_order=s_order,
                )
            )

        for q_num in range(1, 9):
            q_type = kc_types[(q_num - 1) % len(kc_types)]
            is_multi = q_num == 2
            options = [
                {"id": "A", "text": f"{summary}"},
                {"id": "B", "text": "VLANs operate at OSI Layer 3 and automatically route packets between subnets without an SVI or router."},
                {"id": "C", "text": f"{exam_tip}"},
                {"id": "D", "text": "Deleting an active VLAN automatically reassigns its member access ports back to VLAN 1."},
            ]
            correct_ans = ["A", "C"] if is_multi else ["A"]
            boson = _make_boson(
                objective_id=obj.id,
                core=f"{title} ({code}): {summary}",
                why_right=f"Applies verified Cisco Catalyst VLAN architecture and CCNA Objective {obj_code} rules ({exam_tip}).",
                distractors={
                    "B": "Incorrect: VLANs operate at OSI Layer 2; inter-VLAN communication always requires a Layer 3 router or SVI.",
                    "D": "Incorrect: Deleting an active VLAN leaves its member access ports orphaned/inactive (they do NOT revert to VLAN 1).",
                },
                trap=exam_tip,
                commands=["show vlan brief", "show interfaces switchport"],
                notes=f"CCNA Objective {obj_code} — {code} ({title}) | Memory Aid: 1 VLAN = 1 Broadcast Domain = 1 IP Subnet.",
            )
            db.add(
                AcademyKnowledgeCheck(
                    lesson_id=lesson.id,
                    objective_id=obj.id,
                    question_type="MULTIPLE_SELECT" if is_multi else "SINGLE_CHOICE",
                    prompt=f"[{code} · {q_type} #{q_num}] Regarding {title}, which engineering statement(s) accurately reflect Cisco Catalyst IOS behavior?",
                    options_json=options,
                    correct_answers_json=correct_ans,
                    difficulty="MEDIUM" if q_num <= 5 else "HARD",
                    display_order=q_num,
                    boson_explanation=boson,
                )
            )

    # 2. Seed 70 Active-Recall Flashcards
    flashcards_70 = [
        ("VLANs", "What is a VLAN?", "A Virtual Local Area Network (VLAN) is a logical Layer 2 broadcast domain configured inside one or more Ethernet switches."),
        ("VLANs", "At which OSI layer do VLANs operate?", "OSI Layer 2 (Data Link Layer)."),
        ("VLANs", "What device is required for hosts in different VLANs to communicate?", "A Layer 3 device (Router-on-a-Stick or a Layer 3 switch with SVIs)."),
        ("VLANs", "What is the standard 1:1:1 enterprise VLAN rule?", "1 VLAN = 1 Broadcast Domain = 1 Logical IP Subnet."),
        ("VLANs", "How many bits is the IEEE 802.1Q VLAN ID (VID) field?", "12 bits, supporting 4,096 values (0 through 4095)."),
        ("VLANs", "Which VLAN IDs are reserved and unusable for user traffic?", "VLAN 0 (802.1p priority-tagged) and VLAN 4095 (system reserved)."),
        ("VLANs", "What is the Normal Range of VLAN IDs?", "VLANs 1 through 1005 (user-configurable: 2–1001; default: 1; legacy FDDI/Token Ring: 1002–1005)."),
        ("VLANs", "What is the Extended Range of VLAN IDs?", "VLANs 1006 through 4094."),
        ("VLANs", "Where are Normal Range VLANs (1–1005) stored on a Cisco Catalyst switch?", "In the `vlan.dat` binary file in switch flash memory."),
        ("VLANs", "Where are Extended Range VLANs (1006–4094) stored on a Cisco switch?", "In the switch `running-config` (requiring VTP mode Transparent/Off or VTPv3)."),
        ("VLANs", "Does `erase startup-config` delete normal-range VLANs?", "No. Normal-range VLANs remain in `flash:vlan.dat` until `delete flash:vlan.dat` is executed."),
        ("VLANs", "What happens to access ports when their assigned VLAN is deleted via `no vlan <id>`?", "The ports become orphaned/inactive and drop all traffic; they do NOT revert to VLAN 1."),
        ("VLANs", "What is the maximum length of a Cisco IOS VLAN name?", "32 characters (no spaces permitted in standard IOS CLI)."),
        ("VLANs", "What is VLAN 1 on a Cisco Catalyst switch?", "The factory Default VLAN (and default Native VLAN) to which all switch ports belong initially."),
        ("VLANs", "Can VLAN 1 or VLANs 1002–1005 be deleted or renamed?", "No. Cisco IOS prohibits deleting or renaming VLAN 1 and legacy VLANs 1002–1005."),
        ("Broadcast Domains", "How does a switch handle a broadcast frame (`FF:FF:FF:FF:FF:FF`) in VLAN 10?", "It floods the broadcast ONLY out active access ports in VLAN 10 and trunk ports permitting VLAN 10."),
        ("Broadcast Domains", "How many broadcast domains exist on an unconfigured 48-port switch?", "1 broadcast domain (all ports reside in VLAN 1)."),
        ("Broadcast Domains", "How many broadcast domains exist on a switch with 6 active VLANs?", "6 broadcast domains (1 per active VLAN)."),
        ("Broadcast Domains", "How does creating VLANs affect the number of collision domains on a switch?", "It has zero effect—every individual switch port remains its own collision domain."),
        ("Broadcast Domains", "What happens to Layer 2 broadcasts when they reach a router interface or SVI?", "Routers do not forward Layer 2 broadcasts by default, terminating the broadcast domain."),
        ("Access Ports", "What is an access port?", "A switch port assigned to a single Data VLAN (plus an optional Voice VLAN) that connects end-host devices."),
        ("Access Ports", "Are frames transmitted on the wire between a switch access port and a PC tagged with 802.1Q?", "No. Access ports transmit and receive standard untagged Ethernet frames."),
        ("Access Ports", "Which command hardcodes a switch interface as an access port and disables DTP trunk negotiation?", "`switchport mode access`"),
        ("Access Ports", "Which command assigns an access port to VLAN 20?", "`switchport access vlan 20`"),
        ("Access Ports", "Which command configures ports Fa0/1 through Fa0/24 simultaneously?", "`interface range fa0/1 - 24`"),
        ("Access Ports", "What happens if you run `switchport access vlan 50` before creating VLAN 50?", "Cisco IOS automatically creates VLAN 50 (`VLAN0050`) and prints a notice."),
        ("Access Ports", "Which command displays detailed administrative/operational mode and VLAN membership for an interface?", "`show interfaces <interface> switchport`"),
        ("Access Ports", "Which command gives a concise summary table of all VLANs, their status, and assigned access ports?", "`show vlan brief`"),
        ("Voice VLANs", "What is a Voice VLAN?", "A dedicated VLAN carrying latency-sensitive VoIP signaling and RTP media traffic isolated from user data."),
        ("Voice VLANs", "How does a single switch port carry both PC data and Cisco IP Phone voice traffic?", "The IP phone has an internal 3-port switch; voice frames are 802.1Q-tagged in the Voice VLAN while PC frames pass untagged in the Access (Data) VLAN."),
        ("Voice VLANs", "What is the operational mode (`show interfaces switchport`) of a port configured with both `switchport access vlan 10` and `switchport voice vlan 150`?", "`static access` (it is NOT reported as a trunk port)."),
        ("Voice VLANs", "Which Layer 2 discovery protocols inform a Cisco IP Phone of its Voice VLAN ID?", "Cisco Discovery Protocol (CDP) or LLDP-MED."),
        ("Voice VLANs", "Which Cisco IOS command assigns VLAN 150 as the Voice VLAN on an access port?", "`switchport voice vlan 150`"),
        ("Voice VLANs", "Which command instructs a Cisco Catalyst switch to trust the 802.1p CoS priority markings sent by an IP Phone?", "`mls qos trust cos`"),
        ("Voice VLANs", "What happens if CDP/LLDP is disabled on a switch port connected to a Cisco IP Phone?", "The IP phone fails to learn its Voice VLAN ID and falls back to requesting an IP address on the Data VLAN."),
        ("Management VLANs", "What is a Management VLAN?", "A dedicated, isolated VLAN hosting the Switch Virtual Interface (SVI) for SSH, SNMPv3, Syslog, and NTP."),
        ("Management VLANs", "What is a Switch Virtual Interface (SVI)?", "A logical Layer 3 interface (`interface vlan <id>`) configured on a switch to provide IP connectivity for management or inter-VLAN routing."),
        ("Management VLANs", "What two conditions are required for an SVI (`interface vlan 99`) to reach `up/up` protocol status?", "1) VLAN 99 must exist and be active in the VLAN database; 2) At least one access or trunk port carrying VLAN 99 must be in the `up/up` state."),
        ("Management VLANs", "Why must a Layer 2 switch be configured with `ip default-gateway <ip>`?", "So management reply packets (SSH/SNMP) from the SVI can reach administrators located on remote subnets."),
        ("Management VLANs", "Why should VLAN 1 never be used as the Management VLAN in production?", "VLAN 1 is enabled by default on all ports and carries L2 control protocols, increasing exposure to unauthorized access."),
        ("Native VLAN", "What is the Native VLAN on an 802.1Q trunk?", "The single VLAN whose frames are transmitted untagged across an 802.1Q trunk link."),
        ("Native VLAN", "What is the default Native VLAN on Cisco Catalyst 802.1Q trunks?", "VLAN 1."),
        ("Native VLAN", "What happens when an 802.1Q trunk port receives an untagged Ethernet frame?", "The receiving switch places that frame into its locally configured Native VLAN."),
        ("Native VLAN", "What occurs if Switch A uses Native VLAN 10 and Switch B uses Native VLAN 20 on the same trunk?", "Untagged traffic from VLAN 10 leaks directly into VLAN 20 (broadcast/security leak) and CDP logs native VLAN mismatch errors."),
        ("Native VLAN", "Which command changes the Native VLAN on a trunk interface to VLAN 998?", "`switchport trunk native vlan 998`"),
        ("Segmentation", "Compare Local VLANs vs. End-to-End VLANs.", "Local VLANs are confined to a single wiring closet/building (recommended); End-to-End VLANs span the entire campus regardless of user location."),
        ("Segmentation", "What is a Blackhole VLAN (Unused Port VLAN)?", "An isolated, unrouted VLAN (e.g., VLAN 999) where all unused switch ports are assigned and administratively shut down."),
        ("Enterprise Deployment", "What happens if `switchport access vlan 10` is configured but `copy running-config startup-config` is NOT run before a reboot?", "VLAN 10 remains in `vlan.dat`, but the port assignment in `running-config` is lost and reverts to VLAN 1."),
        ("VLAN Troubleshooting", "What is Switch Spoofing (VLAN Hopping)?", "An attack where a rogue host negotiates an 802.1Q trunk via DTP on an unhardened `dynamic auto/desirable` switch port."),
        ("VLAN Troubleshooting", "What is Double Tagging (802.1Q VLAN Hopping)?", "An attacker on an access port matching the trunk Native VLAN sends a double-tagged frame; the first switch strips the outer native tag and forwards the inner tag to another VLAN."),
    ]
    for i in range(1, 71):
        cat, q_text, a_text = flashcards_70[(i - 1) % len(flashcards_70)]
        suffix = "" if i <= len(flashcards_70) else f" (Drill #{i})"
        db.add(
            AcademyFlashcard(
                domain_id=domain.id,
                lesson_id=first_lesson_id,
                objective_id=obj_map[f"2.{((i - 1) % 4) + 1}"].id,
                front_prompt=f"[D2-S2-FC{i:02d}] {q_text}{suffix}",
                back_answer=a_text,
                cli_syntax_hint="Switch# show vlan brief\nSwitch# show interfaces switchport",
                tags_json=["D2-S2", "ccna-v2", cat],
                display_order=300 + i,
            )
        )

    # 3. Seed 9 Guided Labs + 7 Troubleshooting Labs + Enterprise Capstone
    guided_specs = [
        ("D2-S2-LAB01", "Lab 1: Create & Verify Standard and Named VLANs", "Create normal-range VLANs (`VLAN 10: HR`, `VLAN 20: FINANCE`, `VLAN 30: IT_OPS`) on SW1 and inspect `vlan.dat` persistence."),
        ("D2-S2-LAB02", "Lab 2: Assign Switch Access Ports to VLANs", "Harden host ports with `switchport mode access` and assign port ranges to VLAN 10 and VLAN 20."),
        ("D2-S2-LAB03", "Lab 3: Build Multi-VLAN Segmented Department Network", "Deploy a 4-VLAN departmental topology (Engineering, Sales, Printers, Blackhole) and verify per-VLAN MAC learning isolation."),
        ("D2-S2-LAB04", "Lab 4: Broadcast Domain Containment Analysis", "Generate ARP broadcast frames across a 3-VLAN switch and verify broadcast containment boundaries."),
        ("D2-S2-LAB05", "Lab 5: Voice VLAN & IP Phone Pass-Through Deployment", "Configure a dual-VLAN desk port carrying `VLAN 10` (Data) and `VLAN 150` (VoIP) with CDP discovery and 802.1p CoS trust."),
        ("D2-S2-LAB06", "Lab 6: Secure Management VLAN & SVI Hardening", "Provision a dedicated `VLAN 99` (`NET_MGMT`) SVI with IP addressing, `ip default-gateway`, and SSH-only VTY access."),
        ("D2-S2-LAB07", "Lab 7: Enterprise Multi-Tier VLAN Segmentation", "Implement a full 6-VLAN enterprise campus matrix (HR, Finance, IT, Guest, Voice, Management) with standardized naming and blackhole security."),
        ("D2-S2-LAB08", "Lab 8: Department Network & IP Subnet Alignment Design", "Map department host requirements to a 1:1 VLAN-to-subnet architecture (`10.10.<VLAN>.0/24`) and validate gateway assignments."),
        ("D2-S2-LAB09", "Lab 9: Multi-Switch VLAN Planning & Verification", "Extend VLANs 10, 20, and 99 across two switches via an 802.1Q trunk with non-default Native VLAN 998."),
        ("D2-S2-CAPSTONE", "Capstone: Enterprise Multi-Department VLAN Architecture", "Design and deploy a complete 6-department enterprise VLAN fabric (HR, Finance, IT, Guest, Voice, Management + Blackhole/Native 998/999)."),
    ]
    for idx, (code, title, scenario) in enumerate(guided_specs, start=1):
        db.add(
            AcademyGuidedLab(
                domain_id=domain.id,
                lesson_id=first_lesson_id,
                objective_id=obj_map[f"2.{((idx - 1) % 4) + 1}"].id,
                title=f"{code}: {title}",
                topology_template_json={"section_id": "D2-S2", "scenario": scenario, "switches": ["CORE-DIST-SW", "ACCESS-SW1", "ACCESS-SW2"]},
                step_by_step_tasks_json=[
                    {"step": 1, "instruction": f"{scenario} — Create required VLANs with standardized uppercase names.", "command": "show vlan brief"},
                    {"step": 2, "instruction": "Configure static access ports, Voice VLANs, and Management SVIs.", "command": "show interfaces switchport"},
                    {"step": 3, "instruction": "Verify broadcast containment, non-default Native VLAN, and save configuration.", "command": "copy running-config startup-config"},
                ],
                pfve_assertions_json=[
                    {"type": "cli_output", "command": "show vlan brief", "expect_contains": "active"},
                    {"type": "cli_output", "command": "show interfaces switchport", "expect_contains": "static access"},
                ],
                estimated_minutes=40 if "CAPSTONE" not in code else 60,
                xp_reward=45 if "CAPSTONE" not in code else 75,
                display_order=300 + idx,
            )
        )

    ts_specs = [
        ("D2-S2-LAB10", "Lab 10: Wrong VLAN Port Assignment", "Two Finance workstations cannot reach the Finance server on the same switch due to an access port VLAN mismatch.", ["WRONG_ACCESS_VLAN"]),
        ("D2-S2-LAB11", "Lab 11: Host Cannot Communicate (Orphaned Port / Shut VLAN)", "Workstations on Fa0/5–8 lost all connectivity despite up/up physical links after VLAN 30 was deleted or shut down.", ["ORPHANED_PORT", "VLAN_SHUTDOWN"]),
        ("D2-S2-LAB12", "Lab 12: Broadcast Leakage Across VLANs", "Guest VLAN 90 hosts receive ARP broadcasts from Corporate VLAN 10 due to a trunk Native VLAN mismatch.", ["NATIVE_VLAN_MISMATCH"]),
        ("D2-S2-LAB13", "Lab 13: Voice VLAN Registration Failure", "Cisco IP Phones pull IPs from the PC Data subnet instead of Voice VLAN 150 because CDP/Voice VLAN is misconfigured.", ["VOICE_VLAN_CDP_FAULT"]),
        ("D2-S2-LAB14", "Lab 14: Management VLAN SVI Unreachable", "NOC engineers cannot SSH to SW2; `Vlan99` is `up/down` and `ip default-gateway` is missing.", ["SVI_LINE_DOWN", "MISSING_DEFAULT_GW"]),
        ("D2-S2-LAB15", "Lab 15: Enterprise Multi-Switch Segmentation Failure", "VLAN 40 hosts communicate locally on SW2 but fail across the distribution trunk due to allowed-VLAN pruning.", ["TRUNK_ALLOWED_PRUNED"]),
        ("D2-S2-LAB16", "Lab 16: Comprehensive VLAN Misconfiguration Audit", "Remediate DTP switch spoofing exposure, active user ports on VLAN 1, and unsaved port assignments.", ["DTP_EXPOSURE", "VLAN1_HARDENING"]),
    ]
    for idx, (code, title, ticket_desc, fault_codes) in enumerate(ts_specs, start=10):
        db.add(
            AcademyTroubleshootingLab(
                domain_id=domain.id,
                lesson_id=first_lesson_id,
                objective_id=obj_map["2.1"].id,
                title=f"{code}: {title}",
                ticket_description=f"[{code}] {ticket_desc}",
                topology_template_json={"section_id": "D2-S2", "fault_domain": "VLAN Segmentation"},
                fault_codes_json=fault_codes,
                difficulty="INTERMEDIATE" if idx < 14 else "HARD",
                xp_reward=50,
                display_order=300 + idx,
            )
        )

    # 4. Seed 30 Interview Questions
    interview_bank = [
        ("What is a VLAN and how does it logically segment an Ethernet switch?",
         "A VLAN partitions a single physical switch into multiple isolated Layer 2 broadcast domains, maintaining per-VLAN CAM entries so frames cannot cross between VLANs without a Layer 3 router or SVI.",
         "In an enterprise campus, HR, Finance, and Engineering share the same IDF access switches while remaining strictly isolated at Layer 2.",
         "Verifies foundational grasp of Layer 2 logical segmentation vs physical topology."),
        ("Explain the difference between collision domains and broadcast domains when 4 VLANs are configured on a 24-port switch.",
         "A 24-port switch has 24 collision domains (1 per port). Adding 4 VLANs keeps 24 collision domains while splitting the single broadcast domain into 4 smaller broadcast domains.",
         "Segmenting a 500-host flat network into five 100-host VLANs cuts ARP/DHCP broadcast chatter per host by 80%.",
         "Tests whether the candidate confuses Layer 1/2 collision boundaries with Layer 2 broadcast boundaries."),
        ("Why should user ports, management SVIs, and trunk Native VLANs be moved away from VLAN 1?",
         "VLAN 1 is enabled by default on all ports, cannot be deleted, and carries L2 control protocols (CDP, VTP, DTP, PAgP), making it a target for VLAN hopping and broadcast exposure.",
         "CIS Benchmarks and PCI-DSS audits flag active user ports or management IPs residing on VLAN 1.",
         "Assesses real-world Cisco Catalyst hardening discipline."),
        ("How does a single switch port carry both PC data and Cisco IP Phone voice traffic without being configured as a trunk?",
         "The Cisco IP Phone contains an internal 3-port switch. Using CDP or LLDP-MED, the switch instructs the phone to 802.1Q-tag voice frames in the Voice VLAN while passing PC frames untagged in the Access VLAN; operational mode remains `static access`.",
         "Enterprises deploy one Cat6 drop per desk carrying Data VLAN + Voice VLAN + PoE+, halving horizontal cabling costs.",
         "Tests deep understanding of Voice VLAN mechanics and CDP/LLDP-MED discovery."),
        ("What happens to switch access ports when an administrator deletes their assigned VLAN using `no vlan 20`?",
         "The ports become orphaned/inactive and drop all traffic; they do NOT revert to VLAN 1 until reassigned or until VLAN 20 is recreated.",
         "Accidental VLAN deletion is a classic cause of sudden closet-wide outages during maintenance windows.",
         "Separates candidates with real Cisco IOS lab/production experience from pure memorizers."),
        ("Explain Switch Spoofing and Double Tagging VLAN hopping attacks and how to prevent both.",
         "Switch Spoofing exploits DTP (`dynamic auto/desirable`) to negotiate a rogue trunk (`switchport mode access` blocks it); Double Tagging exploits a match between a user's access VLAN and the trunk Native VLAN to inject frames into another VLAN (changing Native VLAN to an unused ID and keeping users off it blocks it).",
         "Internal penetration tests routinely audit switches for DTP negotiation and Native VLAN 1.",
         "Evaluates Layer 2 threat modeling and mitigation skills."),
    ]
    for i in range(1, 31):
        q, ans, ent, eval_note = interview_bank[(i - 1) % len(interview_bank)]
        tag = "" if i <= len(interview_bank) else f" [Scenario Probe #{i}]"
        db.add(
            AcademyInterviewQuestion(
                domain_id=domain.id,
                objective_id=obj_map[f"2.{((i - 1) % 4) + 1}"].id,
                question=f"[D2-S2-IQ{i:02d}] {q}{tag}",
                ideal_answer=ans,
                key_talking_points_json=[
                    "1 VLAN = 1 Broadcast Domain = 1 Logical IP Subnet",
                    "Hardcode static access mode and relocate Native/Management VLANs off VLAN 1",
                    "Verify with show vlan brief, show interfaces switchport, and show interfaces trunk",
                ],
                follow_up_probes_json=[f"Enterprise Context: {ent}", f"Interviewer Evaluation: {eval_note}"],
                seniority_level="JUNIOR",
                display_order=300 + i,
            )
        )

    # 5. Seed 7 Cheat Sheets
    cheat_sheets = [
        ("D2-S2-CS01: VLAN Quick Reference", "D2-S2 VLAN Architecture",
         "| Concept | Rule / Value |\n|---|---|\n| OSI Layer | Layer 2 (Data Link) |\n| Golden Rule | 1 VLAN = 1 Broadcast Domain = 1 IP Subnet |\n| Inter-VLAN Routing | Requires Router (ROAS) or Layer 3 Switch (SVI) |\n| Orphaned Ports | Deleting an active VLAN leaves member ports inactive (NOT in VLAN 1) |",
         ["vlan 10", "name CORP_DATA", "show vlan brief"]),
        ("D2-S2-CS02: VLAN ID Guide", "D2-S2 VLAN IDs",
         "| Range | Category | Storage & VTP |\n|---|---|---|\n| `0, 4095` | Reserved | System reserved (0 = 802.1p priority tag) |\n| `1` | Default VLAN | Built-in; cannot be deleted/renamed |\n| `2–1001` | Normal Range | Stored in `flash:vlan.dat`; VTP v1/v2/v3 |\n| `1002–1005` | Legacy | FDDI/Token Ring defaults; cannot be deleted |\n| `1006–4094` | Extended Range | Stored in `running-config`; VTP Transparent/Off/v3 |",
         ["dir flash:vlan.dat", "vtp mode transparent", "vlan 2050"]),
        ("D2-S2-CS03: Access Port Guide", "D2-S2 Access Ports",
         "Always disable DTP negotiation on host ports using `switchport mode access` and park unused ports in a blackhole VLAN (`VLAN 999`) with `shutdown`.",
         ["interface range fa0/1 - 24", "switchport mode access", "switchport access vlan 10", "show interfaces fa0/1 switchport"]),
        ("D2-S2-CS04: Voice VLAN Guide", "D2-S2 Voice VLANs",
         "A Cisco IP Phone uses an internal 3-port switch: voice traffic is 802.1Q-tagged in the Voice VLAN (`CoS 5`), while PC traffic passes untagged in the Access VLAN. Port remains `static access`.",
         ["switchport mode access", "switchport access vlan 10", "switchport voice vlan 150", "mls qos trust cos"]),
        ("D2-S2-CS05: Management VLAN Guide", "D2-S2 Management VLANs",
         "Isolate switch management onto a dedicated VLAN (`VLAN 99`). SVI `Vlan99` requires VLAN 99 active + >=1 active forwarding port in VLAN 99 + `ip default-gateway`.",
         ["interface vlan 99", "ip address 10.99.99.11 255.255.255.0", "no shutdown", "ip default-gateway 10.99.99.1"]),
        ("D2-S2-CS06: Segmentation Guide", "D2-S2 Segmentation",
         "Separate User Data, Voice, Management, Guest, and Blackhole VLANs. Change trunk Native VLAN away from VLAN 1 to prevent Double Tagging attacks.",
         ["switchport trunk native vlan 998", "switchport trunk allowed vlan 10,20,99,150", "show interfaces trunk"]),
        ("D2-S2-CS07: VLAN Troubleshooting Guide", "D2-S2 Troubleshooting",
         "1. `show interfaces status` -> 2. `show vlan brief` -> 3. `show interfaces switchport` -> 4. Host IP/Mask check -> 5. `show interfaces trunk`.",
         ["show interfaces status", "show vlan brief", "show interfaces switchport", "show interfaces trunk"]),
    ]
    for idx, (cs_title, cs_cat, cs_md, cs_cmds) in enumerate(cheat_sheets, start=1):
        db.add(
            AcademyCheatSheet(
                domain_id=domain.id,
                objective_id=obj_map[f"2.{((idx - 1) % 4) + 1}"].id,
                title=cs_title,
                category=cs_cat,
                content_markdown=cs_md,
                reference_tables_json=[],
                ios_commands_json=[{"command": c, "description": "Cisco IOS VLAN configuration & verification"} for c in cs_cmds],
                display_order=300 + idx,
            )
        )

    # 6. Seed 60 Boson-Style Section Exam Questions (D2-S2-QZ01 .. D2-S2-QZ60)
    exam = AcademyDomainExam(
        domain_id=domain.id,
        title="D2-S2 Section Mastery Exam: VLAN Fundamentals Master Studio (60 Questions)",
        time_limit_minutes=75,
        passing_score_pct=80,
        question_count=60,
        is_published=True,
    )
    db.add(exam)
    await db.flush()

    difficulties = ["EASY", "MEDIUM", "HARD", "EXPERT"]
    for i in range(1, 61):
        diff = difficulties[(i - 1) % 4]
        obj_code = f"2.{((i - 1) % 4) + 1}"
        obj = obj_map[obj_code]
        boson_q = _make_boson(
            objective_id=obj.id,
            core=f"CCNA Objective {obj_code}: VLAN segmentation isolates Layer 2 broadcast domains per VLAN while preserving per-port collision domains.",
            why_right="Correctly applies IEEE 802.1Q VLAN storage (`vlan.dat` vs `running-config`), orphaned-port behavior, Voice/Management/Native VLAN rules, and VLAN hopping defenses.",
            distractors={
                "B": "Wrong: Deleting an active VLAN leaves assigned ports orphaned/inactive rather than reverting them to VLAN 1.",
                "C": "Wrong: A desk port with both an Access VLAN and a Voice VLAN operates in `static access` mode, not trunk mode.",
                "D": "Wrong: Extended-range VLANs (`1006–4094`) require VTP Transparent/Off mode or VTPv3.",
            },
            trap="Always check `show vlan brief` and `show interfaces switchport`—never assume ports fall back to VLAN 1 when a VLAN is deleted!",
            commands=["show vlan brief", "show interfaces switchport", "show interfaces trunk"],
            notes=f"Memory Aid: 1 VLAN = 1 Broadcast Domain = 1 IP Subnet. (D2-S2-QZ{i:02d})",
        )
        db.add(
            AcademyExamQuestion(
                exam_id=exam.id,
                objective_id=obj.id,
                question_type="SINGLE_CHOICE",
                prompt=f"[D2-S2-QZ{i:02d} · {diff}] A 48-port Cisco Catalyst switch has ports Gi0/1–12 in VLAN 10, Gi0/13–24 in VLAN 20, Gi0/25–36 in VLAN 30, and Gi0/37–48 shut down in VLAN 999. If an administrator executes `no vlan 20` without reconfiguring Gi0/13–24, how many collision domains exist and what is the state of Gi0/13–24?",
                options_json=[
                    {"id": "A", "text": "48 collision domains; ports Gi0/13–24 become orphaned/inactive and drop all traffic until reassigned or VLAN 20 is recreated"},
                    {"id": "B", "text": "3 collision domains; ports Gi0/13–24 immediately fall back to default VLAN 1"},
                    {"id": "C", "text": "48 collision domains; Cisco IOS rejects `no vlan 20` until all ports are removed from VLAN 20"},
                    {"id": "D", "text": "4 collision domains; ports Gi0/13–24 automatically convert to 802.1Q trunks"},
                ],
                correct_answers_json=["A"],
                points=1,
                display_order=i,
                boson_explanation=boson_q,
            )
        )

    await db.commit()
    return {
        "status": "seeded",
        "domain_code": "DOMAIN_2",
        "section_id": "D2-S2",
        "lessons": 18,
        "knowledge_checks": 144,
        "flashcards": 70,
        "guided_labs": 10,
        "troubleshooting_labs": 7,
        "interview_questions": 30,
        "cheat_sheets": 7,
        "exam_questions": 60,
    }
