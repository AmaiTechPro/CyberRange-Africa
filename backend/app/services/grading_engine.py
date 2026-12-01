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
            cmd = check["cmd"]
            expected = check.get("expected", "").strip()
            points = check.get("points", 0)

            exec_obj = await container.exec(cmd=["/bin/bash", "-c", cmd], stdout=True, stderr=True)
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
