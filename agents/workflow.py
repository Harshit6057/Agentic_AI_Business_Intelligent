"""Backwards-compatible alias: the LangGraph workflow lives in agents.graph."""
from agents.graph import GraphInvocationService, build_graph, get_graph, get_service

__all__ = ["GraphInvocationService", "build_graph", "get_graph", "get_service"]
