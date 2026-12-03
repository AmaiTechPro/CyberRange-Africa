"""
CyberRange Academy CCNA V2 — Domain 1, Section 11 (D1-S11): Virtualization and Cloud Foundations Master Studio
CCNA 200-301 Blueprint: 1.12, 1.13, 1.14, 1.15
XP Reward: 350 XP | Badge: Cloud & Virtualization Foundations I
Strict Ownership: academy_version='ccna-v2', domain='D1', section_id='D1-S11'
"""

D1_S11_SECTION_MANIFEST = {
    "academy_version": "ccna-v2",
    "domain": "D1",
    "domain_title": "Network Fundamentals",
    "section_id": "D1-S11",
    "title": "Virtualization and Cloud Foundations Master Studio",
    "difficulty": "Intermediate",
    "estimated_duration": "8-10 Hours",
    "xp_reward": 350,
    "badge_reward": "Cloud & Virtualization Foundations I",
    "prerequisites": ["D1-S2", "D1-S3", "D1-S9", "D1-S10"],
    "blueprint_mapping": ["1.12", "1.13", "1.14", "1.15"],
    "simulators": [
        "VirtualizationExplorer",
        "HypervisorSimulator",
        "VMLifecycleExplorer",
        "VirtualSwitchVisualizer",
        "ContainerExplorer",
        "VMvsContainerComparator",
        "CloudArchitectureExplorer",
        "CloudServiceModelSimulator",
        "HybridCloudVisualizer",
        "EnterpriseInfrastructureDesigner",
    ],
    "capstone_id": "D1-S11-CAPSTONE",
}

LESSONS_20 = [
    ("D1-S11-L01", "Introduction to Virtualization", "Abstracting physical compute, storage, and networking resources into logical software-defined instances."),
    ("D1-S11-L02", "Why Virtualization Exists", "Server consolidation, CapEx/OpEx reduction, rapid provisioning, fault isolation, and disaster recovery."),
    ("D1-S11-L03", "Physical vs Virtual Infrastructure", "Comparing 1:1 bare-metal deployments against multi-tenant hypervisor clusters."),
    ("D1-S11-L04", "Hypervisors", "Virtual Machine Monitors (VMMs) scheduling CPU, memory, I/O, and interrupts across guest VMs."),
    ("D1-S11-L05", "Type 1 Hypervisors", "Bare-metal enterprise hypervisors (VMware ESXi, Microsoft Hyper-V, KVM) running directly on server hardware."),
    ("D1-S11-L06", "Type 2 Hypervisors", "Hosted hypervisors (VirtualBox, VMware Workstation) running atop a host OS for labs and development."),
    ("D1-S11-L07", "Virtual Machines", "Encapsulated guest OS instances with virtual BIOS/UEFI, vCPU, vRAM, virtual disks, and snapshots."),
    ("D1-S11-L08", "VM Networking", "vNICs, bridged vs NAT vs host-only modes, MAC address generation, and east-west vs north-south traffic."),
    ("D1-S11-L09", "Virtual Switches", "Software Layer 2 switches (vSwitch / Distributed vSwitch) connecting VM port groups to physical NIC uplinks."),
    ("D1-S11-L10", "Introduction to Containers", "OS-level virtualization isolating application processes via Linux namespaces and cgroups."),
    ("D1-S11-L11", "Containers vs Virtual Machines", "Comparing guest OS overhead, boot speed, portability, density, and security isolation boundaries."),
    ("D1-S11-L12", "Cloud Computing Fundamentals", "NIST characteristics: on-demand self-service, broad network access, resource pooling, rapid elasticity, measured service."),
    ("D1-S11-L13", "Public Cloud", "Multi-tenant hyperscale cloud platforms (AWS, Azure, GCP) offering elastic global compute and networking."),
    ("D1-S11-L14", "Private Cloud", "Dedicated single-tenant cloud infrastructure providing self-service automation with full governance."),
    ("D1-S11-L15", "Hybrid Cloud", "Integrating on-premises private data centers with public cloud VPCs over encrypted VPN or private circuits."),
    ("D1-S11-L16", "Multi-Cloud", "Distributing workloads across multiple cloud providers for resilience, sovereignty, and best-of-breed capabilities."),
    ("D1-S11-L17", "IaaS", "Infrastructure as a Service: provider manages physical/hypervisor layers; customer manages OS, network, and apps."),
    ("D1-S11-L18", "PaaS", "Platform as a Service: provider manages OS and runtime; customer focuses on deploying code and data."),
    ("D1-S11-L19", "SaaS", "Software as a Service: turnkey cloud applications delivered over HTTPS with provider-managed infrastructure."),
    ("D1-S11-L20", "Enterprise Cloud Networking", "VPCs/VNets, subnets, route tables, security groups, cloud gateways, and hybrid enterprise connectivity."),
]

D1_S11_LESSONS = [
    {"id": c, "section_id": "D1-S11", "domain": "D1", "academy_version": "ccna-v2", "lesson_number": i, "title": t, "summary": s}
    for i, (c, t, s) in enumerate(LESSONS_20, start=1)
]

KC_TYPES_9 = ["MCQ", "Multiple Select", "Matching", "Scenario-Based", "Architecture Analysis", "Design Analysis", "Cloud Model Selection", "Virtualization Analysis", "CCNA Style"]

# 20 lessons x 8 questions = 160 Knowledge Checks
D1_S11_KNOWLEDGE_CHECKS = [
    {
        "id": f"D1-S11-KC-{li:02d}-{qi:02d}",
        "section_id": "D1-S11",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "lesson_id": lc,
        "question_type": KC_TYPES_9[(li + qi - 2) % len(KC_TYPES_9)],
        "prompt": f"[{KC_TYPES_9[(li + qi - 2) % len(KC_TYPES_9)]}] {lt}: Verify cloud & virtualization architecture #{qi} for {ls}",
        "correct_answer": f"Verified hypervisor, container, vSwitch, or cloud model behavior for {lt} (Check {qi})",
        "detailed_explanation": f"Explains architectural mechanics in {lt} across shared responsibility, virtual switching, and hybrid routing.",
        "why_incorrect_answers_are_wrong": "Incorrect answers confuse Type 1 vs Type 2 hypervisors, swap IaaS/PaaS/SaaS boundaries, or ignore host kernel sharing in containers.",
        "exam_tip": "CCNA 1.12-1.15 Tip: Containers share the Host OS kernel; VMs each run a complete Guest OS atop a hypervisor.",
        "enterprise_relevance": f"Critical for hybrid data-center modernization and cloud migration planning in {lt}.",
        "career_relevance": f"Core architectural fluency expected of network, cloud, and platform engineers in {lt}.",
    }
    for li, (lc, lt, ls) in enumerate(LESSONS_20, start=1)
    for qi in range(1, 9)
]

FC_TOPICS_12 = ["Virtualization", "Hypervisors", "VMs", "Containers", "Cloud Models", "IaaS", "PaaS", "SaaS", "Hybrid Cloud", "Multi-Cloud", "Virtual Networking", "Enterprise Infrastructure"]
D1_S11_FLASHCARDS = [
    {
        "id": f"D1-S11-FC{i:02d}",
        "section_id": "D1-S11",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "topic": FC_TOPICS_12[(i - 1) % len(FC_TOPICS_12)],
        "front": f"{FC_TOPICS_12[(i - 1) % len(FC_TOPICS_12)]} Flashcard #{i}",
        "back": f"Verified CCNA 1.12-1.15 principle for {FC_TOPICS_12[(i - 1) % len(FC_TOPICS_12)]} (#{i}).",
    }
    for i in range(1, 71)
]

D1_S11_GUIDED_LABS = [
    {"id": f"D1-S11-LAB{i:02d}", "section_id": "D1-S11", "domain": "D1", "academy_version": "ccna-v2", "lab_number": i, "type": "GUIDED", "title": title}
    for i, title in enumerate([
        "Lab 1: Explore Virtualization Concepts",
        "Lab 2: Hypervisor Exploration",
        "Lab 3: Virtual Machine Lifecycle",
        "Lab 4: Virtual Networking Fundamentals",
        "Lab 5: Virtual Switch Operations",
        "Lab 6: Container Basics",
        "Lab 7: Cloud Deployment Models",
        "Lab 8: Service Model Comparison",
        "Lab 9: Hybrid Cloud Architecture",
        "Lab 10: Enterprise Infrastructure Design",
    ], start=1)
]

D1_S11_TROUBLESHOOTING_LABS = [
    {"id": f"D1-S11-LAB{i:02d}", "section_id": "D1-S11", "domain": "D1", "academy_version": "ccna-v2", "lab_number": i, "type": "TROUBLESHOOTING", "title": title}
    for i, title in enumerate([
        "Lab 11: Virtual Machine Connectivity Failure",
        "Lab 12: Virtual Network Misconfiguration",
        "Lab 13: Hypervisor Resource Issue",
        "Lab 14: Container Communication Failure",
        "Lab 15: Cloud Deployment Scenario",
        "Lab 16: Hybrid Connectivity Investigation",
        "Lab 17: Enterprise Infrastructure Problem Analysis",
    ], start=11)
]

D1_S11_INTERVIEW_PREP = [
    {
        "id": f"D1-S11-IQ{i:02d}",
        "section_id": "D1-S11",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "question": f"Cloud & Virtualization Interview Question #{i}: Compare Type 1 vs Type 2 hypervisors, VMs vs containers, vSwitch VLAN tagging, or IaaS/PaaS/SaaS & hybrid connectivity (Scenario {i}).",
        "answer": f"Structured architectural response for cloud/virtualization scenario #{i}.",
        "deep_explanation": "Covers control/data plane separation, vSwitch port groups, shared responsibility, and encrypted hybrid transit.",
        "enterprise_perspective": "Applies to data center consolidation, cloud migration waves, and regulatory data residency.",
        "cloud_perspective": "Evaluates elasticity, blast-radius isolation, and network latency between on-prem and VPC subnets.",
        "what_interviewer_is_evaluating": "Clear trade-off reasoning across cost, operational overhead, security boundary, and network design.",
    }
    for i in range(1, 36)
]

D1_S11_CHEAT_SHEETS = [
    {"id": f"D1-S11-CS{i:02d}", "section_id": "D1-S11", "domain": "D1", "academy_version": "ccna-v2", "title": t}
    for i, t in enumerate([
        "Virtualization Quick Reference",
        "Hypervisor Cheat Sheet",
        "VM Cheat Sheet",
        "Container Cheat Sheet",
        "Cloud Models Cheat Sheet",
        "Service Models Cheat Sheet",
        "Hybrid Cloud Cheat Sheet",
        "Enterprise Infrastructure Guide",
    ], start=1)
]

D1_S11_SECTION_QUIZ = [
    {
        "id": f"D1-S11-QZ{i:02d}",
        "section_id": "D1-S11",
        "domain": "D1",
        "academy_version": "ccna-v2",
        "difficulty": ["Easy", "Medium", "Hard", "Expert"][(i - 1) % 4],
        "prompt": f"CCNA Boson-Style Virtualization & Cloud Quiz Item #{i} (Objective 1.{12 + (i % 4)}).",
        "correct_answer": "Verified hypervisor, container, virtual switch, or cloud architecture behavior",
        "why_correct": "Aligns with CCNA 200-301 virtualization/cloud objectives and NIST cloud definitions.",
        "why_wrong_options_are_wrong": "Distractors confuse Type 1 bare-metal hypervisors with Type 2 hosted apps, or misclassify IaaS, PaaS, and SaaS responsibilities.",
        "exam_tip": "If the physical switch port connected to an ESXi uplink carries multiple VM VLANs, configure that physical switch port as an 802.1Q trunk.",
        "memory_aid": "IaaS = Infrastructure (VMs/Net); PaaS = Platform (Code/Runtime); SaaS = Software (Turnkey App).",
        "real_enterprise_relevance": "Prevents VLAN blackholes on vSwitch uplinks and clarifies security ownership in cloud contracts.",
        "career_relevance": "Bridges traditional CCNA switching/routing with modern cloud and DevOps infrastructure teams.",
        "cloud_context": "Applies across AWS VPC, Azure VNet, GCP VPC, and on-prem VMware/KVM private clouds.",
        "related_objective": f"CCNA 200-301 Objective 1.{12 + (i % 4)}",
    }
    for i in range(1, 71)
]

D1_S11_CAPSTONE = {
    "id": "D1-S11-CAPSTONE",
    "section_id": "D1-S11",
    "domain": "D1",
    "academy_version": "ccna-v2",
    "title": "Design Modern Enterprise Infrastructure",
    "requirements": [
        "Headquarters",
        "Branch Offices",
        "Virtualized Servers",
        "Remote Users",
        "Cloud Resources",
        "Hybrid Connectivity",
        "Future Growth",
    ],
    "tasks": [
        "Choose Infrastructure Model",
        "Choose Service Models",
        "Justify Virtualization Strategy",
        "Design Networking Approach",
        "Recommend Cloud Adoption Strategy",
        "Validate Design",
    ],
    "xp_reward": 350,
    "badge_reward": "Cloud & Virtualization Foundations I",
}
