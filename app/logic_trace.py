from typing import Any, Dict, List


def normalize_logic_trace(trace: Dict[str, Any]) -> Dict[str, List[Dict[str, Any]]]:
    if not isinstance(trace, dict):
        return {"steps": [], "edges": [], "gaps": []}
    steps = trace.get("steps") if isinstance(trace.get("steps"), list) else []
    edges = trace.get("edges") if isinstance(trace.get("edges"), list) else []
    gaps = trace.get("gaps") if isinstance(trace.get("gaps"), list) else []
    return {"steps": steps, "edges": edges, "gaps": gaps}


def derive_logic_trace_from_reasoning(reasoning_steps: List[Dict[str, Any]]) -> Dict[str, Any]:
    steps = []
    for idx, step in enumerate(reasoning_steps):
        steps.append({
            "id": step.get("id", f"s{idx + 1}"),
            "text": step.get("text", ""),
            "type": step.get("type", "inference")
        })
    edges = []
    for idx in range(1, len(steps)):
        edges.append({"from": steps[idx - 1]["id"], "to": steps[idx]["id"], "label": "next"})
    return {"steps": steps, "edges": edges, "gaps": []}
