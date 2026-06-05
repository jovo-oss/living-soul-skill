"""
活魂 Skill — 建设性矛盾蒸馏器
保留矛盾而非消解矛盾，让矛盾成为角色深度和进化的驱动力
"""
import re
from datetime import datetime


def detect_contradiction(soul_state: dict, user_message: str, reply: str, round_num: int) -> dict:
    """
    检测当前对话是否触发了角色的内在矛盾。
    判断是"建设性矛盾"还是"LLM噪声"。
    """
    existing_contradictions = soul_state.get("spirit", {}).get("contradictions", [])

    # 检查回复是否与已建立的赌注/行为模式矛盾
    contradiction_signals = []

    # 1. 与已有赌注矛盾
    stakes = soul_state.get("spirit", {}).get("stakes", [])
    for stake in stakes:
        if stake.get("status") != "verified":
            continue
        desc = stake.get("description", "")
        # 检查回复是否对赌注表现冷淡（与之前的热切矛盾）
        apathy = any(w in reply for w in ["随便", "无所谓", "都行", "不重要"])
        if apathy and len(reply) > 30:
            contradiction_signals.append({
                "type": "赌注矛盾",
                "description": f"对赌注「{desc}」突然表现冷淡",
                "stake_ref": desc,
            })

    # 2. 与已有行为模式矛盾
    behavior_patterns = soul_state.get("form", {}).get("behavior_patterns", [])
    for pattern in behavior_patterns:
        if pattern.get("status") != "verified":
            continue
        condition = pattern.get("condition", "")
        expected_action = pattern.get("action", "")

        # 简化：检查当前情境是否匹配但行为不同
        from .form.behavior import classify_situation, classify_behavior
        current_situation = classify_situation(user_message)
        current_behavior = classify_behavior(reply)

        if current_situation == condition and current_behavior != expected_action:
            contradiction_signals.append({
                "type": "行为矛盾",
                "description": f"在「{condition}」情境下，预期{expected_action}，实际{current_behavior}",
                "pattern_ref": f"{condition}→{expected_action}",
            })

    # 3. 与不可变核心矛盾（最严重）
    core_traits = soul_state.get("immutable", {}).get("core_traits", [])
    for trait in core_traits:
        trait_name = trait["trait"]
        # 检查回复是否违背核心特质
        violation_patterns = {
            "医者仁心": ["不治了", "放弃吧", "没救了", "不关我事"],
            "育人初心": ["你学不会", "放弃吧", "没天赋"],
            "利益敏锐": ["钱不重要", "无所谓亏不亏"],
        }
        patterns = violation_patterns.get(trait_name, [])
        for p in patterns:
            if p in reply:
                contradiction_signals.append({
                    "type": "核心矛盾",
                    "description": f"回复与核心特质「{trait_name}」矛盾",
                    "severity": "high",
                })

    if not contradiction_signals:
        return {"has_contradiction": False}

    # 判断是建设性矛盾还是LLM噪声
    # 建设性矛盾的标志：有结构的、可解释的
    # LLM噪声的标志：随机的、不可解释的
    is_constructive = _judge_constructive(contradiction_signals, soul_state, reply)

    return {
        "has_contradiction": True,
        "is_constructive": is_constructive,
        "signals": contradiction_signals,
        "round": round_num,
    }


def _judge_constructive(signals: list, soul_state: dict, reply: str) -> bool:
    """
    判断矛盾是建设性的还是LLM噪声。
    建设性矛盾：有情境触发的、有结构的
    LLM噪声：随机的、与上下文无关的
    """
    # 如果有核心矛盾，需要特别关注
    has_core_contradiction = any(s.get("type") == "核心矛盾" for s in signals)
    if has_core_contradiction:
        # 核心矛盾可能是真正的进化契机，也可能是退化
        # 检查回复长度——退化通常伴随简短、通用的回复
        if len(reply) < 30:
            return False  # 短回复更可能是退化
        return True  # 长回复中的核心矛盾更可能是建设性的

    # 行为矛盾：检查是否有情境解释
    behavior_signals = [s for s in signals if s.get("type") == "行为矛盾"]
    if behavior_signals:
        # 如果角色当前情绪状态特殊，行为变化可能是合理的
        emotion = soul_state.get("emotion", {}).get("current_state", {})
        arousal = emotion.get("arousal", 0.3)
        if arousal > 0.6:
            return True  # 高唤醒状态下行为变化是合理的

    # 赌注矛盾：检查是否有情感债务解释
    debt = soul_state.get("emotion", {}).get("emotional_debt", {})
    if debt.get("negative", 0) > 0.5:
        return True  # 情感债务可能导致暂时冷淡

    # 默认：单次矛盾视为噪声，多次重复才视为建设性
    return False


def record_contradiction(soul_state: dict, detection_result: dict) -> dict:
    """
    记录建设性矛盾到 soul_state。
    """
    if not detection_result.get("has_contradiction"):
        return soul_state

    if not detection_result.get("is_constructive"):
        return soul_state  # LLM噪声不记录

    signals = detection_result.get("signals", [])
    contradictions = soul_state.get("spirit", {}).get("contradictions", [])

    for signal in signals:
        # 查找是否已有类似矛盾
        found = False
        for c in contradictions:
            if c.get("description") == signal["description"]:
                c["evidence_score"] = c.get("evidence_score", 0) + 0.1
                if c["evidence_score"] >= 0.3:
                    c["status"] = "pending"
                if c["evidence_score"] >= 0.5:
                    c["status"] = "verified"
                found = True
                break

        if not found:
            contradictions.append({
                "type": signal["type"],
                "description": signal["description"],
                "condition_a": "正常状态",
                "tendency_a": "",
                "condition_b": signal.get("type", "特殊状态"),
                "tendency_b": "",
                "evidence_score": 0.1,
                "status": "hint",
                "first_seen_round": detection_result.get("round", 0),
            })

    soul_state["spirit"]["contradictions"] = contradictions
    return soul_state
