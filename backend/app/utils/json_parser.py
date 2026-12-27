"""Turns the raw text of an LLM into a validated Pydantic object."""

import json
from typing import TypeVar

from pydantic import BaseModel, ValidationError

from app.exceptions import AgentOutputError

T = TypeVar("T", bound=BaseModel)


def extract_json(text: str) -> dict:
    """Return the first JSON object in the text (models often add ``` or extra words)."""
    decoder = json.JSONDecoder()
    position = text.find("{")
    while position != -1:
        try:
            value, _ = decoder.raw_decode(text, position)
            if isinstance(value, dict):
                return value
        except json.JSONDecodeError:
            pass
        position = text.find("{", position + 1)
    raise AgentOutputError("The answer did not contain a valid JSON object")


def parse_model(text: str, schema: type[T]) -> T:
    """Parse and validate. Raises AgentOutputError with a short, readable reason."""
    data = extract_json(text)
    try:
        return schema.model_validate(data)
    except ValidationError as exc:
        problems = "; ".join(
            f"{'.'.join(map(str, e['loc'])) or 'answer'}: {e['msg']}" for e in exc.errors()[:5]
        )
        raise AgentOutputError(f"JSON does not match the required format: {problems}") from exc
