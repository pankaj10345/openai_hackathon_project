import time
from typing import Any, Dict, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .config import PORT, POLICY
from .session_store import SessionStore
from .policy import determine_tutor_action
from .metrics import reasoning_to_answer_ratio, gap_clarification_rate, socratic_purity
from .logic_trace import normalize_logic_trace
from .agents.tutor import generate_tutor_response
from .agents.peer import generate_peer_mistake
from .agents.intent import classify_intent
from .moderation import moderate_text
from .memory import (
    encode_skill_nodes,
    merge_skill_nodes,
    retrieve_memory,
    record_success,
    manage_gene_reflect
)


load_dotenv()

app = FastAPI(title="EduPulse MVP", version="1.0.0")
store = SessionStore()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


class EmotionVector(BaseModel):
    valence: float = 0.0
    arousal: float = 0.0
    confusion: float = 0.0
    frustration: float = 0.0
    engagement: float = 0.0
    confidence: float = 0.0


class SessionStartRequest(BaseModel):
    student_id: Optional[str] = None


class SessionStartResponse(BaseModel):
    session_id: str
    created_at: int


class SessionEventRequest(BaseModel):
    session_id: str
    transcript: Optional[str] = ""
    emotion: EmotionVector = Field(default_factory=EmotionVector)
    problem: Optional[str] = None
    context: Optional[str] = None
    include_peer: bool = False
    student_level: Optional[str] = None


class SessionEventResponse(BaseModel):
    session_id: str
    action: str
    tutor_response: Dict[str, Any]
    peer_message: Optional[str] = None
    intent_label: Optional[str] = None
    intent_confidence: Optional[float] = None
    soft_pivot: Optional[str] = None
    memory_context: Optional[str] = None
    metrics: Dict[str, Any]


class SessionEndRequest(BaseModel):
    session_id: str


class SessionEndResponse(BaseModel):
    session_id: str
    ended_at: int
    manage_update: Optional[Dict[str, Any]] = None


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/session/start", response_model=SessionStartResponse)
def start_session(payload: SessionStartRequest) -> SessionStartResponse:
    session = store.create_session({"student_id": payload.student_id})
    return SessionStartResponse(session_id=session["id"], created_at=session["created_at"])


@app.post("/session/event", response_model=SessionEventResponse)
def session_event(payload: SessionEventRequest) -> SessionEventResponse:
    session = store.get_session(payload.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    transcript = payload.transcript or ""
    emotion = payload.emotion.model_dump()

    moderation = moderate_text(transcript)
    if moderation["flagged"]:
        intent_result = {"label": "HARMFUL", "confidence": 0.9, "pivot_text": ""}
    else:
        intent_result = classify_intent(transcript)

    timestamp = int(time.time() * 1000)
    event = {"timestamp": timestamp, "transcript": transcript, "emotion": emotion}
    store.add_event(payload.session_id, event)

    memory_context = retrieve_memory(emotion, session["memory"])

    last_logic_trace = session["state"].get("last_logic_trace")
    policy_result = determine_tutor_action(
        session["events"],
        normalize_logic_trace(last_logic_trace) if last_logic_trace else None,
        session["state"].get("last_break_at", 0)
    )
    action = policy_result["action"]

    if intent_result.get("label") == "OFF_TOPIC":
        action = "pivot"
    if intent_result.get("label") == "HARMFUL":
        action = "refuse"

    combined_context = payload.context or ""
    if memory_context:
        combined_context = f"{combined_context}\nMemory: {memory_context}".strip()
    if intent_result.get("pivot_text"):
        combined_context = f"{combined_context}\nPivot: {intent_result.get('pivot_text')}".strip()

    if action == "refuse":
        tutor_response = {
            "reasoning_steps": [],
            "tutor_action": "refuse",
            "response_text": "I can't help with that. Let's focus on safe learning topics.",
            "logic_trace": {"steps": [], "edges": [], "gaps": []}
        }
    else:
        tutor_response = generate_tutor_response(
            transcript=transcript,
            emotion=emotion,
            action=action,
            problem=payload.problem,
            context=combined_context
        )

    if isinstance(tutor_response, dict) and tutor_response.get("tutor_action") == "break":
        session["state"]["last_break_at"] = timestamp

    logic_trace = normalize_logic_trace(tutor_response.get("logic_trace", {}))
    session["state"]["last_logic_trace"] = logic_trace

    reasoning_text = " ".join(step.get("text", "") for step in tutor_response.get("reasoning_steps", []))
    ratio = reasoning_to_answer_ratio(reasoning_text, tutor_response.get("response_text", ""))
    gap_rate = gap_clarification_rate(logic_trace)
    purity = socratic_purity(tutor_response.get("response_text", ""))

    session["metrics"]["reasoning_to_answer_ratios"].append(ratio)
    session["metrics"]["gap_clarification_rate"].append(gap_rate)
    session["metrics"]["socratic_purity"].append(purity)

    frustration = float(emotion.get("frustration", 0.0))
    if frustration >= POLICY["frustration_high"]:
        session["metrics"]["total_high_frustration"] += 1
        session["state"]["last_high_frustration_at"] = timestamp
    else:
        last_high = session["state"].get("last_high_frustration_at", 0)
        if last_high and (timestamp - last_high) <= POLICY["frustration_window_seconds"] * 1000:
            session["metrics"]["frustration_resolved"] += 1
            session["state"]["last_high_frustration_at"] = 0

    peer_message = None
    if action not in ["break", "refuse"] and (payload.include_peer or action == "challenge"):
        peer_result = generate_peer_mistake(payload.problem, payload.student_level)
        peer_message = peer_result.get("peer_message") if isinstance(peer_result, dict) else None

    if action not in ["refuse"]:
        nodes = encode_skill_nodes(transcript, logic_trace, session["memory"]["skill_nodes"])
        session["memory"]["skill_nodes"] = merge_skill_nodes(session["memory"]["skill_nodes"], nodes)
        record_success(session["memory"], transcript, ratio, gap_rate)

    tutor_moderation = moderate_text(tutor_response.get("response_text", ""))
    if tutor_moderation["flagged"]:
        tutor_response["response_text"] = "Let's reset and try a simpler explanation."

    metrics_summary = {
        "reasoning_to_answer_ratio": ratio,
        "gap_clarification_rate": gap_rate,
        "socratic_purity": purity,
        "frustration_resolution_rate": session["metrics"]["frustration_resolved"],
        "total_high_frustration": session["metrics"]["total_high_frustration"]
    }

    return SessionEventResponse(
        session_id=payload.session_id,
        action=action,
        tutor_response=tutor_response,
        peer_message=peer_message,
        intent_label=intent_result.get("label"),
        intent_confidence=float(intent_result.get("confidence", 0)) if intent_result else None,
        soft_pivot=intent_result.get("pivot_text"),
        memory_context=memory_context,
        metrics=metrics_summary
    )


@app.post("/session/end", response_model=SessionEndResponse)
def end_session(payload: SessionEndRequest) -> SessionEndResponse:
    session = store.end_session(payload.session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    summary = (
        f"Events: {len(session['events'])}\n"
        f"Skill nodes: {len(session['memory']['skill_nodes'])}\n"
        f"Reasoning ratio avg: {sum(session['metrics']['reasoning_to_answer_ratios']) / len(session['metrics']['reasoning_to_answer_ratios']) if session['metrics']['reasoning_to_answer_ratios'] else 0}\n"
        f"Socratic purity avg: {sum(session['metrics']['socratic_purity']) / len(session['metrics']['socratic_purity']) if session['metrics']['socratic_purity'] else 0}\n"
        f"Recent transcript: {(session['events'][-1]['transcript'] if session['events'] else '')}"
    )
    manage_update = manage_gene_reflect(summary)
    if manage_update:
        session["memory"]["manage_updates"].append(manage_update)
    return SessionEndResponse(
        session_id=payload.session_id,
        ended_at=session["ended_at"],
        manage_update=manage_update
    )


@app.get("/metrics/flush")
def flush_metrics(session_id: str) -> Dict[str, Any]:
    session = store.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    ratios = session["metrics"]["reasoning_to_answer_ratios"]
    gaps = session["metrics"]["gap_clarification_rate"]
    purity = session["metrics"]["socratic_purity"]

    metrics = {
        "reasoning_to_answer_ratio_avg": sum(ratios) / len(ratios) if ratios else 0,
        "gap_clarification_rate_avg": sum(gaps) / len(gaps) if gaps else 0,
        "socratic_purity_avg": sum(purity) / len(purity) if purity else 0,
        "frustration_resolution_rate": session["metrics"]["frustration_resolved"],
        "total_high_frustration": session["metrics"]["total_high_frustration"]
    }
    return metrics


@app.get("/memory/preview")
def memory_preview(session_id: str) -> Dict[str, Any]:
    session = store.get_session(session_id)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    return {
        "skill_nodes": session["memory"]["skill_nodes"],
        "past_successes": session["memory"]["past_successes"],
        "manage_updates": session["memory"]["manage_updates"]
    }


app.mount("/", StaticFiles(directory="web", html=True), name="web")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=PORT)
