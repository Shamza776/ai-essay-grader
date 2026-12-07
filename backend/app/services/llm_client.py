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


def _parse_json(content: str) -> dict:
    try:
        return json.loads(content)
    except json.JSONDecodeError:
        match = re.search(r"\{.*\}", content, re.S)  # tolerate stray text or code fences
        if match:
            return json.loads(match.group(0))
        raise


async def chat_json(messages: list[dict], temperature: float = 0.3, retries: int = 2) -> dict:
    """Send a chat request and return the reply parsed as a JSON object."""
    if not settings.LLM_API_KEY:
        raise LLMError("LLM_API_KEY is not set, so AI grading is unavailable. Use a marking-scheme rubric or add a key.")

    payload = {
        "model": settings.LLM_MODEL,
        "messages": messages,
        "temperature": temperature,
        "response_format": {"type": "json_object"},
    }
    headers = {"Authorization": f"Bearer {settings.LLM_API_KEY}"}
    url = settings.LLM_BASE_URL.rstrip("/") + "/chat/completions"

    last_error = None
    async with httpx.AsyncClient(timeout=settings.LLM_TIMEOUT_SECONDS) as client:
        for attempt in range(retries + 1):
            try:
                resp = await client.post(url, json=payload, headers=headers)
                if resp.status_code == 429 or resp.status_code >= 500:
                    raise LLMError(f"AI provider returned {resp.status_code}")
                if resp.status_code >= 400:
                    raise LLMError(f"AI provider rejected the request ({resp.status_code}): {resp.text[:200]}")
                content = resp.json()["choices"][0]["message"]["content"]
                return _parse_json(content)
            except LLMError as e:
                last_error = e
                if "rejected" in str(e):
                    break
            except (httpx.HTTPError, KeyError, ValueError) as e:
                last_error = LLMError(f"AI request failed: {e}")
            if attempt < retries:
                await asyncio.sleep(2 ** attempt)
    logger.warning("LLM call failed: %s", last_error)
    raise last_error
