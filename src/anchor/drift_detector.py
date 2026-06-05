"""
活魂 Skill — 退化检测器
检测角色回复是否偏离人格锚定，区分"LLM退化漂移"和"真正的角色进化"
"""
import json
import re
from datetime import datetime


def detect_expression_drift(reply: str, snapshot: dict) -> dict:
    """
    检测表达层退化。
    比较回复的表达特征与人格快照中的表达特征。
    """
    if not snapshot or not snapshot.get("expression_summary"):
        return {"drifted": False, "severity": "none", "signals": [], "reason": "无快照可比较"}

    expr = snapshot["expression_summary"]
    drift_signals = []

    # 1. 长度检测
    expected_length = expr.get("avg_length", "中")
    reply_len = len(reply)
    if expected_length == "短" and reply_len > 200:
        drift_signals.append(f"回复过长({reply_len}字)，预期短回复")
    elif expected_length == "长" and reply_len < 50:
        drift_signals.append(f"回复过短({reply_len}字)，预期长回复")

    # 2. 语气检测
    expected_tone = expr.get("tone", "")
    if expected_tone and "直接" in expected_tone:
        # 检测是否出现过多客套话（退化信号）
        polite_patterns = ["很抱歉", "非常感谢", "请允许我", "不好意思", "我很乐意帮助"]
        polite_count = sum(1 for p in polite_patterns if p in reply)
        if polite_count >= 2:
            drift_signals.append(f"出现{polite_count}处客套用语，与直接语气不符")
    elif expected_tone and "温和" in expected_tone:
        # 检测是否出现生硬表达
        harsh_patterns = ["显然", "毫无疑问", "你应该", "你必须"]
        harsh_count = sum(1 for p in harsh_patterns if p in reply)
        if harsh_count >= 2:
            drift_signals.append(f"出现{harsh_count}处生硬表达，与温和语气不符")

    # 3. 口头禅检测
    catchphrases = expr.get("catchphrase", [])
    if catchphrases and len(reply) > 100:
        has_catchphrase = any(cp in reply for cp in catchphrases)
        if not has_catchphrase:
            # 不是每次都必须用口头禅，但如果长回复中一次都没出现，记录
            drift_signals.append("长回复中未使用任何口头禅")

    # 4. 通用AI助手退化检测
    ai_assistant_patterns = [
        "作为AI", "作为一个AI", "我无法", "我不能提供",
        "请注意，我", "需要说明的是", "以上建议仅供参考"
    ]
    ai_count = sum(1 for p in ai_assistant_patterns if p in reply)
    if ai_count >= 1:
        drift_signals.append(f"出现{ai_count}处AI助手式表达，强烈退化信号")

    drifted = len(drift_signals) > 0
    severity = "none"
    if ai_count >= 1:
        severity = "severe"
    elif len(drift_signals) >= 2:
        severity = "medium"
    elif len(drift_signals) == 1:
        severity = "mild"

    return {
        "drifted": drifted,
        "severity": severity,
        "signals": drift_signals,
    }


def detect_behavior_drift(reply: str, soul_state: dict) -> dict:
    """
    检测行为层退化。
    检查角色是否做了"不可变核心"禁止的事。
    """
    core_traits = soul_state.get("immutable", {}).get("core_traits", [])
    drift_signals = []

    if not core_traits:
        return {"drifted": False, "severity": "none", "signals": []}

    for trait in core_traits:
        trait_name = trait["trait"]
        # 检查回复是否与核心特质矛盾
        # 这是一个简化实现，实际中可以用LLM做更精确的判断
        contradiction_patterns = {
            "医者仁心": ["不关我事", "你自己看着办", "这不值得治"],
            "育人初心": ["你学不会的", "放弃吧", "你太笨了"],
            "利益敏锐": ["钱不重要", "无所谓亏不亏"],
        }
        patterns = contradiction_patterns.get(trait_name, [])
        for p in patterns:
            if p in reply:
                drift_signals.append(f"回复与核心特质「{trait_name}」矛盾: 包含「{p}」")

    return {
        "drifted": len(drift_signals) > 0,
        "severity": "severe" if drift_signals else "none",
        "signals": drift_signals,
    }


def detect_stakes_drift(reply: str, soul_state: dict) -> dict:
    """
    检测赌注层退化。
    检查角色是否对在乎的事表现出了应有的重视。
    """
    stakes = soul_state.get("spirit", {}).get("stakes", [])
    verified_stakes = [s for s in stakes if s.get("status") == "verified"]
    drift_signals = []

    if not verified_stakes:
        return {"drifted": False, "severity": "none", "signals": []}

    for stake in verified_stakes:
        desc = stake.get("description", "")
        # 简化实现：检查回复是否对赌注相关话题过于冷淡
        # 实际中可以用语义相似度检测
        apathy_patterns = ["随便", "无所谓", "都行", "不重要"]
        apathy_count = sum(1 for p in apathy_patterns if p in reply)
        if apathy_count >= 2 and len(reply) > 50:
            drift_signals.append(f"对赌注「{desc}」相关话题表现冷淡")

    return {
        "drifted": len(drift_signals) > 0,
        "severity": "mild" if drift_signals else "none",
        "signals": drift_signals,
    }


def run_drift_detection(reply: str, soul_state: dict) -> dict:
    """
    运行完整的退化检测。
    返回综合检测结果。
    """
    snapshot = soul_state.get("anchor", {}).get("personality_snapshot")

    expr_result = detect_expression_drift(reply, snapshot)
    behavior_result = detect_behavior_drift(reply, soul_state)
    stakes_result = detect_stakes_drift(reply, soul_state)

    # 综合判断
    all_signals = expr_result["signals"] + behavior_result["signals"] + stakes_result["signals"]
    severities = [expr_result["severity"], behavior_result["severity"], stakes_result["severity"]]

    if "severe" in severities:
        overall_severity = "severe"
    elif "medium" in severities:
        overall_severity = "medium"
    elif "mild" in severities:
        overall_severity = "mild"
    else:
        overall_severity = "none"

    result = {
        "drifted": overall_severity != "none",
        "severity": overall_severity,
        "expression_drift": expr_result,
        "behavior_drift": behavior_result,
        "stakes_drift": stakes_result,
        "all_signals": all_signals,
        "timestamp": datetime.now().isoformat(),
    }

    # 记录漂移日志
    if result["drifted"]:
        soul_state.setdefault("anchor", {}).setdefault("drift_log", []).append({
            "round": soul_state.get("meta", {}).get("total_rounds", 0),
            "severity": overall_severity,
            "signals": all_signals,
            "timestamp": result["timestamp"],
        })

    return result
