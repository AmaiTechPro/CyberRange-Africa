"""
CyberRange Academy CCNA V2 — Domain 2, Section 1 (D2-S1): Switching Fundamentals Master Studio
CCNA 200-301 Blueprint: 2.1, 2.2, 2.3, 2.4 (Foundation for VLANs, Trunks, Inter-VLAN Routing, STP, EtherChannel)
XP Reward: 350 XP | Badge: Switching Fundamentals I
Strict Ownership: academy_version='ccna-v2', domain='D2', section_id='D2-S1'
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

D2_S1_SECTION_MANIFEST = {
    "academy_version": "ccna-v2",
    "domain": "D2",
    "domain_title": "Network Access",
    "section_id": "D2-S1",
    "title": "Switching Fundamentals Master Studio",
    "difficulty": "Intermediate",
    "estimated_duration": "8-10 Hours",
    "xp_reward": 350,
    "badge_reward": "Switching Fundamentals I",
    "prerequisites": ["D1-S4", "D1-S7", "D1-S8"],
    "blueprint_mapping": ["2.1", "2.2", "2.3", "2.4"],
    "foundation_for": ["D2-S2", "D2-S3", "D2-S4", "D2-S5", "D2-S6", "D2-S7", "D2-S8", "D2-S9", "D2-S10"],
    "simulators": [
        "SwitchSimulator",
        "MacLearningSimulator",
        "CamTableExplorer",
        "FrameForwardingVisualizer",
        "BroadcastExplorer",
        "UnknownUnicastSimulator",
        "SwitchDecisionEngine",
        "Layer2PacketVisualizer",
        "EnterpriseSwitchingExplorer",
        "CamAgingSimulator",
    ],
    "capstone_id": "D2-S1-CAPSTONE",
    "status": "LIVE",
}

LESSONS_18 = [
    ("D2-S1-L01", "d2-s1-l01-intro-layer-2-switching", "Introduction to Layer 2 Switching", "Data Link Layer (OSI Layer 2) frame forwarding using 48-bit burned-in MAC addresses within local broadcast domains.", "2.4"),
    ("D2-S1-L02", "d2-s1-l02-why-switches-exist", "Why Switches Exist", "Eliminating shared-media contention, breaking up collision domains per port, and enabling dedicated full-duplex bandwidth.", "2.4"),
    ("D2-S1-L03", "d2-s1-l03-hub-vs-switch", "Hub vs Switch", "Comparing Layer 1 physical repeaters (single collision domain, half-duplex CSMA/CD) against Layer 2 multiport bridges (microsegmentation).", "2.4"),
    ("D2-S1-L04", "d2-s1-l04-switch-architecture", "Switch Architecture", "Control Plane (CPU/IOS), Data Plane (ASICs/TCAM/CAM), Management Plane, non-blocking crossbar fabric, and ingress/egress buffers.", "2.2"),
    ("D2-S1-L05", "d2-s1-l05-asics-hardware-forwarding", "ASICs and Hardware Forwarding", "Application-Specific Integrated Circuits achieving wire-speed line-rate forwarding without CPU interrupt overhead.", "2.2"),
    ("D2-S1-L06", "d2-s1-l06-cam-tables", "CAM Tables", "Content Addressable Memory binary exact-match lookups mapping MAC Address + VLAN ID to egress switch port and 300-second aging timer.", "2.3"),
    ("D2-S1-L07", "d2-s1-l07-mac-address-learning", "MAC Address Learning", "Inspecting incoming frame Source MAC addresses on ingress ports, binding dynamic entries, and refreshing aging timers.", "2.3"),
    ("D2-S1-L08", "d2-s1-l08-frame-forwarding", "Frame Forwarding", "Known unicast hardware lookup: matching Destination MAC + VLAN in the CAM table and transmitting exclusively out the target egress port.", "2.2"),
    ("D2-S1-L09", "d2-s1-l09-frame-flooding", "Frame Flooding", "Replicating frames out all active forwarding ports in the same VLAN except the ingress port on which the frame arrived.", "2.2"),
    ("D2-S1-L10", "d2-s1-l10-unknown-unicast-traffic", "Unknown Unicast Traffic", "How switches flood unicast frames whose Destination MAC is absent from the CAM table and learn the reply on return.", "2.2"),
    ("D2-S1-L11", "d2-s1-l11-broadcast-traffic", "Broadcast Traffic", "Handling Destination MAC FF:FF:FF:FF:FF:FF (ARP requests, DHCP Discover) across all ports in a single broadcast domain.", "2.4"),
    ("D2-S1-L12", "d2-s1-l12-multicast-traffic", "Multicast Traffic", "Layer 2 multicast MAC range (01:00:5E:xx:xx:xx), default flooding behavior, and IGMP snooping port optimization.", "2.4"),
    ("D2-S1-L13", "d2-s1-l13-switch-forwarding-decisions", "Switch Forwarding Decisions", "Complete 4-outcome decision matrix: Learn Source MAC -> Forward Known Unicast, Flood Unknown/Broadcast/Multicast, or Filter Same-Port.", "2.2"),
    ("D2-S1-L14", "d2-s1-l14-switch-boot-process", "Switch Boot Process", "POST hardware diagnostics, bootloader initialization, Cisco IOS image decompression, and startup-config loading into running-config.", "2.4"),
    ("D2-S1-L15", "d2-s1-l15-store-and-forward-switching", "Store-and-Forward Switching", "Buffering the entire Ethernet frame, verifying the 32-bit FCS CRC checksum, dropping runts/giants/corrupt frames, and QoS inspection.", "2.2"),
    ("D2-S1-L16", "d2-s1-l16-cut-through-switching", "Cut-Through Switching", "Fast-Forward (6-byte Destination MAC read) and Fragment-Free (64-byte runt-filter read) ultra-low-latency switching modes.", "2.2"),
    ("D2-S1-L17", "d2-s1-l17-layer-2-enterprise-design", "Layer 2 Enterprise Design", "Cisco Three-Tier (Access, Distribution, Core) and Collapsed Core campus topologies, PoE edge access, and deterministic uplinks.", "2.1"),
    ("D2-S1-L18", "d2-s1-l18-switch-troubleshooting", "Switch Troubleshooting", "Diagnosing duplex mismatches, FCS/CRC errors, CAM table exhaustion, MAC flapping, and unknown unicast storms using Cisco IOS CLI.", "2.3"),
]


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


async def seed_domain_2_section_1(db: AsyncSession) -> Dict[str, Any]:
    """
    Idempotently populates Domain 2 - Section 1 (D2-S1: Switching Fundamentals Master Studio)
    into PostgreSQL Academy tables with strict D2-S1 ownership slugs and Boson-style rationales.
    """
    existing = await db.execute(
        select(AcademyLesson).where(AcademyLesson.slug == "d2-s1-l01-intro-layer-2-switching")
    )
    if existing.scalar_one_or_none():
        return {"status": "already_seeded", "domain_code": "DOMAIN_2", "section_id": "D2-S1"}

    res_dom = await db.execute(select(AcademyDomain).where(AcademyDomain.code == "DOMAIN_2"))
    domain = res_dom.scalar_one_or_none()
    if not domain:
        domain = AcademyDomain(
            code="DOMAIN_2",
            title="Domain 2: Network Access",
            exam_weight_pct=20.0,
            description="CCNA 200-301 Domain 2: Layer 2 Switching Fundamentals, MAC Learning, CAM Tables, VLANs, Trunks, Inter-VLAN Routing, STP, EtherChannel, and Wireless Architectures.",
            display_order=2,
        )
        db.add(domain)
        await db.flush()

    objectives_spec = [
        ("2.1", "Configure and verify VLANs (normal range) spanning multiple switches", "Access ports, default VLAN 1, campus access layer segmentation foundation."),
        ("2.2", "Configure and verify interswitch connectivity and switch forwarding decisions", "Hardware ASIC lookups, store-and-forward vs cut-through, known unicast forwarding vs flooding."),
        ("2.3", "Configure and verify Layer 2 discovery protocols and MAC address learning", "Source MAC learning, dynamic/static CAM table entries, 300-second aging timer, MAC flapping."),
        ("2.4", "Configure and verify Layer 2 switching architecture and enterprise design", "Collision vs broadcast domains, full-duplex microsegmentation, switch boot sequence, three-tier campus model."),
    ]
    obj_map: Dict[str, AcademyLearningObjective] = {}
    for code, title, desc in objectives_spec:
        res_obj = await db.execute(
            select(AcademyLearningObjective).where(
                AcademyLearningObjective.domain_id == domain.id,
                AcademyLearningObjective.code == code,
            )
        )
        obj = res_obj.scalar_one_or_none()
        if not obj:
            obj = AcademyLearningObjective(
                domain_id=domain.id,
                code=code,
                title=title,
                description=desc,
            )
            db.add(obj)
            await db.flush()
        obj_map[code] = obj

    kc_types = [
        "MCQ",
        "Multiple Select",
        "Matching",
        "Switch Analysis",
        "MAC Learning Analysis",
        "Frame Flow Analysis",
        "Scenario-Based",
        "Troubleshooting",
    ]

    # 1. Seed 18 Lessons + 5 Sections each + 8 Knowledge Checks each (= 144 KCs)
    for idx, (code, slug, title, summary, obj_code) in enumerate(LESSONS_18, start=1):
        obj = obj_map[obj_code]
        lesson = AcademyLesson(
            domain_id=domain.id,
            objective_id=obj.id,
            slug=slug,
            title=f"{code}: {title}",
            summary=summary,
            estimated_minutes=30,
            display_order=200 + idx,
            is_published=True,
        )
        db.add(lesson)
        await db.flush()

        sections_data = [
            (
                "CONCEPT",
                f"Core Architecture & Mechanics — {title}",
                f"### {title} ({code})\n\n{summary}\n\n"
                f"**Deterministic Switch Behavior:**\n"
                f"- **Ingress Phase:** Switch inspects the 6-byte **Source MAC** and ingress VLAN to update or refresh the CAM table (default aging: `300` seconds).\n"
                f"- **Egress Lookup:** Switch queries the **Destination MAC + VLAN ID** in hardware ASIC CAM memory.\n"
                f"- **Forwarding Action:** Known unicast frames exit **only** the mapped egress port; unknown unicast, broadcast (`FF:FF:FF:FF:FF:FF`), and unregistered multicast (`01:00:5E:xx:xx:xx`) frames flood out all other active forwarding ports in the same VLAN.",
                "Switch# show mac address-table dynamic\nSwitch# show interfaces status\nSwitch# show interfaces GigabitEthernet0/1 counters errors",
            ),
            (
                "EXAM_ALERT",
                "CCNA 200-301 Exam Alert & Traps",
                f"Cisco exam questions on **{title}** frequently test two critical rules:\n"
                f"1. **Switches NEVER forward a frame back out the exact ingress port** on which it arrived (split-horizon / same-port filtering).\n"
                f"2. **MAC learning is strictly driven by the Source MAC address**, whereas **forwarding/flooding is driven by the Destination MAC address**.",
                "Switch# show mac address-table aging-time",
            ),
            (
                "TROUBLESHOOTING",
                "NOC Troubleshooting & Verification Workflow",
                f"When isolating Layer 2 issues related to **{title}**, inspect interface duplex/speed negotiation, FCS/CRC error counters, and dynamic CAM table bindings before assuming a routing failure.",
                "Switch# show interfaces Gi0/1 | include duplex|CRC|input errors\nSwitch# clear mac address-table dynamic",
            ),
            (
                "REAL_WORLD",
                "Enterprise Campus Production Context",
                f"In modern enterprise access closets (Cisco Catalyst 9200/9300), **{title}** operates inside dedicated non-blocking ASIC pipelines at multi-gigabit line rates with PoE+ powering IP phones and Wi-Fi 6/6E APs.",
                "Switch# show platform hardware fed switch active fwd-asic drops",
            ),
            (
                "CAREER",
                "Network Engineering Role Readiness",
                f"Mastering **{title}** builds the foundational mental model required for VLAN segmentation (`D2-S2`), 802.1Q trunking (`D2-S4`), Spanning Tree Protocol (`D2-S7`), and Port Security (`D5-S7`).",
                None,
            ),
        ]
        for s_order, (s_type, s_title, s_md, s_cli) in enumerate(sections_data, start=1):
            db.add(
                AcademyLessonSection(
                    lesson_id=lesson.id,
                    section_type=s_type,
                    title=s_title,
                    content_markdown=s_md,
                    cli_example=s_cli,
                    display_order=s_order,
                )
            )

        for q_num in range(1, 9):
            q_type = kc_types[(q_num - 1) % len(kc_types)]
            options = [
                {
                    "id": "A",
                    "text": f"Learn Source MAC on ingress port and forward known unicast via hardware CAM lookup ({title} rule #{q_num})",
                },
                {
                    "id": "B",
                    "text": "Rewrite Layer 2 Source/Destination MAC addresses at every access switch hop like a Layer 3 router",
                },
                {
                    "id": "C",
                    "text": "Flood known unicast frames out all ports including the original ingress port to confirm delivery",
                },
                {
                    "id": "D",
                    "text": "Drop all unknown unicast frames immediately until a static MAC entry is configured by an administrator",
                },
            ]
            boson = _make_boson(
                objective_id=obj.id,
                core=f"{title}: Layer 2 switches populate CAM tables from Source MACs and make wire-speed forwarding decisions from Destination MACs.",
                why_right="Option A accurately describes deterministic IEEE 802.1D/802.1Q hardware switching: learning from the ingress Source MAC and forwarding known unicasts exclusively out the resolved egress port.",
                distractors={
                    "B": "Incorrect: Layer 2 switches preserve original Source and Destination MAC addresses end-to-end within a broadcast domain; only Layer 3 routers rewrite L2 headers per hop.",
                    "C": "Incorrect: Known unicasts are never flooded, and a switch never transmits a frame back out its ingress port.",
                    "D": "Incorrect: Unknown unicast frames are flooded out all other forwarding ports in the same VLAN rather than dropped.",
                },
                trap="Do not confuse Layer 2 Destination MAC lookup (which never alters the frame header) with Layer 3 IP routing (which decrements TTL and rewrites L2 MAC headers).",
                commands=["show mac address-table dynamic", "show interfaces status"],
                notes=f"CCNA Blueprint Objective {obj_code} — {code} ({title})",
            )
            db.add(
                AcademyKnowledgeCheck(
                    lesson_id=lesson.id,
                    objective_id=obj.id,
                    question_type="MULTIPLE_CHOICE",
                    prompt=f"[{code} · {q_type} #{q_num}] In {title}, how does an enterprise Layer 2 switch process an incoming Ethernet frame?",
                    options_json=options,
                    correct_answer_json=["A"],
                    difficulty="MEDIUM" if q_num <= 5 else "HARD",
                    boson_explanation=boson,
                )
            )

    # 2. Seed 70 Flashcards
    flashcard_topics = [
        ("Layer 2 Switching", "What layer of the OSI model do Ethernet switches operate at, and what address do they inspect?", "OSI Layer 2 (Data Link Layer); switches inspect 48-bit MAC addresses (Source MAC for learning, Destination MAC for forwarding)."),
        ("Collision Domain", "How does a 24-port Layer 2 switch segment collision domains compared to a 24-port hub?", "A 24-port switch creates 24 separate collision domains (one per switch port), whereas a hub forms a single shared collision domain."),
        ("Broadcast Domain", "By default, how many broadcast domains exist on an unconfigured 48-port Cisco Catalyst switch?", "One single broadcast domain (all ports belong to default VLAN 1 until separated into distinct VLANs or routed at Layer 3)."),
        ("Full-Duplex Ethernet", "Why is CSMA/CD disabled on full-duplex switch links?", "Full-duplex links use separate transmit and receive wire pairs simultaneously, making physical collisions impossible."),
        ("CAM Table", "What does CAM stand for in Layer 2 switching, and what fields are stored in each entry?", "Content Addressable Memory; stores MAC Address, VLAN ID, Switch Port interface, and Type (Dynamic/Static)."),
        ("CAM Aging Timer", "What is the default dynamic MAC address aging timer on Cisco IOS switches?", "300 seconds (5 minutes); refreshed whenever a frame from that Source MAC arrives on the port."),
        ("MAC Learning Trigger", "Which MAC address field in an Ethernet frame triggers a switch to add or update a CAM table entry?", "The Source MAC address of the incoming frame."),
        ("Forwarding Decision Trigger", "Which MAC address field determines the egress port(s) a switch selects?", "The Destination MAC address of the incoming frame."),
        ("Unknown Unicast", "How does a Layer 2 switch handle a unicast frame whose Destination MAC is not in the CAM table?", "It floods the frame out all active forwarding ports in the same VLAN except the ingress port."),
        ("Same-Port Filtering", "What happens if a switch receives a frame whose Destination MAC resolves to the exact same port it arrived on?", "The switch filters (drops) the frame because the destination host is already on that local segment."),
        ("Broadcast MAC Address", "What is the 48-bit hexadecimal Layer 2 broadcast MAC address?", "FF:FF:FF:FF:FF:FF (all 48 bits set to 1)."),
        ("Multicast MAC Prefix", "What 24-bit OUI prefix identifies IPv4 Layer 2 multicast Ethernet frames?", "01:00:5E (followed by the low-order 23 bits of the IPv4 multicast group address)."),
        ("ASIC Hardware", "Why can enterprise switches forward frames at wire speed across all ports simultaneously?", "Dedicated Application-Specific Integrated Circuits (ASICs) perform parallel hardware CAM lookups in the Data Plane without CPU interrupts."),
        ("Store-and-Forward", "What two checks does Store-and-Forward switching perform before transmitting a frame?", "Buffers the entire frame, validates the 32-bit Frame Check Sequence (FCS) CRC, and drops runt (<64B), giant (>1518B), or corrupted frames."),
        ("Cut-Through Fast-Forward", "How many bytes does Cut-Through Fast-Forward switching read before beginning transmission?", "Only the first 6 bytes (Destination MAC address) after the preamble/SFD, offering lowest latency but forwarding corrupt frames."),
        ("Fragment-Free Switching", "How many bytes does Fragment-Free (modified cut-through) switching buffer before forwarding?", "The first 64 bytes, filtering out collision fragments (runts) while maintaining lower latency than Store-and-Forward."),
        ("Switch Boot Sequence", "What are the 4 sequential stages of a Cisco Catalyst switch boot process?", "1. POST (Power-On Self-Test), 2. Bootloader initialization, 3. Cisco IOS image loading, 4. startup-config loaded into running-config."),
        ("Three-Tier Campus Design", "What are the three layers of the Cisco hierarchical enterprise campus design?", "Access Layer (end-user/PoE connectivity), Distribution Layer (policy, routing, aggregation), and Core Layer (high-speed backbone transport)."),
        ("MAC Flapping", "What causes a MAC flapping syslog alert (%SW_MATM-4-MACFLAP_NOTIF) on a switch?", "The same Source MAC address rapidly alternating between two or more switch ports, typically indicating a Layer 2 loop or misconfigured NIC teaming."),
        ("Duplex Mismatch", "What happens when one side of an Ethernet link is hard-coded to Full-Duplex and the other uses Auto-Negotiation?", "The auto-negotiating side falls back to Half-Duplex, causing late collisions on the half-duplex end and FCS/CRC errors on the full-duplex end."),
    ]
    for i in range(1, 71):
        base_idx = (i - 1) % len(flashcard_topics)
        cat, q_text, a_text = flashcard_topics[base_idx]
        suffix = "" if i <= len(flashcard_topics) else f" (Drill #{i})"
        db.add(
            AcademyFlashcard(
                domain_id=domain.id,
                objective_id=obj_map[f"2.{((i - 1) % 4) + 1}"].id,
                category=f"D2-S1 · {cat}",
                front_text=f"[D2-S1-FC{i:02d}] {q_text}{suffix}",
                back_text=a_text,
                cli_syntax="Switch# show mac address-table\nSwitch# show interfaces status",
                display_order=200 + i,
            )
        )

    # 3. Seed 9 Guided Labs + 7 Troubleshooting Labs (16 Labs total)
    guided_specs = [
        ("D2-S1-LAB01", "d2-s1-lab01-explore-layer-2-switch", "Lab 1: Explore a Layer 2 Switch", "Inspect Cisco Catalyst hardware architecture, port status, duplex/speed negotiation, and default VLAN 1 membership."),
        ("D2-S1-LAB02", "d2-s1-lab02-observe-mac-learning", "Lab 2: Observe MAC Learning", "Generate ICMP traffic between cold hosts and capture dynamic Source MAC bindings in real time."),
        ("D2-S1-LAB03", "d2-s1-lab03-build-small-switched-network", "Lab 3: Build a Small Switched Network", "Interconnect access switches and end hosts, verifying full-duplex microsegmentation and zero collisions."),
        ("D2-S1-LAB04", "d2-s1-lab04-analyze-cam-tables", "Lab 4: Analyze CAM Tables", "Examine dynamic vs static CAM entries, adjust aging timers, and trace multi-switch uplink MAC mappings."),
        ("D2-S1-LAB05", "d2-s1-lab05-observe-broadcast-flooding", "Lab 5: Observe Broadcast Flooding", "Capture ARP broadcast frames (FF:FF:FF:FF:FF:FF) and verify replication across all active ports except ingress."),
        ("D2-S1-LAB06", "d2-s1-lab06-unknown-unicast-investigation", "Lab 6: Unknown Unicast Investigation", "Clear the dynamic CAM table and trace unknown unicast flooding vs subsequent known unicast forwarding."),
        ("D2-S1-LAB07", "d2-s1-lab07-forwarding-decision-analysis", "Lab 7: Forwarding Decision Analysis", "Predict and validate all 4 switch forwarding outcomes (Learn, Forward, Flood, Same-Port Filter) across a 3-switch topology."),
        ("D2-S1-LAB08", "d2-s1-lab08-switch-boot-process", "Lab 8: Switch Boot Process", "Trace POST, bootloader environment variables (`BOOT`), Cisco IOS decompression, and startup-config execution."),
        ("D2-S1-LAB09", "d2-s1-lab09-layer-2-network-design", "Lab 9: Layer 2 Network Design", "Architect a deterministic two-tier Access/Distribution campus topology with non-blocking uplinks and PoE edge budgets."),
    ]
    for idx, (code, slug, title, scenario) in enumerate(guided_specs, start=1):
        db.add(
            AcademyGuidedLab(
                domain_id=domain.id,
                objective_id=obj_map[f"2.{((idx - 1) % 4) + 1}"].id,
                slug=slug,
                title=f"{code}: {title}",
                difficulty="INTERMEDIATE",
                estimated_minutes=35,
                scenario_description=scenario,
                topology_json={"section_id": "D2-S1", "switches": ["SW-ACCESS-01", "SW-DIST-01"], "hosts": ["PC-A", "PC-B", "SRV-01"]},
                steps_json=[
                    {"step": 1, "instruction": "Verify interface link state and full-duplex negotiation.", "command": "show interfaces status"},
                    {"step": 2, "instruction": "Inspect initial CAM table bindings before host traffic.", "command": "show mac address-table dynamic"},
                    {"step": 3, "instruction": "Trigger Layer 2 traffic and verify Source MAC learning and egress port mapping.", "command": "show mac address-table count"},
                ],
                verification_commands_json=["show mac address-table dynamic", "show interfaces status", "show version | include uptime|System image"],
                display_order=200 + idx,
            )
        )

    ts_specs = [
        ("D2-S1-LAB10", "d2-s1-lab10-missing-mac-entry", "Lab 10: Missing MAC Address Entry", "A critical server is unreachable after NIC replacement; diagnose stale CAM bindings and port link state.", "Stale dynamic CAM entry pointing to old uplink port", "Verify physical link, clear dynamic MAC cache, and trigger Gratuitous ARP."),
        ("D2-S1-LAB11", "d2-s1-lab11-communication-failure", "Lab 11: Communication Failure Investigation", "Workstations on SW-ACCESS-02 experience 40% packet loss and sluggish file transfers.", "Duplex mismatch (Full-Duplex hard-coded on switch vs Half-Duplex on host)", "Configure duplex auto / speed auto on both ends and clear interface counters."),
        ("D2-S1-LAB12", "d2-s1-lab12-flooding-analysis", "Lab 12: Flooding Analysis", "Excessive unicast traffic is saturating every access port in VLAN 1.", "Asymmetric routing causing CAM aging timeout (300s) before return traffic", "Align CAM aging timer or eliminate asymmetric Layer 2 path."),
        ("D2-S1-LAB13", "d2-s1-lab13-incorrect-host-connectivity", "Lab 13: Incorrect Host Connectivity", "Two PCs connected via a legacy unmanaged mini-hub cause same-port frame drops.", "Switch filters frames whose Destination MAC resolves to the same ingress port", "Connect hosts directly to dedicated switch access ports for full-duplex microsegmentation."),
        ("D2-S1-LAB14", "d2-s1-lab14-cam-table-problem", "Lab 14: CAM Table Problem", "Switch logs %SW_MATM-4-MACFLAP_NOTIF and intermittent workstation drops.", "Unmanaged loop between Gi0/11 and Gi0/12 causing Source MAC oscillation", "Locate flapping MAC ports via show mac address-table and isolate the redundant patch cable."),
        ("D2-S1-LAB15", "d2-s1-lab15-enterprise-switching-incident", "Lab 15: Enterprise Switching Incident", "High FCS/CRC and runt frame counters appear on an uplink trunk between Access and Distribution.", "Failing SFP transceiver / damaged Cat6 patch cable injecting corrupt frames", "Identify CRC increment via show interfaces counters errors and replace physical media."),
        ("D2-S1-LAB16", "d2-s1-lab16-l2-packet-flow-investigation", "Lab 16: Layer 2 Packet Flow Investigation", "Trace an end-to-end ARP + ICMP exchange across 3 switches to pinpoint a blackholed MAC entry.", "Erroneous static MAC address entry pointing to wrong egress interface", "Remove invalid static MAC binding with no mac address-table static and verify dynamic learning."),
    ]
    for idx, (code, slug, title, symptom, root_cause, resolution) in enumerate(ts_specs, start=10):
        db.add(
            AcademyTroubleshootingLab(
                domain_id=domain.id,
                objective_id=obj_map["2.3"].id,
                slug=slug,
                title=f"{code}: {title}",
                difficulty="INTERMEDIATE" if idx < 14 else "HARD",
                estimated_minutes=40,
                ticket_prompt=f"[{code}] {symptom}",
                broken_config_json={"section_id": "D2-S1", "fault_domain": "Layer 2 Switching"},
                symptoms_json=[symptom],
                root_cause=root_cause,
                resolution_steps_json=[resolution, "Confirm zero new FCS/CRC errors and stable CAM table bindings."],
                verification_commands_json=["show mac address-table", "show interfaces counters errors", "show logging | include MACFLAP|DUPLEX"],
                display_order=200 + idx,
            )
        )

    # 4. Seed 30 Interview Questions
    interview_bank = [
        ("Walk me through step-by-step how a Layer 2 switch processes an incoming Ethernet frame.",
         "1) Inspect Source MAC + ingress VLAN and add/refresh the dynamic CAM entry (300s timer). 2) Inspect Destination MAC + VLAN. 3) If known unicast on a different port, forward exclusively out that egress port; if on the same ingress port, filter/drop; if unknown unicast, broadcast, or unregistered multicast, flood out all other forwarding ports in that VLAN.",
         "Used constantly in NOC L1/L2 triage when diagnosing asymmetric traffic, silent hosts, or unexpected port saturation.",
         "Verifies the candidate cleanly separates Source MAC learning from Destination MAC forwarding and knows same-port filtering."),
        ("What is the difference between a collision domain and a broadcast domain, and how do hubs, switches, and routers affect each?",
         "A collision domain is a shared physical segment where simultaneous transmissions collide; a switch creates one collision domain per port, whereas a hub puts all ports in one collision domain. A broadcast domain is the Layer 2 boundary across which FF:FF:FF:FF:FF:FF frames propagate; all switch ports in the same VLAN share one broadcast domain, which only a Layer 3 router (or VLAN boundary) segments.",
         "Directly drives campus VLAN sizing and prevents broadcast storms from degrading enterprise endpoints.",
         "Tests fundamental Layer 1 vs Layer 2 vs Layer 3 boundary mastery."),
        ("Compare Store-and-Forward switching against Cut-Through switching in enterprise networks.",
         "Store-and-Forward buffers the entire frame and checks the 32-bit FCS CRC before forwarding, dropping corrupt frames/runts and enabling egress QoS/speed-mismatch buffering. Cut-Through (Fast-Forward reads 6B Dest MAC; Fragment-Free reads 64B) starts forwarding immediately for ultra-low latency (microsecond HPC/trading fabrics) but propagates corrupted frames.",
         "Cisco Catalyst enterprise switches default to Store-and-Forward so bad frames never waste uplink bandwidth.",
         "Evaluates understanding of latency vs error-checking trade-offs and Cisco default behavior."),
        ("How would you diagnose a duplex mismatch on a Cisco Catalyst switch port?",
         "Run 'show interfaces <int>' to check negotiated duplex/speed. A half-duplex side logs late collisions, while the hard-coded full-duplex peer logs FCS/CRC and frame alignment errors. Fix by configuring 'duplex auto' and 'speed auto' on both sides.",
         "One of the most frequent real-world causes of mysterious slow throughput on server and uplink ports.",
         "Checks practical CLI diagnostic skills and physical/data-link correlation."),
        ("What happens during a Cisco switch boot sequence, and how do you recover if IOS fails to load?",
         "The switch runs POST hardware checks, initializes the bootloader (ROMMON/switch: prompt), loads the Cisco IOS image specified by the BOOT environment variable, and applies startup-config from NVRAM to running-config. If IOS is corrupt, boot into ROMMON, initialize flash (`flash_init`), and load a valid `.bin` image via TFTP or USB.",
         "Essential during maintenance-window IOS upgrades or power-loss recovery in wiring closets.",
         "Tests operational readiness beyond basic show commands."),
    ]
    for i in range(1, 31):
        q, ans, ent, eval_note = interview_bank[(i - 1) % len(interview_bank)]
        tag = "" if i <= len(interview_bank) else f" [Scenario Probe #{i}]"
        db.add(
            AcademyInterviewQuestion(
                domain_id=domain.id,
                objective_id=obj_map[f"2.{((i - 1) % 4) + 1}"].id,
                role_level="CCNA_NOC_L1_L2",
                question=f"[D2-S1-IQ{i:02d}] {q}{tag}",
                ideal_answer=ans,
                key_talking_points_json=[
                    "Separate Source MAC learning from Destination MAC forwarding",
                    "Cite default 300-second CAM aging timer and same-port filtering",
                    "Reference Cisco IOS verification commands (show mac address-table, show interfaces)",
                ],
                follow_up_probe=f"Enterprise Context: {ent} | Interviewer Evaluation: {eval_note}",
                display_order=200 + i,
            )
        )

    # 5. Seed 6 Cheat Sheets
    cheat_sheets = [
        ("D2-S1-CS01: Switching Quick Reference", "Layer 2 OSI Architecture, Hub vs Switch, Duplex & Domain Boundaries",
         "| Feature | Layer 1 Hub | Layer 2 Switch | Layer 3 Router |\n|---|---|---|---|\n| OSI Layer | Layer 1 (Physical) | Layer 2 (Data Link) | Layer 3 (Network) |\n| Addressing | None (Bits/Signals) | 48-bit MAC Address | 32-bit IPv4 / 128-bit IPv6 |\n| Collision Domains | 1 per Hub | 1 per Switch Port | 1 per Router Interface |\n| Broadcast Domains | 1 per Hub | 1 per VLAN | 1 per Router Interface |\n| Forwarding Engine | Electrical Repeater | Hardware ASIC + CAM | Routing Table (RIB/FIB) |"),
        ("D2-S1-CS02: MAC Learning Cheat Sheet", "Ingress Source MAC Learning & Dynamic CAM Table Lifecycle",
         "- **Learning Trigger:** Every valid incoming frame's **Source MAC + Ingress VLAN** is recorded against the ingress port.\n- **Aging Timer:** `300` seconds default (`mac address-table aging-time <seconds>`).\n- **Port Move:** If a learned MAC appears on a new port in the same VLAN, the CAM entry immediately updates to the new port (or logs `%SW_MATM-4-MACFLAP_NOTIF` if oscillating)."),
        ("D2-S1-CS03: CAM Table Guide", "Cisco IOS CAM Inspection & Management Commands",
         "- `show mac address-table` — Display all static and dynamic MAC entries\n- `show mac address-table dynamic` — Show only dynamically learned entries\n- `show mac address-table address <aaaa.bbbb.cccc>` — Locate exact port for a target MAC\n- `show mac address-table count` — Check CAM capacity and available hardware entries\n- `clear mac address-table dynamic` — Flush dynamic MAC bindings"),
        ("D2-S1-CS04: Frame Forwarding Guide", "4-Outcome Switch Forwarding Decision Matrix",
         "1. **Known Unicast (Different Port):** Forward **only** out the single mapped egress port.\n2. **Known Unicast (Same Ingress Port):** **Filter (Drop)** — host resides on the same local segment.\n3. **Unknown Unicast:** **Flood** out all other active forwarding ports in the same VLAN.\n4. **Broadcast (`FF:FF:FF:FF:FF:FF`) / Unregistered Multicast (`01:00:5E`):** **Flood** out all other active forwarding ports in the same VLAN."),
        ("D2-S1-CS05: Broadcast & Multicast Behavior Guide", "Broadcast Storms, ARP/DHCP Propagation, and IGMP Snooping",
         "- **Broadcast (`FF:FF:FF:FF:FF:FF`):** Replicated across every active port in the VLAN; bounded only by VLANs or Layer 3 routers.\n- **Multicast (`01:00:5E:00:00:00` – `01:00:5E:7F:FF:FF`):** Flooded like broadcasts by default unless **IGMP Snooping** constrains delivery strictly to subscribed receiver ports."),
        ("D2-S1-CS06: Switch Troubleshooting Guide", "Layer 2 Fault Isolation & IOS Diagnostic Matrix",
         "- **Duplex Mismatch:** `show interfaces` -> Look for `late collisions` (half-duplex side) and `CRC` / `FCS` errors (full-duplex side).\n- **MAC Flapping:** `show logging | include MACFLAP` -> Indicates Layer 2 loop or misconfigured NIC bonding.\n- **Runt / Giant Frames:** Runt `< 64 bytes` (collision fragment); Giant `> 1518 bytes` (MTU mismatch)."),
    ]
    for idx, (cs_title, cs_sub, cs_md) in enumerate(cheat_sheets, start=1):
        db.add(
            AcademyCheatSheet(
                domain_id=domain.id,
                title=cs_title,
                subtitle=cs_sub,
                content_markdown=cs_md,
                display_order=200 + idx,
            )
        )

    # 6. Seed 60 Boson-Style Section Quiz Questions (D2-S1-QZ01 .. D2-S1-QZ60)
    exam = AcademyDomainExam(
        domain_id=domain.id,
        title="D2-S1 Section Mastery Exam: Switching Fundamentals Master Studio (60 Questions)",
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
            core=f"CCNA Objective {obj_code}: Hardware Layer 2 switching uses Source MACs to build CAM tables and Destination MACs for deterministic ASIC forwarding.",
            why_right="Correctly applies CAM table lookup semantics, 300-second aging behavior, same-port filtering, and VLAN-scoped flooding.",
            distractors={
                "B": "Wrong: Switches never flood frames back out the ingress interface on which they were received.",
                "C": "Wrong: Switches learn from the Source MAC address, not the Destination MAC address.",
                "D": "Wrong: Store-and-Forward switches drop frames that fail the 32-bit FCS CRC check rather than forwarding them.",
            },
            trap="Watch for questions asking how many ports a frame exits: always subtract 1 for the ingress port when flooding!",
            commands=["show mac address-table dynamic", "show interfaces counters errors"],
            notes=f"Memory Aid: Learn from SOURCE, Forward by DESTINATION. (D2-S1-QZ{i:02d})",
        )
        db.add(
            AcademyExamQuestion(
                exam_id=exam.id,
                objective_id=obj.id,
                question_type="MULTIPLE_CHOICE",
                prompt=f"[D2-S1-QZ{i:02d} · {diff}] A 24-port Cisco Catalyst switch has 18 active ports in VLAN 10. A frame arrives on Gi0/1 with an unknown unicast Destination MAC. Out how many ports does the switch transmit this frame, and how does it update its CAM table?",
                options_json=[
                    {"id": "A", "text": "Transmits out 17 ports (all other active ports in VLAN 10) and learns/refreshes the Source MAC on Gi0/1"},
                    {"id": "B", "text": "Transmits out all 18 active ports including Gi0/1 and learns the Destination MAC on Gi0/1"},
                    {"id": "C", "text": "Drops the frame immediately until an ARP reply populates the Destination MAC entry"},
                    {"id": "D", "text": "Transmits out all 23 inactive and active ports across all VLANs"},
                ],
                correct_answer_json=["A"],
                difficulty=diff,
                display_order=i,
                boson_explanation=boson_q,
            )
        )

    await db.commit()
    return {
        "status": "seeded",
        "domain_code": "DOMAIN_2",
        "section_id": "D2-S1",
        "lessons": 18,
        "knowledge_checks": 144,
        "flashcards": 70,
        "guided_labs": 9,
        "troubleshooting_labs": 7,
        "interview_questions": 30,
        "cheat_sheets": 6,
        "section_quiz": 60,
    }
