from __future__ import annotations

import uuid
from typing import AsyncGenerator

import pytest
from sqlalchemy import Column, MetaData, Table
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.models.domain import Base
from app.ene.models import ene_models  # noqa: F401


@pytest.fixture
async def db_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Provides an isolated SQLite/in-memory or test Postgres async session with a minimal
    stub `lab_sessions` parent table so foreign keys validate without touching production DBs.
    """
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)

    # Register minimal stub parent table if not already present in Base.metadata
    if "lab_sessions" not in Base.metadata.tables:
        Table("lab_sessions", Base.metadata, Column("id", PGUUID(as_uuid=True), primary_key=True))

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)
    async with session_factory() as session:
        yield session

    await engine.dispose()


@pytest.fixture
def sample_session_id() -> uuid.UUID:
    return uuid.uuid4()
