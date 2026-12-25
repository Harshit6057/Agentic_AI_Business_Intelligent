"""SQL Agent — structured data via existing Text-to-SQL (guard-validated, read-only)."""
from __future__ import annotations
from agents import tools as _tools


def make_sql_agent_node(sql_tool=None, db_url=None):
    fn = sql_tool or (lambda q, ws: _tools.run_sql_query(q, ws, db_url=db_url))

    def sql_agent(state: dict) -> dict:
        result = fn(state.get("question", ""), state.get("workspace", "both"))
        result.setdefault("tool", "run_sql_query")
        return {"sql_result": result,
                "evidence": list(result.get("evidence") or []),
                "data_labels": list(result.get("data_labels") or []),
                "tool_calls": [{"tool": "run_sql_query", "status": result.get("status", "ok")}]}

    return sql_agent


sql_agent_node = make_sql_agent_node()
