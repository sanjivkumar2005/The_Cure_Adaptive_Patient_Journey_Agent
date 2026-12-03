"""
LLM factory for THE CURE agents.

Returns a cached ChatGroq instance.  Raises RuntimeError if the API key
is not configured so the error is surfaced at import-time during tests
rather than hidden inside a network call.
"""

from __future__ import annotations

from langchain_groq import ChatGroq

from app.config import settings

_llm_instance: ChatGroq | None = None


def get_llm() -> ChatGroq:
    global _llm_instance
    if _llm_instance is not None:
        return _llm_instance

    if not settings.GROQ_API_KEY:
        raise RuntimeError(
            "GROQ_API_KEY not set. Add it to your .env file before using AI agents."
        )

    _llm_instance = ChatGroq(
        model="llama-3.3-70b-versatile",
        temperature=0,
        api_key=settings.GROQ_API_KEY,
    )
    return _llm_instance
