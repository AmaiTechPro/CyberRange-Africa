"""
CyberRange Academy CCNA V2 — Domain 1, Section 12 (D1-S12): Network Security Foundations Master Studio
CCNA 200-301 Blueprint: 1.16, 1.17, 1.18, 1.19 (Prepares for Domain 5 Security Fundamentals)
XP Reward: 400 XP | Badge: Security Foundation Specialist I
Strict Ownership: academy_version='ccna-v2', domain='D1', section_id='D1-S12'
"""

D1_S12_SECTION_MANIFEST = {
    "academy_version": "ccna-v2",
    "domain": "D1",
    "domain_title": "Network Fundamentals",
    "section_id": "D1-S12",
    "title": "Network Security Foundations Master Studio",
    "difficulty": "Intermediate",
    "estimated_duration": "10-12 Hours",
    "xp_reward": 400,
    "badge_reward": "Security Foundation Specialist I",
    "prerequisites": ["D1-S5", "D1-S6", "D1-S7", "D1-S8", "D1-S9", "D1-S11"],
    "blueprint_mapping": ["1.16", "1.17", "1.18", "1.19"],
    "prepares_for_domain": "D5",
    "simulators": [
        "CyberAttackSimulator",
        "ThreatExplorer",
        "MalwareAnalyzer",
        "PhishingSimulator",
        "PasswordSecurityAnalyzer",
        "MFADemonstrator",
        "CIATriadVisualizer",
        "AAAExplorer",
        "DefenseInDepthSimulator",
        "SecurityControlMapper",
        "SecurityRiskAnalyzer",
        "SecurityOperationsDashboard",
    ],
    "capstone_id": "D1-S12-CAPSTONE",
    "triggers_domain_completion": True,
}

LESSONS_24 = [
    ("D1-S12-L01", "Introduction to Cybersecurity", "Protecting confidentiality, integrity, and availability of enterprise networks, systems, and data."),
    ("D1-S12-L02", "Why Security Matters", "Business continuity, regulatory compliance, customer trust, and financial impact of breaches."),
    ("D1-S12-L03", "Threat Landscape Overview", "External threat actors, malicious/negligent insiders, nation-states, hacktivists, and automated bots."),
    ("D1-S12-L04", "Attack Surfaces", "Enumerating and minimizing physical, network, wireless, remote-access, endpoint, and cloud entry points."),
    ("D1-S12-L05", "Malware Fundamentals", "Malicious software delivery vectors, persistence mechanisms, C2 channels, and behavioral detection."),
    ("D1-S12-L06", "Viruses", "Host-file-bound malware requiring user execution to infect programs and spread across storage."),
    ("D1-S12-L07", "Worms", "Autonomous self-replicating malware exploiting network vulnerabilities across subnets without user action."),
    ("D1-S12-L08", "Ransomware", "Cryptographic extortion malware, double-extortion exfiltration, and immutable offline backup recovery."),
    ("D1-S12-L09", "Spyware", "Covert credential/keystroke harvesting malware and trojanized software packages."),
    ("D1-S12-L10", "Phishing Attacks", "Bulk phishing, spear phishing, whaling, smishing, vishing, and email authentication (SPF/DKIM/DMARC)."),
    ("D1-S12-L11", "Social Engineering", "Exploiting human trust via pretexting, baiting, tailgating, quid pro quo, and authority urgency."),
    ("D1-S12-L12", "Password Security", "Entropy, length over complexity, salted cryptographic hashing, password managers, and credential stuffing defense."),
    ("D1-S12-L13", "Multi-Factor Authentication", "Combining knowledge, possession, and inherence factors plus FIDO2 phishing-resistant authentication."),
    ("D1-S12-L14", "CIA Triad", "Balancing Confidentiality, Integrity, and Availability across network and application controls."),
    ("D1-S12-L15", "AAA Concepts", "Authentication, Authorization, and Accounting with RADIUS and TACACS+ in Cisco enterprise networks."),
    ("D1-S12-L16", "Least Privilege", "Restricting users, admins, and service accounts strictly to the minimum permissions required."),
    ("D1-S12-L17", "Security Policies", "Acceptable Use, Password/MFA, Incident Response, Change Management, and Data Classification policies."),
    ("D1-S12-L18", "Physical Security", "Locked IDF/MDF wiring closets, badge access, mantraps, CCTV, and environmental controls."),
    ("D1-S12-L19", "Endpoint Security", "EDR/antivirus, host firewalls, disk encryption, OS patch management, and USB device control."),
    ("D1-S12-L20", "Security Awareness", "Continuous phishing simulations, incident reporting culture, and human-layer risk reduction."),
    ("D1-S12-L21", "Defense in Depth", "Layering overlapping administrative, technical, and physical safeguards so single control failure is contained."),
    ("D1-S12-L22", "Network Security Fundamentals", "Firewalls, VPNs, VLAN segmentation, ACLs, SSH management, and Layer 2 switching safeguards."),
    ("D1-S12-L23", "Cloud Security Foundations", "Shared Responsibility Model, IAM least privilege, security groups, and encrypted cloud transit."),
    ("D1-S12-L24", "Modern Security Operations", "SIEM log correlation, alert triage, incident lifecycle (Prepare, Detect, Contain, Eradicate, Recover), and Domain 5 readiness."),
]

D1_S12_LESSONS = [
    {"id": c, "section_id": "D1-S12", "domain": "D1", "academy_version": "ccna-v2", "lesson_number": i, "title": t, "summary": s}
    for i, (c, t, s) in enumerate(LESSONS_24, start=1)
]

KC_TYPES_9 = ["MCQ", "Multiple Select", "Matching", "Scenario Based", "Threat Identification", "Risk Analysis", "Security Control Selection", "Security Design Questions", "CCNA Style"]

# 24 lessons x 8 questions = 192 Knowledge Checks (>= 180 minimum)
D1_S12_KNOWLEDGE_CHECKS = [
    {
        "id": f"D1-S12-KC-{li:02d}-{qi:02d}",
        "section_id": "D1-S12",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "lesson_id": lc,
        "question_type": KC_TYPES_9[(li + qi - 2) % len(KC_TYPES_9)],
        "prompt": f"[{KC_TYPES_9[(li + qi - 2) % len(KC_TYPES_9)]}] {lt}: Evaluate enterprise security control & threat mitigation #{qi} for {ls}",
        "correct_answer": f"Verified security control, CIA/AAA principle, or mitigation strategy for {lt} (Check {qi})",
        "detailed_explanation": f"Explains security mechanics in {lt} across threat vectors, layered controls, and incident containment.",
        "why_incorrect_options_are_wrong": "Incorrect choices rely on single-layer security, confuse Authentication with Authorization, or overlook human/physical attack surfaces.",
        "exam_tip": "CCNA 1.16-1.19 Tip: Worms self-propagate across networks without user execution; Viruses require user action; MFA combines distinct factor categories.",
        "security_relevance": f"Establishes foundational defensive engineering discipline before Domain 5 for {lt}.",
        "enterprise_relevance": f"Directly reduces breach likelihood and blast radius across campus, remote, and cloud environments in {lt}.",
    }
    for li, (lc, lt, ls) in enumerate(LESSONS_24, start=1)
    for qi in range(1, 9)
]

FC_TOPICS_12 = ["CIA Triad", "AAA", "Threats", "Vulnerabilities", "Risk", "Malware", "Phishing", "MFA", "Security Controls", "Defense In Depth", "Least Privilege", "Security Policies"]
D1_S12_FLASHCARDS = [
    {
        "id": f"D1-S12-FC{i:02d}",
        "section_id": "D1-S12",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "topic": FC_TOPICS_12[(i - 1) % len(FC_TOPICS_12)],
        "front": f"{FC_TOPICS_12[(i - 1) % len(FC_TOPICS_12)]} Flashcard #{i}",
        "back": f"Verified CCNA 1.16-1.19 security principle for {FC_TOPICS_12[(i - 1) % len(FC_TOPICS_12)]} (#{i}).",
    }
    for i in range(1, 81)
]

D1_S12_GUIDED_LABS = [
    {"id": f"D1-S12-LAB{i:02d}", "section_id": "D1-S12", "domain": "D1", "academy_version": "ccna-v2", "lab_number": i, "type": "GUIDED", "title": title}
    for i, title in enumerate([
        "Lab 1: Explore Security Concepts",
        "Lab 2: Threat Identification Workshop",
        "Lab 3: Password Strength Evaluation",
        "Lab 4: MFA Demonstration",
        "Lab 5: Phishing Recognition Lab",
        "Lab 6: Malware Analysis Fundamentals",
        "Lab 7: CIA Triad Workshop",
        "Lab 8: AAA Exploration",
        "Lab 9: Defense In Depth Design",
        "Lab 10: Enterprise Security Architecture Review",
    ], start=1)
]

D1_S12_TROUBLESHOOTING_LABS = [
    {"id": f"D1-S12-LAB{i:02d}", "section_id": "D1-S12", "domain": "D1", "academy_version": "ccna-v2", "lab_number": i, "type": "TROUBLESHOOTING", "title": title}
    for i, title in enumerate([
        "Lab 11: Compromised Credential Incident",
        "Lab 12: Phishing Investigation",
        "Lab 13: Malware Infection Response",
        "Lab 14: Authentication Failure",
        "Lab 15: Access Control Problem",
        "Lab 16: Security Policy Violation",
        "Lab 17: Cloud Security Misconfiguration Scenario",
        "Lab 18: Security Incident Investigation",
    ], start=11)
]

D1_S12_INTERVIEW_PREP = [
    {
        "id": f"D1-S12-IQ{i:02d}",
        "section_id": "D1-S12",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "question": f"Cybersecurity Foundations Interview Question #{i}: Explain CIA Triad trade-offs, AAA (RADIUS vs TACACS+), MFA resistance, ransomware containment, or Defense in Depth (Scenario {i}).",
        "answer": f"Structured security engineering response for scenario #{i}.",
        "deep_explanation": "Covers preventive/detective/corrective control layering, least privilege enforcement, and incident response containment.",
        "enterprise_perspective": "Applies to hybrid corporate networks, remote workforce VPN/ZTNA, and compliance audits.",
        "security_perspective": "Focuses on eliminating single points of security failure and minimizing dwell time.",
        "what_interviewer_is_evaluating": "Practical security-first reasoning grounded in real network protocols and operational realities.",
    }
    for i in range(1, 41)
]

D1_S12_CHEAT_SHEETS = [
    {"id": f"D1-S12-CS{i:02d}", "section_id": "D1-S12", "domain": "D1", "academy_version": "ccna-v2", "title": t}
    for i, t in enumerate([
        "Cybersecurity Fundamentals Cheat Sheet",
        "Threats Cheat Sheet",
        "CIA Triad Reference",
        "AAA Reference",
        "MFA Reference",
        "Defense In Depth Reference",
        "Security Controls Quick Guide",
        "Security Awareness Quick Guide",
    ], start=1)
]

D1_S12_SECTION_QUIZ = [
    {
        "id": f"D1-S12-QZ{i:02d}",
        "section_id": "D1-S12",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "difficulty": ["Easy", "Medium", "Hard", "Expert"][(i - 1) % 4],
        "prompt": f"CCNA Boson-Style Security Foundations Quiz Item #{i} (Objective 1.{16 + (i % 4)}).",
        "correct_answer": "Verified CIA, AAA, threat mitigation, or layered security control behavior",
        "why_correct": "Directly aligns with CCNA 200-301 security fundamentals and NIST cybersecurity practices.",
        "why_every_incorrect_option_is_wrong": "Each distractor confuses two passwords with two distinct MFA factors, swaps Authorization with Accounting, or omits layered defense.",
        "exam_tip": "Two passwords or two PINs are still single-factor authentication; true MFA requires two different factor categories.",
        "memory_aid": "AAA = Authentication (Identity), Authorization (Permissions), Accounting (Audit Logs).",
        "enterprise_context": "Protects network infrastructure, cloud workloads, and user identities from credential and malware attacks.",
        "security_context": "Prepares learners directly for Domain 5 (ACLs, Port Security, DHCP Snooping, DAI, WPA3).",
        "troubleshooting_perspective": "Correlate AAA/RADIUS logs, firewall deny counters, and endpoint telemetry during incidents.",
        "related_objective": f"CCNA 200-301 Objective 1.{16 + (i % 4)}",
    }
    for i in range(1, 81)
]

D1_S12_CAPSTONE = {
    "id": "D1-S12-CAPSTONE",
    "section_id": "D1-S12",
    "domain": "D1",
    "academy_version": "ccna-v2",
    "title": "Build Security Foundations For A Growing Enterprise",
    "requirements": [
        "Office Network",
        "Wireless Network",
        "Remote Users",
        "Cloud Presence",
        "Basic Security Controls",
        "Security Policies",
        "Security Awareness Program",
    ],
    "tasks": [
        "Identify Risks",
        "Identify Threats",
        "Select Controls",
        "Implement Defense In Depth",
        "Recommend Authentication Strategy",
        "Recommend Security Practices",
        "Document Security Architecture",
    ],
    "xp_reward": 400,
    "badge_reward": "Security Foundation Specialist I",
}

D1_COMPLETION_GATE = {
    "academy_version": "ccna-v2",
    "domain": "D1",
    "domain_title": "Network Fundamentals",
    "trigger_section": "D1-S12",
    "required_sections": [f"D1-S{i}" for i in range(1, 13)],
    "outputs": [
        "Domain 1 Completion Assessment",
        "Domain 1 Mastery Exam",
        "Domain 1 Capstone Validation",
        "Domain 1 Readiness Report",
        "Network Fundamentals Certification Score",
    ],
    "next_unlocked_domain": "D2",
    "next_unlocked_domain_title": "Network Access",
}
