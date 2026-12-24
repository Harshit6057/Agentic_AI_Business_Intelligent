"""
BizIntel AI — LLM Client
Wraps Google Gemini via LangChain.
Abstracts provider so a different LLM can be swapped in by changing .env.

Environment variables:
    GEMINI_API_KEY   — required for live Gemini calls
    LLM_MODEL        — optional, default "gemini-1.5-flash"
    LLM_TEMPERATURE  — optional, default 0.1

Callers receive either a live response or a GracefulFallback when
the API is unavailable (no key, quota exceeded, network error).
"""

from __future__ import annotations
import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv
load_dotenv(Path(__file__).resolve().parent.parent / ".env")

_GEMINI_KEY   = os.getenv("GEMINI_API_KEY", "")
_MODEL_NAME   = os.getenv("LLM_MODEL",        "gemini-1.5-flash")
_TEMPERATURE  = float(os.getenv("LLM_TEMPERATURE", "0.1"))


class LLMUnavailableError(RuntimeError):
    """Raised when no API key is configured or the call fails."""


class LLMClient:
    """
    Thin wrapper around LangChain ChatGoogleGenerativeAI.
    Falls back gracefully when no API key is present.
    """

    def __init__(self, model: str = _MODEL_NAME,
                  temperature: float = _TEMPERATURE):
        self.model       = model
        self.temperature = temperature
        self._chat       = None
        self._available  = bool(_GEMINI_KEY)

    def _ensure(self):
        if self._chat is not None:
            return
        if not _GEMINI_KEY:
            raise LLMUnavailableError(
                "GEMINI_API_KEY not set. Add it to .env to enable live LLM calls."
            )
        from langchain_google_genai import ChatGoogleGenerativeAI
        self._chat = ChatGoogleGenerativeAI(
            model=self.model,
            temperature=self.temperature,
            google_api_key=_GEMINI_KEY,
        )

    @property
    def is_available(self) -> bool:
        return self._available

    def invoke(self, prompt: str) -> str:
        """
        Send a prompt and return the response text.
        Raises LLMUnavailableError if no key is configured.
        """
        self._ensure()
        from langchain_core.messages import HumanMessage
        response = self._chat.invoke([HumanMessage(content=prompt)])
        return response.content

    def invoke_with_system(self, system: str, human: str) -> str:
        """Send a system + human message pair."""
        self._ensure()
        from langchain_core.messages import SystemMessage, HumanMessage
        response = self._chat.invoke([
            SystemMessage(content=system),
            HumanMessage(content=human),
        ])
        return response.content


# Singleton
_client: LLMClient | None = None

def get_llm_client() -> LLMClient:
    global _client
    if _client is None:
        _client = LLMClient()
    return _client
