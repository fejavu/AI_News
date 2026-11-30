"""FastAPI 路由。

所有接口前缀 /api，统一响应 {code, message, data}。
管理接口 /api/admin/* 需通过 X-Admin-Token 请求头鉴权。
"""
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.database import check_mysql, get_db
from app.search.scheduler import scheduler
from app.services.event_service import get_event, list_events_by_date
from app.services.news_service import (
    count_news,
    get_last_updated_at,
    get_latest,
    get_news,
    list_dates,
    list_news_by_date,
)
from app.utils.helpers import is_valid_date_str, today_str
from app.utils.logger import logger

router = APIRouter(prefix="/api")


def ok(data=None, message: str = "success") -> dict:
    return {"code": 0, "message": message, "data": data}


def err(code: int, message: str, data=None) -> dict:
    return {"code": code, "message": message, "data": data}


async def verify_admin(x_admin_token: Optional[str] = Header(default=None)) -> None:
    if not settings.admin_token:
        logger.warning("管理接口被访问但未配置 ADMIN_TOKEN，拒绝")
        raise HTTPException(status_code=503, detail="管理接口未启用：请先配置 ADMIN_TOKEN")
    if x_admin_token != settings.admin_token:
        raise HTTPException(status_code=403, detail="管理令牌无效")


@router.get("/health")
async def health(db: AsyncSession = Depends(get_db)):
    mysql_ok = await check_mysql()
    news_count = await count_news(db)
    return ok(
        {
            "status": "ok",
            "version": settings.app_version,
            "mysql_connected": mysql_ok,
            "scheduler_running": scheduler.running,
            "news_count": news_count,
        }
    )


@router.get("/news")
async def query_news(
    date: Optional[str] = Query(default=None, description="YYYY-MM-DD，缺省为今天"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    date = date or today_str()
    if not is_valid_date_str(date):
        return err(400, "日期格式应为 YYYY-MM-DD")
    data = await list_news_by_date(db, date, page, page_size)
    return ok(data)


@router.get("/news/dates")
async def news_dates(db: AsyncSession = Depends(get_db)):
    dates = await list_dates(db, days=30)
    return ok({"dates": dates})


@router.get("/news/latest")
async def news_latest(db: AsyncSession = Depends(get_db)):
    items = await get_latest(db, limit=5)
    last = await get_last_updated_at(db)
    return ok({"items": items, "last_updated_at": last})


@router.get("/news/{news_id}")
async def news_detail(news_id: str, db: AsyncSession = Depends(get_db)):
    item = await get_news(db, news_id)
    if not item:
        return err(404, "新闻不存在")
    return ok(item)


@router.get("/events")
async def query_events(
    date: Optional[str] = Query(default=None, description="YYYY-MM-DD，缺省为今天"),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    date = date or today_str()
    if not is_valid_date_str(date):
        return err(400, "日期格式应为 YYYY-MM-DD")
    return ok(await list_events_by_date(db, date, page, page_size))


@router.get("/events/{event_id}")
async def event_detail(event_id: str, db: AsyncSession = Depends(get_db)):
    item = await get_event(db, event_id)
    if not item:
        return err(404, "事件不存在")
    return ok(item)


@router.post("/admin/search/{mode}", dependencies=[Depends(verify_admin)])
async def trigger_search(mode: str):
    """手动触发搜索。mode 为 full 或 hot（hot 需 SEARCH_HOT_ENABLED=1）。"""
    from app.search.jobs import run_full_round, run_hot_round

    if mode not in ("full", "hot"):
        return err(400, "mode 必须是 full 或 hot")
    if mode == "hot" and not settings.search_hot_enabled:
        return err(400, "热点已关闭：请将 SEARCH_HOT_ENABLED=1 后再触发")
    try:
        runner = run_full_round if mode == "full" else run_hot_round
        return ok(await runner(), f"{mode} 搜索已完成")
    except Exception as e:  # noqa: BLE001
        logger.error(f"搜索触发失败: {e}")
        return err(500, f"搜索失败: {e}")
