"""分类模块。

默认采用来源配置中的 category（政策/产品/技术/投资），
映射为英文枚举 policy/product/invest/tech；
可基于关键词对默认分类做轻微校正。
"""
from typing import Optional

# 中文 -> 英文枚举
_CATEGORY_MAP = {
    "政策": "policy",
    "产品": "product",
    "投资": "invest",
    "技术": "tech",
}

# 关键词 -> 分类（用于微调）
_KEYWORD_RULES = [
    (("融资", "投资", "收购", "并购", "IPO", "估值", "基金"), "invest"),
    (("政策", "法规", "监管", "出口管制", "补贴", "规划", "法案"), "policy"),
    (("模型", "算法", "论文", "开源", "芯片", "架构", "推理", "训练"), "tech"),
]


def classify(title: str, content: str, default_category: Optional[str] = None) -> str:
    """根据默认分类 + 关键词微调，输出英文分类枚举。

    默认值为空时回退 "tech"。
    """
    base = _CATEGORY_MAP.get((default_category or "").strip(), "tech")

    # 关键词命中数统计，取命中最多的；仅当明显强信号时才覆盖默认值
    text = (title or "") + " " + (content or "")[:500]
    scores = {"invest": 0, "policy": 0, "tech": 0}
    for kws, cat in _KEYWORD_RULES:
        for kw in kws:
            if kw in text:
                scores[cat] += 1

    # 仅当某类关键词命中 >=2 且强于默认分类时，才覆盖
    best = max(scores, key=lambda k: scores[k])
    if scores[best] >= 2 and scores[best] > scores.get(base, 0):
        return best
    return base
