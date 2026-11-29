"""文本向量。

聚类算法按技术方案做增量匹配。向量本身先用字符二元组哈希到 512 维并 L2 归一化，
这样不下载模型也能跑通流水线。语义接近的改写要等 bge-small-zh-v1.5 接上后才会稳。
"""
import hashlib
import math
from typing import List

DIM = 512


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
        from fastembed import TextEmbedding

        self._model = TextEmbedding(model_name="BAAI/bge-small-zh-v1.5")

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
