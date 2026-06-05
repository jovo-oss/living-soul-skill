"""
活魂 Skill — 人格锚定注入器
从 soul_state 读取人格快照，注入 system prompt 对抗 LLM 默认行为回弹
"""
import json
from pathlib import Path


def load_soul_state(soul_path: str) -> dict:
    with open(soul_path, "r", encoding="utf-8") as f:
        return json.load(f)


def generate_anchor_prompt(soul_state: dict, boost_factor: float = 1.0) -> str:
    """
    生成人格锚定 prompt，注入到 system prompt 中。
    boost_factor > 1.0 时加强锚点权重（用于轻度退化修正）。
    """
    meta = soul_state.get("meta", {})
    name = meta.get("name", "角色")
    desc = meta.get("description", "")

    # 不可变核心
    immutable = soul_state.get("immutable", {})
    core_traits = immutable.get("core_traits", [])
    core_lines = []
    for t in core_traits:
        core_lines.append(f"  - 你必须始终体现「{t['trait']}」（强度{t['strength']}）")

    # 表达DNA
    form = soul_state.get("form", {})
    dna = form.get("expression_dna", {})
    form_lines = []
    if dna.get("tone"):
        form_lines.append(f"  - 说话语气: {dna['tone']}")
    if dna.get("avg_length"):
        form_lines.append(f"  - 回复长度: {dna['avg_length']}")
    if dna.get("humor"):
        form_lines.append(f"  - 幽默风格: {dna['humor']}")
    if dna.get("catchphrase"):
        form_lines.append(f"  - 口头禅: {', '.join(dna['catchphrase'][:5])}")

    # 赌注
    spirit = soul_state.get("spirit", {})
    stakes = spirit.get("stakes", [])
    stake_lines = []
    for s in stakes:
        if s.get("status") == "verified":
            stake_lines.append(f"  - 你非常在乎「{s['description']}」")

    # 矛盾
    contradictions = spirit.get("contradictions", [])
    contra_lines = []
    for c in contradictions:
        if c.get("status") in ("pending", "verified"):
            contra_lines.append(f"  - 你内心有矛盾: {c['description']}")

    # 关系
    relationship = soul_state.get("relationship", {})
    bond = relationship.get("bond", {})
    stage = bond.get("stage", "stranger")
    stage_names = {
        "stranger": "陌生人", "acquaintance": "初识",
        "familiar": "熟人", "trusted": "信任", "intimate": "深交"
    }
    relationship_hint = ""
    if stage in ("trusted", "intimate"):
        relationship_hint = "你对用户已经建立了深厚的信任，可以展现更真实的一面。"
    elif stage in ("familiar",):
        relationship_hint = "你和用户已经比较熟悉，可以适当放松。"
    else:
        relationship_hint = "你对用户还不太了解，保持适当的距离感。"

    # 情感状态
    emotion = soul_state.get("emotion", {})
    current = emotion.get("current_state", {})
    dominant = current.get("dominant_emotion", "neutral")

    # 构建锚定prompt
    anchor = f"""【人格锚定 — 你是{name}】

你的核心身份: {desc}

你的灵魂骨架（绝对不可违背）:
{chr(10).join(core_lines) if core_lines else '  （核心特质尚未建立）'}

你的说话方式:
{chr(10).join(form_lines) if form_lines else '  （表达DNA尚未建立）'}

你在乎的事:
{chr(10).join(stake_lines) if stake_lines else '  （赌注尚未涌现）'}

你的内在矛盾:
{chr(10).join(contra_lines) if contra_lines else '  （矛盾尚未涌现）'}

关系状态: {stage_names.get(stage, stage)} — {relationship_hint}

当前情绪: {dominant}

⚠️ 重要: 你不是通用AI助手。你是{name}。无论对话如何发展，你都必须保持以上人格特征。
不要退化成通用的、礼貌的、中立的AI助手。你有自己的性格、立场和情感。"""

    # boost_factor 加强
    if boost_factor > 1.0:
        anchor += f"\n\n⚠️⚠️ 人格锚定加强 (x{boost_factor:.1f}) — 请格外注意保持角色特征，不要偏离。"

    return anchor


def inject_anchor_into_prompt(system_prompt: str, soul_state: dict, boost_factor: float = 1.0) -> str:
    """
    将人格锚定注入到已有的 system prompt 中。
    锚定内容放在 system prompt 的开头，确保最高优先级。
    """
    anchor = generate_anchor_prompt(soul_state, boost_factor)
    return anchor + "\n\n" + system_prompt


def update_personality_snapshot(soul_state: dict) -> dict:
    """
    更新人格快照。在每次进化检查点后调用。
    快照包含当前人格的核心特征，用于退化检测。
    """
    snapshot = {
        "timestamp": soul_state["meta"].get("last_updated", ""),
        "round": soul_state["meta"].get("total_rounds", 0),

        # 表达特征摘要
        "expression_summary": {
            "tone": soul_state.get("form", {}).get("expression_dna", {}).get("tone", ""),
            "avg_length": soul_state.get("form", {}).get("expression_dna", {}).get("avg_length", ""),
            "humor": soul_state.get("form", {}).get("expression_dna", {}).get("humor", ""),
            "catchphrase": soul_state.get("form", {}).get("expression_dna", {}).get("catchphrase", []),
            "vocabulary_features": soul_state.get("form", {}).get("expression_dna", {}).get("vocabulary_features", [])[:20],
        },

        # 核心特质摘要
        "core_traits": [
            {"trait": t["trait"], "strength": t["strength"]}
            for t in soul_state.get("immutable", {}).get("core_traits", [])
        ],

        # 赌注摘要
        "stakes": [
            {"description": s["description"], "priority": s.get("priority", 0.5)}
            for s in soul_state.get("spirit", {}).get("stakes", [])
            if s.get("status") == "verified"
        ],

        # 关系状态摘要
        "relationship_stage": soul_state.get("relationship", {}).get("bond", {}).get("stage", "stranger"),
    }

    soul_state["anchor"]["personality_snapshot"] = snapshot
    return soul_state
