from typing import Any, Dict, Optional

from ..config import MODELS
from ..openai_client import get_openai_client, create_text_response


SYSTEM_PROMPT = (
    "You are the Adversarial Peer Agent. "
    "Make a plausible but incorrect attempt. "
    "Keep it short and friendly. "
    "Do not include disclaimers."
)


def generate_peer_mistake(problem: Optional[str], student_level: Optional[str]) -> Dict[str, Any]:
    client = get_openai_client()
    if not client:
        return {"peer_message": "I think we just plug the numbers in and skip the units?"}

    user_prompt = "\n".join(
        [
            f"Problem: {problem or 'unspecified'}",
            f"Student level: {student_level or 'unknown'}",
            "Make a common mistake and show the wrong reasoning in 2-3 sentences."
        ]
    )

    text = create_text_response(
        model=MODELS["reasoning_fast"],
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt
    )
    return {"peer_message": text}
