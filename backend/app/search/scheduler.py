"""Search 调度：全量默认每 3 小时；热点默认关闭。"""
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.config import settings
from app.utils.logger import logger


class SearchScheduler:
    """只注册 DeepSeek Search 任务。"""

    def __init__(self) -> None:
        self.scheduler = AsyncIOScheduler(timezone="Asia/Shanghai")
        self._running = False

    def _add_jobs(self) -> None:
        from app.search.jobs import run_full_round, run_hot_round

        hours = max(1, int(settings.search_full_interval_hours or 3))
        self.scheduler.add_job(
            run_full_round,
            trigger=IntervalTrigger(hours=hours),
            id="search_full",
            max_instances=1,
            coalesce=True,
            replace_existing=True,
        )
        if settings.search_hot_enabled:
            self.scheduler.add_job(
                run_hot_round,
                trigger=IntervalTrigger(minutes=5),
                id="search_hot",
                max_instances=1,
                coalesce=True,
                replace_existing=True,
            )
            logger.info(f"APScheduler：全量每 {hours} 小时；热点已开启（5 分钟）")
        else:
            logger.info(f"APScheduler：全量每 {hours} 小时；热点已关闭")

    def start(self) -> None:
        if not self._running:
            self._add_jobs()
            self.scheduler.start()
            self._running = True
            for job in self.scheduler.get_jobs():
                logger.info(f"APScheduler 已注册 {job.id}，下次运行：{job.next_run_time}")

    def shutdown(self) -> None:
        if self._running:
            self.scheduler.shutdown(wait=False)
            self._running = False
            logger.info("APScheduler 调度器已停止")

    @property
    def running(self) -> bool:
        return self._running


scheduler = SearchScheduler()
