"""
活魂 Skill — 分层记忆管理
四层记忆：工作记忆 / 情景记忆 / 语义记忆 / 自传记忆
"""
import json
from datetime import datetime


def add_working_memory(memory: dict, role: str, content: str, round_num: int) -> dict:
    """添加工作记忆（当前对话上下文）"""
    working = memory.get("working", [])
    working.append({
        "role": role,
        "content": content[:200],  # 截断
        "round": round_num,
    })
    # 只保留最近10轮
    memory["working"] = working[-10:]
    return memory


def add_episodic_memory(
    memory: dict,
    event: str,
    emotion: str,
    emotion_weight: float,
    round_num: int,
) -> dict:
    """
    添加情景记忆（带情感标签的事件）。
    emotion_weight: 0-1，越高越重要。
    """
    episodic = memory.get("episodic", [])
    episodic.append({
        "event": event[:100],
        "emotion": emotion,
        "emotion_weight": emotion_weight,
        "round": round_num,
        "timestamp": datetime.now().isoformat(),
    })
    # 保留最多500条
    if len(episodic) > 500:
        # 按情感权重排序，优先保留高权重
        episodic.sort(key=lambda x: -x.get("emotion_weight", 0))
        episodic = episodic[:500]
    memory["episodic"] = episodic
    return memory


def add_semantic_memory(memory: dict, principle: str, source: str, round_num: int) -> dict:
    """
    添加语义记忆（提炼出的知识/原则）。
    """
    semantic = memory.get("semantic", [])
    # 去重
    existing_descs = {s.get("principle", "") for s in semantic}
    if principle not in existing_descs:
        semantic.append({
            "principle": principle[:100],
            "source": source,
            "round": round_num,
        })
    # 保留最多100条
    memory["semantic"] = semantic[-100:]
    return memory


def add_autobiographical_chapter(
    memory: dict,
    chapter_title: str,
    narrative: str,
    round_num: int,
) -> dict:
    """
    添加自传记忆章节（角色的成长叙事）。
    """
    autobio = memory.get("autobiographical", [])
    autobio.append({
        "chapter_title": chapter_title,
        "narrative": narrative[:500],
        "round": round_num,
        "timestamp": datetime.now().isoformat(),
    })
    # 保留最多20章
    memory["autobiographical"] = autobio[-20:]
    return memory


def retrieve_relevant_memories(
    memory: dict,
    query: str,
    top_k: int = 5,
) -> list:
    """
    检索相关记忆。
    简化实现：基于关键词匹配 + 情感权重优先。
    完整版应使用向量检索。
    """
    # 从情景记忆中检索
    episodic = memory.get("episodic", [])
    scored = []
    for m in episodic:
        # 关键词匹配分数
        query_chars = set(query)
        event_chars = set(m.get("event", ""))
        overlap = len(query_chars & event_chars)
        # 情感权重加成
        emotion_weight = m.get("emotion_weight", 0.5)
        score = overlap * 0.5 + emotion_weight * 0.5
        scored.append((score, m))

    # 排序取top_k
    scored.sort(key=lambda x: -x[0])
    return [m for _, m in scored[:top_k]]


def compress_episodic_memory(memory: dict, threshold: int = 400) -> dict:
    """
    压缩情景记忆。
    当事件数超过阈值时，将低权重的旧事件压缩为摘要。
    """
    episodic = memory.get("episodic", [])
    if len(episodic) <= threshold:
        return memory

    # 按情感权重排序
    episodic.sort(key=lambda x: -x.get("emotion_weight", 0))

    # 保留高权重事件
    kept = episodic[:threshold // 2]

    # 低权重事件压缩为摘要
    compressed = episodic[threshold // 2:]
    if compressed:
        summary = f"共{len(compressed)}条低权重记忆被压缩"
        # 将压缩信息添加到语义记忆
        memory = add_semantic_memory(
            memory,
            f"[记忆压缩] {summary}",
            "episodic_compression",
            compressed[-1].get("round", 0),
        )

    memory["episodic"] = kept
    return memory
