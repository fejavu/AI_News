"""把 MariaDB `events.centroid` 导入 Qdrant。

用法（在 backend/ 下，需已起 Qdrant，且本机可连库）：

    python -m scripts.migrate_centroids_to_qdrant

不会调用 Search。本机可不长期保留 Qdrant；演示完可 docker compose stop。
"""
from __future__ import annotations

import asyncio
import sys

from sqlalchemy import select

from app.database import AsyncSessionLocal, close_db
from app.models import Event
from app.search import qdrant_store
from app.search.qdrant_store import VECTOR_SIZE
from app.utils.logger import logger


async def main() -> int:
    client = qdrant_store.get_client()
    if client is None:
        logger.error("Qdrant 不可用：请先 docker compose up -d qdrant，并检查 QDRANT_URL")
        return 1

    ok = 0
    skip = 0
    async with AsyncSessionLocal() as session:
        rows = await session.execute(select(Event))
        events = list(rows.scalars().all())

    for event in events:
        vec = event.centroid or []
        if not vec:
            skip += 1
            continue
        if len(vec) != VECTOR_SIZE:
            logger.warning(
                f"跳过维数不匹配 event={event.id} dim={len(vec)} expect={VECTOR_SIZE}"
            )
            skip += 1
            continue
        if qdrant_store.upsert_centroid(
            event.id,
            [float(x) for x in vec],
            industry=event.industry or "",
            category=event.category or "",
        ):
            ok += 1
        else:
            skip += 1

    logger.info(f"迁移完成：写入 {ok}，跳过 {skip}，合计 {len(events)}")
    await close_db()
    return 0 if ok or skip == len(events) else 1


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
