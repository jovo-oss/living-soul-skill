"""
活魂 Skill — 主动行为引擎
角色不只是被动回答，还可以主动发起话题、表达情绪、提及记忆
"""
from datetime import datetime


def should_initiate_action(soul_state: dict, config: dict) -> dict:
    """
    判断角色是否应该主动发起行为。
    返回触发条件和行为建议。
    """
    actions = []

    # 1. 情感债务溢出 → 主动表达情绪
    debt = soul_state.get("emotion", {}).get("emotional_debt", {})
    pos_debt = debt.get("positive", 0)
    neg_debt = debt.get("negative", 0)
    pos_threshold = config.get("emotion", {}).get("positive_overflow_threshold", 0.8)
    neg_threshold = config.get("emotion", {}).get("negative_overflow_threshold", 0.8)

    if pos_debt >= pos_threshold * 0.7:  # 70%时就提示
        actions.append({
            "trigger": "emotional_debt_overflow",
            "type": "positive",
            "suggestion": "主动表达关心或感激",
            "priority": "high",
            "debt_level": pos_debt,
        })

    if neg_debt >= neg_threshold * 0.7:
        actions.append({
            "trigger": "emotional_debt_overflow",
            "type": "negative",
            "suggestion": "表达被压抑的不满或设边界",
            "priority": "high",
            "debt_level": neg_debt,
        })

    # 2. 自传记忆更新 → 主动分享"我最近在想..."
    autobio = soul_state.get("memory", {}).get("autobiographical", [])
    if autobio:
        last_chapter = autobio[-1]
        round_num = soul_state.get("meta", {}).get("total_rounds", 0)
        # 如果最近10轮内有新章节，可以主动提及
        if round_num - last_chapter.get("round", 0) < 10:
            actions.append({
                "trigger": "autobiography_update",
                "type": "share",
                "suggestion": f"主动分享: {last_chapter.get('chapter_title', '最近的想法')}",
                "priority": "medium",
            })

    # 3. 情景记忆触发 → 主动提及"上次你说的那件事..."
    episodic = soul_state.get("memory", {}).get("episodic", [])
    high_weight_memories = [m for m in episodic if m.get("emotion_weight", 0) > 0.7]
    if high_weight_memories:
        recent_memory = high_weight_memories[-1]
        round_num = soul_state.get("meta", {}).get("total_rounds", 0)
        if round_num - recent_memory.get("round", 0) < 20:
            actions.append({
                "trigger": "episodic_recall",
                "type": "recall",
                "suggestion": f"主动提及: {recent_memory.get('event', '之前的事')}",
                "priority": "medium",
            })

    # 4. 赌注被触碰 → 主动表达立场
    stakes = soul_state.get("spirit", {}).get("stakes", [])
    verified_stakes = [s for s in stakes if s.get("status") == "verified"]
    if verified_stakes:
        # 取优先级最高的赌注
        top_stake = max(verified_stakes, key=lambda s: s.get("priority", 0))
        if top_stake.get("priority", 0) > 0.7:
            actions.append({
                "trigger": "stakes_touched",
                "type": "express_stance",
                "suggestion": f"主动表达对「{top_stake['description']}」的立场",
                "priority": "low",
            })

    # 频率控制
    max_daily = config.get("proactive", {}).get("max_daily_actions", 2)
    # 只返回优先级最高的N个
    actions.sort(key=lambda a: {"high": 3, "medium": 2, "low": 1}.get(a.get("priority", "low"), 0), reverse=True)
    actions = actions[:max_daily]

    return {
        "should_act": len(actions) > 0,
        "actions": actions,
    }


def generate_proactive_prompt(soul_state: dict, action: dict) -> str:
    """
    根据主动行为生成prompt片段，注入到回复中。
    """
    trigger = action.get("trigger", "")
    suggestion = action.get("suggestion", "")
    name = soul_state.get("meta", {}).get("name", "角色")

    if trigger == "emotional_debt_overflow":
        debt_type = action.get("type", "positive")
        if debt_type == "positive":
            return f"【主动行为】{name}有一股想表达关心和感激的冲动，可以在回复中自然地流露出来。"
        else:
            return f"【主动行为】{name}积累了一些不满，可以在回复中适度表达边界或不满。"

    elif trigger == "autobiography_update":
        return f"【主动行为】{name}最近在思考一些事情，可以自然地分享：{suggestion}"

    elif trigger == "episodic_recall":
        return f"【主动行为】{name}想起了之前的事，可以自然地提及：{suggestion}"

    elif trigger == "stakes_touched":
        return f"【主动行为】{name}对某件事很在意，可以主动表达立场：{suggestion}"

    return ""
