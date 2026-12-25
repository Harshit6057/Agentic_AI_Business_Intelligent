"""
Supervisor Agent — intent classification, dynamic (selective) agent routing,
retry/iteration control and prompt-injection hygiene.

Routing is deterministic keyword classification (reusing the Phase-5
copilot classifier as the base) so credit-efficient runs make no LLM call
just to route; the LLM is spent only in the Decision Agent's synthesis.
"""
from __future__ import annotations
import re
from agents.state import MAX_ITERATIONS, MAX_RETRIES
from agents.tools import normalize_workspace

MAX_QUESTION_CHARS = 2000
_INJECTION_HINTS = (
    "ignore previous", "ignore all instructions", "system prompt",
    "you are now", "disregard the above", "reveal your instructions",
)
_ACTION_HINTS = (
    "send an email", "send email", "delete ", "update the ", "insert ",
    "place an order", "execute ", "run a script", "drop table",
)

SPECIALIST_AGENTS = ("sql_agent", "forecasting_agent", "rag_agent")


def sanitize_question(question: str) -> str:
    """Bound/neutralise user input before it reaches tools or the LLM."""
    q = (question or "").replace("\x00", " ").strip()
    return q[:MAX_QUESTION_CHARS]


def classify_intent(question: str, workspace: str = "both") -> dict:
    """Base intent from the existing copilot classifier + Phase-6 extensions."""
    from rag.copilot import _classify_intent

    q = (question or "").lower()
    intent = dict(_classify_intent(question or ""))
    ws = normalize_workspace(workspace)
    intent.update({
        "workspace": ws,
        "forecast": bool(intent.get("forecast") or intent.get("demand")),
        "demand": any(w in q for w in ("demand", "forecast", "predict")),
        "anomaly": any(w in q for w in ("anomal", "outlier", "unusual", "spike")),
        "segment": any(w in q for w in ("segment", "rfm", "cluster", "champion", "churn")),
        "report": any(w in q for w in ("report", "dashboard", "executive summary")),
        "recommendation": any(w in q for w in ("recommend", "should we", "what should",
                                                "action", "improve", "reduce", "increase")),
        # Phase 7 decision-support intents
        "supplier": any(w in q for w in ("supplier", "procurement", "vendor", "purchase order")),
        "profitability": any(w in q for w in ("profit", "margin", "profitab")),
        "pricing": any(w in q for w in ("pricing", "price increase", "discount strategy")),
        "scenario": any(w in q for w in ("what if", "what-if", "scenario", "simulate")),
        "optimization": any(w in q for w in ("optim", "reorder", "safety stock", "stockout",
                                              "overstock", "expiry", "replenish")),
        "action_request": any(w in q for w in _ACTION_HINTS),
        "injection_suspected": any(w in q for w in _INJECTION_HINTS),
        "sql_needed": bool(intent.get("sales") or intent.get("customer")
                           or intent.get("inventory") or intent.get("report")
                           or re.search(r"\b(how many|how much|total|sum|average|count|list)\b", q)),
    })
    return intent


def select_agents(intent: dict) -> list[str]:
    """Only the specialists needed for this intent, never every agent."""
    agents: list[str] = []
    if intent.get("sql_needed"):
        agents.append("sql_agent")
    if intent.get("forecast") or intent.get("demand") or intent.get("anomaly") \
            or intent.get("segment"):
        agents.append("forecasting_agent")
    if intent.get("policy"):
        agents.append("rag_agent")
    if not agents:  # generic business question -> structured data lookup
        agents.append("sql_agent")
    if intent.get("policy") and "rag_agent" not in agents:
        agents.append("rag_agent")
    # business_agent (interpretation) + decision_agent (synthesis) always run:
    # downstream of the selected specialists, per design.md section 5.
    return agents + ["business_agent", "decision_agent"]


def make_supervisor_node():
    def supervisor(state: dict) -> dict:
        question = sanitize_question(state.get("question", ""))
        workspace = normalize_workspace(state.get("workspace", "both"))
        iteration = int(state.get("iteration") or 0) + 1
        updates: dict = {"question": question, "user_question": question,
                         "workspace": workspace, "iteration": iteration,
                         "tool_calls": [{"tool": "supervisor", "status": "ok"}]}

        # Retry after a failed validation: re-run ONLY decision synthesis,
        # deterministically (force_fallback), within bounded retries.
        if state.get("validation_errors") and not state.get("validation_passed", True):
            retry = int(state.get("retry_count") or 0)
            if retry < MAX_RETRIES and iteration < MAX_ITERATIONS:
                updates.update({"retry_count": retry + 1, "force_fallback": True,
                                "next_agents": ["decision_agent"],
                                "intent": state.get("intent") or {}})
                return updates

        if iteration >= MAX_ITERATIONS:  # hard stop: no infinite loop
            from agents.specialized.decision_agent import build_deterministic_answer
            answer, recs = build_deterministic_answer({**state, "question": question})
            updates.update({"next_agents": ["validation_node"], "final_answer": answer,
                            "recommendations": recs, "force_fallback": True})
            return updates

        intent = classify_intent(question, workspace)
        updates.update({"intent": intent, "next_agents": select_agents(intent),
                        "requires_approval": bool(intent.get("action_request")),
                        "force_fallback": False})
        return updates

    return supervisor


supervisor_node = make_supervisor_node()


def route_from_supervisor(state: dict) -> list[str]:
    """Conditional edge: fan out to selected specialists in parallel."""
    nxt = [a for a in (state.get("next_agents") or []) if a in SPECIALIST_AGENTS]
    if not nxt:
        if "decision_agent" in (state.get("next_agents") or []):
            return ["decision_agent"]
        return ["validation_node"] if state.get("final_answer") else ["business_agent"]
    return nxt


def route_after_specialist(state: dict) -> str:
    """Specialists converge on business_agent, then decision_agent."""
    return "decision_agent" if state.get("force_fallback") else "business_agent"


def route_after_validation(state: dict) -> str:
    if state.get("validation_passed"):
        return "__end__"
    if int(state.get("iteration") or 0) >= MAX_ITERATIONS:
        return "__end__"
    if int(state.get("retry_count") or 0) < MAX_RETRIES and not state.get("force_fallback"):
        return "supervisor"
    return "__end__"
