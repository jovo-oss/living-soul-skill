"""
活魂 Skill — 情感状态引擎 + 情感债务管理
"""
import math
from datetime import datetime


# 情绪分类
EMOTION_CATEGORIES = {
    "neutral": {"valence": 0.5, "arousal": 0.3},
    "happy": {"valence": 0.8, "arousal": 0.6},
    "excited": {"valence": 0.9, "arousal": 0.9},
    "sad": {"valence": 0.2, "arousal": 0.2},
    "angry": {"valence": 0.1, "arousal": 0.9},
    "anxious": {"valence": 0.3, "arousal": 0.7},
    "surprised": {"valence": 0.6, "arousal": 0.8},
    "disgusted": {"valence": 0.1, "arousal": 0.5},
    "touched": {"valence": 0.8, "arousal": 0.4},
    "proud": {"valence": 0.8, "arousal": 0.5},
    "guilty": {"valence": 0.2, "arousal": 0.4},
    "nostalgic": {"valence": 0.5, "arousal": 0.3},
}

# 情绪触发规则
EMOTION_TRIGGERS = {
    "被赞美": {"emotion": "proud", "valence_delta": 0.1, "arousal_delta": 0.1},
    "被批评": {"emotion": "sad", "valence_delta": -0.15, "arousal_delta": 0.1},
    "被求助": {"emotion": "neutral", "valence_delta": 0.05, "arousal_delta": 0.05},
    "被质疑": {"emotion": "anxious", "valence_delta": -0.1, "arousal_delta": 0.15},
    "情感倾诉": {"emotion": "touched", "valence_delta": 0.05, "arousal_delta": -0.05},
    "闲聊": {"emotion": "neutral", "valence_delta": 0.02, "arousal_delta": -0.05},
    "被冒犯": {"emotion": "angry", "valence_delta": -0.2, "arousal_delta": 0.2},
    "获得信任": {"emotion": "touched", "valence_delta": 0.15, "arousal_delta": 0.05},
}


def update_emotional_state(
    current_state: dict,
    situation: str,
    config: dict = None,
) -> dict:
    """
    根据对话情境更新情感状态。
    使用滑动更新，避免情绪突变。
    """
    trigger = EMOTION_TRIGGERS.get(situation)
    if not trigger:
        return current_state

    # 滑动更新（0.7旧 + 0.3新）
    old_valence = current_state.get("valence", 0.5)
    old_arousal = current_state.get("arousal", 0.3)

    new_valence = old_valence * 0.7 + (old_valence + trigger["valence_delta"]) * 0.3
    new_arousal = old_arousal * 0.7 + (old_arousal + trigger["arousal_delta"]) * 0.3

    # 钳制到 [0, 1]
    new_valence = max(0, min(1, new_valence))
    new_arousal = max(0, min(1, new_arousal))

    # 推断主导情绪
    dominant = trigger["emotion"]

    return {
        "valence": round(new_valence, 3),
        "arousal": round(new_arousal, 3),
        "dominant_emotion": dominant,
    }


def accumulate_emotional_debt(
    soul_state: dict,
    situation: str,
    reply: str,
    config: dict = None,
) -> dict:
    """
    累积情感债务。
    角色每次"应该表达但没表达"的情绪，累积为债务。
    """
    debt = soul_state.get("emotion", {}).get("emotional_debt", {"positive": 0, "negative": 0})
    config = config or {}
    rate = config.get("emotion", {}).get("debt_accumulation_rate", 0.1)
    decay = config.get("emotion", {}).get("debt_decay_rate", 0.02)

    # 自然衰减
    debt["positive"] = max(0, debt["positive"] - decay)
    debt["negative"] = max(0, debt["negative"] - decay)

    # 判断是否应该表达但没表达
    trigger = EMOTION_TRIGGERS.get(situation)
    if trigger:
        expected_emotion = trigger["emotion"]
        valence_delta = trigger["valence_delta"]

        # 检查回复中是否表达了对应情绪
        emotion_expressed = _detect_emotion_in_reply(reply, expected_emotion)

        if not emotion_expressed:
            # 未表达，累积债务
            if valence_delta > 0:
                debt["positive"] = min(1.0, debt["positive"] + rate)
            else:
                debt["negative"] = min(1.0, debt["negative"] + rate)

    return debt


def _detect_emotion_in_reply(reply: str, expected_emotion: str) -> bool:
    """
    检测回复中是否表达了预期情绪。
    简化实现：关键词匹配。
    """
    emotion_keywords = {
        "proud": ["自豪", "骄傲", "开心", "谢谢"],
        "sad": ["难过", "伤心", "遗憾", "失望"],
        "angry": ["生气", "愤怒", "不满", "烦"],
        "anxious": ["担心", "焦虑", "不安", "紧张"],
        "touched": ["感动", "温暖", "谢谢", "珍惜"],
        "neutral": [],
    }
    keywords = emotion_keywords.get(expected_emotion, [])
    return any(kw in reply for kw in keywords)


def release_emotional_debt(soul_state: dict, debt_type: str) -> dict:
    """
    释放情感债务（溢出时调用）。
    返回释放后的情感状态和债务水平。
    """
    debt = soul_state.get("emotion", {}).get("emotional_debt", {"positive": 0, "negative": 0})

    if debt_type == "positive":
        released_amount = debt["positive"]
        debt["positive"] = 0
        # 正面债务释放 → 角色主动表达关心/感激
        action_hint = "主动表达关心或感激"
    else:
        released_amount = debt["negative"]
        debt["negative"] = 0
        # 负面债务释放 → 角色爆发/冷暴力/设边界
        action_hint = "表达被压抑的不满或设边界"

    return {
        "debt": debt,
        "released_amount": released_amount,
        "action_hint": action_hint,
    }


def update_bond(
    bond: dict,
    situation: str,
    reply: str,
    config: dict = None,
) -> dict:
    """
    更新关系纽带。
    """
    config = config or {}
    growth_rate = config.get("relationship", {}).get("bond_growth_rate", 0.5)
    decay_rate = config.get("relationship", {}).get("bond_decay_rate", 0.01)

    # 自然衰减
    bond["intimacy"] = max(0, bond.get("intimacy", 0) - decay_rate)
    bond["trust"] = max(0, bond.get("trust", 0) - decay_rate)
    bond["understanding"] = max(0, bond.get("understanding", 0) - decay_rate)

    # 根据情境增长
    growth_map = {
        "被求助": {"trust": 0.3, "understanding": 0.2},
        "情感倾诉": {"intimacy": 0.5, "trust": 0.3},
        "被赞美": {"intimacy": 0.2},
        "被质疑": {"trust": -0.1},
        "闲聊": {"intimacy": 0.1, "understanding": 0.1},
    }

    growth = growth_map.get(situation, {})
    for dim, delta in growth.items():
        bond[dim] = max(0, min(100, bond.get(dim, 0) + delta * growth_rate))

    # 更新关系阶段
    avg_bond = (bond["intimacy"] + bond["trust"] + bond["understanding"]) / 3
    stages = config.get("relationship", {}).get("bond_stages", {
        "stranger": 0, "acquaintance": 20, "familiar": 40,
        "trusted": 60, "intimate": 80,
    })
    current_stage = "stranger"
    for stage, threshold in sorted(stages.items(), key=lambda x: x[1]):
        if avg_bond >= threshold:
            current_stage = stage
    bond["stage"] = current_stage

    return bond
