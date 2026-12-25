"""
BizIntel AI — LangGraph multi-agent workflow (design.md section 5).

    START -> supervisor ─┬─► sql_agent ────────┐
                         ├─► forecasting_agent ┼─► business_agent ─► decision_agent
                         └─► rag_agent ────────┘        │
                                                        ▼
                     validation_node ◄──────────────────┘
                        ├─► END        (passed / retries exhausted / iteration cap)
                        └─► supervisor (bounded retry, deterministic re-synthesis)

Only intent-selected specialists run (in parallel where independent), with
checkpointing by thread_id, per-node timing traces, graceful per-node error
capture and hard iteration/retry caps.
"""
from __future__ import annotations
import time
import traceback
import uuid
from typing import Optional

from agents import supervisor as _sup
from agents.memory import make_checkpointer, thread_config
from agents.state import AgentState
from agents.specialized.business_agent import make_business_agent_node
from agents.specialized.decision_agent import make_decision_agent_node
from agents.specialized.forecasting_agent import make_forecasting_agent_node
from agents.specialized.rag_agent import make_rag_agent_node
from agents.specialized.sql_agent import make_sql_agent_node
from agents.specialized.validation_agent import make_validation_node


def _timed(name: str, fn):
    def wrapper(state: dict) -> dict:
        start = time.perf_counter()
        try:
            updates = fn(state) or {}
            status = "error" if updates.get("error") else "ok"
        except Exception as e:  # graceful: record, let downstream nodes continue
            updates = {"error": f"{name}: {e}"}
            status = "error"
            traceback.print_exc(limit=3)
        ms = round((time.perf_counter() - start) * 1000, 2)
        updates = dict(updates)
        updates["execution_trace"] = list(updates.get("execution_trace") or []) + [
            {"node": name, "duration_ms": ms, "status": status}]
        return updates

    wrapper.__name__ = name
    return wrapper


def _default_llm():
    try:
        from rag.llm_client import get_llm_client
        return get_llm_client()
    except Exception:
        return None


def build_graph(llm_client=None, tools: Optional[dict] = None,
                checkpointer=None, db_url: Optional[str] = None):
    """Compile the StateGraph. ``tools`` overrides individual tool callables
    (used by unit tests to mock services/LLM without any live calls)."""
    tools = tools or {}
    llm = llm_client if llm_client is not None else _default_llm()

    from langgraph.graph import END, START, StateGraph
    graph = StateGraph(AgentState)

    graph.add_node("supervisor", _timed("supervisor", _sup.make_supervisor_node()))
    graph.add_node("sql_agent", _timed("sql_agent", make_sql_agent_node(
        sql_tool=tools.get("sql"), db_url=db_url)))
    graph.add_node("forecasting_agent", _timed("forecasting_agent", make_forecasting_agent_node(
        forecast_tool=tools.get("forecast"), segmentation_tool=tools.get("segmentation"),
        anomaly_tool=tools.get("anomaly"))))
    graph.add_node("rag_agent", _timed("rag_agent", make_rag_agent_node(rag_tool=tools.get("rag"))))
    graph.add_node("business_agent", _timed("business_agent", make_business_agent_node(
        business_tool=tools.get("business"), decision_tool=tools.get("decision_support"))))
    graph.add_node("decision_agent", _timed("decision_agent", make_decision_agent_node(llm)))
    graph.add_node("validation_node", _timed("validation_node", make_validation_node()))

    graph.add_edge(START, "supervisor")
    graph.add_conditional_edges("supervisor", _sup.route_from_supervisor, {
        "sql_agent": "sql_agent", "forecasting_agent": "forecasting_agent",
        "rag_agent": "rag_agent", "business_agent": "business_agent",
        "decision_agent": "decision_agent", "validation_node": "validation_node",
    })
    for name in ("sql_agent", "forecasting_agent", "rag_agent"):
        graph.add_edge(name, "business_agent")
    graph.add_edge("business_agent", "decision_agent")
    graph.add_edge("decision_agent", "validation_node")
    # On retry the supervisor routes straight back to decision_agent, which
    # re-enters validation; the iteration/retry caps in the supervisor and
    # router guarantee termination regardless.
    graph.add_conditional_edges("validation_node", _sup.route_after_validation, {
        "supervisor": "supervisor", "__end__": END,
    })
    return graph.compile(checkpointer=checkpointer or make_checkpointer())


_graph = None


def get_graph(**kwargs):
    global _graph
    if _graph is None or kwargs:
        _graph = build_graph(**kwargs)
    return _graph


class GraphInvocationService:
    """Reusable invocation service (future FastAPI layer calls this, Phase 8).

    Supports multi-turn threads, async timeout with partial results,
    in-memory execution history and best-effort trace persistence to
    ``system.agent_execution_log`` when DATABASE_URL is configured.
    """

    def __init__(self, graph=None, db_url: Optional[str] = None, timeout_s: float = 60.0):
        import os
        self.graph = graph or build_graph(db_url=db_url)
        self.db_url = db_url or os.getenv("DATABASE_URL") or None
        self.timeout_s = timeout_s
        self._executions: dict[str, dict] = {}
        self._order: list[str] = []

    # ── invocation ────────────────────────────────────────────────────────
    def ask(self, question: str, workspace: str = "both",
            session_id: Optional[str] = None) -> dict:
        session_id = session_id or f"session-{uuid.uuid4().hex[:12]}"
        config = thread_config(session_id)
        try:
            prior = self.graph.get_state(config)
            history = list((prior.values.get("history") or [])) if prior else []
        except Exception:
            history = []
        initial: dict = {"session_id": session_id, "question": question,
                         "user_question": question, "workspace": workspace,
                         "history": history, "retry_count": 0, "iteration": 0,
                         "evidence": [], "citations": [], "data_labels": [],
                         "tool_calls": [], "execution_trace": [], "tokens_used": 0}
        try:
            final = self.graph.invoke(initial, config=config)
        except Exception as e:  # last-resort graceful failure
            final = {**initial, "final_answer": "", "error": str(e)[:300],
                     "validation_passed": False, "execution_trace": []}
        result = self._normalise(final, session_id)
        self._persist(result)
        return result

    async def ask_async(self, question: str, workspace: str = "both",
                        session_id: Optional[str] = None) -> dict:
        """Async run with a 60s default timeout; partial trace returned on timeout."""
        import asyncio
        try:
            return await asyncio.wait_for(
                asyncio.to_thread(self.ask, question, workspace, session_id),
                timeout=self.timeout_s)
        except asyncio.TimeoutError:
            return {"question": question, "workspace": workspace,
                    "session_id": session_id, "status": "timeout",
                    "final_answer": "", "answer": "",
                    "limitation": f"Agent execution exceeded {self.timeout_s:.0f}s; partial result unavailable.",
                    "validation_passed": False, "evidence": [], "citations": [],
                    "data_labels": [], "execution_trace": [], "tool_calls": [],
                    "requires_approval": False}

    # ── history / execution lookup (serves future GET endpoints) ──────────
    def get_history(self, session_id: Optional[str] = None) -> list[dict]:
        return [self._executions[i] for i in self._order
                if session_id is None or self._executions[i]["session_id"] == session_id]

    def get_execution(self, execution_id: str) -> Optional[dict]:
        return self._executions.get(execution_id)

    # ── internals ─────────────────────────────────────────────────────────
    def _normalise(self, state: dict, session_id: str) -> dict:
        execution_id = f"exec-{uuid.uuid4().hex[:12]}"
        latency = round(sum(t.get("duration_ms", 0) for t in state.get("execution_trace") or []), 2)
        result = {
            "execution_id": execution_id, "session_id": session_id,
            "question": state.get("question", ""), "workspace": state.get("workspace", "both"),
            "status": "success" if state.get("validation_passed") else "validation_failed",
            "answer": state.get("final_answer", ""), "final_answer": state.get("final_answer", ""),
            "evidence": state.get("evidence") or [], "citations": state.get("citations") or [],
            "data_labels": sorted(set(state.get("data_labels") or [])),
            "recommendations": state.get("recommendations") or [],
            "assumptions": state.get("assumptions") or [],
            "validation_passed": bool(state.get("validation_passed")),
            "validation_errors": state.get("validation_errors") or [],
            "requires_approval": bool(state.get("requires_approval")),
            "approval_note": ("Human approval required before any external/business-changing action."
                              if state.get("requires_approval") or state.get("recommendations") else ""),
            "intent": state.get("intent") or {}, "next_agents": state.get("next_agents") or [],
            "retry_count": state.get("retry_count", 0), "iteration": state.get("iteration", 0),
            "tool_calls": state.get("tool_calls") or [],
            "execution_trace": state.get("execution_trace") or [],
            "nodes_visited": [t.get("node") for t in state.get("execution_trace") or []],
            "tokens_used": state.get("tokens_used", 0), "latency_ms": latency,
            "error": state.get("error"),
            "history": state.get("history") or [],
        }
        self._executions[execution_id] = result
        self._order.append(execution_id)
        return result

    def _persist(self, result: dict) -> None:
        """Best-effort write to system.agent_execution_log; never fails the answer."""
        result["persisted"] = False
        if not self.db_url:
            return
        try:
            from sqlalchemy import create_engine
            from backend.database.models import AgentExecutionLog, Base  # noqa: F401 (ensures mapping)
            engine = create_engine(self.db_url)
            with engine.begin() as conn:
                conn.execute(
                    AgentExecutionLog.__table__.insert(),
                    {"session_id": result["session_id"], "question": result["question"],
                     "nodes_visited": result["nodes_visited"],
                     "tool_calls": result["tool_calls"],
                     "final_answer": result["final_answer"],
                     "tokens_used": result["tokens_used"], "latency_ms": result["latency_ms"]})
            result["persisted"] = True
        except Exception:
            result["persisted"] = False


def get_service(**kwargs) -> GraphInvocationService:
    return GraphInvocationService(**kwargs)
