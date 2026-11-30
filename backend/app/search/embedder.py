"""文本向量。

优先 BAAI/bge-small-zh-v1.5（512 维，与 Qdrant collection 一致）。
缓存目录可用 FASTEMBED_CACHE_PATH 固定；HF_ENDPOINT 可配 HuggingFace 镜像。
未安装 fastembed 或模型加载失败时回退字符二元组哈希（同为 512 维 L2 归一化）。
"""
import hashlib
import math
import os
import tempfile
from pathlib import Path
from typing import List

from app.config import settings

# 与 bge-small-zh-v1.5 / Qdrant VECTOR_SIZE 对齐
DIM = 512
_BGE_MODEL = "BAAI/bge-small-zh-v1.5"
# fastembed 实际拉取的 HF 仓库，用于判断本地缓存是否已就绪
_BGE_HF_REPO = "Qdrant/bge-small-zh-v1.5"


def cache_dir() -> str:
    """模型缓存目录：优先配置，否则用 fastembed 默认的 %TEMP%\\fastembed_cache。"""
    return settings.fastembed_cache_path or os.path.join(
        tempfile.gettempdir(), "fastembed_cache"
    )


def model_cached() -> bool:
    """本地已有 bge 权重时离线加载，避免每次启动都去 HF 校验（直连易 429）。"""
    repo_dir = f"models--{_BGE_HF_REPO.replace('/', '--')}"
    return Path(cache_dir(), repo_dir).is_dir()


class HashingEmbedder:
    """512 维哈希向量。余弦相似度等于点积。"""

    def embed(self, text: str) -> List[float]:
        raw = text or ""
        vec = [0.0] * DIM
        grams = [raw[i : i + 2] for i in range(max(len(raw) - 1, 0))] or [raw or " "]
        for gram in grams:
            digest = hashlib.md5(gram.encode("utf-8")).digest()
            idx = int.from_bytes(digest[:2], "little") % DIM
            sign = 1.0 if digest[2] % 2 == 0 else -1.0
            vec[idx] += sign
        return _l2(vec)


def _l2(vec: List[float]) -> List[float]:
    norm = math.sqrt(sum(x * x for x in vec)) or 1.0
    return [x / norm for x in vec]


def dot(a: List[float], b: List[float]) -> float:
    """归一化向量的点积。"""
    return sum(x * y for x, y in zip(a, b))


def embed_text(title: str, summary: str) -> str:
    """聚类输入：标题 + 摘要前 300 字。不拼查询词。"""
    body = (summary or "")[:300]
    if body:
        return f"{title or ''}。{body}"
    return title or ""


def get_embedder():
    """优先 bge-small-zh-v1.5。未安装 fastembed 或模型下载失败时用哈希向量。"""
    from app.utils.logger import logger

    try:
        return BgeEmbedder()
    except Exception as exc:  # noqa: BLE001
        logger.warning(f"bge-small-zh-v1.5 不可用，改用哈希向量: {exc}")
        return HashingEmbedder()


class BgeEmbedder:
    """BAAI/bge-small-zh-v1.5，经 fastembed 在 CPU 上推理。"""

    def __init__(self) -> None:
        if settings.hf_endpoint:
            # huggingface_hub 在 import 时读取该变量，必须先设置再 import fastembed
            os.environ.setdefault("HF_ENDPOINT", settings.hf_endpoint)
        from fastembed import TextEmbedding

        kwargs = {"cache_dir": cache_dir()}
        if model_cached():
            kwargs["local_files_only"] = True
        self._model = TextEmbedding(model_name=_BGE_MODEL, **kwargs)

    def embed(self, text: str) -> List[float]:
        array = next(self._model.embed([text or " "]))
        return _l2([float(value) for value in array])


def mean_normalized(vectors: List[List[float]]) -> List[float]:
    """质心：逐维平均后再归一化。"""
    if not vectors:
        return [0.0] * DIM
    acc = [0.0] * DIM
    for vec in vectors:
        for i, value in enumerate(vec):
            acc[i] += value
    scale = 1.0 / len(vectors)
    return _l2([v * scale for v in acc])
