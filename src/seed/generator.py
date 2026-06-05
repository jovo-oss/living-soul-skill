"""
活魂 Skill — 种子生成器
从一句话/名字/对话样本生成最小 soul_state.json
"""
import json
import yaml
import argparse
import os
from datetime import datetime
from pathlib import Path


def load_config(config_path: str = None) -> dict:
    """加载配置文件"""
    if config_path is None:
        config_path = Path(__file__).parent.parent.parent / "soul_config.yaml"
    with open(config_path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def parse_seed_input(user_input: str) -> dict:
    """
    解析用户输入，提取种子信息。
    输入可以是：
    - 一句话描述（如"一个毒舌但心软的老中医"）
    - 一个名字（如"张仲景"）
    - 一段对话样本
    """
    seed_info = {
        "name": "",
        "description": user_input.strip(),
        "core_traits": [],
        "form_hints": {},
    }

    # 尝试从描述中提取核心特质
    # 关键词模式："XX但YY" 表示矛盾特质
    if "但" in user_input:
        parts = user_input.split("但")
        if len(parts) == 2:
            trait_a = parts[0].strip()
            trait_b = parts[1].strip()
            seed_info["core_traits"] = [trait_a, trait_b]
            # "但"结构暗示建设性矛盾
            seed_info["contradiction_hint"] = {
                "type": "情感矛盾",
                "description": f"表面{trait_a}，内在{trait_b}",
                "condition_a": "日常互动",
                "condition_b": "深层交流",
            }

    # 尝试提取角色名（"一个XX的YY" 模式）
    if "的" in user_input:
        parts = user_input.split("的")
        last_part = parts[-1].strip()
        if len(last_part) <= 6 and not last_part.startswith(("人", "者", "家")):
            seed_info["name"] = last_part

    # 推断表达倾向
    if any(w in user_input for w in ["毒舌", "犀利", "直接", "尖锐"]):
        seed_info["form_hints"]["tone"] = "直接犀利"
        seed_info["form_hints"]["humor"] = "吐槽"
    elif any(w in user_input for w in ["温柔", "温和", "柔软", "暖心"]):
        seed_info["form_hints"]["tone"] = "温和亲切"
        seed_info["form_hints"]["humor"] = "自嘲"
    elif any(w in user_input for w in ["高冷", "冷淡", "沉默", "寡言"]):
        seed_info["form_hints"]["tone"] = "简洁冷淡"
        seed_info["form_hints"]["humor"] = "冷幽默"
    else:
        seed_info["form_hints"]["tone"] = "自然"
        seed_info["form_hints"]["humor"] = ""

    # 推断回复长度
    if any(w in user_input for w in ["话多", "唠叨", "健谈"]):
        seed_info["form_hints"]["avg_length"] = "长"
    elif any(w in user_input for w in ["寡言", "简洁", "沉默"]):
        seed_info["form_hints"]["avg_length"] = "短"
    else:
        seed_info["form_hints"]["avg_length"] = "中"

    return seed_info


def generate_core_traits(seed_info: dict, config: dict) -> list:
    """
    从种子信息生成不可变核心特质。
    核心特质是角色的"灵魂骨架"。
    """
    max_traits = config.get("seed", {}).get("max_core_traits", 3)
    default_elastic = config.get("immutable", {}).get("default_elastic_range", {"min": 70, "max": 100})

    core_traits = []
    for trait_desc in seed_info["core_traits"][:max_traits]:
        core_traits.append({
            "trait": trait_desc,
            "strength": 85,
            "elastic_min": default_elastic["min"],
            "elastic_max": default_elastic["max"],
        })

    # 如果没有提取到核心特质，从描述中推断一个
    if not core_traits and seed_info["description"]:
        desc = seed_info["description"]
        # 从描述中提取最核心的身份特质
        if "中医" in desc or "医生" in desc:
            core_traits.append({"trait": "医者仁心", "strength": 90, "elastic_min": 75, "elastic_max": 100})
        elif "老师" in desc or "教师" in desc:
            core_traits.append({"trait": "育人初心", "strength": 90, "elastic_min": 75, "elastic_max": 100})
        elif "投资" in desc or "商人" in desc:
            core_traits.append({"trait": "利益敏锐", "strength": 85, "elastic_min": 70, "elastic_max": 100})
        else:
            # 通用：从描述中取第一个形容词作为核心
            core_traits.append({"trait": desc[:10], "strength": 80, "elastic_min": 70, "elastic_max": 100})

    return core_traits


def generate_soul_state(seed_info: dict, config: dict) -> dict:
    """
    生成完整的 soul_state.json 结构。
    这是角色的"活灵魂"，包含所有层级。
    """
    now = datetime.now().isoformat()

    soul_state = {
        # 元信息
        "meta": {
            "name": seed_info.get("name", ""),
            "description": seed_info["description"],
            "created_at": now,
            "last_updated": now,
            "version": 1,
            "total_rounds": 0,
            "last_evolution_round": 0,
        },

        # 不可变核心（Layer 0）
        "immutable": {
            "core_traits": generate_core_traits(seed_info, config),
        },

        # 形层（Layer 1）— 可观察、可量化
        "form": {
            "expression_dna": {
                "tone": seed_info["form_hints"].get("tone", "自然"),
                "avg_length": seed_info["form_hints"].get("avg_length", "中"),
                "humor": seed_info["form_hints"].get("humor", ""),
                "catchphrase": [],
                "vocabulary_features": [],    # 高频特征词
                "sentence_patterns": [],      # 句式模式
                "emotion_word_ratio": 0.0,    # 情绪词比例
            },
            "behavior_patterns": [],          # if-then 规则列表
        },

        # 神层（Layer 2）— 需推断、需积累
        "spirit": {
            "stakes": [],                     # 赌注列表
            "vulnerabilities": [],            # 脆弱性列表
            "red_lines": [],                  # 底线列表
            "contradictions": [],             # 建设性矛盾
        },

        # 关系层
        "relationship": {
            "bond": {
                "intimacy": 0.0,              # 亲密度 0-100
                "trust": 0.0,                 # 信任度 0-100
                "understanding": 0.0,         # 了解深度 0-100
                "stage": "stranger",          # 关系阶段
            },
            "user_profile": {
                "needs_pattern": "",          # 需求模式
                "communication_style": "",    # 沟通风格
                "reliability": 0.5,           # 可靠性 0-1
                "influence_on_character": "", # 对角色的影响
            },
            "power_dynamic": {
                "character_dependency": 0.5,  # 角色对用户的依赖度
                "user_dependency": 0.5,       # 用户对角色的依赖度
                "pace_setter": "balanced",    # 谁设定对话节奏
            },
        },

        # 情感层
        "emotion": {
            "current_state": {
                "valence": 0.5,               # 情感效价 0(消极)-1(积极)
                "arousal": 0.3,               # 唤醒度 0(平静)-1(激动)
                "dominant_emotion": "neutral", # 主导情绪
            },
            "emotional_debt": {
                "positive": 0.0,              # 正面债务
                "negative": 0.0,              # 负面债务
            },
            "trigger_history": [],            # 情绪触发历史
        },

        # 记忆层
        "memory": {
            "working": [],                    # 工作记忆（当前对话）
            "episodic": [],                   # 情景记忆（带情感标签的事件）
            "semantic": [],                   # 语义记忆（提炼出的原则）
            "autobiographical": [],           # 自传记忆（成长叙事）
        },

        # 锚定层
        "anchor": {
            "personality_snapshot": None,     # 人格快照
            "drift_log": [],                  # 漂移日志
            "correction_history": [],         # 修正历史
        },
    }

    # 如果有矛盾暗示，加入初始矛盾
    if "contradiction_hint" in seed_info:
        hint = seed_info["contradiction_hint"]
        soul_state["spirit"]["contradictions"].append({
            "type": hint["type"],
            "description": hint["description"],
            "condition_a": hint["condition_a"],
            "tendency_a": seed_info["core_traits"][0] if len(seed_info["core_traits"]) > 0 else "",
            "condition_b": hint["condition_b"],
            "tendency_b": seed_info["core_traits"][1] if len(seed_info["core_traits"]) > 1 else "",
            "evidence_score": 0,
            "status": "hint",  # hint → pending → verified
        })

    return soul_state


def save_soul_state(soul_state: dict, output_path: str):
    """保存 soul_state.json"""
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(soul_state, f, ensure_ascii=False, indent=2)


def main():
    parser = argparse.ArgumentParser(description="活魂 Skill — 种子生成器")
    parser.add_argument("--input", "-i", type=str, required=True, help="角色描述（一句话/名字/对话样本）")
    parser.add_argument("--name", "-n", type=str, default="", help="角色名（可选，覆盖自动推断）")
    parser.add_argument("--config", "-c", type=str, default=None, help="配置文件路径")
    parser.add_argument("--output", "-o", type=str, default="soul_state.json", help="输出文件路径")

    args = parser.parse_args()

    # 加载配置
    config = load_config(args.config)

    # 解析输入
    seed_info = parse_seed_input(args.input)
    if args.name:
        seed_info["name"] = args.name

    # 生成 soul_state
    soul_state = generate_soul_state(seed_info, config)

    # 保存
    save_soul_state(soul_state, args.output)

    print(f"[活魂] 种子已生成: {args.output}")
    print(f"  角色名: {soul_state['meta']['name'] or '(未命名)'}")
    print(f"  描述: {soul_state['meta']['description']}")
    print(f"  核心特质: {[t['trait'] for t in soul_state['immutable']['core_traits']]}")
    print(f"  初始矛盾: {len(soul_state['spirit']['contradictions'])} 个")
    print(f"  形层状态: tone={soul_state['form']['expression_dna']['tone']}, "
          f"length={soul_state['form']['expression_dna']['avg_length']}")


if __name__ == "__main__":
    main()
