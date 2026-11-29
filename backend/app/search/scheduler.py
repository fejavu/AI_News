"""Search 调度：全量约 30 分钟，热点约 5 分钟。"""
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.utils.logger import logger


class SearchScheduler:
    """只注册 DeepSeek Search 任务。"""

    def __init__(self) -> None:
        self.scheduler = AsyncIOScheduler(timezone="Asia/Shanghai")
        self._running = False

    def _add_jobs(self) -> None:
        from app.search.jobs import run_full_round, run_hot_round

        self.scheduler.add_job(
            run_full_round,
            trigger=IntervalTrigger(minutes=30),
            id="search_full",
            max_instances=1,
            coalesce=True,
            replace_existing=True,
        )
        self.scheduler.add_job(
            run_hot_round,
            trigger=IntervalTrigger(minutes=5),
            id="search_hot",
            max_instances=1,
            coalesce=True,
            replace_existing=True,
        )

    def start(self) -> None:
        if not self._running:
            self._add_jobs()
            self.scheduler.start()
            self._running = True
            logger.info("APScheduler 已启动（Search 全量 30 分钟 / 热点 5 分钟）")

    def shutdown(self) -> None:
        if self._running:
            self.scheduler.shutdown(wait=False)
            self._running = False
            logger.info("APScheduler 调度器已停止")

    @property
    def running(self) -> bool:
        return self._running


scheduler = SearchScheduler()
