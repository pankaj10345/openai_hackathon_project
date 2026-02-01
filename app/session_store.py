import time
import uuid
from typing import Any, Dict, Optional


class SessionStore:
    def __init__(self) -> None:
        self._sessions: Dict[str, Dict[str, Any]] = {}

    def create_session(self, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        payload = payload or {}
        session_id = str(uuid.uuid4())
        now = int(time.time() * 1000)
        session = {
            "id": session_id,
            "created_at": now,
            "updated_at": now,
            "student_id": payload.get("student_id"),
            "events": [],
            "memory": {
                "skill_nodes": [],
                "past_successes": [],
                "manage_updates": []
            },
            "metrics": {
                "frustration_resolved": 0,
                "total_high_frustration": 0,
                "reasoning_to_answer_ratios": [],
                "gap_clarification_rate": [],
                "socratic_purity": []
            },
            "state": {
                "last_break_at": 0,
                "last_high_frustration_at": 0,
                "last_logic_trace": None,
                "last_intent": None
            }
        }
        self._sessions[session_id] = session
        return session

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        return self._sessions.get(session_id)

    def update_session(self, session_id: str, updates: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        session = self._sessions.get(session_id)
        if not session:
            return None
        session.update(updates)
        session["updated_at"] = int(time.time() * 1000)
        return session

    def add_event(self, session_id: str, event: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        session = self._sessions.get(session_id)
        if not session:
            return None
        session["events"].append(event)
        session["updated_at"] = int(time.time() * 1000)
        return session

    def end_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        session = self._sessions.get(session_id)
        if not session:
            return None
        session["ended_at"] = int(time.time() * 1000)
        return session
