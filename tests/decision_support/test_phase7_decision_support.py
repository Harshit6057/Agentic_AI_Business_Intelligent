"""Phase 7 tests — deterministic engines, mocked LLM, no DB/model retraining."""
import copy
from datetime import date, timedelta

import pytest

from decision_support.inventory import (
    assess_item, expiry_risk_recommendations, overstock_recommendations,
    replenishment_recommendations)
from decision_support.models import prioritize_recommendations
from decision_support.profitability import customer_targeting, rank_profitability
from decision_support.service import DecisionSupportService
from decision_support.supplier import score_suppliers
from decision_support.what_if import simulate

BASELINE = {"workspace": "ecommerce", "currency": "USD", "revenue": 1000.0,
            "volume": 100.0, "unit_price": 10.0, "unit_cost": 6.0,
            "operating_cost": 100.0, "inventory_units": 200.0,
            "lead_time_days": 10, "discount_pct": 0.0, "data_labels": ["REAL"]}

LOW_ITEM = {"item_id": "SKU-1", "workspace": "ecommerce", "current_stock": 10,
            "demand_forecast_daily": 5, "lead_time_days": 10, "safety_stock": 5,
            "unit_cost": 4, "currency": "USD", "is_synthetic": True}


# ─── Inventory optimization (T-175/T-176/T-177/T-178/T-188) ──────────────────

def test_replenishment_order_quantity_formula():
    a = assess_item(LOW_ITEM)
    # (5/day x 10d lead) - 10 stock + 5 safety = 45
    assert a["recommended_order_quantity"] == 45
    assert a["days_of_inventory"] == 2.0
    assert a["stockout_risk"] == "HIGH"  # DOI (2) < lead time (10)
    recs = replenishment_recommendations([LOW_ITEM])
    assert recs and recs[0]["estimated_impact"]["recommended_order_quantity"] == 45
    assert recs[0]["approval_required"] is True


def test_reorder_point_and_safety_stock_defaults():
    a = assess_item({"item_id": "X", "current_stock": 100, "avg_daily_demand": 2,
                     "lead_time_days": 10})
    assert a["safety_stock"] == 5.0          # 25% of lead-time demand
    assert a["reorder_point"] == 25.0        # 2x10 + 5
    assert a["below_reorder_point"] is False


def test_overstock_reduction_quantity():
    item = {"item_id": "SLOW", "workspace": "pharma", "current_stock": 300,
            "monthly_demand": 50, "lead_time_days": 7, "unit_cost": 2,
            "currency": "EUR", "is_synthetic": True}
    recs = overstock_recommendations([item])
    assert recs and recs[0]["estimated_impact"]["reduction_quantity"] == 150.0  # > 3x monthly (150)
    assert recs[0]["estimated_impact"]["capital_released"] == 300.0


def test_expiry_risk_prioritized_by_value_at_risk():
    ref = date(2026, 1, 1)
    batches = [
        {"batch_id": "B1", "atc_code": "N02BE", "expiry_date": ref + timedelta(days=30),
         "initial_quantity": 100},
        {"batch_id": "B2", "atc_code": "N02BE", "expiry_date": ref + timedelta(days=10),
         "initial_quantity": 10},
        {"batch_id": "B3", "atc_code": "R03", "expiry_date": ref + timedelta(days=90),
         "initial_quantity": 500},
    ]
    recs = expiry_risk_recommendations(batches, unit_costs={"N02BE": 2.0, "R03": 1.0},
                                       reference_date=ref)
    assert [r["entity"] for r in recs] == ["N02BE", "N02BE"]  # B3 outside 60d window
    assert recs[0]["estimated_impact"]["value_at_risk"] == 200.0  # 100 x 2.0 first
    assert recs[0]["risk_level"] == "MEDIUM" or recs[0]["risk_level"] == "HIGH"


def test_missing_demand_is_slow_moving_not_crash():
    a = assess_item({"item_id": "DEAD", "current_stock": 50, "unit_cost": 1})
    assert a["slow_moving"] is True and a["days_of_inventory"] is None
    assert expiry_risk_recommendations([], reference_date=date(2026, 1, 1)) == []


def test_invalid_inventory_inputs_rejected():
    with pytest.raises(ValueError):
        assess_item({"item_id": "BAD", "current_stock": -5, "avg_daily_demand": 1})


# ─── Supplier scoring ─────────────────────────────────────────────────────────

def _po(sid, expected, actual, status="delivered"):
    return {"supplier_id": sid, "expected_delivery": expected,
            "actual_delivery": actual, "status": status,
            "total_cost_brl": 100}


def test_supplier_scoring_and_ranking():
    pos = ([_po("GOOD", "2026-01-10", "2026-01-09")] * 9
           + [_po("GOOD", "2026-01-10", "2026-01-12")]
           + [_po("BAD", "2026-01-10", "2026-01-20")] * 5)
    sups = [{"supplier_id": "GOOD", "supplier_name": "GoodCo", "reliability_score": 0.9, "domain": "ecommerce"},
            {"supplier_id": "BAD", "supplier_name": "BadCo", "reliability_score": 0.3, "domain": "ecommerce"}]
    cards = score_suppliers(pos, sups)
    assert cards[0]["supplier_id"] == "GOOD"
    assert cards[0]["on_time_rate_pct"] == 90.0
    assert cards[1]["avg_delay_days"] == 10.0
    assert cards[1]["risk_level"] == "HIGH"


# ─── Profitability + customer targeting ───────────────────────────────────────

def test_profitability_ranking_bottom_quartile():
    records = [{"entity": f"C{i}", "revenue": 100, "cost": c, "currency": "USD"}
               for i, c in enumerate([10, 20, 30, 95], 1)]
    ranking = rank_profitability(records)
    assert ranking[0]["entity"] == "C1" and ranking[0]["gross_margin_pct"] == 90.0
    assert ranking[-1]["entity"] == "C4" and ranking[-1]["bottom_quartile"] is True


def test_customer_targeting_objectives_and_pharma_exclusion():
    summary = [{"segment": "Champions", "customer_count": 100, "pct_of_total": 50.0},
               {"segment": "At Risk", "customer_count": 40, "pct_of_total": 20.0}]
    out = customer_targeting("retention", segment_summary=summary)
    assert out["segments"][0]["segment"] == "Champions"
    assert out["recommendation"]["approval_required"] is True
    pharma = customer_targeting("retention", workspace="pharma", segment_summary=summary)
    assert pharma["segments"] == [] and "error" in pharma


# ─── What-if simulation (T-183/T-184/T-185/T-189) ─────────────────────────────

def test_price_increase_raises_revenue_and_margin():
    result = simulate(BASELINE, {"price_change_pct": 10})
    assert result["simulated"]["revenue"] == 1100.0
    assert result["simulated"]["margin_pct"] == pytest.approx(45.4545, abs=0.001)
    assert result["baseline"]["margin_pct"] == 40.0
    assert result["approval_required"] is True
    comp = {c["metric"]: c for c in result["comparison"]}
    assert comp["revenue"]["delta"] == 100.0 and comp["revenue"]["formula"]


def test_combined_scenario_demand_cost_and_lead_time():
    result = simulate(BASELINE, {"demand_change_pct": 20,
                                 "procurement_cost_change_pct": 10,
                                 "operating_cost_change_pct": -10,
                                 "inventory_change_pct": -50,
                                 "lead_time_change_days": 5})
    s = result["simulated"]
    assert s["volume"] == 120.0
    assert s["unit_cost"] == pytest.approx(6.6)
    assert s["operating_cost"] == 90.0
    assert s["lead_time_days"] == 15
    assert s["days_cover"] == pytest.approx(304.17, abs=0.01)  # 100 units / (120/365 per day)
    assert s["stockout_risk"] == "LOW"


def test_discount_scenario_reduces_effective_price():
    result = simulate({**BASELINE, "discount_pct": 10}, {"discount_change_pct": 10})
    assert result["simulated"]["effective_unit_price"] == 8.0
    assert result["simulated"]["discount_pct"] == 20.0


def test_invalid_scenario_inputs_rejected():
    with pytest.raises(ValueError):
        simulate(BASELINE, {"price_change_pct": -100})
    with pytest.raises(ValueError):
        simulate(BASELINE, {"nonsense_pct": 5})
    with pytest.raises(ValueError):
        simulate({**BASELINE, "volume": 0, "unit_price": 0, "revenue": 0}, {})


def test_simulation_does_not_mutate_baseline_or_data():
    baseline = copy.deepcopy(BASELINE)
    svc = DecisionSupportService(db_url=None)
    result = svc.simulate_workspace("ecommerce", {"price_change_pct": 10}, baseline=baseline)
    assert baseline == BASELINE
    assert result["persisted"] is False  # no DB configured -> nothing written anywhere
    assert len(svc.list_scenarios()) == 1


# ─── Prioritization + approval flags (T-190) ──────────────────────────────────

def test_prioritization_orders_high_risk_first_and_flags_approval():
    recs = prioritize_recommendations([
        {"category": "x", "risk_level": "LOW", "estimated_impact": {"revenue": 5}},
        {"category": "y", "risk_level": "HIGH", "estimated_impact": {"value_at_risk": 50}},
    ])
    assert recs[0]["category"] == "y" and recs[0]["priority"] == "HIGH"
    assert all(r["approval_required"] and r["requires_approval"] for r in recs)
    assert [r["priority_rank"] for r in recs] == [1, 2]


# ─── Real-loader smoke (small pharma workspace only) ──────────────────────────

def test_pharma_service_loaders_and_expiry():
    svc = DecisionSupportService()
    items = svc.load_inventory_items("pharma")
    assert items and all(i["workspace"] == "pharma" for i in items)
    out = svc.expiry_recommendations("pharma")
    assert out["approval_required"] is True
    assert all(r["approval_required"] for r in out["recommendations"])
    bad_ws = svc.expiry_recommendations("ecommerce")
    assert bad_ws["recommendations"] == [] and "error" in bad_ws
    with pytest.raises(ValueError):
        svc.baseline_for_workspace("both")  # BRL/EUR must not be mixed


# ─── Decision Agent integration (mocked LLM) ──────────────────────────────────

class FakeLLM:
    is_available = True

    def invoke_with_system(self, system, human):
        return "Order 45 units for SKU-1 today."


def test_decision_agent_uses_structured_recommendations():
    from agents.graph import GraphInvocationService, build_graph
    from agents.tools import decision_support_tool

    fake_svc = DecisionSupportService()

    def fake_business(ws, intent):
        return {"evidence": [{"source": "SKU-1 stock", "value": "10 units"}],
                "data_labels": ["REAL"]}

    def fake_opt(ws, q, intent):
        # Exercise the real tool wrapper with an injected fake service bundle.
        class _Svc:
            def recommendations_for_question(self, workspace, question, intent=None, limit=5):
                return {"workspace": workspace, "data_labels": ["SIMULATED"],
                        "evidence": [{"source": "SKU-1 days of inventory", "value": "2.0 days of inventory"}],
                        "recommendations": [{
                            "category": "inventory_replenishment", "entity": "SKU-1",
                            "workspace": workspace, "priority": "HIGH", "risk_level": "HIGH",
                            "problem": "SKU-1 has 2.0 days of inventory vs 10d lead time.",
                            "action": "Order 45 units.",
                            "evidence": [{"source": "SKU-1 stock", "value": "10 units"}],
                            "estimated_impact": {"recommended_order_quantity": 45},
                            "assumptions": [], "citations": [], "data_labels": ["SIMULATED"],
                            "approval_required": True, "requires_approval": True}]}
        return decision_support_tool(ws, q, intent, service=_Svc())

    def fake_sql(q, ws):
        return {"evidence": [{"source": "SKU-1 stock (SQL)", "value": "10 units"}],
                "data_labels": ["REAL"], "status": "success"}

    graph = build_graph(llm_client=FakeLLM(),
                        tools={"business": fake_business, "decision_support": fake_opt,
                               "sql": fake_sql})
    result = GraphInvocationService(graph=graph).ask(
        "Recommend a reorder for SKU-1", workspace="ecommerce")
    assert result["recommendations"]
    assert result["recommendations"][0]["category"] == "inventory_replenishment"
    assert result["recommendations"][0]["approval_required"] is True
    assert "decision_support_tool" in [c["tool"] for c in result["tool_calls"]]
