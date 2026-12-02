import uuid
from sqlalchemy import select
from app.db.session import AsyncSessionLocal
from app.models.domain import LabTemplate, LabCategory, DifficultyLevel

CURRICULUM_LABS = [
    {
        "slug": "ccna-itn-device-hardening-ssh",
        "title": "CCNA ITN Lab: Router Hardening, Console Security & SSHv2",
        "description": "Configure hostname, encrypted enable secret, local AAA user, 2048-bit RSA keys, secure console line, and SSH-only VTY access on R1.",
        "difficulty": DifficultyLevel.BEGINNER,
        "ttl_minutes": 60,
        "instructions_md": (
            "### CCNA ITN: Initial Router Hardening & SSHv2 (100 Pts)\n\n"
            "1. **Identity & Secret (35 pts):** On `R1`, set `hostname R1-HQ`, `enable secret cisco123`, and `service password-encryption`.\n"
            "2. **Domain & RSA Keys (35 pts):** Configure `ip domain-name cyberrange.africa`, `crypto key generate rsa modulus 2048`, and `ip ssh version 2`.\n"
            "3. **Local User & Save (30 pts):** Create `username netadmin privilege 15 secret Admin@2026`, configure `line vty 0 4` with `login local` and `transport input ssh`, then run `write memory`."
        ),
        "topology_spec": {
            "nodes": [
                {"id": "R1", "hostname": "R1-HQ", "role": "router", "x": 150, "y": 130},
                {"id": "PC1", "hostname": "ADMIN-PC", "role": "host", "x": 320, "y": 130},
            ],
            "links": [
                {"source_node": "R1", "source_if": "Gi0/0", "target_node": "PC1", "target_if": "eth0"},
            ],
        },
        "grading_rubric": [
            {"id": "c1", "node": "R1", "description": "Hostname R1-HQ & Enable Secret Configured", "cmd": "grep -q 'R1-HQ' /var/lib/netlab/R1/ios_state.json && grep -q 'cisco123' /var/lib/netlab/R1/ios_state.json && echo PASS", "expected": "PASS", "points": 35},
            {"id": "c2", "node": "R1", "description": "Domain Name & 2048-bit RSA Key Generated", "cmd": "grep -q 'cyberrange.africa' /var/lib/netlab/R1/ios_state.json && grep -q '2048' /var/lib/netlab/R1/ios_state.json && echo PASS", "expected": "PASS", "points": 35},
            {"id": "c3", "node": "R1", "description": "Local Admin User & Startup Config Saved", "cmd": "grep -q 'netadmin' /var/lib/netlab/R1/ios_state.json && test -f /var/lib/netlab/R1/startup_state.json && echo PASS", "expected": "PASS", "points": 30},
        ],
    },
    {
        "slug": "ccna-srwe-intervlan-roas",
        "title": "CCNA SRWE Lab: VLANs, 802.1Q Trunks & Router-on-a-Stick",
        "description": "Configure VLAN 10 and VLAN 20 on SW1, establish an 802.1Q trunk to R1, and route inter-VLAN traffic between PC1 and PC2.",
        "difficulty": DifficultyLevel.INTERMEDIATE,
        "ttl_minutes": 90,
        "instructions_md": (
            "### CCNA SRWE: VLANs, 802.1Q Trunks & Router-on-a-Stick (100 Pts)\n\n"
            "1. **SW1 VLANs & Ports (30 pts):** Create `vlan 10` and `vlan 20`. Assign `Gi0/2` to VLAN 10 (`switchport mode access`, `switchport access vlan 10`), `Gi0/3` to VLAN 20, and `Gi0/1` as `switchport mode trunk`.\n"
            "2. **R1 802.1Q Subinterfaces (40 pts):** On `R1`, bring `Gi0/0` up (`no shutdown`). Configure `Gi0/0.10` (`encapsulation dot1Q 10`, `ip address 192.168.10.1 255.255.255.0`) and `Gi0/0.20` (`encapsulation dot1Q 20`, `ip address 192.168.20.1 255.255.255.0`).\n"
            "3. **Ping Verification (30 pts):** Assign `192.168.10.10/24` on `PC1` (gw `192.168.10.1`) and `192.168.20.10/24` on `PC2` (gw `192.168.20.1`) and verify ping across VLANs."
        ),
        "topology_spec": {
            "nodes": [
                {"id": "R1", "hostname": "R1-GW", "role": "router", "x": 230, "y": 45},
                {"id": "SW1", "hostname": "SW1-ACCESS", "role": "switch", "x": 230, "y": 135},
                {"id": "PC1", "hostname": "PC1-VLAN10", "role": "host", "x": 110, "y": 215},
                {"id": "PC2", "hostname": "PC2-VLAN20", "role": "host", "x": 350, "y": 215},
            ],
            "links": [
                {"source_node": "R1", "source_if": "Gi0/0", "target_node": "SW1", "target_if": "Gi0/1"},
                {"source_node": "SW1", "source_if": "Gi0/2", "target_node": "PC1", "target_if": "eth0"},
                {"source_node": "SW1", "source_if": "Gi0/3", "target_node": "PC2", "target_if": "eth0"},
            ],
        },
        "grading_rubric": [
            {"id": "c1", "node": "SW1", "description": "SW1 VLAN 10 & 20 Active on Access Ports", "cmd": "bridge vlan show | grep -q 10 && bridge vlan show | grep -q 20 && echo PASS", "expected": "PASS", "points": 30},
            {"id": "c2", "node": "R1", "description": "R1 Subinterfaces Gi0/0.10 & Gi0/0.20 Configured", "cmd": "ip -4 addr show dev Gi0_0.10 | grep -q 192.168.10.1/24 && ip -4 addr show dev Gi0_0.20 | grep -q 192.168.20.1/24 && echo PASS", "expected": "PASS", "points": 40},
            {"id": "c3", "node": "PC1", "description": "Inter-VLAN Reachability PC1 -> PC2", "cmd": "ping -c 2 -W 1 192.168.20.10 >/dev/null && echo PASS", "expected": "PASS", "points": 30},
        ],
    },
    {
        "slug": "ccna-ensa-multi-router-ospf",
        "title": "CCNA ENSA Lab: 3-Router Single-Area OSPFv2 & Default Route",
        "description": "Configure point-to-point transit links, Loopback0 Router-IDs, and OSPFv2 Area 0 adjacencies across R1, R2, and R3.",
        "difficulty": DifficultyLevel.INTERMEDIATE,
        "ttl_minutes": 90,
        "instructions_md": (
            "### CCNA ENSA: Multi-Router Single-Area OSPFv2 (100 Pts)\n\n"
            "1. **Transit Links (30 pts):** Configure `R1 Gi0/0` (`10.0.12.1/30`) <-> `R2 Gi0/0` (`10.0.12.2/30`), and `R2 Gi0/1` (`10.0.23.1/30`) <-> `R3 Gi0/0` (`10.0.23.2/30`).\n"
            "2. **Loopbacks (30 pts):** Configure `Loopback0` on `R1` (`1.1.1.1/32`), `R2` (`2.2.2.2/32`), and `R3` (`3.3.3.3/32`).\n"
            "3. **OSPFv2 Area 0 (40 pts):** Enable `router ospf 1` on all three routers, set `ospf router-id`, advertise all networks in `area 0`, and verify FULL adjacencies."
        ),
        "topology_spec": {
            "nodes": [
                {"id": "R1", "hostname": "R1-BRANCH", "role": "router", "x": 80, "y": 130},
                {"id": "R2", "hostname": "R2-CORE", "role": "router", "x": 230, "y": 130},
                {"id": "R3", "hostname": "R3-HQ", "role": "router", "x": 380, "y": 130},
            ],
            "links": [
                {"source_node": "R1", "source_if": "Gi0/0", "target_node": "R2", "target_if": "Gi0/0"},
                {"source_node": "R2", "source_if": "Gi0/1", "target_node": "R3", "target_if": "Gi0/0"},
            ],
        },
        "grading_rubric": [
            {"id": "c1", "node": "R2", "description": "R2 Formed 2 FULL OSPF Neighbor Adjacencies", "cmd": "vtysh -N R2 -c 'show ip ospf neighbor' | grep -c Full | grep -q 2 && echo PASS", "expected": "PASS", "points": 40},
            {"id": "c2", "node": "R1", "description": "R1 Learned 3.3.3.3/32 via OSPF", "cmd": "vtysh -N R1 -c 'show ip route ospf' | grep -q 3.3.3.3/32 && echo PASS", "expected": "PASS", "points": 30},
            {"id": "c3", "node": "R1", "description": "End-to-End Ping from R1 to 3.3.3.3", "cmd": "ping -c 2 -W 1 3.3.3.3 >/dev/null && echo PASS", "expected": "PASS", "points": 30},
        ],
    },
    {
        "slug": "ccnp-encor-bgp-dual-isp",
        "title": "CCNP ENCOR Lab: Dual-ISP eBGP & Local-Preference Path Control",
        "description": "Establish eBGP peering from Enterprise AS 65001 to ISP-A (AS 65100) and ISP-B (AS 65200), and steer outbound traffic via Local Preference.",
        "difficulty": DifficultyLevel.ADVANCED,
        "ttl_minutes": 120,
        "instructions_md": (
            "### CCNP ENCOR: Dual-ISP eBGP & Path Attribute Manipulation (100 Pts)\n\n"
            "1. **Addressing (25 pts):** Configure `R1 Gi0/0` (`172.16.1.1/30`) <-> `ISP1 Gi0/0` (`172.16.1.2/30`), and `R1 Gi0/1` (`172.16.2.1/30`) <-> `ISP2 Gi0/0` (`172.16.2.2/30`).\n"
            "2. **eBGP Sessions (40 pts):** Peer `R1` (`AS 65001`) with `ISP1` (`AS 65100`) and `ISP2` (`AS 65200`), advertising `8.8.8.0/24` from both ISPs.\n"
            "3. **Local Preference (35 pts):** Apply a `route-map` setting `local-preference 200` on routes learned from `ISP2` (`172.16.2.2`)."
        ),
        "topology_spec": {
            "nodes": [
                {"id": "R1", "hostname": "ENT-EDGE-R1", "role": "router", "x": 110, "y": 130},
                {"id": "ISP1", "hostname": "ISP-A-AS65100", "role": "router", "x": 340, "y": 65},
                {"id": "ISP2", "hostname": "ISP-B-AS65200", "role": "router", "x": 340, "y": 195},
            ],
            "links": [
                {"source_node": "R1", "source_if": "Gi0/0", "target_node": "ISP1", "target_if": "Gi0/0"},
                {"source_node": "R1", "source_if": "Gi0/1", "target_node": "ISP2", "target_if": "Gi0/0"},
            ],
        },
        "grading_rubric": [
            {"id": "c1", "node": "R1", "description": "R1 Established eBGP Sessions with Both ISPs", "cmd": "vtysh -N R1 -c 'show bgp summary' | grep -E '172.16.1.2|172.16.2.2' | wc -l | grep -q 2 && echo PASS", "expected": "PASS", "points": 50},
            {"id": "c2", "node": "R1", "description": "Local-Preference 200 Selects ISP-B as Best Path", "cmd": "vtysh -N R1 -c 'show ip bgp 8.8.8.0/24' | grep -q 'localpref 200' && echo PASS", "expected": "PASS", "points": 50},
        ],
    },
    {
        "slug": "ccnp-enarsi-vrf-lite-redistribution",
        "title": "CCNP ENARSI Lab: VRF-Lite Customer Isolation & Route Redistribution",
        "description": "Isolate Customer-A and Customer-B routing domains on PE1 using VRF-Lite with overlapping IPv4 subnets.",
        "difficulty": DifficultyLevel.ADVANCED,
        "ttl_minutes": 120,
        "instructions_md": (
            "### CCNP ENARSI: VRF-Lite Multi-Tenant Separation (100 Pts)\n\n"
            "1. **VRF Definitions (40 pts):** On `PE1`, define `vrf definition CUST_A` and `vrf definition CUST_B`.\n"
            "2. **VRF Interfaces (30 pts):** Assign `Gi0/0` to `vrf forwarding CUST_A` (`10.10.1.1/24`) and `Gi0/1` to `vrf forwarding CUST_B` (`10.10.1.1/24`).\n"
            "3. **Verify Isolation (30 pts):** Configure `CE1` (`10.10.1.2/24`) and `CE2` (`10.10.1.2/24`) and verify overlapping subnet isolation."
        ),
        "topology_spec": {
            "nodes": [
                {"id": "PE1", "hostname": "PE1-AGG", "role": "router", "x": 110, "y": 130},
                {"id": "CE1", "hostname": "CE1-CUST-A", "role": "router", "x": 340, "y": 65},
                {"id": "CE2", "hostname": "CE2-CUST-B", "role": "router", "x": 340, "y": 195},
            ],
            "links": [
                {"source_node": "PE1", "source_if": "Gi0/0", "target_node": "CE1", "target_if": "Gi0/0"},
                {"source_node": "PE1", "source_if": "Gi0/1", "target_node": "CE2", "target_if": "Gi0/0"},
            ],
        },
        "grading_rubric": [
            {"id": "c1", "node": "PE1", "description": "VRFs CUST_A & CUST_B Active in Kernel", "cmd": "ip vrf show | grep -q CUST_A && ip vrf show | grep -q CUST_B && echo PASS", "expected": "PASS", "points": 50},
            {"id": "c2", "node": "PE1", "description": "Overlapping 10.10.1.1/24 Assigned Independently", "cmd": "ip -4 addr show dev Gi0_0 | grep -q 10.10.1.1/24 && ip -4 addr show dev Gi0_1 | grep -q 10.10.1.1/24 && echo PASS", "expected": "PASS", "points": 50},
        ],
    },
]

async def seed_curriculum_labs():
    async with AsyncSessionLocal() as db:
        for item in CURRICULUM_LABS:
            exists = (await db.execute(select(LabTemplate).where(LabTemplate.slug == item["slug"]))).scalar_one_or_none()
            if not exists:
                db.add(LabTemplate(
                    id=uuid.uuid4(),
                    category=LabCategory.NETWORKING,
                    docker_image="cyberrange/netlab-engine:latest",
                    max_points=100,
                    network_isolated=True,
                    **item,
                ))
        await db.commit()
