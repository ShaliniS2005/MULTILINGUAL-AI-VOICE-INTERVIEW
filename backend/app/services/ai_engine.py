"""Unified LLM JSON client supporting Gemini, Groq, and OpenAI with safe fallback."""

import json
import re
from typing import Any, Optional, Tuple
import httpx

from app.config import get_settings


class AIServiceUnavailableError(Exception):
    """Raised when an external LLM provider is explicitly requested or fails."""


def resolve_active_provider() -> Optional[str]:
    """Determine which external LLM provider has credentials configured."""
    settings = get_settings()
    preferred = settings.AI_PROVIDER

    if preferred == "gemini" and settings.GEMINI_API_KEY:
        return "gemini"
    if preferred == "groq" and settings.GROQ_API_KEY:
        return "groq"
    if preferred == "openai" and settings.OPENAI_API_KEY:
        return "openai"

    if preferred == "auto":
        if settings.GEMINI_API_KEY:
            return "gemini"
        if settings.GROQ_API_KEY:
            return "groq"
        if settings.OPENAI_API_KEY:
            return "openai"
    return None


def _extract_json_block(raw_text: str) -> Any:
    """Parse JSON from an LLM response, stripping optional markdown code fences."""
    text = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*([\s\S]*?)```", text)
    if fence_match:
        text = fence_match.group(1).strip()
    return json.loads(text)


def call_llm_json(system_prompt: str, user_prompt: str, timeout: float = 40.0) -> Tuple[Optional[Any], str]:
    """
    Call the configured LLM provider and return (parsed_json, provider_name).
    Returns (None, 'local_nlp_fallback') if no API key is set or external service fails.
    """
    provider = resolve_active_provider()
    if not provider:
        return None, "local_nlp_fallback"

    settings = get_settings()
    try:
        if provider == "gemini":
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}"
            )
            payload = {
                "system_instruction": {"parts": [{"text": system_prompt}]},
                "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                "generationConfig": {
                    "temperature": 0.4,
                    "responseMimeType": "application/json",
                },
            }
            with httpx.Client(timeout=timeout) as client:
                resp = client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
                text = data["candidates"][0]["content"]["parts"][0]["text"]
                return _extract_json_block(text), f"gemini:{settings.GEMINI_MODEL}"

        if provider in {"groq", "openai"}:
            if provider == "groq":
                url = "https://api.groq.com/openai/v1/chat/completions"
                api_key = settings.GROQ_API_KEY
                model = settings.GROQ_MODEL
            else:
                url = "https://api.openai.com/v1/chat/completions"
                api_key = settings.OPENAI_API_KEY
                model = settings.OPENAI_MODEL

            headers = {
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            }
            payload = {
                "model": model,
                "temperature": 0.4,
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            }
            with httpx.Client(timeout=timeout) as client:
                resp = client.post(url, headers=headers, json=payload)
                resp.raise_for_status()
                data = resp.json()
                text = data["choices"][0]["message"]["content"]
                return _extract_json_block(text), f"{provider}:{model}"
    except Exception:
        # Graceful degradation when external AI service is unavailable
        return None, "local_nlp_fallback"

    return None, "local_nlp_fallback"
