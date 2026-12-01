# CyberRange Africa

> **Zero-VM, Browser-Based Cloud Cybersecurity, Networking, Linux, DevOps, and SOC Training Platform.**

CyberRange Africa enables students, universities, and enterprise engineering teams across Africa to spin up isolated networking topologies (FRRouting OSPF/BGP/VLAN/ACL), offensive security sandboxes (Kali Linux, Nmap, OWASP Juice Shop), Linux hardening challenges, IaC workspaces (Terraform/Ansible), and SOC log triage labs directly in their browser in under 3 seconds.

---

## Core Architecture

- **Frontend:** Next.js 14 (App Router), React, TypeScript, TailwindCSS, `xterm.js` (WebGL + FitAddon)
- **Backend & Gateway:** Python FastAPI, Async SQLAlchemy, WebSocket-to-Docker PTY multiplexer
- **Data & State:** PostgreSQL 16 (users, RBAC, lab rubrics, audit logs), Redis 7 (sliding-window rate limiter, container inactivity TTL heartbeats)
- **Lab Orchestration & Security:** Ephemeral per-student Docker bridge networks (`Internal=True`), Linux capability dropping (`CapDrop=ALL`), gVisor (`runsc`) runtime support, and automated background container reaping

---

## Branch Strategy

| Branch | Target Environment | Description |
| :--- | :--- | :--- |
| `main` | **Production / Enterprise** | Full multi-node Kubernetes + gVisor (`runsc`) + dedicated worker cluster deployment. |
| `free-tier-oracle` | **Zero-Cost MVP** | Tuned for Oracle Cloud Always Free Ampere A1 (ARM64, 4 OCPUs, 24 GB RAM) with 15-minute idle container auto-reaping. |

---

## Quick Start (Local Development)

### 1. Build Lab Base Images
```bash
docker build -t cyberrange/networking-frr:latest ./docker/lab-images/networking-frr
docker build -t cyberrange/cyber-kali:latest ./docker/lab-images/cyber-kali
docker build -t cyberrange/linux-ubuntu:latest ./docker/lab-images/linux-ubuntu
docker build -t cyberrange/soc-wazuh-log:latest ./docker/lab-images/soc-wazuh-log