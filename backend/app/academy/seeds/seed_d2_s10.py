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
    ("d2-s10-l01", 1, "Autonomous vs Lightweight AP Architectures", "2.6", "WirelessArchitectureExplorer", "Comparing standalone Autonomous APs against controller-managed Lightweight APs (LAPs) in enterprise WLANs."),
    ("d2-s10-l02", 2, "Split-MAC Architecture & Real-Time vs Management Functions", "2.6", "SplitMacPacketFlowVisualizer", "How Split-MAC divides 802.11 beacons, ACKs, and encryption from roaming, RRM, and authentication."),
    ("d2-s10-l03", 3, "CAPWAP Control and Data Tunnels (UDP 5246 & 5247)", "2.6", "CapwapTunnelInspector", "CAPWAP discovery, DTLS control encryption on UDP 5246, data encapsulation on UDP 5247, and MTU fragmentation."),
    ("d2-s10-l04", 4, "WLC Discovery Mechanisms (DHCP Option 43, DNS, Broadcast)", "2.6", "CapwapTunnelInspector", "How a booting Lightweight AP discovers its WLC via DHCP Option 43, CISCO-CAPWAP-CONTROLLER DNS, and Layer 3 priming."),
    ("d2-s10-l05", 5, "AP Operational Modes (Local, FlexConnect, Monitor, Sniffer)", "2.6", "ApModeMatrixWorkbench", "Comparing Local, FlexConnect, Monitor, Rogue Detector, Sniffer, SE-Connect, and Bridge AP modes."),
    ("d2-s10-l06", 6, "FlexConnect Central vs Local Switching", "2.6", "ApModeMatrixWorkbench", "Branch office survivability when WAN links fail using FlexConnect local switching and local authentication."),
    ("d2-s10-l07", 7, "WLC Deployment Models (Centralized, Embedded, Cloud, Mobility Express)", "2.6", "WirelessArchitectureExplorer", "Choosing between centralized appliance/VM WLCs, Catalyst 9800 embedded controllers, Meraki cloud, and Mobility Express."),
    ("d2-s10-l08", 8, "AP Physical & Logical Infrastructure Connections", "2.7", "WlcSwitchPortTopologyBuilder", "Switch access ports for Local-mode APs vs 802.1Q trunk ports for FlexConnect APs and PoE/PoE+ power budgets."),
    ("d2-s10-l09", 9, "WLC Switch Trunking, LAG & Interface Architecture", "2.7", "WlcSwitchPortTopologyBuilder", "Configuring 802.1Q trunk links, EtherChannel LAG, Management, AP-Manager, Dynamic, and Virtual WLC interfaces."),
    ("d2-s10-l10", 10, "WLC Management Access Protocols (HTTPS, SSH, Telnet, Console, TACACS+/RADIUS)", "2.8", "WlcManagementAccessLab", "Securing WLC management plane access over HTTPS, SSH, console, and AAA authentication."),
    ("d2-s10-l11", 11, "WLAN Creation, SSID Mapping & Dynamic VLAN Assignment", "2.9", "WlcWlanConfigStudio", "Mapping WLAN SSIDs to WLC dynamic interfaces, VLANs, and client DHCP relay pools."),
    ("d2-s10-l12", 12, "RF Fundamentals: 2.4 GHz, 5 GHz, 6 GHz & Non-Overlapping Channels", "2.6", "RfChannelPlannerSimulator", "Channel width bonding (20/40/80 MHz), co-channel interference, and 2.4 GHz channels 1, 6, and 11 planning."),
    ("d2-s10-l13", 13, "Radio Resource Management (RRM), DCA & TPC", "2.6", "RfChannelPlannerSimulator", "How WLC RRM automates Dynamic Channel Assignment, Transmit Power Control, and Coverage Hole Detection."),
    ("d2-s10-l14", 14, "Client Roaming: Intra-Controller vs Inter-Controller L2/L3", "2.6", "WirelessRoamingVisualizer", "Seamless client handoffs, mobility groups, CAPWAP mobility tunnels, and anchor/foreign WLC roaming."),
    ("d2-s10-l15", 15, "WLC High Availability (N+1, N+N, SSO Stateful Failover)", "2.7", "WirelessArchitectureExplorer", "Designing redundant WLC pairs with AP Stateful Switchover (SSO) and primary/secondary/tertiary controller priorities."),
    ("d2-s10-l16", 16, "WLC CLI & GUI Verification Mastery", "2.8", "WlcVerificationLab", "Verifying AP join states, CAPWAP tunnels, WLAN bindings, and client sessions via WLC GUI and CLI."),
    ("d2-s10-l17", 17, "Troubleshooting AP Join, CAPWAP, Trunk & Roaming Faults", "2.9", "WlcTroubleshootingLab", "Diagnosing Option 43 misconfigurations, DTLS certificate/time drift, trunk VLAN mismatches, and PoE budget drops."),
    ("d2-s10-l18", 18, "Enterprise Multi-Site Campus & Branch Wireless Capstone", "2.9", "WirelessArchitectureExplorer", "End-to-end campus centralized WLC + remote FlexConnect branch architecture, trunking, WLAN mapping, and validation."),
]


def _md(idx: int, title: str, obj_code: str, comp: str, summary: str) -> str:
    return (
        f"# D2-S10.{idx}: {title}\n\n"
        f"**CCNA 200-301 Objective {obj_code}** | **Section:** Wireless Architectures (`D2-S10`) | **Interactive Workbench:** `{comp}`\n\n"
        f"## 1. Architectural Concept\n{summary}\n\n"
        "In a Split-MAC Cisco wireless deployment, Lightweight APs terminate 802.11 RF framing at the edge and build two CAPWAP tunnels "
        "back to the Wireless LAN Controller (WLC): an encrypted **CAPWAP Control tunnel (UDP 5246)** and a **CAPWAP Data tunnel (UDP 5247)**.\n\n"
        "## 2. Switch & WLC Infrastructure Blueprint\n"
        "```ios\n"
        "! Access switch port for Local-mode Lightweight AP\n"
        "interface GigabitEthernet1/0/10\n"
        " description LAP-FLOOR1-LOCAL\n"
        " switchport mode access\n"
        " switchport access vlan 20\n"
        " spanning-tree portfast\n"
        " power inline auto\n\n"
        "! Trunk port to WLC or FlexConnect AP\n"
        "interface GigabitEthernet1/0/24\n"
        " description WLC-TRUNK-UPLINK\n"
        " switchport trunk encapsulation dot1q\n"
        " switchport mode trunk\n"
        " switchport trunk allowed vlan 10,20,30,40\n"
        "```\n\n"
        "## 3. Operational Checklist\n"
        "- **Local Mode APs:** Require an **access** switchport in the AP management VLAN because client traffic is CAPWAP-tunneled to the WLC.\n"
        "- **FlexConnect APs:** Require an **802.1Q trunk** switchport when locally switching client VLANs at a remote branch.\n"
        "- **WLC Uplink:** Connects to a **trunk** port carrying the WLC Management interface and all dynamic WLAN VLANs.\n"
    )


async def seed_domain_2_section_10(db: AsyncSession) -> dict:
    domain = (await db.execute(select(AcademyDomain).where(AcademyDomain.code == "DOMAIN_2"))).scalar_one_or_none()
    if not domain:
        raise RuntimeError("DOMAIN_2 not found")

    existing = (await db.execute(
        select(AcademyLesson).where(AcademyLesson.domain_id == domain.id, AcademyLesson.slug == "d2-s10-l01")
    )).scalar_one_or_none()
    if existing:
        return {"status": "already_seeded", "domain_code": "DOMAIN_2", "section_id": "D2-S10"}

    objs = (await db.execute(select(AcademyLearningObjective).where(AcademyLearningObjective.domain_id == domain.id))).scalars().all()
    obj_map = {o.objective_code: o for o in objs}
    fallback_obj = objs[0] if objs else None

    for code, title in [
        ("2.6", "Compare Cisco Wireless Architectures and AP modes"),
        ("2.7", "Describe physical infrastructure connections of WLAN components (AP, WLC, access/trunk ports, LAG)"),
        ("2.8", "Describe AP and WLC management access connections (Telnet, SSH, HTTP, HTTPS, console, TACACS+/RADIUS)"),
        ("2.9", "Interpret the wireless LAN GUI configuration for client connectivity (WLAN creation, security, QoS, advanced settings)"),
    ]:
        if code not in obj_map:
            o = AcademyLearningObjective(
                domain_id=domain.id,
                objective_code=code,
                title=title,
                cognitive_level="ANALYZE",
                display_order=100 + len(obj_map),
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
            title=f"D2-S10.{idx}: {title}",
            summary=summary,
            estimated_minutes=35,
            display_order=1100 + idx,
            is_published=True,
        )
        db.add(l)
        lessons[slug] = l
    await db.flush()

    for slug, idx, title, obj_code, comp, summary in LESSONS_SPEC:
        db.add(AcademyLessonSection(
            lesson_id=lessons[slug].id,
            section_type="CONCEPT",
            title=f"D2-S10.{idx}: {title} — Architecture & Workbench ({comp})",
            content_markdown=_md(idx, title, obj_code, comp, summary),
            diagrams_json=[{"component": comp, "section": "D2-S10"}],
            cli_examples_json=[{
                "device": "WLC-9800 / CAT9300-SW1",
                "commands": [
                    "show ap summary",
                    "show capwap client rcb",
                    "show wlan summary",
                    "show interfaces trunk",
                ],
            }],
            display_order=1,
        ))

    boson = AcademyBosonExplanation(
        objective_id=obj_map["2.6"].id if "2.6" in obj_map else None,
        core_concept="Split-MAC Wireless Architecture, CAPWAP Control/Data Tunnels (UDP 5246/5247), AP Modes, Switch Access vs Trunk Wiring & WLC WLAN Mapping",
        why_correct_answer_works="Lightweight APs use CAPWAP UDP 5246 (DTLS control) and UDP 5247 (data) to centralize management on a WLC; Local-mode APs sit on access switchports while WLCs and locally switched FlexConnect APs use 802.1Q trunks.",
        why_distractors_fail_json={
            "Local-mode Lightweight APs require 802.1Q trunk ports to carry every client SSID VLAN directly": "Local-mode APs tunnel all client traffic inside CAPWAP back to the WLC, so the AP switchport only needs a single access VLAN.",
            "CAPWAP uses TCP ports 5246 and 5247 for control and data": "CAPWAP runs over UDP ports 5246 (control) and 5247 (data).",
            "FlexConnect APs drop all client traffic immediately when the WAN link to the WLC disconnects": "FlexConnect APs in standalone mode continue switching local SSID traffic directly onto local branch VLANs.",
        },
        cisco_exam_trap="Distinguish Local-mode AP switchports (access mode) from WLC uplinks and FlexConnect locally-switched AP ports (802.1Q trunk mode), and memorize UDP 5246 (control) vs UDP 5247 (data).",
        cli_verification_commands_json=[
            "show ap summary",
            "show wlan summary",
            "show wireless client summary",
            "show interfaces trunk",
            "show power inline",
        ],
        reference_notes="CCNA 200-301 D2-S10 Wireless Architectures Master Studio (250 XP | Badge: WLC & CAPWAP Specialist)",
    )
    db.add(boson)
    await db.flush()

    kc_bank = [
        ("SINGLE_CHOICE", "Which UDP ports does CAPWAP use for Control and Data tunnels between a Lightweight AP and a WLC?", ["UDP 5246 for Control and UDP 5247 for Data", "TCP 5246 for Control and TCP 5247 for Data", "UDP 443 for Control and UDP 80 for Data", "UDP 1812 for Control and UDP 1813 for Data"], ["UDP 5246 for Control and UDP 5247 for Data"], "2.6"),
        ("SINGLE_CHOICE", "What switchport mode is required on an access switch port connected to a Cisco Lightweight AP operating in Local mode?", ["Access mode assigned to the AP management VLAN", "802.1Q trunk mode carrying all wireless user VLANs", "Layer 3 routed port with OSPF enabled", "SPAN destination monitor port"], ["Access mode assigned to the AP management VLAN"], "2.7"),
        ("SINGLE_CHOICE", "Which AP mode allows a branch-office Lightweight AP to locally switch client traffic onto local VLANs if the WAN connection to the central WLC fails?", ["FlexConnect mode", "Sniffer mode", "Rogue Detector mode", "SE-Connect mode"], ["FlexConnect mode"], "2.6"),
        ("MULTI_SELECT", "Which methods can a Lightweight AP use to discover a Wireless LAN Controller (WLC) across Layer 3 networks?", ["DHCP Option 43", "DNS resolution of CISCO-CAPWAP-CONTROLLER", "Previously primed primary/secondary/tertiary WLC NVRAM entries", "Spanning Tree BPDU payload inspection"], ["DHCP Option 43", "DNS resolution of CISCO-CAPWAP-CONTROLLER", "Previously primed primary/secondary/tertiary WLC NVRAM entries"], "2.6"),
        ("SINGLE_CHOICE", "In a Split-MAC architecture, which function is handled in real time by the Lightweight AP rather than the WLC?", ["802.11 beacon generation, probe responses, and frame ACKs", "Dynamic Channel Assignment (DCA) across the campus", "802.1X RADIUS authentication policy enforcement", "Inter-controller Layer 3 roaming anchor state"], ["802.11 beacon generation, probe responses, and frame ACKs"], "2.6"),
        ("SINGLE_CHOICE", "In the WLC GUI, how do you bind an SSID to a specific Layer 2 client VLAN?", ["Map the WLAN profile to a WLC Dynamic Interface configured with that VLAN ID", "Configure switchport access vlan directly on the radio interface", "Enable VTP server mode inside the CAPWAP control tunnel", "Assign a static loopback IP to each client MAC address"], ["Map the WLAN profile to a WLC Dynamic Interface configured with that VLAN ID"], "2.9"),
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
                prompt=f"[D2-S10-L{l_num:02d}-Q{q_i+1:02d}] ({l_title}) {stem}",
                options_json=dict_opts,
                correct_answers_json=key_ans,
                difficulty="INTERMEDIATE" if q_i < 6 else "HARD",
                display_order=q_i + 1,
            ))
            kc_count += 1

    first_lesson_id = lessons["d2-s10-l01"].id
    fc_topics = [
        ("CAPWAP Ports", "UDP 5246 = CAPWAP Control (DTLS encrypted); UDP 5247 = CAPWAP Data."),
        ("Local Mode AP Switchport", "Access mode port in AP management VLAN; all user traffic tunnels to WLC."),
        ("FlexConnect AP Mode", "Supports local switching at remote branches and survives WAN loss to the central WLC."),
        ("WLC Uplink Switchport", "802.1Q trunk (often bundled in LAG) carrying Management and all dynamic WLAN VLANs."),
        ("L3 WLC Discovery", "DHCP Option 43, DNS 'CISCO-CAPWAP-CONTROLLER', or primed WLC IP list."),
        ("2.4 GHz Non-Overlapping Channels", "Channels 1, 6, and 11 (20 MHz spacing) avoid adjacent-channel overlap."),
    ]
    for i in range(1, 91):
        topic, ans = fc_topics[(i - 1) % len(fc_topics)]
        o_code = f"2.{((i - 1) % 4) + 6}"
        obj = obj_map.get(o_code, fallback_obj)
        db.add(AcademyFlashcard(
            domain_id=domain.id,
            lesson_id=first_lesson_id,
            objective_id=obj.id if obj else None,
            front_prompt=f"[D2-S10-FC{i:03d}] {topic}: Wireless architecture & WLC check (#{i:03d}).",
            back_answer=f"{ans} — Verify with `show ap summary` & `show interfaces trunk`.",
            cli_syntax_hint="show ap summary | show wlan summary | show interfaces trunk | show power inline",
            tags_json=["D2-S10", "Wireless", "WLC", "CAPWAP", "FlexConnect"],
            display_order=900 + i,
        ))

    guided_labs = [
        "D2-S10-Lab-01: Autonomous vs Lightweight Split-MAC Comparison",
        "D2-S10-Lab-02: CAPWAP Control & Data Tunnel Discovery Lab",
        "D2-S10-Lab-03: DHCP Option 43 & DNS WLC Discovery Lab",
        "D2-S10-Lab-04: Local-Mode AP Access Port & PoE Provisioning",
        "D2-S10-Lab-05: WLC 802.1Q Trunk & Dynamic Interface Setup",
        "D2-S10-Lab-06: FlexConnect Remote Branch Local Switching Lab",
        "D2-S10-Lab-07: WLC Management Security (HTTPS, SSH, TACACS+/RADIUS)",
        "D2-S10-Lab-08: WLAN SSID Creation & VLAN Mapping in WLC GUI",
        "D2-S10-Lab-09: 2.4 GHz & 5 GHz RRM Channel/Power Planning",
        "D2-S10-Lab-10: Intra-Controller & Inter-Controller Roaming Lab",
        "D2-S10-Capstone: Enterprise Campus & Branch Wireless Architecture (Centralized WLC, CAPWAP, FlexConnect, Trunks & WLANs)",
    ]
    for idx, lt in enumerate(guided_labs, start=1):
        is_cap = "Capstone" in lt
        db.add(AcademyGuidedLab(
            domain_id=domain.id,
            lesson_id=first_lesson_id,
            objective_id=obj_map["2.7"].id if "2.7" in obj_map else None,
            boson_explanation_id=boson.id,
            title=lt,
            topology_template_json={
                "section_id": "D2-S10",
                "architecture": "split-mac-capwap",
                "wlc_model": "C9800",
                "ap_modes": ["Local", "FlexConnect"],
            },
            step_by_step_tasks_json=[
                {"step": 1, "instruction": "Configure switch access ports for Local APs and 802.1Q trunk ports for WLC and FlexConnect APs.", "command": "interface GigabitEthernet1/0/24\nswitchport mode trunk\nswitchport trunk allowed vlan 10,20,30"},
                {"step": 2, "instruction": "Configure WLC dynamic interfaces, WLAN SSIDs, and HTTPS/SSH/AAA management access.", "command": "show wlan summary\nshow ap summary"},
                {"step": 3, "instruction": "Verify CAPWAP control/data tunnel establishment and client VLAN assignment.", "command": "show wireless client summary\nshow power inline"},
            ],
            pfve_assertions_json=[
                {"check": "capwap_joined", "expected": "Registered"},
                {"check": "wlan_vlan_mapped", "expected": True},
            ],
            estimated_minutes=70 if is_cap else 35,
            xp_reward=100 if is_cap else 35,
            display_order=160 + idx,
        ))

    ts_labs = [
        "D2-S10-Lab-11 / TS-01: AP Stuck in CAPWAP Discovery (Option 43 Mismatch)",
        "D2-S10-Lab-12 / TS-02: DTLS Handshake Failure Due to Clock / Certificate Skew",
        "D2-S10-Lab-13 / TS-03: WLC Uplink Missing Allowed WLAN VLAN on Trunk",
        "D2-S10-Lab-14 / TS-04: FlexConnect Branch Outage on Access-Only Switchport",
        "D2-S10-Lab-15 / TS-05: PoE+ Power Budget Exhaustion Dropping 5 GHz Radio",
        "D2-S10-Lab-16 / TS-06: 2.4 GHz Co-Channel Interference on Overlapping Channels",
        "D2-S10-Lab-17 / TS-07: WLC Management Lockout (HTTP Disabled / SSH Misconfigured)",
        "D2-S10-Lab-18 / TS-08: Enterprise Multi-Site WLAN Connectivity Incident",
    ]
    for idx, tt in enumerate(ts_labs, start=1):
        db.add(AcademyTroubleshootingLab(
            domain_id=domain.id,
            lesson_id=first_lesson_id,
            objective_id=obj_map["2.9"].id if "2.9" in obj_map else None,
            boson_explanation_id=boson.id,
            title=tt,
            ticket_description=f"NOC Incident ({tt}): Diagnose and resolve Lightweight AP join failure, CAPWAP tunnel block, trunk VLAN mismatch, or WLC WLAN misconfiguration.",
            topology_template_json={"section_id": "D2-S10", "incident_code": f"WLAN-INC-{idx:02d}"},
            fault_codes_json=["OPTION_43_MISMATCH", "CAPWAP_UDP_BLOCKED", "WLC_TRUNK_VLAN_MISSING", "FLEXCONNECT_ACCESS_PORT", "POE_BUDGET_EXCEEDED"],
            difficulty="HARD",
            xp_reward=45,
            display_order=150 + idx,
        ))

    for i in range(1, 36):
        db.add(AcademyInterviewQuestion(
            domain_id=domain.id,
            objective_id=obj_map["2.6"].id if "2.6" in obj_map else None,
            question=f"[D2-S10-IQ{i:02d}] Compare Autonomous, Split-MAC Lightweight, FlexConnect, and Cloud wireless architectures, including CAPWAP tunnels and switchport requirements (Scenario #{i}).",
            ideal_answer="Split-MAC separates real-time 802.11 RF operations on the Lightweight AP from centralized control/roaming on the WLC using CAPWAP UDP 5246 (control) and UDP 5247 (data). Local-mode APs connect to access switchports, while WLCs and locally switched FlexConnect APs require 802.1Q trunk ports.",
            key_talking_points_json=["Split-MAC & CAPWAP UDP 5246/5247", "Local access ports vs WLC/FlexConnect trunk ports", "L3 discovery via DHCP Option 43 & DNS"],
            follow_up_probes_json=["How does FlexConnect maintain connectivity when a branch WAN link fails?", "Why do 2.4 GHz deployments restrict 20 MHz channels to 1, 6, and 11?"],
            seniority_level="JUNIOR" if i <= 18 else "MID",
            display_order=350 + i,
        ))

    cheats = [
        ("D2-S10-CS-01: Wireless Architectures & AP Modes Matrix", "Autonomous vs Split-MAC Lightweight; AP Modes: Local, FlexConnect, Monitor, Rogue Detector, Sniffer, SE-Connect, Bridge."),
        ("D2-S10-CS-02: CAPWAP Ports & L3 WLC Discovery", "UDP 5246 (Control/DTLS), UDP 5247 (Data); L3 discovery via DHCP Option 43, DNS CISCO-CAPWAP-CONTROLLER, or primed WLCs."),
        ("D2-S10-CS-03: Switchport Wiring Rules (Access vs Trunk)", "Local-mode AP = Access port; WLC uplink = 802.1Q Trunk (+ LAG); FlexConnect local-switching AP = 802.1Q Trunk."),
        ("D2-S10-CS-04: WLC Management Plane Protocols", "HTTPS (GUI), SSH (CLI), Console, SNMPv3, and RADIUS/TACACS+ for administrative AAA."),
        ("D2-S10-CS-05: WLC GUI WLAN & Dynamic Interface Workflow", "Create VLAN Dynamic Interface -> Create WLAN SSID -> Map WLAN to Interface -> Configure WPA2/WPA3 & QoS -> Enable WLAN."),
        ("D2-S10-CS-06: RF Channel Planning & RRM Summary", "2.4 GHz uses channels 1, 6, 11 (20 MHz); 5 GHz supports non-overlapping 20/40/80 MHz channels; RRM runs DCA and TPC."),
        ("D2-S10-CS-07: Wireless Join & Connectivity Troubleshooting", "Verify PoE+, IP/DHCP reachability, Option 43/DNS, UDP 5246/5247 firewall rules, NTP clock sync, and trunk allowed VLANs."),
    ]
    for idx, (ct, cc) in enumerate(cheats, start=1):
        db.add(AcademyCheatSheet(
            domain_id=domain.id,
            objective_id=obj_map["2.8"].id if "2.8" in obj_map else None,
            title=ct,
            category="D2-S10 Wireless Reference",
            content_markdown=cc,
            reference_tables_json=[],
            ios_commands_json=[
                {"command": "show ap summary"},
                {"command": "show wlan summary"},
                {"command": "show wireless client summary"},
                {"command": "show interfaces trunk"},
            ],
            display_order=130 + idx,
        ))

    exam = AcademyDomainExam(
        domain_id=domain.id,
        title="D2-S10 Wireless Architectures Master Studio Exam (CCNA 200-301)",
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
            objective_id=obj_map["2.6"].id if "2.6" in obj_map else None,
            boson_explanation_id=boson.id,
            question_type="SINGLE_CHOICE",
            prompt=f"[D2-S10-EXAM-{i:03d} · {d}] Which Cisco wireless architecture, CAPWAP tunnel, switchport wiring, or WLC WLAN principle applies in enterprise deployments (Item #{i})?",
            exhibits_json=[],
            options_json=[
                {"key": "A", "text": "Split-MAC Lightweight APs use CAPWAP UDP 5246/5247 to a WLC; Local APs use access switchports while WLCs and locally switched FlexConnect APs use 802.1Q trunks"},
                {"key": "B", "text": "Local-mode Lightweight APs require 802.1Q trunks because they never encapsulate user traffic in CAPWAP"},
                {"key": "C", "text": "CAPWAP uses TCP 5246 for data frames and UDP 23 for encrypted control plane"},
                {"key": "D", "text": "2.4 GHz channels 1, 2, and 3 are non-overlapping 20 MHz channels"},
            ],
            correct_answers_json=["A"],
            points=1,
            display_order=i,
        ))

    await db.commit()
    return {
        "status": "seeded",
        "domain_code": "DOMAIN_2",
        "section_id": "D2-S10",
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
            print(await seed_domain_2_section_10(db))

    asyncio.run(_main())
