"""Minimal client for any OpenAI-compatible chat completions API.

Defaults to Groq. Gemini, OpenRouter and others expose the same API shape, so
switching provider is a matter of changing LLM_BASE_URL, LLM_MODEL and LLM_API_KEY.
"""
import asyncio
import json
import logging
import re

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)


class LLMError(Exception):
    pass


class RetryableLLMError(LLMError):
    pass


def _parse_json(content: str) -> dict:
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", content, re.S)  # tolerate stray text or code fences
        if match:
            return json.loads(match.group(0))
        raise


async def _post(client: httpx.AsyncClient, model: str, messages: list[dict], temperature: float) -> dict:
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "response_format": {"type": "json_object"},
    }
    headers = {"Authorization": f"Bearer {settings.LLM_API_KEY}"}
    url = settings.LLM_BASE_URL.rstrip("/") + "/chat/completions"
    resp = await client.post(url, json=payload, headers=headers)
    if resp.status_code in (429, 503) or resp.status_code >= 500:
        raise RetryableLLMError(f"AI provider returned {resp.status_code} for {model}")
    if resp.status_code >= 400:
        raise LLMError(f"AI provider rejected the request ({resp.status_code}): {resp.text[:200]}")
    try:
        return _parse_json(resp.json()["choices"][0]["message"]["content"])
    except (KeyError, ValueError, TypeError) as e:
        raise RetryableLLMError(f"AI reply was not valid JSON: {e}")


async def chat_json(messages: list[dict], temperature: float = 0.3, retries: int = 3) -> dict:
    """Send a chat request and return the reply parsed as a JSON object.

    Overloaded or rate-limited responses are retried with backoff. If a fallback
    model is configured, later attempts use it.
    """
    if not settings.LLM_API_KEY:
        raise LLMError("LLM_API_KEY is not set, so AI grading is unavailable. Use a marking-scheme rubric or add a key.")

    last_error: Exception = LLMError("AI request failed")
    async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
        for attempt in range(retries + 1):
            model = settings.LLM_MODEL
            if attempt > 0 and settings.LLM_FALLBACK_MODEL:
                model = settings.LLM_FALLBACK_MODEL
            try:
                return await _post(client, model, messages, temperature)
            except RetryableLLMError as e:
                last_error = e
            except httpx.HTTPError as e:
                last_error = RetryableLLMError(f"AI request failed: {e}")
            if attempt < retries:
                # Free tiers allow only a few requests per minute, so back off generously
                await asyncio.sleep(min(2 ** (attempt + 1), 20))
    logger.warning("LLM call failed: %s", last_error)
    raise last_error
