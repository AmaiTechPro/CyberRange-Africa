"""Seed data generator for CyberRange Academy V2 — Domain 1 Section 5 (D1-S5: IPv4 Mastery Studio)."""

LESSON_TITLES_D1_S5 = [
    "Introduction to IPv4",
    "Binary Fundamentals for Networking",
    "IPv4 Address Structure",
    "Network vs Host Portion",
    "Subnet Masks",
    "CIDR Prefix Lengths",
    "Network Addresses",
    "Broadcast Addresses",
    "Usable Host Ranges",
    "Default Gateway Concepts",
    "Public IPv4 Addressing",
    "Private IPv4 Addressing",
    "APIPA Addressing",
    "RFC1918 Deep Dive",
    "Subnetting Fundamentals",
    "Subnetting Shortcuts",
    "FLSM",
    "VLSM Foundations",
    "Route Summarization Foundations",
    "Real Enterprise Addressing Design",
]

GUIDED_LABS_D1_S5 = [
    ("Lab 1", "Explore IPv4 Addresses", "Inspect IPv4 octets, dotted-decimal notation, and 32-bit structure across hosts and interfaces."),
    ("Lab 2", "Convert Decimal To Binary", "Convert octets between 0–255 decimal and 8-bit binary using positional weights 128..1."),
    ("Lab 3", "Identify Network And Host Portions", "Separate network prefix bits from host bits given a subnet mask or /prefix."),
    ("Lab 4", "Calculate Network Addresses", "Perform bitwise AND between an IPv4 address and subnet mask to derive the network ID."),
    ("Lab 5", "Calculate Broadcast Addresses", "Set all host bits to 1 to determine the directed broadcast address of any subnet."),
    ("Lab 6", "Determine Usable Host Ranges", "Compute first and last usable host IPs and usable host count (2^h - 2)."),
    ("Lab 7", "Private vs Public Address Identification", "Classify RFC1918 private blocks, loopback, APIPA (169.254.0.0/16), and public routable addresses."),
    ("Lab 8", "Subnetting Workshop", "Carve subnets cleanly to meet host requirements without wasting address space."),
    ("Lab 9", "Build Address Plan For Small Business", "Design a complete small-business IPv4 subnetting plan for LANs, management, and WAN links."),
]

TROUBLESHOOTING_LABS_D1_S5 = [
    ("Lab 10", "Wrong Subnet Mask", "Diagnose unreachable subnet peers caused by mismatched subnet masks on hosts or SVIs."),
    ("Lab 11", "Wrong Default Gateway", "Fix off-subnet connectivity failures caused by an incorrect or unreachable default gateway IP."),
    ("Lab 12", "Overlapping Networks", "Resolve routing blackholes and duplicate-IP conflicts caused by overlapping CIDR/subnet blocks."),
    ("Lab 13", "Incorrect Host Range", "Correct host assignments mistakenly placed on the network ID or broadcast address."),
    ("Lab 14", "Wrong Broadcast Address", "Fix subnet boundary errors and broadcast/host miscalculations in ACLs and DHCP pools."),
    ("Lab 15", "Enterprise Addressing Failure", "Remediate multi-site IPv4 exhaustion, summarization leaks, and misrouted subnets."),
]

CHEAT_SHEETS_D1_S5 = [
    "IPv4 Quick Reference",
    "Subnetting Quick Reference",
    "CIDR Quick Reference",
    "Private/Public Reference",
    "FLSM Quick Reference",
    "VLSM Quick Reference",
]


def build_d1_s5_bundle():
    lessons = []
    knowledge_checks = []
    for idx, title in enumerate(LESSON_TITLES_D1_S5, start=1):
        code = f"D1-S5-L{idx:02d}"
        lessons.append({
            "code": code,
            "slug": f"d1-s5-lesson-{idx:02d}",
            "title": title,
            "summary": f"Master {title} for CCNA 200-301 Domain 1 (IPv4 Mastery Studio — 300 XP · IPv4 Architect I).",
            "sections": [
                {
                    "id": f"{code}-sec-1",
                    "section_type": "CONCEPT",
                    "title": f"{title}: Core Architecture & Mechanics",
                    "content_markdown": f"### {title}\n\n**Objective:** Build deterministic IPv4 reasoning for *{title}* across enterprise routers, switches, and endpoints.\n\n- **32-bit IPv4 structure** divided into four 8-bit octets\n- **Control-plane & forwarding alignment** with CCNA 1.6–1.9",
                },
                {
                    "id": f"{code}-sec-2",
                    "section_type": "EXAM_ALERT",
                    "title": f"Exam Alert: {title} Traps & Verification",
                    "content_markdown": "### Exam Alert\n\nVerify prefix boundaries, usable host counts (`2^h - 2`), and subnet edges before selecting an answer.",
                    "cli_examples_json": [
                        {"title": "Cisco IOS IP Interface Check", "commands": "show ip interface brief\nshow ip route"}
                    ],
                },
            ],
        })
        for q in range(1, 9):
            knowledge_checks.append({
                "id": f"{code}-KC-{q:02d}",
                "lesson_code": code,
                "prompt": f"[{title}] Scenario Question {q}: Which statement accurately applies to {title}?",
                "options": [
                    {"key": "A", "text": "Bitwise AND of IP and subnet mask yields the Network ID; host bits set to 1 yield Broadcast."},
                    {"key": "B", "text": "Subnet masks always use contiguous 1s followed by 0s in standard IPv4 addressing."},
                    {"key": "C", "text": "Default gateway must reside inside the host's local subnet."},
                    {"key": "D", "text": "RFC1918 addresses are not routed across the public internet without NAT."},
                ],
                "correct_keys": ["A"],
                "explanation": f"In {title}, network/host boundaries are governed by the mask/prefix length.",
                "why_wrong": "Distractors misstate mask contiguity, gateway subnet membership, or NAT/RFC1918 routing rules.",
                "exam_tip": "Always convert the interesting octet to binary or block size first.",
                "real_world_relevance": "Prevents IP conflicts, wrong gateways, and unreachable subnets in production.",
                "troubleshooting_relevance": "Start with `show ip interface brief` and `ping` local gateway.",
            })

    flashcards = [
        {
            "id": f"FC-D1-S5-{i:02d}",
            "topic": ["Binary", "Decimal", "IPv4 Structure", "Subnetting", "CIDR", "FLSM", "VLSM", "Private IPs", "APIPA", "Network IDs", "Broadcast IDs", "Default Gateway"][i % 12],
            "front_prompt": f"IPv4 Flashcard #{i}: Explain rule/calculation #{i} in IPv4 addressing & subnetting.",
            "back_answer": f"Deterministic answer #{i}: Check block size (`256 - mask_octet`), network ID, first/last usable host, and broadcast ID.",
            "cli_syntax_hint": "show ip interface brief | include GigabitEthernet",
        }
        for i in range(1, 61)
    ]

    labs = [
        {"id": f"LAB-{i:02d}", "kind": "GUIDED", "code": code, "title": name, "objective": obj}
        for i, (code, name, obj) in enumerate(GUIDED_LABS_D1_S5, start=1)
    ] + [
        {"id": f"LAB-{i:02d}", "kind": "TROUBLESHOOTING", "code": code, "title": name, "objective": obj}
        for i, (code, name, obj) in enumerate(TROUBLESHOOTING_LABS_D1_S5, start=10)
    ]

    interview_questions = [
        {
            "id": f"IQ-D1-S5-{i:02d}",
            "seniority": "Junior / NOC / Network Engineer",
            "question": f"IPv4 Interview Question #{i}: How do you design, subnet, or troubleshoot IPv4 addressing in scenario #{i}?",
            "ideal_answer": "State subnet mask/CIDR, calculate host capacity, verify gateway & broadcast boundaries, and validate with `show ip interface brief` and `show ip route`.",
            "enterprise_perspective": "Prevents address exhaustion, overlapping subnets, and silent blackholes across campus/branch sites.",
            "what_interviewer_tests": "Speed, accuracy, structured troubleshooting, and clear communication under pressure.",
        }
        for i in range(1, 31)
    ]

    cheat_sheets = [
        {"id": f"CS-D1-S5-{i:02d}", "title": title, "category": "IPv4 Mastery Studio"}
        for i, title in enumerate(CHEAT_SHEETS_D1_S5, start=1)
    ]

    section_quiz = [
        {
            "id": f"QZ-D1-S5-{i:02d}",
            "prompt": f"Section Quiz Question {i}: Determine the subnetting/IPv4 outcome for scenario {i}.",
            "options": [
                {"key": "A", "text": "Primary IPv4 subnetting & routing outcome"},
                {"key": "B", "text": "Incorrect host range or off-subnet gateway"},
                {"key": "C", "text": "Mismatched mask or overlapping CIDR block"},
                {"key": "D", "text": "Unrouted RFC1918 block exposed directly without NAT"},
            ],
            "correct_keys": ["A"],
            "boson_explanation": {
                "correct_answer": "A",
                "why_correct": "Matches IPv4 prefix math, host bounds, and forwarding rules.",
                "why_wrong_options": {
                    "B": "Places host outside valid usable range or wrong subnet.",
                    "C": "Causes mask mismatch or overlapping routes.",
                    "D": "Violates public routing / RFC1918 NAT handling.",
                },
                "exam_tip": "Double-check `/30` vs `/29` vs `/28` usable host counts (`2^h - 2`).",
                "memory_aid": "Network = lowest, Usable = Network+1 .. Broadcast-1, Broadcast = highest.",
                "real_world_application": "Campus VLAN segmentation, branch WAN links, and IPAM planning.",
                "troubleshooting_perspective": "Verify IP, mask, and gateway on both endpoints and SVI/router interface.",
                "related_ccna_objective": "Domain 1 (1.6–1.9)",
            },
        }
        for i in range(1, 61)
    ]

    capstone = {
        "id": "CAP-D1-S5",
        "title": "Design IPv4 Addressing For A Growing Company",
        "xp_reward": 300,
        "badge_reward": "IPv4 Architect I",
        "segments": [
            "Headquarters",
            "Branch Office",
            "Guest Network",
            "Server Network",
            "Management Network",
            "Future Growth",
        ],
        "completion_requirements": [
            "Complete All Lessons",
            "Complete Flashcards",
            "Complete Labs",
            "Complete Troubleshooting Labs",
            "Complete Interview Questions",
            "Pass Subnetting Engine",
            "Score >= 80% On Quiz",
            "Complete Capstone",
        ],
    }

    return {
        "section_id": "D1-S5",
        "domain": "Network Fundamentals",
        "title": "IPv4 Mastery Studio",
        "difficulty": "Beginner to Advanced",
        "estimated_duration": "8-10 Hours",
        "xp_reward": 300,
        "badge_reward": "IPv4 Architect I",
        "lessons": lessons,
        "knowledge_checks": knowledge_checks,
        "flashcards": flashcards,
        "labs": labs,
        "subnetting_challenges_count": 100,
        "interview_questions": interview_questions,
        "cheat_sheets": cheat_sheets,
        "section_quiz": section_quiz,
        "capstone": capstone,
    }
