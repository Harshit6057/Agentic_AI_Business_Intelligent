"""Conversation memory / checkpointing helpers (LangGraph thread IDs)."""
from __future__ import annotations


def make_checkpointer():
    """In-process MemorySaver; swap for a persistent saver at the API layer."""
    from langgraph.checkpoint.memory import MemorySaver
    return MemorySaver()


def thread_config(session_id: str) -> dict:
    return {"configurable": {"thread_id": str(session_id or "default")}}


def trim_history(history: list[dict], max_turns: int = 10) -> list[dict]:
    turns = list(history or [])[-max_turns * 2:]
    return turns
