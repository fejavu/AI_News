"""搜索结果上的纯文本处理，不依赖数据库。"""
import re
from datetime import datetime
from typing import List, Optional

from app.search.queries import tracked_names

_EN_NAME = re.compile(r"\b[A-Z][A-Za-z0-9]{2,}\b")
_CN_NAME = re.compile(r"[\u4e00-\u9fff]{2,10}(?:公司|集团|机器人|科技)")
_NAME_STOP = {"The", "And", "For", "AI", "GPU", "CPU", "API", "CEO"}


def parse_published_ms(value: Optional[str]) -> Optional[int]:
    """把 Search 的 RFC3339 时间转成毫秒。无法解析则返回 None。"""
    if not value:
        return None
    try:
        moment = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return int(moment.timestamp() * 1000)
    except ValueError:
        return None


def fresh_names(titles: List[str]) -> List[str]:
    """从新标题里抽出尚未在 15 家名单中的名字，最多 5 个。"""
    known = tracked_names()
    picked: List[str] = []
    for title in titles:
        candidates = _EN_NAME.findall(title or "") + _CN_NAME.findall(title or "")
        for name in candidates:
            if name in _NAME_STOP or name.lower() in known:
                continue
            if name not in picked:
                picked.append(name)
            if len(picked) >= 5:
                return picked
    return picked
