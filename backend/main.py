"""应用入口。

启动：建表 → FastAPI → Search 调度。
关闭：停调度、关数据库。
"""
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import router
from app.config import settings
from app.database import close_db, engine
from app.search.scheduler import scheduler
from app.utils.logger import logger


async def init_db() -> None:
    """启动时自动建表 + 补充新增列。"""
    from app import models  # noqa: F401
    from scripts.init_db import _ensure_columns

    async with engine.begin() as conn:
        await conn.run_sync(models.Base.metadata.create_all)
    await _ensure_columns()
    logger.info("数据库表已确认创建")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"启动 {settings.app_name} v{settings.app_version} (env={settings.app_env})")
    await init_db()
    scheduler.start()
    yield
    scheduler.shutdown()
    await close_db()
    logger.info("应用已优雅退出")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="AI 快报：DeepSeek Search 聚合 + 事件 API",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.include_router(router)
    return app


app = create_app()


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=(settings.app_env == "dev"),
    )
