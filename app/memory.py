import json
import time
from typing import Any, Dict, List, Optional

from .config import MODELS, POLICY
from .openai_client import get_openai_client, create_text_response
from .schemas import ManageGeneUpdate, SkillNode


ENCODE_SYSTEM_PROMPT = (
    "You are the MemEvolve Encode gene. "
    "Extract stable skill or misconception nodes from the transcript and logic trace. "
    "Return JSON only, matching the schema."
)

ENCODE_SCHEMA = {
    "name": "SkillNodeList",
    "schema": {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "nodes": {
                "type": "array",
                "items": {
                    "type": "object",
                    "additionalProperties": False,
                    "properties": {
                        "id": {"type": "string"},
                        "skill_type": {"type": "string"},
                        "description": {"type": "string"},
                        "evidence": {"type": "string"},
                        "mastery": {"type": "number"},
                        "last_seen_at": {"type": "number"},
                        "tags": {"type": "array", "items": {"type": "string"}},
                        "source": {"type": "string"}
                    },
                    "required": ["id", "skill_type", "description", "mastery", "last_seen_at", "source"]
                }
            }
        },
        "required": ["nodes"]
    },
    "strict": True
}

MANAGE_SYSTEM_PROMPT = (
    "You are the MemEvolve Manage gene. "
    "Analyze session summaries and propose prompt updates to improve the tutor. "
    "Return JSON only, matching the schema."
)

MANAGE_SCHEMA = {
    "name": "ManageGeneUpdate",
    "schema": {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            "prompt_delta": {"type": "string"},
            "rationale": {"type": "string"}
        },
        "required": ["prompt_delta", "rationale"]
    },
    "strict": True
}


def _safe_json(text: str) -> Dict[str, Any]:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return {}


def encode_skill_nodes(
    transcript: str,
    logic_trace: Dict[str, Any],
    existing_nodes: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    now = int(time.time() * 1000)
    client = get_openai_client()
    if not client:
        nodes = []
        for idx, gap in enumerate(logic_trace.get("gaps", []) or []):
            nodes.append(
                SkillNode(
                    id=f"gap-{idx + 1}",
                    skill_type="misconception",
                    description=gap.get("missing", "Missing justification"),
                    evidence=str(gap),
                    mastery=0.2,
                    last_seen_at=now,
                    tags=["logic_gap"],
                    source="logic_gap"
                ).model_dump()
            )
        return nodes

    user_prompt = "\n".join(
        [
            f"Transcript: {transcript}",
            f"Logic trace: {json.dumps(logic_trace)}",
            f"Existing nodes: {json.dumps(existing_nodes)}",
            "Return up to 3 nodes. If no new nodes, return an empty list."
        ]
    )

    text = create_text_response(
        model=MODELS["reasoning_fast"],
        system_prompt=ENCODE_SYSTEM_PROMPT,
        user_prompt=user_prompt,
        response_format={"type": "json_schema", "json_schema": ENCODE_SCHEMA}
    )
    parsed = _safe_json(text)
    nodes = parsed.get("nodes", []) if isinstance(parsed, dict) else []
    for node in nodes:
        if isinstance(node, dict):
            node.setdefault("last_seen_at", now)
            node.setdefault("mastery", 0.3)
            node.setdefault("source", "logic_gap")
    return nodes


def merge_skill_nodes(existing: List[Dict[str, Any]], incoming: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    if not incoming:
        return existing
    by_id = {node["id"]: node for node in existing if "id" in node}
    for node in incoming:
        node_id = node.get("id")
        if not node_id:
            continue
        if node_id in by_id:
            stored = by_id[node_id]
            stored["last_seen_at"] = node.get("last_seen_at", stored.get("last_seen_at"))
            stored["mastery"] = max(stored.get("mastery", 0), node.get("mastery", 0))
            if node.get("evidence"):
                stored["evidence"] = node["evidence"]
            if node.get("tags"):
                stored["tags"] = list(set(stored.get("tags", [])) | set(node.get("tags", [])))
        else:
            by_id[node_id] = node
    return list(by_id.values())


def retrieve_memory(emotion: Dict[str, Any], memory: Dict[str, Any]) -> Optional[str]:
    frustration = float(emotion.get("frustration", 0.0))
    if frustration < POLICY["frustration_high"]:
        return None
    past = memory.get("past_successes", [])
    return past[-1] if past else None


def record_success(
    memory: Dict[str, Any],
    transcript: str,
    reasoning_ratio: float,
    gap_rate: float
) -> None:
    if reasoning_ratio >= 0.7 and gap_rate >= 0.8:
        note = f"Student success: {transcript[:120]}"
        memory.setdefault("past_successes", []).append(note)


def manage_gene_reflect(session_summary: str) -> Optional[Dict[str, Any]]:
    client = get_openai_client()
    if not client:
        return {
            "prompt_delta": "Add more Socratic questions when confusion rises.",
            "rationale": "Light scaffolding increases engagement without giving away answers."
        }
    text = create_text_response(
        model=MODELS["manage"],
        system_prompt=MANAGE_SYSTEM_PROMPT,
        user_prompt=session_summary,
        response_format={"type": "json_schema", "json_schema": MANAGE_SCHEMA}
    )
    parsed = _safe_json(text)
    if not parsed:
        return None
    try:
        return ManageGeneUpdate(**parsed).model_dump()
    except Exception:
        return None
