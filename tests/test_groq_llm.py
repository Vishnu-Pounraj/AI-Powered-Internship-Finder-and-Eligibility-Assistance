import asyncio

import httpx

from app.agent import llm
from app.core.config import settings


class _FakeResponse:
    def __init__(self, payload: dict, status_code: int = 200):
        self._payload = payload
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError(
                "error",
                request=httpx.Request("POST", llm.GROQ_CHAT_URL),
                response=httpx.Response(self.status_code),
            )

    def json(self):
        return self._payload


def test_groq_polish_sends_openai_compatible_request(monkeypatch):
    captured = {}

    class FakeAsyncClient:
        def __init__(self, timeout=20.0):
            captured["timeout"] = timeout

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, url, headers=None, json=None, params=None):
            captured["url"] = url
            captured["headers"] = headers
            captured["json"] = json
            return _FakeResponse(
                {
                    "choices": [
                        {
                            "message": {
                                "content": "You qualify for FinStack! Focus on SQL next."
                            }
                        }
                    ]
                }
            )

    monkeypatch.setattr(settings, "LLM_PROVIDER", "groq")
    monkeypatch.setattr(settings, "GROQ_API_KEY", "gsk_test_key")
    monkeypatch.setattr(settings, "GROQ_MODEL", "llama-3.3-70b-versatile")
    monkeypatch.setattr(httpx, "AsyncClient", FakeAsyncClient)

    text, mode = asyncio.run(
        llm.polish_coach_summary(
            goal="Find backend internships",
            grounded_facts="- Match: FinStack (eligible)",
            fallback_summary="Fallback text",
        )
    )

    assert text == "You qualify for FinStack! Focus on SQL next."
    assert mode == "groq:llama-3.3-70b-versatile"
    assert captured["url"] == llm.GROQ_CHAT_URL
    assert captured["headers"]["Authorization"] == "Bearer gsk_test_key"
    assert captured["json"]["model"] == "llama-3.3-70b-versatile"
    assert captured["json"]["messages"][0]["role"] == "system"
    assert "FinStack" in captured["json"]["messages"][1]["content"]


def test_groq_falls_back_when_key_missing(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "groq")
    monkeypatch.setattr(settings, "GROQ_API_KEY", None)

    assert llm.get_active_llm_label() == "grounded-deterministic"
    text, mode = asyncio.run(
        llm.polish_coach_summary(
            goal="Find backend internships",
            grounded_facts="- Match: FinStack",
            fallback_summary="Safe fallback",
        )
    )
    assert text == "Safe fallback"
    assert mode == "grounded-deterministic"


def test_groq_falls_back_on_http_error(monkeypatch):
    class FailingAsyncClient:
        def __init__(self, timeout=20.0):
            pass

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return None

        async def post(self, *args, **kwargs):
            return _FakeResponse({}, status_code=500)

    monkeypatch.setattr(settings, "LLM_PROVIDER", "groq")
    monkeypatch.setattr(settings, "GROQ_API_KEY", "gsk_test_key")
    monkeypatch.setattr(httpx, "AsyncClient", FailingAsyncClient)

    text, mode = asyncio.run(
        llm.polish_coach_summary(
            goal="Find backend internships",
            grounded_facts="- Match: FinStack",
            fallback_summary="Safe fallback",
        )
    )
    assert text == "Safe fallback"
    assert mode == "grounded-deterministic"
