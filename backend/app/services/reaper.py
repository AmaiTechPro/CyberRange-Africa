import asyncio
from datetime import datetime
from sqlalchemy import select
from app.db.session import AsyncSessionLocal
from app.models.domain import LabSession, SessionStatus
from app.core.rate_limit import redis_client
from app.services.lab_orchestrator import orchestrator

async def container_reaper_loop():
    while True:
        try:
            async with AsyncSessionLocal() as db:
                result = await db.execute(
                    select(LabSession).where(LabSession.status == SessionStatus.RUNNING)
                )
                active_sessions = result.scalars().all()
                now = datetime.utcnow()

                for session in active_sessions:
                    heartbeat_exists = await redis_client.exists(f"lab:heartbeat:{session.id}")
                    if session.expires_at <= now or not heartbeat_exists:
                        await orchestrator.terminate_session(session)
                        db.add(session)

                await db.commit()
        except Exception as exc:
            print(f"[Reaper Error] {exc}")

        await asyncio.sleep(30)