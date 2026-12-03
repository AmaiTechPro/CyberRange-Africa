"""
CyberRange Academy CCNA V2 — Domain 1, Section 10 (D1-S10): Wireless Fundamentals Master Studio
CCNA 200-301 Blueprint: 1.11, 1.12, 1.13, 1.14
XP Reward: 325 XP | Badge: RF & WLAN Fundamentals I
Strict Ownership: academy_version='ccna-v2', domain='D1', section_id='D1-S10'
"""

D1_S10_SECTION_MANIFEST = {
    "academy_version": "ccna-v2",
    "domain": "D1",
    "domain_title": "Network Fundamentals",
    "section_id": "D1-S10",
    "title": "Wireless Fundamentals Master Studio",
    "difficulty": "Intermediate",
    "estimated_duration": "8-10 Hours",
    "xp_reward": 325,
    "badge_reward": "RF & WLAN Fundamentals I",
    "prerequisites": ["D1-S2", "D1-S4", "D1-S8", "D1-S9"],
    "blueprint_mapping": ["1.11", "1.12", "1.13", "1.14"],
    "simulators": [
        "RFVisualizer",
        "ChannelUtilizationExplorer",
        "SSIDExplorer",
        "WLANSimulator",
        "AccessPointExplorer",
        "ControllerExplorer",
        "RoamingSimulator",
        "InterferenceAnalyzer",
        "WirelessCoveragePlanner",
        "EnterpriseWLANDesigner",
        "WLANPacketJourneyVisualizer",
    ],
    "capstone_id": "D1-S10-CAPSTONE",
}

LESSONS_20 = [
    ("D1-S10-L01", "Introduction to Wireless Networking", "IEEE 802.11 WLAN standards, half-duplex shared RF medium, and CSMA/CA collision avoidance."),
    ("D1-S10-L02", "Why Wireless Exists", "Enterprise mobility, BYOD/IoT scale, rapid deployment, and eliminating last-meter copper drops."),
    ("D1-S10-L03", "Radio Frequency Fundamentals", "Amplitude, phase, modulation (QAM/OFDM), dBm/mW power math, reflection, refraction, diffraction, and absorption."),
    ("D1-S10-L04", "Wavelength and Frequency", "Inverse relationship (lambda = c / f) explaining why lower frequencies travel farther through obstacles."),
    ("D1-S10-L05", "2.4 GHz WLANs", "2.400-2.4835 GHz band, channels 1-11/13, non-overlapping 1, 6, 11 plan, and legacy co-channel congestion."),
    ("D1-S10-L06", "5 GHz WLANs", "UNII-1, UNII-2, UNII-2 Extended (DFS), and UNII-3 bands with 20/40/80 MHz channel bonding."),
    ("D1-S10-L07", "6 GHz and Wi-Fi 6E Overview", "5.925-7.125 GHz greenfield spectrum (802.11ax/Wi-Fi 6E), 59 x 20 MHz channels, OFDMA, and mandatory WPA3."),
    ("D1-S10-L08", "SSID Fundamentals", "Service Set Identifiers, BSSID radio MAC mapping, beacon intervals, and suppressed SSID myths."),
    ("D1-S10-L09", "Access Point Fundamentals", "Autonomous APs vs Lightweight APs (LAPs), PoE/PoE+ power budgets, and omnidirectional vs directional antennas."),
    ("D1-S10-L10", "Wireless Clients", "Client radio capabilities, spatial streams (MIMO), active probing vs passive scanning, and roaming decisions."),
    ("D1-S10-L11", "Infrastructure Mode", "802.11 topology where wireless stations communicate through a central Access Point bridging to wired Ethernet."),
    ("D1-S10-L12", "Ad Hoc Mode", "Peer-to-peer IBSS and Wi-Fi Direct topologies operating without an infrastructure Access Point."),
    ("D1-S10-L13", "BSS", "Basic Service Set: a single AP radio cell identified by its 48-bit BSSID MAC address."),
    ("D1-S10-L14", "ESS", "Extended Service Set: multiple BSS cells sharing a common ESSID and wired distribution system for seamless roaming."),
    ("D1-S10-L15", "Wireless Controllers", "WLC centralized management, CAPWAP Control (UDP 5246) & Data (UDP 5247) tunnels, and RRM."),
    ("D1-S10-L16", "Enterprise Wireless Architectures", "Autonomous, Centralized WLC, FlexConnect branch local switching, Embedded WLC, and Cloud-Managed WLANs."),
    ("D1-S10-L17", "Wireless Roaming", "Layer 2 vs Layer 3 roaming, 802.11k neighbor reports, 802.11v BSS transition, and 802.11r Fast Transition."),
    ("D1-S10-L18", "Wireless Interference", "Co-channel contention, adjacent-channel overlap, non-Wi-Fi RF sources, and Signal-to-Noise Ratio (SNR)."),
    ("D1-S10-L19", "Wireless Troubleshooting", "Diagnosing coverage holes, sticky clients, DFS radar channel hops, PoE starvation, and RADIUS/PSK auth failures."),
    ("D1-S10-L20", "Enterprise WLAN Design", "Capacity-driven AP placement, 15-20% cell overlap, multi-SSID VLAN segmentation, and site survey validation."),
]

D1_S10_LESSONS = [
    {"id": c, "section_id": "D1-S10", "domain": "D1", "academy_version": "ccna-v2", "lesson_number": i, "title": t, "summary": s}
    for i, (c, t, s) in enumerate(LESSONS_20, start=1)
]

KC_TYPES_9 = ["MCQ", "Multiple Select", "Matching", "Scenario-Based", "Troubleshooting", "Wireless Design", "RF Analysis", "Coverage Analysis", "CCNA Style"]

# 20 lessons x 8 questions = 160 Knowledge Checks
D1_S10_KNOWLEDGE_CHECKS = [
    {
        "id": f"D1-S10-KC-{li:02d}-{qi:02d}",
        "section_id": "D1-S10",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "lesson_id": lc,
        "question_type": KC_TYPES_9[(li + qi - 2) % len(KC_TYPES_9)],
        "prompt": f"[{KC_TYPES_9[(li + qi - 2) % len(KC_TYPES_9)]}] {lt}: Verify RF/WLAN design & operations #{qi} for {ls}",
        "correct_answer": f"Verified IEEE 802.11 / CAPWAP / RF engineering standard for {lt} (Check {qi})",
        "detailed_explanation": f"Explains wireless mechanics in {lt} across RF propagation, channel planning, CAPWAP, and roaming.",
        "why_incorrect_options_are_wrong": "Incorrect choices use overlapping 2.4 GHz channels (e.g., 1, 3, 6), confuse CAPWAP UDP 5246/5247 ports, or treat hidden SSIDs as encryption.",
        "exam_tip": "CCNA 1.11-1.14 Tip: CAPWAP Control = UDP 5246; CAPWAP Data = UDP 5247; 2.4 GHz non-overlapping = 1, 6, 11.",
        "enterprise_relevance": f"Directly applied when designing and supporting high-density enterprise WLANs in {lt}.",
        "troubleshooting_perspective": "Check SNR, channel utilization, AP PoE budget, CAPWAP tunnel state, and 802.1X RADIUS logs.",
    }
    for li, (lc, lt, ls) in enumerate(LESSONS_20, start=1)
    for qi in range(1, 9)
]

FC_TOPICS_11 = ["RF", "Channels", "SSID", "BSS", "ESS", "Access Points", "Controllers", "Roaming", "Wireless Architectures", "Wireless Terminology", "Wireless Troubleshooting"]
D1_S10_FLASHCARDS = [
    {
        "id": f"D1-S10-FC{i:02d}",
        "section_id": "D1-S10",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "topic": FC_TOPICS_11[(i - 1) % len(FC_TOPICS_11)],
        "front": f"{FC_TOPICS_11[(i - 1) % len(FC_TOPICS_11)]} Flashcard #{i}",
        "back": f"Verified CCNA 1.11-1.14 wireless concept for {FC_TOPICS_11[(i - 1) % len(FC_TOPICS_11)]} (#{i}).",
    }
    for i in range(1, 71)
]

D1_S10_GUIDED_LABS = [
    {"id": f"D1-S10-LAB{i:02d}", "section_id": "D1-S10", "domain": "D1", "academy_version": "ccna-v2", "lab_number": i, "type": "GUIDED", "title": title}
    for i, title in enumerate([
        "Lab 1: Explore RF Fundamentals",
        "Lab 2: Compare 2.4 GHz and 5 GHz",
        "Lab 3: Build a Home WLAN",
        "Lab 4: Configure an SSID",
        "Lab 5: Access Point Exploration",
        "Lab 6: Enterprise WLAN Architecture",
        "Lab 7: Wireless Roaming Demonstration",
        "Lab 8: Coverage Planning Exercise",
        "Lab 9: Enterprise WLAN Design Workshop",
    ], start=1)
]

D1_S10_TROUBLESHOOTING_LABS = [
    {"id": f"D1-S10-LAB{i:02d}", "section_id": "D1-S10", "domain": "D1", "academy_version": "ccna-v2", "lab_number": i, "type": "TROUBLESHOOTING", "title": title}
    for i, title in enumerate([
        "Lab 10: Poor Wireless Coverage",
        "Lab 11: Interference Investigation",
        "Lab 12: Failed Client Association",
        "Lab 13: Roaming Failure",
        "Lab 14: SSID Misconfiguration",
        "Lab 15: Enterprise WLAN Connectivity Failure",
        "Lab 16: Performance Troubleshooting",
    ], start=10)
]

D1_S10_INTERVIEW_PREP = [
    {
        "id": f"D1-S10-IQ{i:02d}",
        "section_id": "D1-S10",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "question": f"Wireless Engineering Interview Question #{i}: Explain RF channel planning, Split-MAC CAPWAP, FlexConnect vs Centralized WLC, roaming, or WLAN troubleshooting (Scenario {i}).",
        "answer": f"Structured wireless engineering answer for scenario #{i}.",
        "deep_explanation": "Covers CSMA/CA airtime fairness, dBm/SNR thresholds, CAPWAP UDP 5246/5247 tunnels, and VLAN/RADIUS mapping.",
        "enterprise_use_cases": "Applies to multi-floor corporate offices, high-density auditoriums, and branch WAN survivability.",
        "what_interviewer_is_evaluating": "Ability to design for capacity and SNR rather than cranking AP transmit power to maximum.",
    }
    for i in range(1, 31)
]

D1_S10_CHEAT_SHEETS = [
    {"id": f"D1-S10-CS{i:02d}", "section_id": "D1-S10", "domain": "D1", "academy_version": "ccna-v2", "title": t}
    for i, t in enumerate([
        "Wireless Quick Reference",
        "RF Fundamentals Cheat Sheet",
        "WLAN Architecture Cheat Sheet",
        "SSID Guide",
        "Wireless Troubleshooting Guide",
        "Enterprise WLAN Guide",
    ], start=1)
]

D1_S10_SECTION_QUIZ = [
    {
        "id": f"D1-S10-QZ{i:02d}",
        "section_id": "D1-S10",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "difficulty": ["Easy", "Medium", "Hard", "Expert"][(i - 1) % 4],
        "prompt": f"CCNA Boson-Style Wireless & WLAN Quiz Item #{i} (Objective 1.{11 + (i % 4)}).",
        "correct_answer": "Verified IEEE 802.11 RF, BSS/ESS, CAPWAP, or WLAN architecture behavior",
        "why_correct": "Matches IEEE 802.11 standards and Cisco enterprise wireless architecture guidelines.",
        "why_wrong_options_are_wrong": "Distractors use overlapping 2.4 GHz channels, swap CAPWAP control/data ports, or confuse BSS with ESS.",
        "exam_tip": "Lower AP Tx power and add more APs on non-overlapping 5 GHz channels to solve high-density capacity issues.",
        "memory_aid": "CAPWAP Control = 5246 (even); CAPWAP Data = 5247 (odd). BSS = 1 AP; ESS = Many APs sharing 1 SSID.",
        "real_enterprise_relevance": "Prevents sticky clients, co-channel interference, and branch outages during WAN disruptions.",
        "troubleshooting_perspective": "Inspect RSSI/SNR, channel utilization, CAPWAP join status, switch trunk VLANs, and PoE budget.",
        "related_objective": f"CCNA 200-301 Objective 1.{11 + (i % 4)}",
    }
    for i in range(1, 61)
]

D1_S10_CAPSTONE = {
    "id": "D1-S10-CAPSTONE",
    "section_id": "D1-S10",
    "domain": "D1",
    "academy_version": "ccna-v2",
    "title": "Design a Wireless Network for a Growing Company",
    "requirements": [
        "Office Floors",
        "Conference Rooms",
        "Guest WiFi",
        "Employee WiFi",
        "Wireless Roaming",
        "Secure Access",
        "Future Growth",
    ],
    "tasks": [
        "Design WLAN",
        "Select Architecture",
        "Plan Coverage",
        "Reduce Interference",
        "Plan Security",
        "Justify Decisions",
        "Validate Connectivity",
    ],
    "xp_reward": 325,
    "badge_reward": "RF & WLAN Fundamentals I",
}
