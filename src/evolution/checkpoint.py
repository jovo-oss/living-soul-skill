"""
活魂 Skill — 进化检查点 + 进化报告
"""
import json
from datetime import datetime


def run_evolution_checkpoint(soul_state: dict, triggered_events: list, config: dict) -> dict:
    """
    执行进化检查点。
    处理被触发的事件，更新 soul_state。
    """
    round_num = soul_state.get("meta", {}).get("total_rounds", 0)

    for event in triggered_events:
        trigger_type = event.get("trigger_type", "")

        if trigger_type == "stakes_conflict":
            soul_state = _handle_stakes_conflict(soul_state, event)

        elif trigger_type == "relationship_shift":
            soul_state = _handle_relationship_shift(soul_state, event)

        elif trigger_type == "behavior_contradiction":
            # 已在矛盾蒸馏器中处理
            pass

        elif trigger_type == "core_challenge":
            # 核心挑战需要用户确认，这里只记录
            soul_state.setdefault("anchor", {}).setdefault("correction_history", []).append({
                "action": "core_challenge_pending",
                "event": event,
                "round": round_num,
            })

        elif trigger_type == "emotional_debt_overflow":
            soul_state = _handle_debt_overflow(soul_state, event)

    # 更新进化轮次
    soul_state["meta"]["last_evolution_round"] = round_num
    soul_state["meta"]["last_updated"] = datetime.now().isoformat()

    return soul_state


def _handle_stakes_conflict(soul_state: dict, event: dict) -> dict:
    """处理赌注冲突"""
    conflicts = event.get("conflicts", [])
    stakes = soul_state.get("spirit", {}).get("stakes", [])

    for conflict in conflicts:
        # 记录冲突到矛盾列表
        contradictions = soul_state.get("spirit", {}).get("contradictions", [])
        contradictions.append({
            "type": "赌注冲突",
            "description": f"「{conflict['stake_a']}」vs「{conflict['stake_b']}」",
            "condition_a": f"关注{conflict['stake_a']}",
            "tendency_a": conflict["stake_a"],
            "condition_b": f"关注{conflict['stake_b']}",
            "tendency_b": conflict["stake_b"],
            "evidence_score": 0.2,
            "status": "hint",
            "first_seen_round": soul_state.get("meta", {}).get("total_rounds", 0),
        })
        soul_state["spirit"]["contradictions"] = contradictions

    return soul_state


def _handle_relationship_shift(soul_state: dict, event: dict) -> dict:
    """处理关系突变"""
    shifts = event.get("shifts", [])
    # 记录到情景记忆
    for shift in shifts:
        memory = soul_state.get("memory", {})
        episodic = memory.get("episodic", [])
        episodic.append({
            "event": f"关系{shift['dimension']}{shift['direction']}{shift['change']:.1f}",
            "emotion": "surprised" if shift["change"] > 10 else "neutral",
            "emotion_weight": min(1.0, shift["change"] / 20),
            "round": soul_state.get("meta", {}).get("total_rounds", 0),
        })
        soul_state["memory"]["episodic"] = episodic

    return soul_state


def _handle_debt_overflow(soul_state: dict, event: dict) -> dict:
    """处理情感债务溢出"""
    from ..emotion.state import release_emotional_debt
    debt_type = event.get("overflow_type", "negative")
    result = release_emotional_debt(soul_state, debt_type)
    soul_state["emotion"]["emotional_debt"] = result["debt"]

    # 记录溢出事件
    memory = soul_state.get("memory", {})
    episodic = memory.get("episodic", [])
    episodic.append({
        "event": f"情感债务溢出({debt_type}): {result['action_hint']}",
        "emotion": "relief" if debt_type == "positive" else "anger",
        "emotion_weight": 0.8,
        "round": soul_state.get("meta", {}).get("total_rounds", 0),
    })
    soul_state["memory"]["episodic"] = episodic

    return soul_state


def generate_evolution_report(soul_state: dict, triggered_events: list) -> str:
    """
    生成进化报告。
    让用户看到角色"为什么变了"。
    """
    meta = soul_state.get("meta", {})
    name = meta.get("name", "角色")
    round_num = meta.get("total_rounds", 0)

    report = f"# 进化报告 — {name}\n\n"
    report += f"对话轮数: {round_num}\n"
    report += f"时间: {datetime.now().isoformat()}\n\n"

    # 触发事件
    if triggered_events:
        report += "## 本次触发的事件\n\n"
        for i, event in enumerate(triggered_events, 1):
            report += f"### 事件{i}: {event.get('trigger_type', '未知')}\n"
            report += f"- 动作: {event.get('action', '无')}\n"
            if event.get("conflicts"):
                for c in event["conflicts"]:
                    report += f"  - 冲突: {c.get('stake_a', '?')} vs {c.get('stake_b', '?')}\n"
            if event.get("shifts"):
                for s in event["shifts"]:
                    report += f"  - 变化: {s['dimension']}{s['direction']}{s['change']:.1f}\n"
            report += "\n"
    else:
        report += "本次无触发事件（定时兜底检查）\n\n"

    # 当前状态摘要
    report += "## 当前状态摘要\n\n"

    # 核心特质
    core_traits = soul_state.get("immutable", {}).get("core_traits", [])
    report += "### 核心特质\n"
    for t in core_traits:
        report += f"- {t['trait']}: 强度{t['strength']}\n"

    # 赌注
    stakes = soul_state.get("spirit", {}).get("stakes", [])
    verified_stakes = [s for s in stakes if s.get("status") == "verified"]
    report += f"\n### 赌注 ({len(verified_stakes)}个已验证)\n"
    for s in verified_stakes:
        report += f"- {s['description']} (优先级{s.get('priority', '?')})\n"

    # 矛盾
    contradictions = soul_state.get("spirit", {}).get("contradictions", [])
    report += f"\n### 矛盾 ({len(contradictions)}个)\n"
    for c in contradictions:
        report += f"- [{c.get('status', '?')}] {c['description']}\n"

    # 关系
    bond = soul_state.get("relationship", {}).get("bond", {})
    report += f"\n### 关系\n"
    report += f"- 阶段: {bond.get('stage', '?')}\n"
    report += f"- 亲密度: {bond.get('intimacy', 0):.1f}\n"
    report += f"- 信任度: {bond.get('trust', 0):.1f}\n"

    # 情感债务
    debt = soul_state.get("emotion", {}).get("emotional_debt", {})
    report += f"\n### 情感债务\n"
    report += f"- 正面: {debt.get('positive', 0):.2f}\n"
    report += f"- 负面: {debt.get('negative', 0):.2f}\n"

    return report
