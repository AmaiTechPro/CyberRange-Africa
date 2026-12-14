from app.seeds.auto_seed import seed_curriculum_labs
from app.seeds.ccna_v1_seed import seed_ccna_v1
# backend/app/main.py
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from sqlalchemy import select, text

from app.core.config import settings
from app.db.session import AsyncSessionLocal, engine
from app.models.domain import Base, LabTemplate, LabCategory, Badge, AcademicTrack, AcademyCourse
from app.api.v1 import auth, labs, terminal, analytics, admin, certificates, academy, billing, nexus_provisioning
from app.services.reaper import container_reaper_loop

async def seed_initial_labs():
    async with AsyncSessionLocal() as db:
        existing = (await db.execute(select(LabTemplate))).scalars().first()
        if existing:
            return

        seed_labs = [
            LabTemplate(
                slug="net-ospf-bgp-routing",
                title="Enterprise OSPF & BGP Multi-Area Routing",
                description="Configure dynamic OSPF area 0 and eBGP peering using FRRouting on Linux network namespaces.",
                category=LabCategory.NETWORKING,
                difficulty="Advanced",
                docker_image="cyberrange/networking-frr:latest",
                instructions_md="### Objectives\n1. Enable `ospfd` and `bgpd` in `/etc/frr/daemons`.\n2. Configure Router ID `10.255.0.1` and advertise `192.168.10.0/24` via OSPF Area 0.\n3. Configure iptables NAT masquerade on `eth0`.",
                grading_rubric=[
                    {"id": "ospf_up", "description": "OSPF Daemon Running", "cmd": "pgrep ospfd", "expected": "", "points": 50},
                    {"id": "nat_rule", "description": "NAT Masquerade Configured", "cmd": "iptables -t nat -L POSTROUTING -n", "expected": "MASQUERADE", "points": 50},
                ],
                max_points=100
            ),
            LabTemplate(
                slug="cyber-nmap-juice-shop",
                title="Web App Recon & OWASP Juice Shop Exploitation",
                description="Use Kali Linux, Nmap, and curl to enumerate and exploit an isolated OWASP Juice Shop target.",
                category=LabCategory.CYBERSECURITY,
                difficulty="Intermediate",
                docker_image="cyberrange/cyber-kali:latest",
                topology_spec={"targets": [{"image": "bkimminich/juice-shop:latest", "hostname": "juiceshop"}]},
                instructions_md="### Objectives\n1. Scan `juiceshop` on port `3000` with `nmap -sV juiceshop`.\n2. Save the scan output to `/root/recon.txt`.\n3. Extract the HTTP server banner.",
                grading_rubric=[
                    {"id": "scan_file", "description": "Nmap Recon Report Saved", "cmd": "cat /root/recon.txt", "expected": "3000/tcp", "points": 100},
                ],
                max_points=100
            ),
            LabTemplate(
                slug="linux-permissions-hardening",
                title="Linux Privilege Hardening & SUID Auditing",
                description="Audit insecure SUID binaries, fix SSH permissions, and write a Bash log parser.",
                category=LabCategory.LINUX,
                difficulty="Beginner",
                docker_image="cyberrange/linux-ubuntu:latest",
                instructions_md="### Objectives\n1. Create `/opt/audit.sh` with executable permissions (`750`).\n2. Remove world-writable permissions from `/tmp/secret.conf`.",
                grading_rubric=[
                    {"id": "script_exec", "description": "Audit Script Executable", "cmd": "test -x /opt/audit.sh && echo OK", "expected": "OK", "points": 100},
                ],
                max_points=100
            ),
            LabTemplate(
                slug="cloud-terraform-ansible",
                title="Infrastructure as Code: Terraform & Ansible",
                description="Validate Terraform HCL modules and execute an idempotent Ansible playbook locally.",
                category=LabCategory.CLOUD,
                difficulty="Intermediate",
                docker_image="cyberrange/cloud-devops:latest",
                instructions_md="### Objectives\n1. Initialize and validate Terraform in `/workspace/tf`.\n2. Run `ansible-playbook /workspace/site.yml` to configure Nginx.",
                grading_rubric=[
                    {"id": "tf_valid", "description": "Terraform Configuration Validated", "cmd": "cd /workspace/tf && terraform validate", "expected": "Success", "points": 100},
                ],
                max_points=100
            ),
            LabTemplate(
                slug="soc-wazuh-log-triage",
                title="SOC Tier-2 Incident Triage & Wazuh Rule Analysis",
                description="Analyze authentication brute-force logs, extract attacker IPs, and author a custom Wazuh decoder rule.",
                category=LabCategory.SOC,
                difficulty="Intermediate",
                docker_image="cyberrange/soc-wazuh-log:latest",
                instructions_md="### Objectives\n1. Inspect `/var/log/auth_sim.log` for SSH brute force.\n2. Write the top offending IP address to `/root/ioc_ip.txt`.",
                grading_rubric=[
                    {"id": "ioc_found", "description": "Attacker IP Identified", "cmd": "cat /root/ioc_ip.txt", "expected": "185.220.101.42", "points": 100},
                ],
                max_points=100
            ),
        ]
        db.add_all(seed_labs)
        db.add_all([
            Badge(code="NET_ARCHITECT", name="Global Network Architect", description="Mastered OSPF/BGP routing labs", category=LabCategory.NETWORKING),
            Badge(code="RED_TEAMER", name="Offensive Security Operator", description="Completed Kali & OWASP exploitation labs", category=LabCategory.CYBERSECURITY),
            Badge(code="SOC_DEFENDER", name="SOC Incident Responder", description="Triaged live SIEM & Wazuh alerts", category=LabCategory.SOC),
        ])
        await db.commit()

@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        await conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS instructor_status VARCHAR(32) NOT NULL DEFAULT 'none'"))
        await conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS instructor_bio TEXT"))
        await conn.execute(text("ALTER TABLE lab_templates ADD COLUMN IF NOT EXISTS instructor_id UUID REFERENCES users(id)"))
        await conn.execute(text("ALTER TABLE certificates ADD COLUMN IF NOT EXISTS instructor_name VARCHAR(150) NOT NULL DEFAULT 'Brian David Amai'"))
        await conn.execute(text("ALTER TABLE certificates ADD COLUMN IF NOT EXISTS instructor_role VARCHAR(150) NOT NULL DEFAULT 'Lead Instructor'"))
        await conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS requested_tracks JSON NOT NULL DEFAULT '[]'::json"))
        await conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS plan_tier VARCHAR(32) NOT NULL DEFAULT 'explorer'"))
        await conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS plan_expires_at TIMESTAMP"))
        await conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS unlocked_tracks JSON NOT NULL DEFAULT '[]'::json"))
        await conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS bonus_compute_minutes INTEGER NOT NULL DEFAULT 0"))
        await conn.execute(text("ALTER TABLE academy_domains ADD COLUMN IF NOT EXISTS track_slug VARCHAR(80) NOT NULL DEFAULT 'networking'"))
        await conn.execute(text("ALTER TABLE academy_domains ADD COLUMN IF NOT EXISTS course_slug VARCHAR(120)"))
        await conn.execute(text("ALTER TABLE academy_domains ADD COLUMN IF NOT EXISTS is_free_preview_domain BOOLEAN NOT NULL DEFAULT FALSE"))
        await conn.execute(text("ALTER TABLE academy_domains ADD COLUMN IF NOT EXISTS free_preview_lessons INTEGER NOT NULL DEFAULT 2"))
        await conn.execute(text("UPDATE academy_domains SET is_free_preview_domain = TRUE WHERE display_order = 1 OR UPPER(code) IN ('D1', 'DOMAIN_1')"))
        await conn.execute(text("ALTER TABLE certificates ADD COLUMN IF NOT EXISTS is_unlocked BOOLEAN NOT NULL DEFAULT FALSE"))
        await conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS session_version INTEGER NOT NULL DEFAULT 1"))
        await conn.execute(text("ALTER TABLE payment_transactions ADD COLUMN IF NOT EXISTS voucher_code VARCHAR(64)"))
        await conn.execute(text("ALTER TABLE payment_transactions ADD COLUMN IF NOT EXISTS discount_minor INTEGER NOT NULL DEFAULT 0"))
        await conn.execute(text("""
            DO $$
            BEGIN
                IF NOT EXISTS (
                    SELECT 1 FROM information_schema.columns
                    WHERE table_name = 'users' AND column_name = 'email_verified'
                ) THEN
                    ALTER TABLE users ADD COLUMN email_verified BOOLEAN NOT NULL DEFAULT FALSE;
                    ALTER TABLE users ADD COLUMN email_verified_at TIMESTAMP;
                    UPDATE users SET email_verified = TRUE, email_verified_at = NOW();
                END IF;
            END $$;
        """))

    async with AsyncSessionLocal() as track_db:
        existing_track = (await track_db.execute(select(AcademicTrack))).scalars().first()
        if not existing_track:
            track_db.add_all([
                AcademicTrack(
                    slug="networking",
                    title="Networking",
                    code="NET-DEPT",
                    description="Enterprise Routing, Switching, Campus Architecture, WAN, and IP Services.",
                    display_order=1,
                ),
                AcademicTrack(
                    slug="cybersecurity",
                    title="Cybersecurity",
                    code="SEC-DEPT",
                    description="Perimeter Defense, Zero-Trust Access, SOC Operations, and Threat Detection.",
                    display_order=2,
                ),
                AcademicTrack(
                    slug="cloud-devops",
                    title="Cloud & DevOps",
                    code="CLD-DEPT",
                    description="Cloud Infrastructure, Kubernetes Orchestration, Linux Systems, and CI/CD.",
                    display_order=3,
                ),
                AcademicTrack(
                    slug="network-automation",
                    title="Network Automation",
                    code="AUTO-DEPT",
                    description="Python NetDevOps, RESTCONF/NETCONF, YANG Models, Ansible, and GitOps.",
                    display_order=4,
                ),
            ])
            await track_db.flush()
            track_db.add_all([
                AcademyCourse(
                    slug="ccna-200-301",
                    track_slug="networking",
                    title="Cisco CCNA 200-301 Enterprise Mastery",
                    code="CCNA-301",
                    description="Complete 6-Domain, 55-Section Cisco CCNA curriculum with isolated labs, troubleshooting tickets, interactive simulators, and capstone verification.",
                    route_path="/academy/ccna-v2",
                ),
            ])
            await track_db.commit()

    await seed_initial_labs()
    await seed_curriculum_labs()
    await seed_ccna_v1()
    try:
        from app.academy.seeds.seed_d1_s1 import seed_domain_1_section_1
        from app.academy.seeds.seed_d1_s2 import seed_domain_1_section_2
        from app.academy.seeds.seed_d1_s3 import seed_domain_1_section_3
        from app.academy.seeds.seed_d1_s4 import seed_domain_1_section_4
        async with AsyncSessionLocal() as academy_db:
            await seed_domain_1_section_1(academy_db)
            await seed_domain_1_section_2(academy_db)
            await seed_domain_1_section_3(academy_db)
            await seed_domain_1_section_4(academy_db)
            from app.academy.seeds.seed_d2_s1 import seed_domain_2_section_1
            await seed_domain_2_section_1(academy_db)
            from app.academy.seeds.seed_d2_s2 import seed_domain_2_section_2
            await seed_domain_2_section_2(academy_db)
            from app.academy.seeds.seed_d2_s3 import seed_domain_2_section_3
            await seed_domain_2_section_3(academy_db)
            from app.academy.seeds.seed_d2_s4 import seed_domain_2_section_4
            await seed_domain_2_section_4(academy_db)
            from app.academy.seeds.seed_d2_s5 import seed_domain_2_section_5
            await seed_domain_2_section_5(academy_db)
            from app.academy.seeds.seed_d2_s6 import seed_domain_2_section_6
            await seed_domain_2_section_6(academy_db)
            from app.academy.seeds.seed_d2_s7 import seed_domain_2_section_7
            await seed_domain_2_section_7(academy_db)
            from app.academy.seeds.seed_d2_s8 import seed_domain_2_section_8
            await seed_domain_2_section_8(academy_db)
            from app.academy.seeds.seed_d2_s9 import seed_domain_2_section_9
            await seed_domain_2_section_9(academy_db)
            from app.academy.seeds.seed_d2_s10 import seed_domain_2_section_10
            await seed_domain_2_section_10(academy_db)
    except Exception as exc:
        print(f"[Academy Startup Seed Warning] {exc}")
    reaper_task = asyncio.create_task(container_reaper_loop())
    yield
    reaper_task.cancel()

app = FastAPI(title=settings.PROJECT_NAME, lifespan=lifespan)

app.add_middleware(GZipMiddleware, minimum_size=1024)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix=settings.API_V1_STR)
app.include_router(labs.router, prefix=settings.API_V1_STR)
app.include_router(analytics.router, prefix=settings.API_V1_STR)
app.include_router(admin.router, prefix=settings.API_V1_STR)
app.include_router(certificates.router, prefix=settings.API_V1_STR)
app.include_router(billing.router, prefix=settings.API_V1_STR)
app.include_router(nexus_provisioning.router, prefix=settings.API_V1_STR)
app.include_router(academy.router, prefix=settings.API_V1_STR)
app.include_router(terminal.router)

@app.get("/health")
async def health():
    return {"status": "healthy", "service": "cyberrange-academy-api"}
# Additive Enterprise Networking Engine (ENE) Extension Mount
from app.ene.api.router import router as ene_router
from app.ene.api.ws import ws_router as ene_ws_router
app.include_router(ene_router, prefix="/api/v1")
app.include_router(ene_ws_router, prefix="/api/v1")

# Additive ENE Phase B Router Mount (STP, DHCP, ACL)
from app.ene.api.phase_b_router import phase_b_router
app.include_router(phase_b_router, prefix="/api/v1")

# Additive ENE Phase C Router Mount (OSPF, HSRP, NAT)
from app.ene.api.phase_c_router import phase_c_router
app.include_router(phase_c_router, prefix="/api/v1")

# Additive ENE Phase D Router Mount (Packet Flow Visualization Engine)
from app.ene.api.phase_d_router import phase_d_router
app.include_router(phase_d_router, prefix="/api/v1")

# Additive ENE Phase E Router Mount (Troubleshooting Scenario Engine)
from app.ene.api.phase_e_router import phase_e_router
app.include_router(phase_e_router, prefix="/api/v1")

# Additive Academy Engine Router Mount (Domain 1+ Curriculum Framework)
from app.academy.api.academy_router import academy_router
app.include_router(academy_router, prefix="/api/v1")

# Additive Network Topology Builder & Design Studio Router Mount (Phase NET-B1)
from app.api.v1.design_studio import router as design_studio_router
app.include_router(design_studio_router, prefix="/api/v1")
