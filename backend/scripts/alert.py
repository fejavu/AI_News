"""简单邮件告警脚本（可选）。

检查 crawl_logs 中每个来源是否连续失败 >=3 次，若是则通过 SMTP 发送告警邮件。
SMTP 配置从环境变量读取。

用法：
    python -m scripts.alert
可由 cron 每日调用，或集成进调度器。
"""
import asyncio
import smtplib
import sys
from email.mime.text import MIMEText
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select  # noqa: E402

from app.config import settings  # noqa: E402
from app.database import AsyncSessionLocal  # noqa: E402
from app.models import CrawlLog  # noqa: E402
from app.utils.logger import logger  # noqa: E402

FAIL_THRESHOLD = 3  # 连续失败阈值


def send_email(subject: str, body: str) -> bool:
    """通过 SMTP_SSL 发送告警邮件，成功返回 True。"""
    if not settings.alert_smtp_host:
        logger.warning("未配置 SMTP，跳过邮件发送")
        return False
    try:
        msg = MIMEText(body, "plain", "utf-8")
        msg["Subject"] = subject
        msg["From"] = settings.alert_mail_from or settings.alert_smtp_user
        msg["To"] = settings.alert_mail_to

        with smtplib.SMTP_SSL(settings.alert_smtp_host, settings.alert_smtp_port) as server:
            server.login(settings.alert_smtp_user, settings.alert_smtp_password)
            server.send_message(msg)
        logger.info("告警邮件已发送")
        return True
    except Exception as e:  # noqa: BLE001
        logger.error(f"邮件发送失败: {e}")
        return False


async def check_consecutive_failures() -> tuple[list[str], list[str]]:
    """查询连续失败 / 连续降级（partial）>= 阈值的来源。

    返回 (连续失败来源, 连续降级来源)。
    """
    async with AsyncSessionLocal() as session:
        # 取最近若干条日志，按 source_id 分组
        rows = await session.execute(
            select(CrawlLog.source_id, CrawlLog.status)
            .order_by(CrawlLog.started_at.desc())
            .limit(500)
        )
    from collections import defaultdict, deque

    recent: dict[str, deque] = defaultdict(lambda: deque(maxlen=FAIL_THRESHOLD))
    for sid, status in rows.all():
        if sid:
            recent[sid].append(status)

    failed, degraded = [], []
    for sid, statuses in recent.items():
        if len(statuses) < FAIL_THRESHOLD:
            continue
        if all(s == "failed" for s in statuses):
            failed.append(sid)
        elif all(s in ("partial", "failed") for s in statuses):
            degraded.append(sid)
    return failed, degraded


async def main() -> None:
    failed_sources, degraded_sources = await check_consecutive_failures()
    if not failed_sources and not degraded_sources:
        logger.info("无连续失败/降级来源，无需告警")
        return
    parts = []
    if failed_sources:
        parts.append(
            f"连续 {FAIL_THRESHOLD} 次采集失败：\n" + "\n".join(failed_sources)
        )
    if degraded_sources:
        parts.append(
            f"requires_render 来源连续降级（渲染回退普通抓取）>= {FAIL_THRESHOLD} 次：\n"
            + "\n".join(degraded_sources)
        )
    subject = (
        f"[AI-Express] 采集告警：{len(failed_sources)} 失败 / "
        f"{len(degraded_sources)} 降级"
    )
    body = "\n\n".join(parts)
    logger.warning(subject)
    send_email(subject, body)


if __name__ == "__main__":
    asyncio.run(main())
