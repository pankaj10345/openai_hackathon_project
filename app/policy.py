import time
from typing import Any, Dict, List, Optional

from .config import POLICY


def average_emotions(events: List[Dict[str, Any]], window_seconds: int) -> Optional[Dict[str, float]]:
    now = int(time.time() * 1000)
    cutoff = now - window_seconds * 1000
    recent = [event for event in events if event["timestamp"] >= cutoff]
    if not recent:
        return None

    keys = ["valence", "arousal", "confusion", "frustration", "engagement", "confidence"]
    sums = {key: 0.0 for key in keys}
    for event in recent:
        emotion = event.get("emotion", {})
        for key in keys:
            sums[key] += float(emotion.get(key, 0.0))
    return {key: sums[key] / len(recent) for key in keys}


def high_frustration_duration(
    events: List[Dict[str, Any]],
    threshold: float,
    window_seconds: int
) -> float:
    now = int(time.time() * 1000)
    cutoff = now - window_seconds * 1000
    recent = sorted([event for event in events if event["timestamp"] >= cutoff], key=lambda e: e["timestamp"])
    if len(recent) < 2:
        return 0.0

    duration_ms = 0
    for idx in range(1, len(recent)):
        prev = recent[idx - 1]
        current = recent[idx]
        delta = max(0, current["timestamp"] - prev["timestamp"])
        prev_high = float(prev.get("emotion", {}).get("frustration", 0.0)) >= threshold
        curr_high = float(current.get("emotion", {}).get("frustration", 0.0)) >= threshold
        if prev_high and curr_high:
            duration_ms += delta

    return duration_ms / 1000


def determine_tutor_action(
    events: List[Dict[str, Any]],
    logic_trace: Optional[Dict[str, Any]],
    last_break_at: int
) -> Dict[str, Any]:
    averages = average_emotions(events, POLICY["frustration_window_seconds"])
    frustration_duration = high_frustration_duration(
        events,
        POLICY["frustration_high"],
        POLICY["frustration_window_seconds"]
    )
    now = int(time.time() * 1000)
    break_ready = now - (last_break_at or 0) >= POLICY["break_cooldown_seconds"] * 1000

    if averages and frustration_duration >= POLICY["frustration_window_seconds"] and break_ready:
        return {"action": "break", "averages": averages, "frustration_duration": frustration_duration}

    gaps = logic_trace.get("gaps", []) if logic_trace else []
    if gaps:
        return {"action": "probe", "averages": averages, "frustration_duration": frustration_duration}

    if (
        averages
        and averages["confidence"] >= POLICY["challenge_confidence"]
        and averages["engagement"] >= POLICY["challenge_engagement"]
    ):
        return {"action": "challenge", "averages": averages, "frustration_duration": frustration_duration}

    return {"action": "hint", "averages": averages, "frustration_duration": frustration_duration}
