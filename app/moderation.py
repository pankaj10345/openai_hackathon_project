from typing import Any, Dict

from .config import MODELS
from .openai_client import get_openai_client


def moderate_text(text: str) -> Dict[str, Any]:
    client = get_openai_client()
    if not client or not text:
        return {"flagged": False, "categories": {}, "scores": {}}

    if not hasattr(client, "moderations"):
        return {"flagged": False, "categories": {}, "scores": {}}

    response = client.moderations.create(model=MODELS["moderation"], input=text)
    result = response.results[0]
    if hasattr(result, "categories") and hasattr(result.categories, "model_dump"):
        categories = result.categories.model_dump()
    else:
        categories = dict(result.categories) if hasattr(result, "categories") else {}

    if hasattr(result, "category_scores") and hasattr(result.category_scores, "model_dump"):
        scores = result.category_scores.model_dump()
    else:
        scores = dict(result.category_scores) if hasattr(result, "category_scores") else {}
    return {
        "flagged": bool(result.flagged),
        "categories": categories,
        "scores": scores
    }
