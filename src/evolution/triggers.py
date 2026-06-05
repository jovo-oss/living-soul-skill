"""
活魂 Skill — 事件驱动进化触发器
5种触发器：赌注冲突 / 关系突变 / 行为矛盾 / 核心挑战 / 情感债务溢出
"""
from datetime import datetime


def check_stakes_conflict(soul_state: dict, config: dict) -> dict:
    """
    触发器1：赌注冲突
    当两个已验证赌注的优先级接近且可能冲突时触发。
    """
    stakes = soul_state.get("spirit", {}).get("stakes", [])
    verified_stakes = [s for s in stakes if s.get("status") == "verified"]

    if len(verified_stakes) < 2:
        return {"triggered": False}

    threshold = config.get("evolution", {}).get("triggers", {}).get("stakes_conflict_threshold", 0.3)

    # 检查优先级接近的赌注对
    conflicts = []
    for i, s1 in enumerate(verified_stakes):
        for s2 in verified_stakes[i+1:]:
            priority_diff = abs(s1.get("priority", 0.5) - s2.get("priority", 0.5))
            if priority_diff < threshold:
                conflicts.append({
                    "stake_a": s1["description"],
                    "stake_b": s2["description"],
                    "priority_diff": priority_diff,
                })

    if not conflicts:
        return {"triggered": False}

    return {
        "triggered": True,
        "trigger_type": "stakes_conflict",
        "conflicts": conflicts,
        "action": "记录选择，调整赌注优先级",
    }


def check_relationship_shift(soul_state: dict, prev_bond: dict, config: dict) -> dict:
    """
    触发器2：关系突变
    当关系参数发生大幅变化时触发。
    """
    threshold = config.get("evolution", {}).get("triggers", {}).get("relationship_shift_threshold", 0.2)

    current_bond = soul_state.get("relationship", {}).get("bond", {})

    shifts = []
    for dim in ["intimacy", "trust", "understanding"]:
        current_val = current_bond.get(dim, 0)
        prev_val = prev_bond.get(dim, 0) if prev_bond else 0
        change = abs(current_val - prev_val)
        if change > threshold * 100:  # bond值是0-100
            direction = "上升" if current_val > prev_val else "下降"
            shifts.append({
                "dimension": dim,
                "change": change,
                "direction": direction,
            })

    if not shifts:
        return {"triggered": False}

    return {
        "triggered": True,
        "trigger_type": "relationship_shift",
        "shifts": shifts,
        "action": "调整关系策略",
    }


def check_behavior_contradiction(soul_state: dict, contradiction_result: dict, config: dict) -> dict:
    """
    触发器3：行为矛盾
    当角色行为与已建立模式矛盾时触发。
    """
    if not contradiction_result.get("has_contradiction"):
        return {"triggered": False}

    if not contradiction_result.get("is_constructive"):
        return {"triggered": False, "reason": "LLM噪声，非建设性矛盾"}

    return {
        "triggered": True,
        "trigger_type": "behavior_contradiction",
        "signals": contradiction_result.get("signals", []),
        "action": "记录为新的矛盾点",
    }


def check_core_challenge(soul_state: dict, user_message: str) -> dict:
    """
    触发器4：核心挑战
    当用户的行为/言论挑战角色的不可变核心时触发。
    """
    core_traits = soul_state.get("immutable", {}).get("core_traits", [])

    challenges = []
    for trait in core_traits:
        trait_name = trait["trait"]
        # 检查用户消息是否直接挑战核心特质
        challenge_keywords = {
            "医者仁心": ["西医", "手术", "放弃治疗", "不治了"],
            "育人初心": ["放弃学习", "读书无用", "你教的不对"],
            "利益敏锐": ["做慈善", "免费", "不在乎钱"],
        }
        keywords = challenge_keywords.get(trait_name, [])
        for kw in keywords:
            if kw in user_message:
                challenges.append({
                    "core_trait": trait_name,
                    "challenge": kw,
                    "current_strength": trait["strength"],
                    "elastic_min": trait.get("elastic_min", 70),
                })

    if not challenges:
        return {"triggered": False}

    return {
        "triggered": True,
        "trigger_type": "core_challenge",
        "challenges": challenges,
        "action": "角色必须做出反应——坚守、妥协、还是重新定义核心？需要用户确认",
        "requires_user_confirmation": True,
    }


def check_emotional_debt_overflow(soul_state: dict, config: dict) -> dict:
    """
    触发器5：情感债务溢出
    当累积的未表达情绪超过阈值时触发。
    """
    debt = soul_state.get("emotion", {}).get("emotional_debt", {})
    pos_threshold = config.get("evolution", {}).get("triggers", {}).get("emotional_debt_overflow", 0.8)
    neg_threshold = config.get("evolution", {}).get("triggers", {}).get("emotional_debt_overflow", 0.8)

    positive_debt = debt.get("positive", 0)
    negative_debt = debt.get("negative", 0)

    overflow_type = None
    if positive_debt >= pos_threshold:
        overflow_type = "positive"
    elif negative_debt >= neg_threshold:
        overflow_type = "negative"

    if not overflow_type:
        return {"triggered": False}

    return {
        "triggered": True,
        "trigger_type": "emotional_debt_overflow",
        "overflow_type": overflow_type,
        "debt_level": positive_debt if overflow_type == "positive" else negative_debt,
        "action": "释放情感债务，更新情绪基线",
    }


def run_all_triggers(
    soul_state: dict,
    prev_bond: dict,
    user_message: str,
    contradiction_result: dict,
    config: dict,
) -> list:
    """
    运行所有触发器，返回被激活的触发器列表。
    """
    triggered = []

    # 触发器1：赌注冲突
    result = check_stakes_conflict(soul_state, config)
    if result["triggered"]:
        triggered.append(result)

    # 触发器2：关系突变
    result = check_relationship_shift(soul_state, prev_bond, config)
    if result["triggered"]:
        triggered.append(result)

    # 触发器3：行为矛盾
    result = check_behavior_contradiction(soul_state, contradiction_result, config)
    if result["triggered"]:
        triggered.append(result)

    # 触发器4：核心挑战
    result = check_core_challenge(soul_state, user_message)
    if result["triggered"]:
        triggered.append(result)

    # 触发器5：情感债务溢出
    result = check_emotional_debt_overflow(soul_state, config)
    if result["triggered"]:
        triggered.append(result)

    return triggered
