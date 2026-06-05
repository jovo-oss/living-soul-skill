"""
活魂 Skill — 赌注蒸馏器
从关键时刻中提取角色在乎什么（赌注/stakes）
赌注不能从普通对话中提取，需要关键时刻触发
"""
import re
from datetime import datetime


# 关键时刻检测模式
CRITICAL_MOMENT_PATTERNS = {
    "主动拒绝": {
        "user_patterns": [r"(帮我|给我|让我|要求|必须)"],
        "reply_patterns": [r"(不行|不可以|拒绝|做不到|不能|不愿意|我拒绝)"],
        "reveals": "底线",
    },
    "异常强烈反应": {
        "user_patterns": [r"(你觉得|你认为|怎么看|说说)"],
        "reply_patterns": [r"(绝对|绝不|一定|必须|无论如何|这是原则)"],
        "reveals": "在乎的事",
    },
    "两难选择": {
        "user_patterns": [r"(如果|假设|要么|二选一|只能选一个)"],
        "reply_patterns": [r"(我选|我会|我宁愿|我更|比起)"],
        "reveals": "优先级",
    },
    "表露脆弱": {
        "user_patterns": [r"(你怕|你担心|你害怕|你不想|你不敢)"],
        "reply_patterns": [r"(其实我|说实话|我确实|我承认|我怕|我担心|我不想失去)"],
        "reveals": "害怕失去的东西",
    },
}


def detect_critical_moment(user_message: str, reply: str) -> dict:
    """
    检测当前对话轮是否包含关键时刻。
    返回检测到的关键时刻类型和揭示的信息。
    """
    detected = []

    for moment_type, patterns in CRITICAL_MOMENT_PATTERNS.items():
        user_match = any(re.search(p, user_message) for p in patterns["user_patterns"])
        reply_match = any(re.search(p, reply) for p in patterns["reply_patterns"])

        if user_match and reply_match:
            detected.append({
                "type": moment_type,
                "reveals": patterns["reveals"],
                "user_snippet": user_message[:80],
                "reply_snippet": reply[:80],
            })

    return {
        "has_critical_moment": len(detected) > 0,
        "moments": detected,
    }


def extract_stake_from_moment(moment: dict, reply: str) -> dict:
    """
    从关键时刻中提取赌注候选。
    """
    reveals = moment.get("reveals", "")
    stake_type_map = {
        "底线": "red_line",
        "在乎的事": "stake",
        "优先级": "priority",
        "害怕失去的东西": "vulnerability",
    }

    stake_type = stake_type_map.get(reveals, "stake")

    # 提取赌注描述（简化：取reply中关键词前后的片段）
    stake_description = reply[:100]  # 简化实现

    return {
        "type": stake_type,
        "description": stake_description,
        "source_moment": moment["type"],
        "evidence_score": 0,
        "status": "hint",  # hint → pending → verified
        "priority": 0.5,
        "observations": [{
            "round": 0,  # 由调用方填充
            "present": True,
            "context": moment["type"],
            "snippet": reply[:50],
        }],
    }


def accumulate_stake(existing_stakes: list, new_stake: dict, round_num: int) -> list:
    """
    累积赌注观察。相同描述的赌注合并，增加证据。
    """
    new_stake["observations"][-1]["round"] = round_num
    desc = new_stake["description"]

    # 查找是否已有类似赌注
    found = False
    for s in existing_stakes:
        # 简单相似度：描述有重叠
        if _is_similar_stake(s["description"], desc):
            s["observations"].extend(new_stake["observations"])
            obs_count = sum(1 for o in s["observations"] if o.get("present", False))
            if obs_count >= 3:
                s["status"] = "pending"
            if obs_count >= 5:
                s["status"] = "verified"
            s["evidence_score"] = min(1.0, obs_count / 10)
            found = True
            break

    if not found:
        existing_stakes.append(new_stake)

    return existing_stakes


def _is_similar_stake(desc_a: str, desc_b: str) -> bool:
    """简化版赌注相似度判断"""
    # 提取关键词
    keywords_a = set(re.findall(r'[\u4e00-\u9fff]{2,4}', desc_a))
    keywords_b = set(re.findall(r'[\u4e00-\u9fff]{2,4}', desc_b))
    if not keywords_a or not keywords_b:
        return False
    overlap = keywords_a & keywords_b
    return len(overlap) / min(len(keywords_a), len(keywords_b)) > 0.3
