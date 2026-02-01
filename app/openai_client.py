import os
from typing import Any, Dict, Optional

from openai import OpenAI


_client: Optional[OpenAI] = None


def get_openai_client() -> Optional[OpenAI]:
    global _client
    if _client:
        return _client
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return None
    _client = OpenAI(api_key=api_key)
    return _client


def _response_text_from_chat(response: Any) -> str:
    try:
        return response.choices[0].message.content or ""
    except Exception:
        return ""


def create_text_response(
    model: str,
    system_prompt: str,
    user_prompt: str,
    response_format: Optional[Dict[str, Any]] = None
) -> str:
    client = get_openai_client()
    if not client:
        return ""

    if hasattr(client, "responses"):
        response = client.responses.create(
            model=model,
            input=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            response_format=response_format
        )
        return getattr(response, "output_text", "") or ""

    kwargs: Dict[str, Any] = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt}
        ],
        "temperature": 0
    }
    if response_format:
        if response_format.get("type") == "json_schema":
            kwargs["response_format"] = {"type": "json_object"}
        else:
            kwargs["response_format"] = response_format
    try:
        response = client.chat.completions.create(**kwargs)
    except TypeError:
        kwargs.pop("response_format", None)
        response = client.chat.completions.create(**kwargs)
    return _response_text_from_chat(response)
