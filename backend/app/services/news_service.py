"""新闻查询（文章级）。写入由 Search 流水线完成。"""
from typing import List, Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import NewsItem
from app.utils.helpers import date_str_to_ms_range, ms_to_date_str, now_ms


async def list_news_by_date(
    session: AsyncSession, date: str, page: int = 1, page_size: int = 20
) -> dict:
    start_ms, end_ms = date_str_to_ms_range(date)
    base = select(NewsItem).where(
        NewsItem.published_at >= start_ms, NewsItem.published_at < end_ms
    )
    total = await session.scalar(select(func.count()).select_from(base.subquery())) or 0
    stmt = (
        base.order_by(NewsItem.published_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = await session.execute(stmt)
    items = rows.scalars().all()
    return {
        "items": [_to_out(i) for i in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "has_more": page * page_size < total,
        "last_updated_at": await get_last_updated_at(session),
    }


async def get_news(session: AsyncSession, news_id: str) -> Optional[dict]:
    item = await session.get(NewsItem, news_id)
    return _to_out(item) if item else None


async def list_dates(session: AsyncSession, days: int = 30) -> List[str]:
    since_ms = int((now_ms() / 1000 - days * 86400) * 1000)
    rows = await session.execute(
        select(NewsItem.published_at)
        .where(NewsItem.published_at >= since_ms)
        .order_by(NewsItem.published_at.desc())
    )
    return sorted({ms_to_date_str(r[0]) for r in rows.all()}, reverse=True)


async def get_latest(session: AsyncSession, limit: int = 5) -> List[dict]:
    rows = await session.execute(
        select(NewsItem).order_by(NewsItem.published_at.desc()).limit(limit)
    )
    return [_to_out(i) for i in rows.scalars().all()]


async def get_last_updated_at(session: AsyncSession) -> Optional[int]:
    return await session.scalar(select(func.max(NewsItem.collected_at)))


async def count_news(session: AsyncSession) -> int:
    return await session.scalar(select(func.count()).select_from(NewsItem)) or 0


def _to_out(i: NewsItem) -> dict:
    return {
        "id": i.id,
        "title": i.title,
        "summary": i.summary,
        "category": i.category,
        "industry": getattr(i, "industry", None),
        "source_name": i.source_name,
        "source_url": i.source_url,
        "source_type": i.source_type,
        "published_at": i.published_at,
        "collected_at": i.collected_at,
        "companies": i.companies,
        "is_headline": i.is_headline,
    }
