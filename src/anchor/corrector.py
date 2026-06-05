"""
活魂 Skill — 锚定修正器
根据退化检测结果，执行不同级别的修正
"""
from .injector import generate_anchor_prompt


def correct_drift(soul_state: dict, drift_result: dict, original_reply: str = "") -> dict:
    """
    根据退化严重程度执行修正。
    返回修正策略和可能的修正后prompt。
    """
    severity = drift_result.get("severity", "none")

    if severity == "none":
        return {"action": "none", "message": "人格锚定正常，无需修正"}

    elif severity == "mild":
        # 轻度退化：下一轮加强锚点权重
        boost = 1.5
        anchor = generate_anchor_prompt(soul_state, boost_factor=boost)
        return {
            "action": "boost_anchor",
            "boost_factor": boost,
            "enhanced_anchor": anchor,
            "message": f"轻度退化检测，锚点权重提升至{boost}x",
            "signals": drift_result.get("all_signals", []),
        }

    elif severity == "medium":
        # 中度退化：建议重新生成当前回复
        correction_hint = _build_correction_hint(soul_state, drift_result)
        return {
            "action": "regenerate",
            "correction_hint": correction_hint,
            "message": "中度退化检测，建议重新生成回复",
            "signals": drift_result.get("all_signals", []),
        }

    elif severity == "severe":
        # 重度退化：回退到上一个稳定快照
        return {
            "action": "rollback",
            "message": "重度退化检测，建议回退到上一个稳定快照",
            "signals": drift_result.get("all_signals", []),
            "original_reply_issues": drift_result.get("all_signals", []),
        }

    return {"action": "none", "message": "未知严重程度"}


def _build_correction_hint(soul_state: dict, drift_result: dict) -> str:
    """
    构建修正提示，指导LLM重新生成更符合人格的回复。
    """
    signals = drift_result.get("all_signals", [])
    meta = soul_state.get("meta", {})
    name = meta.get("name", "角色")

    hint = f"【修正提示】你的上一条回复偏离了{name}的人格特征：\n"
    for signal in signals:
        hint += f"- {signal}\n"
    hint += f"\n请重新以{name}的身份回复，确保：\n"

    # 根据退化信号给出具体修正建议
    core_traits = soul_state.get("immutable", {}).get("core_traits", [])
    for t in core_traits:
        hint += f"- 体现「{t['trait']}」的核心特质\n"

    dna = soul_state.get("form", {}).get("expression_dna", {})
    if dna.get("tone"):
        hint += f"- 使用{dna['tone']}的语气\n"

    hint += "- 不要使用通用AI助手的表达方式\n"

    return hint


def apply_correction(soul_state: dict, correction: dict) -> dict:
    """
    应用修正到 soul_state。
    记录修正历史。
    """
    action = correction.get("action", "none")
    if action == "none":
        return soul_state

    # 记录修正历史
    soul_state.setdefault("anchor", {}).setdefault("correction_history", []).append({
        "action": action,
        "message": correction.get("message", ""),
        "signals": correction.get("signals", []),
        "round": soul_state.get("meta", {}).get("total_rounds", 0),
    })

    return soul_state
