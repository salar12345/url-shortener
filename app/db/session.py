from typing import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy import event
from app.core.setting import settings

engine: AsyncEngine = create_async_engine(
    settings.PG_DSN,
    echo=settings.ENV_SETTING == "dev",
    future=True,
    pool_size=10,
    max_overflow=20,
    pool_timeout=30,
    poolclass=None
)


@event.listens_for(engine.sync_engine, "connect")
def connect(dbapi_connection, connection_record):
    print("New DB connection created")


@event.listens_for(engine.sync_engine, "checkout")
def checkout(dbapi_connection, connection_record, connection_proxy):
    print("Connection checked out from pool")


@event.listens_for(engine.sync_engine, "checkin")
def checkin(dbapi_connection, connection_record):
    print("Connection returned to pool")


AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    expire_on_commit=False,
)


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
        except Exception:
            await session.rollback()
            raise
