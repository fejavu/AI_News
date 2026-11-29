"""全量查询词。

12 条行业主干 + 15 家公司 × 4 个事件 = 72 条。
不使用 site: 白名单。
"""
from datetime import datetime, timedelta
from typing import List, Optional

from app.utils.helpers import CST

# (industry, category, stem)
INDUSTRY_STEMS = [
    ("ai", "policy", "人工智能 政策 监管"),
    ("ai", "tech", "大模型 技术 突破"),
    ("ai", "product", "人工智能 产品 发布"),
    ("ai", "invest", "人工智能 融资"),
    ("semiconductor", "policy", "半导体 出口管制 政策"),
    ("semiconductor", "tech", "芯片 制程 突破"),
    ("semiconductor", "product", "半导体 芯片 发布"),
    ("semiconductor", "invest", "半导体 融资 投资"),
    ("embodied", "policy", "具身智能 机器人 政策"),
    ("embodied", "tech", "具身智能 技术 突破"),
    ("embodied", "product", "人形机器人 发布"),
    ("embodied", "invest", "具身智能 融资"),
]

# (industry, display_name, search_name)
COMPANIES = [
    ("ai", "OpenAI", "OpenAI"),
    ("ai", "Anthropic", "Anthropic"),
    ("ai", "DeepSeek", "DeepSeek"),
    ("ai", "Kimi", "Kimi 月之暗面"),
    ("ai", "智谱", "智谱"),
    ("ai", "国家数据集团", "国家数据集团"),
    ("semiconductor", "NVIDIA", "NVIDIA"),
    ("semiconductor", "TSMC", "TSMC"),
    ("semiconductor", "中芯国际", "中芯国际"),
    ("semiconductor", "华为海思", "华为海思"),
    ("semiconductor", "ASML", "ASML"),
    ("embodied", "Tesla", "Tesla Optimus"),
    ("embodied", "Figure", "Figure"),
    ("embodied", "宇树", "宇树 Unitree"),
    ("embodied", "智元", "智元"),
]

EVENT_TAILS = {
    "policy": "政策",
    "tech": "技术突破",
    "product": "发布",
    "invest": "融资 上市",
}

QUERY_LIMIT = 128


def search_suffix(now: Optional[datetime] = None, lookback_days: int = 2) -> str:
    """拼到查询末尾的时间、语种和负向词。after: 只精确到日。"""
    moment = now or datetime.now(tz=CST)
    day = (moment - timedelta(days=lookback_days)).strftime("%Y-%m-%d")
    return f" after:{day} lang:zh,en -招聘 -广告"


def full_queries(now: Optional[datetime] = None) -> List[dict]:
    """返回 72 条可直接发给 Search API 的查询。"""
    suffix = search_suffix(now)
    rows: List[dict] = []
    for industry, category, stem in INDUSTRY_STEMS:
        rows.append(
            {
                "kind": "industry",
                "industry": industry,
                "category": category,
                "company": None,
                "stem": stem,
                "query": stem + suffix,
            }
        )
    for industry, display, search_name in COMPANIES:
        for category, tail in EVENT_TAILS.items():
            stem = f"{search_name} {tail}"
            rows.append(
                {
                    "kind": "company",
                    "industry": industry,
                    "category": category,
                    "company": display,
                    "stem": stem,
                    "query": stem + suffix,
                }
            )
    return rows


def tracked_names() -> set:
    """关注公司的展示名和搜索名，小写，用于热点跟进时跳过已覆盖的名字。"""
    names = set()
    for _industry, display, search_name in COMPANIES:
        names.add(display.lower())
        for part in search_name.split():
            names.add(part.lower())
        names.add(search_name.lower())
    return names
