"""
活魂 Skill — 证据积累器
核心算法：不信任单次观察，用统计方法积累证据
evidence_score = frequency × consistency × context_diversity × recency
"""
import math
from datetime import datetime


def calculate_evidence_score(
    frequency: int,
    consistency: float,
    context_diversity: float,
    recency: float,
) -> float:
    """
    计算证据分数。

    Args:
        frequency: 该特征被观察到的次数
        consistency: 该特征在不同轮次中的一致性 (0-1)
        context_diversity: 该特征在不同话题/情境中出现的多样性 (0-1)
        recency: 该特征在近期对话中是否仍然出现 (0-1)

    Returns:
        evidence_score: 证据分数 (0-1)
    """
    # 使用对数缩放frequency，避免次数过多时分数爆炸
    freq_scaled = math.log(1 + frequency) / math.log(1 + 20)  # 20次观察时接近1.0

    score = freq_scaled * consistency * context_diversity * recency
    return round(score, 4)


def calculate_consistency(observations: list) -> float:
    """
    计算一致性。
    observations 是该特征在各轮对话中的出现情况列表。
    每个元素是 {"round": int, "present": bool, "context": str}
    """
    if not observations:
        return 0.0

    present_count = sum(1 for o in observations if o.get("present", False))
    total = len(observations)

    # 基础一致性：出现比例
    base_consistency = present_count / total

    # 连续性加成：连续出现的轮次越多，一致性越高
    max_streak = 0
    current_streak = 0
    for o in observations:
        if o.get("present", False):
            current_streak += 1
            max_streak = max(max_streak, current_streak)
        else:
            current_streak = 0

    streak_bonus = min(0.2, max_streak * 0.02)

    return min(1.0, base_consistency + streak_bonus)


def calculate_context_diversity(observations: list) -> float:
    """
    计算情境多样性。
    该特征在不同话题/情境中出现的比例。
    """
    if not observations:
        return 0.0

    contexts = set()
    for o in observations:
        ctx = o.get("context", "unknown")
        if ctx:
            contexts.add(ctx)

    # 3种以上情境时多样性接近满分
    diversity = min(1.0, len(contexts) / 3)
    return diversity


def calculate_recency(observations: list, current_round: int, half_life: int = 200) -> float:
    """
    计算时效性。
    使用指数衰减：越近期的观察权重越高。
    """
    if not observations:
        return 0.0

    # 取最近一次出现的轮次
    last_present_round = 0
    for o in reversed(observations):
        if o.get("present", False):
            last_present_round = o.get("round", 0)
            break

    if last_present_round == 0:
        return 0.0

    rounds_ago = current_round - last_present_round
    recency = math.exp(-rounds_ago * math.log(2) / half_life)
    return round(recency, 4)


class EvidenceBuffer:
    """
    证据缓冲区。
    存储待验证的观察，积累到阈值后写入 soul_state。
    """

    def __init__(self, config: dict = None):
        self.config = config or {}
        evidence_config = self.config.get("evidence", {})

        # 形层阈值
        self.form_threshold_noise = evidence_config.get("form_threshold_noise", 2)
        self.form_threshold_pending = evidence_config.get("form_threshold_pending", 4)
        self.form_threshold_verified = evidence_config.get("form_threshold_verified", 6)

        # 神层阈值
        self.spirit_threshold_noise = evidence_config.get("spirit_threshold_noise", 3)
        self.spirit_threshold_pending = evidence_config.get("spirit_threshold_pending", 6)
        self.spirit_threshold_verified = evidence_config.get("spirit_threshold_verified", 10)

        # 冷启动
        self.cold_start_rounds = evidence_config.get("cold_start_rounds", 10)
        self.cold_start_form_discount = evidence_config.get("cold_start_form_discount", 0.5)

        # 衰减
        self.recency_half_life = evidence_config.get("recency_half_life", 200)

        # 缓冲区：{feature_key: {"observations": [], "layer": "form"/"spirit", ...}}
        self.buffer = {}

    def add_observation(self, feature_key: str, layer: str, observation: dict):
        """
        添加一个观察到缓冲区。
        """
        if feature_key not in self.buffer:
            self.buffer[feature_key] = {
                "observations": [],
                "layer": layer,
                "status": "noise",
                "evidence_score": 0.0,
            }

        self.buffer[feature_key]["observations"].append(observation)

    def evaluate(self, current_round: int) -> dict:
        """
        评估缓冲区中所有特征的证据状态。
        返回 {"verified": [...], "pending": [...], "noise": [...]}
        """
        results = {"verified": [], "pending": [], "noise": []}

        # 冷启动折扣
        is_cold_start = current_round <= self.cold_start_rounds
        form_discount = self.cold_start_form_discount if is_cold_start else 1.0

        for key, data in self.buffer.items():
            layer = data["layer"]
            observations = data["observations"]

            # 计算证据组件
            frequency = sum(1 for o in observations if o.get("present", False))
            consistency = calculate_consistency(observations)
            context_diversity = calculate_context_diversity(observations)
            recency = calculate_recency(observations, current_round, self.recency_half_life)

            # 计算证据分数
            score = calculate_evidence_score(frequency, consistency, context_diversity, recency)
            data["evidence_score"] = score
            data["frequency"] = frequency
            data["consistency"] = consistency
            data["context_diversity"] = context_diversity
            data["recency"] = recency

            # 判断状态
            if layer == "form":
                threshold_verified = self.form_threshold_verified * form_discount
                threshold_pending = self.form_threshold_pending * form_discount
                threshold_noise = self.form_threshold_noise * form_discount
            else:  # spirit
                threshold_verified = self.spirit_threshold_verified
                threshold_pending = self.spirit_threshold_pending
                threshold_noise = self.spirit_threshold_noise

            if frequency >= threshold_verified and consistency >= 0.5:
                data["status"] = "verified"
                results["verified"].append({key: data})
            elif frequency >= threshold_pending:
                data["status"] = "pending"
                results["pending"].append({key: data})
            else:
                data["status"] = "noise"
                results["noise"].append({key: data})

        return results

    def get_verified_features(self, current_round: int) -> list:
        """获取已验证的特征列表，准备写入 soul_state"""
        results = self.evaluate(current_round)
        return results["verified"]

    def clear_verified(self):
        """清除已验证的特征（已写入soul_state后调用）"""
        to_remove = [k for k, v in self.buffer.items() if v.get("status") == "verified"]
        for k in to_remove:
            del self.buffer[k]

    def to_dict(self) -> dict:
        """序列化为字典"""
        return self.buffer

    @classmethod
    def from_dict(cls, data: dict, config: dict = None) -> "EvidenceBuffer":
        """从字典反序列化"""
        buf = cls(config)
        buf.buffer = data
        return buf
