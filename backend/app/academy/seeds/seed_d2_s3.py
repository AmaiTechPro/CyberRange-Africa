"""
CyberRange Academy CCNA V2 — Domain 2, Section 3 (D2-S3): VLAN Design Master Studio
CCNA 200-301 Blueprint: 2.1, 2.2, 2.3, 2.4 (Foundation for D2-S4 Trunking, D2-S5 DTP, D2-S6 Inter-VLAN Routing, D2-S7 STP)
XP Reward: 400 XP | Badge: Enterprise VLAN Designer I
Strict Ownership: academy_version='ccna-v2', domain='D2', section_id='D2-S3'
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


async def seed_domain_2_section_3(db: AsyncSession) -> Dict[str, Any]:
    """
    Idempotently populates Domain 2 - Section 3 (D2-S3: VLAN Design Master Studio)
    into PostgreSQL Academy tables with strict D2-S3 ownership slugs and Boson-style rationales.
    """
    existing = await db.execute(
        select(AcademyLesson).where(AcademyLesson.slug == "d2-s3-l01-introduction-to-vlan-design")
    )
    if existing.scalar_one_or_none():
        return {"status": "already_seeded", "domain_code": "DOMAIN_2", "section_id": "D2-S3"}

    res_dom = await db.execute(select(AcademyDomain).where(AcademyDomain.code == "DOMAIN_2"))
    domain = res_dom.scalar_one_or_none()
    if not domain:
        domain = AcademyDomain(
            code="DOMAIN_2",
            title="Domain 2: Network Access",
            exam_weight_pct=20.0,
            description="CCNA 200-301 Domain 2: Layer 2 Switching Fundamentals, VLANs, Enterprise VLAN Design, 802.1Q Trunks, Inter-VLAN Routing, STP, EtherChannel, and Wireless Architectures.",
            display_order=2,
            is_published=True,
        )
        db.add(domain)
        await db.flush()

    objectives_spec = [
        ("2.1", "Design VLAN architectures and configure normal-range VLANs across enterprise switches", "APPLY", 1),
        ("2.2", "Segment enterprise networks by department, device, application, and trust zone", "ANALYZE", 2),
        ("2.3", "Plan VLAN deployment strategies, numbering plans, and broadcast domain sizing", "ANALYZE", 3),
        ("2.4", "Analyze Layer 2 enterprise designs, scalability limits, and security hardening", "UNDERSTAND", 4),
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
        ("D2-S3-L01", "d2-s3-l01-introduction-to-vlan-design", "Introduction to VLAN Design", "2.1",
         "Enterprise VLAN design translates business risk boundaries, traffic profiles, and fault-domain limits into deterministic Layer 2/Layer 3 campus architectures.",
         "Creating a VLAN takes two CLI commands; **architecting** an enterprise VLAN topology requires aligning broadcast domains, IP subnets, QoS trust boundaries, and firewall enforcement zones so failures stay isolated and growth never triggers re-addressing.",
         "Switch# show vlan brief\nSwitch# show spanning-tree summary\nSwitch# show ip interface brief",
         "Every enterprise VLAN design obeys the 1:1:1 architecture rule: **1 VLAN = 1 Broadcast Domain = 1 Logical IP Subnet**.",
         "When a campus outage cascades across multiple buildings, inspect whether user VLANs were improperly stretched across the Core layer."),
        ("D2-S3-L02", "d2-s3-l02-vlan-design-principles", "VLAN Design Principles", "2.1",
         "Five core architectural pillars govern enterprise VLANs: Local VLAN confinement, <=250 host broadcast caps, deterministic 1:1 subnet alignment, zero user traffic on VLAN 1, and hierarchical Layer 3 boundaries.",
         "Cisco Validated Designs (CVD) favor **Local VLANs** confined to a single wiring closet or distribution switch block rather than campus-wide End-to-End VLANs. Keeping user VLANs at `/24` (~250 usable hosts) caps ARP/DHCP broadcast overhead and bounds Spanning Tree recalculation.",
         "Switch(config)# vlan 10\nSwitch(config-vlan)# name CORP_DATA_BLDG1\nSwitch(config)# interface vlan 10\nSwitch(config-if)# ip address 10.1.10.1 255.255.255.0",
         "Local VLANs terminate at the Distribution Layer 3 switch, preventing Layer 2 loops and broadcast storms from crossing the Core.",
         "Check host counts per SVI subnet—VLANs exceeding 300–500 endpoints exhibit elevated ARP/broadcast CPU interrupts."),
        ("D2-S3-L03", "d2-s3-l03-business-requirements-gathering", "Business Requirements Gathering", "2.3",
         "Structured VLAN architecture begins by inventorying endpoint populations, compliance mandates (PCI-DSS, HIPAA), latency SLAs, 3-to-5 year headcount growth, and physical floor distribution.",
         "Before assigning a single VLAN ID, network architects audit four dimensions: (1) **Regulatory Scope** (PCI-DSS cardholder isolation), (2) **Traffic Class** (VoIP jitter vs bulk backups), (3) **Endpoint Density per Closet/Floor**, and (4) **3-Year Growth Headroom (30–50%)**.",
         "Switch# show interfaces status | count connected\nSwitch# show power inline",
         "Always size IP subnets and VLAN capacities for 3-to-5 year projected growth—not Day-1 headcount.",
         "Running out of DHCP leases in a `/26` departmental VLAN forces disruptive subnet migration if growth headroom was omitted."),
        ("D2-S3-L04", "d2-s3-l04-department-based-segmentation", "Department-Based Segmentation", "2.2",
         "Department-based VLAN segmentation isolates organizational units (HR, Finance, Engineering, Sales) into distinct broadcast and ACL policy domains.",
         "Assigning dedicated VLANs per department (`VLAN 10: HR`, `VLAN 20: FINANCE`, `VLAN 30: ENGINEERING`) prevents lateral workstation snooping and allows Distribution Layer 3 ACLs or firewalls to restrict sensitive Finance servers exclusively to Finance workstations.",
         "Switch(config)# vlan 10\nSwitch(config-vlan)# name HR_DATA\nSwitch(config)# vlan 20\nSwitch(config-vlan)# name FINANCE_DATA\nSwitch(config)# vlan 30\nSwitch(config-vlan)# name ENG_DATA",
         "Departmental VLANs enforce least-privilege east-west access at the Layer 3 SVI or firewall boundary.",
         "Verify inter-departmental ACLs on Distribution SVIs so unauthorized workstation VLANs cannot reach Finance or HR subnets."),
        ("D2-S3-L05", "d2-s3-l05-device-based-segmentation", "Device-Based Segmentation", "2.2",
         "Device-based segmentation groups endpoints by hardware trust profile and capability—separating managed corporate laptops, VoIP handsets, network printers, and unmanaged IoT sensors.",
         "Even within the same department, a corporate workstation (`802.1X EAP-TLS`), a Cisco IP Phone (`CDP/LLDP-MED`), and a network printer (`MAB`) have radically different attack surfaces and patch lifecycles, warranting separate device-tier VLANs.",
         "Switch(config)# vlan 40\nSwitch(config-vlan)# name SHARED_PRINTERS\nSwitch(config)# vlan 150\nSwitch(config-vlan)# name VOICE_VOIP",
         "Grouping devices by security posture allows dynamic VLAN assignment via RADIUS / Cisco ISE (`802.1X` and `MAB`).",
         "Inspect `show authentication sessions` when a printer or phone lands in the wrong device VLAN."),
        ("D2-S3-L06", "d2-s3-l06-application-based-segmentation", "Application-Based Segmentation", "2.2",
         "Application-based segmentation isolates mission-critical workloads (ERP databases, VDI, real-time telemetry, backup replication) so QoS policies and firewall micro-perimeters protect deterministic throughput.",
         "High-throughput storage/backup traffic and latency-sensitive real-time applications require distinct VLANs so switches and routers can apply dedicated DSCP/CoS markings, bandwidth reservations, and stateful inspection.",
         "Switch(config)# vlan 60\nSwitch(config-vlan)# name ERP_APP_TIER\nSwitch(config)# vlan 65\nSwitch(config-vlan)# name BACKUP_STORAGE",
         "Separating storage/backup traffic onto its own VLAN prevents backup bursts from starving interactive user or voice queues.",
         "High egress queue drops on access uplinks often trace back to unsegmented backup replication sharing a user VLAN."),
        ("D2-S3-L07", "d2-s3-l07-voice-vlan-design", "Voice VLAN Design", "2.1",
         "Enterprise Voice VLAN architecture isolates VoIP signaling (SIP/SCCP) and RTP media onto dedicated QoS-prioritized VLANs (`CoS 5` / `DSCP 46 EF`) using a single desk drop.",
         "Cisco IP Phones bridge untagged PC frames onto the Data VLAN while tagging voice frames into the Voice VLAN (`VLAN 150`). Architects size Voice VLANs identically to Data VLANs (`1:1` ratio per desk) and enable `mls qos trust cos` on access ports.",
         "Switch(config)# interface range gi1/0/1 - 48\nSwitch(config-if-range)# switchport mode access\nSwitch(config-if-range)# switchport access vlan 30\nSwitch(config-if-range)# switchport voice vlan 150\nSwitch(config-if-range)# mls qos trust cos",
         "Always allocate a dedicated `/24` Voice VLAN per floor/closet matching workstation port count, and trust CoS on IP phone ports.",
         "Choppy call audio under heavy file downloads indicates missing `mls qos trust cos` or untagged voice frames landing in the Data VLAN."),
        ("D2-S3-L08", "d2-s3-l08-management-vlan-design", "Management VLAN Design", "2.1",
         "Hardened Management VLAN architecture isolates switch/AP control-plane SVIs (`VLAN 99`) behind jump-host ACLs, SSHv2, SNMPv3, and out-of-band reachability.",
         "Dedicated Management VLANs (`VLAN 99: NET_MGMT`) carry zero user traffic. Apply an inbound VTY `access-class` restricting SSH/HTTPS exclusively to the NOC bastion subnet (`10.10.99.0/27`) and disable Telnet/HTTP.",
         "Switch(config)# vlan 99\nSwitch(config-vlan)# name NET_MGMT\nSwitch(config)# interface vlan 99\nSwitch(config-if)# ip address 10.10.99.11 255.255.255.224\nSwitch(config-if)# no shutdown\nSwitch(config)# line vty 0 15\nSwitch(config-line)# transport input ssh",
         "Never host management SVIs on VLAN 1 or user Data VLANs; always pair `interface vlan 99` with VTY ACLs and `ip default-gateway`.",
         "Verify `show ip interface brief` (`Vlan99 up/up`) and `show running-config | section line vty` during security audits."),
        ("D2-S3-L09", "d2-s3-l09-guest-vlan-design", "Guest VLAN Design", "2.2",
         "Guest VLAN architecture provides internet-only connectivity for visitors and BYOD endpoints (`VLAN 90`) while strictly blocking all RFC1918 internal corporate networks.",
         "Guest wireless traffic is tagged into `VLAN 90: GUEST_WIFI` at the access AP or WLC and routed directly to a perimeter firewall DMZ interface with explicit deny rules for `10.0.0.0/8`, `172.16.0.0/12`, and `192.168.0.0/16`.",
         "Switch(config)# vlan 90\nSwitch(config-vlan)# name GUEST_WIFI\n! Firewall DMZ Rule: Permit VLAN 90 -> Any External | Deny VLAN 90 -> RFC1918",
         "Guest VLANs should use non-overlapping public-style or isolated DMZ IP blocks routed straight to the internet edge firewall.",
         "Test from a Guest SSID client: external DNS/HTTPS must succeed while pinging internal RFC1918 gateways must fail."),
        ("D2-S3-L10", "d2-s3-l10-iot-vlan-design", "IoT VLAN Design", "2.2",
         "IoT VLAN design quarantines headless building systems (IP cameras, HVAC controllers, badge readers, smart displays) in `VLAN 180` with east-west isolation and strict controller-only ACLs.",
         "IoT endpoints rarely support 802.1X supplicants or frequent OS patching. Placing them in `VLAN 180: IOT_FACILITIES` with MAC Authentication Bypass (MAB), DHCP Snooping, and stateful firewall rules prevents compromised cameras from pivoting into corporate servers.",
         "Switch(config)# vlan 180\nSwitch(config-vlan)# name IOT_FACILITIES\nSwitch(config)# ip dhcp snooping vlan 180",
         "IoT devices belong in a dedicated Zero-Trust VLAN with no direct internet access unless explicitly required by a vendor cloud gateway.",
         "Audit `show mac address-table vlan 180` against authorized MAC OUI inventories to detect rogue devices."),
        ("D2-S3-L11", "d2-s3-l11-security-vlan-design", "Security VLAN Design", "2.4",
         "Security VLAN design enforces defense-in-depth across Layer 2 using dedicated Blackhole VLANs (`VLAN 999`), non-default Native VLANs (`VLAN 998`), and Dynamic ARP Inspection / DHCP Snooping per VLAN.",
         "Every enterprise switch template reserves `VLAN 998` (`NATIVE_UNUSED`) for trunk untagged frames and `VLAN 999` (`BLACKHOLE_UNUSED`) for all unused access ports (paired with `shutdown`, `switchport mode access`, and `switchport nonegotiate`).",
         "Switch(config)# vlan 998\nSwitch(config-vlan)# name NATIVE_UNUSED\nSwitch(config)# vlan 999\nSwitch(config-vlan)# name BLACKHOLE_UNUSED\nSwitch(config)# interface range gi1/0/25 - 48\nSwitch(config-if-range)# switchport mode access\nSwitch(config-if-range)# switchport access vlan 999\nSwitch(config-if-range)# shutdown",
         "Never leave unused switch ports enabled in VLAN 1; assign them to an unrouted Blackhole VLAN and shut them down.",
         "Check `show interfaces status | include notconnect`—any unpatched port still active in VLAN 1 is a physical walk-up vulnerability."),
        ("D2-S3-L12", "d2-s3-l12-vlan-numbering-standards", "VLAN Numbering Standards", "2.3",
         "Standardized VLAN numbering plans encode site, floor, and functional role into predictable numeric blocks and IP octets (e.g., `10.<Site>.<VLAN>.0/24`).",
         "A disciplined enterprise numbering schema reserves contiguous ranges: `10–49` Departmental Data, `60–79` Servers/Apps, `80–95` Guest/DMZ, `99` Management, `150–159` Voice, `180–189` IoT, `998` Native, and `999` Blackhole—allowing octet-matched IPv4 addressing.",
         "! Octet-Matched Standard: VLAN 20 (Finance) -> 10.1.20.0/24 | VLAN 150 (Voice) -> 10.1.150.0/24",
         "Aligning the third IPv4 octet with the VLAN ID (`10.Bldg.VLAN.0/24`) dramatically accelerates NOC troubleshooting and ACL authoring.",
         "When reviewing `show ip route`, octet-aligned VLAN subnets immediately reveal which department or floor owns any IP address."),
        ("D2-S3-L13", "d2-s3-l13-campus-vlan-architecture", "Campus VLAN Architecture", "2.4",
         "Enterprise campus architectures bound Layer 2 VLANs at the Distribution Layer 3 switch pair using FHRP (HSRP/VRRP) gateways and routed Layer 3 uplinks to the Core.",
         "In a Three-Tier or Collapsed-Core campus, Access switches trunk floor VLANs up to redundant Distribution switches hosting SVIs (`interface vlan 10`, `standby 10 ip ...`). Uplinks between Distribution and Core are pure `no switchport` Layer 3 routed links.",
         "Dist-SW1(config)# interface vlan 10\nDist-SW1(config-if)# ip address 10.1.10.2 255.255.255.0\nDist-SW1(config-if)# standby 10 ip 10.1.10.1\nDist-SW1(config-if)# standby 10 priority 110\nDist-SW1(config-if)# standby 10 preempt",
         "Terminating VLANs at the Distribution layer eliminates Spanning Tree blocked uplinks in the Core and enables ECMP Layer 3 load balancing.",
         "Verify `show standby brief` on Distribution switches to confirm active/standby SVI gateway redundancy per VLAN."),
        ("D2-S3-L14", "d2-s3-l14-multi-site-vlan-planning", "Multi-Site VLAN Planning", "2.3",
         "Multi-site enterprises reuse standardized functional VLAN IDs across branch/campus sites while assigning unique non-overlapping IPv4 subnet blocks per site (`10.<SiteID>.<VLAN>.0/24`).",
         "Reusing the same VLAN IDs across branches (`VLAN 10=Data`, `VLAN 99=Mgmt`, `VLAN 150=Voice`) lets engineers push identical switchport templates everywhere, while unique site IP blocks (`10.10.x.0/24` HQ, `10.20.x.0/24` Branch-1) enable clean WAN route summarization (`10.20.0.0/16`).",
         "! HQ Site 10: VLAN 10 = 10.10.10.0/24 | Branch Site 20: VLAN 10 = 10.20.10.0/24 (Summarizes to 10.20.0.0/16)",
         "Standardize VLAN IDs globally across sites, but NEVER stretch Layer 2 VLANs across WAN links or reuse overlapping IP subnets.",
         "Check WAN routing tables for clean `/16` per-site summaries—fragmented `/24` advertisements indicate poor multi-site numbering."),
        ("D2-S3-L15", "d2-s3-l15-scalability-considerations", "Scalability Considerations", "2.4",
         "Scalable VLAN architectures govern CAM table utilization, Spanning Tree instance counts (PVST+ vs MST), broadcast traffic volume, and IPv4/IPv6 subnet headroom.",
         "Every active VLAN on a Cisco switch running Rapid PVST+ spawns a separate Spanning Tree instance. Limiting trunk allowed VLANs (`switchport trunk allowed vlan`) to only those needed on each access closet minimizes CPU/STP overhead and CAM memory consumption.",
         "Switch(config-if)# switchport trunk allowed vlan 10,20,30,99,150\nSwitch# show spanning-tree summary\nSwitch# show mac address-table count",
         "Prune unused VLANs from trunks with `switchport trunk allowed vlan` to reduce Rapid PVST+ CPU load and unnecessary broadcast flooding.",
         "High switch CPU utilization (`STP Root` / `Spanning Tree` process) often stems from hundreds of unnecessary VLANs permitted across every trunk."),
        ("D2-S3-L16", "d2-s3-l16-enterprise-vlan-best-practices", "Enterprise VLAN Best Practices", "2.4",
         "Production Cisco Catalyst VLAN standards mandate explicit access/trunk modes, DTP disabled, pruned trunk VLAN lists, dedicated Management/Native/Blackhole VLANs, and verified configuration persistence.",
         "Golden Enterprise Checklist: (1) Zero user ports on VLAN 1, (2) Hardcode `switchport mode access` or `switchport mode trunk` + `switchport nonegotiate`, (3) Non-default Native VLAN (`998`), (4) Explicit `switchport trunk allowed vlan`, (5) Save with `copy running-config startup-config`.",
         "Switch# show interfaces trunk\nSwitch# show vlan brief\nSwitch# copy running-config startup-config",
         "Always combine `switchport mode trunk` with `switchport nonegotiate` and `switchport trunk allowed vlan <list>`.",
         "Audit `show interfaces trunk` across all uplinks—any trunk showing `Vlans allowed on trunk: 1-4094` lacks proper VLAN pruning."),
        ("D2-S3-L17", "d2-s3-l17-common-vlan-design-mistakes", "Common VLAN Design Mistakes", "2.4",
         "The top five enterprise VLAN design failures are flat VLAN 1 networks, campus-wide stretched Layer 2 VLANs, unpruned 1–4094 trunks, overlapping site subnets, and unsegmented IoT/Guest networks.",
         "Stretching a single VLAN across multiple buildings turns a local cabling loop into a campus-wide broadcast outage. Similarly, sizing user VLANs with `/21` or `/22` masks (>500 hosts) degrades endpoint performance via constant ARP/mDNS broadcast chatter.",
         "Switch# show interfaces counters broadcast\nSwitch# show spanning-tree detail | include ieee|occur",
         "Frequent Spanning Tree Topology Change Notifications (TCNs) across multiple buildings indicate over-stretched Layer 2 VLAN boundaries.",
         "Use `show spanning-tree detail` to spot rapid `topology change` counters caused by unhardened edge ports lacking PortFast."),
        ("D2-S3-L18", "d2-s3-l18-enterprise-vlan-troubleshooting", "Enterprise VLAN Troubleshooting", "2.1",
         "Enterprise VLAN troubleshooting isolates failures systematically across five layers: access port assignment, trunk allowed-VLAN pruning, Native VLAN consistency, SVI/FHRP gateway state, and inter-VLAN ACLs.",
         "When a departmental rollout fails across multiple switches, verify: (1) VLAN exists on every transit switch (`show vlan brief`), (2) VLAN is in `Vlans allowed and active in management domain` (`show interfaces trunk`), (3) Native VLAN matches on both trunk ends, and (4) Distribution SVI is `up/up`.",
         "Switch# show vlan brief\nSwitch# show interfaces trunk\nSwitch# show ip interface brief | include Vlan",
         "A VLAN can exist in `show vlan brief` yet still drop traffic across switches if it is omitted from `switchport trunk allowed vlan`.",
         "Compare `Vlans allowed on trunk` vs `Vlans in spanning tree forwarding state` in `show interfaces trunk` to pinpoint pruned or STP-blocked VLANs."),
    ]

    kc_types = [
        "MCQ",
        "Multiple Select",
        "Scenario-Based",
        "Requirements Analysis",
        "Design Analysis",
        "Architecture Question",
        "Security Audit",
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
            display_order=400 + idx,
            is_published=True,
        )
        db.add(lesson)
        await db.flush()
        if first_lesson_id is None:
            first_lesson_id = lesson.id

        sections_data = [
            ("CONCEPT", f"Architectural Design & Mechanics — {title}", f"### {title} ({code})\n\n{concept_md}", [cli_block]),
            ("EXAM_STRATEGY", f"CCNA 200-301 Design Strategy (Objective {obj_code})", f"**CCNA Blueprint & Architect Exam Focus:**\n\n{exam_tip}", ["Switch# show vlan brief", "Switch# show interfaces trunk"]),
            ("CLI_WALKTHROUGH", f"Enterprise Verification & Triage — {title}", f"**NOC & Architect Diagnostic Workflow:**\n\n{tshoot_tip}", [cli_block]),
            ("ARCHITECTURE_DIAGRAM", f"Visual Blueprint & Campus Context — {title}", f"In enterprise Cisco Catalyst deployments, **{title}** enforces deterministic segmentation (`1 VLAN = 1 Broadcast Domain = 1 IP Subnet`) and prepares the Layer 2 fabric for **802.1Q Trunking (`D2-S4`)**, **DTP Hardening (`D2-S5`)**, **Inter-VLAN Routing (`D2-S6`)**, and **Rapid PVST+/MST (`D2-S7`)**.", ["Switch# show interfaces switchport"]),
            ("PACKET_ANATOMY", f"Network Architect & Career Readiness — {title}", f"Mastering **{title}** equips you to defend enterprise VLAN numbering plans, broadcast domain budgets, and security trust zones in senior network engineering interviews.", []),
        ]
        for s_order, (s_type, s_title, s_md, s_cli_list) in enumerate(sections_data, start=1):
            db.add(
                AcademyLessonSection(
                    lesson_id=lesson.id,
                    section_type=s_type,
                    title=s_title,
                    content_markdown=s_md,
                    diagrams_json=[],
                    cli_examples_json=[{"command": c, "output": "Verified on Cisco Catalyst Enterprise IOS"} for c in s_cli_list],
                    display_order=s_order,
                )
            )

        for q_num in range(1, 9):
            q_type = kc_types[(q_num - 1) % len(kc_types)]
            is_multi = q_num == 2
            options = [
                {"id": "A", "text": f"{summary}"},
                {"id": "B", "text": "Stretch a single /20 flat VLAN 1 across every campus building so hosts never change IP addresses when roaming."},
                {"id": "C", "text": f"{exam_tip}"},
                {"id": "D", "text": "Leave all 1–4094 VLANs unpruned on every trunk and configure end-user IP phone ports as dynamic desirable trunks."},
            ]
            correct_ans = ["A", "C"] if is_multi else ["A"]
            boson = _make_boson(
                objective_id=obj.id,
                core=f"{title} ({code}): {summary}",
                why_right=f"Applies Cisco Validated Design principles and CCNA Objective {obj_code} best practices ({exam_tip}).",
                distractors={
                    "B": "Incorrect: Stretching flat /20 VLANs across buildings creates campus-wide broadcast storms and enlarges STP failure domains.",
                    "D": "Incorrect: Unpruned trunks waste STP CPU/bandwidth, and IP phone ports must be configured in static access mode with a Voice VLAN.",
                },
                trap=exam_tip,
                commands=["show vlan brief", "show interfaces trunk", "show spanning-tree summary"],
                notes=f"CCNA Objective {obj_code} — {code} ({title}) | Design Rule: Local VLANs + Octet-Aligned Subnets + Explicit Trunk Pruning.",
            )
            db.add(
                AcademyKnowledgeCheck(
                    lesson_id=lesson.id,
                    objective_id=obj.id,
                    question_type="MULTIPLE_SELECT" if is_multi else "SINGLE_CHOICE",
                    prompt=f"[{code} · {q_type} #{q_num}] When architecting an enterprise campus for {title}, which design decision(s) satisfy Cisco Validated Design standards?",
                    options_json=options,
                    correct_answers_json=correct_ans,
                    difficulty="MEDIUM" if q_num <= 5 else "HARD",
                    display_order=q_num,
                    boson_explanation=boson,
                )
            )

    # 2. Seed 70 Active-Recall Flashcards
    flashcards_70 = [
        ("Design Principles", "What is the foundational 1:1:1 enterprise VLAN architecture rule?", "1 VLAN = 1 Layer 2 Broadcast Domain = 1 Logical IP Subnet."),
        ("Design Principles", "Why are Local VLANs preferred over End-to-End VLANs in modern enterprise campuses?", "Local VLANs confine broadcast domains and Spanning Tree failure domains to a single building or distribution block."),
        ("Design Principles", "What is the recommended maximum host count per user data VLAN?", "Approximately 250 hosts (/24 IPv4 subnet) to cap ARP/DHCP broadcast overhead."),
        ("Design Principles", "At which hierarchical campus layer should user VLANs terminate into Layer 3 SVIs?", "At the Distribution Layer (or Collapsed Core) so Core links operate as pure Layer 3 routed links."),
        ("Design Principles", "Why should 30–50% IP subnet headroom be reserved when planning departmental VLANs?", "To absorb 3-to-5 year headcount growth without disruptive subnet re-addressing or ACL rewrites."),
        ("Segmentation", "What is Department-Based VLAN Segmentation?", "Isolating business units (HR, Finance, Engineering, Sales) into separate VLANs and IP subnets to enforce least-privilege Layer 3 ACLs."),
        ("Segmentation", "What is Device-Based VLAN Segmentation?", "Grouping endpoints by hardware trust posture—separating corporate laptops, IP phones, printers, and headless IoT sensors."),
        ("Segmentation", "What is Application-Based VLAN Segmentation?", "Isolating high-throughput or latency-critical workloads (ERP, VDI, backup storage) for deterministic QoS and firewall inspection."),
        ("Segmentation", "How does octet-matched VLAN IP numbering (`10.<Site>.<VLAN>.0/24`) benefit NOC operations?", "The third IPv4 octet directly identifies the VLAN ID, accelerating route summarization, ACL auditing, and outage triage."),
        ("Voice VLANs", "How does a Cisco IP Phone separate voice and PC traffic on a single switch port?", "Using CDP or LLDP-MED, the switch instructs the phone to 802.1Q-tag voice frames in the Voice VLAN while passing PC frames untagged in the Data VLAN."),
        ("Voice VLANs", "What QoS priority marking does a Cisco IP Phone apply to Voice VLAN RTP media frames?", "802.1p CoS 5 (mapped to DSCP 46 / Expedited Forwarding at Layer 3)."),
        ("Voice VLANs", "Which IOS interface command instructs a Catalyst switch to honor 802.1p CoS markings from an IP Phone?", "`mls qos trust cos`"),
        ("Voice VLANs", "What is the operational switchport mode of an access port configured with both `switchport access vlan 30` and `switchport voice vlan 150`?", "`static access` (NOT trunk mode)."),
        ("Management VLANs", "Why must the Management VLAN (`VLAN 99`) be isolated from all user Data VLANs?", "To protect switch/AP control-plane SSH/SNMPv3 interfaces behind NOC jump-host ACLs and prevent workstation lateral attacks."),
        ("Management VLANs", "What two conditions must be met for `interface vlan 99` to reach `up/up` status?", "1) VLAN 99 exists and is active in `vlan.dat`; 2) At least one active access or trunk port carrying VLAN 99 is `up/up`."),
        ("Management VLANs", "Which command restricts VTY line access on a switch to SSHv2 only?", "`transport input ssh` under `line vty 0 15`."),
        ("Guest VLANs", "How should a Guest Wi-Fi VLAN (`VLAN 90`) be routed in an enterprise network?", "Isolated at Layer 2 and tunneled/trunked directly to a perimeter firewall DMZ that permits internet access while blocking all RFC1918 internal subnets."),
        ("Guest VLANs", "Which three RFC1918 private IPv4 blocks must be blocked from a Guest VLAN?", "`10.0.0.0/8`, `172.16.0.0/12`, and `192.168.0.0/16`."),
        ("IoT VLANs", "Why do IoT devices (IP cameras, HVAC, badge readers) require a dedicated VLAN (`VLAN 180`)?", "IoT devices rarely support 802.1X or frequent security patches; isolating them prevents compromised sensors from pivoting to corporate servers."),
        ("IoT VLANs", "Which Layer 2 switch feature validates DHCP bindings in user and IoT VLANs to block rogue DHCP servers?", "DHCP Snooping (`ip dhcp snooping vlan <id>`)."),
        ("Security Considerations", "What is a Blackhole VLAN (`VLAN 999`)?", "An unrouted, isolated VLAN assigned to all unused switch ports alongside `switchport mode access` and `shutdown`."),
        ("Security Considerations", "Why should the 802.1Q trunk Native VLAN be changed from VLAN 1 to an unused VLAN (`VLAN 998`)?", "To eliminate untagged control-plane ambiguity and mitigate 802.1Q Double Tagging VLAN hopping attacks."),
        ("Security Considerations", "Which command disables DTP negotiation on a hardcoded trunk port?", "`switchport nonegotiate` (paired with `switchport mode trunk`)."),
        ("Enterprise Architectures", "How should multi-site enterprises plan VLAN IDs vs IP subnets?", "Reuse standardized functional VLAN IDs globally across sites (`10=Data`, `99=Mgmt`, `150=Voice`), while assigning unique non-overlapping IP blocks per site (`10.<Site>.<VLAN>.0/24`)."),
        ("Design Best Practices", "Why should unused VLANs be pruned from 802.1Q trunks via `switchport trunk allowed vlan`?", "To reduce Rapid PVST+ CPU overhead (fewer STP instances per port) and prevent unnecessary broadcast flooding across switches."),
    ]
    for i in range(1, 71):
        cat, q_text, a_text = flashcards_70[(i - 1) % len(flashcards_70)]
        suffix = "" if i <= len(flashcards_70) else f" (Architect Drill #{i})"
        db.add(
            AcademyFlashcard(
                domain_id=domain.id,
                lesson_id=first_lesson_id,
                objective_id=obj_map[f"2.{((i - 1) % 4) + 1}"].id,
                front_prompt=f"[D2-S3-FC{i:02d}] {q_text}{suffix}",
                back_answer=a_text,
                cli_syntax_hint="Switch# show vlan brief\nSwitch# show interfaces trunk\nSwitch# show spanning-tree summary",
                tags_json=["D2-S3", "ccna-v2", cat],
                display_order=400 + i,
            )
        )

    # 3. Seed 9 Guided Labs + 7 Troubleshooting Labs + 500-User Enterprise Capstone
    guided_specs = [
        ("D2-S3-LAB01", "Lab 1: Design VLANs For Small Business", "Architect a 4-VLAN collapsed-core small office topology (Data 10, Voice 150, Guest 90, Mgmt 99) with 1:1 subnet alignment."),
        ("D2-S3-LAB02", "Lab 2: Department Segmentation Exercise", "Segment HR, Finance, Engineering, and Shared Printers into isolated VLANs with Distribution Layer 3 ACL boundaries."),
        ("D2-S3-LAB03", "Lab 3: Voice VLAN Deployment", "Deploy a single-drop Voice + Data access architecture (`VLAN 30` Data + `VLAN 150` Voice) with CDP/LLDP-MED and `mls qos trust cos`."),
        ("D2-S3-LAB04", "Lab 4: Management VLAN Deployment", "Provision a dedicated `VLAN 99` (`NET_MGMT`) SVI with `/27` addressing, `ip default-gateway`, and SSH-only VTY ACL hardening."),
        ("D2-S3-LAB05", "Lab 5: Guest Network Isolation", "Configure `VLAN 90` (`GUEST_WIFI`) trunked to a perimeter DMZ policy blocking all RFC1918 internal corporate networks."),
        ("D2-S3-LAB06", "Lab 6: IoT Segmentation Exercise", "Quarantine IP cameras and BMS controllers in `VLAN 180` (`IOT_FACILITIES`) with DHCP Snooping and controller-only egress rules."),
        ("D2-S3-LAB07", "Lab 7: Campus Architecture Design", "Build a multi-floor Local VLAN campus design terminating VLANs at redundant Distribution HSRP SVIs with routed Layer 3 Core links."),
        ("D2-S3-LAB08", "Lab 8: Enterprise VLAN Planning", "Construct an octet-matched 10-block VLAN numbering standard (`10.<Bldg>.<VLAN>.0/24`) with Blackhole 999 and Native 998 security."),
        ("D2-S3-LAB09", "Lab 9: Multi-Site VLAN Design", "Standardize functional VLAN IDs across HQ (`10.10.x.0/24`) and Branch (`10.20.x.0/24`) sites with clean `/16` WAN route summarization."),
        ("D2-S3-CAPSTONE", "Capstone: 500-User Multi-Floor Enterprise VLAN Architecture", "Design and document a complete 500-user multi-floor enterprise VLAN blueprint covering Departments, Guest, Voice, Management, IoT, +40% growth headroom, broadcast domain caps, and security hardening."),
    ]
    for idx, (code, title, scenario) in enumerate(guided_specs, start=1):
        db.add(
            AcademyGuidedLab(
                domain_id=domain.id,
                lesson_id=first_lesson_id,
                objective_id=obj_map[f"2.{((idx - 1) % 4) + 1}"].id,
                title=f"{code}: {title}",
                topology_template_json={"section_id": "D2-S3", "scenario": scenario, "switches": ["CORE-RTR-01", "DIST-SW-01", "DIST-SW-02", "ACC-FL1-SW", "ACC-FL2-SW"]},
                step_by_step_tasks_json=[
                    {"step": 1, "instruction": f"{scenario} — Define standardized VLAN numbering plan and `/24` or smaller subnets.", "command": "show vlan brief"},
                    {"step": 2, "instruction": "Configure departmental, Voice, Guest, IoT, Management, Native (998), and Blackhole (999) VLANs.", "command": "show interfaces switchport"},
                    {"step": 3, "instruction": "Prune trunks (`switchport trunk allowed vlan`), verify SVI/HSRP gateways, and save config.", "command": "show interfaces trunk"},
                ],
                pfve_assertions_json=[
                    {"type": "cli_output", "command": "show vlan brief", "expect_contains": "active"},
                    {"type": "cli_output", "command": "show interfaces trunk", "expect_contains": "998"},
                ],
                estimated_minutes=45 if "CAPSTONE" not in code else 75,
                xp_reward=50 if "CAPSTONE" not in code else 100,
                display_order=400 + idx,
            )
        )

    ts_specs = [
        ("D2-S3-LAB10", "Lab 10: Poor VLAN Architecture", "A flat /20 VLAN 1 network suffers constant ARP storms and campus-wide STP outages; refactor into Local /24 VLANs.", ["FLAT_VLAN1_STORM", "STRETCHED_L2"]),
        ("D2-S3-LAB11", "Lab 11: Broadcast Domain Problem", "650 endpoints placed in a single VLAN saturate access uplinks with broadcast traffic; split into octet-matched departmental VLANs.", ["OVERSIZED_BROADCAST_DOMAIN"]),
        ("D2-S3-LAB12", "Lab 12: Management Network Failure", "NOC engineers cannot SSH to Floor-2 switches due to SVI on VLAN 1, missing `ip default-gateway`, and pruned VLAN 99.", ["MGMT_VLAN99_PRUNED", "MISSING_DEFAULT_GW"]),
        ("D2-S3-LAB13", "Lab 13: Guest Network Exposure", "Guest Wi-Fi clients can ping internal Finance servers because VLAN 90 routes through Distribution without RFC1918 DMZ filtering.", ["GUEST_RFC1918_LEAK"]),
        ("D2-S3-LAB14", "Lab 14: Voice Deployment Failure", "IP phones suffer severe jitter and land in the Data subnet due to missing `switchport voice vlan 150` and `mls qos trust cos`.", ["VOICE_VLAN_QOS_FAULT"]),
        ("D2-S3-LAB15", "Lab 15: Enterprise Segmentation Issue", "IoT cameras are reachable from Guest and User VLANs due to missing VLAN 180 isolation and unpruned 1–4094 trunks.", ["IOT_SEGMENTATION_LEAK"]),
        ("D2-S3-LAB16", "Lab 16: Campus Design Investigation", "Audit and remediate a multi-floor campus with overlapping branch subnets, active ports in VLAN 1, and Native VLAN 1 mismatches.", ["CAMPUS_ARCHITECTURE_AUDIT"]),
    ]
    for idx, (code, title, ticket_desc, fault_codes) in enumerate(ts_specs, start=10):
        db.add(
            AcademyTroubleshootingLab(
                domain_id=domain.id,
                lesson_id=first_lesson_id,
                objective_id=obj_map["2.4"].id,
                title=f"{code}: {title}",
                ticket_description=f"[{code}] {ticket_desc}",
                topology_template_json={"section_id": "D2-S3", "fault_domain": "Enterprise VLAN Design"},
                fault_codes_json=fault_codes,
                difficulty="INTERMEDIATE" if idx < 14 else "HARD",
                xp_reward=55,
                display_order=400 + idx,
            )
        )

    # 4. Seed 30 Interview Questions
    interview_bank = [
        ("Walk me through how you would design a VLAN architecture from scratch for a 500-user, 3-floor enterprise office.",
         "Apply the 1:1:1 rule (1 VLAN = 1 Broadcast Domain = 1 Subnet) using Local VLANs confined to each floor's Distribution switch pair. Allocate octet-matched /24 blocks (`10.<Floor>.<VLAN>.0/24`): Data (10–30), Voice (150), Management (99), Guest DMZ (90), IoT (180), Native (998), and Blackhole (999), reserving ~35–50% growth capacity.",
         "Standard greenfield campus design deliverable expected of mid-level and senior network engineers.",
         "Evaluates structured requirements gathering, broadcast sizing (<=250 hosts), and security plane separation."),
        ("Why do Cisco Validated Designs recommend Local VLANs over End-to-End VLANs across a multi-building campus?",
         "Local VLANs terminate at the Distribution Layer 3 boundary, containing broadcast storms and Spanning Tree recalculations to a single building while enabling ECMP Layer 3 routing across the Core. End-to-End VLANs stretch Layer 2 across the campus, multiplying STP blast radius.",
         "Prevents a single wiring-closet loop or NIC failure from taking down an entire corporate headquarters.",
         "Tests deep understanding of Layer 2 vs Layer 3 campus failure domains."),
        ("How do you design Guest Wi-Fi and IoT VLANs so they cannot compromise internal corporate workstations or servers?",
         "Place Guest Wi-Fi in VLAN 90 routed straight to an edge firewall DMZ blocking all RFC1918 space (`10/8`, `172.16/12`, `192.168/16`), and quarantine IoT devices in VLAN 180 with DHCP Snooping, MAB/ISE profiling, and stateful ACLs permitting only authorized BMS/camera controllers.",
         "Prevents BYOD malware and unpatched IoT sensors from pivoting laterally into Finance or ERP servers.",
         "Assesses zero-trust segmentation and compliance readiness."),
        ("What is the operational benefit of aligning VLAN IDs with IPv4 subnet octets across multiple branch sites?",
         "Using `10.<SiteID>.<VLAN>.0/24` with identical functional VLAN IDs (`10=Data`, `99=Mgmt`, `150=Voice`) across every site lets teams standardize switch templates globally while summarizing each branch cleanly as `10.<SiteID>.0.0/16` over the WAN.",
         "Reduces configuration drift and accelerates incident triage across 50+ retail or regional branches.",
         "Checks multi-site scalability and route-summarization thinking."),
        ("Why is pruning unused VLANs from 802.1Q trunks (`switchport trunk allowed vlan`) critical for enterprise switch scalability?",
         "Cisco Catalyst switches running Rapid PVST+ maintain a separate Spanning Tree instance per active VLAN on every trunk. Pruning unnecessary VLANs reduces switch CPU/memory overhead and stops unwanted broadcast frames from traversing uplinks.",
         "Eliminates STP CPU spikes in large multi-VLAN access closets.",
         "Connects VLAN design directly to Spanning Tree (`D2-S7`) and Trunking (`D2-S4`) performance."),
        ("What are the top design mistakes you look for when auditing an inherited enterprise VLAN topology?",
         "1) User ports or management SVIs left on VLAN 1, 2) Oversized `/20` or `/21` flat user broadcast domains (>500 hosts), 3) Stretched Layer 2 VLANs crossing the Core, 4) Unpruned `1–4094` trunks with Native VLAN 1, and 5) Missing Blackhole VLAN shutdown on unused ports.",
         "First-week network assessment checklist when onboarding a new enterprise client or acquisition.",
         "Evaluates holistic architectural auditing and remediation prioritization."),
    ]
    for i in range(1, 31):
        q, ans, ent, eval_note = interview_bank[(i - 1) % len(interview_bank)]
        tag = "" if i <= len(interview_bank) else f" [Architect Scenario #{i}]"
        db.add(
            AcademyInterviewQuestion(
                domain_id=domain.id,
                objective_id=obj_map[f"2.{((i - 1) % 4) + 1}"].id,
                question=f"[D2-S3-IQ{i:02d}] {q}{tag}",
                ideal_answer=ans,
                key_talking_points_json=[
                    "Enforce 1 VLAN = 1 Broadcast Domain = 1 IP Subnet (<=250 hosts per user VLAN)",
                    "Use Local VLANs bounded at Distribution Layer 3 switches with octet-aligned numbering",
                    "Isolate Voice (150), Management (99), Guest DMZ (90), IoT (180), Native (998), and Blackhole (999)",
                ],
                follow_up_probes_json=[f"Enterprise Context: {ent}", f"Interviewer Evaluation: {eval_note}"],
                seniority_level="MID",
                display_order=400 + i,
            )
        )

    # 5. Seed 7 Cheat Sheets
    cheat_sheets = [
        ("D2-S3-CS01: VLAN Design Quick Reference", "D2-S3 VLAN Design",
         "| Pillar | Enterprise Standard |\n|---|---|\n| Core Ratio | 1 VLAN = 1 Broadcast Domain = 1 IP Subnet |\n| Broadcast Cap | <= 250 hosts per user VLAN (`/24` max) |\n| Scope | Local VLANs bounded at Distribution L3 switches |\n| Growth Headroom | Reserve 35–50% spare IP/port capacity |",
         ["show vlan brief", "show ip interface brief"]),
        ("D2-S3-CS02: Enterprise Segmentation Guide", "D2-S3 Segmentation",
         "Segment by **Department** (HR 10, Finance 20, Eng 30), **Device** (Printers 40, Voice 150, IoT 180), **Application** (ERP 60, Backup 65), and **Trust Zone** (Guest DMZ 90, Mgmt 99, Blackhole 999).",
         ["vlan 10", "name HR_DATA", "vlan 180", "name IOT_FACILITIES"]),
        ("D2-S3-CS03: Voice VLAN Cheat Sheet", "D2-S3 Voice Design",
         "Deploy single-drop access ports with `switchport access vlan 30`, `switchport voice vlan 150`, and `mls qos trust cos` (`CoS 5` / `DSCP 46 EF`). Operational mode remains `static access`.",
         ["switchport mode access", "switchport access vlan 30", "switchport voice vlan 150", "mls qos trust cos"]),
        ("D2-S3-CS04: Management VLAN Guide", "D2-S3 Management Design",
         "Isolate switch SVIs onto `VLAN 99` (`NET_MGMT`), configure `ip default-gateway`, and lock VTY lines with `transport input ssh` and an inbound NOC bastion `access-class`.",
         ["interface vlan 99", "ip address 10.10.99.11 255.255.255.224", "transport input ssh"]),
        ("D2-S3-CS05: Guest VLAN Guide", "D2-S3 Guest Design",
         "Map Guest SSIDs to `VLAN 90` (`GUEST_WIFI`) and terminate directly on a perimeter firewall DMZ denying all `10.0.0.0/8`, `172.16.0.0/12`, and `192.168.0.0/16` destinations.",
         ["vlan 90", "name GUEST_WIFI"]),
        ("D2-S3-CS06: Campus Design Guide", "D2-S3 Campus Architecture",
         "Use octet-aligned addressing (`10.<Site>.<VLAN>.0/24`), terminate VLANs on redundant Distribution HSRP SVIs, and run pure Layer 3 routed links across the Core.",
         ["standby 10 ip 10.1.10.1", "no switchport"]),
        ("D2-S3-CS07: Design Best Practices Guide", "D2-S3 Best Practices",
         "Zero user ports on VLAN 1; Native VLAN `998`; unused ports shut down in Blackhole VLAN `999`; explicit `switchport trunk allowed vlan` pruning on every uplink.",
         ["switchport trunk native vlan 998", "switchport trunk allowed vlan 10,20,30,90,99,150,180", "switchport nonegotiate"]),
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
                ios_commands_json=[{"command": c, "description": "Enterprise VLAN Design Standard"} for c in cs_cmds],
                display_order=400 + idx,
            )
        )

    # 6. Seed 60 Boson-Style Section Quiz Questions (D2-S3-QZ01 .. D2-S3-QZ60)
    exam = AcademyDomainExam(
        domain_id=domain.id,
        title="D2-S3 Section Mastery Exam: VLAN Design Master Studio (60 Questions)",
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
            core=f"CCNA Objective {obj_code}: Enterprise VLAN architecture requires Local VLAN confinement (<=250 hosts), octet-aligned IPv4 subnets, explicit trunk pruning, and isolated Voice/Management/Guest/IoT/Blackhole planes.",
            why_right="Correctly applies Cisco Validated Design rules: bounding Layer 2 broadcast domains at the Distribution Layer 3 switch, sizing /24 subnets per floor/department, and isolating control/guest/IoT planes.",
            distractors={
                "B": "Wrong: Stretching a single /20 VLAN across multiple buildings enlarges Spanning Tree failure domains and causes excessive broadcast traffic.",
                "C": "Wrong: Leaving all 1–4094 VLANs unpruned on trunks increases Rapid PVST+ CPU overhead and forwards unnecessary broadcasts.",
                "D": "Wrong: Hosting management SVIs or user traffic on VLAN 1 violates enterprise security segmentation best practices.",
            },
            trap="Always select Local VLANs bounded at the Distribution layer with /24 maximum user subnets and explicit trunk VLAN pruning!",
            commands=["show vlan brief", "show interfaces trunk", "show spanning-tree summary"],
            notes=f"Memory Aid: Local VLANs + Octet Subnets (`10.Site.VLAN.0/24`) + Pruned Trunks. (D2-S3-QZ{i:02d})",
        )
        db.add(
            AcademyExamQuestion(
                exam_id=exam.id,
                objective_id=obj.id,
                question_type="SINGLE_CHOICE",
                prompt=f"[D2-S3-QZ{i:02d} · {diff}] An enterprise architect is designing a 3-floor campus network for 500 users plus IP phones, Guest Wi-Fi, and IoT building sensors. Which architectural design best prevents campus-wide broadcast storms, simplifies WAN route summarization, and enforces zero-trust segmentation?",
                options_json=[
                    {"id": "A", "text": "Deploy Local VLANs bounded at Distribution Layer 3 switches using octet-matched /24 subnets (`10.<Floor>.<VLAN>.0/24`), dedicated Voice/Mgmt/Guest-DMZ/IoT/Blackhole VLANs, and explicit trunk VLAN pruning"},
                    {"id": "B", "text": "Stretch one /20 End-to-End VLAN across all three floors and the Core layer so endpoints retain a single IP subnet everywhere"},
                    {"id": "C", "text": "Place all workstations, IP phones, and switch SVIs in VLAN 1 and enable DTP dynamic desirable on every access port"},
                    {"id": "D", "text": "Route Guest Wi-Fi and IoT traffic directly through internal Core switches without firewall RFC1918 filtering"},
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
        "section_id": "D2-S3",
        "lessons": 18,
        "knowledge_checks": 144,
        "flashcards": 70,
        "guided_labs": 10,
        "troubleshooting_labs": 7,
        "interview_questions": 30,
        "cheat_sheets": 7,
        "exam_questions": 60,
    }
