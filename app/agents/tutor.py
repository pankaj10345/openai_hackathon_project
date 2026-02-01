import json
from typing import Any, Dict, Optional

from ..config import MODELS
from ..openai_client import get_openai_client, create_text_response
from ..logic_trace import derive_logic_trace_from_reasoning, normalize_logic_trace


SYSTEM_PROMPT = (
    "You are EduPulse, an autonomous tutor. "
    "Follow a reasoning-first pedagogy. "
    "Return strictly valid JSON that matches the schema. "
    "Do not include any extra keys."
)

RESPONSE_SCHEMA = {
    "name": "TutorResponse",
    "schema": {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "reasoning_steps": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "id": {"type": "string"},
                        "text": {"type": "string"},
                        "type": {"type": "string"}
                    },
                    "required": ["id", "text", "type"]
                }
            },
            "tutor_action": {
                "type": "string",
                "enum": ["hint", "probe", "challenge", "break", "explain", "pivot", "refuse"]
            },
            "response_text": {"type": "string"},
            "logic_trace": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "steps": {"type": "array", "items": {"type": "object"}},
                    "edges": {"type": "array", "items": {"type": "object"}},
                    "gaps": {"type": "array", "items": {"type": "object"}}
                },
                "required": ["steps", "edges", "gaps"]
            }
        },
        "required": ["reasoning_steps", "tutor_action", "response_text", "logic_trace"]
    },
    "strict": True
}


def _safe_json_parse(text: str) -> Optional[Dict[str, Any]]:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return None


def generate_tutor_response(
    transcript: str,
    emotion: Dict[str, Any],
    action: str,
    problem: Optional[str],
    context: Optional[str]
) -> Dict[str, Any]:
    client = get_openai_client()
    if not client:
        reasoning_steps = [
            {"id": "s1", "text": "Identify what is being asked.", "type": "assumption"},
            {"id": "s2", "text": "Outline the main steps to solve it.", "type": "inference"}
        ]
        if action == "pivot":
            response_text = "That's interesting. Let's connect it back to the problem we're solving."
        elif action == "challenge":
            response_text = "Great progress. Can you apply that step to a slightly harder case?"
        elif action == "break":
            response_text = "Let's take a quick 2-minute brain break. Want a fun riddle?"
        else:
            response_text = "Tell me your first step, and I'll guide you from there."
        return {
            "reasoning_steps": reasoning_steps,
            "tutor_action": action,
            "response_text": response_text,
            "logic_trace": derive_logic_trace_from_reasoning(reasoning_steps)
        }

    user_prompt = "\n".join(
        [
            f"Student transcript: {transcript or ''}",
            f"Emotion vector: {json.dumps(emotion or {})}",
            f"Required action: {action}",
            f"Problem/context: {problem or 'unspecified'}",
            f"Curriculum context: {context}" if context else "",
            "Return reasoning_steps (3-6).",
            "If there is a missing justification, create a gap in logic_trace.gaps.",
            "The response_text should be student-facing and supportive."
        ]
    ).strip()

    text = create_text_response(
        model=MODELS["reasoning_primary"],
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        response_format={"type": "json_schema", "json_schema": RESPONSE_SCHEMA}
    )
    parsed = _safe_json_parse(text)
    if not parsed:
        return {
            "reasoning_steps": [],
            "tutor_action": action,
            "response_text": "I ran into a formatting issue. Let's try again.",
            "logic_trace": {"steps": [], "edges": [], "gaps": []}
        }

    if "logic_trace" not in parsed or not parsed["logic_trace"]:
        parsed["logic_trace"] = derive_logic_trace_from_reasoning(parsed.get("reasoning_steps", []))
    else:
        parsed["logic_trace"] = normalize_logic_trace(parsed["logic_trace"])
    return parsed
