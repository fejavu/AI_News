"""小模型接口。

标题和摘要、以及灰度区「是不是同一件事」，都走这里。
三个环境变量都配齐才调用；否则返回 None，由调用方保持待生成状态。
"""
from typing import List, Optional

from app.config import settings
from app.utils.logger import logger

_client = None


def _parse_title_summary(text: str) -> tuple:
    """从模型输出里取出标题和摘要。兼容「标题：」前缀，也接受首行标题、其余为摘要。"""
    title, summary = "", ""
    body_lines = []
    for raw in text.splitlines():
        line = raw.strip().lstrip("-*").strip()
        if not line:
            continue
        matched = False
        for prefix in ("标题：", "标题:", "Title：", "Title:"):
            if line.startswith(prefix):
                title = line[len(prefix):].strip()
                matched = True
                break
        for prefix in ("摘要：", "摘要:", "Summary：", "Summary:"):
            if line.startswith(prefix):
                summary = line[len(prefix):].strip()
                matched = True
                break
        if not matched:
            body_lines.append(line)
    if title and not summary:
        for marker in ("摘要：", "摘要:", "Summary：", "Summary:"):
            if marker in title:
                title, summary = title.split(marker, 1)
                break
    if title and not summary and body_lines:
        summary = " ".join(body_lines)
    if not title and body_lines:
        title = body_lines[0]
        summary = summary or " ".join(body_lines[1:])
    return title.strip(), summary.strip()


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
    """根据多篇报道生成事件标题和 2～3 句摘要。未配置时返回 None。"""
    client = _get_client()
    if client is None:
        return None
    lines = []
    for art in articles[:8]:
        lines.append(f"- {art.get('title') or ''}｜{(art.get('summary') or '')[:300]}")
    prompt = (
        "你是科技新闻编辑。根据下面同一事件的多篇报道，"
        "写一个中文标题和 2 到 3 句客观摘要。不要夸张，不要编造。"
        "只输出两行，格式为：标题：...\n摘要：...\n\n"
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
        title, summary = _parse_title_summary(text)
        if not title or not summary:
            title, summary = _parse_title_summary(getattr(message, "reasoning_content", None) or "")
        if title and summary:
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
