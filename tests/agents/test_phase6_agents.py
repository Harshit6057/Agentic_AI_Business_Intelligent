"""Phase 6 tests — mocked tools/LLM, no live API or DB calls."""
import asyncio

import pytest

from agents.graph import GraphInvocationService, build_graph
from agents.memory import thread_config
from agents.state import MAX_ITERATIONS
from agents.supervisor import classify_intent, route_after_validation, select_agents
from agents.specialized.validation_agent import validate_answer
from agents.tools import customer_analysis_tool


class FakeLLM:
    """Returns a fixed synthesis; can be told to fabricate a number."""
    def __init__(self, text):
        self.text = text
        self.calls = 0

    @property
    def is_available(self):
        return True

    def invoke_with_system(self, system, human):
        self.calls += 1
        return self.text


def fake_business(ws, intent):
    return {"evidence": [{"source": "Total revenue (REAL)", "value": "BRL 100"}],
            "data_labels": ["REAL"]}


def make_service(llm=None, **tool_overrides):
    tools = {"business": fake_business}
    tools.update(tool_overrides)
    graph = build_graph(llm_client=llm if llm is not None else FakeLLM("Total is BRL 100."),
                        tools=tools)
    return GraphInvocationService(graph=graph)


# ─── Supervisor routing (T-170 / T-171) ───────────────────────────────────────

def test_sales_question_routes_to_sql_not_forecasting():
    agents = select_agents(classify_intent("What is total revenue last month?", "ecommerce"))
    assert "sql_agent" in agents
    assert "forecasting_agent" not in agents


def test_forecast_question_routes_to_forecasting_not_sql():
    agents = select_agents(classify_intent("Forecast next 30 days demand for N02BE", "pharma"))
    assert "forecasting_agent" in agents
    assert "sql_agent" not in agents


def test_policy_question_routes_to_rag():
    agents = select_agents(classify_intent("What is the expiry policy threshold?", "pharma"))
    assert "rag_agent" in agents


# ─── Tool execution through the graph ─────────────────────────────────────────

def test_graph_executes_selected_tools_only():
    calls = []

    def fake_sql(q, ws):
        calls.append(("sql", ws))
        return {"evidence": [{"source": "SQL rows", "value": "5 rows"}],
                "data_labels": ["REAL"], "status": "success"}

    def fake_forecast(ws, q):
        calls.append(("forecast", ws))
        return {"evidence": [], "data_labels": [], "error": "should not be called"}

    svc = make_service(sql=fake_sql, forecast=fake_forecast)
    result = svc.ask("What is total revenue last month?", workspace="ecommerce")
    assert result["validation_passed"] is True
    assert ("sql", "ecommerce") in calls
    assert not any(c[0] == "forecast" for c in calls)
    assert "sql_agent" in result["nodes_visited"]


def test_forecast_graph_run_uses_forecast_tool():
    def fake_forecast(ws, q):
        return {"evidence": [{"source": "Forecast pharma/N02BE [xgboost]",
                              "value": "avg 12.50 units/day over 30 days (PREDICTED)"}],
                "data_labels": ["ML_PREDICTED"]}

    svc = make_service(forecast=fake_forecast, llm=FakeLLM("Demand averages 12.50 units/day."))
    result = svc.ask("Forecast next 30 days demand for N02BE", workspace="pharma")
    assert "forecasting_agent" in result["nodes_visited"]
    assert result["validation_passed"] is True
    assert "ML_PREDICTED" in result["data_labels"]


# ─── Validation of fabricated numbers (T-172) + bounded retry ────────────────

def test_validation_rejects_fabricated_number():
    state = {"question": "Revenue?", "evidence": [{"source": "rev", "value": "BRL 100"}],
             "citations": []}
    passed, errors = validate_answer("Revenue is BRL 999999999.", state)
    assert passed is False
    assert any("Unsupported" in e for e in errors)


def test_graph_retries_with_deterministic_answer_after_fabrication():
    fabricating = FakeLLM("Revenue is BRL 999999999.")
    svc = make_service(llm=fabricating)
    result = svc.ask("What is total revenue?", workspace="ecommerce")
    assert result["validation_passed"] is True
    assert "999999999" not in result["final_answer"]
    assert result["retry_count"] >= 1
    assert fabricating.calls == 1  # retry used the deterministic path, no extra LLM spend


# ─── Execution limits (T-174) ─────────────────────────────────────────────────

def test_iteration_cap_forces_end():
    state = {"iteration": MAX_ITERATIONS, "validation_passed": False,
             "retry_count": 0, "force_fallback": False}
    assert route_after_validation(state) == "__end__"


def test_supervisor_hard_stops_at_iteration_cap():
    from agents.supervisor import make_supervisor_node
    out = make_supervisor_node()({"question": "revenue?", "workspace": "both",
                                  "iteration": MAX_ITERATIONS - 1,
                                  "evidence": [{"source": "rev", "value": "BRL 100"}]})
    assert out["next_agents"] == ["validation_node"]
    assert out["final_answer"]


# ─── Checkpointing / multi-turn memory ────────────────────────────────────────

def test_checkpoint_memory_across_turns():
    svc = make_service()
    r1 = svc.ask("What is total revenue?", workspace="ecommerce", session_id="s1")
    r2 = svc.ask("And last month?", workspace="ecommerce", session_id="s1")
    assert len(r2["history"]) == 4
    assert r2["history"][0]["content"] == r1["question"]
    state = svc.graph.get_state(thread_config("s1"))
    assert state is not None


# ─── Workspace isolation ──────────────────────────────────────────────────────

def test_customer_tool_excluded_for_pharma():
    out = customer_analysis_tool("pharma")
    assert out["evidence"] == []


def test_pharma_run_never_calls_segmentation():
    called = {}

    def fake_segment():
        called["seg"] = True
        return {"evidence": [], "data_labels": []}

    def fake_forecast(ws, q):
        return {"evidence": [{"source": "Forecast pharma/N02BE", "value": "avg 12.50 units/day"}],
                "data_labels": ["ML_PREDICTED"]}

    svc = make_service(forecast=fake_forecast, segmentation=fake_segment,
                       llm=FakeLLM("Demand averages 12.50 units/day."))
    result = svc.ask("Forecast demand and customer segments for N02BE", workspace="pharma")
    assert "seg" not in called
    assert result["workspace"] == "pharma"


# ─── Error handling / timeout ─────────────────────────────────────────────────

def test_failing_tool_is_graceful():
    def boom(q, ws):
        raise RuntimeError("db down")

    svc = make_service(sql=boom)
    result = svc.ask("What is total revenue?", workspace="ecommerce")
    assert "business_agent" in result["nodes_visited"]  # pipeline still completed
    assert any(t["status"] == "error" for t in result["execution_trace"])


def test_async_timeout_returns_partial_result():
    svc = make_service()
    svc.timeout_s = 0.01

    def slow(ws, intent):
        import time
        time.sleep(0.3)
        return fake_business(ws, intent)

    svc.graph = build_graph(llm_client=FakeLLM("BRL 100."), tools={"business": slow})
    out = asyncio.run(svc.ask_async("revenue?", workspace="ecommerce"))
    assert out["status"] == "timeout"


# ─── End-to-end benchmark questions (T-173), deterministic path ──────────────

def test_five_benchmark_questions_no_hallucinated_numbers():
    class NoLLM:
        is_available = False

    def fake_forecast(ws, q):
        return {"evidence": [{"source": "Forecast pharma/N02BE", "value": "avg 12.50 units/day"}],
                "data_labels": ["ML_PREDICTED"]}

    def fake_rag(q, ws):
        return {"evidence": [{"source": "[POL-01] Expiry policy", "value": "Review at 90 days"}],
                "citations": ["[POL-01] Expiry policy (chunk 1)"], "data_labels": ["POLICY_DOCUMENT"]}

    svc = make_service(llm=NoLLM(), forecast=fake_forecast, rag=fake_rag)
    questions = [
        ("What is total revenue last month?", "ecommerce"),
        ("Forecast next 30 days demand for N02BE", "pharma"),
        ("What is the expiry policy threshold?", "pharma"),
        ("How many customers do we have?", "ecommerce"),
        ("Show me an executive summary report", "both"),
    ]
    for q, ws in questions:
        result = svc.ask(q, workspace=ws)
        assert result["validation_passed"] is True, q
        passed, errors = validate_answer(
            result["final_answer"],
            {"question": q, "evidence": result["evidence"], "citations": result["citations"]})
        assert passed, (q, errors)


# ─── Real saved-artifact forecast tool (no retraining, no LLM) ───────────────

def test_real_forecast_tool_reads_saved_artifact():
    from agents.tools import demand_forecast_tool
    out = demand_forecast_tool("pharma", "Forecast next 30 days demand for N02BE")
    if out.get("error"):
        pytest.skip(f"forecast artifact unavailable: {out['error']}")
    assert out["evidence"] and "PREDICTED" in out["evidence"][0]["value"]
