import uuid
import aiodocker
from datetime import datetime, timedelta
from typing import Dict, Any
from app.core.config import settings
from app.core.rate_limit import redis_client
from app.models.domain import LabTemplate, LabSession, SessionStatus

class LabOrchestrator:
    def __init__(self):
        self._docker: aiodocker.Docker | None = None

    @property
    def docker(self) -> aiodocker.Docker:
        if self._docker is None:
            self._docker = aiodocker.Docker(url=settings.DOCKER_HOST)
        return self._docker

    async def provision_session(self, session: LabSession, template: LabTemplate) -> LabSession:
        net_name = f"cr_net_{session.id.hex[:12]}"
        # Create an isolated bridge network per student lab session
        network = await self.docker.networks.create({
            "Name": net_name,
            "Driver": "bridge",
            "Internal": template.network_isolated,
            "Labels": {
                "cyberrange.session_id": str(session.id),
                "cyberrange.user_id": str(session.user_id)
            }
        })
        session.network_id = network.id

        aux_ids = []
        # Provision auxiliary targets (e.g., OWASP Juice Shop, DVWA, FRR Peer Router)
        for idx, target in enumerate(template.topology_spec.get("targets", [])):
            t_name = f"cr_target_{session.id.hex[:8]}_{idx}"
            t_config = {
                "Image": target["image"],
                "Hostname": target.get("hostname", f"target-{idx}"),
                "Labels": {"cyberrange.session_id": str(session.id)},
                "HostConfig": {
                    "NetworkMode": net_name,
                    "Memory": 512 * 1024 * 1024,
                    "NanoCpus": 500_000_000,
                    "PidsLimit": 256,
                    "Runtime": settings.LAB_RUNTIME,
                }
            }
            target_container = await self.docker.containers.create_or_replace(name=t_name, config=t_config)
            await target_container.start()
            aux_ids.append({"id": target_container.id, "hostname": target.get("hostname", f"target-{idx}")})

        # Provision primary interactive student workspace container
        primary_name = f"cr_lab_{session.id.hex[:12]}"
        # Networking labs require NET_ADMIN inside their isolated namespace for OSPF/BGP/VLAN/ACL
        cap_add = ["NET_ADMIN", "NET_RAW"] if template.category.value in ("networking", "cybersecurity") else []

        host_config: Dict[str, Any] = {
            "NetworkMode": net_name,
            "Memory": self._parse_memory(template.memory_limit),
            "NanoCpus": int(float(template.cpu_limit) * 1_000_000_000),
            "PidsLimit": 512,
            "CapDrop": ["ALL"],
            "CapAdd": ["CHOWN", "DAC_OVERRIDE", "FSETID", "FOWNER", "SETGID", "SETUID", "NET_BIND_SERVICE"] + cap_add,
            "SecurityOpt": ["no-new-privileges:true"],
            "Runtime": settings.LAB_RUNTIME,
        }

        container_config = {
            "Image": template.docker_image,
            "Hostname": "cyberrange-node",
            "Tty": True,
            "OpenStdin": True,
            "Cmd": ["/bin/bash"],
            "Env": [
                f"SESSION_ID={session.id}",
                f"LAB_SLUG={template.slug}",
            ],
            "Labels": {
                "cyberrange.session_id": str(session.id),
                "cyberrange.user_id": str(session.user_id)
            },
            "HostConfig": host_config,
        }

        container = await self.docker.containers.create_or_replace(name=primary_name, config=container_config)
        await container.start()

        session.container_id = container.id
        session.auxiliary_containers = aux_ids
        session.status = SessionStatus.RUNNING
        session.expires_at = datetime.utcnow() + timedelta(minutes=template.ttl_minutes)

        # Register heartbeat key in Redis for inactivity auto-reaping
        await redis_client.setex(
            f"lab:heartbeat:{session.id}",
            settings.INACTIVITY_TIMEOUT_SECONDS,
            "alive"
        )
        return session

    async def terminate_session(self, session: LabSession) -> None:
        container_ids = []
        if session.container_id:
            container_ids.append(session.container_id)
        for aux in (session.auxiliary_containers or []):
            if "id" in aux:
                container_ids.append(aux["id"])

        for cid in container_ids:
            try:
                c = await self.docker.containers.get(cid)
                await c.kill()
                await c.delete(force=True)
            except Exception:
                pass

        if session.network_id:
            try:
                net = await self.docker.networks.get(session.network_id)
                await net.delete()
            except Exception:
                pass

        await redis_client.delete(f"lab:heartbeat:{session.id}")
        session.status = SessionStatus.TERMINATED
        session.terminated_at = datetime.utcnow()

    @staticmethod
    def _parse_memory(mem_str: str) -> int:
        mem_str = mem_str.lower().strip()
        if mem_str.endswith("g"):
            return int(float(mem_str[:-1]) * 1024 * 1024 * 1024)
        if mem_str.endswith("m"):
            return int(float(mem_str[:-1]) * 1024 * 1024)
        return 512 * 1024 * 1024

orchestrator = LabOrchestrator()