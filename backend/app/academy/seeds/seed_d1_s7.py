"""
CyberRange Academy CCNA V2 — Domain 1, Section 7 (D1-S7): ARP and ICMP Master Studio
CCNA 200-301 Blueprint: 1.11, 1.12, 1.13, 1.14, 1.15
XP Reward: 250 XP | Badge: Neighbor Discovery Specialist I
Strict Ownership: academy_version='ccna-v2', domain='D1', section_id='D1-S7'
"""

D1_S7_SECTION_MANIFEST = {
    "academy_version": "ccna-v2",
    "domain": "D1",
    "domain_title": "Network Fundamentals",
    "section_id": "D1-S7",
    "title": "ARP and ICMP Master Studio",
    "difficulty": "Intermediate",
    "estimated_duration": "6-8 Hours",
    "xp_reward": 250,
    "badge_reward": "Neighbor Discovery Specialist I",
    "prerequisites": ["D1-S4", "D1-S5", "D1-S6"],
    "blueprint_mapping": ["1.11", "1.12", "1.13", "1.14", "1.15"],
    "simulators": [
        "ARPVisualizer",
        "ARPTableExplorer",
        "MACResolutionSimulator",
        "ICMPPacketExplorer",
        "PingSimulator",
        "TracerouteSimulator",
        "NeighborDiscoverySimulator",
        "ICMPv6Analyzer",
        "PacketJourneyExplorer",
        "ConnectivityTroubleshooter",
    ],
    "capstone_id": "D1-S7-CAPSTONE",
}

LESSONS_17 = [
    ("D1-S7-L01", "Introduction to ARP", "Mapping IPv4 Layer 3 addresses to Ethernet Layer 2 MAC addresses on local broadcast domains."),
    ("D1-S7-L02", "ARP Requests", "Broadcast Ethernet frames (ff:ff:ff:ff:ff:ff, EtherType 0x0806) querying target IPv4 ownership."),
    ("D1-S7-L03", "ARP Replies", "Unicast Ethernet frames returning the target MAC address to the requesting sender."),
    ("D1-S7-L04", "ARP Tables", "Dynamic IP-to-MAC cache aging timers, static entries, and 'show ip arp' / 'arp -a' inspection."),
    ("D1-S7-L05", "Gratuitous ARP", "Self-targeted ARP announcements used for duplicate IP detection and neighbor cache updates."),
    ("D1-S7-L06", "ARP Troubleshooting", "Diagnosing incomplete ARP entries, VLAN mismatches, proxy ARP side effects, and ARP spoofing indicators."),
    ("D1-S7-L07", "Introduction to ICMP", "Network-layer diagnostic and error control protocol (IP protocol 1) supporting reachability testing."),
    ("D1-S7-L08", "ICMP Message Types", "Distinguishing ICMP error messages (Destination Unreachable, Time Exceeded) from informational queries."),
    ("D1-S7-L09", "Echo Request and Echo Reply", "ICMP Type 8 / Code 0 and Type 0 / Code 0 round-trip verification mechanics."),
    ("D1-S7-L10", "Destination Unreachable", "ICMP Type 3 codes (network, host, port unreachable) and routing/ACL failure diagnostics."),
    ("D1-S7-L11", "TTL Exceeded", "ICMP Type 11 / Code 0 generated when IPv4 TTL reaches zero in transit or routing loops occur."),
    ("D1-S7-L12", "Ping Fundamentals", "Interpreting ping output, RTT latency, packet loss, and Cisco IOS response symbols (!, ., U)."),
    ("D1-S7-L13", "Traceroute Fundamentals", "Hop-by-hop path discovery using incrementally increasing TTL (1, 2, 3...) and ICMP Time Exceeded."),
    ("D1-S7-L14", "Neighbor Discovery Overview", "How IPv6 NDP replaces ARP, Router Discovery, and Redirects over ICMPv6 without Layer 2 broadcast."),
    ("D1-S7-L15", "ICMPv6 Fundamentals", "Next Header 58 architecture, Mandatory ICMPv6 in IPv6, and Path MTU Discovery (Packet Too Big)."),
    ("D1-S7-L16", "Neighbor Discovery Messages", "ICMPv6 Types 133-137 (RS, RA, NS, NA, Redirect), Solicited-Node multicast, and DAD."),
    ("D1-S7-L17", "Enterprise Troubleshooting Workflows", "Systematic host -> switch -> gateway -> remote device fault isolation across IPv4 and IPv6."),
]

D1_S7_LESSONS = [
    {"id": c, "section_id": "D1-S7", "domain": "D1", "academy_version": "ccna-v2", "lesson_number": i, "title": t, "summary": s}
    for i, (c, t, s) in enumerate(LESSONS_17, start=1)
]

KC_TYPES = ["MCQ", "Multi Select", "Matching", "Scenario-Based", "Troubleshooting", "Packet Analysis", "ARP Analysis", "ICMP Analysis"]

D1_S7_KNOWLEDGE_CHECKS = [
    {
        "id": f"D1-S7-KC-{li:02d}-{qi:02d}",
        "section_id": "D1-S7",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "lesson_id": lc,
        "question_type": qt,
        "prompt": f"[{qt}] {lt}: Verify host-to-host delivery behavior #{qi} for {ls}",
        "correct_answer": f"Verified ARP/ICMP/NDP behavior for {lt} (Item {qi})",
        "detailed_explanation": f"Explains how {lt} operates across host, switch, default gateway, and remote destination.",
        "why_wrong_options_are_wrong": "Incorrect choices confuse Layer 2 MAC forwarding with Layer 3 IP addressing or ignore ICMPv6 NDP.",
        "exam_tip": "CCNA 1.11-1.15 Tip: Remote destinations still use the Default Gateway's MAC address in the Ethernet header.",
        "troubleshooting_perspective": "Validate with 'show ip arp', 'show ipv6 neighbors', 'ping', and 'traceroute'.",
        "enterprise_relevance": f"Critical for rapid enterprise incident triage in {lt}.",
    }
    for li, (lc, lt, ls) in enumerate(LESSONS_17, start=1)
    for qi, qt in enumerate(KC_TYPES, start=1)
]

FC_TOPICS = ["ARP", "ARP Tables", "MAC Resolution", "ICMP", "ICMP Types", "Ping", "Traceroute", "ICMPv6", "Neighbor Discovery", "Default Gateway Discovery"]
D1_S7_FLASHCARDS = [
    {
        "id": f"D1-S7-FC{i:02d}",
        "section_id": "D1-S7",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "topic": FC_TOPICS[(i - 1) % len(FC_TOPICS)],
        "front": f"{FC_TOPICS[(i - 1) % len(FC_TOPICS)]} Card #{i}",
        "back": f"Core CCNA 1.11-1.15 rule for {FC_TOPICS[(i - 1) % len(FC_TOPICS)]} (#{i}).",
    }
    for i in range(1, 61)
]

D1_S7_GUIDED_LABS = [
    {"id": f"D1-S7-LAB{i:02d}", "section_id": "D1-S7", "domain": "D1", "academy_version": "ccna-v2", "lab_number": i, "type": "GUIDED", "title": title}
    for i, title in enumerate([
        "Lab 1: Observe ARP Requests",
        "Lab 2: Observe ARP Replies",
        "Lab 3: Analyze ARP Tables",
        "Lab 4: Ping Fundamentals",
        "Lab 5: Traceroute Analysis",
        "Lab 6: ICMP Packet Inspection",
        "Lab 7: Neighbor Discovery Exploration",
        "Lab 8: Gateway Resolution Walkthrough",
        "Lab 9: Packet Delivery Investigation",
    ], start=1)
]

D1_S7_TROUBLESHOOTING_LABS = [
    {"id": f"D1-S7-LAB{i:02d}", "section_id": "D1-S7", "domain": "D1", "academy_version": "ccna-v2", "lab_number": i, "type": "TROUBLESHOOTING", "title": title}
    for i, title in enumerate([
        "Lab 10: Missing ARP Entry",
        "Lab 11: Incorrect Gateway",
        "Lab 12: Failed Ping",
        "Lab 13: Broken Neighbor Discovery",
        "Lab 14: ICMP Filtering",
        "Lab 15: Host Reachability Failure",
        "Lab 16: Enterprise Connectivity Incident",
    ], start=10)
]

D1_S7_INTERVIEW_PREP = [
    {
        "id": f"D1-S7-IQ{i:02d}",
        "section_id": "D1-S7",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "question": f"Connectivity & Protocol Interview Question #{i}: Trace ARP, ICMP, or IPv6 Neighbor Discovery across host, switch, gateway, and remote target.",
        "answer": f"Complete packet-level walkthrough for scenario #{i}.",
        "deep_explanation": "Covers L2 frame rewrite at each hop, TTL/Hop Limit decrement, and ICMP/ICMPv6 error feedback.",
        "enterprise_use_case": "Used during network outages, firewall ACL audits, and gateway failover validation.",
        "what_interviewer_is_evaluating": "Structured root-cause methodology without guessing.",
    }
    for i in range(1, 26)
]

D1_S7_CHEAT_SHEETS = [
    {"id": f"D1-S7-CS{i:02d}", "section_id": "D1-S7", "domain": "D1", "academy_version": "ccna-v2", "title": t}
    for i, t in enumerate([
        "ARP Quick Reference",
        "ICMP Quick Reference",
        "Ping Troubleshooting Guide",
        "Traceroute Troubleshooting Guide",
        "Neighbor Discovery Guide",
        "ICMPv6 Quick Reference",
    ], start=1)
]

D1_S7_SECTION_QUIZ = [
    {
        "id": f"D1-S7-QZ{i:02d}",
        "section_id": "D1-S7",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "difficulty": ["Easy", "Medium", "Hard"][(i - 1) % 3],
        "prompt": f"CCNA Boson-Style ARP/ICMP/NDP Question #{i} (Objective 1.{11 + (i % 5)}).",
        "correct_answer": "Verified L2/L3 forwarding, ARP, ICMP, or NDP behavior",
        "why_correct": "Directly reflects protocol specifications and Cisco IOS verification behavior.",
        "why_wrong_options_are_wrong": "Distractors misidentify destination MAC across subnets, confuse ARP broadcast with unicast reply, or misread ICMP types.",
        "exam_tip": "Track Source/Destination IP and Source/Destination MAC separately at every hop.",
        "memory_aid": "ARP = IPv4 -> MAC; NDP = IPv6 -> MAC + RA + DAD.",
        "troubleshooting_context": "Check ARP cache, default gateway reachability, routing table, and ACLs.",
        "enterprise_context": "Standardizes Tier-1/Tier-2 network troubleshooting playbooks.",
        "related_objective": f"CCNA 200-301 Objective 1.{11 + (i % 5)}",
    }
    for i in range(1, 51)
]

D1_S7_CAPSTONE = {
    "id": "D1-S7-CAPSTONE",
    "section_id": "D1-S7",
    "domain": "D1",
    "academy_version": "ccna-v2",
    "title": "Investigate Host Communication Failure",
    "requirements": ["Hosts", "Switches", "Router", "IPv4", "IPv6"],
    "tasks": ["Determine Root Cause", "Use ARP", "Use Ping", "Use Traceroute", "Use Neighbor Discovery", "Validate Connectivity", "Document Findings"],
    "xp_reward": 250,
    "badge_reward": "Neighbor Discovery Specialist I",
}
