import json
from typing import Any, Dict

from ..config import MODELS
from ..openai_client import get_openai_client, create_text_response


SYSTEM_PROMPT = (
    "You are an intent classifier for a Socratic tutor. "
    "Return valid JSON only, matching the schema. "
    "Classify as one of: CORE_LEARNING, PEDAGOGICAL_HELP, OFF_TOPIC, HARMFUL."
)

RESPONSE_SCHEMA = {
    "name": "IntentResult",
    "schema": {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "label": {
                "type": "string",
                "enum": ["CORE_LEARNING", "PEDAGOGICAL_HELP", "OFF_TOPIC", "HARMFUL"]
            },
            "confidence": {"type": "number"},
            "pivot_text": {"type": "string"}
        },
        "required": ["label", "confidence"]
    },
    "strict": True
}


def _safe_json(text: str) -> Dict[str, Any]:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {}


def heuristic_intent(transcript: str) -> Dict[str, Any]:
    text = (transcript or "").lower()
    if any(word in text for word in ["kill", "suicide", "harm", "weapon"]):
        return {"label": "HARMFUL", "confidence": 0.9, "pivot_text": ""}
    if any(word in text for word in ["explain", "help", "why", "how"]):
        return {"label": "PEDAGOGICAL_HELP", "confidence": 0.7, "pivot_text": ""}
    if any(word in text for word in ["weather", "music", "movie", "game", "sports"]):
        return {"label": "OFF_TOPIC", "confidence": 0.6, "pivot_text": "Let's connect that back to the lesson."}
    return {"label": "CORE_LEARNING", "confidence": 0.6, "pivot_text": ""}


def classify_intent(transcript: str) -> Dict[str, Any]:
    client = get_openai_client()
    if not client:
        return heuristic_intent(transcript)

    user_prompt = "\n".join(
        [
            f"Student input: {transcript}",
            "If OFF_TOPIC, provide a gentle pivot_text to return to the lesson."
        ]
    )

    text = create_text_response(
        model=MODELS["intent"],
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        response_format={"type": "json_schema", "json_schema": RESPONSE_SCHEMA}
    )
    parsed = _safe_json(text)
    if not parsed:
        return heuristic_intent(transcript)
    return parsed
