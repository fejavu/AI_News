"""回填事件标题/摘要：只调小模型，不跑 Search。

默认只处理「标题/摘要不合格」的事件（无标题、思考链泄漏、过长等）；
--all 重做全部事件（仍会跳过小模型输出不合格的，保留原标题并打 warning）。
用法：
    python scripts/backfill_titles.py --dry-run     # 只看要处理多少条
    python scripts/backfill_titles.py               # 回填不合格的
    python scripts/backfill_titles.py --all         # 全部重做
"""
import argparse
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlalchemy import select

from app.database import AsyncSessionLocal, close_db
from app.models import Event, NewsItem
from app.search import small_model
from app.search.small_model import is_valid_summary, is_valid_title
from app.utils.logger import logger


def why_bad(event: Event) -> str:
    if not event.title:
        return "no_title"
    if not is_valid_title(event.title):
        return "bad_title"
    if not is_valid_summary(event.summary or ""):
        return "bad_summary"
    return ""


async def articles_for(session, event_id: str) -> list[dict]:
    rows = await session.execute(
        select(NewsItem)
        .where(NewsItem.event_id == event_id)
        .order_by(NewsItem.rerank_score.desc())
        .limit(8)
    )
    return [
        {"title": item.title, "summary": item.summary or ""}
        for item in rows.scalars().all()
    ]


async def main() -> int:
    try:
        return await _run()
    finally:
        await close_db()


async def _run() -> int:
    parser = argparse.ArgumentParser(description="回填事件标题/摘要（只调小模型）")
    parser.add_argument("--all", action="store_true", help="全部事件重做（默认只做不合格的）")
    parser.add_argument("--dry-run", action="store_true", help="只统计不调用")
    parser.add_argument("--limit", type=int, default=0, help="最多处理多少条（0 为不限）")
    parser.add_argument("--sleep", type=float, default=0.3, help="每次调用后间隔秒数")
    args = parser.parse_args()

    if not small_model.configured():
        logger.error("小模型未配置（SMALL_MODEL_API_KEY/BASE_URL/NAME），退出")
        return 2

    async with AsyncSessionLocal() as session:
        events = (await session.execute(select(Event).order_by(Event.id))).scalars().all()
        targets = [(ev, "") if args.all else (ev, why_bad(ev)) for ev in events]
        targets = [(ev, reason) for ev, reason in targets if args.all or reason]
        if args.limit > 0:
            targets = targets[: args.limit]
        stats: dict[str, int] = {}
        for ev, reason in targets:
            stats[reason or "all"] = stats.get(reason or "all", 0) + 1
        logger.info(
            f"事件总数={len(events)} 待处理={len(targets)} 原因分布={stats}"
        )
        if args.dry_run:
            return 0

        updated = 0
        rejected = 0
        for idx, (ev, _reason) in enumerate(targets, 1):
            articles = await articles_for(session, ev.id)
            if not articles:
                logger.warning(f"[{idx}/{len(targets)}] {ev.id} 没有关联报道，跳过")
                continue
            generated = await small_model.title_and_summary(articles)
            if not generated:
                rejected += 1
                logger.warning(
                    f"[{idx}/{len(targets)}] {ev.id} 小模型输出不合格，保留原标题: "
                    f"{(ev.title or '')[:40]!r}"
                )
                if args.sleep:
                    await asyncio.sleep(args.sleep)
                continue
            old_title = (ev.title or "")[:40]
            ev.title = generated["title"]
            ev.summary = generated["summary"]
            await session.commit()
            updated += 1
            logger.info(f"[{idx}/{len(targets)}] {ev.id} 已更新: {old_title!r} -> {generated['title']!r}")
            if args.sleep:
                await asyncio.sleep(args.sleep)

        logger.info(f"回填完成：更新 {updated}，保留原样 {rejected}，目标 {len(targets)}")
        return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
