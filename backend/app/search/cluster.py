"""增量事件聚类的判定。

高相似（≥0.90）直接并入。
灰度区（0.75～0.90）只有小模型明确判定为同一件事才并入，否则新建。
另外用 72 小时时间窗和实体重叠挡住「同一主体的不同事」。
"""
from typing import Optional, Set

HIGH_SIM = 0.90
LOW_SIM = 0.75
WINDOW_MS = 72 * 60 * 60 * 1000


def should_attach(
    similarity: float,
    item_time: int,
    event_time: int,
    item_entities: Set[str],
    event_entities: Set[str],
    llm_same: Optional[bool],
) -> bool:
    """返回是否把这条报道并入该事件。"""
    if abs(item_time - event_time) > WINDOW_MS:
        return False
    if item_entities and event_entities and not (item_entities & event_entities):
        return False
    if bool(item_entities) != bool(event_entities):
        return False
    if similarity >= HIGH_SIM:
        return True
    if similarity >= LOW_SIM:
        return llm_same is True
    return False
