"""调度入口。全量和热点跟进共用一把轮次锁（锁在 pipeline.run_full/run_hot 内持有），
避免两轮叠在一起；这里只做廉价的前置判断。"""
from app.config import settings
from app.search.pipeline import ROUND_LOCK, run_full, run_hot
from app.utils.logger import logger


async def run_full_round() -> dict:
    """全量轮。上一轮还在跑就跳过。"""
    if ROUND_LOCK.locked():
        logger.info("搜索轮次仍在执行，跳过全量")
        return {"skipped": True}
    return await run_full()


async def run_hot_round() -> dict:
    """热点跟进。默认关闭（SEARCH_HOT_ENABLED=0）。"""
    if not settings.search_hot_enabled:
        logger.info("热点跟进已关闭，跳过")
        return {"skipped": True, "reason": "hot_disabled"}
    if ROUND_LOCK.locked():
        logger.info("搜索轮次仍在执行，跳过热点跟进")
        return {"skipped": True}
    return await run_hot()
