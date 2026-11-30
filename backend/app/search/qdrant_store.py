"""事件质心向量库（Qdrant）。

维度与 BAAI/bge-small-zh-v1.5 一致：512。
本机可不长期起服务；连不上时调用方回退 MariaDB `events.centroid`。
"""
from __future__ import annotations

import uuid
from typing import List, Optional, Tuple

from app.config import settings
from app.utils.logger import logger

# bge-small-zh-v1.5 输出维数
VECTOR_SIZE = 512
COLLECTION = "event_centroids"
_POINT_NS = uuid.UUID("a1a1a1a1-b2b2-c3c3-d4d4-e5e5e5e5e5e5")

_client = None
_ready: Optional[bool] = None


def point_id(event_id: str) -> str:
    return str(uuid.uuid5(_POINT_NS, f"ai-news-event:{event_id}"))


def get_client():
    """懒加载 Qdrant 客户端。未启用或连不上返回 None。"""
    global _client, _ready
    if not settings.qdrant_enabled:
        return None
    if _ready is False:
        return None
    if _client is not None:
        return _client
    try:
        from qdrant_client import QdrantClient

        client = QdrantClient(
            url=settings.qdrant_url,
            api_key=settings.qdrant_api_key or None,
            timeout=settings.qdrant_timeout,
            prefer_grpc=False,
        )
        # 轻量探活，避免本机强行挂起
        client.get_collections()
        _ensure_collection(client)
        _client = client
        _ready = True
        logger.info(f"Qdrant 已连接: {settings.qdrant_url} collection={COLLECTION}")
        return _client
    except Exception as exc:  # noqa: BLE001
        _ready = False
        _client = None
        logger.warning(f"Qdrant 不可用，聚类回退 MariaDB centroid: {exc}")
        return None


def reset_client() -> None:
    """测试或配置变更后重置懒加载状态。"""
    global _client, _ready
    _client = None
    _ready = None


def _ensure_collection(client) -> None:
    from qdrant_client.http import models as qm

    names = {c.name for c in client.get_collections().collections}
    if COLLECTION in names:
        return
    client.create_collection(
        collection_name=COLLECTION,
        vectors_config=qm.VectorParams(size=VECTOR_SIZE, distance=qm.Distance.COSINE),
    )
    logger.info(f"已创建 Qdrant collection: {COLLECTION} dim={VECTOR_SIZE}")


def upsert_centroid(
    event_id: str,
    vector: List[float],
    *,
    industry: str = "",
    category: str = "",
) -> bool:
    """写入或更新事件质心。成功 True；未启用/失败 False。"""
    client = get_client()
    if client is None:
        return False
    if len(vector) != VECTOR_SIZE:
        logger.warning(
            f"跳过 Qdrant upsert：维数 {len(vector)} != {VECTOR_SIZE} event={event_id}"
        )
        return False
    try:
        from qdrant_client.http import models as qm

        client.upsert(
            collection_name=COLLECTION,
            points=[
                qm.PointStruct(
                    id=point_id(event_id),
                    vector=list(vector),
                    payload={
                        "event_id": event_id,
                        "industry": industry or "",
                        "category": category or "",
                    },
                )
            ],
        )
        return True
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"Qdrant upsert 失败 event={event_id}: {exc}")
        return False


def search_similar(
    vector: List[float],
    *,
    limit: int = 32,
) -> List[Tuple[str, float]]:
    """近邻搜索，返回 [(event_id, cosine_score), ...]。不可用时返回空列表。"""
    client = get_client()
    if client is None or not vector:
        return []
    if len(vector) != VECTOR_SIZE:
        return []
    try:
        hits = client.search(
            collection_name=COLLECTION,
            query_vector=list(vector),
            limit=limit,
            with_payload=True,
        )
        out: List[Tuple[str, float]] = []
        for hit in hits:
            payload = hit.payload or {}
            eid = payload.get("event_id")
            if not eid:
                continue
            out.append((str(eid), float(hit.score)))
        return out
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"Qdrant search 失败: {exc}")
        return []


def get_centroid(event_id: str) -> Optional[List[float]]:
    client = get_client()
    if client is None:
        return None
    try:
        points = client.retrieve(
            collection_name=COLLECTION,
            ids=[point_id(event_id)],
            with_vectors=True,
        )
        if not points:
            return None
        vec = points[0].vector
        if isinstance(vec, dict):
            # named vector 形态兜底
            vec = next(iter(vec.values()), None)
        if not vec:
            return None
        return [float(x) for x in vec]
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"Qdrant retrieve 失败 event={event_id}: {exc}")
        return None
