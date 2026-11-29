"""数据库初始化脚本：连接 MySQL 并创建所有表。

用法：
    python -m scripts.init_db
或：
    python scripts/init_db.py
"""
import asyncio
import sys
from pathlib import Path

# 允许从 scripts 目录直接运行时找到 app 包
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database import engine  # noqa: E402
from app.utils.logger import logger  # noqa: E402


async def _ensure_columns() -> None:
    """为已有库补充新增列（免手动 ALTER）。

    create_all 不会修改已存在的表，因此 news_items.content 这类后加列
    通过 information_schema 检查 + ALTER TABLE 补齐。
    """
    from sqlalchemy import text

    async with engine.begin() as conn:
        rows = await conn.execute(
            text(
                "SELECT COLUMN_NAME FROM information_schema.COLUMNS "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'news_items'"
            )
        )
        cols = {r[0] for r in rows.all()}
        alters = {
            "content": "ADD COLUMN content TEXT NULL COMMENT '正文快照'",
            "industry": "ADD COLUMN industry VARCHAR(32) NULL COMMENT 'ai/semiconductor/embodied/other'",
            "event_id": "ADD COLUMN event_id VARCHAR(64) NULL COMMENT '所属事件'",
            "rerank_score": "ADD COLUMN rerank_score FLOAT NULL COMMENT 'Search 相关分'",
            "authority": "ADD COLUMN authority INT NULL COMMENT 'Search 权威等级'",
            "has_date": "ADD COLUMN has_date TINYINT NOT NULL DEFAULT 1 COMMENT '是否有发布时间'",
            "query_key": "ADD COLUMN query_key VARCHAR(200) NULL COMMENT '命中的查询主干'",
        }
        for name, clause in alters.items():
            if name not in cols:
                await conn.execute(text(f"ALTER TABLE news_items {clause}"))
                logger.info(f"已补充列 news_items.{name}")


async def main() -> None:
    """建表主流程。"""
    from app import models  # noqa: F401,E402 确保模型注册

    async with engine.begin() as conn:
        await conn.run_sync(models.Base.metadata.create_all)
    await _ensure_columns()
    logger.info("数据库表创建完成")
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
