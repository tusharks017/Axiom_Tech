"""Structured LLM text generation for the PharmaLead AI copilot."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import TypeVar

from openai import OpenAI, OpenAIError
from pydantic import BaseModel, ValidationError

from app.core.config import settings
from app.core.exceptions import AppException

_PROMPT_DIRECTORY = Path(__file__).parent / "prompts"
_GEMINI_OPENAI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"
_Output = TypeVar("_Output", bound=BaseModel)


def _resolve_llm_config() -> tuple[str, str | None, str]:
    """Return (api_key, base_url, model) from configured OpenAI or Gemini settings."""
    if settings.OPENAI_API_KEY:
        return (
            settings.OPENAI_API_KEY,
            settings.OPENAI_BASE_URL or None,
            settings.OPENAI_MODEL,
        )
    if settings.GEMINI_API_KEY:
        return (
            settings.GEMINI_API_KEY,
            _GEMINI_OPENAI_BASE_URL,
            settings.GEMINI_MODEL,
        )
    raise AppException(
        "The AI provider is not configured.",
        status_code=503,
        code="AI_NOT_CONFIGURED",
    )


def _strip_markdown_json_fence(raw: str) -> str:
    """Remove optional ```json ... ``` fences returned by some compatible providers."""
    stripped = raw.strip()
    if stripped.startswith("```"):
        stripped = re.sub(r"^```(?:json)?\s*\n?", "", stripped, flags=re.IGNORECASE)
        stripped = re.sub(r"\n?```\s*$", "", stripped)
    return stripped.strip()


def generate_structured(
    prompt_name: str,
    data: dict,
    output_model: type[_Output],
) -> _Output:
    """Generate and validate one JSON response; never invent ML predictions."""
    api_key, base_url, model = _resolve_llm_config()

    prompt_path = _PROMPT_DIRECTORY / f"{prompt_name}.txt"
    if not prompt_path.is_file():
        raise AppException(
            f"Prompt '{prompt_name}' is not available.",
            status_code=500,
            code="AI_PROMPT_MISSING",
        )

    try:
        client_kwargs: dict = {
            "api_key": api_key,
            "timeout": 30.0,
            "max_retries": 2,
        }
        if base_url:
            client_kwargs["base_url"] = base_url
        client = OpenAI(**client_kwargs)
        completion = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": prompt_path.read_text(encoding="utf-8")},
                {
                    "role": "user",
                    "content": json.dumps(data, ensure_ascii=True, default=str),
                },
            ],
            response_format={"type": "json_object"},
            temperature=0.2,
        )
    except OpenAIError as exc:
        raise AppException(
            "The AI provider could not complete the request.",
            status_code=502,
            code="AI_PROVIDER_ERROR",
        ) from exc

    if not completion.choices:
        raise AppException(
            "The AI provider returned an empty response.",
            status_code=502,
            code="AI_INVALID_RESPONSE",
        )
    content = completion.choices[0].message.content
    if not content:
        raise AppException(
            "The AI provider returned an empty response.",
            status_code=502,
            code="AI_INVALID_RESPONSE",
        )
    try:
        return output_model.model_validate_json(_strip_markdown_json_fence(content))
    except (ValidationError, ValueError) as exc:
        raise AppException(
            "The AI provider returned a response in an unexpected format.",
            status_code=502,
            code="AI_INVALID_RESPONSE",
        ) from exc
