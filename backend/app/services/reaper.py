import asyncio
from datetime import datetime
from sqlalchemy import select
from app.db.session import AsyncSessionLocal
from app.models.domain import LabSession, SessionStatus, User
from app.core.rate_limit import redis_client
from app.services.lab_orchestrator import orchestrator
from app.api.v1.billing import get_user_compute_usage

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
                    quota_exhausted = False
                    user_res = await db.execute(select(User).where(User.id == session.user_id))
                    user = user_res.scalar_one_or_none()
                    if user:
                        usage = await get_user_compute_usage(db, user)
                        if not usage["is_unlimited"] and usage["remaining_minutes"] <= 0:
                            quota_exhausted = True

                    if session.expires_at <= now or not heartbeat_exists or quota_exhausted:
                        await orchestrator.terminate_session(session)
                        db.add(session)

                await db.commit()
        except Exception as exc:
            print(f"[Reaper Error] {exc}")

        await asyncio.sleep(30)
