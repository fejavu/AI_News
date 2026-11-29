"""Pydantic 请求/响应模型。"""
from typing import Any, Generic, List, Optional, TypeVar

from pydantic import BaseModel

T = TypeVar("T")


class ApiResponse(BaseModel, Generic[T]):
    code: int = 0
    message: str = "success"
    data: Optional[T] = None


class NewsItemOut(BaseModel):
    id: str
    title: str
    summary: str
    category: str
    source_name: str
    source_url: str
    source_type: str
    published_at: int
    collected_at: int
    companies: Optional[Any] = None
    is_headline: int = 0


class NewsPageOut(BaseModel):
    items: List[NewsItemOut]
    total: int
    page: int
    page_size: int
    has_more: bool
    last_updated_at: Optional[int] = None


class HealthOut(BaseModel):
    status: str
    version: str
    mysql_connected: bool
    scheduler_running: bool
    news_count: int
