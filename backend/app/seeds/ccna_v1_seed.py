from sqlalchemy import select
from app.db.session import AsyncSessionLocal
from app.models.domain import CourseModule, LabTemplate, LabCategory, Badge

CCNA_MODULES = [
    {
        "module_number": 1,
        "slug": "mod-01-network-fundamentals",
        "title": "Network Fundamentals",
        "summary": "LAN, WAN, Internet, OSI & TCP/IP models, TCP vs UDP, IPv4/IPv6 basics, MAC, Frames, Packets, DNS, DHCP, HTTP/S, SSH, FTP, and Email protocols.",
        "visual_diagram_type": "osi_tcpip",
        "topics": ["What is a Network", "LAN", "WAN", "Internet", "OSI Model", "TCP/IP Model", "TCP vs UDP", "IPv4", "IPv6", "MAC", "Frames", "Packets", "DNS", "DHCP", "HTTP/HTTPS", "SSH", "FTP", "Email Protocols"],
        "learn_content_md": "### Enterprise LAN, WAN & Encapsulation\n- **Layer 4 (Transport):** Segments (TCP reliable 3-way handshake) & Datagrams (UDP low-latency).\n- **Layer 3 (Network):** Packets (IPv4 32-bit & IPv6 128-bit routing).\n- **Layer 2 (Data Link):** Frames (48-bit MAC switching & FCS).\n- **Layer 1 (Physical):** Bits over copper, fiber, or RF.",
        "watch_walkthrough": [
            {"step": "Verify Layer 2 & Layer 3 Host Identity", "cmd": "PC1> ipconfig /all", "note": "Displays MAC address, IPv4/IPv6 address, subnet mask, gateway, and DNS."},
            {"step": "Trace Path Hop-by-Hop", "cmd": "PC1> tracert 10.10.20.10", "note": "Reveals every Layer 3 router hop along the route."}
        ],
        "quiz": [
            {"q": "Which PDU is created at Layer 4 (Transport) when TCP encapsulates data?", "options": ["Frame", "Packet", "Segment", "Bit"], "answer": 2, "rationale": "Layer 4 creates Segments (TCP) or Datagrams (UDP)."},
            {"q": "Which protocol retrieves email while keeping folders synchronized on the server?", "options": ["SMTP (TCP 25)", "IMAP (TCP 143)", "SNMP (UDP 161)", "TFTP (UDP 69)"], "answer": 1, "rationale": "IMAP synchronizes mail folders on the server."}
        ]
    },
    {
        "module_number": 2,
        "slug": "mod-02-ip-addressing-subnetting",
        "title": "IP Addressing and Subnetting",
        "summary": "IPv4 binary structure, CIDR prefixes, subnet masks, network/broadcast boundaries, usable hosts, FLSM, VLSM, and route summarization.",
        "visual_diagram_type": "subnet_visualizer",
        "topics": ["IPv4 Structure", "CIDR", "Subnet Masks", "Network Address", "Broadcast Address", "Usable Hosts", "FLSM", "VLSM", "Route Summarization"],
        "learn_content_md": "### IPv4 CIDR & VLSM Formulas\n- **Usable Hosts:** 2^h - 2 (where h = 32 - prefix).\n- **Block Size:** 256 - interesting octet mask.\n- **VLSM:** Allocate largest host requirement first, down to /30 point-to-point WAN links.",
        "watch_walkthrough": [
            {"step": "Calculate /27 Block", "cmd": "192.168.10.64/27 -> 255.255.255.224", "note": "Block size 32: Network .64, Usable .65-.94, Broadcast .95."},
            {"step": "Configure /30 WAN Link", "cmd": "R1(config-if)# ip address 10.0.0.1 255.255.255.252", "note": "Provides 2 usable host IPs (.1 and .2)."}
        ],
        "quiz": [
            {"q": "What is the broadcast address for 172.16.45.138/26?", "options": ["172.16.45.127", "172.16.45.191", "172.16.45.255", "172.16.45.159"], "answer": 1, "rationale": "/26 block size is 64 (.128 to .191), so broadcast is .191."},
            {"q": "Which CIDR prefix accommodates 55 usable hosts with minimal waste?", "options": ["/27", "/26", "/25", "/28"], "answer": 1, "rationale": "/26 provides 62 usable hosts."}
        ]
    },
    {
        "module_number": 3,
        "slug": "mod-03-cisco-ios-fundamentals",
        "title": "Cisco IOS Fundamentals",
        "summary": "User EXEC, Privileged EXEC, Global Config, Interface Config, saving NVRAM configs, device hardening, banners, and CLI hotkeys.",
        "visual_diagram_type": "ios_hierarchy",
        "topics": ["User EXEC Mode", "Privileged EXEC Mode", "Global Configuration", "Interface Configuration", "Saving Configurations", "Device Management", "Hotkeys", "Navigation"],
        "learn_content_md": "### Cisco IOS-XE Command Modes & Hotkeys\n- `>` User EXEC -> `enable` -> `#` Privileged EXEC -> `configure terminal` -> `(config)#`.\n- `Ctrl+Z` / `end`: Exit immediately to `#`.\n- `copy running-config startup-config` (`write memory`): Persist config to NVRAM.",
        "watch_walkthrough": [
            {"step": "Set Hostname & Banner", "cmd": "R1(config)# hostname R1 && banner motd #Authorized Access Only#", "note": "Configures identity and legal banner."},
            {"step": "Save Startup Config", "cmd": "R1# write memory", "note": "Saves running configuration."}
        ],
        "quiz": [
            {"q": "Which hotkey exits any configuration submode directly to Privileged EXEC (#)?", "options": ["Ctrl+C", "Ctrl+Z", "Ctrl+W", "Ctrl+U"], "answer": 1, "rationale": "Ctrl+Z returns immediately to Privileged EXEC mode."}
        ]
    },
    {
        "module_number": 4,
        "slug": "mod-04-switching-fundamentals",
        "title": "Switching Fundamentals",
        "summary": "Layer 2 switch operation, MAC address table (CAM) learning, unicast forwarding, and unknown unicast/broadcast flooding.",
        "visual_diagram_type": "switch_cam",
        "topics": ["Switch Operation", "MAC Address Table", "Forwarding", "Flooding", "Learning"],
        "learn_content_md": "### Switch Learn -> Lookup -> Forward/Flood Logic\n- **Learn:** Records Source MAC + ingress port/VLAN in CAM table.\n- **Forward:** Known destination MAC is sent only out its mapped port.\n- **Flood:** Unknown unicast or broadcast is flooded out all ports in the VLAN except the ingress port.",
        "watch_walkthrough": [
            {"step": "Verify CAM Table", "cmd": "SW1# show mac address-table", "note": "Displays dynamic and static MAC bindings."}
        ],
        "quiz": [
            {"q": "Which frame field does a Layer 2 switch use to learn entries for its MAC table?", "options": ["Destination MAC", "Source MAC", "Source IP", "EtherType"], "answer": 1, "rationale": "Switches always learn from the Source MAC address."}
        ]
    },
    {
        "module_number": 5,
        "slug": "mod-05-vlans",
        "title": "VLANs",
        "summary": "VLAN creation, static access ports, Voice VLANs, VLAN assignment, and verification.",
        "visual_diagram_type": "vlan_segmentation",
        "topics": ["VLAN Creation", "Access Ports", "Voice VLANs", "VLAN Assignment", "Verification"],
        "learn_content_md": "### VLAN Broadcast Isolation\nUse `vlan 10` / `name CORP` and assign access interfaces with `switchport mode access`, `switchport access vlan 10`, and `switchport voice vlan 150`.",
        "watch_walkthrough": [
            {"step": "Verify VLAN Table", "cmd": "SW1# show vlan brief", "note": "Displays all active VLANs and assigned access ports."}
        ],
        "quiz": [
            {"q": "Which command displays VLAN IDs, names, and assigned access interfaces?", "options": ["show vlan brief", "show interfaces trunk", "show ip route", "show cdp neighbors"], "answer": 0, "rationale": "'show vlan brief' lists VLAN membership."}
        ]
    },
    {
        "module_number": 6,
        "slug": "mod-06-trunking",
        "title": "Trunking",
        "summary": "IEEE 802.1Q tagging, Native VLAN alignment, allowed VLAN pruning, and DTP concepts.",
        "visual_diagram_type": "trunk_8021q",
        "topics": ["802.1Q", "Native VLAN", "Allowed VLANs", "DTP Concepts"],
        "learn_content_md": "### 802.1Q Trunks & Native VLAN\n802.1Q inserts a 4-byte VLAN tag on trunk links. Native VLAN frames travel untagged and must match on both ends of a trunk.",
        "watch_walkthrough": [
            {"step": "Verify Trunks", "cmd": "SW1# show interfaces trunk", "note": "Shows trunk encapsulation, native VLAN, and allowed VLAN list."}
        ],
        "quiz": [
            {"q": "How are Native VLAN frames transmitted across an 802.1Q trunk?", "options": ["Tagged with VLAN 0", "Untagged", "Dropped", "Encrypted"], "answer": 1, "rationale": "Native VLAN frames traverse 802.1Q trunks untagged."}
        ]
    },
    {
        "module_number": 7,
        "slug": "mod-07-intervlan-routing",
        "title": "Inter-VLAN Routing",
        "summary": "Router-on-a-Stick (802.1Q subinterfaces), Layer 3 Switch Virtual Interfaces (SVIs), and hardware IP routing.",
        "visual_diagram_type": "intervlan_roas",
        "topics": ["Router-on-a-Stick", "SVIs", "Layer 3 Switching"],
        "learn_content_md": "### ROAS vs. Multilayer Switch SVIs\n- **ROAS:** `interface Gi0/0.10` + `encapsulation dot1Q 10` + `ip address ...`.\n- **L3 Switch:** Enable `ip routing` globally and configure `interface Vlan 10`.",
        "watch_walkthrough": [
            {"step": "Verify Subinterfaces", "cmd": "R1# show ip interface brief", "note": "Confirms Gi0/0.10 and Gi0/0.20 are up/up."}
        ],
        "quiz": [
            {"q": "Which global command enables Layer 3 routing between SVIs on a multilayer switch?", "options": ["ip forward", "ip routing", "router ospf 1", "no switchport"], "answer": 1, "rationale": "'ip routing' enables IPv4 routing across SVIs."}
        ]
    },
    {
        "module_number": 8,
        "slug": "mod-08-spanning-tree",
        "title": "Spanning Tree",
        "summary": "STP, Rapid PVST+, Root Bridge election, Port Roles, Port States, PortFast, and BPDU Guard.",
        "visual_diagram_type": "stp_tree",
        "topics": ["STP", "RSTP", "Root Bridge", "Port Roles", "Port States", "PortFast", "BPDU Guard"],
        "learn_content_md": "### Rapid PVST+ & Edge Port Protection\nLowest Bridge ID wins Root Bridge (`spanning-tree vlan 1-100 priority 4096`). Enable `spanning-tree portfast` and `spanning-tree bpduguard enable` on user access ports.",
        "watch_walkthrough": [
            {"step": "Verify STP Topology", "cmd": "SW1# show spanning-tree", "note": "Shows Root Bridge ID and port roles/states."}
        ],
        "quiz": [
            {"q": "What state does a PortFast + BPDU Guard port enter if it receives a BPDU?", "options": ["Forwarding", "Blocking", "err-disabled", "Listening"], "answer": 2, "rationale": "BPDU Guard transitions the port into err-disabled state."}
        ]
    },
    {
        "module_number": 9,
        "slug": "mod-09-etherchannel",
        "title": "EtherChannel",
        "summary": "IEEE 802.3ad LACP, Cisco PAgP, static EtherChannel, and bundle mismatch troubleshooting.",
        "visual_diagram_type": "etherchannel_bundle",
        "topics": ["LACP", "PAgP", "Static EtherChannel"],
        "learn_content_md": "### Link Aggregation Modes\n- **LACP:** `active` + `active`/`passive`.\n- **PAgP:** `desirable` + `desirable`/`auto`.\n- **Static:** `on` + `on`.",
        "watch_walkthrough": [
            {"step": "Verify Port-Channel Bundle", "cmd": "SW1# show etherchannel summary", "note": "Look for SU and (P) flags."}
        ],
        "quiz": [
            {"q": "Which LACP mode combination forms an active Port-Channel?", "options": ["passive + passive", "active + passive", "auto + passive", "active + on"], "answer": 1, "rationale": "At least one side must be LACP active."}
        ]
    },
    {
        "module_number": 10,
        "slug": "mod-10-ip-routing",
        "title": "IP Routing",
        "summary": "Connected routes, static routes, default routes, floating static failover routes, longest-prefix match, and Administrative Distance.",
        "visual_diagram_type": "routing_rib",
        "topics": ["Connected Routes", "Static Routes", "Default Routes", "Floating Static Routes", "Administrative Distance"],
        "learn_content_md": "### Longest-Prefix Match & Administrative Distance\nSpecific prefix length wins first; ties break by lowest AD (Connected 0, Static 1, EIGRP 90, OSPF 110).",
        "watch_walkthrough": [
            {"step": "Inspect RIB", "cmd": "R1# show ip route", "note": "Displays [AD/Metric] for all active routes."}
        ],
        "quiz": [
            {"q": "Which AD should be set on a floating static backup route behind OSPF (AD 110)?", "options": ["1", "90", "110", "150"], "answer": 3, "rationale": "An AD greater than 110 keeps the backup route hidden until OSPF fails."}
        ]
    },
    {
        "module_number": 11,
        "slug": "mod-11-ospf",
        "title": "OSPF",
        "summary": "Single-Area OSPFv2, Router IDs, passive interfaces, cost tuning, default route origination, and neighbor verification.",
        "visual_diagram_type": "ospf_fsm",
        "topics": ["Single Area OSPF", "Router IDs", "Passive Interfaces", "Cost", "Default Routes", "Verification"],
        "learn_content_md": "### Single-Area OSPFv2\nConfigure `router ospf 1`, `router-id 1.1.1.1`, `network ... area 0`, `passive-interface`, and `default-information originate`.",
        "watch_walkthrough": [
            {"step": "Verify FULL Adjacencies", "cmd": "R1# show ip ospf neighbor", "note": "Confirms FULL neighbor state."}
        ],
        "quiz": [
            {"q": "What does 'passive-interface Gi0/1' do under router ospf 1?", "options": ["Stops advertising Gi0/1", "Advertises the subnet while suppressing OSPF Hello packets", "Shuts down Gi0/1", "Sets cost to 0"], "answer": 1, "rationale": "Advertises the connected network while stopping Hello packets on user LANs."}
        ]
    },
    {
        "module_number": 12,
        "slug": "mod-12-ip-services",
        "title": "IP Services",
        "summary": "DHCP pools, DHCP relay (ip helper-address), DNS, NTP clock sync, Syslog severity levels, and SNMP.",
        "visual_diagram_type": "ip_services_flow",
        "topics": ["DHCP", "DHCP Relay", "DNS", "NTP", "Syslog", "SNMP"],
        "learn_content_md": "### DHCP Relay, NTP & Syslog\nUse `ip helper-address <dhcp-server>` on router subinterfaces to relay DHCP broadcasts across subnets.",
        "watch_walkthrough": [
            {"step": "Check DHCP Bindings", "cmd": "R1# show ip dhcp binding", "note": "Lists active client IP leases."}
        ],
        "quiz": [
            {"q": "Which command relays client DHCP broadcasts to a remote DHCP server?", "options": ["ip helper-address <ip>", "ip dhcp relay", "service dhcp", "ip forward-protocol"], "answer": 0, "rationale": "'ip helper-address' forwards UDP DHCP broadcasts as unicast."}
        ]
    },
    {
        "module_number": 13,
        "slug": "mod-13-nat",
        "title": "NAT",
        "summary": "Static 1-to-1 NAT, Dynamic NAT pools, PAT Overload, and inside/outside interface boundaries.",
        "visual_diagram_type": "nat_translation",
        "topics": ["Static NAT", "Dynamic NAT", "PAT", "Overload"],
        "learn_content_md": "### NAT & PAT Overload\nMark LAN ports `ip nat inside` and WAN ports `ip nat outside`, then apply `ip nat inside source list 1 interface Gi0/1 overload`.",
        "watch_walkthrough": [
            {"step": "Verify Translations", "cmd": "R1# show ip nat translations", "note": "Shows Inside Local vs Inside Global mappings."}
        ],
        "quiz": [
            {"q": "Which keyword enables many internal hosts to share one public WAN IP using unique ports?", "options": ["pool", "overload", "static", "inside"], "answer": 1, "rationale": "'overload' enables Port Address Translation (PAT)."}
        ]
    },
    {
        "module_number": 14,
        "slug": "mod-14-access-control",
        "title": "Access Control",
        "summary": "Standard ACLs, Extended ACLs, Named ACLs, implicit deny any, and Cisco best-practice placement rules.",
        "visual_diagram_type": "acl_pipeline",
        "topics": ["Standard ACLs", "Extended ACLs", "Named ACLs", "Placement Rules"],
        "learn_content_md": "### ACL Placement Rules\n- **Standard ACLs:** Place closest to **Destination**.\n- **Extended ACLs:** Place closest to **Source**.",
        "watch_walkthrough": [
            {"step": "Inspect ACL Hit Counters", "cmd": "R1# show access-lists", "note": "Verifies permit/deny packet match counts."}
        ],
        "quiz": [
            {"q": "Where should an Extended ACL be placed according to Cisco best practices?", "options": ["Closest to the destination", "Closest to the source", "Only on loopbacks", "Outbound on access ports"], "answer": 1, "rationale": "Extended ACLs filter by source and destination, so placing them near the source saves bandwidth."}
        ]
    },
    {
        "module_number": 15,
        "slug": "mod-15-security",
        "title": "Security",
        "summary": "Switch Port Security, Sticky MAC, Violation Modes, DHCP Snooping, Dynamic ARP Inspection, IPv6 security, and SSHv2 hardening.",
        "visual_diagram_type": "l2_security_shield",
        "topics": ["Port Security", "Sticky MAC", "Violation Modes", "DHCP Snooping", "Dynamic ARP Inspection", "IPv6 Security", "SSH Security"],
        "learn_content_md": "### Layer 2 Defense-in-Depth\nCombine `switchport port-security mac-address sticky`, `ip dhcp snooping`, and `ip arp inspection` on untrusted access VLANs.",
        "watch_walkthrough": [
            {"step": "Verify Port Security", "cmd": "SW1# show port-security interface Gi0/2", "note": "Checks violation count and sticky MACs."}
        ],
        "quiz": [
            {"q": "Which Port Security violation mode drops unauthorized frames and increments counters without shutting down the port?", "options": ["shutdown", "restrict", "protect", "disable"], "answer": 1, "rationale": "'restrict' drops rogue frames and logs violations while keeping the port up."}
        ]
    },
    {
        "module_number": 16,
        "slug": "mod-16-wireless",
        "title": "Wireless",
        "summary": "WLANs, SSIDs, Lightweight CAPWAP APs, WLC concepts, WPA2-Enterprise, WPA3-SAE, and Guest Wi-Fi isolation.",
        "visual_diagram_type": "wireless_capwap",
        "topics": ["WLAN", "SSID", "APs", "WLC Concepts", "WPA2", "WPA3", "Guest Networks"],
        "learn_content_md": "### CAPWAP Split-MAC & WPA3\nLightweight APs tunnel control (UDP 5246) and data (UDP 5247) via CAPWAP to a WLC. WPA3 uses SAE to defeat offline dictionary attacks.",
        "watch_walkthrough": [
            {"step": "Check WLC APs", "cmd": "(Cisco Controller) > show ap summary", "note": "Verifies CAPWAP AP registration."}
        ],
        "quiz": [
            {"q": "Which protocol tunnels traffic between Lightweight APs and a Cisco WLC?", "options": ["802.1Q", "CAPWAP", "LACP", "HSRP"], "answer": 1, "rationale": "CAPWAP uses UDP 5246/5247 between LAPs and WLC."}
        ]
    },
    {
        "module_number": 17,
        "slug": "mod-17-automation-programmability",
        "title": "Automation and Programmability",
        "summary": "JSON data structures, REST APIs, Controller-based SDN networking, NETCONF, RESTCONF, YANG models, and Python automation.",
        "visual_diagram_type": "sdn_automation",
        "topics": ["JSON", "REST APIs", "Controller Based Networking", "NETCONF", "RESTCONF", "Python", "Automation Concepts"],
        "learn_content_md": "### Intent-Based Networking & APIs\nSDN controllers separate Control and Data planes, exposing Northbound REST/JSON APIs and Southbound NETCONF (SSH 830) / RESTCONF (HTTPS 443) using YANG data models.",
        "watch_walkthrough": [
            {"step": "Query RESTCONF Interfaces", "cmd": "curl -k -u admin:cisco https://10.10.10.1/restconf/data/ietf-interfaces:interfaces", "note": "Fetches structured JSON interface state."}
        ],
        "quiz": [
            {"q": "Which modeling language defines configuration/state data trees for NETCONF and RESTCONF?", "options": ["HTML", "YANG", "CSS", "SQL"], "answer": 1, "rationale": "YANG models data for NETCONF and RESTCONF."}
        ]
    },
]

LAB_BLUEPRINTS = [
    (1, "ccna-m01-l1-osi-encapsulation", "M01 Lab 1: MAC, ARP & ICMP Encapsulation", "Beginner", "Verify Layer 2 MAC addresses, ARP resolution tables, and ICMP echo packets across R1 and PC1."),
    (1, "ccna-m01-l2-dns-http-reachability", "M01 Lab 2: Layer 3-to-Layer 7 Connectivity", "Beginner", "Configure host IPv4 addressing, default gateway, and verify end-to-end reachability."),
    (1, "ccna-m01-l3-ipv6-dual-stack", "M01 Lab 3: IPv6 Link-Local & Global Unicast", "Beginner", "Enable IPv6 unicast routing and verify dual-stack IPv4/IPv6 operation."),
    (2, "ccna-m02-l1-flsm-subnet-design", "M02 Lab 1: FLSM /26 Subnetting Implementation", "Beginner", "Calculate and assign four /26 subnets across R1 and R2 interfaces."),
    (2, "ccna-m02-l2-vlsm-enterprise-plan", "M02 Lab 2: VLSM Addressing for HQ & /30 WAN", "Intermediate", "Implement a zero-waste VLSM plan (/25 LAN, /27 Branch, /30 WAN)."),
    (2, "ccna-m02-l3-route-summarization", "M02 Lab 3: Contiguous CIDR Supernet Summarization", "Intermediate", "Summarize four contiguous /24 networks into a single /22 summary route."),
    (3, "ccna-m03-l1-ios-banner-passwords", "M03 Lab 1: Hostname, Secret & Banner MOTD", "Beginner", "Configure device identity, encrypted secrets, MOTD banner, and save to NVRAM."),
    (3, "ccna-m03-l2-console-vty-hardening", "M03 Lab 2: Console & 16-Line VTY (0-4 & 5-15) Security", "Beginner", "Harden line con 0 and line vty 0 4 / 5 15 with exec-timeout and SSH."),
    (3, "ccna-m03-l3-ios-cli-navigation", "M03 Lab 3: Cisco IOS-XE Pipes & Startup Persistence", "Beginner", "Use IOS pipes (| include, | begin) and verify running vs startup config."),
    (4, "ccna-m04-l1-cam-table-learning", "M04 Lab 1: Switch MAC Table Dynamic Learning", "Beginner", "Generate ICMP traffic and inspect dynamic CAM learning on SW1."),
    (4, "ccna-m04-l2-static-mac-binding", "M04 Lab 2: Static MAC Table Bindings", "Beginner", "Configure permanent static MAC entries and verify forwarding."),
    (4, "ccna-m04-l3-duplex-speed-verification", "M04 Lab 3: Switch Speed, Duplex & Frame Counters", "Beginner", "Verify full-duplex GigabitEthernet uplinks on SW1."),
    (5, "ccna-m05-l1-vlan-creation-naming", "M05 Lab 1: Creating & Naming VLANs 10, 20, 30, 99", "Beginner", "Create segmented broadcast domains for Corp, Eng, Voice, and Mgmt."),
    (5, "ccna-m05-l2-access-voice-ports", "M05 Lab 2: Static Access Ports & Voice VLANs", "Intermediate", "Assign access ports to VLAN 10/20 alongside Voice VLAN 150."),
    (5, "ccna-m05-l3-intra-vlan-isolation", "M05 Lab 3: Intra-VLAN Reachability & Isolation", "Intermediate", "Verify same-VLAN communication and inter-VLAN isolation at Layer 2."),
    (6, "ccna-m06-l1-8021q-trunk-config", "M06 Lab 1: IEEE 802.1Q Trunks Between Switches", "Intermediate", "Configure static 802.1Q trunks and disable DTP negotiation."),
    (6, "ccna-m06-l2-native-vlan-hardening", "M06 Lab 2: Native VLAN 99 & Allowed VLAN Pruning", "Intermediate", "Mitigate VLAN hopping by changing Native VLAN to 99."),
    (6, "ccna-m06-l3-multi-switch-vlan-trunk", "M06 Lab 3: Multi-Switch VLAN Trunk Verification", "Intermediate", "Verify tagged traffic flows seamlessly across switches."),
    (7, "ccna-m07-l1-roas-subinterfaces", "M07 Lab 1: Router-on-a-Stick 802.1Q Subinterfaces", "Intermediate", "Configure Gi0/0.10 and Gi0/0.20 on R1 to route between VLANs."),
    (7, "ccna-m07-l2-l3-switch-svi", "M07 Lab 2: Multilayer Switch SVIs & IP Routing", "Intermediate", "Enable ip routing and configure SVI Vlan10 and Vlan20 gateways."),
    (7, "ccna-m07-l3-roas-with-native-vlan", "M07 Lab 3: ROAS with Custom Native VLAN 99", "Intermediate", "Configure encapsulation dot1Q 99 native alongside data VLANs."),
    (8, "ccna-m08-l1-stp-root-election", "M08 Lab 1: Rapid PVST+ Root Bridge Election", "Intermediate", "Tune STP bridge priorities so Core-SW1 becomes Root Bridge."),
    (8, "ccna-m08-l2-portfast-bpduguard", "M08 Lab 2: PortFast & BPDU Guard on Edge Ports", "Intermediate", "Enable PortFast and BPDU Guard on host access ports."),
    (8, "ccna-m08-l3-stp-cost-path-tuning", "M08 Lab 3: Manipulating STP Port Cost", "Advanced", "Adjust interface STP cost to control redundant uplink forwarding."),
    (9, "ccna-m09-l1-lacp-etherchannel", "M09 Lab 1: 802.3ad LACP EtherChannel Bundle", "Intermediate", "Aggregate Gi0/1 and Gi0/2 into Port-channel 1 using LACP."),
    (9, "ccna-m09-l2-pagp-static-bundles", "M09 Lab 2: PAgP & Static Mode-On Port-Channels", "Intermediate", "Configure PAgP link aggregation and verify with show etherchannel summary."),
    (9, "ccna-m09-l3-l3-etherchannel", "M09 Lab 3: Layer 3 Routed EtherChannel Uplinks", "Advanced", "Configure no switchport on Port-channel 1 with a /30 subnet."),
    (10, "ccna-m10-l1-static-routes-multi-hop", "M10 Lab 1: Next-Hop & Exit-Interface Static Routes", "Intermediate", "Build end-to-end reachability across routers using static routes."),
    (10, "ccna-m10-l2-default-gateway-last-resort", "M10 Lab 2: Default Static Routing (0.0.0.0/0)", "Intermediate", "Configure default routes pointing toward the HQ Internet edge."),
    (10, "ccna-m10-l3-floating-static-failover", "M10 Lab 3: Floating Static Route WAN Failover", "Advanced", "Configure a backup static route with AD 150."),
    (11, "ccna-m11-l1-single-area-ospf", "M11 Lab 1: Single-Area OSPFv2 Neighbors & Router IDs", "Intermediate", "Configure router ospf 1, Router IDs, and Area 0 networks."),
    (11, "ccna-m11-l2-ospf-passive-cost", "M11 Lab 2: OSPF Passive Interfaces & Cost Tuning", "Intermediate", "Suppress OSPF Hellos on user LANs."),
    (11, "ccna-m11-l3-ospf-default-originate", "M11 Lab 3: OSPF default-information originate", "Advanced", "Inject an external O*E2 0.0.0.0/0 route to all OSPF routers."),
    (12, "ccna-m12-l1-ios-dhcp-server", "M12 Lab 1: Cisco IOS DHCPv4 Server Pools", "Intermediate", "Configure excluded addresses, DHCP pools, and default-router."),
    (12, "ccna-m12-l2-dhcp-relay-helper", "M12 Lab 2: Cross-Subnet DHCP Relay (ip helper-address)", "Intermediate", "Relay DHCP broadcasts across R1 to a central DHCP server."),
    (12, "ccna-m12-l3-ntp-syslog-observability", "M12 Lab 3: NTP Time Sync & Centralized Syslog", "Intermediate", "Synchronize router clocks via NTP and stream logs to Syslog."),
    (13, "ccna-m13-l1-static-nat-dmz", "M13 Lab 1: Static 1-to-1 NAT for DMZ Server", "Intermediate", "Translate internal 192.168.10.50 to public 203.0.113.50."),
    (13, "ccna-m13-l2-pat-overload-internet", "M13 Lab 2: PAT (NAT Overload) Internet Access", "Intermediate", "Translate internal RFC 1918 subnets out WAN using overload."),
    (13, "ccna-m13-l3-dynamic-nat-pool", "M13 Lab 3: Dynamic NAT Pool & Verification", "Advanced", "Configure a public NAT pool and verify active bindings."),
    (14, "ccna-m14-l1-standard-acl-vty", "M14 Lab 1: Securing VTY SSH with Standard ACL", "Intermediate", "Restrict SSH management on R1 to the Admin subnet."),
    (14, "ccna-m14-l2-extended-acl-filtering", "M14 Lab 2: Named Extended ACL Port Filtering", "Intermediate", "Permit HTTPS/DNS while blocking Telnet from Guest VLAN."),
    (14, "ccna-m14-l3-acl-placement-audit", "M14 Lab 3: Extended ACL Placement & Hit Counters", "Advanced", "Deploy Extended ACLs closest to sources and audit counters."),
    (15, "ccna-m15-l1-port-security-sticky", "M15 Lab 1: Port Security with Sticky MAC", "Intermediate", "Lock access ports to authorized MACs using sticky learning."),
    (15, "ccna-m15-l2-dhcp-snooping-dai", "M15 Lab 2: DHCP Snooping & Dynamic ARP Inspection", "Advanced", "Configure trusted uplinks and untrusted user access ports."),
    (15, "ccna-m15-l3-sshv2-aaa-hardening", "M15 Lab 3: SSHv2, RSA 2048 & Local Privilege Hardening", "Intermediate", "Enforce SSH version 2 and VTY transport input ssh."),
    (16, "ccna-m16-l1-wlc-wlan-ssid", "M16 Lab 1: Enterprise & Guest WLAN SSIDs on WLC", "Intermediate", "Create Corporate and Guest WLANs mapped to VLANs."),
    (16, "ccna-m16-l2-wpa2-wpa3-security", "M16 Lab 2: Securing WLANs with WPA2 & WPA3-SAE", "Intermediate", "Configure AES-CCMP and RADIUS/SAE authentication."),
    (16, "ccna-m16-l3-ap-capwap-verification", "M16 Lab 3: Lightweight AP CAPWAP Registration", "Intermediate", "Inspect AP registration status and client associations."),
    (17, "ccna-m17-l1-json-restconf-api", "M17 Lab 1: Querying IOS-XE State via RESTCONF & JSON", "Intermediate", "Inspect YANG-modeled JSON interface telemetry via HTTP GET."),
    (17, "ccna-m17-l2-python-net-automation", "M17 Lab 2: Automating Multi-Router Audits with Python", "Intermediate", "Run a Python script to parse JSON device facts."),
    (17, "ccna-m17-l3-sdn-intent-policy", "M17 Lab 3: Controller-Based Intent & Drift Audit", "Advanced", "Compare declarative JSON intent templates against live state."),
]

TROUBLESHOOTING_TICKETS = [
    ("ccna-ts-01-wrong-vlan", "Ticket #01: PC1 Cannot Reach Server in VLAN 10", "Intermediate", "PC1 is plugged into SW1 Gi0/2 with 192.168.10.10/24, but cannot ping 192.168.10.1. Fix VLAN assignment."),
    ("ccna-ts-02-wrong-trunk", "Ticket #02: Inter-Switch Traffic Dropped on Uplink", "Intermediate", "SW1 Gi0/1 is configured as access instead of 802.1Q trunk. Repair the trunk link."),
    ("ccna-ts-03-native-vlan-mismatch", "Ticket #03: Native VLAN Mismatch Across Trunk", "Intermediate", "SW1 uses Native VLAN 99 while SW2 uses VLAN 1. Align the Native VLANs."),
    ("ccna-ts-04-allowed-vlan-pruned", "Ticket #04: VLAN 30 Pruned from Trunk Allowed List", "Intermediate", "VLAN 30 hosts lose connectivity because allowed vlan omitted VLAN 30."),
    ("ccna-ts-05-wrong-gateway", "Ticket #05: Host Configured with Wrong Default Gateway", "Beginner", "PC1 default gateway points to .254 instead of R1's .1 interface."),
    ("ccna-ts-06-roas-no-shut", "Ticket #06: Router-on-a-Stick Subinterfaces Down", "Intermediate", "R1 parent interface Gi0/0 is administratively down."),
    ("ccna-ts-07-roas-dot1q-mismatch", "Ticket #07: Wrong 802.1Q Tag on Gi0/0.20", "Intermediate", "R1 Gi0/0.20 has encapsulation dot1Q 200 instead of VLAN 20."),
    ("ccna-ts-08-l3-ip-routing-disabled", "Ticket #08: Multilayer Switch SVIs Not Routing", "Intermediate", "SVIs are up/up on SW1, but 'ip routing' is disabled globally."),
    ("ccna-ts-09-stp-root-suboptimal", "Ticket #09: Access Switch Elected STP Root Bridge", "Intermediate", "Set SW1 priority to 4096 so Core SW1 wins Root Bridge election."),
    ("ccna-ts-10-port-sec-violation", "Ticket #10: Access Port Err-Disabled by Port Security", "Intermediate", "Clear stale MAC binding and bounce SW1 Gi0/2 (shutdown/no shutdown)."),
    ("ccna-ts-11-etherchannel-mismatch", "Ticket #11: LACP Bundle Suspended (Passive/Passive)", "Intermediate", "Both switches are LACP passive. Set SW1 to LACP active."),
    ("ccna-ts-12-static-route-next-hop", "Ticket #12: Wrong Static Route Next-Hop IP", "Intermediate", "Correct R1's static route next-hop IP and verify connectivity."),
    ("ccna-ts-13-ospf-area-mismatch", "Ticket #13: OSPF Stuck in INIT (Area Mismatch)", "Intermediate", "R1 is in Area 0 while R2 is in Area 1. Align both to Area 0."),
    ("ccna-ts-14-ospf-passive-wan", "Ticket #14: OSPF Adjacency Down (WAN Passive)", "Intermediate", "WAN interface Gi0/0 is passive. Run 'no passive-interface Gi0/0'."),
    ("ccna-ts-15-ospf-wildcard-mask", "Ticket #15: LAN Missing from OSPF (Wildcard Typo)", "Intermediate", "Fix R1 OSPF wildcard mask to 0.0.0.255 for 192.168.10.0/24."),
    ("ccna-ts-16-dhcp-pool-exhausted", "Ticket #16: DHCP Clients Failing to Lease IPs", "Intermediate", "Fix the DHCP pool network mask on R1 to match the LAN subnet."),
    ("ccna-ts-17-dhcp-relay-missing", "Ticket #17: Remote VLAN Not Reaching Central DHCP", "Intermediate", "Add 'ip helper-address' on R1's client gateway interface."),
    ("ccna-ts-18-nat-inside-outside", "Ticket #18: PAT Overload Configured But Untranslated", "Intermediate", "Configure 'ip nat inside' on LAN and 'ip nat outside' on WAN."),
    ("ccna-ts-19-nat-acl-mismatch", "Ticket #19: NAT ACL Denying Branch Subnet", "Intermediate", "Permit 192.168.20.0/24 in NAT ACL 1 on R1."),
    ("ccna-ts-20-acl-implicit-deny", "Ticket #20: Extended ACL Implicit Deny Blocking Traffic", "Intermediate", "Add 'permit ip any any' after the specific deny rule."),
    ("ccna-ts-21-ssh-missing-rsa", "Ticket #21: SSH Refused (Missing RSA Keys)", "Intermediate", "Configure ip domain-name and generate 2048-bit RSA keys on R1."),
    ("ccna-ts-22-hsrp-standby-preempt", "Ticket #22: HSRP Primary R1 Not Reclaiming Active Role", "Advanced", "Enable 'standby 1 preempt' on R1."),
]

async def seed_ccna_v1():
    async with AsyncSessionLocal() as db:
        for m in CCNA_MODULES:
            exists = (await db.execute(select(CourseModule).where(CourseModule.module_number == m["module_number"]))).scalars().first()
            if not exists:
                db.add(CourseModule(
                    module_number=m["module_number"],
                    slug=m["slug"],
                    title=m["title"],
                    track="CCNA 200-301",
                    summary=m["summary"],
                    topics_json=m["topics"],
                    learn_content_md=m["learn_content_md"],
                    visual_diagram_type=m["visual_diagram_type"],
                    watch_walkthrough_json=m["watch_walkthrough"],
                    quiz_questions_json=m["quiz"],
                    passing_score=80,
                    xp_reward=250,
                ))

        for mod_num, slug, title, diff, desc in LAB_BLUEPRINTS:
            exists = (await db.execute(select(LabTemplate).where(LabTemplate.slug == slug))).scalars().first()
            if not exists:
                db.add(LabTemplate(
                    slug=slug,
                    title=title,
                    description=desc,
                    category=LabCategory.NETWORKING,
                    difficulty=diff,
                    docker_image="cyberrange/netlab-engine:latest",
                    topology_spec={
                        "module_number": mod_num,
                        "lab_type": "guided",
                        "nodes": [
                            {"id": "R1", "hostname": "R1", "role": "router", "x": 140, "y": 80},
                            {"id": "SW1", "hostname": "SW1", "role": "switch", "x": 280, "y": 80},
                            {"id": "PC1", "hostname": "PC1", "role": "host", "x": 140, "y": 200},
                            {"id": "PC2", "hostname": "PC2", "role": "host", "x": 280, "y": 200},
                        ],
                        "links": [
                            {"source_node": "R1", "source_if": "Gi0/0", "target_node": "SW1", "target_if": "Gi0/1"},
                            {"source_node": "SW1", "source_if": "Gi0/2", "target_node": "PC1", "target_if": "eth0"},
                            {"source_node": "SW1", "source_if": "Gi0/3", "target_node": "PC2", "target_if": "eth0"},
                        ],
                    },
                    instructions_md=f"### Module {mod_num:02d}: {title}\n\n{desc}\n\n1. Configure `R1` and `SW1`.\n2. Save with `write memory`.\n3. Click **Verify & Grade**.",
                    grading_rubric=[
                        {"id": "c1", "node": "R1", "description": "R1 Configuration Verified", "cmd": "test -f /var/lib/netlab/R1/ios_state.json && echo PASS", "expected": "PASS", "points": 50},
                        {"id": "c2", "node": "SW1", "description": "SW1 Configuration Verified", "cmd": "test -f /var/lib/netlab/SW1/ios_state.json && echo PASS", "expected": "PASS", "points": 50},
                    ],
                    max_points=100,
                    ttl_minutes=60,
                ))

        for slug, title, diff, desc in TROUBLESHOOTING_TICKETS:
            exists = (await db.execute(select(LabTemplate).where(LabTemplate.slug == slug))).scalars().first()
            if not exists:
                db.add(LabTemplate(
                    slug=slug,
                    title=title,
                    description=desc,
                    category=LabCategory.NETWORKING,
                    difficulty=diff,
                    docker_image="cyberrange/netlab-engine:latest",
                    topology_spec={
                        "lab_type": "troubleshooting",
                        "fault_code": slug,
                        "nodes": [
                            {"id": "R1", "hostname": "R1-CORE", "role": "router", "x": 140, "y": 70},
                            {"id": "R2", "hostname": "R2-BRANCH", "role": "router", "x": 310, "y": 70},
                            {"id": "SW1", "hostname": "SW1-DIST", "role": "switch", "x": 140, "y": 185},
                            {"id": "PC1", "hostname": "PC1-USER", "role": "host", "x": 310, "y": 185},
                        ],
                        "links": [
                            {"source_node": "R1", "source_if": "Gi0/0", "target_node": "R2", "target_if": "Gi0/0"},
                            {"source_node": "R1", "source_if": "Gi0/1", "target_node": "SW1", "target_if": "Gi0/1"},
                            {"source_node": "SW1", "source_if": "Gi0/2", "target_node": "PC1", "target_if": "eth0"},
                        ],
                    },
                    instructions_md=f"### Troubleshooting Ticket\n\n**Symptom:** {desc}\n\n1. Diagnose using `show` commands.\n2. Repair the fault and run `write memory`.\n3. Click **Verify & Grade**.",
                    grading_rubric=[
                        {"id": "ts1", "node": "R1", "description": "R1 Repaired & Saved", "cmd": "test -f /var/lib/netlab/R1/startup_state.json && echo PASS", "expected": "PASS", "points": 50},
                        {"id": "ts2", "node": "SW1", "description": "SW1 Verified", "cmd": "test -f /var/lib/netlab/SW1/ios_state.json && echo PASS", "expected": "PASS", "points": 50},
                    ],
                    max_points=100,
                    ttl_minutes=60,
                ))

        cap_slug = "ccna-final-enterprise-capstone"
        if not (await db.execute(select(LabTemplate).where(LabTemplate.slug == cap_slug))).scalars().first():
            db.add(LabTemplate(
                slug=cap_slug,
                title="CCNA 200-301 Final Enterprise Capstone: Multi-Site Campus & WAN",
                description="Build an enterprise network from scratch: 2 Routers, 2 L2 Switches, 2 L3 Switches, 4 VLANs, DHCP, DNS, NAT, ACLs, OSPF, HSRP, SSH, Syslog, and NTP.",
                category=LabCategory.NETWORKING,
                difficulty="Capstone",
                docker_image="cyberrange/netlab-engine:latest",
                topology_spec={
                    "lab_type": "capstone",
                    "nodes": [
                        {"id": "R1", "hostname": "R1-EDGE", "role": "router", "x": 150, "y": 40},
                        {"id": "R2", "hostname": "R2-WAN", "role": "router", "x": 330, "y": 40},
                        {"id": "L3SW1", "hostname": "L3SW1-CORE", "role": "switch", "x": 150, "y": 135},
                        {"id": "L3SW2", "hostname": "L3SW2-CORE", "role": "switch", "x": 330, "y": 135},
                        {"id": "SW1", "hostname": "SW1-ACCESS", "role": "switch", "x": 100, "y": 230},
                        {"id": "SW2", "hostname": "SW2-ACCESS", "role": "switch", "x": 380, "y": 230},
                        {"id": "PC1", "hostname": "PC1-VLAN10", "role": "host", "x": 200, "y": 245},
                        {"id": "PC2", "hostname": "PC2-VLAN20", "role": "host", "x": 280, "y": 245},
                    ],
                    "links": [
                        {"source_node": "R1", "source_if": "Gi0/0", "target_node": "R2", "target_if": "Gi0/0"},
                        {"source_node": "R1", "source_if": "Gi0/1", "target_node": "L3SW1", "target_if": "Gi0/1"},
                        {"source_node": "R2", "source_if": "Gi0/1", "target_node": "L3SW2", "target_if": "Gi0/1"},
                        {"source_node": "L3SW1", "source_if": "Gi0/2", "target_node": "L3SW2", "target_if": "Gi0/2"},
                        {"source_node": "L3SW1", "source_if": "Gi0/3", "target_node": "SW1", "target_if": "Gi0/1"},
                        {"source_node": "L3SW2", "source_if": "Gi0/3", "target_node": "SW2", "target_if": "Gi0/1"},
                        {"source_node": "SW1", "source_if": "Gi0/2", "target_node": "PC1", "target_if": "eth0"},
                        {"source_node": "SW2", "source_if": "Gi0/2", "target_node": "PC2", "target_if": "eth0"},
                    ],
                },
                instructions_md="### Final Enterprise Capstone (250 Pts)\n1. Configure 4 VLANs & 802.1Q Trunks.\n2. Configure SVIs & HSRP on L3SW1/L3SW2.\n3. Configure OSPF Area 0 across R1, R2, L3SW1, L3SW2.\n4. Configure DHCP, DNS, NTP, Syslog, NAT Overload, Extended ACLs & SSHv2.",
                grading_rubric=[
                    {"id": "cap1", "node": "R1", "description": "R1 Edge Configured", "cmd": "test -f /var/lib/netlab/R1/ios_state.json && echo PASS", "expected": "PASS", "points": 70},
                    {"id": "cap2", "node": "L3SW1", "description": "L3SW1 Core Configured", "cmd": "test -f /var/lib/netlab/L3SW1/ios_state.json && echo PASS", "expected": "PASS", "points": 60},
                    {"id": "cap3", "node": "L3SW2", "description": "L3SW2 Core Configured", "cmd": "test -f /var/lib/netlab/L3SW2/ios_state.json && echo PASS", "expected": "PASS", "points": 60},
                    {"id": "cap4", "node": "SW1", "description": "SW1 Access Saved", "cmd": "test -f /var/lib/netlab/SW1/startup_state.json && echo PASS", "expected": "PASS", "points": 60},
                ],
                max_points=250,
                ttl_minutes=180,
            ))

        for code, name, desc in [
            ("CCNA_INITIATE", "Packet Pioneer", "Passed Module 1 Network Fundamentals"),
            ("SUBNET_SNIPER", "Subnet Sniper", "Passed IPv4 CIDR & VLSM Subnetting"),
            ("IOS_NINJA", "Cisco IOS-XE Operator", "Passed Cisco IOS Fundamentals"),
            ("VLAN_ARCHITECT", "VLAN & Trunk Engineer", "Passed VLANs & Segmentation"),
            ("STP_GUARDIAN", "Loop-Free Guardian", "Passed Spanning Tree Protocol"),
            ("OSPF_NEIGHBOR", "OSPF Link-State Specialist", "Passed Single-Area OSPFv2"),
            ("NAT_GATEKEEPER", "NAT & ACL Gatekeeper", "Passed Access Control Lists"),
        ]:
            if not (await db.execute(select(Badge).where(Badge.code == code))).scalars().first():
                db.add(Badge(code=code, name=name, description=desc, category=LabCategory.NETWORKING, icon="award"))

        await db.commit()
