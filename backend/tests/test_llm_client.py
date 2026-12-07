import asyncio

import httpx
import pytest

import app.services.llm_client as llm
from app.core.config import settings


def run(coro):
    return asyncio.new_event_loop().run_until_complete(coro)


def test_falls_back_to_second_model_when_overloaded(monkeypatch):
    seen = []

    def handler(request):
        model = __import__("json").loads(request.content)["model"]
        seen.append(model)
        if model == "main":
            return httpx.Response(503, json={"error": {"message": "busy"}})
        return httpx.Response(200, json={"choices": [{"message": {"content": '```json\n{"ok": true}\n```'}}]})

    real_client = httpx.AsyncClient
    monkeypatch.setattr(llm.httpx, "AsyncClient", lambda **kw: real_client(transport=httpx.MockTransport(handler)))
    real_sleep = asyncio.sleep
    monkeypatch.setattr(llm.asyncio, "sleep", lambda s: real_sleep(0))
    monkeypatch.setattr(settings, "LLM_MODEL", "main")
    monkeypatch.setattr(settings, "LLM_FALLBACK_MODEL", "backup")
    assert run(llm.chat_json([{"role": "user", "content": "x"}])) == {"ok": True}
    assert seen == ["main", "backup"]


def test_client_error_is_not_retried(monkeypatch):
    calls = []

    def handler(request):
        calls.append(1)
        return httpx.Response(400, text="bad request")

    real_client = httpx.AsyncClient
    monkeypatch.setattr(llm.httpx, "AsyncClient", lambda **kw: real_client(transport=httpx.MockTransport(handler)))
    with pytest.raises(llm.LLMError, match="rejected"):
        run(llm.chat_json([{"role": "user", "content": "x"}]))
    assert len(calls) == 1
