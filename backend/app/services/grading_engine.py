import re
import shlex
import aiodocker
from typing import Dict, Any
from app.core.config import settings
from app.models.domain import LabSession, LabTemplate

class GradingEngine:
    def __init__(self):
        self._docker: aiodocker.Docker | None = None

    @property
    def docker(self) -> aiodocker.Docker:
        if self._docker is None:
            self._docker = aiodocker.Docker(url=settings.DOCKER_HOST)
        return self._docker

    async def evaluate_session(self, session: LabSession, template: LabTemplate) -> Dict[str, Any]:
        container = await self.docker.containers.get(session.container_id)
        total_score = 0
        results = []

        for check in template.grading_rubric:
            check_id = check["id"]
            raw_cmd = check["cmd"]
            expected = check.get("expected", "").strip()
            points = check.get("points", 0)
            target_node = check.get("node")

            if target_node:
                safe_node = re.sub(r"[^A-Za-z0-9_-]", "", str(target_node))
                exec_cmd = [
                    "/bin/bash",
                    "-c",
                    f"if ip netns list | grep -qw {safe_node}; then "
                    f"  ip netns exec {safe_node} /bin/bash -c {shlex.quote(raw_cmd)}; "
                    f"else "
                    f"  /bin/bash -c {shlex.quote(raw_cmd)}; "
                    f"fi"
                ]
            else:
                exec_cmd = ["/bin/bash", "-c", raw_cmd]

            exec_obj = await container.exec(cmd=exec_cmd, stdout=True, stderr=True)
            stream = exec_obj.start(detach=False)
            output_chunks = []
            while True:
                msg = await stream.read_out()
                if msg is None:
                    break
                output_chunks.append(msg.data.decode("utf-8", errors="ignore"))

            actual_output = "".join(output_chunks).strip()
            inspect = await exec_obj.inspect()
            exit_code = inspect.get("ExitCode", 1)

            passed = (exit_code == 0) and (expected in actual_output if expected else True)
            if passed:
                total_score += points

            results.append({
                "check_id": check_id,
                "node": target_node,
                "description": check.get("description", check_id),
                "passed": passed,
                "points_awarded": points if passed else 0
            })

        return {
            "total_score": total_score,
            "max_points": template.max_points,
            "passed_all": total_score >= template.max_points,
            "checks": results
        }

grading_engine = GradingEngine()
