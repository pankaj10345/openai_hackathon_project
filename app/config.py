import os


def _env(key: str, default: str) -> str:
    value = os.getenv(key)
    return value if value else default


MODELS = {
    "reasoning_primary": _env("MODEL_REASONING_PRIMARY", "gpt-4.1"),
    "reasoning_fast": _env("MODEL_REASONING_FAST", "gpt-4.1-mini"),
    "intent": _env("MODEL_INTENT", "gpt-4.1-mini"),
    "manage": _env("MODEL_MANAGE", "gpt-4.1"),
    "realtime_primary": _env("MODEL_REALTIME_PRIMARY", "gpt-4o-realtime-preview"),
    "realtime_fast": _env("MODEL_REALTIME_FAST", "gpt-4o-mini-realtime-preview"),
    "tts": _env("MODEL_TTS", "gpt-4o-mini-tts"),
    "moderation": _env("MODEL_MODERATION", "omni-moderation-latest"),
    "embeddings": _env("MODEL_EMBEDDINGS", "text-embedding-3-large"),
}

POLICY = {
    "frustration_high": float(os.getenv("POLICY_FRUSTRATION_HIGH", "0.7")),
    "frustration_window_seconds": int(os.getenv("POLICY_FRUSTRATION_WINDOW", "180")),
    "break_cooldown_seconds": int(os.getenv("POLICY_BREAK_COOLDOWN", "120")),
    "challenge_confidence": float(os.getenv("POLICY_CHALLENGE_CONFIDENCE", "0.7")),
    "challenge_engagement": float(os.getenv("POLICY_CHALLENGE_ENGAGEMENT", "0.7")),
}

PORT = int(os.getenv("PORT", "8080"))
