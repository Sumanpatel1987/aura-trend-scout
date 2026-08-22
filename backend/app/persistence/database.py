from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from ..config import get_settings
from .entities import Base

engine=create_async_engine(get_settings().database_url)
session_factory=async_sessionmaker(engine,expire_on_commit=False)

async def init_database():
    async with engine.begin() as conn:
        await conn.exec_driver_sql("PRAGMA foreign_keys=ON")
        await conn.run_sync(Base.metadata.create_all)
        await conn.exec_driver_sql("PRAGMA optimize")
