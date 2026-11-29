"""DeepSeek Search API 客户端。

POST /v1/tools/search。按成功请求计费，count 不影响单价。
"""
import asyncio
from typing import List, Optional

import httpx

from app.config import settings
from app.utils.logger import logger

_RETRY_STATUS = {408, 429, 500, 502, 503, 504}


class SearchError(RuntimeError):
    """搜索请求失败。"""


async def search(query: str, client: Optional[httpx.AsyncClient] = None) -> List[dict]:
    """执行一条查询，返回 results 列表。空结果返回 []。"""
    if not settings.deepseek_api_key:
        raise SearchError("未配置 DEEPSEEK_API_KEY")
    if len(query) > 128:
        raise SearchError(f"查询超过 128 字: {len(query)}")

    owns_client = client is None
    http = client or httpx.AsyncClient(timeout=settings.search_timeout)
    url = settings.deepseek_base_url.rstrip("/") + "/v1/tools/search"
    body = {
        "query": query,
        "count": settings.search_count,
        "need_content": False,
    }
    headers = {
        "Authorization": f"Bearer {settings.deepseek_api_key}",
        "Content-Type": "application/json",
    }
    try:
        last_error: Optional[Exception] = None
        for attempt in range(3):
            try:
                resp = await http.post(url, json=body, headers=headers)
            except httpx.HTTPError as exc:
                last_error = exc
                await asyncio.sleep(1 + attempt)
                continue
            if resp.status_code in _RETRY_STATUS:
                last_error = SearchError(f"HTTP {resp.status_code}")
                await asyncio.sleep(1 + attempt * 2)
                continue
            if resp.status_code != 200:
                raise SearchError(f"HTTP {resp.status_code}: {resp.text[:200]}")
            data = resp.json()
            results = data.get("results") or []
            if not isinstance(results, list):
                return []
            return results
        logger.warning(f"搜索重试后仍失败: {last_error}")
        raise SearchError(str(last_error))
    finally:
        if owns_client:
            await http.aclose()
