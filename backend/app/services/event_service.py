"""事件查询。首页按最新一篇报道所在的日期过滤，同一事件只出现一次。"""
from typing import Optional

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Event, NewsItem
from app.utils.helpers import date_str_to_ms_range


async def list_events_by_date(
    session: AsyncSession, date: str, page: int = 1, page_size: int = 20
) -> dict:
    """某一天有更新的事件。行业为 other 的不进首页。"""
    start_ms, end_ms = date_str_to_ms_range(date)
    base = select(Event).where(
        Event.latest_published_at >= start_ms,
        Event.latest_published_at < end_ms,
        Event.industry != "other",
    )
    total = await session.scalar(select(func.count()).select_from(base.subquery())) or 0
    stmt = (
        base.order_by(Event.latest_published_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    rows = (await session.execute(stmt)).scalars().all()
    return {
        "items": [_event_out(ev) for ev in rows],
        "total": total,
        "page": page,
        "page_size": page_size,
        "has_more": page * page_size < total,
    }


async def get_event(session: AsyncSession, event_id: str) -> Optional[dict]:
    """事件详情，附上挂着的报道。"""
    event = await session.get(Event, event_id)
    if event is None:
        return None
    articles = (
        await session.execute(
            select(NewsItem)
            .where(NewsItem.event_id == event_id)
            .order_by(NewsItem.rerank_score.desc())
        )
    ).scalars().all()
    data = _event_out(event)
    data["articles"] = [
        {
            "id": art.id,
            "title": art.title,
            "summary": art.summary,
            "source_name": art.source_name,
            "source_url": art.source_url,
            "published_at": art.published_at,
            "rerank_score": art.rerank_score,
        }
        for art in articles
    ]
    return data


def _event_out(event: Event) -> dict:
    """小模型还没写标题时，用权威分最高那篇的原标题顶上，并标明 title_pending。"""
    return {
        "id": event.id,
        "title": event.title or event.provisional_title,
        "title_pending": event.title is None,
        "summary": event.summary or "",
        "industry": event.industry,
        "category": event.category,
        "latest_published_at": event.latest_published_at,
        "first_published_at": event.first_published_at,
        "report_count": event.report_count,
    }
