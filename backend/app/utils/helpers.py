"""通用工具函数：时间戳、哈希、UA 轮换、时间解析等。"""
import hashlib
import random
import re
from datetime import datetime, timezone, timedelta
from typing import Optional
from urllib.parse import urlparse, urlunparse

# 东八区
CST = timezone(timedelta(hours=8))


def now_ms() -> int:
    """当前毫秒时间戳（与前端统一）。"""
    return int(datetime.now(tz=CST).timestamp() * 1000)


def sha256_hex(text: str) -> str:
    """计算字符串的 sha256 十六进制摘要。"""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def make_news_id(source_id: str, source_url: str) -> str:
    """根据来源 ID + 原文 URL 生成新闻主键（sha256 前 16 位）。"""
    raw = f"{source_id}::{source_url}"
    return sha256_hex(raw)[:16]


def normalize_url(url: str) -> str:
    """规整 URL：去除 fragment、末尾斜杠、排序 query，降低去重误判。"""
    try:
        p = urlparse(url.strip())
        query = p.query
        # 简单按 & 排序 query 参数
        if query:
            parts = sorted(query.split("&"))
            query = "&".join(parts)
        path = p.path.rstrip("/")
        return urlunparse((p.scheme.lower(), p.netloc.lower(), path, "", query, ""))
    except Exception:
        return url


# ---------- User-Agent 轮换池 ----------
_UA_POOL = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0",
]


def random_ua() -> str:
    """随机返回一个桌面端 User-Agent。"""
    return random.choice(_UA_POOL)


def random_delay(min_s: float = 2.0, max_s: float = 5.0) -> float:
    """返回 [min_s, max_s] 区间的随机延迟秒数。"""
    return random.uniform(min_s, max_s)


# ---------- 时间解析 ----------
# 常见中文 / 英文日期格式
_DATE_PATTERNS = [
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d",
    "%Y/%m/%d %H:%M:%S",
    "%Y/%m/%d %H:%M",
    "%Y/%m/%d",
    "%Y年%m月%d日 %H:%M",
    "%Y年%m月%d日",
    "%Y.%m.%d",
]


def parse_datetime_to_ms(text: Optional[str]) -> Optional[int]:
    """尝试把各种日期字符串解析为毫秒时间戳（东八区）。

    解析失败返回 None，调用方用当前时间兜底。
    """
    if not text:
        return None
    text = text.strip()
    # 先尝试提取 ISO 格式（含时区）
    iso_text = text.replace("Z", "+00:00")
    try:
        dt = datetime.fromisoformat(iso_text)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=CST)
        return int(dt.astimezone(CST).timestamp() * 1000)
    except Exception:
        pass

    # 用正则抽取日期数字部分，避免多余后缀影响
    m = re.search(r"(\d{4})[-/年.](\d{1,2})[-/月.](\d{1,2})", text)
    if m:
        base = f"{m.group(1)}-{int(m.group(2)):02d}-{int(m.group(3)):02d}"
        hm = re.search(r"(\d{1,2}):(\d{2})", text)
        if hm:
            base += f" {int(hm.group(1)):02d}:{hm.group(2)}"
            for fmt in ("%Y-%m-%d %H:%M",):
                try:
                    return int(
                        datetime.strptime(base, fmt).replace(tzinfo=CST).timestamp() * 1000
                    )
                except Exception:
                    continue
        for fmt in ("%Y-%m-%d",):
            try:
                return int(
                    datetime.strptime(base, fmt).replace(tzinfo=CST).timestamp() * 1000
                )
            except Exception:
                continue
    return None


def ms_to_date_str(ms: int) -> str:
    """毫秒时间戳 -> YYYY-MM-DD（东八区）。"""
    return datetime.fromtimestamp(ms / 1000, tz=CST).strftime("%Y-%m-%d")


def today_str() -> str:
    """今天日期字符串 YYYY-MM-DD。"""
    return datetime.now(tz=CST).strftime("%Y-%m-%d")


def is_valid_date_str(text: str) -> bool:
    """校验是否为合法的 YYYY-MM-DD 日期（API 查询参数用，避免 500）。"""
    try:
        datetime.strptime(text, "%Y-%m-%d")
    except (TypeError, ValueError):
        return False
    return True


def date_str_to_ms_range(date_str: str):
    """将 YYYY-MM-DD 转为当天 [start_ms, end_ms) 毫秒区间。"""
    start = datetime.strptime(date_str, "%Y-%m-%d").replace(tzinfo=CST)
    end = start + timedelta(days=1)
    return int(start.timestamp() * 1000), int(end.timestamp() * 1000)


