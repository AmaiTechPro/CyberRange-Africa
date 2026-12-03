from __future__ import annotations

import asyncio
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
from app.db.session import AsyncSessionLocal


def make_boson(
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


async def seed_domain_1_section_4(db: AsyncSession) -> Dict[str, Any]:
    """
    Idempotently populates Domain 1 - Section 4 (D1-S4: Ethernet Fundamentals and LAN Switching Basics)
    into the CyberRange Academy schema with Boson ExSim depth.
    """
    existing_lesson = await db.execute(
        select(AcademyLesson).where(AcademyLesson.slug == "d1-s4-l1-introduction-to-ethernet")
    )
    if existing_lesson.scalar_one_or_none():
        return {"status": "already_seeded", "domain_code": "DOMAIN_1", "section_id": "D1-S4"}

    res_dom = await db.execute(select(AcademyDomain).where(AcademyDomain.code == "DOMAIN_1"))
    domain = res_dom.scalar_one_or_none()
    if not domain:
        domain = AcademyDomain(
            code="DOMAIN_1",
            title="Domain 1: Network Fundamentals",
            exam_weight_pct=20.0,
            description="CCNA 200-301 Domain 1.0 Network Fundamentals Curriculum",
            display_order=1,
            is_published=True,
        )
        db.add(domain)
        await db.flush()

    async def get_or_create_obj(
        code: str, title: str, cognitive: str, order: int
    ) -> AcademyLearningObjective:
        r = await db.execute(
            select(AcademyLearningObjective).where(AcademyLearningObjective.objective_code == code)
        )
        obj = r.scalar_one_or_none()
        if not obj:
            obj = AcademyLearningObjective(
                domain_id=domain.id,
                objective_code=code,
                title=title,
                cognitive_level=cognitive,
                display_order=order,
            )
            db.add(obj)
            await db.flush()
        return obj

    obj_1_1 = await get_or_create_obj(
        "1.1", "Explain the role and function of network components", "UNDERSTAND", 1
    )
    obj_1_13 = await get_or_create_obj(
        "1.13", "Describe switching concepts (MAC learning and aging, frame switching, frame flooding, MAC address table)", "UNDERSTAND", 13
    )
    obj_1_14 = await get_or_create_obj(
        "1.14", "Explain Ethernet fundamentals (IEEE 802.3 standards, framing, duplex modes, CSMA/CD)", "UNDERSTAND", 14
    )
    obj_1_15 = await get_or_create_obj(
        "1.15", "Explain MAC addressing (48-bit hex, OUI, unicast, broadcast, multicast)", "UNDERSTAND", 15
    )
    obj_1_16 = await get_or_create_obj(
        "1.16", "Explain frame forwarding behavior, collision domains, and broadcast domains", "ANALYZE", 16
    )

    diagrams = {
        "ethernet_frame_structure": {
            "diagram_id": "d1-s4-diag-01",
            "title": "Ethernet II Frame Structure & Byte Offsets",
            "component": "EthernetFrameInspector",
            "description": "Byte-level breakdown of an IEEE 802.3 / Ethernet II frame: Preamble (7B), SFD (1B), Destination MAC (6B), Source MAC (6B), EtherType (2B), Payload (46-1500B), and FCS (4B).",
            "interactions": [
                "Inspect byte range, hex value, and OSI layer per header field",
                "Toggle optional 4-byte 802.1Q VLAN tag (TPID 0x8100)",
                "Validate minimum 64B frame padding and 1518B/1522B MTU boundaries",
            ],
            "animation_steps": [
                {"step": 1, "label": "Clock Sync (Preamble + SFD)", "detail": "7 bytes of 10101010 synchronize receiver clocks; 1 byte of 10101011 (SFD) marks frame start."},
                {"step": 2, "label": "Layer 2 Addressing (Dst + Src MAC)", "detail": "Switch ASIC reads Destination MAC first (bytes 0-5) to enable low-latency CAM lookup."},
                {"step": 3, "label": "Protocol Identification (EtherType)", "detail": "0x0800 = IPv4, 0x0806 = ARP, 0x86DD = IPv6, 0x8100 = 802.1Q VLAN tag."},
                {"step": 4, "label": "Integrity Verification (FCS)", "detail": "32-bit CRC checksum validates frame integrity; corrupted frames are silently dropped."},
            ],
            "packet_flow_explanation": "Ethernet places Destination MAC ahead of Source MAC so switching ASICs begin CAM table lookup while the remainder of the frame arrives.",
        },
        "src_vs_dst_mac": {
            "diagram_id": "d1-s4-diag-02",
            "title": "Source MAC vs. Destination MAC Across Hops",
            "component": "DiagramExplorer",
            "description": "Compares Layer 2 hop-by-hop MAC rewriting against end-to-end Layer 3 IP preservation across PC1 -> SW1 -> R1 -> Web Server.",
            "interactions": ["Step through Hop 1 (PC1 to R1) and Hop 2 (R1 to Server)", "Inspect frame headers at each link"],
            "animation_steps": [
                {"step": 1, "label": "Host Subnet Check", "detail": "PC1 compares Server IP against subnet mask; remote destination triggers ARP for R1 gateway MAC."},
                {"step": 2, "label": "Segment 1 Frame", "detail": "SrcMAC = PC1, DstMAC = R1-G0/0 | SrcIP = PC1, DstIP = Server."},
                {"step": 3, "label": "Router L2 Rewrite", "detail": "R1 strips Segment 1 Ethernet header, routes IP packet, and builds new Ethernet header: SrcMAC = R1-G0/1, DstMAC = Server."},
            ],
            "packet_flow_explanation": "MAC addresses have local link scope and change at every Layer 3 boundary, whereas IP addresses remain end-to-end (absent NAT).",
        },
        "switch_learning_process": {
            "diagram_id": "d1-s4-diag-03",
            "title": "Switch Dynamic MAC Learning Process",
            "component": "SwitchMacTableSimulator",
            "description": "Visualizes how a Layer 2 switch populates its CAM table by inspecting the Source MAC address of every incoming frame.",
            "interactions": ["Inject frame from PC1", "Inspect CAM table entry creation and 300-second aging timer reset"],
            "animation_steps": [
                {"step": 1, "label": "Ingress Frame Arrival", "detail": "Frame enters SW1 port Gi0/1 with SrcMAC=AAAA.1111.0001."},
                {"step": 2, "label": "CAM Table Write", "detail": "SW1 records VLAN 1 | AAAA.1111.0001 | DYNAMIC | Gi0/1 with 300s aging timer."},
                {"step": 3, "label": "Timer Refresh", "detail": "Subsequent frames from AAAA.1111.0001 on Gi0/1 reset the aging timer back to 300 seconds."},
            ],
            "packet_flow_explanation": "Switches ALWAYS learn from the Source MAC address on ingress - never from the Destination MAC.",
        },
        "frame_flooding": {
            "diagram_id": "d1-s4-diag-04",
            "title": "Unknown Unicast & Broadcast Frame Flooding",
            "component": "SwitchMacTableSimulator",
            "description": "Demonstrates how a switch duplicates and transmits a frame out all active ports in the same VLAN except the ingress port.",
            "interactions": ["Send ARP Request (FF:FF:FF:FF:FF:FF) or frame to unlearned MAC", "Observe ingress port exclusion"],
            "animation_steps": [
                {"step": 1, "label": "Lookup Miss or Broadcast", "detail": "DstMAC is FF:FF:FF:FF:FF:FF or absent from CAM table for VLAN 1."},
                {"step": 2, "label": "Ingress Port Exclusion", "detail": "SW1 never sends a flooded frame back out the port it arrived on."},
                {"step": 3, "label": "All-Other-Ports Replication", "detail": "Frame exits Gi0/2, Gi0/3, and Gi0/4 simultaneously."},
            ],
            "packet_flow_explanation": "Unknown unicast frames and Layer 2 broadcasts share identical forwarding mechanics: flood out all same-VLAN ports except the receiving port.",
        },
        "frame_forwarding": {
            "diagram_id": "d1-s4-diag-05",
            "title": "Known Unicast Frame Forwarding & Filtering",
            "component": "SwitchMacTableSimulator",
            "description": "Shows deterministic point-to-point frame switching when Destination MAC exists in the CAM table, plus same-port filtering.",
            "interactions": ["Send reply from PC2 to PC1", "Test hub-connected same-port filtering"],
            "animation_steps": [
                {"step": 1, "label": "CAM Hit", "detail": "SW1 finds DstMAC AAAA.1111.0001 mapped to Gi0/1 in VLAN 1."},
                {"step": 2, "label": "Dedicated Microsegment Switch", "detail": "SW1 forwards frame exclusively out Gi0/1; Gi0/3 and Gi0/4 see zero traffic."},
                {"step": 3, "label": "Same-Port Filter", "detail": "If DstMAC resolves to the exact ingress port, SW1 drops/filters the frame."},
            ],
            "packet_flow_explanation": "Known unicast forwarding isolates conversations per switch port, eliminating bandwidth waste on unrelated links.",
        },
        "mac_table_construction": {
            "diagram_id": "d1-s4-diag-06",
            "title": "Multi-Host MAC Address Table Construction",
            "component": "SwitchMacTableSimulator",
            "description": "Tracks how a switch builds multi-MAC mappings per trunk/uplink port when connected to downstream switches.",
            "interactions": ["Run traffic across SW1 <-> SW2 trunk", "Observe multiple MAC addresses bound to uplink Gi0/24"],
            "animation_steps": [
                {"step": 1, "label": "Downstream Host TX", "detail": "PC3 on SW2 transmits through trunk Gi0/24 to SW1."},
                {"step": 2, "label": "Uplink Port Multi-MAC Binding", "detail": "SW1 learns PC3's MAC on its own local trunk port Gi0/24."},
                {"step": 3, "label": "End-to-End Unicast", "detail": "Both switches maintain independent CAM tables referencing their own local interfaces."},
            ],
            "packet_flow_explanation": "Each switch builds its CAM table independently using only its own ingress physical/logical port numbers.",
        },
        "collision_domains": {
            "diagram_id": "d1-s4-diag-07",
            "title": "Collision Domains: Legacy Hub vs. Full-Duplex Switch",
            "component": "DomainBoundaryOverlay",
            "description": "Visual comparison showing how a hub shares one single collision domain across all ports while every switch port creates an independent collision domain.",
            "interactions": ["Toggle Collision Domain overlay", "Click ports to count total collision domains"],
            "animation_steps": [
                {"step": 1, "label": "Hub Shared Bus", "detail": "All 4 ports on HUB1 share 1 collision domain; simultaneous TX causes collision and CSMA/CD backoff."},
                {"step": 2, "label": "Switch Microsegmentation", "detail": "Each port on SW1 is a separate collision domain; full-duplex eliminates collisions completely."},
            ],
            "packet_flow_explanation": "Every active port on a bridge or switch terminates a collision domain; full-duplex links disable CSMA/CD.",
        },
        "broadcast_domains": {
            "diagram_id": "d1-s4-diag-08",
            "title": "Broadcast Domains: Layer 2 Switch vs. Layer 3 Router",
            "component": "DomainBoundaryOverlay",
            "description": "Illustrates how Layer 2 switches propagate broadcasts across interconnected switches in the same VLAN, while router interfaces terminate broadcast domains.",
            "interactions": ["Toggle Broadcast Domain overlay", "Count broadcast domains across multi-switch topology"],
            "animation_steps": [
                {"step": 1, "label": "Broadcast Propagation", "detail": "ARP broadcast from PC1 floods across SW1 and over trunk to SW2."},
                {"step": 2, "label": "Router Boundary", "detail": "R1 receives the broadcast on G0/0, inspects it, and does NOT forward it to G0/1."},
            ],
            "packet_flow_explanation": "Each routed interface (or VLAN) defines a separate broadcast domain; Layer 2 switches extend a single broadcast domain by default.",
        },
        "small_lan": {
            "diagram_id": "d1-s4-diag-09",
            "title": "Small Office Ethernet LAN Architecture",
            "component": "DiagramExplorer",
            "description": "Reference 10-user small office LAN with 2 access switches, 1 default-gateway router, network printer, and local file server.",
            "interactions": ["Trace local printer job vs. internet web request"],
            "animation_steps": [
                {"step": 1, "label": "Intra-LAN Print Job", "detail": "User PC -> SW1 -> SW2 -> Printer stays purely at Layer 2."},
                {"step": 2, "label": "WAN Traffic", "detail": "User PC -> SW1 -> Router R1 leaves the local broadcast domain."},
            ],
            "packet_flow_explanation": "Intra-subnet traffic uses direct destination MACs; inter-subnet traffic targets the router's LAN MAC.",
        },
        "enterprise_access_layer": {
            "diagram_id": "d1-s4-diag-10",
            "title": "Enterprise Access Layer Switching & Uplinks",
            "component": "DiagramExplorer",
            "description": "Enterprise access switch connecting IP phones, workstations, and APs over 1G/10G copper/fiber uplinks to distribution switches.",
            "interactions": ["Inspect PoE access ports vs. high-speed uplinks", "Verify duplex/speed negotiation"],
            "animation_steps": [
                {"step": 1, "label": "Endpoint Attachment", "detail": "Workstations negotiate 1000BASE-T Full-Duplex via auto-negotiation."},
                {"step": 2, "label": "Uplink Aggregation", "detail": "10GBASE-SR fiber uplinks carry aggregated user frames to the distribution layer."},
            ],
            "packet_flow_explanation": "Enterprise access switches enforce port security, full-duplex operation, and high-bandwidth uplinks to prevent oversubscription.",
        },
        "packet_journey_through_switches": {
            "diagram_id": "d1-s4-diag-11",
            "title": "End-to-End Frame Journey Through Multiple Switches",
            "component": "SwitchMacTableSimulator",
            "description": "Complete multi-hop Layer 2 trace from cold boot (empty CAM tables) through ARP broadcast, unicast ARP reply, and bi-directional TCP data frames.",
            "interactions": ["Execute Cold-Start Trace", "Inspect CAM state on SW1 and SW2 at each packet"],
            "animation_steps": [
                {"step": 1, "label": "ARP Request Broadcast", "detail": "PC1 floods FF:FF:FF:FF:FF:FF; SW1 and SW2 both learn PC1's MAC."},
                {"step": 2, "label": "ARP Reply Unicast", "detail": "Server unicasts back to PC1; SW2 and SW1 learn Server's MAC and forward without flooding."},
                {"step": 3, "label": "Steady-State Unicast", "detail": "All subsequent frames flow directly port-to-port with zero flooding."},
            ],
            "packet_flow_explanation": "Once ARP completes, every intermediate switch along the path has learned both endpoint MACs, achieving deterministic unicast switching.",
        },
    }

    lessons_spec = [
        (
            "d1-s4-l1-introduction-to-ethernet",
            "Lesson 1: Introduction to Ethernet",
            "IEEE 802.3 Ethernet architecture across Layer 1 and Layer 2 (LLC & MAC sublayers), half-duplex CSMA/CD vs. modern full-duplex switching, and duplex mismatch diagnostics.",
            obj_1_14,
            15,
            diagrams["small_lan"],
            [{"command": "show interfaces Gi0/1", "output": "GigabitEthernet0/1 is up, line protocol is up (connected)\n  Full-duplex, 1000Mb/s, media type is 10/100/1000BaseTX"}],
            """### Lesson Introduction
Ethernet (IEEE 802.3) is the dominant wired Local Area Network (LAN) technology worldwide, operating across **Layer 1 (Physical)** and **Layer 2 (Data Link)** of the OSI model. Every enterprise campus, data center rack, and branch office relies on Ethernet to frame data, address interfaces, and move packets deterministically between endpoints and routers.

### Detailed Explanation
- **Shared-Media Origins to Switched Fabrics:** Created in the 1970s at Xerox PARC over thick coaxial cable, early Ethernet was a shared half-duplex medium where only one host could transmit at a time. Modern Ethernet uses **full-duplex point-to-point links** terminated on Layer 2 switches, giving each device dedicated transmit and receive paths.
- **Layer 1 & Layer 2 Split:** At Layer 1, Ethernet defines electrical voltages, optical pulses, pinouts, and line encoding (such as PAM-5 in 1000BASE-T). At Layer 2, Ethernet defines the **Data Link sublayers**:
  - **LLC (Logical Link Control - IEEE 802.2):** Identifies the upper-layer protocol (IPv4, IPv6, ARP) encapsulated inside the frame.
  - **MAC (Media Access Control - IEEE 802.3):** Handles physical 48-bit addressing, frame delimiting, error detection (FCS), and media access control.
- **Duplex Modes:**
  - **Half-Duplex:** Uses **CSMA/CD** (Carrier Sense Multiple Access with Collision Detection); only one direction transmits at a time. Legacy/hub behavior only.
  - **Full-Duplex:** Simultaneous transmit and receive on separate wire/fiber pairs; CSMA/CD is completely disabled.

### Real-World & Enterprise Examples
- **Real-World Example:** Connecting your laptop via a Cat6 patch cable to a home/office router negotiates **1000BASE-T Full-Duplex**, giving 1 Gbps upstream and 1 Gbps downstream simultaneously.
- **Enterprise Example:** In a corporate access closet, a Cisco Catalyst 9200 switch connects 48 workstations at 1 Gbps full-duplex and uplinks to core/distribution switches over 10 Gbps SFP+ fiber links.

### CCNA & Career Relevance
- **CCNA Blueprint (1.14):** Expect exam questions testing duplex mismatches, why CSMA/CD is inactive on full-duplex switch ports, and which OSI layers Ethernet spans.
- **Career Relevance:** Every L1/L2 network troubleshooting ticket starts with checking Ethernet link state, speed/duplex negotiation, and interface error counters (`show interfaces`).

### Common Misconceptions & Troubleshooting
- **Misconception:** *"Ethernet still uses CSMA/CD on modern switches."* **Correction:** Full-duplex links cannot collide, so modern switches disable CSMA/CD.
- **Troubleshooting Importance:** A **duplex mismatch** (one side hardcoded to `full`, the other defaulting to `half`) causes severe late collisions, FCS errors, and sluggish throughput despite the link showing `up/up`.

### Summary Notes & Key Takeaways
- Ethernet operates at **OSI Layer 1 and Layer 2 (LLC + MAC sublayers)**.
- Modern switched Ethernet runs **full-duplex**, eliminating collisions and doubling effective link bandwidth.
- Always leave speed and duplex on `auto` on both ends of a Gigabit Ethernet link.""",
            [
                ("SINGLE_CHOICE", "Which two OSI layers are defined by Ethernet technologies?", [{"key": "A", "text": "Layer 1 (Physical) and Layer 2 (Data Link)"}, {"key": "B", "text": "Layer 2 (Data Link) and Layer 3 (Network)"}, {"key": "C", "text": "Layer 3 (Network) and Layer 4 (Transport)"}, {"key": "D", "text": "Layer 4 (Transport) and Layer 5 (Session)"}], ["A"], "Ethernet spans Layer 1 and Layer 2.", "Ethernet defines physical signaling (L1) and framing/MAC addressing (L2).", {"A": "Correct.", "B": "IP handles L3.", "C": "IP/TCP operate at L3/L4.", "D": "Transport/Session are upper layers."}, "Confusing Ethernet MAC addressing with IP routing.", ["show interfaces"], "Ethernet = L1 + L2."),
                ("SINGLE_CHOICE", "Which IEEE 802.3 sublayer handles 48-bit physical addressing and frame check sequence validation?", [{"key": "A", "text": "MAC (Media Access Control)"}, {"key": "B", "text": "LLC (Logical Link Control)"}, {"key": "C", "text": "TCP"}, {"key": "D", "text": "ICMP"}], ["A"], "The MAC sublayer handles physical addressing and FCS.", "MAC manages hardware addresses, frame framing, and CRC error detection.", {"A": "Correct.", "B": "LLC identifies upper-layer protocols.", "C": "TCP is Layer 4.", "D": "ICMP is Layer 3."}, "Reversing LLC and MAC roles.", ["show interfaces"], "MAC = Hardware Address & FCS."),
                ("SINGLE_CHOICE", "What happens to CSMA/CD when two Ethernet switches connect via a 1000BASE-T full-duplex link?", [{"key": "A", "text": "CSMA/CD is disabled because separate transmit and receive paths prevent collisions"}, {"key": "B", "text": "CSMA/CD runs twice as fast"}, {"key": "C", "text": "CSMA/CD forces the link into half-duplex"}, {"key": "D", "text": "CSMA/CD replaces ARP"}], ["A"], "Full-duplex disables CSMA/CD.", "Separate TX and RX pairs allow simultaneous transmission with zero collisions.", {"A": "Correct.", "B": "It is turned off entirely.", "C": "1000BASE-T operates full-duplex.", "D": "ARP is independent of duplex."}, "Thinking CSMA/CD is active on modern switch-to-switch links.", ["show interfaces status"], "Full-Duplex = No Collisions = No CSMA/CD."),
                ("SCENARIO_BASED", "A switch port is hardcoded to 100 Mbps Full-Duplex while the attached server NIC is set to Auto-Negotiate. What condition results?", [{"key": "A", "text": "Duplex mismatch causing late collisions on the server and FCS/CRC errors on the switch"}, {"key": "B", "text": "The link automatically upgrades to 10 Gbps"}, {"key": "C", "text": "Both sides negotiate full-duplex cleanly"}, {"key": "D", "text": "The switch disables MAC learning"}], ["A"], "Hardcoded full-duplex + auto-negotiation creates a duplex mismatch.", "When auto-negotiation detects no pulses from a hardcoded peer, it senses speed (100 Mbps) and falls back to half-duplex.", {"A": "Correct.", "B": "Speed drops to 100 Mbps.", "C": "Auto-negotiation defaults to half-duplex when peer disables auto-neg.", "D": "MAC learning still occurs on valid frames."}, "Assuming auto-negotiation detects full-duplex without negotiation pulses.", ["show interfaces counters errors"], "Hardcoded Full + Auto = Duplex Mismatch."),
                ("MULTI_SELECT", "Select TWO functions of the Logical Link Control (LLC) sublayer.", [{"key": "A", "text": "Communicates with upper-layer network protocols"}, {"key": "B", "text": "Identifies which Network-layer protocol is encapsulated in the frame"}, {"key": "C", "text": "Generates 48-bit burned-in MAC addresses"}, {"key": "D", "text": "Transmits electrical voltage pulses onto copper pairs"}], ["A", "B"], "LLC bridges Data Link framing to Network-layer protocols.", "IEEE 802.2 LLC interfaces with L3 protocols and identifies the encapsulated payload type.", {"A": "Correct.", "B": "Correct.", "C": "Handled by the MAC sublayer.", "D": "Handled by Layer 1 PHY."}, "Assigning physical signaling or MAC addresses to LLC.", ["show interfaces"], "LLC = Logical link to Layer 3."),
            ],
        ),
        (
            "d1-s4-l2-ethernet-standards",
            "Lesson 2: Ethernet Standards",
            "IEEE 802.3 physical media standards from 100BASE-TX (802.3u) and 1000BASE-T (802.3ab) to 10GBASE-SR/LR (802.3ae), distance limits, copper pairs, and fiber optics.",
            obj_1_14,
            15,
            diagrams["enterprise_access_layer"],
            [{"command": "show interfaces status", "output": "Port      Name               Status       Vlan       Duplex  Speed Type\nGi0/1     Workstation-01     connected    10         a-full  a-1000 10/100/1000BaseTX\nTe1/0/1   Dist-Uplink-01     connected    trunk      full    10G   SFP-10GBase-SR"}],
            """### Lesson Introduction
IEEE 802.3 defines standardized Ethernet physical layer implementations across copper twisted-pair and fiber-optic cabling. Understanding standard naming conventions (`<Speed>BASE-<Media>`) lets you immediately determine link speed, maximum cable distance, and required transceiver type.

### Detailed Explanation
| IEEE Standard | Common Name | Speed | Media & Max Distance |
|---|---|---|---|
| **802.3u** | **100BASE-TX** (Fast Ethernet) | 100 Mbps | Cat5+ UTP, 100 meters |
| **802.3ab** | **1000BASE-T** (Gigabit Ethernet) | 1 Gbps | Cat5e/Cat6 UTP (all 4 pairs), 100 meters |
| **802.3z** | **1000BASE-LX / SX** | 1 Gbps | Single-mode (up to 5 km) / Multimode fiber (550 m) |
| **802.3ae** | **10GBASE-SR / LR** | 10 Gbps | OM3/OM4 MMF (300-400 m) / SMF (10 km) |
| **802.3an** | **10GBASE-T** | 10 Gbps | Cat6a UTP (100 m), Cat6 (55 m) |
| **802.3ba** | **40GBASE-SR4 / 100GBASE-LR4** | 40 / 100 Gbps | Data center spine-leaf fiber uplinks |

- **Decoding `<Speed>BASE-<Suffix>`:**
  - **Speed:** `100` = 100 Mbps, `1000` = 1 Gbps, `10G` = 10 Gbps.
  - **BASE:** Baseband signaling (entire channel carries a single digital signal).
  - **Suffix:** `T` = Twisted-pair copper, `SX`/`SR` = Short-range multimode fiber (850 nm), `LX`/`LR` = Long-range single-mode fiber (1310 nm).

### Real-World & Enterprise Examples
- **Real-World Example:** Cat5e cables run 1000BASE-T at 1 Gbps up to 100 meters using all four twisted wire pairs simultaneously.
- **Enterprise Example:** Access switches connect user desks over **1000BASE-T** copper and uplink to distribution switches over **10GBASE-SR** duplex OM4 fiber.

### CCNA & Career Relevance
- **CCNA Blueprint (1.14):** Memorize standard speeds, maximum distances (`100 m` for UTP copper), and whether a suffix indicates copper (`T`) or fiber (`SX`, `LX`, `SR`, `LR`).
- **Career Relevance:** Ordering the wrong SFP transceiver (e.g., 10GBASE-LR single-mode optic on multimode fiber) causes immediate physical link failure during switch deployments.

### Common Misconceptions & Troubleshooting
- **Misconception:** *"1000BASE-T only uses 2 pairs like 100BASE-TX."* **Correction:** 100BASE-TX uses 2 pairs (pins 1,2,3,6), whereas 1000BASE-T uses all 4 pairs (8 wires) bi-directionally.
- **Troubleshooting Importance:** A single broken wire in Pair 3 or Pair 4 drops a 1000BASE-T link down to 100 Mbps or breaks link entirely.

### Summary Notes & Key Takeaways
- Standard copper UTP Ethernet distance limit is **100 meters**.
- `T` = Twisted Pair; `S` (`SX`/`SR`) = Short-reach Multimode Fiber; `L` (`LX`/`LR`) = Long-reach Single-Mode Fiber.
- Always match transceiver wavelength and fiber mode on both ends.""",
            [
                ("SINGLE_CHOICE", "What is the maximum standardized cable segment length for 1000BASE-T Ethernet over Cat5e/Cat6 UTP?", [{"key": "A", "text": "100 meters"}, {"key": "B", "text": "550 meters"}, {"key": "C", "text": "10 kilometers"}, {"key": "D", "text": "50 meters"}], ["A"], "1000BASE-T copper UTP has a 100-meter limit.", "All standard twisted-pair copper Ethernet specs (100BASE-TX, 1000BASE-T, 10GBASE-T on Cat6a) cap at 100m.", {"A": "Correct.", "B": "1000BASE-SX multimode fiber limit.", "C": "10GBASE-LR single-mode fiber limit.", "D": "Too short."}, "Confusing copper 100m limits with fiber distances.", ["show interfaces transceiver"], "Copper UTP = 100m."),
                ("SINGLE_CHOICE", "Which IEEE 802.3 standard defines 10 Gbps Ethernet over fiber-optic cabling?", [{"key": "A", "text": "802.3ae"}, {"key": "B", "text": "802.3ab"}, {"key": "C", "text": "802.3u"}, {"key": "D", "text": "802.11ax"}], ["A"], "IEEE 802.3ae defines 10 Gigabit fiber Ethernet.", "802.3ae covers 10GBASE-SR/LR/ER over optical fiber.", {"A": "Correct.", "B": "802.3ab is 1000BASE-T copper.", "C": "802.3u is 100BASE-TX Fast Ethernet.", "D": "802.11ax is Wi-Fi 6."}, "Mixing up 802.3ab (1G copper) and 802.3ae (10G fiber).", ["show interfaces status"], "3ae = 10G fiber."),
                ("SINGLE_CHOICE", "In Ethernet naming such as 10GBASE-LR, what does 'LR' indicate?", [{"key": "A", "text": "Long Reach over single-mode fiber"}, {"key": "B", "text": "Local Ring over coaxial cable"}, {"key": "C", "text": "Low Rate over Cat5 UTP"}, {"key": "D", "text": "Loopback Relay"}], ["A"], "LR stands for Long Reach single-mode fiber.", "10GBASE-LR uses 1310 nm lasers over single-mode fiber up to 10 km.", {"A": "Correct.", "B": "Coax is obsolete.", "C": "T denotes twisted pair.", "D": "Not a physical standard."}, "Confusing SR (Short Reach MMF) with LR (Long Reach SMF).", ["show inventory"], "S = Short/MMF, L = Long/SMF."),
                ("MULTI_SELECT", "Select TWO differences between 100BASE-TX and 1000BASE-T.", [{"key": "A", "text": "1000BASE-T uses all 4 twisted pairs while 100BASE-TX uses 2 pairs"}, {"key": "B", "text": "1000BASE-T delivers 1000 Mbps while 100BASE-TX delivers 100 Mbps"}, {"key": "C", "text": "1000BASE-T extends maximum UTP distance to 1,000 meters"}, {"key": "D", "text": "100BASE-TX requires single-mode fiber"}], ["A", "B"], "1000BASE-T uses 4 pairs for 1 Gbps over the same 100m UTP limit.", "Gigabit copper transmits simultaneously across all 4 pairs (pins 1-8) to achieve 10x throughput.", {"A": "Correct.", "B": "Correct.", "C": "Both cap at 100 meters.", "D": "TX indicates copper twisted pair."}, "Assuming 1000BASE-T increases UTP distance beyond 100m.", ["show controllers ethernet-controller"], "1000BASE-T = 4 pairs, 1 Gbps, 100m."),
                ("SCENARIO_BASED", "A technician installs a 10GBASE-SR SFP+ module in Switch A and a 10GBASE-LR SFP+ module in Switch B connected by OM4 multimode fiber. What happens?", [{"key": "A", "text": "The physical link stays down/down due to mismatched wavelengths and fiber optics"}, {"key": "B", "text": "The link negotiates down to 1 Gbps automatically"}, {"key": "C", "text": "The switches bridge the wavelength mismatch at Layer 2"}, {"key": "D", "text": "Only broadcast traffic passes"}], ["A"], "Mismatched SR (850nm) and LR (1310nm) optics prevent Layer 1 link establishment.", "Optical transceivers do not auto-negotiate mismatched wavelengths or core diameters.", {"A": "Correct.", "B": "SFP+ optics do not downshift across SR/LR.", "C": "Layer 2 cannot function without Layer 1 carrier.", "D": "No frames pass when Layer 1 is down."}, "Thinking optical SFPs auto-negotiate like 1000BASE-T copper.", ["show interfaces transceiver detail"], "Match SR-to-SR and LR-to-LR."),
            ],
        ),
        (
            "d1-s4-l3-ethernet-frames",
            "Lesson 3: Ethernet Frames",
            "Complete byte-level structure of Ethernet II frames: Preamble, SFD, Destination MAC, Source MAC, 802.1Q tag, EtherType, 46-1500B payload, and 4B CRC-32 FCS.",
            obj_1_14,
            20,
            diagrams["ethernet_frame_structure"],
            [{"command": "show interfaces Gi0/1 counters errors", "output": "Port        Align-Err     FCS-Err    Xmit-Err     Rcv-Err  UnderSize\nGi0/1               0           0           0           0          0"}],
            """### Lesson Introduction
Every Layer 3 packet (IPv4, IPv6, ARP) traveling across an Ethernet LAN must be encapsulated inside an **Ethernet frame**. Knowing the exact byte size and purpose of every header and trailer field lets you read Wireshark captures and calculate MTU/overhead accurately.

### Detailed Explanation
| Field | Size (Bytes) | Purpose |
|---|---|---|
| **Preamble** | 7 | Alternating `10101010` bits synchronizing receiver clock timing (Layer 1 framing). |
| **SFD (Start Frame Delimiter)** | 1 | `10101011` pattern signaling the exact start of the Destination MAC address. |
| **Destination MAC** | 6 | 48-bit MAC address of the next-hop recipient (unicast, broadcast, or multicast). |
| **Source MAC** | 6 | 48-bit MAC address of the transmitting interface. |
| **802.1Q Tag (Optional)** | 4 | Inserted on VLAN trunks (`TPID 0x8100` + PCP/DEI + 12-bit VLAN ID). |
| **EtherType / Length** | 2 | Values `>= 0x0600` (1536) identify protocol (`0x0800` IPv4, `0x0806` ARP, `0x86DD` IPv6); `<= 1500` indicates IEEE 802.3 byte length. |
| **Payload (Data + Pad)** | 46-1500 | Encapsulated L3 packet. If payload `< 46 bytes`, zero-padding is added so minimum frame size reaches **64 bytes** (excluding Preamble/SFD). |
| **FCS (Frame Check Sequence)** | 4 | 32-bit Cyclic Redundancy Check (CRC-32) trailer for bit-error detection. |

- **Standard Frame Size Math (Excluding 8-byte Preamble/SFD):**
  - **Minimum Valid Frame:** `6 + 6 + 2 + 46 + 4 = 64 bytes` (frames `< 64 bytes` are discarded as **runts**).
  - **Maximum Untagged Frame:** `6 + 6 + 2 + 1500 + 4 = 1518 bytes` (`1522 bytes` with an 802.1Q VLAN tag; frames `> 1518/1522 bytes` on standard MTU ports are discarded as **giants**).

### Real-World & Enterprise Examples
- **Real-World Example:** An ARP request packet is only 28 bytes long, so the sender pads the Ethernet payload with 18 zero-bytes to reach the 46-byte minimum payload (64-byte frame).
- **Enterprise Example:** Data center storage networks enable **Jumbo Frames** (9000-byte MTU) across every switch port in the path to reduce CPU interrupt overhead during iSCSI/vMotion transfers.

### CCNA & Career Relevance
- **CCNA Blueprint (1.14):** Memorize the 6-byte MAC fields, 2-byte EtherType values (`0x0800`, `0x0806`, `0x86DD`), 46-1500 byte payload, 4-byte FCS, and 64-1518 byte frame boundaries.
- **Career Relevance:** Wireshark strips Preamble, SFD, and usually FCS before displaying frames - understanding why a 60-byte capture frame is valid (64B minus 4B FCS) prevents false troubleshooting assumptions.

### Common Misconceptions & Troubleshooting
- **Misconception:** *"The 8-byte Preamble and SFD count toward the 1518-byte Ethernet frame size."* **Correction:** Frame size (`64-1518 bytes`) is measured from Destination MAC through FCS.
- **Troubleshooting Importance:** Rising `CRC` or `input errors` in `show interfaces` point directly to FCS failures caused by bad patch cables, electromagnetic interference, or failing optics.

### Summary Notes & Key Takeaways
- Ethernet II header + trailer overhead = **18 bytes** (`6 Dst + 6 Src + 2 Type + 4 FCS`), or **22 bytes** with 802.1Q.
- **Destination MAC comes before Source MAC** to enable fast hardware switching lookups.
- Valid untagged frame size: **64 to 1518 bytes**.""",
            [
                ("SINGLE_CHOICE", "Why does the Ethernet frame place the Destination MAC address before the Source MAC address?", [{"key": "A", "text": "So a switch can begin looking up the destination port in its CAM table immediately as the frame arrives"}, {"key": "B", "text": "Because switches ignore the Source MAC address"}, {"key": "C", "text": "To encrypt the payload before transmission"}, {"key": "D", "text": "Because IPv4 addresses are stored inside the Preamble"}], ["A"], "Placing Destination MAC first minimizes switching latency.", "Switch hardware reads bytes 0-5 immediately to start CAM lookup while remaining frame bytes arrive.", {"A": "Correct.", "B": "Switches always inspect Source MAC to learn.", "C": "Ethernet headers are unencrypted.", "D": "Preamble is clock-sync bits."}, "Thinking switches read Source MAC first because learning happens first conceptually.", ["show interfaces"], "DstMAC first = fast forwarding lookup."),
                ("SINGLE_CHOICE", "What is the standard byte size of an untagged Ethernet II frame (from Destination MAC through FCS) carrying a 1500-byte IPv4 packet?", [{"key": "A", "text": "1518 bytes"}, {"key": "B", "text": "1500 bytes"}, {"key": "C", "text": "1522 bytes"}, {"key": "D", "text": "1526 bytes"}], ["A"], "1500B payload + 14B header + 4B FCS = 1518 bytes.", "6B DstMAC + 6B SrcMAC + 2B EtherType + 1500B Payload + 4B FCS = 1518 bytes.", {"A": "Correct.", "B": "1500B is the Layer 3 MTU payload only.", "C": "1522B includes a 4-byte 802.1Q VLAN tag.", "D": "1526B includes the 8-byte Preamble/SFD."}, "Forgetting the 18 bytes of L2 header + FCS overhead.", ["show interfaces | include MTU"], "1500 MTU + 18 L2 = 1518B frame."),
                ("SINGLE_CHOICE", "Which EtherType hexadecimal value indicates an encapsulated IPv4 packet?", [{"key": "A", "text": "0x0800"}, {"key": "B", "text": "0x0806"}, {"key": "C", "text": "0x86DD"}, {"key": "D", "text": "0x8100"}], ["A"], "0x0800 identifies IPv4.", "Standard EtherTypes: 0x0800 (IPv4), 0x0806 (ARP), 0x86DD (IPv6), 0x8100 (802.1Q).", {"A": "Correct.", "B": "0x0806 is ARP.", "C": "0x86DD is IPv6.", "D": "0x8100 is 802.1Q VLAN tagging."}, "Mixing up 0x0800 (IPv4) and 0x0806 (ARP).", ["show interfaces"], "0x0800 = IPv4 | 0x0806 = ARP | 0x86DD = IPv6."),
                ("SCENARIO_BASED", "A switch interface receives a 52-byte frame with a failing CRC check. How does the switch classify and handle it?", [{"key": "A", "text": "Drops it as a runt/corrupted frame without forwarding it"}, {"key": "B", "text": "Pads it to 64 bytes and floods it"}, {"key": "C", "text": "Routes it to the default gateway"}, {"key": "D", "text": "Buffers it until a TCP retransmission arrives"}], ["A"], "Frames under 64 bytes (runts) or failing FCS are immediately discarded.", "Switches never forward frames that fail minimum size (64B) or CRC-32 FCS validation.", {"A": "Correct.", "B": "Switches never pad or forward corrupt frames.", "C": "Layer 2 switches do not route corrupt frames.", "D": "Switches do not perform TCP error recovery."}, "Assuming switches repair or retransmit corrupted Ethernet frames.", ["show interfaces counters errors"], "Bad FCS or < 64B = Drop."),
                ("MULTI_SELECT", "Select TWO fields in an Ethernet II frame that are each 6 bytes (48 bits) long.", [{"key": "A", "text": "Destination MAC Address"}, {"key": "B", "text": "Source MAC Address"}, {"key": "C", "text": "Frame Check Sequence (FCS)"}, {"key": "D", "text": "EtherType"}], ["A", "B"], "Both Destination MAC and Source MAC are 6 bytes (48 bits) each.", "MAC addresses are 48-bit (6-byte) identifiers; FCS is 4 bytes and EtherType is 2 bytes.", {"A": "Correct.", "B": "Correct.", "C": "FCS is 4 bytes (32 bits).", "D": "EtherType is 2 bytes (16 bits)."}, "Confusing 4-byte FCS or 2-byte EtherType with 6-byte MAC fields.", ["show mac address-table"], "MAC = 6 bytes (48 bits)."),
            ],
        ),
        (
            "d1-s4-l4-mac-addresses",
            "Lesson 4: MAC Addresses",
            "48-bit hexadecimal MAC format, 24-bit OUI vs. 24-bit vendor serial, I/G and U/L control bits, and MAC flapping diagnostics.",
            obj_1_15,
            20,
            diagrams["src_vs_dst_mac"],
            [{"command": "show interfaces Gi0/1 | include bia", "output": "  Hardware is Gigabit Ethernet, address is 001a.2b3c.4d01 (bia 001a.2b3c.4d01)"}],
            """### Lesson Introduction
Every Ethernet network interface controller (NIC) uses a **48-bit (6-byte) Media Access Control (MAC) address** - also called a **Burned-In Address (BIA)** - to uniquely identify endpoints on a local Layer 2 broadcast domain.

### Detailed Explanation
- **Hexadecimal Representations (12 hex digits = 48 bits):**
  - **Cisco IOS Format:** `001A.2B3C.4D5E` (three groups of 4 hex characters separated by dots).
  - **IEEE / Linux / Wireshark Format:** `00:1A:2B:3C:4D:5E` or `00-1A-2B-3C-4D-5E`.
- **Two 24-Bit Halves of a BIA:**
  - **First 24 bits (3 bytes / 6 hex digits) - OUI (Organizationally Unique Identifier):** Assigned by IEEE to the hardware manufacturer (e.g., Cisco, Intel, Dell).
  - **Last 24 bits (3 bytes / 6 hex digits) - Vendor-Assigned / NIC Specific:** Unique serial value assigned by the manufacturer to that specific interface.
- **Special Control Bits in the First Byte (Most Significant Byte):**
  - **Bit 0 (I/G - Individual/Group bit):** `0` = **Unicast** (single destination NIC); `1` = **Multicast or Broadcast** (group of NICs). Notice how the first hex digit of an IPv4 multicast MAC (`01:00:5E:...`) ends in `1` (odd hex digit = I/G bit set to `1`).
  - **Bit 1 (U/L - Universal/Local bit):** `0` = Universally administered (IEEE BIA); `1` = Locally administered (software-overridden or virtual MAC).

### Real-World & Enterprise Examples
- **Real-World Example:** Running `ipconfig /all` on Windows or `ip link show` on Linux reveals your NIC's physical MAC address and OUI vendor prefix.
- **Enterprise Example:** Network Access Control (NAC) and DHCP reservations match a device's OUI and MAC address to assign corporate laptops to the employee VLAN while quarantining unknown MACs.

### CCNA & Career Relevance
- **CCNA Blueprint (1.15):** Recognize all three hex notations (`xxxx.xxxx.xxxx`, `xx:xx:xx:xx:xx:xx`, `xx-xx-xx-xx-xx-xx`), distinguish the 24-bit OUI from the 24-bit vendor ID, and identify unicast vs. multicast/broadcast MACs.
- **Career Relevance:** Quickly reading the OUI in `show mac address-table` tells you whether a device on port `Gi0/14` is a Cisco IP phone, an HP printer, or a VMware virtual NIC.

### Common Misconceptions & Troubleshooting
- **Misconception:** *"A device only has one MAC address."* **Correction:** A device has one MAC address **per network interface** (wired Ethernet NIC, Wi-Fi adapter, and each routed router port all have distinct MACs).
- **Troubleshooting Importance:** Virtual machines or misconfigured network adapters using duplicate MAC addresses cause **MAC flapping** alerts on switches (`%SW_MATM-4-MACFLAP_NOTIF`), breaking connectivity intermittently.

### Summary Notes & Key Takeaways
- MAC address = **48 bits (6 bytes / 12 hex digits)** = **24-bit OUI** + **24-bit Vendor ID**.
- First byte LSB (`I/G` bit): `0` = Unicast, `1` = Multicast/Broadcast.
- Cisco IOS displays MACs in dotted triplets: `aaaa.bbbb.cccc`.""",
            [
                ("SINGLE_CHOICE", "How many bits long is a standard IEEE 802.3 Ethernet MAC address, and how are its two halves divided?", [{"key": "A", "text": "48 bits total: 24-bit OUI + 24-bit vendor-assigned serial"}, {"key": "B", "text": "32 bits total: 16-bit OUI + 16-bit host ID"}, {"key": "C", "text": "64 bits total: 32-bit OUI + 32-bit interface ID"}, {"key": "D", "text": "128 bits total: 64-bit network + 64-bit EUI-64"}], ["A"], "MAC addresses are 48 bits split into a 24-bit OUI and 24-bit vendor identifier.", "6 bytes = 48 bits = 12 hexadecimal digits (6 hex digits OUI + 6 hex digits NIC ID).", {"A": "Correct.", "B": "32 bits is an IPv4 address.", "C": "64 bits is an IPv6 interface ID.", "D": "128 bits is an IPv6 address."}, "Confusing 32-bit IPv4 or 128-bit IPv6 lengths with 48-bit MAC addresses.", ["show interfaces | include bia"], "48 bits = 24b OUI + 24b Vendor."),
                ("SINGLE_CHOICE", "Which Cisco IOS command output format represents a valid Ethernet MAC address?", [{"key": "A", "text": "0050.56ab.12cd"}, {"key": "B", "text": "192.168.10.25"}, {"key": "C", "text": "0050.56ab.12cd.ef01"}, {"key": "D", "text": "fe80::1"}], ["A"], "Cisco IOS formats 48-bit MAC addresses as three 4-hex-digit groups separated by periods.", "0050.56ab.12cd contains exactly 12 hexadecimal digits (48 bits).", {"A": "Correct.", "B": "IPv4 dotted-decimal address.", "C": "64 bits (16 hex digits) - too long.", "D": "IPv6 link-local address."}, "Miscounting hex characters (12 hex digits = 48 bits).", ["show mac address-table"], "Cisco MAC format = xxxx.xxxx.xxxx."),
                ("SINGLE_CHOICE", "What does the first 24 bits (first 6 hex digits) of a Burned-In MAC Address identify?", [{"key": "A", "text": "The Organizationally Unique Identifier (OUI) of the NIC manufacturer"}, {"key": "B", "text": "The VLAN ID assigned by the switch"}, {"key": "C", "text": "The IP subnet mask"}, {"key": "D", "text": "The default gateway port"}], ["A"], "The upper 24 bits form the IEEE-assigned OUI.", "IEEE assigns each manufacturer one or more 24-bit OUI prefixes.", {"A": "Correct.", "B": "VLAN IDs live in 802.1Q tags.", "C": "Subnet masks belong to Layer 3.", "D": "Switch ports are tracked in the CAM table."}, "Confusing OUI with Layer 3 network prefixes.", ["show arp"], "First 24 bits = OUI (Vendor)."),
                ("SCENARIO_BASED", "A switch logs `%SW_MATM-4-MACFLAP_NOTIF: Host 000c.2944.8811 in vlan 10 is flapping between port Gi0/3 and port Gi0/9`. What is the most likely cause?", [{"key": "A", "text": "Two devices share the same MAC address or an unmanaged loop exists between Gi0/3 and Gi0/9"}, {"key": "B", "text": "The switch's 300-second aging timer expired normally"}, {"key": "C", "text": "DNS resolution failed on VLAN 10"}, {"key": "D", "text": "The router changed its IPv4 subnet mask"}], ["A"], "Rapidly seeing the same Source MAC on two different switch ports indicates a duplicate MAC or L2 loop.", "Each frame arrival overwrites the CAM port binding, triggering a MAC flap warning.", {"A": "Correct.", "B": "Normal aging removes entries cleanly without flapping.", "C": "DNS is Layer 7.", "D": "Router IP changes do not move a host MAC across switchports."}, "Ignoring MAC flap messages as harmless informational logs.", ["show mac address-table address 000c.2944.8811"], "MAC Flap = Duplicate MAC or L2 Loop."),
                ("MULTI_SELECT", "Select TWO true statements about MAC addresses on a dual-NIC enterprise server.", [{"key": "A", "text": "Each physical Ethernet port on the server has its own unique burned-in MAC address"}, {"key": "B", "text": "Administrators can configure a locally administered MAC address in software"}, {"key": "C", "text": "Both physical ports must share the exact same hardware BIA"}, {"key": "D", "text": "MAC addresses automatically change every time the server reboots"}], ["A", "B"], "MAC addresses are assigned per interface and can be overridden via locally administered MACs.", "Every NIC interface carries its own BIA, though hypervisors and OS drivers can assign virtual/LAA MACs.", {"A": "Correct.", "B": "Correct.", "C": "Each interface has a unique BIA.", "D": "BIAs persist in hardware across reboots."}, "Thinking a computer has one global MAC shared across Wi-Fi and Ethernet.", ["ip link show"], "1 NIC = 1 MAC."),
            ],
        ),
        (
            "d1-s4-l5-unicast-traffic",
            "Lesson 5: Unicast Traffic",
            "One-to-one unicast MAC identification (I/G bit = 0), known unicast switching vs. unknown unicast flooding, and asymmetric CAM vs. ARP aging behavior.",
            obj_1_15,
            15,
            diagrams["frame_forwarding"],
            [{"command": "show ip arp", "output": "Protocol  Address          Age (min)  Hardware Addr   Type   Interface\nInternet  10.1.1.1                12   0011.2233.4455  ARPA   GigabitEthernet0/0"}],
            """### Lesson Introduction
**Unicast** is one-to-one communication between a single source interface and a single destination interface. Over 90% of steady-state enterprise application traffic - web browsing, database queries, SSH sessions, and file transfers - travels as unicast frames.

### Detailed Explanation
- **Unicast MAC Rule:** Bit 0 (the least significant bit of the first byte, called the `I/G` bit) is **`0`**. That means the second hexadecimal digit of a unicast MAC address is always **even** (`0, 2, 4, 6, 8, A, C, E`) - for example, `00:1B:44:11:3A:B7` (`0x00` ends in `0`).
- **Two Cases of Unicast Frames on a Switch:**
  - **Known Unicast:** The Destination MAC is already present in the switch's MAC address table. The switch forwards the frame **only out the single exit port** mapped to that MAC.
  - **Unknown Unicast:** The Destination MAC is a valid unicast address, but the switch has not learned it yet (or its 300-second aging timer expired). The switch must **flood** the frame out all active ports in that VLAN except the ingress port.
- **End-to-End vs. Local Unicast:**
  - If the destination IP is in the **same subnet**, the Ethernet Destination MAC is the **target host's MAC**.
  - If the destination IP is in a **remote subnet**, the Ethernet Destination MAC is the **default gateway router's MAC**.

### Real-World & Enterprise Examples
- **Real-World Example:** Downloading a PDF from a web server produces unicast frames carrying `DstMAC = Your Laptop MAC` on the final LAN segment.
- **Enterprise Example:** Financial trading workstations rely on deterministic known-unicast forwarding through low-latency top-of-rack switches so market data reaches only the intended execution engine.

### CCNA & Career Relevance
- **CCNA Blueprint (1.15 & 1.16):** Identify unicast MAC addresses by checking whether the second hex digit is even (`0, 2, 4, 6, 8, A, C, E`), and differentiate known unicast forwarding from unknown unicast flooding.
- **Career Relevance:** Excessive unknown unicast flooding in a data center indicates asymmetric routing or mismatched CAM vs. ARP timers (`300s` CAM aging vs. `4-hour` Cisco ARP cache).

### Common Misconceptions & Troubleshooting
- **Misconception:** *"A unicast frame is never flooded by a switch."* **Correction:** An **unknown unicast** frame is flooded just like a broadcast until the destination replies and its MAC is learned.
- **Troubleshooting Importance:** Check `show mac address-table aging-time` and `show ip arp` if periodic bursts of unicast traffic flood across access switches.

### Summary Notes & Key Takeaways
- Unicast = **one-to-one** delivery; first byte LSB (`I/G`) = **`0`** (second hex digit is even).
- **Known unicast** -> forwarded to 1 specific port.
- **Unknown unicast** -> flooded out all other ports in the same VLAN.""",
            [
                ("SINGLE_CHOICE", "Which MAC address is guaranteed to be a unicast MAC address based on its first byte?", [{"key": "A", "text": "02:42:ac:11:00:02"}, {"key": "B", "text": "01:00:5e:00:00:05"}, {"key": "C", "text": "ff:ff:ff:ff:ff:ff"}, {"key": "D", "text": "33:33:00:00:00:01"}], ["A"], "0x02 in binary is 00000010, so the least significant I/G bit is 0 (unicast).", "An even second hex digit (2 in 02) indicates I/G bit = 0 (unicast).", {"A": "Correct.", "B": "0x01 has LSB=1 (IPv4 multicast).", "C": "All 1s is Layer 2 broadcast.", "D": "0x33 has LSB=1 (IPv6 multicast)."}, "Looking at the first hex digit instead of the second hex digit (LSB of byte 0).", ["show mac address-table"], "Second hex digit even = Unicast."),
                ("SINGLE_CHOICE", "How does a Layer 2 switch handle a frame destined for a unicast MAC address that is NOT currently in its MAC address table?", [{"key": "A", "text": "Floods the frame out all active ports in the same VLAN except the ingress port"}, {"key": "B", "text": "Drops the frame and sends an ICMP Destination Unreachable"}, {"key": "C", "text": "Sends the frame only to the default gateway"}, {"key": "D", "text": "Broadcasts an ARP request on behalf of the sender"}], ["A"], "Unknown unicast frames are flooded across all other ports in the same VLAN.", "Without a CAM table match, the switch floods the frame so the target host can receive and answer it.", {"A": "Correct.", "B": "Switches do not drop unknown unicast frames or generate ICMP.", "C": "Switches do not know which port holds a router without a CAM hit.", "D": "Switches never generate ARP requests for transit frames."}, "Thinking switches drop unknown unicast frames like routers drop unknown routes.", ["show mac address-table"], "Unknown Unicast = Flood."),
                ("SCENARIO_BASED", "PC1 (10.1.1.10/24) sends a unicast packet to Server1 (10.1.2.50/24). Default gateway R1 has IP 10.1.1.1 (MAC 0011.2233.4455). What is the Destination MAC of the frame leaving PC1?", [{"key": "A", "text": "0011.2233.4455 (R1's LAN interface MAC)"}, {"key": "B", "text": "Server1's burned-in MAC address"}, {"key": "C", "text": "FFFF.FFFF.FFFF"}, {"key": "D", "text": "PC1's own MAC address"}], ["A"], "Off-subnet IP packets are encapsulated in a Layer 2 frame addressed to the default gateway's MAC.", "PC1 sees 10.1.2.50 is outside 10.1.1.0/24 and resolves R1's MAC via ARP.", {"A": "Correct.", "B": "Server1 is on a different Layer 2 broadcast domain.", "C": "Data frames are unicast, not broadcast.", "D": "Source MAC is PC1's MAC."}, "Putting the remote server's MAC in the local Ethernet header.", ["show ip arp"], "Remote IP -> Gateway MAC."),
                ("SINGLE_CHOICE", "Why can excessive unknown unicast flooding occur in a network where Cisco default timers are left unchanged?", [{"key": "A", "text": "Switch MAC tables age out in 300 seconds (5 minutes) while router ARP caches hold entries for 4 hours"}, {"key": "B", "text": "Switches only hold 10 MAC addresses maximum"}, {"key": "C", "text": "ARP packets are blocked by default on switches"}, {"key": "D", "text": "Unicast frames expire after 1 second"}], ["A"], "Asymmetric traffic can let a switch's 300s MAC entry expire while the router's 4-hour ARP entry remains valid.", "When the router forwards return traffic without re-ARPing, the switch lacks the MAC entry and floods the unicast frames.", {"A": "Correct.", "B": "Enterprise switches hold thousands of MACs.", "C": "Switches flood ARP normally.", "D": "Ethernet frames have no TTL timer."}, "Overlooking the 300s CAM vs 4-hour ARP timer mismatch.", ["show mac address-table aging-time"], "CAM = 300s | ARP = 4 hrs."),
                ("MULTI_SELECT", "Select TWO characteristics of known unicast frame forwarding on a full-duplex switch.", [{"key": "A", "text": "The frame is transmitted exclusively out the single port associated with the Destination MAC"}, {"key": "B", "text": "Unrelated ports on the switch never see the frame, preserving bandwidth and privacy"}, {"key": "C", "text": "The switch rewrites both Source and Destination MAC addresses"}, {"key": "D", "text": "The switch increments the IPv4 TTL field"}], ["A", "B"], "Known unicast switching provides dedicated point-to-point delivery without modifying L2/L3 headers.", "Switches forward frames cleanly out the matching egress port while keeping unrelated ports silent.", {"A": "Correct.", "B": "Correct.", "C": "Layer 2 switches preserve original Src/Dst MACs.", "D": "Routers decrement TTL; switches never touch IP headers."}, "Confusing transparent Layer 2 switching with Layer 3 routing.", ["show mac address-table"], "Known Unicast = 1-to-1 Port Switching."),
            ],
        ),
        (
            "d1-s4-l6-broadcast-traffic",
            "Lesson 6: Broadcast Traffic",
            "Layer 2 broadcast address FF:FF:FF:FF:FF:FF, ARP and DHCP broadcast mechanics, switch flooding behavior, and router broadcast domain termination.",
            obj_1_15,
            15,
            diagrams["frame_flooding"],
            [{"command": "show interfaces Gi0/1 | include broadcasts", "output": "     Received 1420 broadcasts (0 IP multicasts)"}],
            """### Lesson Introduction
**Broadcast** is one-to-all communication within a single Layer 2 broadcast domain. While essential for fundamental bootstrap protocols like **ARP** and **DHCP**, uncontrolled broadcast traffic consumes CPU cycles on every host in the VLAN.

### Detailed Explanation
- **Layer 2 Broadcast Address:** **`FF:FF:FF:FF:FF:FF`** (all 48 bits set to `1`).
- **Switch Behavior:** Because `FF:FF:FF:FF:FF:FF` is never a source address, it is never learned in the CAM table. Whenever a switch receives a broadcast frame, it **unconditionally floods** the frame out every active port in that VLAN **except the ingress port**.
- **Host NIC Behavior:** Every NIC in the VLAN accepts `FF:FF:FF:FF:FF:FF` in hardware and passes the frame up to the OS network stack for Layer 3 inspection.
- **Router Behavior:** Routers **do not forward** Layer 2 broadcasts (`FF:FF:FF:FF:FF:FF`) or Layer 3 limited broadcasts (`255.255.255.255`) from one interface to another - each router interface terminates the broadcast domain.
- **Core Protocols Relying on Layer 2 Broadcasts:**
  - **ARP Request:** *"Who has 192.168.1.1? Tell 192.168.1.10."*
  - **DHCP Discover & DHCP Request:** Client locates a DHCP server before having an IP address.

### Real-World & Enterprise Examples
- **Real-World Example:** Connecting your laptop to a coffee-shop Wi-Fi/LAN sends a `DHCP Discover` encapsulated in an Ethernet frame with `DstMAC = FF:FF:FF:FF:FF:FF`.
- **Enterprise Example:** Enterprises segment large flat networks into smaller VLANs (typically 200-500 hosts per subnet) and apply `storm-control broadcast level` on access ports to prevent broadcast storms from saturating links.

### CCNA & Career Relevance
- **CCNA Blueprint (1.15 & 1.16):** Recognize `FF:FF:FF:FF:FF:FF`, identify ARP and DHCP as broadcast-dependent protocols, and verify that routers block Layer 2 broadcasts.
- **Career Relevance:** High CPU utilization across hundreds of workstations simultaneously is a classic symptom of a **broadcast storm** caused by a switching loop without Spanning Tree Protocol (STP).

### Common Misconceptions & Troubleshooting
- **Misconception:** *"A switch sends a broadcast frame back out the port it came in on."* **Correction:** Switches NEVER forward any frame (broadcast, multicast, or flooded unicast) back out its ingress port.
- **Troubleshooting Importance:** Capturing traffic with Wireshark (`eth.dst == ff:ff:ff:ff:ff:ff`) immediately reveals whether a noisy host or Layer 2 loop is flooding ARP/DHCP broadcasts.

### Summary Notes & Key Takeaways
- Layer 2 broadcast MAC = **`FF:FF:FF:FF:FF:FF`**.
- Switches flood broadcasts out **all same-VLAN ports except the receiving port**.
- **Routers stop broadcasts** by default, creating separate broadcast domains.""",
            [
                ("SINGLE_CHOICE", "What is the hexadecimal Layer 2 Ethernet broadcast address?", [{"key": "A", "text": "FF:FF:FF:FF:FF:FF"}, {"key": "B", "text": "00:00:00:00:00:00"}, {"key": "C", "text": "01:00:5E:FF:FF:FF"}, {"key": "D", "text": "255.255.255.255"}], ["A"], "All 48 bits set to 1 equals FF:FF:FF:FF:FF:FF in hexadecimal.", "FF:FF:FF:FF:FF:FF (or FFFF.FFFF.FFFF in Cisco notation) targets all interfaces on the local LAN.", {"A": "Correct.", "B": "All-zeros MAC is used as target placeholder inside ARP payload, not frame header.", "C": "IPv4 multicast MAC prefix.", "D": "255.255.255.255 is a Layer 3 IPv4 broadcast address."}, "Confusing Layer 3 255.255.255.255 with Layer 2 FF:FF:FF:FF:FF:FF.", ["show interfaces | include broadcasts"], "L2 Broadcast = FF:FF:FF:FF:FF:FF."),
                ("SINGLE_CHOICE", "A 24-port switch with 10 active hosts in VLAN 1 receives an ARP Request on port Fa0/1. Out how many ports does the switch transmit the frame?", [{"key": "A", "text": "9 ports (all other active ports in VLAN 1 except Fa0/1)"}, {"key": "B", "text": "10 ports (including Fa0/1)"}, {"key": "C", "text": "23 ports (including unconnected down ports)"}, {"key": "D", "text": "1 port (only the default gateway)"}], ["A"], "Switches flood broadcasts out all active ports in the same VLAN except the ingress port.", "10 active hosts minus 1 ingress port (Fa0/1) = 9 exit ports.", {"A": "Correct.", "B": "Never echoes back out ingress port Fa0/1.", "C": "Down/unconnected ports cannot transmit frames.", "D": "Broadcasts are not sent only to the router."}, "Forgetting to subtract the ingress port from active VLAN ports.", ["show vlan brief"], "Flood Count = Active VLAN Ports - 1."),
                ("SINGLE_CHOICE", "Which two core network protocols rely on Ethernet broadcast frames during initial host operation?", [{"key": "A", "text": "ARP and DHCP"}, {"key": "B", "text": "SSH and HTTPS"}, {"key": "C", "text": "TCP and DNS"}, {"key": "D", "text": "ICMP Echo Reply and FTP"}], ["A"], "ARP requests and DHCP discovery messages use Ethernet broadcast frames.", "Hosts use broadcasts to discover DHCP servers and resolve unknown local IPv4-to-MAC bindings.", {"A": "Correct.", "B": "Unicast TCP applications.", "C": "Unicast protocols.", "D": "Unicast traffic."}, "Thinking DNS uses Layer 2 broadcasts instead of unicast to a configured DNS server IP.", ["show ip dhcp binding"], "Broadcast Protocols = ARP & DHCP."),
                ("SCENARIO_BASED", "Router R1 connects SW1 (192.168.1.0/24) on G0/0 and SW2 (192.168.2.0/24) on G0/1. PC1 on SW1 sends a broadcast frame. Does PC2 on SW2 receive it?", [{"key": "A", "text": "No - R1 terminates the Layer 2 broadcast domain at interface G0/0"}, {"key": "B", "text": "Yes - R1 forwards all Layer 2 broadcasts between interfaces"}, {"key": "C", "text": "Yes - if R1 has a static route"}, {"key": "D", "text": "Only if PC2 runs Windows"}], ["A"], "Routers do not forward Layer 2 broadcasts between interfaces.", "G0/0 and G0/1 are separate broadcast domains; R1 processes the broadcast locally and never floods it to G0/1.", {"A": "Correct.", "B": "Switches flood broadcasts; routers block them.", "C": "Routing tables govern Layer 3 unicast packets, not Layer 2 broadcasts.", "D": "OS type does not bypass router broadcast boundaries."}, "Thinking routers forward broadcasts like switches.", ["show ip interface G0/0"], "Routers Break Broadcast Domains."),
                ("MULTI_SELECT", "Select TWO consequences of placing 2,000 endpoints inside a single flat Layer 2 broadcast domain without VLAN segmentation.", [{"key": "A", "text": "Every endpoint's NIC and CPU must interrupt and inspect every ARP/DHCP broadcast"}, {"key": "B", "text": "A single Layer 2 loop can trigger a catastrophic broadcast storm affecting all 2,000 devices"}, {"key": "C", "text": "Switches automatically convert broadcasts into encrypted unicasts"}, {"key": "D", "text": "IP addresses become unnecessary"}], ["A", "B"], "Oversized broadcast domains waste host CPU/bandwidth and expand failure blast radius.", "Large flat LANs suffer from broadcast overhead and network-wide outages during L2 loops.", {"A": "Correct.", "B": "Correct.", "C": "Switches never convert broadcasts to unicast.", "D": "IP addressing is still required."}, "Underestimating the impact of oversized Layer 2 broadcast domains.", ["show interfaces counters"], "Segment Large Broadcast Domains with VLANs."),
            ],
        ),
        (
            "d1-s4-l7-multicast-traffic",
            "Lesson 7: Multicast Traffic",
            "IPv4 (01:00:5E) and IPv6 (33:33) multicast MAC mapping, L2 control multicast addresses (STP/CDP), and IGMP snooping multicast pruning.",
            obj_1_15,
            15,
            diagrams["frame_flooding"],
            [{"command": "show ip igmp snooping", "output": "Global IGMP Snooping configuration:\n-------------------------------------------\nIGMP snooping                : Enabled"}],
            """### Lesson Introduction
**Multicast** is one-to-many communication delivered exclusively to an interested group of subscribers - such as live IPTV streams, video conferencing feeds, or OSPF routing updates - without interrupting non-subscribed hosts.

### Detailed Explanation
- **Multicast MAC Address Ranges:**
  - **IPv4 Multicast MAC Prefix:** **`01:00:5E:00:00:00` through `01:00:5E:7F:FF:FF`**. Notice byte 0 is `01` (LSB `I/G` bit = `1`). The lower 23 bits of the IPv4 multicast IP (`224.0.0.0/4`) map directly into the lower 23 bits of the `01:00:5E` MAC.
  - **IPv6 Multicast MAC Prefix:** **`33:33:xx:xx:xx:xx`** (byte 0 is `0x33`, LSB = `1`, followed by the lowest 32 bits of the IPv6 multicast address `FF00::/8`).
  - **Layer 2 Control Multicast:** Cisco CDP/VTP/DTP (`01:00:0C:CC:CC:CC`) and IEEE Spanning Tree Protocol BPDU (`01:80:C2:00:00:00`).
- **Switch Handling of Multicast Frames:**
  - **Default (No IGMP Snooping):** A basic Layer 2 switch treats multicast MACs like broadcasts and **floods them out all ports in the VLAN** except the ingress port.
  - **With IGMP Snooping Enabled (Enterprise Default):** The switch inspects **IGMP (Internet Group Management Protocol)** join/leave messages between hosts and routers, dynamically building a multicast forwarding table so multicast frames go **only to ports with active group listeners**.

### Real-World & Enterprise Examples
- **Real-World Example:** Streaming live sports via multicast IPTV across a campus network avoids sending 500 duplicate unicast streams over the core backbone.
- **Enterprise Example:** OSPF routers on a shared Ethernet segment exchange Hellos using IPv4 multicast `224.0.0.5`, which maps to Ethernet multicast MAC **`01:00:5E:00:00:05`**.

### CCNA & Career Relevance
- **CCNA Blueprint (1.15):** Instantly recognize **`01:00:5E`** as IPv4 multicast and **`33:33`** as IPv6 multicast, and understand how **IGMP snooping** prevents switches from flooding multicast traffic.
- **Career Relevance:** Enabling IGMP snooping on enterprise access switches is critical whenever deploying IP surveillance cameras, paging systems, or multicast imaging (PXE/WDS).

### Common Misconceptions & Troubleshooting
- **Misconception:** *"IPv4 multicast maps all 28 host bits of a Class D address into the MAC address."* **Correction:** Only the **low-order 23 bits** map into `01:00:5E`, meaning 32 different IPv4 multicast addresses share the same Layer 2 multicast MAC!
- **Troubleshooting Importance:** If multicast video floods every desk port and degrades VoIP call quality, verify `show ip igmp snooping` is enabled on the VLAN.

### Summary Notes & Key Takeaways
- IPv4 multicast MAC prefix = **`01:00:5E`**; IPv6 multicast MAC prefix = **`33:33`**.
- First byte LSB (`I/G` bit) = **`1`** (odd second hex digit).
- **IGMP Snooping** lets Layer 2 switches forward multicast selectively instead of flooding.""",
            [
                ("SINGLE_CHOICE", "Which MAC address prefix is reserved for IPv4 multicast traffic?", [{"key": "A", "text": "01:00:5E"}, {"key": "B", "text": "33:33:00"}, {"key": "C", "text": "FF:FF:FF"}, {"key": "D", "text": "00:1A:2B"}], ["A"], "IPv4 multicast addresses (224.0.0.0/4) map to 01:00:5E:00:00:00 - 01:00:5E:7F:FF:FF.", "01:00:5E carries the lower 23 bits of the IPv4 multicast destination address.", {"A": "Correct.", "B": "33:33 is the IPv6 multicast MAC prefix.", "C": "FF:FF:FF:FF:FF:FF is broadcast.", "D": "00:1A:2B has I/G bit = 0 (unicast)."}, "Confusing 01:00:5E (IPv4 multicast) with 33:33 (IPv6 multicast).", ["show ip igmp snooping groups"], "IPv4 Multicast = 01:00:5E | IPv6 Multicast = 33:33."),
                ("SINGLE_CHOICE", "How does a Layer 2 switch prevent multicast frames from flooding every port in a VLAN?", [{"key": "A", "text": "By enabling IGMP Snooping to track which ports have hosts subscribed to the multicast group"}, {"key": "B", "text": "By converting multicast frames into broadcast frames"}, {"key": "C", "text": "By disabling MAC learning on trunk ports"}, {"key": "D", "text": "By assigning a static IP to every switch port"}], ["A"], "IGMP snooping listens to Layer 3 IGMP Membership Reports to prune multicast flooding.", "With IGMP snooping active, the switch forwards multicast frames only to ports with registered listeners and multicast routers.", {"A": "Correct.", "B": "Without IGMP snooping, switches already flood multicast like broadcasts.", "C": "Disabling MAC learning increases flooding.", "D": "Access ports do not hold host IPs."}, "Thinking Layer 2 switches filter multicast natively without IGMP snooping.", ["show ip igmp snooping"], "IGMP Snooping Stops Multicast Flooding."),
                ("SINGLE_CHOICE", "How many low-order bits of an IPv4 multicast address are mapped into the 01:00:5E Ethernet multicast MAC address?", [{"key": "A", "text": "23 bits"}, {"key": "B", "text": "28 bits"}, {"key": "C", "text": "32 bits"}, {"key": "D", "text": "16 bits"}], ["A"], "Only the lower 23 bits of the 28-bit IPv4 multicast group ID map into the MAC address.", "Because 5 bits are dropped, 2^5 = 32 IPv4 multicast addresses share each 01:00:5E MAC.", {"A": "Correct.", "B": "28 bits is the total multicast group portion after 1110.", "C": "IPv6 maps 32 bits into 33:33.", "D": "Too few bits."}, "Confusing IPv4's 23-bit mapping with IPv6's 32-bit mapping.", ["show ip mroute"], "IPv4 Multicast = 23 bits (32-to-1 overlap)."),
                ("SCENARIO_BASED", "A network engineer captures a frame with Destination MAC `33:33:00:00:00:01`. What type of traffic is this?", [{"key": "A", "text": "IPv6 All-Nodes Multicast traffic"}, {"key": "B", "text": "IPv4 ARP Broadcast traffic"}, {"key": "C", "text": "Unicast frame to a Cisco router"}, {"key": "D", "text": "Spanning Tree BPDU"}], ["A"], "33:33:xx:xx:xx:xx is the IEEE IPv6 multicast MAC prefix; FF02::1 maps to 33:33:00:00:00:01.", "IPv6 replaces IPv4 broadcasts with targeted multicast groups such as All-Nodes (FF02::1).", {"A": "Correct.", "B": "IPv4 ARP uses FF:FF:FF:FF:FF:FF.", "C": "0x33 has LSB=1 (group/multicast).", "D": "STP BPDUs use 01:80:C2:00:00:00."}, "Thinking 33:33 is a vendor OUI for unicast devices.", ["show ipv6 interface"], "33:33 = IPv6 Multicast."),
                ("MULTI_SELECT", "Select TWO valid multicast MAC addresses.", [{"key": "A", "text": "01:00:5E:00:00:05"}, {"key": "B", "text": "01:80:C2:00:00:00"}, {"key": "C", "text": "00:50:56:C0:00:08"}, {"key": "D", "text": "FF:FF:FF:FF:FF:FF"}], ["A", "B"], "01:00:5E:00:00:05 (OSPF multicast) and 01:80:C2:00:00:00 (STP multicast) both have byte 0 LSB = 1.", "Both addresses target specific protocol listener groups rather than all hosts.", {"A": "Correct.", "B": "Correct.", "C": "0x00 has LSB=0 (VMware unicast).", "D": "FF:FF:FF:FF:FF:FF is broadcast, not multicast."}, "Treating FF:FF:FF:FF:FF:FF broadcast as a multicast address.", ["show mac address-table multicast"], "Multicast = Targeted Group (01:00:5E / 01:80:C2 / 33:33)."),
            ],
        ),
        (
            "d1-s4-l8-switch-operations",
            "Lesson 8: Switch Operations",
            "Hardware ASIC switching architecture, three core switch functions (Learning, Forwarding/Filtering, STP Loop Avoidance), and Store-and-Forward vs. Cut-Through switching.",
            obj_1_1,
            20,
            diagrams["enterprise_access_layer"],
            [{"command": "show processes cpu | include CPU utilization", "output": "CPU utilization for five seconds: 3%/0%; one minute: 3%; five minutes: 2%"}],
            """### Lesson Introduction
A **Layer 2 Ethernet switch** is a high-speed hardware bridge built around custom **ASICs (Application-Specific Integrated Circuits)** that forward frames at wire speed across isolated per-port collision domains.

### Detailed Explanation
- **Three Core Functions of a Layer 2 Switch:**
  1. **Address Learning:** Examines the **Source MAC** of every arriving frame and records `(VLAN, Source MAC, Ingress Port)` in the MAC address table.
  2. **Forward / Filter / Flood Decisions:** Examines the **Destination MAC** and either forwards out one port (known unicast), floods out all other ports in the VLAN (broadcast/unknown unicast), or filters/drops (same port or invalid FCS).
  3. **Loop Avoidance:** Runs **Spanning Tree Protocol (STP / RSTP)** to block redundant Layer 2 paths so broadcast storms cannot form.
- **Internal Frame Switching Methods:**
  - **Store-and-Forward (Cisco Default):** Buffers the entire frame, validates the **4-byte FCS (CRC-32)**, and drops corrupted frames before forwarding. Supports asymmetric speed bridging (e.g., 100 Mbps to 1 Gbps).
  - **Cut-Through:** Reads only the first 6 bytes (`Destination MAC`) and begins transmitting out the egress port immediately before the rest of the frame arrives. Ultra-low latency, **does NOT check FCS** (propagates corrupted frames).
  - **Fragment-Free:** Reads the first **64 bytes** (filtering out collision runts) before forwarding.

### Real-World & Enterprise Examples
- **Real-World Example:** An 8-port Gigabit desktop switch uses non-blocking ASIC switching fabric to move frames between your PC, NAS, and router simultaneously without collisions.
- **Enterprise Example:** Campus access switches (Cisco Catalyst 9200/9300) run **Store-and-Forward** to drop bad frames at the edge, while high-frequency trading data center switches (Nexus 3000/9000) use **Cut-Through** for sub-microsecond latency.

### CCNA & Career Relevance
- **CCNA Blueprint (1.1 & 1.13):** Distinguish Store-and-Forward (full FCS check, slightly higher latency) from Cut-Through (forwards after Destination MAC, passes bad frames).
- **Career Relevance:** Understanding ASIC hardware switching vs. CPU control-plane processing explains why data-plane traffic runs at line rate while excessive ARP/STP traffic can spike switch CPU.

### Common Misconceptions & Troubleshooting
- **Misconception:** *"Cut-through switching drops frames with bad FCS checksums."* **Correction:** Because FCS is the last 4 bytes of the frame, cut-through switching has already transmitted the header before the FCS arrives.
- **Troubleshooting Importance:** In `show interfaces`, high `runts`, `giants`, or `CRC` counters indicate physical layer issues that Store-and-Forward switching catches and drops at ingress.

### Summary Notes & Key Takeaways
- Switches perform **MAC Learning, Frame Forwarding/Filtering, and Loop Prevention (STP)**.
- **Store-and-Forward** validates the entire frame + FCS; **Cut-Through** forwards after reading the 6-byte Destination MAC.
- Every switch port is a dedicated **collision domain**.""",
            [
                ("SINGLE_CHOICE", "Which internal switching method buffers the entire Ethernet frame and verifies the Frame Check Sequence (FCS) before forwarding?", [{"key": "A", "text": "Store-and-Forward"}, {"key": "B", "text": "Cut-Through"}, {"key": "C", "text": "Fragment-Free"}, {"key": "D", "text": "Process Switching"}], ["A"], "Store-and-Forward receives the complete frame and validates the 32-bit CRC FCS prior to transmission.", "By checking FCS at ingress, Store-and-Forward prevents corrupted frames from consuming uplink bandwidth.", {"A": "Correct.", "B": "Cut-Through forwards after reading the 6-byte Destination MAC without checking FCS.", "C": "Fragment-Free checks only the first 64 bytes.", "D": "Process switching is Layer 3 CPU packet routing."}, "Confusing Fragment-Free (first 64 bytes) with full FCS verification.", ["show interfaces"], "Store-and-Forward = Full Frame + FCS Check."),
                ("SINGLE_CHOICE", "What is the primary trade-off of Cut-Through switching compared to Store-and-Forward switching?", [{"key": "A", "text": "Lower forwarding latency, but corrupted frames with bad FCS values are forwarded"}, {"key": "B", "text": "Higher latency, but zero frame errors"}, {"key": "C", "text": "Automatic IP routing between VLANs"}, {"key": "D", "text": "Ability to bridge 100 Mbps ports to 10 Gbps ports without buffering"}], ["A"], "Cut-Through minimizes latency by transmitting before the FCS trailer arrives, meaning bad frames are not dropped.", "Used in ultra-low-latency data center fabrics where upper-layer protocols handle error recovery.", {"A": "Correct.", "B": "Store-and-Forward has higher latency and drops bad frames.", "C": "Cut-Through is Layer 2 switching, not routing.", "D": "Speed mismatches require Store-and-Forward buffering."}, "Assuming Cut-Through still detects CRC errors.", ["show platform hardware"], "Cut-Through = Lowest Latency, No FCS Check."),
                ("SINGLE_CHOICE", "Which hardware component enables modern Layer 2 switches to forward frames at wire speed across dozens of ports simultaneously?", [{"key": "A", "text": "ASICs (Application-Specific Integrated Circuits)"}, {"key": "B", "text": "Hard disk drives"}, {"key": "C", "text": "Analog modems"}, {"key": "D", "text": "Software-only BIOS routines"}], ["A"], "Dedicated switching ASICs perform CAM table lookups and frame switching in hardware.", "Hardware ASICs process millions of frames per second without burdening the switch's management CPU.", {"A": "Correct.", "B": "Switches use flash/RAM, not HDDs for forwarding.", "C": "Modems are WAN devices.", "D": "Software switching is too slow for wire-rate Ethernet."}, "Thinking switches route every frame through the main CPU.", ["show processes cpu"], "Wire-Speed Switching = ASIC Hardware."),
                ("MULTI_SELECT", "Select the THREE primary functions of a Layer 2 Ethernet switch.", [{"key": "A", "text": "Address learning via Source MAC inspection"}, {"key": "B", "text": "Forwarding, flooding, and filtering decisions via Destination MAC lookup"}, {"key": "C", "text": "Layer 2 loop avoidance using Spanning Tree Protocol (STP)"}, {"key": "D", "text": "Translating private IPv4 addresses to public IPv4 addresses via NAT"}], ["A", "B", "C"], "Switches handle MAC learning, frame forwarding/filtering, and STP loop prevention.", "NAT (option D) is a Layer 3/4 router or firewall function.", {"A": "Correct.", "B": "Correct.", "C": "Correct.", "D": "NAT is performed by routers/firewalls."}, "Adding Layer 3 routing/NAT responsibilities to a pure Layer 2 switch.", ["show spanning-tree"], "3 Switch Functions: Learn, Forward/Filter, Prevent Loops."),
                ("SCENARIO_BASED", "A data center switch must connect a 1 Gbps legacy server port to a 10 Gbps core uplink. Why must the switch use Store-and-Forward buffering between these ports?", [{"key": "A", "text": "Because the ingress and egress interfaces operate at different transmission speeds"}, {"key": "B", "text": "Because 10 Gbps links do not use MAC addresses"}, {"key": "C", "text": "Because Cut-Through only works over wireless links"}, {"key": "D", "text": "Because Store-and-Forward disables ARP"}], ["A"], "Asymmetric port speeds require buffering the incoming frame before serializing it at a different clock rate.", "A 10 Gbps port cannot serialize bits faster than they arrive from a 1 Gbps port without buffering the whole frame first.", {"A": "Correct.", "B": "All Ethernet speeds use 48-bit MAC addresses.", "C": "Cut-Through is wired Ethernet switching.", "D": "ARP is unaffected."}, "Forgetting serialization rate mismatch between asymmetric link speeds.", ["show interfaces status"], "Asymmetric Speeds = Store-and-Forward Required."),
            ],
        ),
        (
            "d1-s4-l9-mac-address-tables",
            "Lesson 9: MAC Address Tables",
            "CAM memory architecture, VLAN-scoped MAC entries, DYNAMIC vs. STATIC types, 300-second aging timer, and many-to-one uplink port bindings.",
            obj_1_13,
            20,
            diagrams["mac_table_construction"],
            [{"command": "show mac address-table", "output": "          Mac Address Table\n-------------------------------------------\nVlan    Mac Address       Type        Ports\n----    -----------       --------    -----\n  10    001a.2b3c.4d01    DYNAMIC     Gi0/1\n  10    001a.2b3c.4d02    DYNAMIC     Gi0/24\n  20    0050.5688.99aa    STATIC      Gi0/5"}],
            """### Lesson Introduction
A switch's **MAC address table** - stored in high-speed **CAM (Content Addressable Memory)** - is the lookup database that maps every learned 48-bit MAC address and VLAN ID to a physical or logical switch port.

### Detailed Explanation
- **Anatomy of a Cisco IOS MAC Address Table (`show mac address-table`):**
  - `VLAN 10 | 001a.2b3c.4d01 | DYNAMIC | Gi0/1`
  - `VLAN 10 | 001a.2b3c.4d02 | DYNAMIC | Gi0/24`
  - `VLAN 20 | 0050.5688.99aa | STATIC  | Gi0/5`
- **Key Table Attributes:**
  - **VLAN:** Switches maintain **per-VLAN** MAC entries (VLAN 10 MACs are isolated from VLAN 20 MACs).
  - **Type (`DYNAMIC` vs. `STATIC`):**
    - **DYNAMIC:** Learned automatically from ingress Source MACs; removed if idle for the **aging timer** (**300 seconds / 5 minutes** by default on Cisco IOS).
    - **STATIC:** Manually configured (`mac address-table static ...`) or learned via sticky port-security; never ages out automatically.
  - **Ports (One-to-Many Relationship):**
    - One **MAC address** can map to **only ONE port** per VLAN.
    - One **switch port** (such as an uplink to another switch) can have **many MAC addresses** mapped to it.

### Real-World & Enterprise Examples
- **Real-World Example:** When you unplug your laptop from desk port `Gi0/4` and move to conference room port `Gi0/18`, your first transmitted frame immediately updates the CAM table binding from `Gi0/4` to `Gi0/18`.
- **Enterprise Example:** Security teams inspect `show mac address-table interface Gi0/12` to verify whether an unauthorized mini-switch was plugged into a wall jack (indicated by multiple MACs on an access port).

### CCNA & Career Relevance
- **CCNA Blueprint (1.13):** Read `show mac address-table` outputs, know the default **300-second aging timer**, and understand why multiple MACs appear on trunk/uplink ports.
- **Career Relevance:** `show mac address-table address <mac>` is the #1 command used by network engineers to physically locate any workstation, printer, or rogue device on a campus network.

### Common Misconceptions & Troubleshooting
- **Misconception:** *"A switch port can only store one MAC address in the CAM table."* **Correction:** Any port connected to a downstream switch, hub, or hypervisor host stores dozens or hundreds of MAC addresses.
- **Troubleshooting Importance:** If `clear mac address-table dynamic` temporarily fixes a connectivity outage, look for stale asymmetric paths or duplicate MAC conflicts.

### Summary Notes & Key Takeaways
- Stored in hardware **CAM memory** for single-cycle lookups.
- Default Cisco dynamic MAC aging timer = **300 seconds (5 minutes)**, reset on every frame from that Source MAC.
- **1 MAC = 1 port per VLAN**, while **1 port can map to many MACs**.""",
            [
                ("SINGLE_CHOICE", "What is the default MAC address aging timer on a Cisco IOS Catalyst switch?", [{"key": "A", "text": "300 seconds (5 minutes)"}, {"key": "B", "text": "60 seconds (1 minute)"}, {"key": "C", "text": "14,400 seconds (4 hours)"}, {"key": "D", "text": "30 seconds"}], ["A"], "Cisco Catalyst switches age out inactive dynamic CAM entries after 300 seconds (5 minutes).", "Each incoming frame from that Source MAC resets the countdown back to 300 seconds.", {"A": "Correct.", "B": "Too short.", "C": "4 hours (14,400s) is the default Cisco IOS ARP cache timeout.", "D": "30s is STP forward-delay/hello scale, not CAM aging."}, "Confusing the 300s MAC aging timer with the 4-hour ARP timeout.", ["show mac address-table aging-time"], "Default MAC Aging = 300s (5 min)."),
                ("SINGLE_CHOICE", "Which statement accurately describes the relationship between MAC addresses and switch ports within a single VLAN?", [{"key": "A", "text": "A single switch port can map to multiple MAC addresses, but a single MAC address maps to only one port"}, {"key": "B", "text": "A single switch port can only ever hold one MAC address"}, {"key": "C", "text": "One MAC address can be simultaneously bound to five access ports"}, {"key": "D", "text": "Switch ports store IP addresses instead of MAC addresses"}], ["A"], "Uplink ports learn all downstream MACs (many-to-one), whereas each MAC resolves to a single exit port.", "If the same MAC appears on a second port, the switch overwrites the old port entry.", {"A": "Correct.", "B": "Uplink/trunk ports routinely store hundreds of MACs.", "C": "A unicast MAC binds to exactly one port per VLAN.", "D": "Layer 2 CAM tables index MAC addresses, not IPs."}, "Thinking a switch port is restricted to one MAC address.", ["show mac address-table"], "Many MACs -> 1 Port; 1 MAC -> 1 Port."),
                ("SINGLE_CHOICE", "Why is a switch's MAC address table stored in CAM (Content Addressable Memory) rather than standard RAM?", [{"key": "A", "text": "CAM performs parallel hardware lookups in a single clock cycle rather than sequential software searches"}, {"key": "B", "text": "CAM preserves dynamic MAC entries across power outages"}, {"key": "C", "text": "CAM automatically encrypts Ethernet payloads"}, {"key": "D", "text": "Standard RAM cannot store hexadecimal characters"}], ["A"], "CAM hardware compares the target MAC against every table entry simultaneously in one clock cycle.", "Deterministic single-cycle lookup prevents latency degradation as the MAC table grows to thousands of entries.", {"A": "Correct.", "B": "CAM is volatile memory; dynamic entries clear on reload.", "C": "CAM is lookup memory, not an encryption engine.", "D": "RAM stores binary data fine, but sequential search is too slow."}, "Thinking CAM is non-volatile storage.", ["show mac address-table count"], "CAM = Single-Cycle Parallel Lookup."),
                ("SCENARIO_BASED", "A user disconnects their PC from switch port Gi0/5 and plugs it into Gi0/12. How soon does the switch update its MAC address table?", [{"key": "A", "text": "Immediately upon receiving the first Ethernet frame transmitted by the PC on Gi0/12"}, {"key": "B", "text": "Only after the full 300-second aging timer on Gi0/5 expires"}, {"key": "C", "text": "Only after the switch is rebooted"}, {"key": "D", "text": "Never, unless manually cleared"}], ["A"], "Receiving a frame on a new port immediately updates the CAM table port binding.", "The switch does not wait 300 seconds when it actively sees the Source MAC arrive on Gi0/12.", {"A": "Correct.", "B": "Aging applies only when the host goes silent.", "C": "Reboots are unnecessary for host moves.", "D": "Dynamic MAC entries self-update on ingress."}, "Thinking a moved host is blackholed for 5 minutes until the old CAM entry ages out.", ["show mac address-table interface Gi0/12"], "New Ingress Frame = Immediate CAM Update."),
                ("MULTI_SELECT", "Select TWO pieces of information stored in every dynamic entry of a Cisco switch MAC address table.", [{"key": "A", "text": "VLAN ID"}, {"key": "B", "text": "Ingress Physical or Logical Port"}, {"key": "C", "text": "Destination IPv4 Address"}, {"key": "D", "text": "TCP Sequence Number"}], ["A", "B"], "Each CAM entry records VLAN, MAC address, entry type (DYNAMIC), and associated port.", "Layer 2 switches track VLAN + MAC + Port without inspecting Layer 3 IPs or Layer 4 TCP headers.", {"A": "Correct.", "B": "Correct.", "C": "IPs are stored in ARP/routing tables.", "D": "TCP headers are Layer 4."}, "Including Layer 3/4 fields in a Layer 2 MAC table.", ["show mac address-table dynamic"], "CAM Entry = VLAN + MAC + Type + Port."),
            ],
        ),
        (
            "d1-s4-l10-frame-learning-process",
            "Lesson 10: Frame Learning Process",
            "Ingress Source MAC learning algorithm, aging timer refresh vs. port-move overwrites, and silent-host flooding behavior.",
            obj_1_13,
            20,
            diagrams["switch_learning_process"],
            [{"command": "show mac address-table aging-time", "output": "Global Aging Time:  300"}],
            """### Lesson Introduction
The **Frame Learning Process** is how a Layer 2 switch discovers the topology around it automatically - with zero manual IP or MAC configuration - simply by observing incoming traffic.

### Detailed Explanation
- **The Golden Rule of Switch Learning:**
  > **A switch ALWAYS learns from the SOURCE MAC address of an incoming frame, and NEVER from the Destination MAC address.**
- **Step-by-Step Learning Algorithm on Ingress:**
  1. Frame arrives on switch interface `Port X` in `VLAN Y` with `Source MAC = S`.
  2. Switch checks its CAM table for `(VLAN Y, MAC S)`:
     - **Case 1 (Not Found):** Switch adds a new entry: `VLAN Y | MAC S | DYNAMIC | Port X` and sets the aging timer to `300s`.
     - **Case 2 (Found on Same Port X):** Switch leaves the binding intact and **resets the aging timer back to `300s`**.
     - **Case 3 (Found on Different Port Z):** Switch updates the entry to `Port X` (host moved) and resets the timer to `300s`.
  3. Only *after* processing the Source MAC does the switch inspect the **Destination MAC** to decide forwarding vs. flooding.
- **Silent Hosts:** A device that never transmits a frame (e.g., a passive monitoring sensor) is **never learned** in the MAC address table; traffic destined for it will always be flooded.

### Real-World & Enterprise Examples
- **Real-World Example:** Powering on a network printer triggers a Gratuitous ARP announcement, causing the access switch to learn the printer's MAC address before anyone prints a document.
- **Enterprise Example:** Network administrators ping a server from the gateway router (`ping 10.10.20.50`) specifically to force the server to reply and populate its MAC across all intermediate access switches.

### CCNA & Career Relevance
- **CCNA Blueprint (1.13):** Trace empty CAM tables step-by-step across 2-3 switches as frames travel from Host A to Host B and back.
- **Career Relevance:** Understanding that learning happens strictly on **ingress Source MAC** lets you predict exact CAM table states during troubleshooting without guessing.

### Common Misconceptions & Troubleshooting
- **Misconception:** *"When Host A sends a frame to Host B, the switch learns both Host A's MAC and Host B's MAC."* **Correction:** On Frame 1 (`A -> B`), the switch learns **only Host A's MAC**. It learns Host B's MAC only when Host B transmits a reply (`B -> A`).
- **Troubleshooting Importance:** If a silent unidirectional device causes continuous unknown unicast flooding, configure a **static MAC entry** (`mac address-table static <mac> vlan <id> interface <port>`) or generate periodic keepalives.

### Summary Notes & Key Takeaways
- **Learn on Source MAC (Ingress); Forward on Destination MAC (Egress).**
- Every frame from an already-learned Source MAC **resets its 300-second aging timer**.
- Silent hosts that never transmit are never learned dynamically.""",
            [
                ("SINGLE_CHOICE", "Which address field inside an incoming Ethernet frame does a switch inspect to populate its MAC address table?", [{"key": "A", "text": "Source MAC address"}, {"key": "B", "text": "Destination MAC address"}, {"key": "C", "text": "Source IPv4 address"}, {"key": "D", "text": "Destination IPv4 address"}], ["A"], "Switches always learn from the incoming frame's Source MAC address.", "Because the frame physically arrived on a known ingress port, its Source MAC proves where that sender lives.", {"A": "Correct.", "B": "Destination MAC determines egress forwarding, not learning.", "C": "Switches do not inspect Layer 3 IP headers for CAM learning.", "D": "Layer 3 destination IPs are irrelevant to L2 MAC learning."}, "Thinking a switch learns the Destination MAC when flooding a frame.", ["show mac address-table"], "Learn = Source MAC | Forward = Destination MAC."),
                ("SCENARIO_BASED", "SW1 boots with an empty MAC address table. PC1 (MAC AAAA.0001) on Fa0/1 sends an ARP Request to PC2 (MAC AAAA.0002) on Fa0/2. Immediately after this single frame is flooded, which entries exist in SW1's MAC table?", [{"key": "A", "text": "Only AAAA.0001 mapped to Fa0/1"}, {"key": "B", "text": "Both AAAA.0001 on Fa0/1 and AAAA.0002 on Fa0/2"}, {"key": "C", "text": "AAAA.0001 on Fa0/1 and FFFF.FFFF.FFFF on Fa0/2"}, {"key": "D", "text": "The table remains completely empty until PC2 replies"}], ["A"], "After the first frame from PC1, SW1 has only seen Source MAC AAAA.0001 on Fa0/1.", "PC2's MAC is not learned until PC2 transmits its ARP Reply back through Fa0/2.", {"A": "Correct.", "B": "PC2 has not transmitted yet.", "C": "Broadcast FFFF.FFFF.FFFF is never stored as a dynamic CAM entry.", "D": "Learning occurs immediately on PC1's frame."}, "Assuming SW1 learns PC2's MAC before PC2 sends a frame.", ["show mac address-table"], "1 Frame Sent = 1 Source MAC Learned."),
                ("SINGLE_CHOICE", "What happens to an existing dynamic MAC table entry when the switch receives another frame from that same Source MAC on the same port 120 seconds later?", [{"key": "A", "text": "The port mapping stays unchanged and the aging timer resets to 300 seconds"}, {"key": "B", "text": "A duplicate row is added to the MAC table"}, {"key": "C", "text": "The entry is immediately deleted"}, {"key": "D", "text": "The entry converts from DYNAMIC to STATIC"}], ["A"], "Subsequent frames from a known Source MAC refresh the 300-second aging countdown.", "Active hosts stay in the CAM table indefinitely because every transmitted frame resets the timer.", {"A": "Correct.", "B": "CAM keys are unique per VLAN + MAC.", "C": "Traffic keeps the entry alive.", "D": "Only manual config or sticky port-security creates STATIC entries."}, "Thinking dynamic entries expire 300 seconds after initial creation regardless of ongoing traffic.", ["show mac address-table aging-time"], "Traffic Resets Aging Timer to 300s."),
                ("SCENARIO_BASED", "A read-only network tap appliance on switch port Gi0/8 receives mirrored traffic but never transmits any frames. How will switches handle unicast frames addressed to that tap's MAC?", [{"key": "A", "text": "They will continuously flood frames destined for that MAC because it is never learned on ingress"}, {"key": "B", "text": "They will learn its MAC from the Destination MAC field"}, {"key": "C", "text": "They will drop all frames addressed to it"}, {"key": "D", "text": "They will query DNS for its switch port"}], ["A"], "A silent host never sends a Source MAC, so its MAC never enters the dynamic CAM table.", "Without a CAM entry, every unicast frame to that MAC triggers unknown unicast flooding unless a static MAC is configured.", {"A": "Correct.", "B": "Switches never learn from Destination MACs.", "C": "Unknown unicast frames are flooded, not dropped.", "D": "DNS does not track switch ports."}, "Overlooking silent-host flooding behavior.", ["show mac address-table static"], "Silent Host = Never Learned -> Flooded."),
                ("MULTI_SELECT", "Select TWO events that trigger a Layer 2 switch to add or update a dynamic MAC address table entry.", [{"key": "A", "text": "Receiving a unicast frame from a newly powered-on workstation"}, {"key": "B", "text": "Receiving an ARP broadcast request from a host whose MAC is not yet in the table"}, {"key": "C", "text": "Transmitting a flooded frame out an egress switchport"}, {"key": "D", "text": "Administratively shutting down an unused switchport"}], ["A", "B"], "Any valid ingress frame - whether unicast, broadcast, or multicast - triggers Source MAC learning.", "Learning depends solely on the ingress frame's Source MAC, regardless of whether the Destination MAC is unicast or broadcast.", {"A": "Correct.", "B": "Correct.", "C": "Egress transmission does not trigger learning.", "D": "Shutting down a port clears entries rather than adding them."}, "Thinking broadcast frames do not trigger Source MAC learning.", ["show mac address-table"], "Any Valid Ingress Frame -> Learn Source MAC."),
            ],
        ),
        (
            "d1-s4-l11-frame-forwarding-process",
            "Lesson 11: Frame Forwarding Process",
            "Deterministic switch egress logic: Forward (single port), Flood (all other VLAN ports), and Filter (drop bad FCS or same-port hub traffic).",
            obj_1_16,
            20,
            diagrams["frame_forwarding"],
            [{"command": "show mac address-table vlan 10", "output": "  10    0011.1111.1111    DYNAMIC     Gi0/1\n  10    0022.2222.2222    DYNAMIC     Gi0/4"}],
            """### Lesson Introduction
Once a switch records the incoming frame's Source MAC, it enters the **Frame Forwarding Decision** phase - using the **Destination MAC** and **VLAN ID** to make a deterministic microsecond hardware decision: **Forward**, **Flood**, or **Filter**.

### Detailed Explanation
- **The Switch Egress Decision Tree:**
  1. **Validate Frame Integrity:** If frame `< 64 bytes` (runt), `> MTU` (giant), or fails CRC-32 FCS -> **Drop/Filter**.
  2. **Check Destination MAC Type:**
     - **Broadcast (`FF:FF:FF:FF:FF:FF`):** **Flood** out all active ports in the ingress VLAN except the ingress port.
     - **Multicast (`01:00:5E:...` / `33:33:...`):** Forward only to IGMP-snooped listener ports (or **Flood** all same-VLAN ports except ingress if IGMP snooping is disabled).
     - **Unicast (`I/G bit = 0`):** Look up `(Ingress VLAN, Destination MAC)` in the CAM table:
       - **CAM Hit on Different Port:** **Forward** exclusively out that single exit port.
       - **CAM Hit on Same Ingress Port:** **Filter (Drop)** - the sender and receiver share the same downstream segment (e.g., an old hub), so the frame already reached the destination directly.
       - **CAM Miss (Unknown Unicast):** **Flood** out all active ports in the ingress VLAN except the ingress port.

### Real-World & Enterprise Examples
- **Real-World Example:** When PC1 (`Gi0/1`) sends TCP packets to NAS1 (`Gi0/5`) after ARP completes, SW1 performs a CAM hit on `Gi0/5` and forwards frames point-to-point without disturbing PC2 (`Gi0/2`) or PC3 (`Gi0/3`).
- **Enterprise Example:** On multi-switch campus topologies, SW1 forwards a frame toward SW2 over trunk `Gi0/24` (where SW2's downstream MAC was learned), and SW2 performs its own independent CAM lookup to deliver the frame to the exact access port.

### CCNA & Career Relevance
- **CCNA Blueprint (1.16):** Master the exact three outcomes (**Forward**, **Flood**, **Filter**), including the classic CCNA exam scenario where two hosts share a hub plugged into a single switch port (resulting in **same-port filtering**).
- **Career Relevance:** Tracing frame forwarding across switch uplinks pinpoints whether packet loss occurs on access ingress, inter-switch trunking, or egress delivery.

### Common Misconceptions & Troubleshooting
- **Misconception:** *"When a switch forwards a frame to another switch, it rewrites the Source MAC to its own switch MAC."* **Correction:** Transparent Layer 2 switches **never modify** Source or Destination MAC addresses.
- **Troubleshooting Importance:** If a switch drops frames despite a valid CAM entry, verify whether **port-security**, **VLAN mismatch**, or **STP blocking state** is preventing egress forwarding.

### Summary Notes & Key Takeaways
- Three switch forwarding outcomes: **Forward** (1 port), **Flood** (all other VLAN ports), **Filter** (drop bad FCS or same-port traffic).
- Transparent switches preserve original **Source and Destination MACs** unchanged.
- Same-port CAM hits are **filtered/dropped** to prevent duplicate frames on shared segments.""",
            [
                ("SINGLE_CHOICE", "PC1 and PC2 are connected to a legacy Ethernet hub, which is plugged into switch port Fa0/1 on SW1. PC1 sends a unicast frame to PC2. Both MACs are in SW1's CAM table on Fa0/1. What does SW1 do with the frame?", [{"key": "A", "text": "Filters (drops) the frame because the Destination MAC is mapped to the exact same ingress port Fa0/1"}, {"key": "B", "text": "Floods the frame out all other switch ports"}, {"key": "C", "text": "Sends the frame back out Fa0/1"}, {"key": "D", "text": "Forwards the frame to the default gateway"}], ["A"], "When the Destination MAC resolves to the same port on which the frame arrived, the switch filters (drops) it.", "Because PC1 and PC2 share the hub on Fa0/1, PC2 already received the frame directly on the hub.", {"A": "Correct.", "B": "Known unicasts are never flooded.", "C": "Switches never transmit a frame back out its ingress port.", "D": "Intra-VLAN local frames are not sent to the router."}, "Forgetting the same-port filtering rule in hub-to-switch topologies.", ["show mac address-table interface Fa0/1"], "Dst Port == Ingress Port -> Filter (Drop)."),
                ("SINGLE_CHOICE", "When SW1 forwards a known unicast frame from PC1 (Gi0/1) to SW2 across trunk port Gi0/24, what changes inside the Ethernet II header?", [{"key": "A", "text": "Neither Source MAC nor Destination MAC changes (only an 802.1Q tag may be added on trunks)"}, {"key": "B", "text": "Source MAC changes to SW1's MAC address"}, {"key": "C", "text": "Destination MAC changes to SW2's MAC address"}, {"key": "D", "text": "Both MACs are replaced with IP addresses"}], ["A"], "Layer 2 switches forward frames transparently without altering Source or Destination MAC addresses.", "PC1's MAC remains Source MAC and the target endpoint's MAC remains Destination MAC end-to-end across all switches.", {"A": "Correct.", "B": "Routers rewrite Source MAC at L3 boundaries; switches do not.", "C": "Switches forward toward the endpoint's MAC.", "D": "Ethernet frames always use MAC addresses."}, "Confusing Layer 2 switch forwarding with Layer 3 router MAC rewriting.", ["show interfaces trunk"], "Switches Preserve Src & Dst MACs."),
                ("SINGLE_CHOICE", "Under which THREE conditions will a Layer 2 switch flood an incoming frame out all other active ports in the same VLAN?", [{"key": "A", "text": "Broadcast frame, unknown unicast frame, or multicast frame (without IGMP snooping)"}, {"key": "B", "text": "Known unicast frame, bad FCS frame, or runt frame"}, {"key": "C", "text": "Same-port unicast frame, ARP reply, or SSH packet"}, {"key": "D", "text": "Only when the default gateway is offline"}], ["A"], "Broadcasts, unknown unicasts, and un-snooped multicasts all trigger VLAN-wide flooding.", "All three lack a single known unicast egress port in the CAM table.", {"A": "Correct.", "B": "Known unicast goes to 1 port; bad FCS and runts are dropped.", "C": "Same-port frames are filtered; ARP replies are known unicast.", "D": "Switch forwarding does not depend on gateway status."}, "Thinking ARP replies are flooded like ARP requests.", ["show mac address-table"], "Flood = Broadcast + Unknown Unicast + Un-snooped Multicast."),
                ("SCENARIO_BASED", "SW1 has `0011.1111.1111` on Gi0/1 and `0022.2222.2222` on Gi0/4, both in VLAN 10. A frame arrives on Gi0/1 with `SrcMAC=0011.1111.1111` and `DstMAC=0022.2222.2222`. What action does SW1 take?", [{"key": "A", "text": "Resets the aging timer for 0011.1111.1111 on Gi0/1 and forwards the frame exclusively out Gi0/4"}, {"key": "B", "text": "Floods the frame out all VLAN 10 ports"}, {"key": "C", "text": "Drops the frame because both hosts are in the same VLAN"}, {"key": "D", "text": "Sends the frame to the router for inter-VLAN routing"}], ["A"], "Known unicast traffic within the same VLAN is switched directly from ingress Gi0/1 to egress Gi0/4.", "SW1 refreshes the source MAC timer and performs a single-port CAM hit on Gi0/4.", {"A": "Correct.", "B": "Known unicasts are not flooded.", "C": "Same-VLAN communication is the primary purpose of a switch.", "D": "Routers are only needed between different VLANs/subnets."}, "Overcomplicating standard known-unicast forwarding.", ["show mac address-table vlan 10"], "CAM Hit -> Single Egress Port."),
                ("MULTI_SELECT", "Select TWO reasons a switch will drop (filter) an incoming Ethernet frame instead of forwarding or flooding it.", [{"key": "A", "text": "The frame fails the 32-bit CRC Frame Check Sequence (FCS) validation"}, {"key": "B", "text": "The Destination MAC is learned on the exact same port on which the frame arrived"}, {"key": "C", "text": "The Destination MAC is not yet in the MAC address table"}, {"key": "D", "text": "The frame carries a DHCP Discover broadcast"}], ["A", "B"], "Corrupted FCS frames and same-port unicast frames are filtered/dropped by the switch.", "Unknown unicasts (C) and broadcasts (D) are flooded, never dropped by normal forwarding logic.", {"A": "Correct.", "B": "Correct.", "C": "Unknown unicasts are flooded.", "D": "DHCP Discover broadcasts are flooded."}, "Thinking unknown unicasts are dropped.", ["show interfaces counters errors"], "Filter = Bad FCS or Same-Port Match."),
            ],
        ),
        (
            "d1-s4-l12-frame-flooding-process",
            "Lesson 12: Frame Flooding Process",
            "VLAN-scoped frame flooding mechanics, split-horizon ingress port exclusion, and why STP + storm-control are mandatory to prevent broadcast storms.",
            obj_1_13,
            15,
            diagrams["frame_flooding"],
            [{"command": "show storm-control", "output": "Interface  Filter State   Upper    Lower    Current\n---------  -------------  -------  -------  -------\nGi0/1      Forwarding      5.00%    5.00%    0.02%"}],
            """### Lesson Introduction
**Frame flooding** is the switch's fallback delivery mechanism whenever a frame cannot be mapped to a single exit port - ensuring connectivity works out-of-the-box without static MAC configuration, while strictly obeying **VLAN boundaries** and **ingress port exclusion**.

### Detailed Explanation
- **Exact Mechanics of Flooding:**
  1. Switch checks the ingress port's assigned **VLAN ID** (e.g., `VLAN 10`).
  2. Switch identifies all **active (`up/up`) access ports in VLAN 10** plus all **active trunk ports carrying VLAN 10**.
  3. Switch **excludes the ingress port** where the frame arrived.
  4. Switch replicates and transmits the frame out every remaining port in that set.
- **Why Flooding Never Crosses VLANs:**
  - VLAN 10 and VLAN 20 are separate Layer 2 broadcast domains. A broadcast or unknown unicast arriving on a VLAN 10 port is **never flooded** onto VLAN 20 access ports.
- **The Danger of Uncontrolled Loops:**
  - If two switches are connected by two active links without **Spanning Tree Protocol (STP)**, a single flooded frame circulates endlessly between the switches, multiplying exponentially into a **broadcast storm** that crashes switch CPUs and saturates every link within milliseconds.

### Real-World & Enterprise Examples
- **Real-World Example:** When a new employee plugs a laptop into an access port, the initial ARP Request floods across all ports in that department's VLAN so the default gateway router receives it immediately.
- **Enterprise Example:** Enterprise switches enforce `spanning-tree portfast` + `bpduguard` on edge ports and `storm-control broadcast level 5.00` so an accidental patch-cord loop cannot take down an entire building's LAN.

### CCNA & Career Relevance
- **CCNA Blueprint (1.13 & 1.16):** Count exact flooded ports given active/inactive ports, multi-VLAN assignments, and trunk links; explain why STP is mandatory whenever redundant Layer 2 links exist.
- **Career Relevance:** Sudden 100% link utilization and unresponsive switch SSH sessions are the hallmark signatures of an unblocked Layer 2 flooding loop.

### Common Misconceptions & Troubleshooting
- **Misconception:** *"Flooding sends a frame out every physical port on the switch."* **Correction:** Flooding only exits **active (`up/up`) ports belonging to the same VLAN**, excluding the ingress port.
- **Troubleshooting Importance:** Check `show interfaces | include broadcasts` and `show spanning-tree` whenever users report sudden network-wide slowness.

### Summary Notes & Key Takeaways
- Flooding transmits out **all active same-VLAN ports except the ingress port**.
- **VLANs isolate flooding** - frames never flood into another VLAN at Layer 2.
- Redundant switch links require **STP** to prevent infinite flooding loops.""",
            [
                ("SINGLE_CHOICE", "A 24-port switch has 6 active ports in VLAN 10, 6 active ports in VLAN 20, and 12 down/unused ports. A frame with Destination MAC `FF:FF:FF:FF:FF:FF` arrives on an active VLAN 10 port. Out how many ports is the frame flooded?", [{"key": "A", "text": "5 ports"}, {"key": "B", "text": "11 ports"}, {"key": "C", "text": "23 ports"}, {"key": "D", "text": "6 ports"}], ["A"], "Flooding stays strictly within active ports of the ingress VLAN, excluding the receiving port.", "6 active VLAN 10 ports minus 1 ingress port = 5 exit ports (VLAN 20 and down ports receive nothing).", {"A": "Correct.", "B": "Includes VLAN 20 ports incorrectly.", "C": "Includes down ports and VLAN 20 ports.", "D": "Forgot to exclude the ingress port."}, "Including ports in other VLANs or administratively down ports.", ["show vlan brief"], "Flood = Active Same-VLAN Ports - 1."),
                ("SINGLE_CHOICE", "What happens within milliseconds if two switches are connected via two parallel active Ethernet cables with Spanning Tree Protocol (STP) disabled?", [{"key": "A", "text": "A broadcast storm forms as flooded frames loop endlessly and multiply across both links"}, {"key": "B", "text": "The switches automatically load-balance traffic at double speed"}, {"key": "C", "text": "One switch automatically disables its power supply"}, {"key": "D", "text": "IPv4 TTL drops the Ethernet frames after 64 loops"}], ["A"], "Ethernet headers have no TTL field, so looped broadcast/unknown-unicast frames circulate forever until links saturate.", "Each switch floods the looping frame back across the second link repeatedly, creating an exponential broadcast storm.", {"A": "Correct.", "B": "Parallel links require EtherChannel + STP to avoid loops.", "C": "Switches do not power off during loops.", "D": "Ethernet Layer 2 frames have no TTL field."}, "Thinking Ethernet frames expire via TTL like IPv4 packets.", ["show spanning-tree summary"], "No Ethernet TTL -> STP Prevents Broadcast Storms."),
                ("SCENARIO_BASED", "SW1 and SW2 are connected via trunk port Gi0/24 carrying VLANs 10 and 20. Host A (VLAN 10) on SW1 sends an unknown unicast frame. Which ports on SW2 transmit the flooded frame?", [{"key": "A", "text": "Only active VLAN 10 access ports (and any other VLAN 10 trunks) on SW2, excluding Gi0/24"}, {"key": "B", "text": "All VLAN 10 and VLAN 20 ports on SW2"}, {"key": "C", "text": "SW2 echoes the frame back to SW1 over Gi0/24"}, {"key": "D", "text": "None - trunks block unknown unicast flooding"}], ["A"], "Trunks preserve the VLAN tag (VLAN 10), so SW2 floods only within VLAN 10 and excludes its ingress trunk Gi0/24.", "VLAN isolation is preserved end-to-end across trunk links.", {"A": "Correct.", "B": "VLAN 20 ports never receive VLAN 10 flooded frames.", "C": "SW2 excludes ingress port Gi0/24.", "D": "Trunks carry broadcast and unknown unicast frames for allowed VLANs."}, "Thinking trunks strip VLAN isolation during flooding.", ["show interfaces trunk"], "Trunks Preserve Per-VLAN Flooding Scope."),
                ("MULTI_SELECT", "Select TWO mechanisms used in enterprise networks to prevent or contain frame flooding storms.", [{"key": "A", "text": "Spanning Tree Protocol (STP / RSTP) to block redundant Layer 2 loops"}, {"key": "B", "text": "Storm control thresholds on switch interfaces to rate-limit excessive broadcasts"}, {"key": "C", "text": "Disabling MAC address learning on all access ports"}, {"key": "D", "text": "Setting all switch ports to half-duplex"}], ["A", "B"], "STP eliminates Layer 2 loops and storm-control caps broadcast/multicast flood rates.", "Disabling MAC learning (C) actually forces continuous unknown unicast flooding.", {"A": "Correct.", "B": "Correct.", "C": "Disabling MAC learning increases flooding.", "D": "Half-duplex causes collisions, not storm protection."}, "Confusing storm-control with disabling MAC learning.", ["show storm-control"], "STP + Storm-Control = Loop & Flood Protection."),
                ("SINGLE_CHOICE", "Why does a switch NEVER transmit a flooded frame back out the exact interface on which it arrived?", [{"key": "A", "text": "To prevent immediate frame reflection/looping back onto the originating segment"}, {"key": "B", "text": "Because switch ports are unidirectional receive-only interfaces"}, {"key": "C", "text": "Because the Source MAC equals FF:FF:FF:FF:FF:FF"}, {"key": "D", "text": "Because Ethernet cables cannot carry two frames per second"}], ["A"], "Split-horizon ingress exclusion prevents sending duplicate frames back to the sender's segment.", "All hosts on the ingress segment already saw the frame when it was transmitted.", {"A": "Correct.", "B": "Switch ports are bi-directional full-duplex.", "C": "FF:FF:FF:FF:FF:FF is the Destination MAC.", "D": "Gigabit Ethernet carries over a million frames per second."}, "Overlooking the ingress-port exclusion rule.", ["show interfaces"], "Never Flood Out Ingress Port."),
            ],
        ),
        (
            "d1-s4-l13-collision-domains",
            "Lesson 13: Collision Domains",
            "Collision domain segmentation across repeaters/hubs vs. switches and routers, mixed hub-switch counting formulas, and collision counter diagnostics.",
            obj_1_16,
            15,
            diagrams["collision_domains"],
            [{"command": "show interfaces Gi0/15 | include duplex|collisions", "output": "  Full-duplex, 1000Mb/s, media type is 10/100/1000BaseTX\n     0 packets output, 0 bytes, 0 underruns\n     0 collisions, 0 interface resets"}],
            """### Lesson Introduction
A **collision domain** is a physical network segment where simultaneous frame transmissions by two or more devices collide on the shared medium, corrupting the electrical signals and forcing retransmission.

### Detailed Explanation
- **How Network Devices Affect Collision Domains:**
  - **Repeater / Ethernet Hub (Layer 1):** Extends **one single collision domain** across all connected ports. Every port shares bandwidth and operates in half-duplex using CSMA/CD.
  - **Bridge / Layer 2 Switch (Layer 2):** **Breaks up collision domains** - every active switch port is its own independent collision domain. On full-duplex switch links, collisions are physically impossible (`0` collisions).
  - **Router (Layer 3):** Every router interface is also its own separate collision domain.
- **Counting Collision Domains Exam Formula:**
  - Count **1 collision domain per active switch port** (each point-to-point link between two devices/switches is 1 collision domain).
  - If a **hub** is attached to a switch port, the hub and all hosts plugged into that hub merge into **1 shared collision domain** (replacing that single switch port's collision domain).

### Real-World & Enterprise Examples
- **Real-World Example:** Replacing an old 8-port Ethernet hub with an 8-port Gigabit switch transforms 1 shared 10/100 Mbps collision domain into 8 dedicated full-duplex collision domains.
- **Enterprise Example:** Modern enterprise LANs have zero hubs - every access port is a dedicated full-duplex collision domain running at 1 Gbps or 2.5/5 Gbps mGig.

### CCNA & Career Relevance
- **CCNA Blueprint (1.16):** Count exact collision domains in mixed topologies containing hubs, switches, and routers.
- **Career Relevance:** Seeing `collisions` or `late collisions` increment in `show interfaces` immediately proves a port is operating in half-duplex (either connected to a legacy hub or suffering a duplex mismatch).

### Common Misconceptions & Troubleshooting
- **Misconception:** *"A link between Switch 1 and Switch 2 counts as two collision domains."* **Correction:** A point-to-point cable connecting Switch 1 Gi0/24 to Switch 2 Gi0/24 is **one shared physical link** (1 collision domain).
- **Troubleshooting Importance:** Full-duplex ports should ALWAYS show `0 collisions`. Any non-zero collision counter requires immediate `show interfaces status` verification.

### Summary Notes & Key Takeaways
- **Hubs** = 1 shared collision domain across all ports.
- **Switches & Routers** = **1 separate collision domain per active port**.
- Full-duplex switch ports eliminate collisions entirely.""",
            [
                ("SINGLE_CHOICE", "A topology consists of 1 router connected to 1 switch, with 6 PCs connected directly to the switch and 1 four-port hub connected to another switch port with 3 PCs attached to the hub. How many total collision domains exist?", [{"key": "A", "text": "8 collision domains"}, {"key": "B", "text": "11 collision domains"}, {"key": "C", "text": "1 collision domain"}, {"key": "D", "text": "2 collision domains"}], ["A"], "Each active switch port forms 1 collision domain: 1 (router link) + 6 (direct PCs) + 1 (hub segment with 3 PCs) = 8.", "All 3 PCs on the hub share 1 collision domain with the switch port feeding the hub.", {"A": "Correct.", "B": "Counts each hub port as a separate collision domain.", "C": "Confuses collision domains with broadcast domains.", "D": "Under-counts switch microsegmentation."}, "Counting individual hub ports as separate collision domains.", ["show interfaces status"], "1 Collision Domain per Switch Port (Hub = 1 Shared)."),
                ("SINGLE_CHOICE", "How does replacing an Ethernet hub with a Layer 2 switch impact collision domains?", [{"key": "A", "text": "Increases the number of collision domains (one per port) while drastically reducing or eliminating collisions"}, {"key": "B", "text": "Merges all ports into one larger collision domain"}, {"key": "C", "text": "Increases the number of broadcast domains"}, {"key": "D", "text": "Forces all hosts to use CSMA/CD"}], ["A"], "Switches microsegment each port into its own independent collision domain.", "More smaller collision domains mean fewer devices contending for the wire - and zero collisions in full-duplex.", {"A": "Correct.", "B": "Hubs merge collision domains; switches separate them.", "C": "Switches do not separate broadcast domains without VLANs.", "D": "Switches enable full-duplex, disabling CSMA/CD."}, "Thinking 'more collision domains' means 'more collisions'.", ["show interfaces"], "More Collision Domains = Fewer Collisions."),
                ("SINGLE_CHOICE", "Two Layer 2 switches are connected via a single Gigabit Ethernet uplink, and each switch has 4 PCs connected directly to access ports. How many collision domains exist in total?", [{"key": "A", "text": "9 collision domains (4 on SW1 + 4 on SW2 + 1 inter-switch link)"}, {"key": "B", "text": "10 collision domains (counting both ends of the inter-switch link separately)"}, {"key": "C", "text": "2 collision domains"}, {"key": "D", "text": "1 collision domain"}], ["A"], "Each physical link between two switch/host ports is 1 collision domain: 4 + 4 + 1 = 9.", "Do not double-count the single cable connecting SW1 and SW2.", {"A": "Correct.", "B": "Double-counts the inter-switch cable.", "C": "Confuses switches with hubs.", "D": "Confuses collision domains with broadcast domains."}, "Double-counting the inter-switch link when summing ports across two switches.", ["show cdp neighbors"], "Count Physical Links Between Non-Hub Ports."),
                ("SCENARIO_BASED", "A network engineer checks `show interfaces Gi0/15` on a Catalyst switch and sees `14,820 collisions, 312 late collisions`. What does this prove?", [{"key": "A", "text": "Gi0/15 is operating in half-duplex (likely due to a duplex mismatch or legacy hub)"}, {"key": "B", "text": "Gi0/15 is operating in 10 Gbps full-duplex mode"}, {"key": "C", "text": "The switch is receiving too many OSPF multicast packets"}, {"key": "D", "text": "The VLAN database is corrupted"}], ["A"], "Collisions can only occur on half-duplex links; late collisions specifically indicate a duplex mismatch or excessive cable length.", "Full-duplex interfaces never detect or increment collision counters.", {"A": "Correct.", "B": "Full-duplex links have 0 collisions.", "C": "Multicast traffic does not cause L1 collisions.", "D": "VLAN corruption does not trigger L1 collisions."}, "Ignoring non-zero collision counters on switch ports.", ["show interfaces Gi0/15 | include duplex|collisions"], "Collisions > 0 = Half-Duplex / Duplex Mismatch."),
                ("MULTI_SELECT", "Select TWO devices that break up collision domains so each connected port is an isolated collision domain.", [{"key": "A", "text": "Layer 2 Ethernet Switch"}, {"key": "B", "text": "Layer 3 Router"}, {"key": "C", "text": "Layer 1 Ethernet Hub"}, {"key": "D", "text": "Passive Copper Patch Panel"}], ["A", "B"], "Both switches and routers buffer and isolate frames per port, creating separate collision domains.", "Hubs and passive patch panels repeat electrical signals across all ports in one collision domain.", {"A": "Correct.", "B": "Correct.", "C": "Hubs share 1 collision domain.", "D": "Patch panels are passive physical wiring."}, "Thinking hubs break up collision domains like switches.", ["show interfaces"], "Switches & Routers Break Collision Domains."),
            ],
        ),
        (
            "d1-s4-l14-broadcast-domains",
            "Lesson 14: Broadcast Domains",
            "Broadcast domain boundaries across hubs, multi-switch VLAN topologies, and Layer 3 router interfaces; the 1 Broadcast Domain = 1 VLAN = 1 IP Subnet rule.",
            obj_1_16,
            15,
            diagrams["broadcast_domains"],
            [{"command": "show vlan brief", "output": "VLAN Name                             Status    Ports\n---- -------------------------------- --------- -------------------------------\n10   Employees                        active    Gi0/1, Gi0/2, Gi0/3\n20   Servers                          active    Gi0/11, Gi0/12"}],
            """### Lesson Introduction
A **broadcast domain** is the logical set of all network interfaces that receive a Layer 2 broadcast frame (`FF:FF:FF:FF:FF:FF`) transmitted by any device within that group.

### Detailed Explanation
- **How Network Devices Affect Broadcast Domains:**
  - **Hub (Layer 1):** Extends **1 broadcast domain** across all ports.
  - **Layer 2 Switch (Default Single VLAN):** Floods broadcasts out all other ports, extending **1 shared broadcast domain** across all interconnected switches.
  - **Layer 2 Switch with Multiple VLANs:** Each **VLAN** configured on a switch creates a **separate broadcast domain** (VLAN 10 and VLAN 20 cannot hear each other's broadcasts).
  - **Router / Layer 3 Switch Routed Port (Layer 3):** **Terminates broadcast domains** - every active routed interface (or SVI) defines a distinct broadcast domain and corresponds to a distinct IP subnet (`1 broadcast domain = 1 VLAN = 1 IP subnet`).
- **Counting Broadcast Domains Exam Formula:**
  - Count **1 broadcast domain per active router interface** (or per VLAN in a switched topology).
  - Connecting 5 switches together in VLAN 1 still equals **1 single broadcast domain** until a router interface or VLAN boundary separates them.

### Real-World & Enterprise Examples
- **Real-World Example:** Your home router's LAN switch ports belong to 1 broadcast domain (`192.168.1.0/24`), while its WAN port connects to your ISP's broadcast domain - your LAN ARP broadcasts never leak onto the ISP network.
- **Enterprise Example:** A hospital separates Guest Wi-Fi (`VLAN 50`), Nurse Workstations (`VLAN 20`), and MRI Medical Devices (`VLAN 30`) into three separate broadcast domains terminated on a core Layer 3 switch/firewall.

### CCNA & Career Relevance
- **CCNA Blueprint (1.16):** Count broadcast domains accurately across multi-switch + multi-router topologies, and understand the 1-to-1 equivalence between **Broadcast Domain**, **VLAN**, and **IP Subnet**.
- **Career Relevance:** Properly sizing broadcast domains prevents ARP/DHCP noise while keeping IP subnetting clean and firewall security policies enforceable between departments.

### Common Misconceptions & Troubleshooting
- **Misconception:** *"Adding a second switch increases the number of broadcast domains."* **Correction:** Adding switches in the same VLAN **enlarges** the existing broadcast domain rather than creating a new one.
- **Troubleshooting Importance:** If two devices are in different broadcast domains, they **cannot** communicate via Layer 2 switching alone - a Layer 3 router/SVI must route between them.

### Summary Notes & Key Takeaways
- **Hubs and unsegmented switches** = **1 shared broadcast domain**.
- **Routers and VLANs** = **separate broadcast domains** (1 per router interface / VLAN).
- Golden equation: **1 Broadcast Domain = 1 VLAN = 1 IP Subnet**.""",
            [
                ("SINGLE_CHOICE", "Three Layer 2 switches (all in default VLAN 1) are chained together and connected to interface G0/0 of Router R1. Router R1's G0/1 connects to a fourth switch (also in VLAN 1). How many total broadcast domains exist?", [{"key": "A", "text": "2 broadcast domains"}, {"key": "B", "text": "4 broadcast domains"}, {"key": "C", "text": "1 broadcast domain"}, {"key": "D", "text": "5 broadcast domains"}], ["A"], "Routers separate broadcast domains; switches in a single VLAN extend them.", "G0/0 (with SW1-SW3) is Broadcast Domain #1; G0/1 (with SW4) is Broadcast Domain #2.", {"A": "Correct.", "B": "Counts each switch as a separate broadcast domain.", "C": "Ignores the router boundary between G0/0 and G0/1.", "D": "Over-counts interfaces."}, "Thinking each switch creates a new broadcast domain.", ["show ip interface brief"], "Count Router Interfaces / VLANs = Broadcast Domains."),
                ("SINGLE_CHOICE", "Which two mechanisms divide a Layer 2 network into multiple separate broadcast domains?", [{"key": "A", "text": "Router Layer 3 interfaces and Switch Virtual LANs (VLANs)"}, {"key": "B", "text": "Ethernet hubs and Cat6 patch cables"}, {"key": "C", "text": "Repeaters and unmanaged Layer 2 switches"}, {"key": "D", "text": "CSMA/CD and Store-and-Forward switching"}], ["A"], "Layer 3 router interfaces and Layer 2 VLAN segmentation both create isolated broadcast domains.", "Broadcasts never cross router interfaces or different VLANs without Layer 3 routing.", {"A": "Correct.", "B": "Hubs and cables extend a single broadcast domain.", "C": "Repeaters and single-VLAN switches extend one broadcast domain.", "D": "Switching methods operate inside a broadcast domain."}, "Forgetting that VLANs segment broadcast domains on a Layer 2 switch.", ["show vlan brief"], "Routers + VLANs = Separate Broadcast Domains."),
                ("SINGLE_CHOICE", "In standard enterprise IP network design, what is the direct architectural relationship between broadcast domains and IP subnets?", [{"key": "A", "text": "One broadcast domain corresponds to one VLAN and one IP subnet"}, {"key": "B", "text": "Ten broadcast domains always share one IP subnet"}, {"key": "C", "text": "Broadcast domains only exist in IPv6 networks"}, {"key": "D", "text": "IP subnets span across multiple router interfaces inside one broadcast domain"}], ["A"], "Standard IP addressing assigns a unique IP subnet to each Layer 2 broadcast domain (VLAN).", "Hosts in the same subnet reach each other via ARP broadcasts; hosts in different subnets route through the gateway.", {"A": "Correct.", "B": "Multiple broadcast domains require separate IP subnets for routing.", "C": "IPv6 eliminates broadcasts in favor of multicast.", "D": "Each router interface terminates a broadcast domain and uses a distinct subnet."}, "Assigning the same IP subnet to two separate router interfaces.", ["show ip route"], "1 Broadcast Domain = 1 VLAN = 1 IP Subnet."),
                ("SCENARIO_BASED", "PC1 (`192.168.10.10/24`) and PC2 (`192.168.20.10/24`) are plugged into the same 24-port switch with no router configured. PC1 tries to ping PC2. What happens?", [{"key": "A", "text": "The ping fails because PC1 treats 192.168.20.10 as a remote subnet and has no default gateway router to forward packets"}, {"key": "B", "text": "The switch routes the ICMP packets automatically at Layer 2"}, {"key": "C", "text": "PC1 broadcasts an ARP request for 192.168.20.10 and PC2 replies"}, {"key": "D", "text": "The switch rewrites PC1's IP to 192.168.20.11"}], ["A"], "Devices in different IP subnets cannot communicate without a Layer 3 router, even when attached to the same Layer 2 switch.", "PC1 sees 192.168.20.10 is off-subnet and attempts to ARP for a default gateway rather than PC2.", {"A": "Correct.", "B": "Layer 2 switches do not route between IP subnets.", "C": "Hosts only ARP for IPs within their own local subnet mask.", "D": "Switches never rewrite IP addresses."}, "Assuming physical connection to the same switch allows cross-subnet IP communication without a router.", ["show ip interface brief"], "Different Subnets Require a Layer 3 Router."),
                ("MULTI_SELECT", "Select TWO statements that are true about a single Layer 2 switch configured with 12 ports in VLAN 10 and 12 ports in VLAN 20.", [{"key": "A", "text": "There are 2 separate broadcast domains on the switch"}, {"key": "B", "text": "There are 24 separate collision domains (one per active port)"}, {"key": "C", "text": "There are 24 broadcast domains and 2 collision domains"}, {"key": "D", "text": "ARP broadcasts from VLAN 10 automatically flood into VLAN 20"}], ["A", "B"], "2 VLANs = 2 broadcast domains; 24 switch ports = 24 collision domains.", "Broadcast domains follow VLAN boundaries while collision domains follow per-port boundaries.", {"A": "Correct.", "B": "Correct.", "C": "Reverses collision and broadcast domain rules.", "D": "VLANs strictly block cross-VLAN Layer 2 flooding."}, "Reversing collision domain and broadcast domain counts.", ["show vlan brief"], "2 VLANs = 2 Broadcast Domains | 24 Ports = 24 Collision Domains."),
            ],
        ),
        (
            "d1-s4-l15-real-enterprise-ethernet-operations",
            "Lesson 15: Real Enterprise Ethernet Operations",
            "End-to-end packet trace across a 10-user, 2-switch, 1-router LAN with local printer and file server: intra-subnet L2 switching vs. inter-subnet L3 routing.",
            obj_1_16,
            25,
            diagrams["packet_journey_through_switches"],
            [{"command": "show cdp neighbors", "output": "Device ID        Local Intrfce     Holdtme    Capability  Platform  Port ID\nSW2              Gig 0/24          145              S I   C9200L    Gig 0/24\nR1               Gig 0/10          162              R S I ISR4321   Gig 0/0"}],
            """### Lesson Introduction
Bringing everything together: trace a complete **enterprise Ethernet packet journey** across a multi-switch small office/enterprise LAN (`10 Users -> 2 Access Switches -> 1 Router + Local Printer + File Server`), predicting every CAM table entry, ARP frame, unicast forward, and domain boundary.

### Detailed Explanation
- **Reference Topology:**
  - **SW1** connects Users `PC1-PC5` (`Gi0/1-Gi0/5`), `Router R1` (`Gi0/10`, `10.10.1.1/24`), and uplink `Gi0/24` to **SW2** (`Gi0/24`).
  - **SW2** connects Users `PC6-PC10` (`Gi0/1-Gi0/5`), `Network Printer` (`Gi0/11`, `10.10.1.20/24`), and `File Server` (`Gi0/12`, `10.10.1.30/24`).
  - All devices reside in `VLAN 10` (`10.10.1.0/24`).
- **Scenario A - Local Intra-Subnet Transfer (`PC1` prints to `Network Printer`):**
  1. `PC1` (`10.10.1.11`) checks mask `/24` -> `10.10.1.20` is **local**.
  2. `PC1` broadcasts **ARP Request** (`SrcMAC=PC1`, `DstMAC=FF:FF:FF:FF:FF:FF`).
  3. **SW1** learns `PC1` on `Gi0/1`, floods out `Gi0/2-5`, `Gi0/10 (R1)`, and `Gi0/24 (SW2)`.
  4. **SW2** learns `PC1` on `Gi0/24`, floods out `Gi0/1-5`, `Gi0/11 (Printer)`, and `Gi0/12 (Server)`.
  5. **Printer** unicasts **ARP Reply** (`SrcMAC=Printer`, `DstMAC=PC1`).
  6. **SW2** learns `Printer` on `Gi0/11`, forwards unicast out `Gi0/24`.
  7. **SW1** learns `Printer` on `Gi0/24`, forwards unicast out `Gi0/1`.
  8. All print job TCP segments flow **purely at Layer 2** (`PC1 <-> SW1 <-> SW2 <-> Printer`); `R1` never touches them.
- **Scenario B - Off-Subnet Internet Request (`PC1` accesses `8.8.8.8`):**
  1. `PC1` sees `8.8.8.8` is remote -> sets `DstMAC = R1 (Gi0/10)` while keeping `DstIP = 8.8.8.8`.
  2. **SW1** forwards directly out `Gi0/10` to `R1` (SW2 never sees the traffic).
  3. **R1** strips the Ethernet header, routes the IP packet out its WAN interface, and terminates the LAN broadcast domain.

### Real-World & Enterprise Examples
- **Enterprise Verification Toolkit:** Engineers validate live Ethernet behavior using four core Cisco IOS commands: `show mac address-table`, `show ip arp`, `show interfaces status`, and `show interfaces counters errors`.

### CCNA & Career Relevance
- **CCNA Blueprint (1.1, 1.13-1.16):** Capstone-level trace questions test whether you know which switch ports learn which MACs, when routers are bypassed, and exact collision/broadcast domain counts.
- **Career Relevance:** Walking an interviewer smoothly through Scenario A vs. Scenario B demonstrates complete mastery of Layer 2 switching vs. Layer 3 routing.

### Common Misconceptions & Troubleshooting
- **Misconception:** *"All traffic on a LAN passes through the default gateway router."* **Correction:** Intra-subnet traffic (`PC1 -> Server` or `PC1 -> Printer`) is switched directly at Layer 2 without involving the router.
- **Troubleshooting Importance:** If `PC1` can reach `File Server` (`10.10.1.30`) but cannot reach `8.8.8.8`, Layer 2 switching across SW1/SW2 is healthy - focus immediately on `R1` or `PC1`'s default gateway ARP entry.

### Summary Notes & Key Takeaways
- **Intra-subnet traffic** stays at Layer 2 (`DstMAC = Target Host MAC`); router is bypassed.
- **Inter-subnet traffic** targets the router (`DstMAC = Gateway MAC`, `DstIP = Remote Server IP`).
- Each switch independently records the local port toward every learned MAC.""",
            [
                ("SCENARIO_BASED", "In a LAN (`10.10.1.0/24`) with PC1 on SW1 (`Gi0/1`), Router R1 on SW1 (`Gi0/10`), and File Server on SW2 (`Gi0/12`) linked via `Gi0/24`, PC1 transfers a 2 GB backup to File Server. Which path do the data frames take?", [{"key": "A", "text": "PC1 -> SW1 (Gi0/1 to Gi0/24) -> SW2 (Gi0/24 to Gi0/12) -> File Server (R1 is bypassed)"}, {"key": "B", "text": "PC1 -> SW1 -> R1 -> SW1 -> SW2 -> File Server"}, {"key": "C", "text": "PC1 floods every 1518-byte frame to all 10 users"}, {"key": "D", "text": "R1 rewrites the Source and Destination MAC addresses on every frame"}], ["A"], "Intra-subnet traffic is switched directly at Layer 2 across SW1 and SW2 without passing through Router R1.", "Because 10.10.1.30 is in the same /24 subnet, PC1 addresses frames directly to File Server's MAC.", {"A": "Correct.", "B": "Routers are not involved in intra-subnet switching.", "C": "Known unicasts follow a single point-to-point path.", "D": "Switches preserve original MACs; R1 never sees the frames."}, "Routing intra-subnet traffic through the default gateway unnecessarily.", ["show mac address-table"], "Same Subnet = Direct L2 Switch Path (Router Bypassed)."),
                ("SINGLE_CHOICE", "In the two-switch LAN (`SW1 <-> SW2` via `Gi0/24`), after File Server (`Gi0/12` on SW2) replies to PC1 (`Gi0/1` on SW1), which port does SW1 list in its MAC address table for File Server's MAC?", [{"key": "A", "text": "Gi0/24 (SW1's uplink port toward SW2)"}, {"key": "B", "text": "Gi0/12 (SW2's access port)"}, {"key": "C", "text": "Gi0/1 (PC1's port)"}, {"key": "D", "text": "Gi0/10 (Router R1's port)"}], ["A"], "Each switch only records its own local interface on which the frame entered.", "File Server's reply enters SW1 on Gi0/24, so SW1 maps File Server's MAC to Gi0/24.", {"A": "Correct.", "B": "SW1 has no visibility into SW2's local port numbers.", "C": "Gi0/1 holds PC1's MAC.", "D": "Gi0/10 holds R1's MAC."}, "Listing the remote switch's access port in the local switch's CAM table.", ["show mac address-table"], "Each Switch Learns Its Own Local Ingress Port."),
                ("SCENARIO_BASED", "PC1 (`10.10.1.11/24`) can ping File Server (`10.10.1.30/24`) on SW2 with 0% loss, but cannot ping `8.8.8.8` or Router R1 (`10.10.1.1/24`). What should the engineer check first?", [{"key": "A", "text": "Switch port Gi0/10 connecting SW1 to Router R1, R1's LAN interface status, and PC1's default gateway configuration"}, {"key": "B", "text": "The trunk cable between SW1 and SW2"}, {"key": "C", "text": "File Server's firewall rules"}, {"key": "D", "text": "Whether Ethernet supports TCP packets"}], ["A"], "Successful communication between SW1 and SW2 proves core L2 switching and trunking work; the fault is isolated to the R1 gateway leg.", "Isolating working L2 segments from failing L3 gateway links cuts troubleshooting time in half.", {"A": "Correct.", "B": "SW1-SW2 trunk already passes PC1-to-Server traffic cleanly.", "C": "File Server is unrelated to internet routing.", "D": "Ethernet carries TCP normally."}, "Troubleshooting working switch trunks when only gateway reachability fails.", ["show interfaces Gi0/10 status"], "Isolate Working L2 vs. Failing L3 Gateway."),
                ("SINGLE_CHOICE", "A network has 2 switches connected by 1 trunk, 10 PCs, 1 printer, 1 server, and 1 router interface - all in VLAN 10. How many broadcast domains and how many collision domains exist?", [{"key": "A", "text": "1 broadcast domain and 14 collision domains"}, {"key": "B", "text": "2 broadcast domains and 13 collision domains"}, {"key": "C", "text": "14 broadcast domains and 1 collision domain"}, {"key": "D", "text": "1 broadcast domain and 13 collision domains"}], ["A"], "Single VLAN 10 = 1 broadcast domain; 10 PCs + 1 printer + 1 server + 1 router link + 1 inter-switch trunk = 14 physical links (collision domains).", "Every point-to-point link between switch ports and endpoints/routers forms 1 collision domain.", {"A": "Correct.", "B": "There is only 1 VLAN/subnet.", "C": "Reverses broadcast and collision domains.", "D": "Forgot to count the inter-switch trunk link."}, "Forgetting the inter-switch trunk link when counting collision domains.", ["show cdp neighbors"], "1 VLAN = 1 Broadcast Domain | 14 Links = 14 Collision Domains."),
                ("MULTI_SELECT", "Select TWO Cisco IOS commands that directly verify Layer 2 MAC learning and physical port health during enterprise LAN troubleshooting.", [{"key": "A", "text": "show mac address-table"}, {"key": "B", "text": "show interfaces status"}, {"key": "C", "text": "show ospf database"}, {"key": "D", "text": "show bgp summary"}], ["A", "B"], "`show mac address-table` verifies CAM bindings and `show interfaces status` verifies port link state, VLAN, speed, and duplex.", "OSPF and BGP commands inspect Layer 3 routing protocols rather than Layer 2 Ethernet switching.", {"A": "Correct.", "B": "Correct.", "C": "Layer 3 OSPF command.", "D": "Layer 3 BGP command."}, "Using Layer 3 routing verification commands to inspect Layer 2 switch forwarding.", ["show mac address-table", "show interfaces status"], "L2 T-Shoot = show mac address-table + show interfaces status."),
            ],
        ),
    ]

    first_lesson_id = None
    for idx, (slug, title, summary, obj, mins, diag, cli_ex, body, kcs) in enumerate(lessons_spec, start=1):
        lesson = AcademyLesson(
            domain_id=domain.id,
            objective_id=obj.id,
            slug=slug,
            title=title,
            summary=summary,
            estimated_minutes=mins,
            display_order=33 + idx,
            is_published=True,
        )
        db.add(lesson)
        await db.flush()
        if first_lesson_id is None:
            first_lesson_id = lesson.id

        db.add(
            AcademyLessonSection(
                lesson_id=lesson.id,
                section_type="CONCEPT",
                title=title,
                content_markdown=body,
                diagrams_json=[diag],
                cli_examples_json=cli_ex,
                display_order=1,
            )
        )

        for kc_idx, (qtype, prompt, opts, ans, core, why_r, dist, trap, cmds, mem_aid) in enumerate(kcs, start=1):
            be = make_boson(
                obj.id,
                core,
                why_r,
                dist,
                trap,
                cmds,
                f"D1-S4 L{idx} KC#{kc_idx} | Obj {obj.objective_code} | {mem_aid}",
            )
            db.add(be)
            await db.flush()
            db.add(
                AcademyKnowledgeCheck(
                    lesson_id=lesson.id,
                    objective_id=obj.id,
                    boson_explanation_id=be.id,
                    question_type=qtype,
                    prompt=prompt,
                    options_json=opts,
                    correct_answers_json=ans,
                    difficulty="ASSOCIATE",
                    display_order=kc_idx,
                )
            )

    flashcards_data = [
        ("Ethernet", obj_1_14, "Which two OSI layers does Ethernet (IEEE 802.3) operate across?", "Layer 1 (Physical) and Layer 2 (Data Link - LLC & MAC sublayers).", "show interfaces"),
        ("Ethernet", obj_1_14, "What are the two sublayers of the Ethernet Data Link layer?", "LLC (Logical Link Control - IEEE 802.2) and MAC (Media Access Control - IEEE 802.3).", "show interfaces"),
        ("Ethernet", obj_1_14, "What does CSMA/CD stand for, and when is it disabled?", "Carrier Sense Multiple Access with Collision Detection; disabled on all full-duplex links.", "show interfaces status"),
        ("Ethernet", obj_1_14, "What is the maximum cable length for 100BASE-TX, 1000BASE-T, and 10GBASE-T (Cat6a) UTP?", "100 meters.", "show interfaces transceiver"),
        ("Ethernet", obj_1_14, "How many wire pairs does 1000BASE-T use compared to 100BASE-TX?", "1000BASE-T uses all 4 twisted pairs bi-directionally; 100BASE-TX uses 2 pairs.", "show controllers ethernet-controller"),
        ("Ethernet", obj_1_14, "What do 'SX/SR' and 'LX/LR' signify in Ethernet fiber standards?", "SX/SR = Short Reach over Multimode Fiber (850 nm); LX/LR = Long Reach over Single-Mode Fiber (1310 nm).", "show inventory"),
        ("Frames", obj_1_14, "List the fields of an untagged Ethernet II frame in exact order with byte sizes.", "Preamble (7B) + SFD (1B) + Dst MAC (6B) + Src MAC (6B) + EtherType (2B) + Payload (46-1500B) + FCS (4B).", "show interfaces"),
        ("Frames", obj_1_14, "What is the minimum and maximum size of a standard untagged Ethernet II frame?", "Minimum = 64 bytes; Maximum = 1518 bytes (1522 bytes with a 4-byte 802.1Q tag).", "show interfaces | include MTU"),
        ("Frames", obj_1_14, "Why is Destination MAC placed before Source MAC in an Ethernet header?", "So switch ASICs can begin CAM table lookup immediately while the rest of the frame arrives.", "show mac address-table"),
        ("Frames", obj_1_14, "What EtherType values represent IPv4, ARP, IPv6, and 802.1Q?", "0x0800 = IPv4, 0x0806 = ARP, 0x86DD = IPv6, 0x8100 = 802.1Q VLAN tag.", "show interfaces"),
        ("Frames", obj_1_14, "What is a 'runt' frame and a 'giant' frame?", "Runt = frame < 64 bytes; Giant = frame > 1518 bytes (or > 1522B tagged) on a standard 1500 MTU port.", "show interfaces counters errors"),
        ("Frames", obj_1_14, "What algorithm does the 4-byte Frame Check Sequence (FCS) use, and what happens on failure?", "CRC-32 (Cyclic Redundancy Check); any frame failing FCS is silently dropped by the receiving switch/NIC.", "show interfaces counters errors"),
        ("MAC Addresses", obj_1_15, "How many bits and bytes is an Ethernet MAC address?", "48 bits (6 bytes / 12 hexadecimal digits).", "show interfaces | include bia"),
        ("MAC Addresses", obj_1_15, "What are the two 24-bit halves of a Burned-In MAC Address (BIA)?", "First 24 bits = OUI (Organizationally Unique Identifier); Last 24 bits = Vendor-assigned NIC serial.", "show interfaces | include bia"),
        ("MAC Addresses", obj_1_15, "How do you identify a Unicast MAC vs. Multicast/Broadcast MAC from the first byte?", "Check Bit 0 (I/G bit): 0 (even second hex digit) = Unicast; 1 (odd second hex digit) = Multicast/Broadcast.", "show mac address-table"),
        ("MAC Addresses", obj_1_15, "What is the Layer 2 Ethernet Broadcast MAC address?", "FF:FF:FF:FF:FF:FF (FFFF.FFFF.FFFF in Cisco notation - all 48 bits set to 1).", "show interfaces | include broadcasts"),
        ("MAC Addresses", obj_1_15, "What MAC address prefixes identify IPv4 Multicast and IPv6 Multicast?", "IPv4 Multicast = 01:00:5E:xx:xx:xx; IPv6 Multicast = 33:33:xx:xx:xx:xx.", "show ip igmp snooping groups"),
        ("MAC Addresses", obj_1_15, "What causes a MAC flap warning (%SW_MATM-4-MACFLAP_NOTIF) on a switch?", "Seeing the exact same Source MAC arrive rapidly on two different switch ports (duplicate MAC or Layer 2 loop).", "show logging | include MACFLAP"),
        ("Switching", obj_1_13, "What are the three core functions of a Layer 2 switch?", "1) Dynamic MAC address learning, 2) Frame forwarding/filtering/flooding, 3) Loop avoidance via STP.", "show mac address-table"),
        ("Switching", obj_1_13, "Which address in an incoming frame does a switch use to learn MAC addresses?", "ALWAYS the Source MAC address on ingress - never the Destination MAC.", "show mac address-table"),
        ("Switching", obj_1_13, "What is the default Cisco IOS dynamic MAC address table aging timer?", "300 seconds (5 minutes), reset to 300s every time a frame arrives from that Source MAC.", "show mac address-table aging-time"),
        ("Switching", obj_1_13, "What memory hardware stores a switch's MAC address table for single-cycle lookups?", "CAM (Content Addressable Memory).", "show mac address-table count"),
        ("Switching", obj_1_1, "Compare Store-and-Forward switching vs. Cut-Through switching.", "Store-and-Forward buffers the full frame and checks FCS; Cut-Through forwards after reading Dst MAC (lower latency, no FCS check).", "show interfaces"),
        ("Switching", obj_1_13, "Why can a single switch uplink port map to hundreds of MAC addresses?", "Because all hosts behind downstream switches send traffic through that single uplink port.", "show mac address-table interface Gi0/24"),
        ("Forwarding", obj_1_16, "How does a switch handle a Known Unicast frame?", "Forwards the frame exclusively out the single egress port mapped to that Destination MAC in the CAM table.", "show mac address-table"),
        ("Forwarding", obj_1_16, "What does a switch do when the Destination MAC resolves to the exact same port the frame arrived on?", "Filters (drops) the frame because the sender and receiver share that downstream segment.", "show mac address-table"),
        ("Forwarding", obj_1_16, "Do Layer 2 switches rewrite Source or Destination MAC addresses when forwarding frames?", "No - transparent Layer 2 switches preserve original Source and Destination MACs unchanged.", "show interfaces trunk"),
        ("Forwarding", obj_1_16, "When Host A sends a packet to a remote IP subnet, what is the Ethernet frame's Destination MAC?", "The default gateway router's local interface MAC address (resolved via ARP).", "show ip arp"),
        ("Flooding", obj_1_13, "Which three frame types trigger VLAN-wide flooding on a Layer 2 switch?", "1) Layer 2 Broadcasts (FF:FF:FF:FF:FF:FF), 2) Unknown Unicast frames, 3) Multicast frames (without IGMP snooping).", "show mac address-table"),
        ("Flooding", obj_1_16, "Which ports receive a flooded frame on a switch?", "All active (up/up) ports in the SAME VLAN, EXCLUDING the ingress port where the frame arrived.", "show vlan brief"),
        ("Flooding", obj_1_16, "How does IGMP Snooping optimize multicast traffic on Layer 2 switches?", "Inspects IGMP Join/Leave messages and forwards multicast frames only to ports with active group listeners.", "show ip igmp snooping"),
        ("Flooding", obj_1_13, "Why do redundant active links between switches require Spanning Tree Protocol (STP)?", "Because Ethernet frames have no TTL field; without STP, flooded frames loop endlessly and cause a broadcast storm.", "show spanning-tree"),
        ("Broadcasts", obj_1_16, "Which two foundational protocols depend on Layer 2 broadcast frames?", "ARP (Address Resolution Protocol) and DHCP (Dynamic Host Configuration Protocol).", "show ip dhcp binding"),
        ("Broadcasts", obj_1_16, "What happens when a Layer 2 broadcast frame reaches a router interface?", "The router processes it locally if needed and drops/terminates it - routers NEVER forward L2 broadcasts to other interfaces.", "show ip interface brief"),
        ("Broadcasts", obj_1_16, "What is the standard architectural equation linking Broadcast Domains, VLANs, and IP Subnets?", "1 Broadcast Domain = 1 VLAN = 1 IP Subnet.", "show vlan brief"),
        ("Collision Domains", obj_1_16, "How many collision domains exist on an 8-port Ethernet hub vs. an 8-port Ethernet switch?", "Hub = 1 shared collision domain; Switch = 8 separate collision domains (1 per port).", "show interfaces status"),
        ("Collision Domains", obj_1_16, "If a 4-port hub with 3 PCs is plugged into 1 port of a switch, how many collision domains does that entire hub branch create?", "1 single collision domain shared by the 3 PCs, the hub, and that single switch port.", "show interfaces status"),
        ("Collision Domains", obj_1_16, "What interface counter increments on a switch port suffering a duplex mismatch?", "Collisions, late collisions, and CRC/FCS input errors.", "show interfaces counters errors"),
        ("Broadcast Domains", obj_1_16, "If 3 switches in VLAN 10 are connected in a chain to 1 router interface, how many broadcast domains exist?", "1 single broadcast domain.", "show ip interface brief"),
        ("Broadcast Domains", obj_1_16, "How many broadcast domains and collision domains exist in a single-VLAN LAN with 2 switches (1 trunk), 10 PCs, 1 printer, 1 server, and 1 router port?", "1 broadcast domain and 14 collision domains (10 PCs + 1 printer + 1 server + 1 router link + 1 inter-switch trunk).", "show cdp neighbors"),
    ]

    for fc_idx, (topic, obj, front, back, hint) in enumerate(flashcards_data, start=1):
        db.add(
            AcademyFlashcard(
                domain_id=domain.id,
                lesson_id=first_lesson_id,
                objective_id=obj.id,
                front_prompt=front,
                back_answer=back,
                cli_syntax_hint=hint,
                tags_json=["D1-S4", topic],
                display_order=90 + fc_idx,
            )
        )

    guided_labs = [
        (
            "Lab 1: Explore Ethernet Frames",
            obj_1_14,
            {
                "component": "EthernetFrameInspector",
                "sample_frames": [
                    {"name": "ARP_Request", "dst_mac": "FF:FF:FF:FF:FF:FF", "src_mac": "00:1A:2B:3C:4D:01", "ethertype": "0x0806", "payload_bytes": 46, "frame_bytes": 64},
                    {"name": "IPv4_HTTPS_Packet", "dst_mac": "00:0C:29:88:44:10", "src_mac": "00:1A:2B:3C:4D:01", "ethertype": "0x0800", "payload_bytes": 1500, "frame_bytes": 1518},
                    {"name": "IPv6_Neighbor_Solicit", "dst_mac": "33:33:FF:3C:4D:02", "src_mac": "00:1A:2B:3C:4D:01", "ethertype": "0x86DD", "payload_bytes": 64, "frame_bytes": 82},
                ],
            },
            [
                {"step": 1, "instruction": "Inspect the ARP_Request frame header and record the 6-byte Destination MAC and 2-byte EtherType.", "expected": "DstMAC = FF:FF:FF:FF:FF:FF, EtherType = 0x0806, total frame length = 64 bytes."},
                {"step": 2, "instruction": "Load the IPv4_HTTPS_Packet frame and verify why a 1500-byte MTU produces a 1518-byte Ethernet frame.", "expected": "6B DstMAC + 6B SrcMAC + 2B EtherType (0x0800) + 1500B IPv4 Payload + 4B FCS = 1518 bytes."},
                {"step": 3, "instruction": "Toggle the optional 4-byte 802.1Q VLAN tag (TPID 0x8100) and verify the new maximum tagged frame length.", "expected": "1518 + 4 = 1522 bytes."},
            ],
            [{"assert": "frame_length_min", "expected": 64}, {"assert": "frame_length_max_untagged", "expected": 1518}],
            "Validates byte-level Ethernet II framing, EtherType demultiplexing, minimum 64B padding, and 1518B/1522B MTU overhead.",
            25,
            100,
            10,
        ),
        (
            "Lab 2: Switch Learning Simulator (PC1 - SW1 - PC2)",
            obj_1_13,
            {
                "component": "SwitchMacTableSimulator",
                "topology": {
                    "nodes": [
                        {"id": "PC1", "type": "host", "ip": "192.168.10.11", "mac": "AAAA.1111.0001"},
                        {"id": "SW1", "type": "switch", "vlan": 10},
                        {"id": "PC2", "type": "host", "ip": "192.168.10.12", "mac": "AAAA.1111.0002"},
                    ],
                    "links": [{"from": "PC1:eth0", "to": "SW1:Gi0/1"}, {"from": "PC2:eth0", "to": "SW1:Gi0/2"}],
                },
            },
            [
                {"step": 1, "instruction": "Verify SW1's MAC address table is initially empty (`show mac address-table`).", "expected": "0 dynamic entries present."},
                {"step": 2, "instruction": "Transmit a frame from PC1 (`AAAA.1111.0001`) toward PC2 (`AAAA.1111.0002`) and observe SW1's ingress learning step.", "expected": "SW1 learns `VLAN 10 | AAAA.1111.0001 | DYNAMIC | Gi0/1` and floods the unknown unicast frame out Gi0/2."},
                {"step": 3, "instruction": "Transmit PC2's reply back to PC1 and observe SW1's learning and forwarding decision.", "expected": "SW1 learns `AAAA.1111.0002` on `Gi0/2` and forwards exclusively out `Gi0/1` with zero flooding."},
            ],
            [{"assert": "sw1_cam_pc1_port", "expected": "Gi0/1"}, {"assert": "sw1_cam_pc2_port", "expected": "Gi0/2"}],
            "Demonstrates ingress Source MAC learning, unknown unicast initial flooding, and steady-state known unicast switching.",
            30,
            125,
            11,
        ),
        (
            "Lab 3: Broadcast Simulation & Flooding Behavior",
            obj_1_16,
            {
                "component": "SwitchMacTableSimulator",
                "topology": {"nodes": ["PC1 (VLAN 10, Gi0/1)", "PC2 (VLAN 10, Gi0/2)", "PC3 (VLAN 10, Gi0/3)", "PC4 (VLAN 20, Gi0/4)", "R1 (VLAN 10, Gi0/10)", "SW1"]},
            },
            [
                {"step": 1, "instruction": "Inject an ARP Request (`DstMAC = FF:FF:FF:FF:FF:FF`) from PC1 on Gi0/1.", "expected": "SW1 learns PC1 on Gi0/1 and floods the broadcast out Gi0/2, Gi0/3, and Gi0/10 (R1)."},
                {"step": 2, "instruction": "Verify why Gi0/1 and Gi0/4 (VLAN 20) do NOT receive the flooded frame.", "expected": "Gi0/1 is excluded as the ingress port; Gi0/4 belongs to separate broadcast domain VLAN 20."},
                {"step": 3, "instruction": "Verify Router R1's handling of the broadcast arriving on G0/0.", "expected": "R1 inspects the ARP request locally and terminates the Layer 2 broadcast without forwarding it to other interfaces."},
            ],
            [{"assert": "flooded_ports", "expected": ["Gi0/2", "Gi0/3", "Gi0/10"]}],
            "Verifies ingress port exclusion, per-VLAN broadcast isolation, and Layer 3 router broadcast termination.",
            25,
            125,
            12,
        ),
        (
            "Lab 4: Multi-Switch MAC Address Table Analysis",
            obj_1_13,
            {
                "component": "SwitchMacTableSimulator",
                "topology": {
                    "sw1_cam": [
                        {"vlan": 10, "mac": "0010.aaaa.0001", "port": "Gi0/1"},
                        {"vlan": 10, "mac": "0010.bbbb.0005", "port": "Gi0/24"},
                        {"vlan": 10, "mac": "0010.bbbb.0006", "port": "Gi0/24"},
                    ],
                    "sw2_cam": [
                        {"vlan": 10, "mac": "0010.aaaa.0001", "port": "Gi0/24"},
                        {"vlan": 10, "mac": "0010.bbbb.0005", "port": "Gi0/5"},
                        {"vlan": 10, "mac": "0010.bbbb.0006", "port": "Gi0/6"},
                    ],
                },
            },
            [
                {"step": 1, "instruction": "Explain why SW1 lists two different MAC addresses (`0010.bbbb.0005` and `0010.bbbb.0006`) on interface `Gi0/24`.", "expected": "Gi0/24 is the inter-switch trunk uplink to SW2, so all hosts attached to SW2 are reachable via SW1's Gi0/24."},
                {"step": 2, "instruction": "Predict the exact forwarding path for a frame from `0010.aaaa.0001` to `0010.bbbb.0006`.", "expected": "SW1 receives on Gi0/1 -> forwards out Gi0/24 -> SW2 receives on Gi0/24 -> forwards out Gi0/6."},
                {"step": 3, "instruction": "Predict what happens if `0010.aaaa.0001` sends a frame to an unlearned unicast MAC `0010.cccc.9999`.", "expected": "Both SW1 and SW2 flood the unknown unicast frame out all active VLAN 10 ports except their respective ingress ports."},
            ],
            [{"assert": "unicast_egress_sw2", "expected": "Gi0/6"}],
            "Validates multi-switch CAM table interpretation, many-to-one uplink MAC bindings, and unicast vs. flooded paths.",
            30,
            150,
            13,
        ),
    ]

    for title, obj, topo, tasks, assertions, note, mins, xp, order in guided_labs:
        be = make_boson(
            obj.id,
            title,
            note,
            {"Mistake": "Skipping ingress Source MAC check or forgetting VLAN/ingress port exclusions."},
            "Switches always learn from Source MAC on ingress and forward based on Destination MAC.",
            ["show mac address-table", "show interfaces status", "show vlan brief"],
            f"D1-S4 Guided Lab | {title}",
        )
        db.add(be)
        await db.flush()
        db.add(
            AcademyGuidedLab(
                domain_id=domain.id,
                lesson_id=first_lesson_id,
                objective_id=obj.id,
                boson_explanation_id=be.id,
                title=title,
                topology_template_json=topo,
                step_by_step_tasks_json=tasks,
                pfve_assertions_json=assertions,
                estimated_minutes=mins,
                xp_reward=xp,
                display_order=order,
            )
        )

    tshoot_labs = [
        (
            "Lab 5: Troubleshooting Unknown MAC Address & Asymmetric Flooding",
            obj_1_13,
            "Users on Access Switch SW1 report intermittent high network utilization and packet captures on unrelated workstations show bursts of unicast traffic destined for `0050.56aa.7788` (an analytics collector).",
            {"symptom": "Unrelated VLAN 10 hosts see unicast frames for 0050.56aa.7788", "cam_aging": 300, "arp_timeout": 14400, "collector_port": "Gi0/14"},
            ["CAM_AGING_ARP_MISMATCH", "UNKNOWN_UNICAST_FLOODING"],
            "Unidirectional traffic flow causes the collector's dynamic CAM entry on SW1 to age out after 300s while the router's 4-hour ARP cache stays valid, triggering continuous unknown unicast flooding.",
            ["show mac address-table address 0050.56aa.7788", "show mac address-table aging-time", "show interfaces counters"],
            150,
            6,
        ),
        (
            "Lab 6: Troubleshooting LAN Host Communication Failure",
            obj_1_16,
            "Workstation PC4 (`10.20.1.40/24`) plugged into SW1 `Gi0/4` cannot ping File Server (`10.20.1.10/24`) on SW2 `Gi0/10`, even though `show interfaces Gi0/4 status` shows `connected`.",
            {"pc4_port": "Gi0/4", "expected_vlan": 20, "actual_vlan": 1, "duplex_status": "a-half", "crc_errors": 4892},
            ["VLAN_MISMATCH_ACCESS_PORT", "DUPLEX_MISMATCH_HALF_FULL"],
            "SW1 Gi0/4 is assigned to VLAN 1 instead of VLAN 20 (isolating ARP broadcasts) and has a speed/duplex mismatch (`a-half` vs hardcoded `full`) causing CRC/FCS errors.",
            ["show interfaces Gi0/4 status", "show mac address-table vlan 20", "show interfaces Gi0/4 counters errors"],
            175,
            7,
        ),
    ]

    for title, obj, ticket, topo, faults, root_cause, cmds, xp, order in tshoot_labs:
        be = make_boson(
            obj.id,
            title,
            root_cause,
            {"Trap": "Checking Layer 3 routing before verifying VLAN assignment, duplex negotiation, and CAM entries."},
            "Always verify Layer 1 duplex/CRC errors and Layer 2 VLAN/CAM membership before debugging Layer 3.",
            cmds,
            f"D1-S4 Troubleshooting Lab | {title}",
        )
        db.add(be)
        await db.flush()
        db.add(
            AcademyTroubleshootingLab(
                domain_id=domain.id,
                lesson_id=first_lesson_id,
                objective_id=obj.id,
                boson_explanation_id=be.id,
                title=title,
                ticket_description=ticket,
                topology_template_json=topo,
                fault_codes_json=faults,
                difficulty="ASSOCIATE",
                xp_reward=xp,
                display_order=order,
            )
        )

    interview_qs = [
        (obj_1_14, "Walk me through the fields of an Ethernet II frame and their byte sizes.", "Preamble (7B) + SFD (1B) + Destination MAC (6B) + Source MAC (6B) + EtherType (2B) + Payload (46-1500B) + FCS (4B). Standard untagged frame length is 64 to 1518 bytes.", ["Destination MAC precedes Source MAC for low-latency ASIC CAM lookup", "Minimum 64B frame prevents collision runts", "4B CRC-32 FCS drops corrupted frames"], ["What changes when an 802.1Q VLAN tag is inserted?", "Why do Wireshark captures show 60 bytes instead of 64 bytes?"], 1),
        (obj_1_13, "How does a Layer 2 switch build its MAC address table and decide whether to forward, flood, or filter a frame?", "It ALWAYS learns from the incoming frame's Source MAC on ingress (recording VLAN, MAC, and port with a 300s timer), then inspects Destination MAC to forward (known unicast), flood (broadcast/unknown unicast), or filter (bad FCS or same-port hit).", ["Learn on Source MAC (Ingress)", "Forward/Flood/Filter on Destination MAC (Egress)", "300-second aging timer resets on every frame"], ["What happens if a host moves from Gi0/1 to Gi0/8?", "What happens when two hosts share a hub on a single switch port?"], 2),
        (obj_1_16, "What is the difference between a collision domain and a broadcast domain?", "A collision domain is a physical segment where simultaneous transmissions collide (broken up by every switch and router port). A broadcast domain is the logical scope reached by FF:FF:FF:FF:FF:FF frames (extended by switches in the same VLAN, broken up by routers and VLANs).", ["1 Switch Port = 1 Collision Domain", "1 VLAN = 1 Broadcast Domain = 1 IP Subnet", "Routers terminate Layer 2 broadcasts"], ["How many collision and broadcast domains exist on a 24-port switch with 2 VLANs?", "Why do full-duplex links have zero collisions?"], 3),
        (obj_1_15, "How can you tell just by looking at a MAC address whether it is unicast, multicast, or broadcast?", "Inspect the least significant bit (I/G bit) of the first byte: if the second hex digit is even (0,2,4,6,8,A,C,E), it is unicast; if odd, it is multicast/broadcast. FF:FF:FF:FF:FF:FF is broadcast; 01:00:5E is IPv4 multicast; 33:33 is IPv6 multicast.", ["I/G bit = 0 (even 2nd hex digit) -> Unicast", "01:00:5E -> IPv4 Multicast (low 23 bits)", "33:33 -> IPv6 Multicast (low 32 bits)"], ["Why do 32 IPv4 multicast addresses map to the same 01:00:5E MAC?", "What is the U/L bit in byte 0?"], 4),
        (obj_1_16, "A user on PC1 transfers a large file to a local server in the same VLAN on a neighboring switch. Does the traffic pass through the default gateway router?", "No - PC1 compares the server's IP against its subnet mask, resolves the server's MAC via ARP, and switches the frames directly across the Layer 2 trunk between the switches.", ["Same subnet -> ARP for target host MAC", "Layer 2 switches forward end-to-end without rewriting MACs", "Router is completely bypassed"], ["When does PC1 use the default gateway's MAC as Destination MAC?", "What changes in the frame header if the server is in a different VLAN?"], 5),
        (obj_1_14, "Why is CSMA/CD no longer active on modern Gigabit Ethernet switch ports?", "Modern switched Ethernet uses full-duplex point-to-point links with separate transmit and receive paths, making physical collisions impossible.", ["Separate TX and RX pairs prevent simultaneous collision", "CSMA/CD applies only to half-duplex shared hubs/coax"], ["What happens if one end is hardcoded to full-duplex and the other to auto-negotiate?"], 6),
        (obj_1_14, "What happens when one side of an Ethernet link is hardcoded to 100 Mbps Full-Duplex while the other side is set to Auto-Negotiate?", "A duplex mismatch occurs: the auto-negotiating side detects link speed (100 Mbps) but receives no negotiation pulses, so it defaults to half-duplex - causing late collisions and CRC errors.", ["Auto-negotiation falls back to half-duplex without negotiation pulses", "Late collisions increment on the half-duplex side; FCS/CRC errors increment on the full-duplex side"], ["How do you fix a duplex mismatch cleanly?"], 7),
        (obj_1_13, "What is unknown unicast flooding, and how can asymmetric routing trigger it in an enterprise network?", "When a switch receives a unicast frame whose Destination MAC is not in its CAM table, it floods it out all other ports in that VLAN. If asymmetric routing prevents return traffic from refreshing the switch's 300-second CAM entry while the router's 4-hour ARP cache remains active, continuous flooding occurs.", ["300s default CAM aging vs. 14,400s (4h) Cisco ARP cache", "Asymmetric paths starve the switch of return Source MAC frames"], ["How can you remediate asymmetric unknown unicast flooding?"], 8),
        (obj_1_13, "Compare Store-and-Forward switching and Cut-Through switching.", "Store-and-Forward buffers the entire frame and verifies the 4-byte FCS before forwarding, dropping bad frames and supporting asymmetric speeds. Cut-Through forwards immediately after reading the 6-byte Destination MAC for lower latency, but forwards corrupted frames.", ["Store-and-Forward checks full CRC-32 FCS", "Cut-Through optimizes data-center latency but passes bad FCS frames"], ["Why is Store-and-Forward mandatory between 1 Gbps and 10 Gbps ports?"], 9),
        (obj_1_15, "What do the two halves of a Burned-In MAC Address represent, and why is that useful during troubleshooting?", "The first 24 bits are the IEEE-assigned OUI (manufacturer) and the last 24 bits are the vendor-assigned NIC serial. Checking the OUI immediately identifies the device type (e.g., Cisco phone, VMware VM, HP printer) on a switch port.", ["First 24 bits = OUI", "Last 24 bits = Vendor NIC serial"], ["Where do you look up the OUI in Cisco IOS?"], 10),
        (obj_1_16, "Two PCs are connected to a hub plugged into switch port Gi0/1. PC1 sends a frame to PC2. What does the switch do with that frame?", "The switch filters (drops) the frame because PC2's MAC is learned on the exact same port (Gi0/1) on which the frame arrived.", ["Same-port CAM hit triggers frame filtering", "PC2 already saw the frame on the hub segment"], ["Does the switch still update PC1's 300s aging timer on Gi0/1?"], 11),
        (obj_1_15, "How does a switch optimize IPv4/IPv6 multicast delivery instead of flooding multicast frames like broadcasts?", "By enabling IGMP Snooping (for IPv4) or MLD Snooping (for IPv6), which inspects host membership reports and forwards multicast streams only to ports with subscribed listeners.", ["IGMP snooping tracks host group joins/leaves", "Prevents multicast video/imaging from saturating unrelated ports"], ["What happens to multicast traffic if IGMP snooping is disabled?"], 12),
        (obj_1_13, "What does a MAC flap alert (`%SW_MATM-4-MACFLAP_NOTIF`) indicate on a Cisco switch?", "The switch is rapidly receiving frames with the same Source MAC on two different interfaces - caused by either a Layer 2 switching loop or two devices configured with a duplicate MAC address.", ["Duplicate MAC or unblocked L2 switching loop", "CAM port binding oscillates between two interfaces"], ["Which command shows the flapping MAC and ports?"], 13),
        (obj_1_16, "Why are Ethernet frames capped at a 1500-byte standard payload MTU, and when do engineers enable Jumbo Frames?", "1500 bytes balances serialization delay, buffer memory, and error-retransmission cost on shared/mixed networks. Jumbo frames (9000 bytes) are enabled in isolated storage/data center networks (iSCSI, vMotion) to reduce CPU interrupt overhead.", ["Standard MTU = 1500B (1518B untagged frame)", "Jumbo MTU = 9000B requires end-to-end support on every hop"], ["What happens if one switch in the path lacks Jumbo Frame MTU support?"], 14),
        (obj_1_14, "What happens to a 28-byte ARP packet when encapsulated inside an Ethernet frame?", "The transmitting NIC adds 18 bytes of zero-padding to the payload to reach the 46-byte minimum payload requirement, producing a valid 64-byte Ethernet frame.", ["Minimum Ethernet payload = 46 bytes", "Minimum Ethernet frame = 64 bytes"], ["How does a switch classify a frame shorter than 64 bytes?"], 15),
        (obj_1_16, "Why do Layer 2 broadcast storms crash switches so quickly compared to Layer 3 routing loops?", "IPv4 packets carry an 8-bit TTL field that decrements at every router hop and drops at 0, whereas Ethernet Layer 2 headers have NO TTL field - so looped frames circulate infinitely at wire speed.", ["Ethernet has no TTL field", "STP/RSTP blocks redundant physical paths to prevent storms"], ["What additional safeguard rate-limits broadcasts on access ports?"], 16),
        (obj_1_13, "When a host unplugs from port Gi0/3 and plugs into Gi0/19, does it lose connectivity for 5 minutes until the old CAM entry expires?", "No - the moment the host transmits its first frame on Gi0/19, the switch updates the CAM table binding from Gi0/3 to Gi0/19 immediately.", ["New ingress Source MAC overwrites old port binding immediately", "300s timer only applies to silent hosts"], ["How does port-security affect moving a host to a new port?"], 17),
        (obj_1_16, "If you connect five 24-port switches together in a single default VLAN with no router, how many broadcast domains and collision domains do you have?", "1 single broadcast domain across all 5 switches, and 1 collision domain per active physical link (every host link plus the 4 inter-switch links).", ["Switches in same VLAN share 1 broadcast domain", "Each active point-to-point link is 1 collision domain"], ["How many broadcast domains would exist if you split the users across 4 VLANs?"], 18),
        (obj_1_14, "Which IEEE 802.3 standards correspond to 100BASE-TX, 1000BASE-T, 1000BASE-SX/LX, and 10GBASE-SR/LR?", "802.3u = 100BASE-TX; 802.3ab = 1000BASE-T; 802.3z = 1000BASE-SX/LX; 802.3ae = 10GBASE-SR/LR.", ["802.3u = 100M copper", "802.3ab = 1G copper (4 pairs)", "802.3z = 1G fiber", "802.3ae = 10G fiber"], ["What is the max UTP cable distance for 1000BASE-T?"], 19),
        (obj_1_1, "Which Cisco IOS CLI commands would you run first to verify Layer 2 switching health on an access switch?", "`show interfaces status` (link, VLAN, speed, duplex), `show mac address-table` (CAM learning), `show interfaces counters errors` (CRC/runts/collisions), and `show spanning-tree` (loop prevention state).", ["show interfaces status", "show mac address-table", "show interfaces counters errors", "show spanning-tree"], ["Which command clears dynamic MAC entries?"], 20),
    ]

    for obj, q, ans, points, probes, order in interview_qs:
        db.add(
            AcademyInterviewQuestion(
                domain_id=domain.id,
                objective_id=obj.id,
                question=q,
                ideal_answer=ans,
                key_talking_points_json=points,
                follow_up_probes_json=probes,
                seniority_level="NOC_L1_L2",
                display_order=45 + order,
            )
        )

    cheat_sheets = [
        (
            "Ethernet Quick Reference (IEEE 802.3)",
            "ETHERNET_STANDARDS",
            obj_1_14,
            """| Standard | Name | Speed | Media & Max Distance | Pairs / Wavelength |
|---|---|---|---|---|
| **802.3u** | 100BASE-TX | 100 Mbps | Cat5+ UTP - **100 m** | 2 pairs (pins 1,2,3,6) |
| **802.3ab** | 1000BASE-T | 1 Gbps | Cat5e/6 UTP - **100 m** | All 4 pairs bi-directional |
| **802.3z** | 1000BASE-SX / LX | 1 Gbps | MMF (550 m) / SMF (5 km) | 850 nm / 1310 nm |
| **802.3ae** | 10GBASE-SR / LR | 10 Gbps | OM3/4 MMF (300-400 m) / SMF (10 km) | 850 nm / 1310 nm |
| **802.3an** | 10GBASE-T | 10 Gbps | Cat6a UTP - **100 m** | All 4 pairs |""",
            [{"command": "show interfaces status", "purpose": "Verify port link state, VLAN, duplex, speed, and transceiver media type"}],
            12,
        ),
        (
            "Ethernet II Frame Structure Reference",
            "FRAME_FORMAT",
            obj_1_14,
            """- **Field Order:** `Preamble (7B) | SFD (1B) | Dst MAC (6B) | Src MAC (6B) | EtherType (2B) | Payload (46-1500B) | FCS (4B)`
- **Valid Frame Size (Dst MAC through FCS):** `64 to 1518 bytes` (`1522 bytes` with 4B 802.1Q VLAN tag).
- **Common EtherTypes:** `0x0800` = IPv4 | `0x0806` = ARP | `0x86DD` = IPv6 | `0x8100` = 802.1Q VLAN Tag.
- **Errors:** `< 64B` = Runt | `> 1518B` (untagged) = Giant | Bad CRC-32 = FCS Error (Dropped).""",
            [{"command": "show interfaces counters errors", "purpose": "Check runts, giants, CRC/FCS errors, and collisions"}],
            13,
        ),
        (
            "MAC Address & Traffic Type Reference",
            "MAC_ADDRESSING",
            obj_1_15,
            """- **Length:** `48 bits` = `6 bytes` = `12 hex digits` (`001A.2B3C.4D5E` or `00:1A:2B:3C:4D:5E`).
- **Structure:** First `24 bits` = **OUI** (Vendor) | Last `24 bits` = **Vendor-Assigned NIC Serial**.
- **Unicast (`I/G = 0`):** Second hex digit is **even** (`0, 2, 4, 6, 8, A, C, E`).
- **Broadcast:** `FF:FF:FF:FF:FF:FF` (All 48 bits = `1`).
- **IPv4 Multicast:** `01:00:5E:00:00:00` - `01:00:5E:7F:FF:FF` (maps low 23 bits).
- **IPv6 Multicast:** `33:33:xx:xx:xx:xx` (maps low 32 bits).""",
            [{"command": "show interfaces | include bia", "purpose": "Display burned-in MAC address on a Cisco interface"}],
            14,
        ),
        (
            "Layer 2 Switching & CAM Decision Quick Guide",
            "SWITCHING_LOGIC",
            obj_1_13,
            """| Step | Inspection Target | Switch Action |
|---|---|---|
| **1. Integrity** | Frame length & 4B FCS | Drop if `< 64B`, `> MTU`, or bad CRC-32. |
| **2. Learning** | **Source MAC** (Ingress) | Add/update `(VLAN, SrcMAC, Ingress Port)` in CAM; reset **300s** aging timer. |
| **3. Forwarding** | **Destination MAC** | **Known Unicast (Other Port):** Forward out 1 port.<br>**Known Unicast (Same Port):** Filter/Drop.<br>**Broadcast / Unknown Unicast:** Flood all active same-VLAN ports except ingress. |""",
            [{"command": "show mac address-table", "purpose": "Inspect learned dynamic and static MAC bindings per VLAN and port"}],
            15,
        ),
        (
            "Broadcast Domain & Flooding Reference",
            "BROADCAST_DOMAINS",
            obj_1_16,
            """- **Broadcast Frame:** `DstMAC = FF:FF:FF:FF:FF:FF` (used by **ARP** & **DHCP**).
- **Flooding Formula:** `Exit Ports = Active Ports in Ingress VLAN - 1 (Ingress Port)`.
- **What Extends a Broadcast Domain:** Hubs, repeaters, and Layer 2 switches in the **same VLAN**.
- **What Terminates a Broadcast Domain:** **Routers (Layer 3 interfaces)** and **VLAN boundaries**.
- **Golden Rule:** `1 Broadcast Domain = 1 VLAN = 1 IP Subnet`.""",
            [{"command": "show vlan brief", "purpose": "Verify VLAN segmentation and active ports per broadcast domain"}],
            16,
        ),
        (
            "Collision Domain & Duplex Troubleshooting Guide",
            "COLLISION_DOMAINS",
            obj_1_16,
            """- **Hub (Layer 1):** **1 shared collision domain** across all ports (Half-Duplex, CSMA/CD active).
- **Switch / Router:** **1 separate collision domain per active port** (Full-Duplex = 0 collisions, CSMA/CD disabled).
- **Hub Connected to Switch Port:** The hub and all its attached PCs count as **1 collision domain**.
- **CLI T-Shoot:** `show interfaces status` + `show interfaces counters errors` (any collisions/late collisions = duplex mismatch or hub).""",
            [{"command": "show interfaces | include duplex|collisions", "purpose": "Verify negotiated duplex mode and collision counters"}],
            17,
        ),
    ]

    for title, cat, obj, md, cmds, order in cheat_sheets:
        db.add(
            AcademyCheatSheet(
                domain_id=domain.id,
                objective_id=obj.id,
                title=title,
                category=cat,
                content_markdown=md,
                reference_tables_json=[],
                ios_commands_json=cmds,
                display_order=order,
            )
        )

    exam_s4 = AcademyDomainExam(
        domain_id=domain.id,
        title="D1-S4 Section Quiz & Small Office Ethernet Capstone (Ethernet Explorer I)",
        time_limit_minutes=55,
        passing_score_pct=80.0,
        question_count=40,
        is_published=True,
    )
    db.add(exam_s4)
    await db.flush()

    quiz_40 = [
        ("SINGLE_CHOICE", "Which two OSI layers are covered by IEEE 802.3 Ethernet standards?", [{"key": "A", "text": "Layer 1 (Physical) and Layer 2 (Data Link)"}, {"key": "B", "text": "Layer 2 (Data Link) and Layer 3 (Network)"}, {"key": "C", "text": "Layer 3 (Network) and Layer 4 (Transport)"}, {"key": "D", "text": "Layer 5 (Session) and Layer 7 (Application)"}], ["A"], obj_1_14, "Ethernet spans Layer 1 and Layer 2.", "Ethernet defines physical media/signaling (L1) and LLC/MAC framing (L2).", {"A": "Correct.", "B": "L3 is IP.", "C": "L3/L4 are IP/TCP/UDP.", "D": "Upper layers."}, "Ethernet = L1 + L2.", ["show interfaces"], "L1 + L2."),
        ("SINGLE_CHOICE", "What is the maximum standardized UTP copper cable length for 100BASE-TX and 1000BASE-T?", [{"key": "A", "text": "100 meters"}, {"key": "B", "text": "550 meters"}, {"key": "C", "text": "10 kilometers"}, {"key": "D", "text": "50 meters"}], ["A"], obj_1_14, "Copper twisted-pair Ethernet is capped at 100 meters.", "Attenuation and timing constrain UTP segments to 100m.", {"A": "Correct.", "B": "1000BASE-SX MMF distance.", "C": "10GBASE-LR SMF distance.", "D": "Too short."}, "UTP = 100m.", ["show interfaces transceiver"], "Copper = 100m."),
        ("SINGLE_CHOICE", "Which IEEE standard defines 1000BASE-T Gigabit Ethernet over Cat5e/Cat6 twisted-pair cabling?", [{"key": "A", "text": "IEEE 802.3ab"}, {"key": "B", "text": "IEEE 802.3u"}, {"key": "C", "text": "IEEE 802.3ae"}, {"key": "D", "text": "IEEE 802.11ac"}], ["A"], obj_1_14, "802.3ab defines 1000BASE-T over 4-pair UTP.", "802.3ab delivers 1 Gbps up to 100 meters over copper.", {"A": "Correct.", "B": "802.3u is 100BASE-TX.", "C": "802.3ae is 10G fiber.", "D": "802.11ac is Wi-Fi 5."}, "802.3ab = 1000BASE-T.", ["show interfaces status"], "3ab = 1G Copper."),
        ("SINGLE_CHOICE", "What is the standard byte length of an untagged Ethernet II frame (Destination MAC through FCS) carrying a 1500-byte IPv4 packet?", [{"key": "A", "text": "1518 bytes"}, {"key": "B", "text": "1500 bytes"}, {"key": "C", "text": "1522 bytes"}, {"key": "D", "text": "64 bytes"}], ["A"], obj_1_14, "6B Dst + 6B Src + 2B Type + 1500B Data + 4B FCS = 1518 bytes.", "Standard untagged Ethernet frame overhead is 18 bytes.", {"A": "Correct.", "B": "L3 MTU payload only.", "C": "Includes 4B 802.1Q VLAN tag.", "D": "Minimum Ethernet frame size."}, "1500 + 18 = 1518B.", ["show interfaces"], "1518B max untagged."),
        ("SINGLE_CHOICE", "What is the minimum valid size of an Ethernet II frame (excluding Preamble and SFD)?", [{"key": "A", "text": "64 bytes"}, {"key": "B", "text": "46 bytes"}, {"key": "C", "text": "1500 bytes"}, {"key": "D", "text": "128 bytes"}], ["A"], obj_1_14, "Minimum valid Ethernet frame is 64 bytes (46B minimum payload + 18B header/FCS).", "Frames smaller than 64 bytes are dropped as runts.", {"A": "Correct.", "B": "46B is the minimum payload size alone.", "C": "Maximum MTU payload.", "D": "Incorrect."}, "64B min frame.", ["show interfaces counters errors"], "Min = 64B."),
        ("SINGLE_CHOICE", "Which EtherType value identifies an ARP frame?", [{"key": "A", "text": "0x0806"}, {"key": "B", "text": "0x0800"}, {"key": "C", "text": "0x86DD"}, {"key": "D", "text": "0x8100"}], ["A"], obj_1_14, "0x0806 is the EtherType for ARP.", "0x0800 = IPv4, 0x0806 = ARP, 0x86DD = IPv6, 0x8100 = 802.1Q.", {"A": "Correct.", "B": "IPv4.", "C": "IPv6.", "D": "802.1Q VLAN tag."}, "0x0806 = ARP.", ["show arp"], "0806 = ARP."),
        ("SINGLE_CHOICE", "How many bits long is a MAC address, and what does the first 24-bit half identify?", [{"key": "A", "text": "48 bits; the OUI (Organizationally Unique Identifier) of the NIC vendor"}, {"key": "B", "text": "32 bits; the IP network prefix"}, {"key": "C", "text": "48 bits; the VLAN ID"}, {"key": "D", "text": "64 bits; the EUI-64 host identifier"}], ["A"], obj_1_15, "MAC = 48 bits (24-bit OUI + 24-bit vendor serial).", "IEEE assigns the 24-bit OUI to each NIC manufacturer.", {"A": "Correct.", "B": "32 bits is IPv4.", "C": "VLAN IDs are 12 bits inside 802.1Q.", "D": "64 bits is IPv6 interface ID."}, "48b = 24b OUI + 24b Vendor.", ["show interfaces | include bia"], "OUI = First 24 bits."),
        ("SINGLE_CHOICE", "Which MAC address is a valid unicast address?", [{"key": "A", "text": "00:1B:63:84:45:E6"}, {"key": "B", "text": "FF:FF:FF:FF:FF:FF"}, {"key": "C", "text": "01:00:5E:00:00:09"}, {"key": "D", "text": "33:33:00:00:00:02"}], ["A"], obj_1_15, "0x00 has I/G bit = 0 (even second hex digit = unicast).", "Unicast MACs always have Bit 0 of Byte 0 equal to 0.", {"A": "Correct.", "B": "Layer 2 broadcast.", "C": "IPv4 multicast (odd second hex digit 1).", "D": "IPv6 multicast (odd second hex digit 3)."}, "Even 2nd hex = Unicast.", ["show mac address-table"], "I/G bit 0 = Unicast."),
        ("SINGLE_CHOICE", "What is the Layer 2 Ethernet broadcast address?", [{"key": "A", "text": "FF:FF:FF:FF:FF:FF"}, {"key": "B", "text": "00:00:00:00:00:00"}, {"key": "C", "text": "01:00:5E:FF:FF:FF"}, {"key": "D", "text": "255.255.255.255"}], ["A"], obj_1_15, "FF:FF:FF:FF:FF:FF sets all 48 bits to 1.", "All hosts in the local broadcast domain accept FF:FF:FF:FF:FF:FF.", {"A": "Correct.", "B": "All-zeros MAC placeholder.", "C": "IPv4 multicast prefix.", "D": "Layer 3 IPv4 broadcast."}, "L2 Broadcast = FF:FF:FF:FF:FF:FF.", ["show interfaces"], "48 ones = FF:FF:FF:FF:FF:FF."),
        ("SINGLE_CHOICE", "Which MAC prefix is used for IPv4 multicast frames?", [{"key": "A", "text": "01:00:5E"}, {"key": "B", "text": "33:33:00"}, {"key": "C", "text": "FF:FF:FF"}, {"key": "D", "text": "00:0C:29"}], ["A"], obj_1_15, "IPv4 multicast maps to 01:00:5E:00:00:00 - 01:00:5E:7F:FF:FF.", "The lower 23 bits of the IPv4 multicast IP map into 01:00:5E.", {"A": "Correct.", "B": "IPv6 multicast prefix.", "C": "Broadcast.", "D": "VMware unicast OUI."}, "01:00:5E = IPv4 Multicast.", ["show ip igmp snooping"], "01:00:5E = IPv4 Multicast."),
        ("SINGLE_CHOICE", "Which address inside an incoming frame does a Layer 2 switch use to dynamically learn MAC addresses?", [{"key": "A", "text": "Source MAC address"}, {"key": "B", "text": "Destination MAC address"}, {"key": "C", "text": "Source IPv4 address"}, {"key": "D", "text": "Destination IPv4 address"}], ["A"], obj_1_13, "Switches always learn from the Source MAC on ingress.", "Learning Source MAC binds the sender's MAC to the ingress port.", {"A": "Correct.", "B": "Used for egress lookup, not learning.", "C": "L3 IP is not used for L2 CAM learning.", "D": "L3 destination IP is not used."}, "Learn = Source MAC.", ["show mac address-table"], "Ingress Source MAC -> Learn."),
        ("SINGLE_CHOICE", "What is the default dynamic MAC address aging timer on a Cisco Catalyst switch?", [{"key": "A", "text": "300 seconds"}, {"key": "B", "text": "60 seconds"}, {"key": "C", "text": "14,400 seconds"}, {"key": "D", "text": "30 seconds"}], ["A"], obj_1_13, "Default Cisco CAM aging time is 300 seconds (5 minutes).", "Each frame from that Source MAC resets the countdown to 300s.", {"A": "Correct.", "B": "Too short.", "C": "4-hour Cisco ARP timeout.", "D": "Incorrect."}, "300s = 5 min.", ["show mac address-table aging-time"], "Default Aging = 300s."),
        ("SINGLE_CHOICE", "How does a switch handle a frame destined for a unicast MAC address that is NOT in its MAC address table?", [{"key": "A", "text": "Floods it out all active ports in the same VLAN except the ingress port"}, {"key": "B", "text": "Drops it silently"}, {"key": "C", "text": "Sends it only to the default gateway"}, {"key": "D", "text": "Replies with an ICMP Unreachable"}], ["A"], obj_1_13, "Unknown unicast frames are flooded across the ingress VLAN (excluding the receiving port).", "Flooding allows the unlearned destination host to receive and answer the frame.", {"A": "Correct.", "B": "Unknown unicasts are flooded, not dropped.", "C": "No CAM entry exists for a gateway fallback.", "D": "Switches do not generate ICMP errors."}, "Unknown Unicast = Flood.", ["show mac address-table"], "CAM Miss -> Flood."),
        ("MULTI_SELECT", "Select TWO switching methods and their accurate behaviors.", [{"key": "A", "text": "Store-and-Forward buffers the entire frame and verifies FCS before forwarding"}, {"key": "B", "text": "Cut-Through forwards immediately after reading Destination MAC without checking FCS"}, {"key": "C", "text": "Cut-Through drops all frames with bad CRC checksums"}, {"key": "D", "text": "Store-and-Forward ignores the Frame Check Sequence"}], ["A", "B"], obj_1_1, "Store-and-Forward validates full FCS; Cut-Through trades FCS checking for minimal latency.", "Because FCS is at the end of the frame, Cut-Through transmits before the trailer arrives.", {"A": "Correct.", "B": "Correct.", "C": "Cut-Through cannot detect FCS errors before transmitting.", "D": "Store-and-Forward checks FCS."}, "S&F = FCS Check | Cut-Through = Low Latency.", ["show interfaces"], "S&F vs Cut-Through."),
        ("DRAG_DROP_MATCH", "Match each MAC address to its traffic category: 1) 00:50:56:12:34:56, 2) FF:FF:FF:FF:FF:FF, 3) 01:00:5E:00:00:05, 4) 33:33:00:00:00:01.", [{"key": "A", "text": "1=Unicast; 2=Broadcast; 3=IPv4 Multicast; 4=IPv6 Multicast"}, {"key": "B", "text": "1=Broadcast; 2=Unicast; 3=IPv6 Multicast; 4=IPv4 Multicast"}, {"key": "C", "text": "1=IPv4 Multicast; 2=Broadcast; 3=Unicast; 4=IPv6 Multicast"}, {"key": "D", "text": "1=Unicast; 2=IPv4 Multicast; 3=Broadcast; 4=IPv6 Multicast"}], ["A"], obj_1_15, "1=Unicast, 2=Broadcast, 3=IPv4 Multicast, 4=IPv6 Multicast.", "0x00=Unicast, FF..FF=Broadcast, 01:00:5E=IPv4 Multicast, 33:33=IPv6 Multicast.", {"A": "Correct.", "B": "Incorrect.", "C": "Incorrect.", "D": "Incorrect."}, "Match MAC prefixes.", ["show mac address-table"], "MAC Prefix Match."),
        ("SCENARIO_BASED", "PC1 and PC2 attach to a hub plugged into SW1 Gi0/1. Both MACs are learned on Gi0/1. PC1 sends a unicast frame to PC2. What does SW1 do?", [{"key": "A", "text": "Filters (drops) the frame because Destination MAC resolves to the same ingress port Gi0/1"}, {"key": "B", "text": "Floods the frame out all switch ports"}, {"key": "C", "text": "Sends the frame back out Gi0/1"}, {"key": "D", "text": "Forwards it to the default gateway"}], ["A"], obj_1_16, "Same-port CAM hits are filtered/dropped by the switch.", "PC2 already received the frame directly on the hub connected to Gi0/1.", {"A": "Correct.", "B": "Known unicasts are not flooded.", "C": "Switches never echo back out the ingress port.", "D": "Intra-VLAN frames do not go to the router."}, "Same Port -> Filter.", ["show mac address-table interface Gi0/1"], "Ingress == Egress -> Drop."),
        ("SINGLE_CHOICE", "A 24-port switch has 8 active ports in VLAN 10, 4 active ports in VLAN 20, and 12 down ports. A broadcast arrives on a VLAN 10 port. Out how many ports is it flooded?", [{"key": "A", "text": "7 ports"}, {"key": "B", "text": "8 ports"}, {"key": "C", "text": "11 ports"}, {"key": "D", "text": "23 ports"}], ["A"], obj_1_16, "8 active VLAN 10 ports minus 1 ingress port = 7 flooded ports.", "VLAN 20 and down ports never receive VLAN 10 flooded frames.", {"A": "Correct.", "B": "Forgot to subtract ingress port.", "C": "Included VLAN 20 ports.", "D": "Included down and VLAN 20 ports."}, "Active Same-VLAN - 1.", ["show vlan brief"], "8 - 1 = 7 ports."),
        ("SINGLE_CHOICE", "How does IGMP Snooping improve Layer 2 switch behavior?", [{"key": "A", "text": "Forwards multicast traffic only to ports with active group subscribers instead of flooding the entire VLAN"}, {"key": "B", "text": "Blocks all ARP broadcasts"}, {"key": "C", "text": "Increases dynamic MAC aging to 24 hours"}, {"key": "D", "text": "Enables CSMA/CD on Gigabit links"}], ["A"], obj_1_13, "IGMP snooping prunes multicast flooding to interested listener ports.", "Inspects IGMP Join/Leave reports between hosts and multicast routers.", {"A": "Correct.", "B": "ARP uses broadcast, not IGMP.", "C": "Unrelated to CAM aging.", "D": "Unrelated to duplex."}, "IGMP Snooping = Selective Multicast.", ["show ip igmp snooping"], "Prune Multicast Floods."),
        ("SINGLE_CHOICE", "What is the relationship between broadcast domains, VLANs, and IP subnets in standard network design?", [{"key": "A", "text": "1 Broadcast Domain = 1 VLAN = 1 IP Subnet"}, {"key": "B", "text": "1 Broadcast Domain = 1 Switch Port"}, {"key": "C", "text": "10 VLANs share 1 Broadcast Domain"}, {"key": "D", "text": "Routers extend Broadcast Domains across WANs"}], ["A"], obj_1_16, "Each VLAN is an isolated Layer 2 broadcast domain mapped to one IP subnet.", "Routers terminate broadcast domains at every Layer 3 interface.", {"A": "Correct.", "B": "1 switch port = 1 collision domain.", "C": "Each VLAN is a separate broadcast domain.", "D": "Routers stop broadcasts."}, "1 BD = 1 VLAN = 1 Subnet.", ["show vlan brief"], "BD = VLAN = Subnet."),
        ("MULTI_SELECT", "Select TWO true statements about collision domains and broadcast domains.", [{"key": "A", "text": "Every active port on a Layer 2 switch is an isolated collision domain"}, {"key": "B", "text": "Every routed interface on a Layer 3 router terminates a broadcast domain"}, {"key": "C", "text": "An Ethernet hub creates a separate collision domain per port"}, {"key": "D", "text": "Adding a second switch in VLAN 1 creates a second broadcast domain"}], ["A", "B"], obj_1_16, "Switch ports isolate collision domains; router interfaces isolate broadcast domains.", "Hubs merge collision domains; switches in the same VLAN extend one broadcast domain.", {"A": "Correct.", "B": "Correct.", "C": "Hubs share 1 collision domain.", "D": "Same-VLAN switches share 1 broadcast domain."}, "Switch = Collision Domain | Router = Broadcast Domain.", ["show interfaces status"], "Port = Collision | Router/VLAN = Broadcast."),
        ("SCENARIO_BASED", "A switch interface shows `a-half` duplex and thousands of `late collisions` and `CRC` errors while connected to a firewall hardcoded to `100 Full`. What is the root cause?", [{"key": "A", "text": "Duplex mismatch caused by one side hardcoding full-duplex while the other side uses auto-negotiation"}, {"key": "B", "text": "The firewall is sending IPv6 packets"}, {"key": "C", "text": "The switch CAM table is full"}, {"key": "D", "text": "OSPF neighbor adjacency flapped"}], ["A"], obj_1_14, "Hardcoded Full-Duplex + Auto-Negotiate produces a duplex mismatch.", "Auto-negotiation defaults to half-duplex when negotiation pulses are absent.", {"A": "Correct.", "B": "IPv6 does not cause L1 late collisions.", "C": "CAM exhaustion does not cause L1 duplex mismatches.", "D": "L3 routing does not cause L1 late collisions."}, "Duplex Mismatch = Late Collisions + CRC.", ["show interfaces counters errors"], "Match Auto/Auto or Full/Full."),
        ("SINGLE_CHOICE", "Why do Layer 2 loops cause catastrophic broadcast storms while Layer 3 routing loops eventually expire?", [{"key": "A", "text": "Ethernet frames have no TTL field, whereas IP headers have a TTL field that decrements per hop"}, {"key": "B", "text": "Switches transmit 1,000 times faster than routers"}, {"key": "C", "text": "Routers disable Ethernet frames"}, {"key": "D", "text": "Switches ignore FCS checksums on trunk ports"}], ["A"], obj_1_16, "Lack of a Layer 2 TTL field allows looped frames to circulate forever unless STP blocks redundant paths.", "IPv4 TTL / IPv6 Hop Limit drops looping L3 packets at 0.", {"A": "Correct.", "B": "Both use Gigabit/10G links.", "C": "Routers encapsulate packets in Ethernet frames.", "D": "Trunks check FCS normally."}, "No L2 TTL -> STP Mandatory.", ["show spanning-tree"], "No Ethernet TTL."),
        ("DRAG_DROP_MATCH", "Match the troubleshooting symptom to the layer/mechanism: 1) CRC errors & late collisions, 2) Broadcast storm across switches, 3) Unknown unicast flooding every 5 mins, 4) Cross-subnet ping fails with no gateway.", [{"key": "A", "text": "1=Duplex Mismatch; 2=Missing STP; 3=CAM 300s Aging vs 4h ARP; 4=Missing L3 Router"}, {"key": "B", "text": "1=Missing L3 Router; 2=Duplex Mismatch; 3=Missing STP; 4=CAM Aging"}, {"key": "C", "text": "1=Missing STP; 2=CAM Aging; 3=Duplex Mismatch; 4=Missing L3 Router"}, {"key": "D", "text": "1=CAM Aging; 2=Missing L3 Router; 3=Duplex Mismatch; 4=Missing STP"}], ["A"], obj_1_16, "1=Duplex Mismatch, 2=Missing STP, 3=CAM vs ARP timer mismatch, 4=Missing L3 Router.", "Accurate root-cause mapping across L1/L2/L3 boundaries.", {"A": "Correct.", "B": "Incorrect.", "C": "Incorrect.", "D": "Incorrect."}, "Symptom-to-cause match.", ["show interfaces counters errors", "show spanning-tree"], "L1/L2/L3 Diagnostics."),
        ("SINGLE_CHOICE", "When PC1 (`192.168.1.10/24`) sends a packet to `8.8.8.8` via default gateway R1 (`192.168.1.1`, MAC `0011.2233.4455`), what are the Ethernet header's Source and Destination MACs leaving PC1?", [{"key": "A", "text": "SrcMAC = PC1's MAC; DstMAC = 0011.2233.4455 (R1's LAN MAC)"}, {"key": "B", "text": "SrcMAC = PC1's MAC; DstMAC = 8.8.8.8's server MAC"}, {"key": "C", "text": "SrcMAC = 0011.2233.4455; DstMAC = FF:FF:FF:FF:FF:FF"}, {"key": "D", "text": "SrcMAC = PC1's MAC; DstMAC = FF:FF:FF:FF:FF:FF"}], ["A"], obj_1_15, "Off-subnet packets use the default gateway router's MAC as the local Layer 2 Destination MAC.", "IP addresses remain end-to-end (PC1 -> 8.8.8.8) while MAC addresses target the next-hop gateway.", {"A": "Correct.", "B": "Remote internet servers are beyond the local broadcast domain.", "C": "R1 is not the sender.", "D": "Data frames are unicast to R1."}, "Off-Subnet -> Gateway MAC.", ["show ip arp"], "DstMAC = Default Gateway."),
        ("SINGLE_CHOICE", "What happens when a switch receives a 48-byte frame or a frame failing the 32-bit CRC FCS check?", [{"key": "A", "text": "Silently discards the frame without forwarding or learning from it"}, {"key": "B", "text": "Pads it to 64 bytes and floods it"}, {"key": "C", "text": "Learns the Source MAC and drops the payload"}, {"key": "D", "text": "Sends an ARP error message"}], ["A"], obj_1_14, "Corrupted frames and runts (< 64B) are dropped immediately at ingress.", "Switches never learn Source MACs from corrupted frames.", {"A": "Correct.", "B": "Switches never forward corrupt frames.", "C": "Corrupt frames cannot be trusted for CAM learning.", "D": "ARP does not report FCS errors."}, "Bad FCS / Runt = Drop.", ["show interfaces counters errors"], "Drop Bad Frames."),
        ("MULTI_SELECT", "Select TWO valid hexadecimal notations for the exact same 48-bit MAC address.", [{"key": "A", "text": "001A.2B3C.4D5E"}, {"key": "B", "text": "00:1A:2B:3C:4D:5E"}, {"key": "C", "text": "001A.2B3C.4D5E.6F70"}, {"key": "D", "text": "192.168.1.10"}], ["A", "B"], obj_1_15, "Cisco IOS dotted triplets and colon-separated byte pairs both represent 12 hex digits (48 bits).", "Both formats encode the exact same 6 bytes.", {"A": "Correct.", "B": "Correct.", "C": "64 bits (16 hex digits).", "D": "IPv4 dotted-decimal."}, "Cisco vs IEEE hex formatting.", ["show mac address-table"], "12 Hex Digits = 48 Bits."),
        ("SINGLE_CHOICE", "What does a switch log when the same Source MAC address is seen rapidly alternating between port Gi0/2 and port Gi0/18?", [{"key": "A", "text": "MAC flapping notification (%SW_MATM-4-MACFLAP_NOTIF)"}, {"key": "B", "text": "OSPF adjacency full"}, {"key": "C", "text": "DHCP pool exhausted"}, {"key": "D", "text": "DNS timeout"}], ["A"], obj_1_15, "Rapidly seeing one Source MAC on two ports triggers a MAC flap warning.", "Indicates either a duplicate MAC conflict or an unblocked Layer 2 loop.", {"A": "Correct.", "B": "L3 routing log.", "C": "DHCP server log.", "D": "Application log."}, "MAC Flap = Duplicate MAC or L2 Loop.", ["show logging | include MACFLAP"], "MAC Flap Alert."),
        ("SINGLE_CHOICE", "A frame enters SW1 Gi0/1 from `0011.aaaa.1111` (already in CAM on Gi0/1 with 110s remaining on its aging timer). What happens to that CAM entry?", [{"key": "A", "text": "Its aging timer resets back to 300 seconds"}, {"key": "B", "text": "It expires in 110 seconds"}, {"key": "C", "text": "It is deleted immediately"}, {"key": "D", "text": "It becomes STATIC"}], ["A"], obj_1_13, "Any valid frame received from an already-learned Source MAC resets its aging countdown to 300s.", "Active hosts remain in the CAM table continuously.", {"A": "Correct.", "B": "Timer resets on traffic.", "C": "Deleted only after 300s of silence.", "D": "Remains DYNAMIC."}, "Traffic Resets Timer to 300s.", ["show mac address-table aging-time"], "Reset to 300s."),
        ("SCENARIO_BASED", "Capstone Topology: Small Office LAN (`10.50.1.0/24`, VLAN 10) has 10 Users (`PC1-PC5` on SW1 `Gi0/1-5`; `PC6-PC10` on SW2 `Gi0/1-5`), `Printer` (`10.50.1.20` on SW2 `Gi0/11`), `Server` (`10.50.1.30` on SW2 `Gi0/12`), `Router R1` (`10.50.1.1` on SW1 `Gi0/10`), and trunk `Gi0/24` linking SW1 and SW2. How many broadcast domains and collision domains exist?", [{"key": "A", "text": "1 broadcast domain and 14 collision domains"}, {"key": "B", "text": "2 broadcast domains and 13 collision domains"}, {"key": "C", "text": "14 broadcast domains and 1 collision domain"}, {"key": "D", "text": "1 broadcast domain and 13 collision domains"}], ["A"], obj_1_16, "Capstone Domain Count: 1 VLAN 10 = 1 broadcast domain; 10 PCs + 1 Printer + 1 Server + 1 Router link + 1 Inter-Switch Trunk = 14 collision domains.", "Every point-to-point physical link between switch ports and endpoints/routers forms 1 collision domain.", {"A": "Correct.", "B": "Only 1 VLAN/subnet exists.", "C": "Reversed definitions.", "D": "Forgot the inter-switch trunk Gi0/24."}, "Count all 14 links.", ["show cdp neighbors"], "Capstone: 1 BD | 14 CDs."),
        ("SCENARIO_BASED", "Capstone Step 1: With empty CAM tables on SW1 and SW2, `PC1` (`Gi0/1` on SW1) broadcasts an ARP Request for `Server` (`10.50.1.30` on SW2 `Gi0/12`). Which ports on SW1 and SW2 transmit this flooded frame?", [{"key": "A", "text": "SW1 floods out Gi0/2-5, Gi0/10 (R1), and Gi0/24 (SW2); SW2 floods out Gi0/1-5, Gi0/11 (Printer), and Gi0/12 (Server)"}, {"key": "B", "text": "SW1 sends it only to Gi0/24; SW2 sends it only to Gi0/12"}, {"key": "C", "text": "SW1 floods it back out Gi0/1 as well"}, {"key": "D", "text": "R1 forwards the ARP broadcast out its WAN interface"}], ["A"], obj_1_16, "Capstone Broadcast Propagation: Both switches flood out all active VLAN 10 ports except their respective ingress ports (Gi0/1 on SW1, Gi0/24 on SW2).", "Every active port in VLAN 10 receives the ARP broadcast except the ingress port on each switch.", {"A": "Correct.", "B": "Broadcasts flood all active VLAN ports, not a single port.", "C": "Ingress port Gi0/1 is excluded.", "D": "Routers terminate L2 broadcasts."}, "Capstone ARP Flood.", ["show vlan brief"], "Flood All Active VLAN 10 Ports - Ingress."),
        ("SCENARIO_BASED", "Capstone Step 2: Immediately after `PC1`'s ARP Request finishes flooding across SW1 and SW2 (before `Server` replies), what is recorded in SW1's and SW2's CAM tables?", [{"key": "A", "text": "SW1 maps PC1's MAC to Gi0/1; SW2 maps PC1's MAC to Gi0/24 (neither knows Server's MAC yet)"}, {"key": "B", "text": "Both switches already know both PC1's MAC and Server's MAC"}, {"key": "C", "text": "Both switches map PC1's MAC to Gi0/1"}, {"key": "D", "text": "Both switches store FF:FF:FF:FF:FF:FF in their CAM tables"}], ["A"], obj_1_13, "Capstone Ingress Learning: SW1 learned PC1 on Gi0/1; SW2 learned PC1 on its ingress trunk Gi0/24.", "Neither switch learns Server's MAC until Server transmits its ARP Reply.", {"A": "Correct.", "B": "Server has not transmitted yet.", "C": "SW2 saw PC1 arrive on Gi0/24, not Gi0/1.", "D": "Broadcast MACs are never stored in CAM."}, "Capstone CAM State After Request.", ["show mac address-table"], "SW1=Gi0/1 | SW2=Gi0/24."),
        ("SCENARIO_BASED", "Capstone Step 3: `Server` (`Gi0/12` on SW2) sends its unicast ARP Reply back to `PC1`. How do SW2 and SW1 process and forward this frame?", [{"key": "A", "text": "SW2 learns Server on Gi0/12 and forwards unicast out Gi0/24; SW1 learns Server on Gi0/24 and forwards unicast out Gi0/1 (zero flooding)"}, {"key": "B", "text": "Both switches flood the ARP Reply out all ports"}, {"key": "C", "text": "SW2 sends the ARP Reply to R1 first"}, {"key": "D", "text": "SW1 drops the reply because Server is on SW2"}], ["A"], obj_1_13, "Capstone Unicast Reply: Both switches already learned PC1's port in Step 1, so the ARP Reply is switched unicast end-to-end while learning Server's MAC.", "Zero flooding occurs on the reply path.", {"A": "Correct.", "B": "PC1's MAC is already in both CAM tables.", "C": "Intra-subnet traffic bypasses R1.", "D": "SW1 forwards via Gi0/1."}, "Capstone ARP Reply.", ["show mac address-table"], "Unicast Reply + Learn Server."),
        ("SCENARIO_BASED", "Capstone Step 4: `PC7` (`Gi0/2` on SW2) prints a 50-page report to `Printer` (`Gi0/11` on SW2). Does SW1 ever see the TCP print data frames?", [{"key": "A", "text": "No - SW2 switches the frames locally from Gi0/2 to Gi0/11 without sending them across trunk Gi0/24 to SW1"}, {"key": "B", "text": "Yes - all frames always travel to SW1 and R1"}, {"key": "C", "text": "Yes - SW2 floods every print frame over Gi0/24"}, {"key": "D", "text": "Only if Printer uses UDP"}], ["A"], obj_1_16, "Capstone Local Switch Isolation: Because both PC7 and Printer reside on SW2 and their MACs are known, SW2 forwards locally between Gi0/2 and Gi0/11.", "SW1 and R1 remain completely idle during local SW2-to-SW2 unicast transfers.", {"A": "Correct.", "B": "Local known unicast stays on SW2.", "C": "Known unicasts are not flooded.", "D": "Transport protocol does not change L2 CAM switching."}, "Capstone Local SW2 Switching.", ["show mac address-table"], "Local Switch = Trunk Idle."),
        ("SCENARIO_BASED", "Capstone Step 5: `PC3` (`Gi0/3` on SW1) opens a cloud SaaS web app (`203.0.113.50`). Which devices in the topology handle the outbound Ethernet frames?", [{"key": "A", "text": "PC3 -> SW1 (Gi0/3 to Gi0/10) -> Router R1 (SW2, Printer, and Server never see the frames)"}, {"key": "B", "text": "PC3 -> SW1 -> SW2 -> Server -> R1"}, {"key": "C", "text": "PC3 -> SW1 -> SW2 -> R1"}, {"key": "D", "text": "SW1 floods the HTTPS frames to all 10 users"}], ["A"], obj_1_16, "Capstone WAN Egress: PC3 addresses the frame to R1's MAC (`Gi0/10` on SW1); SW1 switches it directly to R1.", "SW2 and local servers are completely bypassed.", {"A": "Correct.", "B": "Local server is not a router.", "C": "R1 is attached to SW1 Gi0/10, not SW2.", "D": "Known unicast to R1 is not flooded."}, "Capstone WAN Path.", ["show ip route"], "PC3 -> SW1 -> R1."),
        ("SCENARIO_BASED", "Capstone Step 6: When `Router R1` forwards `PC3`'s packet from its LAN interface (`G0/0`) out its WAN Ethernet interface (`G0/1`), what happens to the Ethernet and IP headers?", [{"key": "A", "text": "R1 strips the LAN Ethernet header, decrements IPv4 TTL, and builds a new WAN Ethernet header with R1 G0/1 as Source MAC and ISP gateway as Destination MAC"}, {"key": "B", "text": "R1 keeps PC3's MAC as Source MAC on the WAN link"}, {"key": "C", "text": "R1 forwards the Layer 2 broadcast domain onto the ISP network"}, {"key": "D", "text": "R1 strips the IP header and forwards raw Ethernet frames"}], ["A"], obj_1_15, "Capstone L2/L3 Boundary: Routers rewrite Layer 2 MAC headers at every hop and terminate Layer 2 broadcast domains.", "MAC addresses have local link scope; IP addresses remain end-to-end.", {"A": "Correct.", "B": "Source MAC is rewritten to R1's egress interface.", "C": "Routers terminate broadcast domains.", "D": "Routers route based on the IP header."}, "Capstone L2 Rewrite at Router.", ["show ip interface G0/1"], "New Hop = New Src/Dst MAC."),
        ("MULTI_SELECT", "Capstone Step 7: Select TWO reasons why placing `Server` (`10.50.1.30`) on SW2 `Gi0/12` in the same VLAN 10 as `PC1-PC10` avoids routing overhead for internal file shares.", [{"key": "A", "text": "All 10 users communicate with Server directly at Layer 2 wire speed via switch ASICs"}, {"key": "B", "text": "Router R1's CPU and WAN links are completely bypassed for internal file transfers"}, {"key": "C", "text": "Server no longer needs an IPv4 address or MAC address"}, {"key": "D", "text": "Broadcast frames are automatically converted into encrypted tunnels"}], ["A", "B"], obj_1_16, "Capstone Architecture Benefit: Intra-VLAN file transfers run at full hardware ASIC speed without hairpinning through Router R1.", "Keeps north-south router bandwidth free for internet/WAN traffic.", {"A": "Correct.", "B": "Correct.", "C": "IP and MAC addresses are still required.", "D": "Switches do not build encrypted tunnels automatically."}, "Capstone Design Advantage.", ["show mac address-table"], "ASIC L2 Switching Bypasses Router."),
        ("SCENARIO_BASED", "Capstone Step 8: An intern plugs a rogue patch cable between `SW1 Gi0/20` and `SW2 Gi0/20` (both trunking VLAN 10) on switches where STP was mistakenly disabled. What happens immediately when `PC1` sends an ARP Request?", [{"key": "A", "text": "An infinite Layer 2 broadcast storm saturates both trunks and crashes switch CPUs within seconds"}, {"key": "B", "text": "The two trunks automatically bond into an EtherChannel"}, {"key": "C", "text": "Router R1 drops the duplicate Ethernet frames via IP TTL"}, {"key": "D", "text": "Only PC1 loses connectivity while other users are unaffected"}], ["A"], obj_1_16, "Capstone Failure Analysis: Two active parallel links without STP or EtherChannel create an infinite Layer 2 flooding loop.", "Every flooded broadcast circulates endlessly across Gi0/24 and Gi0/20.", {"A": "Correct.", "B": "EtherChannel requires explicit LACP/PAgP/static configuration.", "C": "L2 loops never decrement IP TTL.", "D": "The entire VLAN 10 broadcast domain collapses."}, "Capstone Loop Storm.", ["show spanning-tree"], "Parallel Links Without STP = Broadcast Storm."),
        ("SCENARIO_BASED", "Capstone Step 9: To isolate `Server` and `Printer` into `VLAN 20` (`10.50.2.0/24`) while keeping `PC1-PC10` in `VLAN 10` (`10.50.1.0/24`), what changes in the network's broadcast domains and traffic flow?", [{"key": "A", "text": "The network now has 2 broadcast domains, and PC-to-Server traffic must pass through Router R1 for inter-VLAN routing"}, {"key": "B", "text": "The network still has 1 broadcast domain and bypasses R1"}, {"key": "C", "text": "Collision domains drop from 14 to 2"}, {"key": "D", "text": "Switches block all traffic between SW1 and SW2 permanently"}], ["A"], obj_1_16, "Capstone Segmentation: Creating VLAN 20 splits the LAN into 2 broadcast domains and requires Layer 3 routing on R1 for cross-VLAN access.", "Enables firewall/ACL security enforcement between users and servers.", {"A": "Correct.", "B": "Different VLANs/subnets require L3 routing.", "C": "Collision domains remain per-link (14).", "D": "802.1Q trunks carry both VLAN 10 and VLAN 20."}, "Capstone VLAN Segmentation.", ["show vlan brief"], "2 VLANs = 2 Broadcast Domains + L3 Routing."),
        ("SINGLE_CHOICE", "Which Cisco IOS command verifies physical link status, VLAN assignment, duplex mode, and speed across all switch ports in one compact table?", [{"key": "A", "text": "show interfaces status"}, {"key": "B", "text": "show ip route"}, {"key": "C", "text": "show arp"}, {"key": "D", "text": "show running-config"}], ["A"], obj_1_1, "`show interfaces status` displays Port, Name, Status, Vlan, Duplex, Speed, and Type.", "Fastest single command for Layer 1/2 access switch port verification.", {"A": "Correct.", "B": "Displays Layer 3 routing table.", "C": "Displays Layer 3-to-2 ARP cache.", "D": "Displays config text, not live negotiated link status."}, "show interfaces status.", ["show interfaces status"], "Port + Status + VLAN + Duplex + Speed."),
        ("SCENARIO_BASED", "Capstone Summary: You verify `show mac address-table` on SW1 and SW2, `show interfaces status` (all full-duplex, 0 errors), and `show spanning-tree` (root bridge healthy, zero loops) across the 10-user LAN. What badge and readiness milestone does completing this section unlock?", [{"key": "A", "text": "Ethernet Explorer I badge (150 XP) and completion of CCNA Domain 1 Section 4 (1.1, 1.13-1.16)"}, {"key": "B", "text": "CCIE Security Lab certification"}, {"key": "C", "text": "BGP Autonomous System Operator"}, {"key": "D", "text": "Wireless RF Designer II"}], ["A"], obj_1_16, "Completes D1-S4 (Ethernet Fundamentals and LAN Switching Basics) with Ethernet Explorer I (150 XP).", "Ready to advance to IPv4 Addressing and Subnetting in Domain 1.", {"A": "Correct.", "B": "Incorrect.", "C": "Incorrect.", "D": "Incorrect."}, "Completes D1-S4 Capstone.", ["show mac address-table", "show interfaces status"], "Ethernet Explorer I (150 XP)."),
    ]

    for q_idx, qitem in enumerate(quiz_40, start=1):
        qtype, prompt, opts, ans, obj, core, why_r, dist, trap, cmds, mem_aid = qitem
        be = make_boson(
            obj.id,
            core,
            why_r,
            dist,
            trap,
            cmds,
            f"D1-S4 Quiz #{q_idx} | Obj {obj.objective_code} | {mem_aid} | Badge: Ethernet Explorer I | 150 XP.",
        )
        db.add(be)
        await db.flush()
        db.add(
            AcademyExamQuestion(
                exam_id=exam_s4.id,
                objective_id=obj.id,
                boson_explanation_id=be.id,
                question_type=qtype,
                prompt=prompt,
                exhibits_json=[
                    {
                        "section_id": "D1-S4",
                        "badge_reward": "Ethernet Explorer I",
                        "xp_reward": 150,
                        "passing_score_percent": 80,
                        "prerequisites": ["D1-S1", "D1-S2", "D1-S3"],
                        "capstone": "Small Office Ethernet LAN (10 Users, 2 Switches, 1 Router, Printer, Server)",
                    }
                ]
                if q_idx >= 29
                else [],
                options_json=opts,
                correct_answers_json=ans,
                points=round(100.0 / 40.0, 4),
                display_order=q_idx,
            )
        )

    await db.commit()
    return {
        "status": "seeded",
        "domain_id": str(domain.id),
        "domain_code": "DOMAIN_1",
        "section_id": "D1-S4",
        "objectives": ["1.1", "1.13", "1.14", "1.15", "1.16"],
        "lessons": len(lessons_spec),
        "diagrams": len(diagrams),
        "knowledge_checks": sum(len(x[8]) for x in lessons_spec),
        "flashcards": len(flashcards_data),
        "guided_labs": len(guided_labs),
        "troubleshooting_labs": len(tshoot_labs),
        "interview_questions": len(interview_qs),
        "cheat_sheets": len(cheat_sheets),
        "quiz_capstone_questions": len(quiz_40),
        "badge_reward": "Ethernet Explorer I",
        "xp_reward": 150,
    }


async def main() -> None:
    async with AsyncSessionLocal() as db:
        result = await seed_domain_1_section_4(db)
        print(result)


if __name__ == "__main__":
    asyncio.run(main())
