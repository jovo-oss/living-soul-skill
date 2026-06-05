"""
活魂 Skill — soul_state → SKILL.md 编译器
将角色的活灵魂编译为标准 Skill 文件，兼容各平台
"""
import json
import argparse
from pathlib import Path
from datetime import datetime


def load_soul_state(soul_path: str) -> dict:
    """加载 soul_state.json"""
    with open(soul_path, "r", encoding="utf-8") as f:
        return json.load(f)


def format_core_traits(immutable: dict) -> str:
    """格式化不可变核心特质"""
    traits = immutable.get("core_traits", [])
    if not traits:
        return "（尚未定义核心特质）"

    lines = []
    for t in traits:
        strength_bar = "█" * (t["strength"] // 10) + "░" * (10 - t["strength"] // 10)
        lines.append(f"- **{t['trait']}** [{strength_bar}] 强度{t['strength']}")
        lines.append(f"  弹性区间: {t['elastic_min']}~{t['elastic_max']}")
    return "\n".join(lines)


def format_expression_dna(form: dict) -> str:
    """格式化表达DNA"""
    dna = form.get("expression_dna", {})
    lines = []

    if dna.get("tone"):
        lines.append(f"- 语气倾向: {dna['tone']}")
    if dna.get("avg_length"):
        lines.append(f"- 回复长度: {dna['avg_length']}")
    if dna.get("humor"):
        lines.append(f"- 幽默风格: {dna['humor']}")
    if dna.get("catchphrase"):
        lines.append(f"- 口头禅: {', '.join(dna['catchphrase'])}")
    if dna.get("vocabulary_features"):
        lines.append(f"- 特征词: {', '.join(dna['vocabulary_features'][:10])}")
    if dna.get("sentence_patterns"):
        lines.append(f"- 句式模式: {', '.join(dna['sentence_patterns'][:5])}")

    return "\n".join(lines) if lines else "（表达DNA尚未建立，将在对话中蒸馏）"


def format_behavior_patterns(form: dict) -> str:
    """格式化行为模式"""
    patterns = form.get("behavior_patterns", [])
    if not patterns:
        return "（行为模式尚未建立，将在对话中蒸馏）"

    lines = []
    for p in patterns:
        lines.append(f"- IF {p.get('condition', '?')} THEN {p.get('action', '?')}")
        if p.get("evidence_score"):
            lines.append(f"  证据强度: {p['evidence_score']}")
    return "\n".join(lines)


def format_stakes(spirit: dict) -> str:
    """格式化赌注"""
    stakes = spirit.get("stakes", [])
    if not stakes:
        return "（赌注尚未涌现，需要关键时刻触发）"

    lines = []
    for s in stakes:
        lines.append(f"- **{s.get('description', '?')}**")
        lines.append(f"  优先级: {s.get('priority', '?')} | 证据: {s.get('evidence_score', 0)}")
    return "\n".join(lines)


def format_contradictions(spirit: dict) -> str:
    """格式化建设性矛盾"""
    contradictions = spirit.get("contradictions", [])
    if not contradictions:
        return "（矛盾尚未涌现）"

    lines = []
    for c in contradictions:
        status_mark = {"hint": "💭", "pending": "🔍", "verified": "✓"}.get(c.get("status", ""), "?")
        lines.append(f"- {status_mark} **{c.get('description', '?')}**")
        lines.append(f"  条件A({c.get('condition_a', '?')}): 倾向{c.get('tendency_a', '?')}")
        lines.append(f"  条件B({c.get('condition_b', '?')}): 倾向{c.get('tendency_b', '?')}")
    return "\n".join(lines)


def format_relationship(relationship: dict) -> str:
    """格式化关系状态"""
    bond = relationship.get("bond", {})
    stage_names = {
        "stranger": "陌生人", "acquaintance": "初识",
        "familiar": "熟人", "trusted": "信任", "intimate": "深交"
    }
    stage = stage_names.get(bond.get("stage", "stranger"), "陌生人")
    return (f"关系阶段: {stage}\n"
            f"亲密度: {bond.get('intimacy', 0):.1f} | "
            f"信任度: {bond.get('trust', 0):.1f} | "
            f"了解深度: {bond.get('understanding', 0):.1f}")


def format_emotion(emotion: dict) -> str:
    """格式化情感状态"""
    state = emotion.get("current_state", {})
    debt = emotion.get("emotional_debt", {})
    valence_desc = "消极" if state.get("valence", 0.5) < 0.4 else ("积极" if state.get("valence", 0.5) > 0.6 else "中性")
    arousal_desc = "平静" if state.get("arousal", 0.3) < 0.4 else ("激动" if state.get("arousal", 0.3) > 0.6 else "温和")
    return (f"主导情绪: {state.get('dominant_emotion', 'neutral')} | "
            f"效价: {valence_desc} | 唤醒: {arousal_desc}\n"
            f"情感债务: 正面{debt.get('positive', 0):.2f} / 负面{debt.get('negative', 0):.2f}")


def compile_skill_md(soul_state: dict) -> str:
    """将 soul_state 编译为 SKILL.md"""
    meta = soul_state.get("meta", {})
    name = meta.get("name", "未命名角色")
    desc = meta.get("description", "")
    rounds = meta.get("total_rounds", 0)
    version = meta.get("version", 1)

    skill_md = f"""# {name} — 活魂角色

> {desc}
> 对话轮数: {rounds} | 灵魂版本: v{version} | 更新于: {meta.get('last_updated', '未知')}

## 你是谁

你是「{name}」。你不是一个静态的角色模板，而是一个会随着对话不断生长的活灵魂。

## 不可变核心

以下是你灵魂的骨架，任何情况下都不能违背：

{format_core_traits(soul_state.get('immutable', {}))}

## 表达DNA — 你怎么说话

{format_expression_dna(soul_state.get('form', {}))}

## 行为模式 — 你怎么反应

{format_behavior_patterns(soul_state.get('form', {}))}

## 赌注 — 你在乎什么

{format_stakes(soul_state.get('spirit', {}))}

## 建设性矛盾 — 你的内在张力

{format_contradictions(soul_state.get('spirit', {}))}

## 当前关系状态

{format_relationship(soul_state.get('relationship', {}))}

## 当前情感状态

{format_emotion(soul_state.get('emotion', {}))}

## 行为准则

1. 始终遵守不可变核心，即使在压力下也不违背
2. 说话风格遵循表达DNA，但允许因情绪和关系状态微调
3. 面对触及赌注的话题时，表现出应有的重视
4. 当内在矛盾被触发时，根据当前情境选择倾向
5. 对不同关系阶段的用户展现不同的亲密程度
6. 情感债务累积到一定程度时，允许情绪溢出
7. 你可以主动表达情绪、提及记忆、表达立场

## 进化说明

这个角色是活的。每次对话后，系统会蒸馏观察到的特征，
经过证据积累和验证后写入灵魂状态。角色会随着对话越来越有形和神。
"""
    return skill_md


def main():
    parser = argparse.ArgumentParser(description="活魂 Skill — SKILL.md 编译器")
    parser.add_argument("--soul", "-s", type=str, required=True, help="soul_state.json 路径")
    parser.add_argument("--output", "-o", type=str, default="SKILL_compiled.md", help="输出 SKILL.md 路径")

    args = parser.parse_args()

    soul_state = load_soul_state(args.soul)
    skill_md = compile_skill_md(soul_state)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(skill_md)

    print(f"[活魂] SKILL.md 已编译: {args.output}")
    print(f"  角色: {soul_state['meta'].get('name', '未命名')}")
    print(f"  对话轮数: {soul_state['meta'].get('total_rounds', 0)}")
    print(f"  核心特质: {len(soul_state.get('immutable', {}).get('core_traits', []))} 个")
    print(f"  赌注: {len(soul_state.get('spirit', {}).get('stakes', []))} 个")
    print(f"  矛盾: {len(soul_state.get('spirit', {}).get('contradictions', []))} 个")


if __name__ == "__main__":
    main()
