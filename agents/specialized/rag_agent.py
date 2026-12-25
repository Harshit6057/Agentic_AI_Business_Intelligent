"""RAG Agent — policy/document retrieval via the existing FAISS DocumentStore."""
from __future__ import annotations
from agents import tools as _tools


def make_rag_agent_node(rag_tool=None):
    fn = rag_tool or (lambda q, ws: _tools.policy_retrieval_tool(q, ws))

    def rag_agent(state: dict) -> dict:
        result = fn(state.get("question", ""), state.get("workspace", "both"))
        result.setdefault("tool", "policy_retrieval_tool")
        return {"rag_result": result,
                "evidence": list(result.get("evidence") or []),
                "citations": list(result.get("citations") or []),
                "data_labels": list(result.get("data_labels") or []),
                "tool_calls": [{"tool": "policy_retrieval_tool", "status": "ok"}]}

    return rag_agent


rag_agent_node = make_rag_agent_node()
# Alias matching the design.md / tasks.md node name.
retrieval_agent_node = rag_agent_node
