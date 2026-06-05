"""
活魂 Skill — 蒸馏验证器
对蒸馏结果进行三重验证，确保写入 soul_state 的特征是可靠的
"""


def validate_form_feature(feature: dict) -> dict:
    """
    验证形层特征。
    形层验证较宽松：主要检查一致性和频率。
    """
    evidence_score = feature.get("evidence_score", 0)
    frequency = feature.get("frequency", 0)
    consistency = feature.get("consistency", 0)

    checks = {
        "frequency_ok": frequency >= 3,
        "consistency_ok": consistency >= 0.4,
        "evidence_ok": evidence_score >= 0.1,
    }

    passed = all(checks.values())

    return {
        "passed": passed,
        "checks": checks,
        "reason": "" if passed else f"未通过: {', '.join(k for k, v in checks.items() if not v)}",
    }


def validate_spirit_feature(feature: dict) -> dict:
    """
    验证神层特征（赌注/矛盾）。
    神层验证较严格：需要三重验证。
    """
    evidence_score = feature.get("evidence_score", 0)
    frequency = feature.get("frequency", 0)
    consistency = feature.get("consistency", 0)
    context_diversity = feature.get("context_diversity", 0)

    # 三重验证（借鉴女娲）
    checks = {
        # 一致性：该特征是否在2+次不同话题中出现
        "consistency": consistency >= 0.5 and frequency >= 2,
        # 生成力：证据分数是否足够高（能预测新行为）
        "generativity": evidence_score >= 0.15,
        # 排他性：情境多样性是否足够（不是所有角色都有的通用特征）
        "exclusivity": context_diversity >= 0.3,
    }

    # 三重验证需要全部通过
    passed = all(checks.values())

    return {
        "passed": passed,
        "checks": checks,
        "reason": "" if passed else f"未通过三重验证: {', '.join(k for k, v in checks.items() if not v)}",
    }


def validate_contradiction(contradiction: dict) -> dict:
    """
    验证建设性矛盾。
    矛盾验证需要确认：不是LLM的随机不一致，而是有结构的矛盾。
    """
    # 矛盾必须有可描述的边界条件
    has_condition_a = bool(contradiction.get("condition_a"))
    has_condition_b = bool(contradiction.get("condition_b"))
    has_tendency_a = bool(contradiction.get("tendency_a"))
    has_tendency_b = bool(contradiction.get("tendency_b"))

    checks = {
        "has_boundary_conditions": has_condition_a and has_condition_b,
        "has_opposing_tendencies": has_tendency_a and has_tendency_b,
        "is_structured": contradiction.get("status") in ("pending", "verified"),
        "sufficient_evidence": contradiction.get("evidence_score", 0) >= 0.1,
    }

    passed = all(checks.values())

    return {
        "passed": passed,
        "checks": checks,
        "reason": "" if passed else f"矛盾验证未通过: {', '.join(k for k, v in checks.items() if not v)}",
    }


def run_validation(features: list, layer: str) -> list:
    """
    批量验证特征列表。
    返回通过验证的特征列表。
    """
    validated = []

    for feature_data in features:
        feature_key = list(feature_data.keys())[0]
        feature = feature_data[feature_key]

        if layer == "form":
            result = validate_form_feature(feature)
        elif layer == "spirit":
            result = validate_spirit_feature(feature)
        else:
            result = {"passed": False, "reason": f"未知层: {layer}"}

        if result["passed"]:
            validated.append({feature_key: feature})

    return validated
