"""
活魂 Skill — 行为模式蒸馏器
观察角色在不同情境下的行为选择，提取 if-then 规则
"""
import re
from datetime import datetime


# 情境分类器（简化版）
SITUATION_PATTERNS = {
    "被批评": [r"(你|您)(不对|错了|不好|不行|有问题)", r"批评", r"指责", r"挑剔"],
    "被求助": [r"(帮|救|求|能不能|可以吗)", r"怎么办", r"如何处理"],
    "被赞美": [r"(好|棒|厉害|优秀|不错)", r"喜欢(你|您)", r"欣赏"],
    "被质疑": [r"(真的|确定|靠谱|可信)", r"为什么", r"凭什么"],
    "情感倾诉": [r"(难过|伤心|痛苦|焦虑|害怕|孤独)", r"我(好|很|太)(难|累|烦|怕)"],
    "闲聊": [r"(天气|吃饭|最近|今天|周末)", r"在干嘛"],
    "知识提问": [r"(什么是|怎么|为什么|原理|解释)", r"(区别|不同|比较)"],
}

# 行为分类
BEHAVIOR_CATEGORIES = {
    "反击": [r"(不对|不是|错|胡说|瞎说)", r"但是|可是|然而"],
    "沉默/回避": [r"(嗯|哦|好吧|算了)", r"转移话题"],
    "主动帮助": [r"(我来|让我|帮你|一起)", r"建议|推荐|试试"],
    "犹豫/谨慎": [r"(可能|也许|不太确定|看情况)", r"不过|但是"],
    "情感回应": [r"(理解|懂|感同身受|我也)", r"(心疼|安慰|陪伴)"],
    "直接拒绝": [r"(不行|不可以|拒绝|做不到)", r"不(能|会|想)"],
    "幽默化解": [r"(哈哈|笑|有趣|好玩)", r"开玩笑|逗你"],
}


def classify_situation(user_message: str) -> str:
    """分类用户消息的情境"""
    max_score = 0
    best_situation = "其他"

    for situation, patterns in SITUATION_PATTERNS.items():
        score = sum(1 for p in patterns if re.search(p, user_message))
        if score > max_score:
            max_score = score
            best_situation = situation

    return best_situation if max_score > 0 else "其他"


def classify_behavior(reply: str) -> str:
    """分类角色回复的行为类型"""
    max_score = 0
    best_behavior = "其他"

    for behavior, patterns in BEHAVIOR_CATEGORIES.items():
        score = sum(1 for p in patterns if re.search(p, reply))
        if score > max_score:
            max_score = score
            best_behavior = behavior

    return best_behavior if max_score > 0 else "其他"


def extract_behavior_pattern(user_message: str, reply: str, round_num: int) -> dict:
    """
    从一轮对话中提取行为模式。
    返回一个 if-then 规则候选。
    """
    situation = classify_situation(user_message)
    behavior = classify_behavior(reply)

    return {
        "condition": situation,
        "action": behavior,
        "round": round_num,
        "timestamp": datetime.now().isoformat(),
        "user_snippet": user_message[:50],  # 保留片段用于验证
        "reply_snippet": reply[:50],
    }


def accumulate_behavior_patterns(
    existing_patterns: list,
    new_pattern: dict,
    config: dict = None,
) -> list:
    """
    将新的行为模式累积到已有模式中。
    相同 condition→action 的模式合并，增加计数。
    """
    threshold_pending = 2  # 出现2次进入待观察
    threshold_verified = 4  # 出现4次验证通过

    condition = new_pattern["condition"]
    action = new_pattern["action"]

    # 查找是否已有相同规则
    found = False
    for p in existing_patterns:
        if p["condition"] == condition and p["action"] == action:
            p["count"] = p.get("count", 0) + 1
            p["last_seen_round"] = new_pattern["round"]
            # 更新状态
            if p["count"] >= threshold_verified:
                p["status"] = "verified"
            elif p["count"] >= threshold_pending:
                p["status"] = "pending"
            else:
                p["status"] = "observed"
            found = True
            break

    if not found:
        existing_patterns.append({
            "condition": condition,
            "action": action,
            "count": 1,
            "status": "observed",
            "first_seen_round": new_pattern["round"],
            "last_seen_round": new_pattern["round"],
            "evidence_score": 0,
        })

    return existing_patterns


def calculate_behavior_evidence(patterns: list, total_rounds: int) -> list:
    """
    计算行为模式的证据分数。
    evidence_score = frequency × consistency × context_diversity
    """
    for p in patterns:
        count = p.get("count", 0)
        # frequency: 出现频率
        frequency = count / max(1, total_rounds)
        # consistency: 暂用count作为代理（出现越多越一致）
        consistency = min(1.0, count / 5)
        # context_diversity: 暂用1.0（简化）
        context_diversity = 1.0

        p["evidence_score"] = round(frequency * consistency * context_diversity, 3)

    return patterns
