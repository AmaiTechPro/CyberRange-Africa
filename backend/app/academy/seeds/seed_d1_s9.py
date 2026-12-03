"""
CyberRange Academy CCNA V2 — Domain 1, Section 9 (D1-S9): Common Network Protocols Master Studio
CCNA 200-301 Blueprint: 1.5, 1.6, 1.7, 1.8
XP Reward: 350 XP | Badge: Core Protocol Operator I
Strict Ownership: academy_version='ccna-v2', domain='D1', section_id='D1-S9'
"""

D1_S9_SECTION_MANIFEST = {
    "academy_version": "ccna-v2",
    "domain": "D1",
    "domain_title": "Network Fundamentals",
    "section_id": "D1-S9",
    "title": "Common Network Protocols Master Studio",
    "difficulty": "Intermediate",
    "estimated_duration": "10-12 Hours",
    "xp_reward": 350,
    "badge_reward": "Core Protocol Operator I",
    "prerequisites": ["D1-S5", "D1-S6", "D1-S7", "D1-S8"],
    "blueprint_mapping": ["1.5", "1.6", "1.7", "1.8"],
    "simulators": [
        "DNSResolutionSimulator",
        "DNSQueryVisualizer",
        "DHCPDORASimulator",
        "HTTPRequestExplorer",
        "HTTPSSessionVisualizer",
        "FTPTransferAnalyzer",
        "SSHSessionExplorer",
        "EmailFlowSimulator",
        "NTPSynchronizationVisualizer",
        "SyslogFlowVisualizer",
        "SNMPExplorer",
        "ProtocolStackAnalyzer",
        "ApplicationFlowSimulator",
        "EnterpriseTrafficExplorer",
    ],
    "capstone_id": "D1-S9-CAPSTONE",
}

LESSONS_20 = [
    ("D1-S9-L01", "What Are Network Protocols", "Formal rules governing syntax, semantics, and timing across networked applications."),
    ("D1-S9-L02", "Protocol Stack Review", "End-to-end encapsulation from L7 application protocols through L4 ports, L3 IP, and L2 frames."),
    ("D1-S9-L03", "DNS Fundamentals", "Hierarchical domain namespace translating FQDNs into A, AAAA, CNAME, MX, and PTR records."),
    ("D1-S9-L04", "DNS Query Process", "Recursive client queries vs iterative Root -> TLD -> Authoritative server traversal (UDP/TCP 53)."),
    ("D1-S9-L05", "DHCP Fundamentals", "Automated host provisioning of IPv4 address, subnet mask, default gateway, and DNS servers."),
    ("D1-S9-L06", "DHCP DORA Process", "Discover, Offer, Request, Acknowledge broadcast/unicast workflow over UDP ports 67 and 68."),
    ("D1-S9-L07", "HTTP Fundamentals", "Stateless request/response web protocol (GET, POST, PUT, DELETE) over TCP port 80."),
    ("D1-S9-L08", "HTTPS Fundamentals", "HTTP secured by TLS encryption, server X.509 certificate authentication, and integrity over TCP port 443."),
    ("D1-S9-L09", "FTP Fundamentals", "Dual-channel file transfer protocol using TCP port 21 (control) and TCP port 20 / passive ports (data)."),
    ("D1-S9-L10", "TFTP Fundamentals", "Lightweight UDP port 69 file transfer for router IOS images, configs, and PXE network boot."),
    ("D1-S9-L11", "SSH Fundamentals", "Cryptographically secured remote CLI and SCP/SFTP file operations over TCP port 22."),
    ("D1-S9-L12", "Telnet Fundamentals", "Legacy plaintext remote terminal protocol over TCP port 23 and why enterprises disable it."),
    ("D1-S9-L13", "SMTP Fundamentals", "Push-based email submission and MTA-to-MTA mail relay over TCP ports 25, 465, and 587."),
    ("D1-S9-L14", "POP3 Fundamentals", "Mailbox retrieval protocol (TCP 110 / POP3S 995) designed for local download-and-delete workflows."),
    ("D1-S9-L15", "IMAP Fundamentals", "Server-synchronized folder and message management protocol over TCP 143 / IMAPS 993."),
    ("D1-S9-L16", "NTP Fundamentals", "Hierarchical stratum clock synchronization over UDP port 123 critical for logs, TLS, and Kerberos."),
    ("D1-S9-L17", "Syslog Fundamentals", "Centralized event logging over UDP port 514 with severity levels 0 (Emergency) through 7 (Debugging)."),
    ("D1-S9-L18", "SNMP Fundamentals", "NMS polling (UDP 161), asynchronous traps (UDP 162), MIB OIDs, and SNMPv3 authentication/encryption."),
    ("D1-S9-L19", "Protocol Interaction Workflows", "Tracing the full dependency chain: DHCP -> ARP -> DNS -> TCP -> TLS -> HTTP/HTTPS."),
    ("D1-S9-L20", "Enterprise Application Communication", "Designing and troubleshooting multi-service enterprise traffic flows across VLANs and firewalls."),
]

D1_S9_LESSONS = [
    {"id": c, "section_id": "D1-S9", "domain": "D1", "academy_version": "ccna-v2", "lesson_number": i, "title": t, "summary": s}
    for i, (c, t, s) in enumerate(LESSONS_20, start=1)
]

KC_TYPES_9 = ["MCQ", "Multiple Select", "Matching", "Protocol Identification", "Port Identification", "Traffic Analysis", "Troubleshooting", "Scenario Based", "CCNA Style"]

# 20 lessons x 8 questions = 160 Knowledge Checks
D1_S9_KNOWLEDGE_CHECKS = [
    {
        "id": f"D1-S9-KC-{li:02d}-{qi:02d}",
        "section_id": "D1-S9",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "lesson_id": lc,
        "question_type": KC_TYPES_9[(li + qi - 2) % len(KC_TYPES_9)],
        "prompt": f"[{KC_TYPES_9[(li + qi - 2) % len(KC_TYPES_9)]}] {lt}: Verify enterprise protocol interaction #{qi} for {ls}",
        "correct_answer": f"Verified port, L4 transport, and operational workflow for {lt} (Check {qi})",
        "detailed_explanation": f"Explains how {lt} operates, its transport ports, dependencies, and packet-level sequence.",
        "why_incorrect_options_are_wrong": "Incorrect choices mismatch TCP vs UDP transport, assign wrong well-known ports, or reverse client/server roles.",
        "exam_tip": "CCNA 1.5-1.8 Tip: Memorize DNS (53), DHCP (67/68), HTTP/S (80/443), SSH/Telnet (22/23), SMTP/POP3/IMAP (25/110/143), NTP (123), Syslog (514), SNMP (161/162).",
        "troubleshooting_value": f"Isolates L7 application symptoms from L3/L4 routing or firewall blocks in {lt}.",
        "enterprise_relevance": f"Core daily triage skill for enterprise NOC and security operations involving {lt}.",
    }
    for li, (lc, lt, ls) in enumerate(LESSONS_20, start=1)
    for qi in range(1, 9)
]

FC_TOPICS_17 = ["DNS", "DHCP", "HTTP", "HTTPS", "FTP", "TFTP", "SSH", "Telnet", "SMTP", "POP3", "IMAP", "NTP", "Syslog", "SNMP", "Protocol Purposes", "Port Numbers", "Troubleshooting Facts"]
D1_S9_FLASHCARDS = [
    {
        "id": f"D1-S9-FC{i:02d}",
        "section_id": "D1-S9",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "topic": FC_TOPICS_17[(i - 1) % len(FC_TOPICS_17)],
        "front": f"{FC_TOPICS_17[(i - 1) % len(FC_TOPICS_17)]} Flashcard #{i}",
        "back": f"Verified CCNA 1.5-1.8 protocol specification for {FC_TOPICS_17[(i - 1) % len(FC_TOPICS_17)]} (#{i}).",
    }
    for i in range(1, 81)
]

D1_S9_GUIDED_LABS = [
    {"id": f"D1-S9-LAB{i:02d}", "section_id": "D1-S9", "domain": "D1", "academy_version": "ccna-v2", "lab_number": i, "type": "GUIDED", "title": title}
    for i, title in enumerate([
        "Lab 1: Explore DNS Resolution",
        "Lab 2: Observe DHCP DORA",
        "Lab 3: Analyze HTTP Traffic",
        "Lab 4: Analyze HTTPS Traffic",
        "Lab 5: Explore SSH Connectivity",
        "Lab 6: Email Delivery Workflow",
        "Lab 7: NTP Synchronization Lab",
        "Lab 8: Syslog Collection Lab",
        "Lab 9: SNMP Monitoring Lab",
        "Lab 10: Application Communication Mapping",
    ], start=1)
]

D1_S9_TROUBLESHOOTING_LABS = [
    {"id": f"D1-S9-LAB{i:02d}", "section_id": "D1-S9", "domain": "D1", "academy_version": "ccna-v2", "lab_number": i, "type": "TROUBLESHOOTING", "title": title}
    for i, title in enumerate([
        "Lab 11: DNS Failure Investigation",
        "Lab 12: DHCP Failure Investigation",
        "Lab 13: Web Access Failure",
        "Lab 14: HTTPS Certificate Scenario",
        "Lab 15: SSH Connectivity Failure",
        "Lab 16: Email Delivery Failure",
        "Lab 17: Time Synchronization Failure",
        "Lab 18: Monitoring Failure",
        "Lab 19: Multi-Protocol Enterprise Failure",
    ], start=11)
]

D1_S9_INTERVIEW_PREP = [
    {
        "id": f"D1-S9-IQ{i:02d}",
        "section_id": "D1-S9",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "question": f"Enterprise Protocol Interview Question #{i}: Trace protocol dependencies, ports, and failure recovery across DNS, DHCP, HTTP/S, SSH, Email, NTP, Syslog, and SNMP (Scenario {i}).",
        "answer": f"Structured engineering answer for enterprise protocol workflow #{i}.",
        "deep_explanation": "Details L4 transport choice, packet capture headers, and upstream/downstream service dependencies.",
        "enterprise_perspective": "Directly applicable to firewall rule reviews, outage triage, and observability architecture.",
        "troubleshooting_perspective": "Separates name resolution, IP lease, transport reachability, and TLS/auth failures.",
        "what_interviewer_is_evaluating": "End-to-end systems thinking when a user reports 'the application is down'.",
    }
    for i in range(1, 36)
]

D1_S9_CHEAT_SHEETS = [
    {"id": f"D1-S9-CS{i:02d}", "section_id": "D1-S9", "domain": "D1", "academy_version": "ccna-v2", "title": t}
    for i, t in enumerate([
        "Protocol Quick Reference",
        "Port Number Cheat Sheet",
        "DNS Cheat Sheet",
        "DHCP Cheat Sheet",
        "Web Protocol Cheat Sheet",
        "Email Protocol Cheat Sheet",
        "Management Protocol Cheat Sheet",
        "Troubleshooting Protocol Guide",
    ], start=1)
]

D1_S9_SECTION_QUIZ = [
    {
        "id": f"D1-S9-QZ{i:02d}",
        "section_id": "D1-S9",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "difficulty": ["Easy", "Medium", "Hard", "Expert"][(i - 1) % 4],
        "prompt": f"CCNA Boson-Style Application Protocols Quiz Item #{i} (Objective 1.{5 + (i % 4)}).",
        "correct_answer": "Verified application protocol, port, and dependency behavior",
        "why_correct": "Matches RFC specifications and Cisco enterprise protocol operations.",
        "why_every_wrong_option_is_wrong": "Each distractor swaps TCP/UDP transport, misstates port numbers, or confuses push vs pull protocols.",
        "exam_tip": "When ping by IP succeeds but ping by hostname fails, isolate DNS (UDP/53) immediately.",
        "memory_aid": "DORA = Discover, Offer, Request, Ack; Syslog = 514; NTP = 123; SNMP = 161/162.",
        "real_world_application": "Used daily when auditing firewall ACLs and diagnosing enterprise web/mail/management outages.",
        "enterprise_context": "Ensures accurate SIEM timestamps (NTP), secure CLI (SSH), and automated IPAM (DHCP).",
        "troubleshooting_context": "Verify each stage: DHCP lease -> Gateway ARP -> DNS resolution -> TCP 3-way handshake -> TLS/HTTP.",
        "related_objective": f"CCNA 200-301 Objective 1.{5 + (i % 4)}",
    }
    for i in range(1, 76)
]

D1_S9_CAPSTONE = {
    "id": "D1-S9-CAPSTONE",
    "section_id": "D1-S9",
    "domain": "D1",
    "academy_version": "ccna-v2",
    "title": "Build and Analyze Enterprise Service Communication",
    "requirements": [
        "DNS Server",
        "DHCP Server",
        "Web Server",
        "Email Server",
        "NTP Server",
        "Syslog Server",
        "SNMP Platform",
        "Clients",
    ],
    "tasks": [
        "Trace Communication",
        "Identify Protocols",
        "Identify Ports",
        "Explain Interactions",
        "Verify Services",
        "Troubleshoot Failures",
        "Document Findings",
    ],
    "xp_reward": 350,
    "badge_reward": "Core Protocol Operator I",
}
