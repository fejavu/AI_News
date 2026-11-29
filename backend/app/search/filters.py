"""搜索结果入库前的质量过滤。"""
from typing import Optional

DAY_MS = 24 * 60 * 60 * 1000


def reject_reason(
    rerank: float,
    authority: Optional[int],
    published_ms: Optional[int],
    now_ms: int,
    min_rerank: float = 1.0,
    min_authority: int = 1,
    lookback_days: int = 2,
) -> Optional[str]:
    """返回丢弃原因。None 表示可以入库。

    authority 为 None 或 -1 时视为未知，不因为权威分丢弃。
    """
    if rerank < min_rerank:
        return "low_rerank"
    if authority is not None and authority >= 0 and authority < min_authority:
        return "low_authority"
    if published_ms is not None and published_ms < now_ms - lookback_days * DAY_MS:
        return "too_old"
    return None
