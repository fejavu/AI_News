"""调度入口。全量和热点跟进共用一把锁，避免两轮叠在一起。"""
from app.search.pipeline import ROUND_LOCK, run_full, run_hot
from app.utils.logger import logger


async def run_full_round() -> dict:
    """每 30 分钟的全量轮。上一轮还在跑就跳过。"""
    if ROUND_LOCK.locked():
        logger.info("搜索轮次仍在执行，跳过全量")
        return {"skipped": True}
    return await run_full()


async def run_hot_round() -> dict:
    """每 5 分钟的热点跟进。"""
    if ROUND_LOCK.locked():
        logger.info("搜索轮次仍在执行，跳过热点跟进")
        return {"skipped": True}
    return await run_hot()
