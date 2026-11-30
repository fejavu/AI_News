"""小模型接口。

标题和摘要、以及灰度区「是不是同一件事」，都走这里。
三个环境变量都配齐才调用；否则返回 None，由调用方保持待生成状态。

标题/摘要解析是「严格模式」：
- 只认「标题：」「摘要：」标签，或干净的首行标题 + 其余摘要；
- 模型吐出的思考链、提示词复述、markdown 包裹一律剥离/拒绝；
- 不再回退 reasoning_content（那是思考链泄漏进标题的根因），不合格就返回 None，
  由事件保留 provisional_title（title_pending）。
"""
import re
from typing import List, Optional, Tuple

from app.config import settings
from app.utils.logger import logger

_client = None

_THINK_BLOCK = re.compile(
    r"<(?:think|redacted_reasoning|reasoning)>.*?</(?:think|redacted_reasoning|reasoning)>",
    re.S | re.I,
)
_THINK_TAG = re.compile(r"</?(?:think|redacted_reasoning|reasoning)>", re.I)

# 这些词出现在标题/摘要里，基本可以断定是思考过程或提示词复述，而不是新闻正文
_REASONING_MARKERS = (
    "我们需要",
    "需要回答",
    "需要根据",
    "需要判断",
    "需要综合",
    "需要写",
    "只输出",
    "只可输出",
    "只回答",
    "作为科技新闻编辑",
    "思考过程",
    "思考链",
    "推理过程",
    "用户要求",
    "用户只给",
    "任务：",
    "任务:",
    "材料显示",
    "材料包含",
    "根据材料",
    "根据提供的",
    "根据所给",
    "不能编造",
    "不要编造",
    "不夸张不编造",
    "可以写",
    "标题可",
    "摘要可",
    "应该写",
    "让我们",
    "let me",
    "we need",
    "we must",
)

# 摘要里出现这些词同样判为不合格（比标题严格程度低一档，避免误杀正常新闻用词）
_SUMMARY_MARKERS = (
    "我们需要",
    "需要回答",
    "只输出",
    "作为科技新闻编辑",
    "标题：",
    "摘要：",
    "任务：",
    "不能编造",
    "不要编造",
    "思考过程",
    "用户要求",
    "根据所给材料",
)

_TITLE_LABELS = ("标题", "Title")
_SUMMARY_LABELS = ("摘要", "Summary")
_TITLE_MAX = 80
_SUMMARY_MIN = 20
_SUMMARY_MAX = 600


def _strip_think(text: str) -> str:
    """去掉 <think> 段和 markdown 代码围栏。"""
    if not text:
        return ""
    text = _THINK_BLOCK.sub("\n", text)
    text = _THINK_TAG.sub("\n", text)
    text = text.replace("```", "\n")
    return text


def _find_label(text: str, labels: Tuple[str, ...], start: int = 0) -> Optional[Tuple[int, int]]:
    """找最后一个「标签：」位置，返回 (下标, 标签长度含冒号)。"""
    best = None
    for label in labels:
        for sep in ("：", ":"):
            needle = label + sep
            idx = text.find(needle, start)
            while idx != -1:
                if best is None or idx > best[0]:
                    best = (idx, len(needle))
                idx = text.find(needle, idx + 1)
    return best


def _cut_reasoning(text: str) -> str:
    """字段里若混进后续思考/提示词，从第一个标记处截断。"""
    cleaned = text.strip()
    for marker in _REASONING_MARKERS:
        idx = cleaned.find(marker)
        if idx > 0:
            cleaned = cleaned[:idx]
    return cleaned.strip()


def _clean_field(text: str) -> str:
    """清掉引号、列表符号、行首尾空白；标题只取第一行。"""
    value = (text or "").strip()
    value = value.strip("\"'“”‘’ ")
    value = value.lstrip("-*· ").strip()
    value = value.strip("\"'“”‘’ ")
    return value


def _first_line(text: str) -> str:
    for line in (text or "").splitlines():
        line = line.strip()
        if line:
            return line
    return ""


def is_valid_title(title: str) -> bool:
    """标题验收：长度、单行、无思考链痕迹。"""
    value = (title or "").strip()
    if not (4 <= len(value) <= _TITLE_MAX):
        return False
    if "\n" in value:
        return False
    if value.count("。") > 1:
        return False
    if "标题" in value or "摘要" in value:
        return False
    lower = value.lower()
    for marker in _REASONING_MARKERS:
        if marker.lower() in lower:
            return False
    return True


def is_valid_summary(summary: str) -> bool:
    """摘要验收：2～3 句、长度合理、无思考链痕迹。"""
    value = (summary or "").strip()
    if not (_SUMMARY_MIN <= len(value) <= _SUMMARY_MAX):
        return False
    for marker in _SUMMARY_MARKERS:
        if marker in value:
            return False
    return True


def _parse_title_summary(text: str) -> Tuple[str, str]:
    """从模型输出里取出标题和摘要。

    兼容三种形态：
    1) 标准的「标题：...\\n摘要：...」；
    2) 标签被挤在同一行、前面粘着思考过程；
    3) 模型只给了干净的两行（首行标题、其余摘要）。
    其余情况（整段是思考链）返回空串，由调用方丢弃。
    """
    cleaned = _strip_think(text).strip()
    if not cleaned:
        return "", ""

    title_hit = _find_label(cleaned, _TITLE_LABELS)
    summary_hit = _find_label(cleaned, _SUMMARY_LABELS)

    title = ""
    summary = ""
    if title_hit and summary_hit:
        t_pos, t_len = title_hit
        s_pos, s_len = summary_hit
        if t_pos < s_pos:
            title = cleaned[t_pos + t_len : s_pos]
            summary = cleaned[s_pos + s_len :]
        else:
            title = cleaned[t_pos + t_len :]
            summary = cleaned[s_pos + s_len : t_pos]
    elif title_hit:
        t_pos, t_len = title_hit
        title = cleaned[t_pos + t_len :]
    elif summary_hit:
        s_pos, s_len = summary_hit
        summary = cleaned[s_pos + s_len :]

    title = _cut_reasoning(_first_line(title))
    summary = _cut_reasoning(_first_line(summary))

    if not title and not summary:
        # 没有标签：只接受「干净的多行/单行短文本」，且不能带思考链痕迹
        flat = cleaned.strip()
        lower = flat.lower()
        if any(marker.lower() in lower for marker in _REASONING_MARKERS):
            return "", ""
        lines = [line.strip() for line in flat.splitlines() if line.strip()]
        if not lines:
            return "", ""
        if len(lines) == 1:
            title = lines[0]
        else:
            title = lines[0]
            summary = " ".join(lines[1:])

    title = _clean_field(title)
    summary = _clean_field(summary)
    if title and summary and title == summary:
        return "", ""
    return title, summary


def configured() -> bool:
    """小模型的地址、名字和密钥是否都已给出。"""
    return bool(
        settings.small_model_api_key
        and settings.small_model_base_url
        and settings.small_model_name
    )


def _get_client():
    global _client
    if _client is not None or not configured():
        return _client
    from openai import AsyncOpenAI

    _client = AsyncOpenAI(
        api_key=settings.small_model_api_key,
        base_url=settings.small_model_base_url,
        timeout=settings.small_model_timeout,
    )
    return _client


async def title_and_summary(articles: List[dict]) -> Optional[dict]:
    """根据多篇报道生成事件标题和 2～3 句摘要。未配置或输出不合格时返回 None。"""
    client = _get_client()
    if client is None:
        return None
    lines = []
    for art in articles[:8]:
        lines.append(f"- {art.get('title') or ''}｜{(art.get('summary') or '')[:300]}")
    prompt = (
        "你是科技新闻编辑。根据下面同一事件的多篇报道，写一个中文标题（不超过 30 字）"
        "和 2 到 3 句客观摘要。不要夸张，不要编造。"
        "只输出两行，格式为：标题：...\n摘要：...\n"
        "不要输出任何思考过程、解释、前缀或 markdown 代码块。\n\n"
        + "\n".join(lines)
    )
    try:
        resp = await client.chat.completions.create(
            model=settings.small_model_name,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.2,
            max_tokens=500,
        )
        message = resp.choices[0].message
        text = message.content or ""
        reasoning = getattr(message, "reasoning_content", None) or ""
        title, summary = _parse_title_summary(text)
        if not is_valid_title(title) or not is_valid_summary(summary):
            logger.warning(
                "小模型输出不合格，丢弃: content_len=%s reasoning_len=%s title_len=%s summary_len=%s",
                len(text),
                len(reasoning),
                len(title),
                len(summary),
            )
            return None
        return {"title": title[:500], "summary": summary}
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"小模型生成标题摘要失败: {exc}")
    return None


async def same_event(item_text: str, event_text: str) -> Optional[bool]:
    """灰度区裁决。未配置或失败时返回 None，调用方按「不是同一件事」处理。"""
    client = _get_client()
    if client is None:
        return None
    prompt = (
        "判断两段文字是否在说同一件已经发生的事。"
        "同一公司的不同事件要回答否。只回答是或否。\n"
        f"A：{item_text[:400]}\nB：{event_text[:400]}"
    )
    try:
        resp = await client.chat.completions.create(
            model=settings.small_model_name,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=8,
        )
        answer = (resp.choices[0].message.content or "").strip()
        if answer.startswith("是"):
            return True
        if answer.startswith("否"):
            return False
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"小模型事件裁决失败: {exc}")
    return None
