"""
活魂 Skill — 主入口
整合所有模块，提供完整的对话蒸馏流程
"""
import json
import yaml
import argparse
from pathlib import Path
from datetime import datetime

from src.seed.generator import generate_soul_state, parse_seed_input, save_soul_state
from src.anchor.injector import generate_anchor_prompt, update_personality_snapshot
from src.anchor.drift_detector import run_drift_detection
from src.anchor.corrector import correct_drift, apply_correction
from src.distill.form.expression_dna import analyze_expression, accumulate_expression_evidence
from src.distill.form.behavior import extract_behavior_pattern, accumulate_behavior_patterns, classify_situation
from src.distill.spirit.stakes import detect_critical_moment, extract_stake_from_moment, accumulate_stake
from src.distill.spirit.contradiction import detect_contradiction, record_contradiction
from src.distill.evidence import EvidenceBuffer
from src.distill.validator import run_validation
from src.evolution.triggers import run_all_triggers
from src.evolution.checkpoint import run_evolution_checkpoint, generate_evolution_report
from src.emotion.state import update_emotional_state, accumulate_emotional_debt, update_bond
from src.memory.layers import (
    add_working_memory, add_episodic_memory, add_semantic_memory,
    add_autobiographical_chapter, compress_episodic_memory
)
from src.compiler.skill_compiler import compile_skill_md


class LivingSoul:
    """活魂 Skill 主类"""

    def __init__(self, soul_path: str = "soul_state.json", config_path: str = None):
        self.soul_path = soul_path
        self.config = self._load_config(config_path)
        self.soul_state = self._load_soul_state()
        self.evidence_buffer = EvidenceBuffer(self.config)

        # 保存上一轮的关系状态（用于检测突变）
        self._prev_bond = self.soul_state.get("relationship", {}).get("bond", {}).copy()

    def _load_config(self, config_path: str = None) -> dict:
        if config_path is None:
            config_path = Path(__file__).parent / "soul_config.yaml"
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            return {}

    def _load_soul_state(self) -> dict:
        try:
            with open(self.soul_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except FileNotFoundError:
            return {}

    def save(self):
        """保存 soul_state"""
        self.soul_state["meta"]["last_updated"] = datetime.now().isoformat()
        with open(self.soul_path, "w", encoding="utf-8") as f:
            json.dump(self.soul_state, f, ensure_ascii=False, indent=2)

    def process_turn(self, user_message: str, reply: str) -> dict:
        """
        处理一轮对话。
        这是核心方法，整合所有蒸馏、检测、进化流程。
        """
        # 1. 更新元信息
        self.soul_state["meta"]["total_rounds"] += 1
        round_num = self.soul_state["meta"]["total_rounds"]

        # 2. 添加工作记忆
        self.soul_state["memory"] = add_working_memory(
            self.soul_state["memory"], "user", user_message, round_num
        )
        self.soul_state["memory"] = add_working_memory(
            self.soul_state["memory"], "assistant", reply, round_num
        )

        # 3. 退化检测
        drift_result = run_drift_detection(reply, self.soul_state)
        if drift_result["drifted"]:
            correction = correct_drift(self.soul_state, drift_result, reply)
            self.soul_state = apply_correction(self.soul_state, correction)

        # 4. 形层蒸馏
        # 4a. 表达DNA
        expr_features = analyze_expression(reply)
        if expr_features:
            self.soul_state["form"]["expression_dna"] = accumulate_expression_evidence(
                self.soul_state["form"]["expression_dna"], expr_features, round_num
            )
            # 添加到证据缓冲区
            self.evidence_buffer.add_observation(
                f"expression_{expr_features.get('detected_tone', 'unknown')}",
                "form",
                {"round": round_num, "present": True, "context": "expression"}
            )

        # 4b. 行为模式
        situation = classify_situation(user_message)
        behavior_pattern = extract_behavior_pattern(user_message, reply, round_num)
        self.soul_state["form"]["behavior_patterns"] = accumulate_behavior_patterns(
            self.soul_state["form"]["behavior_patterns"], behavior_pattern, self.config
        )

        # 5. 神层蒸馏
        # 5a. 关键时刻检测 → 赌注
        critical = detect_critical_moment(user_message, reply)
        if critical["has_critical_moment"]:
            for moment in critical["moments"]:
                stake = extract_stake_from_moment(moment, reply)
                self.soul_state["spirit"]["stakes"] = accumulate_stake(
                    self.soul_state["spirit"]["stakes"], stake, round_num
                )
                # 添加到证据缓冲区
                self.evidence_buffer.add_observation(
                    f"stake_{stake['description'][:20]}",
                    "spirit",
                    {"round": round_num, "present": True, "context": moment["type"]}
                )

            # 添加情景记忆（关键时刻）
            self.soul_state["memory"] = add_episodic_memory(
                self.soul_state["memory"],
                f"关键时刻: {critical['moments'][0]['type']}",
                "significant",
                0.8,
                round_num,
            )

        # 5b. 矛盾检测
        contradiction_result = detect_contradiction(
            self.soul_state, user_message, reply, round_num
        )
        if contradiction_result.get("has_contradiction") and contradiction_result.get("is_constructive"):
            self.soul_state = record_contradiction(self.soul_state, contradiction_result)

        # 6. 情感更新
        self.soul_state["emotion"]["current_state"] = update_emotional_state(
            self.soul_state["emotion"]["current_state"], situation, self.config
        )
        self.soul_state["emotion"]["emotional_debt"] = accumulate_emotional_debt(
            self.soul_state, situation, reply, self.config
        )

        # 7. 关系更新
        self.soul_state["relationship"]["bond"] = update_bond(
            self.soul_state["relationship"]["bond"], situation, reply, self.config
        )

        # 8. 事件驱动进化
        triggered = run_all_triggers(
            self.soul_state, self._prev_bond, user_message,
            contradiction_result, self.config
        )
        if triggered:
            self.soul_state = run_evolution_checkpoint(self.soul_state, triggered, self.config)

        # 9. 兜底检查点
        fallback_interval = self.config.get("evolution", {}).get("fallback_checkpoint_interval", 100)
        if round_num % fallback_interval == 0:
            # 轻量检查：更新人格快照
            self.soul_state = update_personality_snapshot(self.soul_state)

        # 10. 记忆压缩
        self.soul_state["memory"] = compress_episodic_memory(self.soul_state["memory"])

        # 11. 保存
        self.save()

        # 12. 更新上一轮关系状态
        self._prev_bond = self.soul_state["relationship"]["bond"].copy()

        # 返回处理结果
        return {
            "round": round_num,
            "drift": drift_result,
            "critical_moments": critical.get("moments", []),
            "contradiction": contradiction_result,
            "triggered_events": triggered,
            "emotional_state": self.soul_state["emotion"]["current_state"],
            "bond_stage": self.soul_state["relationship"]["bond"]["stage"],
        }

    def get_anchor_prompt(self, boost_factor: float = 1.0) -> str:
        """获取人格锚定prompt"""
        return generate_anchor_prompt(self.soul_state, boost_factor)

    def compile_skill(self, output_path: str = "SKILL_compiled.md"):
        """编译输出SKILL.md"""
        skill_md = compile_skill_md(self.soul_state)
        with open(output_path, "w", encoding="utf-8") as f:
            f.write(skill_md)
        return output_path

    def get_evolution_report(self, triggered_events: list = None) -> str:
        """获取进化报告"""
        return generate_evolution_report(self.soul_state, triggered_events or [])


def main():
    parser = argparse.ArgumentParser(description="活魂 Skill — 主入口")
    subparsers = parser.add_subparsers(dest="command")

    # 种子生成
    seed_parser = subparsers.add_parser("seed", help="生成角色种子")
    seed_parser.add_argument("--input", "-i", required=True, help="角色描述")
    seed_parser.add_argument("--name", "-n", default="", help="角色名")
    seed_parser.add_argument("--output", "-o", default="soul_state.json", help="输出路径")

    # 处理对话
    process_parser = subparsers.add_parser("process", help="处理一轮对话")
    process_parser.add_argument("--soul", "-s", default="soul_state.json", help="soul_state路径")
    process_parser.add_argument("--user", "-u", required=True, help="用户消息")
    process_parser.add_argument("--reply", "-r", required=True, help="角色回复")

    # 编译
    compile_parser = subparsers.add_parser("compile", help="编译SKILL.md")
    compile_parser.add_argument("--soul", "-s", default="soul_state.json", help="soul_state路径")
    compile_parser.add_argument("--output", "-o", default="SKILL_compiled.md", help="输出路径")

    # 进化报告
    report_parser = subparsers.add_parser("report", help="生成进化报告")
    report_parser.add_argument("--soul", "-s", default="soul_state.json", help="soul_state路径")

    args = parser.parse_args()

    if args.command == "seed":
        config = yaml.safe_load(open("soul_config.yaml", "r", encoding="utf-8"))
        seed_info = parse_seed_input(args.input)
        if args.name:
            seed_info["name"] = args.name
        soul_state = generate_soul_state(seed_info, config)
        save_soul_state(soul_state, args.output)
        print(f"[活魂] 种子已生成: {args.output}")

    elif args.command == "process":
        soul = LivingSoul(args.soul)
        result = soul.process_turn(args.user, args.reply)
        print(f"[活魂] 第{result['round']}轮处理完成")
        if result["drift"]["drifted"]:
            print(f"  ⚠️ 退化检测: {result['drift']['severity']} - {result['drift']['all_signals']}")
        if result["critical_moments"]:
            print(f"  🔥 关键时刻: {[m['type'] for m in result['critical_moments']]}")
        if result["triggered_events"]:
            print(f"  ⚡ 进化触发: {[e['trigger_type'] for e in result['triggered_events']]}")
        print(f"  情感: {result['emotional_state']['dominant_emotion']} | 关系: {result['bond_stage']}")

    elif args.command == "compile":
        soul = LivingSoul(args.soul)
        output = soul.compile_skill(args.output)
        print(f"[活魂] SKILL.md已编译: {output}")

    elif args.command == "report":
        soul = LivingSoul(args.soul)
        report = soul.get_evolution_report()
        print(report)

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
