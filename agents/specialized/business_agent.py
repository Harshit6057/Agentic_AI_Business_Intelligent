"""Business Analytics Agent — KPI evidence + deterministic findings (no LLM arithmetic)."""
from __future__ import annotations
from agents import tools as _tools


def _wants_optimization(intent: dict) -> bool:
    return bool(intent.get("optimization") or intent.get("recommendation")
                or intent.get("supplier") or intent.get("profitability")
                or intent.get("pricing") or intent.get("inventory")
                or intent.get("scenario"))


def make_business_agent_node(business_tool=None, decision_tool=None):
    fn = business_tool or (lambda ws, intent: _tools.business_kpi_tool(ws, intent))
    opt_fn = decision_tool or _tools.decision_support_tool

    def business_agent(state: dict) -> dict:
        intent = state.get("intent") or {}
        ws = state.get("workspace", "both")
        result = fn(ws, intent)
        result.setdefault("tool", "business_kpi_tool")
        calls = [{"tool": "business_kpi_tool", "status": "ok"}]
        if _wants_optimization(intent):
            try:
                opt = opt_fn(ws, state.get("question", ""), intent)
            except TypeError:  # injected test doubles may take fewer args
                opt = opt_fn(ws, state.get("question", ""))
            result = {**result,
                      "evidence": list(result.get("evidence") or []) + list(opt.get("evidence") or []),
                      "data_labels": sorted(set((result.get("data_labels") or [])
                                                  + (opt.get("data_labels") or []))),
                      "recommendations": opt.get("recommendations") or [],
                      "decision_support": opt}
            calls.append({"tool": "decision_support_tool", "status": opt.get("status", "ok")})
        findings = [f"{e['source']}: {e.get('value', '')}"
                    for e in result.get("evidence") or []]
        return {"analytics_result": result, "findings": findings,
                "evidence": list(result.get("evidence") or []),
                "data_labels": list(result.get("data_labels") or []),
                "tool_calls": calls}

    return business_agent


business_agent_node = make_business_agent_node()
