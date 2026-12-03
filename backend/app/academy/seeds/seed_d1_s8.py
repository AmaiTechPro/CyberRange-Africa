"""
CyberRange Academy CCNA V2 — Domain 1, Section 8 (D1-S8): TCP and UDP Master Studio
CCNA 200-301 Blueprint: 1.5, 1.8, 1.9, 1.10
XP Reward: 300 XP | Badge: Transport Layer Analyst I
Strict Ownership: academy_version='ccna-v2', domain='D1', section_id='D1-S8'
"""

D1_S8_SECTION_MANIFEST = {
    "academy_version": "ccna-v2",
    "domain": "D1",
    "domain_title": "Network Fundamentals",
    "section_id": "D1-S8",
    "title": "TCP and UDP Master Studio",
    "difficulty": "Intermediate",
    "estimated_duration": "8-10 Hours",
    "xp_reward": 300,
    "badge_reward": "Transport Layer Analyst I",
    "prerequisites": ["D1-S3", "D1-S5", "D1-S6", "D1-S7"],
    "blueprint_mapping": ["1.5", "1.8", "1.9", "1.10"],
    "simulators": [
        "TCPSessionVisualizer",
        "UDPPacketExplorer",
        "TCPThreeWayHandshakeSimulator",
        "PortExplorer",
        "TransportLayerAnalyzer",
        "FlowControlSimulator",
        "WindowingSimulator",
        "RetransmissionVisualizer",
        "ApplicationProtocolMapper",
        "TCPvsUDPDecisionEngine",
    ],
    "capstone_id": "D1-S8-CAPSTONE",
}

LESSONS_20 = [
    ("D1-S8-L01", "Introduction to the Transport Layer", "End-to-end process-to-process delivery between applications across IP networks."),
    ("D1-S8-L02", "Why Transport Protocols Exist", "Multiplexing/demultiplexing multiple concurrent conversations using ports and protocol IDs."),
    ("D1-S8-L03", "TCP Overview", "Reliable, connection-oriented, ordered byte-stream transport (IP protocol 6)."),
    ("D1-S8-L04", "UDP Overview", "Lightweight, connectionless, best-effort datagram transport (IP protocol 17)."),
    ("D1-S8-L05", "TCP Header Structure", "Source/Destination ports, Sequence/ACK numbers, header length, flags (SYN, ACK, FIN, RST, PSH, URG), window, checksum."),
    ("D1-S8-L06", "UDP Header Structure", "Compact 8-byte header: Source Port, Destination Port, Length, and Checksum."),
    ("D1-S8-L07", "TCP Three-Way Handshake", "SYN -> SYN-ACK -> ACK sequence number synchronization and session establishment."),
    ("D1-S8-L08", "TCP Session Establishment", "Socket states (LISTEN, SYN_SENT, SYN_RCVD, ESTABLISHED) and MSS negotiation."),
    ("D1-S8-L09", "TCP Flow Control", "Receiver advertised window (rwnd) preventing fast senders from overflowing slow buffers."),
    ("D1-S8-L10", "TCP Windowing", "Sliding window mechanics allowing multiple unacknowledged segments per RTT."),
    ("D1-S8-L11", "TCP Reliability", "Sequence numbering, byte tracking, checksums, and retransmission of lost segments."),
    ("D1-S8-L12", "TCP Acknowledgements", "Cumulative ACKs, selective ACKs (SACK), and next expected byte signaling."),
    ("D1-S8-L13", "TCP Retransmissions", "RTO timers, Duplicate ACKs, Fast Retransmit, and packet loss recovery."),
    ("D1-S8-L14", "Connection Termination", "Graceful 4-way FIN/ACK teardown, FIN_WAIT, CLOSE_WAIT, TIME_WAIT, and abrupt RST resets."),
    ("D1-S8-L15", "Port Numbers", "16-bit port space (0-65535) identifying source and destination application processes."),
    ("D1-S8-L16", "Well Known Ports", "IANA system ports 0-1023 (20/21 FTP, 22 SSH, 23 Telnet, 25 SMTP, 53 DNS, 67/68 DHCP, 80 HTTP, 443 HTTPS)."),
    ("D1-S8-L17", "Ephemeral Ports", "Dynamic/private client ports (49152-65535) allocated per outbound socket connection."),
    ("D1-S8-L18", "Application Protocol Mapping", "Mapping enterprise applications (web, DNS, DHCP, VoIP, SNMP, Syslog, databases) to TCP/UDP ports."),
    ("D1-S8-L19", "TCP vs UDP Design Decisions", "Balancing guaranteed delivery & ordering against low latency & minimal overhead."),
    ("D1-S8-L20", "Enterprise Transport Analysis", "Inspecting sockets, captures, retransmissions, and firewall port policies in production."),
]

D1_S8_LESSONS = [
    {"id": c, "section_id": "D1-S8", "domain": "D1", "academy_version": "ccna-v2", "lesson_number": i, "title": t, "summary": s}
    for i, (c, t, s) in enumerate(LESSONS_20, start=1)
]

KC_TYPES_8 = ["MCQ", "Multiple Select", "Matching", "Packet Analysis", "Header Analysis", "Scenario Based", "Troubleshooting", "CCNA Style"]

D1_S8_KNOWLEDGE_CHECKS = [
    {
        "id": f"D1-S8-KC-{li:02d}-{qi:02d}",
        "section_id": "D1-S8",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "lesson_id": lc,
        "question_type": qt,
        "prompt": f"[{qt}] {lt}: Evaluate transport behavior #{qi} for {ls}",
        "correct_answer": f"Verified TCP/UDP transport behavior for {lt} (Check {qi})",
        "detailed_explanation": f"Explains transport mechanics in {lt} across reliability, ports, headers, and session states.",
        "why_wrong_options_are_wrong": "Incorrect answers swap TCP/UDP header fields, misread ACK numbers, or confuse server ports with ephemeral client ports.",
        "exam_tip": "CCNA 1.5/1.8-1.10 Tip: Server listeners bind well-known/registered ports; clients pick ephemeral ports.",
        "career_relevance": f"Essential for packet capture analysis, firewall rule reviews, and app performance tuning in {lt}.",
        "troubleshooting_perspective": "Check netstat/ss sockets, firewall ACLs, TCP resets/retransmissions, and MTU/windowing.",
    }
    for li, (lc, lt, ls) in enumerate(LESSONS_20, start=1)
    for qi, qt in enumerate(KC_TYPES_8, start=1)
]

FC_TOPICS_11 = ["TCP", "UDP", "Ports", "Three Way Handshake", "Windowing", "Flow Control", "Reliability", "Acknowledgements", "Well Known Ports", "Ephemeral Ports", "Application Mapping"]
D1_S8_FLASHCARDS = [
    {
        "id": f"D1-S8-FC{i:02d}",
        "section_id": "D1-S8",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "topic": FC_TOPICS_11[(i - 1) % len(FC_TOPICS_11)],
        "front": f"{FC_TOPICS_11[(i - 1) % len(FC_TOPICS_11)]} Flashcard #{i}",
        "back": f"Verified CCNA transport fact for {FC_TOPICS_11[(i - 1) % len(FC_TOPICS_11)]} (#{i}).",
    }
    for i in range(1, 71)
]

D1_S8_GUIDED_LABS = [
    {"id": f"D1-S8-LAB{i:02d}", "section_id": "D1-S8", "domain": "D1", "academy_version": "ccna-v2", "lab_number": i, "type": "GUIDED", "title": title}
    for i, title in enumerate([
        "Lab 1: Explore TCP Sessions",
        "Lab 2: Analyze UDP Traffic",
        "Lab 3: Three Way Handshake Investigation",
        "Lab 4: Port Mapping Exercise",
        "Lab 5: Reliability Mechanism Analysis",
        "Lab 6: Flow Control Demonstration",
        "Lab 7: Windowing Investigation",
        "Lab 8: Enterprise Session Tracking",
        "Lab 9: Protocol Selection Workshop",
    ], start=1)
]

D1_S8_TROUBLESHOOTING_LABS = [
    {"id": f"D1-S8-LAB{i:02d}", "section_id": "D1-S8", "domain": "D1", "academy_version": "ccna-v2", "lab_number": i, "type": "TROUBLESHOOTING", "title": title}
    for i, title in enumerate([
        "Lab 10: Failed TCP Session",
        "Lab 11: Application Port Mismatch",
        "Lab 12: Connection Reset Investigation",
        "Lab 13: UDP Application Failure",
        "Lab 14: Retransmission Analysis",
        "Lab 15: Slow Application Performance",
        "Lab 16: Enterprise Transport Investigation",
    ], start=10)
]

D1_S8_INTERVIEW_PREP = [
    {
        "id": f"D1-S8-IQ{i:02d}",
        "section_id": "D1-S8",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "question": f"Transport Layer Interview Question #{i}: Analyze TCP vs UDP trade-offs, handshake/teardown, windowing/flow control, or port behavior (Case {i}).",
        "answer": f"Structured engineering response for transport scenario #{i}.",
        "deep_explanation": "Covers segment sequence/ACK math, congestion/flow control signals, and packet capture indicators.",
        "enterprise_perspective": "Applies to microservices timeouts, load balancers, firewalls, and real-time voice/video.",
        "what_interviewer_is_evaluating": "Ability to diagnose application stalls and transport mismatches from first principles.",
    }
    for i in range(1, 31)
]

D1_S8_CHEAT_SHEETS = [
    {"id": f"D1-S8-CS{i:02d}", "section_id": "D1-S8", "domain": "D1", "academy_version": "ccna-v2", "title": t}
    for i, t in enumerate([
        "TCP Quick Reference",
        "UDP Quick Reference",
        "Port Reference Guide",
        "Handshake Guide",
        "Windowing Guide",
        "Transport Layer Troubleshooting Guide",
    ], start=1)
]

D1_S8_SECTION_QUIZ = [
    {
        "id": f"D1-S8-QZ{i:02d}",
        "section_id": "D1-S8",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "difficulty": ["Easy", "Medium", "Hard"][(i - 1) % 3],
        "prompt": f"CCNA Boson-Style Transport Quiz Item #{i} (Objective 1.{[5, 8, 9, 10][(i - 1) % 4]}).",
        "correct_answer": "Verified TCP/UDP protocol, port, or session behavior",
        "why_correct": "Aligns with RFC 9293 (TCP), RFC 768 (UDP), and CCNA transport layer objectives.",
        "why_wrong_options_are_wrong": "Distractors confuse UDP with reliable ordered delivery, swap ACK/SEQ increments, or misidentify standard ports.",
        "exam_tip": "Remember: UDP has no handshake and no retransmissions; reliability belongs to TCP or the application.",
        "memory_aid": "TCP = Telephone Call (dial/ring/connect/confirm); UDP = Postcard (send & move on).",
        "troubleshooting_context": "Inspect retransmissions, RSTs, dropped UDP datagrams, and ACL port filters.",
        "enterprise_context": "Guides enterprise service design, firewall policies, and latency SLA troubleshooting.",
        "related_objective": f"CCNA 200-301 Objective 1.{[5, 8, 9, 10][(i - 1) % 4]}",
    }
    for i in range(1, 61)
]

D1_S8_CAPSTONE = {
    "id": "D1-S8-CAPSTONE",
    "section_id": "D1-S8",
    "domain": "D1",
    "academy_version": "ccna-v2",
    "title": "Analyze Enterprise Application Communication",
    "requirements": ["Web Server", "DNS Server", "DHCP Server", "Clients", "Internet Access"],
    "tasks": [
        "Identify Protocols",
        "Identify Ports",
        "Trace TCP Sessions",
        "Trace UDP Traffic",
        "Analyze Reliability",
        "Explain Traffic Flow",
        "Recommend Appropriate Protocol Selection",
    ],
    "xp_reward": 300,
    "badge_reward": "Transport Layer Analyst I",
}
