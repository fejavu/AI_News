"""数据库连接层。

使用 SQLAlchemy 2.0 异步引擎 + aiomysql，内置连接池。
"""
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase

from app.config import settings
from app.utils.logger import logger

# 异步引擎
engine = create_async_engine(
    settings.database_url,
    pool_size=settings.db_pool_size,
    max_overflow=settings.db_max_overflow,
    pool_recycle=settings.db_pool_recycle,
    pool_pre_ping=False,  # 禁用：aiomysql 0.2.0 的 ping 与 SQLAlchemy 2.0.36 不兼容
    echo=False,
)

# 会话工厂
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)


class Base(DeclarativeBase):
    """ORM 声明式基类。"""


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """FastAPI 依赖注入：提供请求级数据库会话。"""
    async with AsyncSessionLocal() as session:
        yield session


@asynccontextmanager
async def session_scope() -> AsyncGenerator[AsyncSession, None]:
    """独立代码块使用的会话上下文（调度器、脚本中手动管理事务）。"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def check_mysql() -> bool:
    """健康检查：执行一次 SELECT 1，返回数据库是否连通。"""
    from sqlalchemy import text

    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
        return True
    except Exception as e:  # noqa: BLE001
        logger.error(f"MySQL 连接失败: {e}")
        return False


async def close_db() -> None:
    """关闭数据库引擎，释放连接池（优雅关闭时调用）。"""
    await engine.dispose()
    logger.info("数据库连接池已关闭")
