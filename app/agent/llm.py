import logging

import httpx

from app.core.config import settings

logger = logging.getLogger(__name__)

GROQ_CHAT_URL = "https://api.groq.com/openai/v1/chat/completions"


def get_active_llm_label() -> str:
    provider = (settings.LLM_PROVIDER or "none").strip().lower()
    if provider == "groq":
        return f"groq:{settings.GROQ_MODEL}" if settings.GROQ_API_KEY else "grounded-deterministic"
    if provider == "gemini":
        return f"gemini:{settings.GEMINI_MODEL}" if settings.GEMINI_API_KEY else "grounded-deterministic"
    if provider == "ollama":
        return f"ollama:{settings.OLLAMA_MODEL}"
    return "grounded-deterministic"


async def polish_coach_summary(
    *,
    goal: str,
    grounded_facts: str,
    fallback_summary: str,
) -> tuple[str, str]:
    """
    Optionally rewrite a verified summary using Groq (default), Gemini, or local Ollama.

    Strictly grounded in `grounded_facts` produced by Python tools so the model never
    invents CGPA rules, batch years, skills, or companies. Always falls back cleanly
    to `fallback_summary` with mode `"grounded-deterministic"` if unconfigured or unreachable.
    """
    provider = (settings.LLM_PROVIDER or "none").strip().lower()
    if provider == "none":
        return fallback_summary, "grounded-deterministic"

    system_msg = (
        "You are an internship career coach for university students. "
        "Write a concise, clear, encouraging 2-3 sentence summary using ONLY "
        "the verified facts provided. Never invent companies, stipends, deadlines, "
        "CGPA thresholds, batch years, or skills."
    )
    user_msg = f"Student goal: {goal}\n\nVerified facts:\n{grounded_facts}\n"

    try:
        if provider == "groq":
            if not settings.GROQ_API_KEY:
                logger.warning("LLM_PROVIDER=groq but GROQ_API_KEY is missing; falling back.")
                return fallback_summary, "grounded-deterministic"

            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    GROQ_CHAT_URL,
                    headers={
                        "Authorization": f"Bearer {settings.GROQ_API_KEY}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": settings.GROQ_MODEL,
                        "messages": [
                            {"role": "system", "content": system_msg},
                            {"role": "user", "content": user_msg},
                        ],
                        "temperature": 0.2,
                        "max_tokens": 280,
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                text = (
                    data["choices"][0]["message"]["content"] or ""
                ).strip()
                if text:
                    return text, f"groq:{settings.GROQ_MODEL}"

        elif provider == "gemini":
            if not settings.GEMINI_API_KEY:
                logger.warning("LLM_PROVIDER=gemini but GEMINI_API_KEY is missing; falling back.")
                return fallback_summary, "grounded-deterministic"
            url = (
                f"https://generativelanguage.googleapis.com/v1beta/models/"
                f"{settings.GEMINI_MODEL}:generateContent"
            )
            async with httpx.AsyncClient(timeout=20.0) as client:
                resp = await client.post(
                    url,
                    params={"key": settings.GEMINI_API_KEY},
                    json={
                        "contents": [{"parts": [{"text": f"{system_msg}\n\n{user_msg}"}]}],
                        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 250},
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                if text:
                    return text, f"gemini:{settings.GEMINI_MODEL}"

        elif provider == "ollama":
            url = f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/generate"
            async with httpx.AsyncClient(timeout=30.0) as client:
                resp = await client.post(
                    url,
                    json={
                        "model": settings.OLLAMA_MODEL,
                        "prompt": f"{system_msg}\n\n{user_msg}",
                        "stream": False,
                        "options": {"temperature": 0.2},
                    },
                )
                resp.raise_for_status()
                text = (resp.json().get("response") or "").strip()
                if text:
                    return text, f"ollama:{settings.OLLAMA_MODEL}"

        else:
            logger.warning("Unknown LLM_PROVIDER='%s'; falling back.", provider)
    except Exception as exc:
        logger.warning("LLM polish failed (%s); falling back to deterministic coach.", exc)

    return fallback_summary, "grounded-deterministic"
