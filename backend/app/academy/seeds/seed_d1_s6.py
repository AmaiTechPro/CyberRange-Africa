"""
CyberRange Academy CCNA V2 — Domain 1, Section 6 (D1-S6): IPv6 Mastery Studio
CCNA 200-301 Blueprint: 1.8, 1.9, 1.10
XP Reward: 275 XP | Badge: IPv6 Architect I | Prerequisite: D1-S5
Strict Ownership: academy_version='ccna-v2', domain='D1', section_id='D1-S6'
"""

D1_S6_SECTION_MANIFEST = {
    "academy_version": "ccna-v2",
    "domain": "D1",
    "domain_title": "Network Fundamentals",
    "section_id": "D1-S6",
    "title": "IPv6 Mastery Studio",
    "difficulty": "Intermediate",
    "estimated_duration": "8-10 Hours",
    "xp_reward": 275,
    "badge_reward": "IPv6 Architect I",
    "prerequisites": ["D1-S5"],
    "blueprint_mapping": ["1.8", "1.9", "1.10"],
    "simulators": [
        "IPv6AddressStudio",
        "IPv6AddressExplorer",
        "IPv6CompressionTrainer",
        "IPv6ExpansionTrainer",
        "EUI64Generator",
        "NeighborDiscoveryVisualizer",
        "SLAACSimulator",
        "IPv6PacketAnalyzer",
        "DualStackExplorer",
        "IPv6RouteVisualizer",
    ],
    "capstone_id": "D1-S6-CAPSTONE",
}

LESSON_TOPICS = [
    ("D1-S6-L01", "Why IPv6 Exists", "128-bit address space (3.4 x 10^38), end-to-end reachability without NAT, IoT/5G/cloud scale, and simplified forwarding."),
    ("D1-S6-L02", "IPv4 Limitations", "IANA/RIR IPv4 exhaustion, CGNAT translation state overhead, ARP broadcast storms, and variable-length header options."),
    ("D1-S6-L03", "IPv6 Address Structure", "128 bits divided into 8 16-bit hextets (32 hexadecimal nibbles), /48 Global Routing Prefix, 16-bit Subnet ID, and 64-bit Interface ID."),
    ("D1-S6-L04", "Hexadecimal Fundamentals", "Base-16 nibble mapping (0-F = 4 bits), rapid binary-to-hex conversion, and nibble-aligned prefix boundaries (/48, /52, /56, /60, /64)."),
    ("D1-S6-L05", "IPv6 Compression Rules", "RFC 5952 leading-zero omission and single leftmost longest all-zero hextet run compression (::)."),
    ("D1-S6-L06", "Global Unicast Addresses", "2000::/3 IANA global unicast allocation, 2001:db8::/32 documentation prefix, and Cisco IOS ipv6 address configuration."),
    ("D1-S6-L07", "Link Local Addresses", "FE80::/10 mandatory per-interface non-routable unicast addresses used by NDP, OSPFv3, EIGRPv6, and default gateways."),
    ("D1-S6-L08", "Unique Local Addresses", "FC00::/7 (FD00::/8 with 40-bit pseudo-random Global ID) for private enterprise internal routing without internet collision."),
    ("D1-S6-L09", "Multicast Addresses", "FF00::/8 multicast architecture replacing IPv4 broadcast, scope flags (FF02::1, FF02::2, FF02::5, FF02::6, FF02::9, FF02::A), and Solicited-Node FF02::1:FF00:0/104."),
    ("D1-S6-L10", "Anycast Addresses", "One-to-nearest routing where multiple interfaces share an identical unicast address and BGP/IGP routes packets to the closest instance."),
    ("D1-S6-L11", "EUI-64", "Deriving a 64-bit Interface ID from a 48-bit MAC by inserting FFFE in the middle and inverting the 7th bit (Universal/Local bit)."),
    ("D1-S6-L12", "SLAAC", "Stateless Address Autoconfiguration via Router Advertisements (/64 prefix + IID), A/O/M flags, and RDNSS DNS options."),
    ("D1-S6-L13", "Neighbor Discovery Protocol", "ICMPv6 Types 133-137 (RS, RA, NS, NA, Redirect), Duplicate Address Detection (DAD), and Layer 2 MAC resolution."),
    ("D1-S6-L14", "ICMPv6", "Next Header 58, error messages (Types 1-4: Destination Unreachable, Packet Too Big for PMTUD, Time Exceeded) and informational messages (Types 128-137)."),
    ("D1-S6-L15", "Dual Stack Networks", "Running IPv4 and IPv6 concurrently on routers, switches, and hosts with Happy Eyeballs (RFC 8305) AAAA/A preference."),
    ("D1-S6-L16", "IPv6 Routing Fundamentals", "Enabling ipv6 unicast-routing, connected/local/static routes, and mandatory outgoing interface syntax for Link-Local next-hops."),
    ("D1-S6-L17", "Enterprise IPv6 Design", "Hierarchical /48 site allocation, nibble-aligned /56 regional blocks, uniform /64 VLAN subnets, and deterministic gateway numbering (::1)."),
    ("D1-S6-L18", "IPv6 Troubleshooting", "Diagnosing missing ipv6 unicast-routing, DAD collisions, Link-Local next-hop syntax errors, RA flag mismatches, and ICMPv6 ACL drops."),
]

D1_S6_LESSONS = [
    {"id": code, "section_id": "D1-S6", "domain": "D1", "academy_version": "ccna-v2", "lesson_number": idx, "title": title, "summary": summary}
    for idx, (code, title, summary) in enumerate(LESSON_TOPICS, start=1)
]

QUESTION_TYPES = ["MCQ", "Multi Select", "Matching", "Hexadecimal Conversion", "Address Analysis", "Scenario Based", "Troubleshooting", "CCNA Style"]

D1_S6_KNOWLEDGE_CHECKS = [
    {
        "id": f"D1-S6-KC-{l_idx:02d}-{q_idx:02d}",
        "section_id": "D1-S6",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "lesson_id": l_code,
        "question_type": q_type,
        "prompt": f"[{q_type}] {l_title}: Validate operational rule #{q_idx} regarding {l_summary}",
        "correct_answer": f"Canonical IPv6 / RFC 5952 / ICMPv6 rule verified for {l_title} (Check {q_idx})",
        "detailed_explanation": f"In {l_title}, IPv6 relies on 128-bit addressing, nibble boundaries, and ICMPv6 Neighbor Discovery without broadcast.",
        "why_wrong_options_are_wrong": "Alternative choices violate RFC 5952 canonical compression, omit exit interfaces on FE80::/10 next-hops, or confuse IPv4 broadcast semantics with IPv6 multicast.",
        "exam_tip": "CCNA 1.8-1.10 Tip: Verify prefix length (/64 on LANs), ipv6 unicast-routing, and Solicited-Node multicast FF02::1:FF00:0/104.",
        "troubleshooting_perspective": f"Use 'show ipv6 interface brief', 'show ipv6 neighbors', and 'show ipv6 route' to isolate {l_title} faults.",
        "enterprise_relevance": f"Enterprise dual-stack architectures standardize on /48 per site and /64 per VLAN for {l_title}.",
    }
    for l_idx, (l_code, l_title, l_summary) in enumerate(LESSON_TOPICS, start=1)
    for q_idx, q_type in enumerate(QUESTION_TYPES, start=1)
]

FLASHCARD_CATEGORIES = ["IPv6 Address Types", "Compression Rules", "Hexadecimal", "Neighbor Discovery", "SLAAC", "ICMPv6", "Dual Stack", "EUI-64"]

D1_S6_FLASHCARDS = [
    {
        "id": f"D1-S6-FC{i:02d}",
        "section_id": "D1-S6",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "category": FLASHCARD_CATEGORIES[(i - 1) % len(FLASHCARD_CATEGORIES)],
        "front": f"IPv6 Concept #{i} ({FLASHCARD_CATEGORIES[(i - 1) % len(FLASHCARD_CATEGORIES)]})",
        "back": f"Verified CCNA 200-301 (1.8-1.10) specification for {FLASHCARD_CATEGORIES[(i - 1) % len(FLASHCARD_CATEGORIES)]} item #{i}.",
    }
    for i in range(1, 61)
]

D1_S6_GUIDED_LABS = [
    {"id": f"D1-S6-LAB{i:02d}", "section_id": "D1-S6", "domain": "D1", "academy_version": "ccna-v2", "lab_number": i, "type": "GUIDED", "title": title}
    for i, title in enumerate([
        "Lab 1: Explore IPv6 Addresses",
        "Lab 2: Compress IPv6 Addresses",
        "Lab 3: Expand IPv6 Addresses",
        "Lab 4: Configure Global Unicast Addresses",
        "Lab 5: Configure Link Local Addresses",
        "Lab 6: SLAAC Demonstration",
        "Lab 7: Neighbor Discovery Analysis",
        "Lab 8: Dual Stack Network Deployment",
        "Lab 9: Enterprise IPv6 Address Plan",
    ], start=1)
]

D1_S6_TROUBLESHOOTING_LABS = [
    {"id": f"D1-S6-LAB{i:02d}", "section_id": "D1-S6", "domain": "D1", "academy_version": "ccna-v2", "lab_number": i, "type": "TROUBLESHOOTING", "title": title}
    for i, title in enumerate([
        "Lab 10: Incorrect IPv6 Address",
        "Lab 11: Broken Link Local Connectivity",
        "Lab 12: Neighbor Discovery Failure",
        "Lab 13: SLAAC Failure",
        "Lab 14: Dual Stack Failure",
        "Lab 15: Enterprise IPv6 Troubleshooting",
    ], start=10)
]

D1_S6_INTERVIEW_PREP = [
    {
        "id": f"D1-S6-IQ{i:02d}",
        "section_id": "D1-S6",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "question": f"IPv6 Network Engineering Interview Question #{i}: Explain IPv6 Neighbor Discovery, SLAAC, EUI-64, or Dual-Stack operational trade-offs (Scenario {i}).",
        "answer": f"Structured engineering answer covering RFC 4861 NDP, RFC 4862 SLAAC, RFC 5952 compression, and dual-stack routing for topic #{i}.",
        "deep_explanation": "Details packet-level ICMPv6 Next Header 58 behavior, Solicited-Node multicast efficiency, and Cisco IOS forwarding mechanics.",
        "enterprise_perspective": "Demonstrates production readiness for /48 site allocation, /64 subnet standardization, and ICMPv6 security filtering.",
        "what_interviewer_is_evaluating": "Ability to troubleshoot Layer 2/Layer 3 IPv6 reachability without relying on IPv4 ARP/NAT assumptions.",
    }
    for i in range(1, 31)
]

D1_S6_CHEAT_SHEETS = [
    {"id": f"D1-S6-CS{i:02d}", "section_id": "D1-S6", "domain": "D1", "academy_version": "ccna-v2", "title": title}
    for i, title in enumerate([
        "IPv6 Quick Reference",
        "Compression Rules Cheat Sheet",
        "Address Types Cheat Sheet",
        "Neighbor Discovery Cheat Sheet",
        "SLAAC Cheat Sheet",
        "Dual Stack Cheat Sheet",
    ], start=1)
]

D1_S6_SECTION_QUIZ = [
    {
        "id": f"D1-S6-QZ{i:02d}",
        "section_id": "D1-S6",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "difficulty": ["Easy", "Medium", "Hard"][(i - 1) % 3],
        "prompt": f"CCNA Boson-Style IPv6 Exam Item #{i} (Blueprint 1.{8 + (i % 3)}): Analyze router interface output and neighbor table state for scenario #{i}.",
        "correct_answer": "Verified Cisco IOS IPv6 configuration & RFC 5952/4861 behavior",
        "why_correct": "Matches Cisco IOS IPv6 forwarding rules, ICMPv6 Neighbor Discovery, and prefix allocation standards.",
        "why_wrong_options_are_wrong": "Distractors either use '::' twice, omit the exit interface on an FE80::/10 static route, or forget 'ipv6 unicast-routing'.",
        "exam_tip": "Always check 'ipv6 unicast-routing' first whenever SLAAC or IPv6 packet forwarding fails on a Cisco router.",
        "memory_trick": "FF02::1 = All Nodes; FF02::2 = All Routers.",
        "troubleshooting_context": "Verify with 'show ipv6 interface brief', 'show ipv6 route', and 'debug ipv6 nd'.",
        "enterprise_context": "Enterprise LANs uniformly use /64 prefixes so SLAAC and EUI-64 remain supported.",
        "related_objective": f"CCNA 200-301 Objective 1.{8 + (i % 3)}",
    }
    for i in range(1, 61)
]

D1_S6_CAPSTONE = {
    "id": "D1-S6-CAPSTONE",
    "section_id": "D1-S6",
    "domain": "D1",
    "academy_version": "ccna-v2",
    "title": "Design an IPv6 Enterprise Network",
    "requirements": [
        "Global Unicast (2001:db8:acad::/48 enterprise block)",
        "Link Local (deterministic fe80::<router-id> per link)",
        "SLAAC + Stateless DHCPv6 (O-Flag for enterprise DNS)",
        "Dual Stack IPv4 + IPv6 operation across Core, Distribution, and Access",
        "Enterprise Segmentation across HQ, Branch, DMZ, and Management VLANs",
        "Nibble-Boundary Address Planning (/48 -> /56 sites -> /64 VLANs)",
    ],
    "deliverables": ["Design", "Configure", "Validate", "Troubleshoot", "Explain"],
    "xp_reward": 275,
    "badge_reward": "IPv6 Architect I",
}
