"""去重模块。

两层去重：
1. URL 去重：对规整后的 source_url 计算 sha256，查库是否已存在；
2. 内容去重：对正文计算 SimHash，与最近 7 天的 content_hash 比较，
   汉明距离 <=3 视为重复。
"""
from typing import Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from simhash import Simhash

from app.models import NewsItem
from app.utils.helpers import normalize_url, now_ms, sha256_hex
from app.utils.logger import logger

# SimHash 判重汉明距离阈值
HAMMING_THRESHOLD = 3
# 内容去重的回溯窗口（毫秒）：7 天
LOOKBACK_MS = 7 * 24 * 60 * 60 * 1000


def content_hash(text: str) -> str:
    """计算正文的 SimHash，返回 16 位十六进制字符串（存入 content_hash）。"""
    if not text:
        return ""
    # 用字符 n-gram 分词，提升短文本稳定性
    tokens = [text[i : i + 3] for i in range(0, max(len(text) - 2, 1), 2)]
    return format(Simhash(tokens).value, "016x")


def hamming_distance(h1: str, h2: str) -> int:
    """两个 16 位十六进制 SimHash 的汉明距离。"""
    if not h1 or not h2:
        return 999
    try:
        return bin(int(h1, 16) ^ int(h2, 16)).count("1")
    except ValueError:
        return 999


async def is_url_duplicate(session: AsyncSession, url: str) -> bool:
    """URL 去重：先精确匹配，再用规整后的 URL 匹配。

    规整（normalize_url）可消除 fragment、末尾斜杠、query 参数顺序差异
    造成的同一文章不同 URL 的漏判。
    """
    if not url:
        return False
    result = await session.execute(
        select(NewsItem.id).where(NewsItem.source_url == url).limit(1)
    )
    if result.first() is not None:
        return True
    norm = normalize_url(url)
    if norm == url:
        return False
    result = await session.execute(
        select(NewsItem.id).where(NewsItem.source_url == norm).limit(1)
    )
    return result.first() is not None


async def is_content_duplicate(session: AsyncSession, c_hash: str) -> bool:
    """内容去重：最近 7 天内是否存在汉明距离 <= 阈值的记录。"""
    if not c_hash:
        return False
    since = now_ms() - LOOKBACK_MS
    result = await session.execute(
        select(NewsItem.content_hash).where(
            NewsItem.collected_at >= since,
            NewsItem.content_hash.is_not(None),
        )
    )
    for (existing,) in result.all():
        if hamming_distance(c_hash, existing) <= HAMMING_THRESHOLD:
            logger.debug(f"内容重复命中: 新={c_hash} 旧={existing}")
            return True
    return False


async def check_duplicate(
    session: AsyncSession, url: str, text: str
) -> tuple[bool, str]:
    """一站式去重检查。

    返回 (是否重复, 内容hash)。先 URL 判重，再内容判重。
    """
    if await is_url_duplicate(session, url):
        return True, ""
    c_hash = content_hash(text)
    if await is_content_duplicate(session, c_hash):
        return True, c_hash
    return False, c_hash
