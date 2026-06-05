"""
活魂 Skill — 表达DNA蒸馏器（轻量统计方法）
不依赖LLM，用统计方法从对话中提取表达特征
"""
import re
import math
from collections import Counter


def analyze_expression(reply: str, history_replies: list = None) -> dict:
    """
    分析一条回复的表达特征。
    返回可量化的表达指标，作为证据积累的输入。
    """
    if not reply or not reply.strip():
        return {}

    features = {}

    # 1. 长度特征
    features["char_count"] = len(reply)
    features["sentence_count"] = max(1, len(re.split(r'[。！？\n]', reply)))
    features["avg_sentence_length"] = features["char_count"] / features["sentence_count"]

    # 2. 情绪词比例
    positive_words = ["好", "棒", "赞", "喜欢", "开心", "高兴", "感谢", "谢谢",
                      "不错", "厉害", "优秀", "温暖", "幸福", "美", "爱"]
    negative_words = ["差", "糟", "烂", "讨厌", "烦", "难过", "伤心", "愤怒",
                      "失望", "无聊", "可怕", "痛", "恨", "气"]
    pos_count = sum(1 for w in positive_words if w in reply)
    neg_count = sum(1 for w in negative_words if w in reply)
    total_emotion = pos_count + neg_count
    features["emotion_word_ratio"] = total_emotion / max(1, features["char_count"] / 10)
    features["positive_ratio"] = pos_count / max(1, total_emotion)
    features["sentiment"] = "positive" if pos_count > neg_count else ("negative" if neg_count > pos_count else "neutral")

    # 3. 句式模式
    patterns = {}
    patterns["question"] = len(re.findall(r'[？?]', reply))  # 问句
    patterns["exclamation"] = len(re.findall(r'[！!]', reply))  # 感叹句
    patterns["ellipsis"] = len(re.findall(r'[…]{2,}|[。]{2,}', reply))  # 省略/无语
    patterns["short_burst"] = len(re.findall(r'[,，、；;]\s*[,，、；;]', reply))  # 短促
    features["sentence_patterns"] = patterns

    # 4. 高频词提取（简单TF）
    # 去除标点和常见停用词
    stop_words = {"的", "了", "是", "在", "我", "你", "他", "她", "它", "们",
                  "这", "那", "有", "和", "与", "也", "都", "就", "要", "会",
                  "能", "可以", "但", "而", "或", "不", "没", "到", "说", "让",
                  "把", "被", "从", "对", "为", "以", "及", "等", "吗", "吧",
                  "呢", "啊", "哦", "嗯", "哈", "呀", "嘛"}
    words = re.findall(r'[\u4e00-\u9fff]{2,4}', reply)
    meaningful_words = [w for w in words if w not in stop_words]
    word_freq = Counter(meaningful_words).most_common(10)
    features["top_words"] = [w for w, _ in word_freq]

    # 5. 语气推断
    if patterns["exclamation"] >= 2:
        features["detected_tone"] = "激动"
    elif patterns["question"] >= 2:
        features["detected_tone"] = "探究"
    elif patterns["ellipsis"] >= 1:
        features["detected_tone"] = "含蓄"
    elif features["emotion_word_ratio"] > 0.3:
        features["detected_tone"] = "感性"
    else:
        features["detected_tone"] = "平静"

    # 6. 幽默检测（简化）
    humor_markers = ["哈哈", "笑死", "不是吧", "救命", "绝了", "离谱", "妙啊"]
    features["humor_detected"] = any(m in reply for m in humor_markers)

    return features


def accumulate_expression_evidence(current_dna: dict, new_features: dict, round_num: int) -> dict:
    """
    将新的表达特征累积到表达DNA中。
    使用滑动平均更新，而非直接替换。
    """
    updated_dna = current_dna.copy()

    # 更新语气（投票机制）
    detected_tone = new_features.get("detected_tone", "")
    if detected_tone:
        tone_history = updated_dna.get("_tone_votes", {})
        tone_history[detected_tone] = tone_history.get(detected_tone, 0) + 1
        updated_dna["_tone_votes"] = tone_history
        # 取最高票
        if tone_history:
            updated_dna["tone"] = max(tone_history, key=tone_history.get)

    # 更新长度倾向（滑动平均）
    char_count = new_features.get("char_count", 0)
    avg_len_history = updated_dna.get("_avg_len_history", [])
    avg_len_history.append(char_count)
    # 只保留最近20轮
    avg_len_history = avg_len_history[-20:]
    updated_dna["_avg_len_history"] = avg_len_history

    avg_len = sum(avg_len_history) / len(avg_len_history)
    if avg_len < 80:
        updated_dna["avg_length"] = "短"
    elif avg_len < 200:
        updated_dna["avg_length"] = "中"
    else:
        updated_dna["avg_length"] = "长"

    # 更新情绪词比例
    emotion_ratio = new_features.get("emotion_word_ratio", 0)
    old_ratio = updated_dna.get("emotion_word_ratio", 0)
    updated_dna["emotion_word_ratio"] = round(old_ratio * 0.8 + emotion_ratio * 0.2, 3)

    # 更新高频词（合并）
    top_words = new_features.get("top_words", [])
    vocab_history = updated_dna.get("_vocab_counter", {})
    for w in top_words:
        vocab_history[w] = vocab_history.get(w, 0) + 1
    updated_dna["_vocab_counter"] = vocab_history
    # 取top 20作为特征词
    sorted_vocab = sorted(vocab_history.items(), key=lambda x: -x[1])[:20]
    updated_dna["vocabulary_features"] = [w for w, _ in sorted_vocab]

    # 更新句式模式
    new_patterns = new_features.get("sentence_patterns", {})
    pattern_history = updated_dna.get("_pattern_history", {})
    for k, v in new_patterns.items():
        pattern_history[k] = pattern_history.get(k, 0) + v
    updated_dna["_pattern_history"] = pattern_history

    # 提取显著句式模式
    significant_patterns = []
    total = sum(pattern_history.values()) if pattern_history else 1
    for k, v in pattern_history.items():
        ratio = v / total
        if ratio > 0.3:
            pattern_names = {
                "question": "爱用问句",
                "exclamation": "爱用感叹句",
                "ellipsis": "爱用省略号",
                "short_burst": "短促表达",
            }
            if k in pattern_names:
                significant_patterns.append(pattern_names[k])
    updated_dna["sentence_patterns"] = significant_patterns

    # 更新口头禅（高频短词组）
    if vocab_history:
        catchphrase_candidates = [
            w for w, c in sorted_vocab
            if c >= 3 and len(w) <= 4  # 至少出现3次且不超过4字
        ][:5]
        updated_dna["catchphrase"] = catchphrase_candidates

    # 幽默风格推断
    humor_count = updated_dna.get("_humor_count", 0)
    if new_features.get("humor_detected"):
        humor_count += 1
    updated_dna["_humor_count"] = humor_count
    total_rounds = round_num or 1
    humor_ratio = humor_count / total_rounds
    if humor_ratio > 0.3:
        updated_dna["humor"] = "吐槽"
    elif humor_ratio > 0.1:
        updated_dna["humor"] = "偶尔幽默"
    elif updated_dna.get("humor") and updated_dna["humor"] not in ("吐槽", "偶尔幽默"):
        pass  # 保留种子中的初始值
    else:
        updated_dna["humor"] = ""

    return updated_dna
