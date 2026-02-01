from typing import Any, Dict, Optional


def _count_words(text: Optional[str]) -> int:
    if not text:
        return 0
    return len([token for token in str(text).strip().split() if token])


def reasoning_to_answer_ratio(reasoning_text: str, answer_text: str) -> float:
    reasoning_count = _count_words(reasoning_text)
    answer_count = _count_words(answer_text)
    total = reasoning_count + answer_count
    return 0.0 if total == 0 else reasoning_count / total


def gap_clarification_rate(logic_trace: Optional[Dict[str, Any]]) -> float:
    if not logic_trace:
        return 0.0
    gaps = len(logic_trace.get("gaps", []) or [])
    steps = len(logic_trace.get("steps", []) or [])
    if steps == 0:
        return 0.0
    return max(0.0, 1 - gaps / max(1, steps))


def socratic_purity(text: Optional[str]) -> float:
    if not text:
        return 0.0
    questions = text.count("?")
    sentences = [s for s in text.split(".") if s.strip()]
    total = questions + len(sentences)
    if total == 0:
        return 0.0
    return questions / total
