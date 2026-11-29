"""搜索结果入库：去重、聚类、写成事件。"""
import asyncio
from datetime import datetime
from typing import List, Optional
from urllib.parse import urlparse

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import AsyncSessionLocal
from app.models import CrawlLog, Event, NewsItem
from app.pipeline.classifier import classify
from app.pipeline.dedup import content_hash, is_content_duplicate, is_url_duplicate
from app.search import client as search_client
from app.search import small_model
from app.search.cluster import should_attach
from app.search.embedder import dot, embed_text, get_embedder
from app.search.filters import reject_reason
from app.search.names import fresh_names, parse_published_ms
from app.search.queries import COMPANIES, full_queries
from app.utils.helpers import CST, make_news_id, normalize_url, now_ms, sha256_hex
from app.utils.logger import logger

ROUND_LOCK = asyncio.Lock()
_EMBED = None


def _vector(text: str):
    global _EMBED
    if _EMBED is None:
        _EMBED = get_embedder()
    return _EMBED.embed(text)


def entities_in(title: str, company: Optional[str] = None) -> set:
    """从标题里找出关注公司。查询自带的公司名也算。"""
    found = set()
    lower = (title or "").lower()
    for _industry, display, search_name in COMPANIES:
        if display.lower() in lower or search_name.lower() in lower:
            found.add(display.lower())
    if company:
        found.add(company.lower())
    return found


async def run_full() -> dict:
    """跑完 72 条全量查询。锁由 jobs 层持有。"""
    queries = full_queries()
    return await _run_queries(queries, "search-full")


async def run_hot() -> dict:
    """最多 5 条热点跟进。没有新名字就跳过。锁由 jobs 层持有。"""
    async with AsyncSessionLocal() as session:
        since = now_ms() - 10 * 60 * 1000
        rows = await session.execute(
            select(NewsItem.title, NewsItem.industry).where(NewsItem.collected_at >= since)
        )
        pairs = rows.all()
    titles = [row[0] for row in pairs]
    names = fresh_names(titles)
    if not names:
        logger.info("热点跟进没有新名字，跳过")
        return {"queries": 0, "new_items": 0, "skipped": True}
    industry = pairs[0][1] if pairs and pairs[0][1] else "other"
    day = datetime.now(tz=CST).strftime("%Y-%m-%d")
    suffix = f" after:{day} lang:zh,en -招聘 -广告"
    queries = []
    for name in names:
        query = name + suffix
        if len(query) > 128:
            continue
        queries.append(
            {
                "kind": "hot",
                "industry": industry,
                "category": None,
                "company": name,
                "stem": name,
                "query": query,
            }
        )
    return await _run_queries(queries, "search-hot")


async def _run_queries(queries: List[dict], source_id: str) -> dict:
    if not settings.deepseek_api_key:
        logger.error("未配置 DEEPSEEK_API_KEY，跳过本轮搜索")
        return {"queries": len(queries), "new_items": 0, "skipped": True, "reason": "no_key"}
    started = now_ms()
    new_items = 0
    duplicates = 0
    filtered = 0
    failed = 0
    sem = asyncio.Semaphore(settings.search_concurrency)
    async with search_client_http() as http:
        async def one(spec: dict) -> List[dict]:
            async with sem:
                try:
                    results = await search_client.search(spec["query"], client=http)
                except Exception as exc:  # noqa: BLE001
                    logger.warning(f"查询失败 {spec['stem']}: {exc}")
                    return []
                return [_with_spec(item, spec) for item in results]

        groups = await asyncio.gather(*(one(spec) for spec in queries))
    flat = [item for group in groups for item in group]
    async with AsyncSessionLocal() as session:
        events = await _load_recent_events(session)
        for item in flat:
            try:
                outcome = await _save_hit(session, item, events)
            except Exception as exc:  # noqa: BLE001
                await session.rollback()
                failed += 1
                logger.warning(f"入库失败 {item.get('url')}: {exc}")
                continue
            if outcome == "new":
                new_items += 1
            elif outcome == "filtered":
                filtered += 1
            else:
                duplicates += 1
            await session.commit()
        await _write_log(session, source_id, started, new_items, duplicates, failed)
        await session.commit()
    summary = {
        "queries": len(queries),
        "results": len(flat),
        "new_items": new_items,
        "duplicates": duplicates,
        "filtered": filtered,
        "failed": failed,
    }
    logger.info(f"{source_id} 完成: {summary}")
    return summary


def search_client_http():
    """共用一个 httpx 客户端。放在函数里，避免模块导入时就建连接。"""
    import httpx

    return httpx.AsyncClient(timeout=settings.search_timeout)


def _with_spec(item: dict, spec: dict) -> dict:
    merged = dict(item)
    merged["_spec"] = spec
    return merged


async def _load_recent_events(session: AsyncSession) -> List[Event]:
    since = now_ms() - 72 * 60 * 60 * 1000
    rows = await session.execute(select(Event).where(Event.latest_published_at >= since))
    return list(rows.scalars().all())


async def _save_hit(session: AsyncSession, item: dict, events: List[Event]) -> str:
    spec = item["_spec"]
    url = normalize_url(item.get("url") or "")
    if not url:
        return "dup"
    title = (item.get("title") or "")[:500]
    summary = item.get("summary") or item.get("snippet") or ""
    published = parse_published_ms(item.get("date"))
    has_date = published is not None
    rerank = float(item.get("rerank_score") or 0)
    authority = item.get("authority")
    authority_value = int(authority) if authority is not None else None
    reason = reject_reason(
        rerank,
        authority_value,
        published,
        now_ms(),
        settings.search_min_rerank,
        settings.search_min_authority,
        settings.search_lookback_days,
    )
    if reason:
        return "filtered"
    category = spec.get("category") or classify(title, summary, None)
    industry = spec.get("industry") or "other"
    company = spec.get("company")
    if await is_url_duplicate(session, url):
        await _prefer_higher_rerank(session, url, rerank, industry, category, company, title)
        return "dup"
    digest = content_hash(title + summary)
    if await is_content_duplicate(session, digest):
        return "dup"

    collected = now_ms()
    news_id = make_news_id("search", url)
    site = item.get("site_name") or urlparse(url).netloc
    row = NewsItem(
        id=news_id,
        title=title or url,
        summary=summary[:4000],
        content=(item.get("content") or "")[:8000] or None,
        category=category,
        industry=industry,
        source_name=(site or "网页")[:200],
        source_url=url[:1000],
        source_type="search",
        published_at=published or collected,
        collected_at=collected,
        companies=[company] if company else [],
        content_hash=digest or None,
        rerank_score=rerank,
        authority=item.get("authority"),
        has_date=1 if has_date else 0,
        query_key=(spec.get("stem") or "")[:200],
    )
    session.add(row)
    if has_date:
        await _cluster(session, row, events)
    return "new"


async def _prefer_higher_rerank(
    session: AsyncSession,
    url: str,
    rerank: float,
    industry: str,
    category: str,
    company: Optional[str],
    title: str,
) -> None:
    result = await session.execute(select(NewsItem).where(NewsItem.source_url == url).limit(1))
    existing = result.scalar_one_or_none()
    if existing is None or (existing.rerank_score or 0) >= rerank:
        return
    existing.industry = industry
    existing.category = category
    existing.rerank_score = rerank
    if company:
        existing.companies = [company]
    if title:
        existing.title = title


async def _cluster(session: AsyncSession, row: NewsItem, events: List[Event]) -> None:
    vector = _vector(embed_text(row.title, row.summary or ""))
    entities = entities_in(row.title, (row.companies or [None])[0])
    best = None
    best_sim = -1.0
    for event in events:
        centroid = event.centroid or []
        if not centroid:
            continue
        sim = dot(vector, centroid)
        if sim > best_sim:
            best, best_sim = event, sim
    llm_same = None
    if best is not None and 0.75 <= best_sim < 0.90:
        llm_same = await small_model.same_event(
            embed_text(row.title, row.summary or ""),
            best.provisional_title or "",
        )
    attach = best is not None and should_attach(
        best_sim,
        row.published_at,
        best.latest_published_at,
        entities,
        set(best.entities or []),
        llm_same,
    )
    if attach and best is not None:
        _attach(best, row, vector, entities)
        row.event_id = best.id
    else:
        event = _new_event(row, vector, entities)
        session.add(event)
        events.append(event)
        row.event_id = event.id
    target_id = row.event_id
    target = next((ev for ev in events if ev.id == target_id), None)
    if target is not None:
        await _fill_title(target, row)


def _new_event(row: NewsItem, vector: List[float], entities: set) -> Event:
    event = Event(
        id=sha256_hex("event::" + row.id)[:16],
        industry=row.industry or "other",
        category=row.category,
        provisional_title=row.title,
        title=None,
        summary="",
        latest_published_at=row.published_at,
        first_published_at=row.published_at,
        report_count=1,
        lead_rerank=row.rerank_score or 0,
        centroid=vector,
        entities=sorted(entities),
        created_at=now_ms(),
        updated_at=now_ms(),
    )
    return event


def _attach(event: Event, row: NewsItem, vector: List[float], entities: set) -> None:
    previous = event.centroid or vector
    event.centroid = [((a or 0) + b) / 2 for a, b in zip(previous, vector)]
    norm = sum(v * v for v in event.centroid) ** 0.5 or 1.0
    event.centroid = [v / norm for v in event.centroid]
    event.report_count = (event.report_count or 0) + 1
    event.entities = sorted(set(event.entities or []) | entities)
    event.updated_at = now_ms()
    if row.published_at >= (event.latest_published_at or 0):
        event.latest_published_at = row.published_at
    if row.published_at < (event.first_published_at or row.published_at):
        event.first_published_at = row.published_at
    if (row.rerank_score or 0) > (event.lead_rerank or 0):
        event.lead_rerank = row.rerank_score
        event.provisional_title = row.title
        event.industry = row.industry or event.industry
        event.category = row.category


async def _fill_title(event: Event, row: NewsItem) -> None:
    generated = await small_model.title_and_summary(
        [{"title": row.title, "summary": row.summary}]
    )
    if not generated:
        return
    event.title = generated["title"]
    event.summary = generated["summary"]


async def _write_log(
    session: AsyncSession,
    source_id: str,
    started: int,
    new_items: int,
    duplicates: int,
    failed: int,
) -> None:
    finished = now_ms()
    session.add(
        CrawlLog(
            source_id=source_id[:32],
            started_at=started,
            finished_at=finished,
            duration_ms=finished - started,
            status="failed" if failed and not new_items else "success",
            pages_fetched=new_items + duplicates,
            new_items=new_items,
            duplicate_items=duplicates,
            error_message=f"failed={failed}" if failed else None,
        )
    )
