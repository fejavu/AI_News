"""SQLAlchemy ORM 模型。

四张表：
- news_items：采集到的新闻条目
- events：同一件事的多篇报道
- sources：来源配置
- crawl_logs：每次采集的运行日志
"""
from typing import Optional

from sqlalchemy import (
    BigInteger,
    Float,
    Index,
    Integer,
    String,
    Text,
    JSON,
    SmallInteger,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class NewsItem(Base):
    """新闻条目表。"""

    __tablename__ = "news_items"

    # 主键：来源+原文URL 的 sha256 前16位
    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    # AI 摘要；空字符串表示待摘要队列处理中
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    # 正文快照（截断存储），供摘要 worker 离线生成摘要
    content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    # policy / product / invest / tech
    category: Mapped[str] = mapped_column(String(20), nullable=False)
    source_name: Mapped[str] = mapped_column(String(200), nullable=False)
    source_url: Mapped[str] = mapped_column(String(1000), nullable=False)
    # government / investor / company / research
    source_type: Mapped[str] = mapped_column(String(20), nullable=False)
    published_at: Mapped[int] = mapped_column(BigInteger, nullable=False)
    collected_at: Mapped[int] = mapped_column(BigInteger, nullable=False)
    companies: Mapped[list] = mapped_column(JSON, nullable=True)
    is_headline: Mapped[int] = mapped_column(SmallInteger, default=0)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=True)
    # ai / semiconductor / embodied / other
    industry: Mapped[Optional[str]] = mapped_column(String(32), nullable=True)
    event_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    rerank_score: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    authority: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    has_date: Mapped[int] = mapped_column(SmallInteger, default=1)
    query_key: Mapped[Optional[str]] = mapped_column(String(200), nullable=True)

    __table_args__ = (
        Index("idx_published_at", "published_at"),
        Index("idx_category", "category"),
        Index("idx_source_url", "source_url"),
        Index("idx_content_hash", "content_hash"),
        Index("idx_event_id", "event_id"),
        Index("idx_industry", "industry"),
    )


class Event(Base):
    """一件事。多篇报道挂在同一个 event_id 上。"""

    __tablename__ = "events"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    industry: Mapped[str] = mapped_column(String(32), nullable=False)
    category: Mapped[str] = mapped_column(String(20), nullable=False)
    # 权威分最高那篇的原标题。小模型写好标题前，接口用它顶上。
    provisional_title: Mapped[str] = mapped_column(String(500), nullable=False)
    title: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    latest_published_at: Mapped[int] = mapped_column(BigInteger, nullable=False)
    first_published_at: Mapped[int] = mapped_column(BigInteger, nullable=False)
    report_count: Mapped[int] = mapped_column(Integer, default=1)
    lead_rerank: Mapped[float] = mapped_column(Float, default=0)
    centroid: Mapped[list] = mapped_column(JSON, nullable=True)
    entities: Mapped[list] = mapped_column(JSON, nullable=True)
    created_at: Mapped[int] = mapped_column(BigInteger, nullable=True)
    updated_at: Mapped[int] = mapped_column(BigInteger, nullable=True)

    __table_args__ = (
        Index("idx_event_latest", "latest_published_at"),
        Index("idx_event_industry", "industry"),
    )


class Source(Base):
    """来源配置表（支持热更新）。"""

    __tablename__ = "sources"

    source_id: Mapped[str] = mapped_column(String(32), primary_key=True)
    source_name: Mapped[str] = mapped_column(String(200), nullable=False)
    country: Mapped[str] = mapped_column(String(50), nullable=True)
    source_type: Mapped[str] = mapped_column(String(20), nullable=False)
    # P0 / P1 / P2
    priority: Mapped[str] = mapped_column(String(10), nullable=False)
    official_url: Mapped[str] = mapped_column(String(500), nullable=True)
    rss_or_api_url: Mapped[str] = mapped_column(String(1000), nullable=True)
    crawl_frequency_minutes: Mapped[int] = mapped_column(Integer, nullable=False)
    keywords: Mapped[str] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(20), nullable=True)
    sub_category: Mapped[str] = mapped_column(String(50), nullable=True)
    requires_login: Mapped[int] = mapped_column(SmallInteger, default=0)
    crawl_allowed: Mapped[int] = mapped_column(SmallInteger, default=1)
    crawl_rules: Mapped[str] = mapped_column(Text, nullable=True)
    keyword_rules: Mapped[str] = mapped_column(Text, nullable=True)
    notes: Mapped[str] = mapped_column(Text, nullable=True)
    requires_render: Mapped[int] = mapped_column(SmallInteger, default=0)
    is_active: Mapped[int] = mapped_column(SmallInteger, default=1)
    last_crawled_at: Mapped[int] = mapped_column(BigInteger, nullable=True)
    created_at: Mapped[int] = mapped_column(BigInteger, nullable=True)
    updated_at: Mapped[int] = mapped_column(BigInteger, nullable=True)


class CrawlLog(Base):
    """采集运行日志表（用于监控采集健康度，识别"运行但无数据"的假正常）。"""

    __tablename__ = "crawl_logs"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    source_id: Mapped[str] = mapped_column(String(32), nullable=True)
    started_at: Mapped[int] = mapped_column(BigInteger, nullable=True)
    finished_at: Mapped[int] = mapped_column(BigInteger, nullable=True)
    # 本次采集总耗时（毫秒）
    duration_ms: Mapped[int] = mapped_column(Integer, nullable=True)
    # success / failed / partial
    status: Mapped[str] = mapped_column(String(20), nullable=True)
    pages_fetched: Mapped[int] = mapped_column(Integer, default=0)
    new_items: Mapped[int] = mapped_column(Integer, default=0)
    duplicate_items: Mapped[int] = mapped_column(Integer, default=0)
    # 本次采集 HTTP 请求累计重试次数
    retry_count: Mapped[int] = mapped_column(Integer, default=0)
    error_message: Mapped[str] = mapped_column(Text, nullable=True)

    __table_args__ = (
        Index("idx_source_id", "source_id"),
        Index("idx_started_at", "started_at"),
        Index("idx_status", "status"),
    )
