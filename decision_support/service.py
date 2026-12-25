"""
BizIntel AI — Decision Support Service (Phase 7).

Reusable service layer for the future Phase-8 API/frontend: inventory
optimization, supplier scorecards, profitability ranking, customer
targeting, expiry risk, prioritized recommendation bundles and the
what-if simulator. All calculations delegate to the deterministic engines
in this package; loaders reuse existing analytics loaders and saved ML
artifacts. Simulation persistence to ``system.simulation_log`` is
best-effort (no-op without DATABASE_URL) and never writes business data.
"""
from __future__ import annotations
import os
import sys
import uuid
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from decision_support.inventory import (  # noqa: E402
    expiry_risk_recommendations, overstock_recommendations, replenishment_recommendations)
from decision_support.models import prioritize_recommendations  # noqa: E402
from decision_support.profitability import (  # noqa: E402
    customer_targeting, profitability_recommendations, rank_profitability)
from decision_support.supplier import supplier_recommendations  # noqa: E402
from decision_support.what_if import scenario_recommendation, simulate  # noqa: E402


def _normalize(workspace: str) -> str:
    ws = str(workspace or "both").strip().lower()
    return {"olist": "ecommerce", "ecommerce": "ecommerce",
            "pharma": "pharma", "both": "both"}.get(ws, "both")


class DecisionSupportService:
    def __init__(self, db_url: Optional[str] = None):
        self.db_url = db_url or os.getenv("DATABASE_URL") or None
        self._scenarios: dict[str, dict] = {}
        self._scenario_order: list[str] = []

    # ── data loading (existing loaders/artifacts only) ────────────────────
    def load_inventory_items(self, workspace: str) -> list[dict]:
        ws = _normalize(workspace)
        items: list[dict] = []
        if ws in ("ecommerce", "both"):
            from analytics.eda.descriptive import load_synthetic_olist
            syn = load_synthetic_olist()
            inv = syn["inventory"].copy()
            lead_map = {s["supplier_id"]: float(s.get("avg_lead_days") or 14)
                        for _, s in syn["suppliers"].iterrows()}
            prod_lead = {}
            for pid, sid in zip(syn["costs"]["product_id"], syn["costs"]["supplier_id"]):
                prod_lead.setdefault(pid, lead_map.get(sid, 14))
            for pid, g in inv.groupby("product_id"):
                last = g.sort_values("snapshot_date").iloc[-1]
                items.append({
                    "item_id": str(pid), "workspace": "ecommerce",
                    "current_stock": float(last["closing_stock"]),
                    "avg_daily_demand": float(g["units_sold"].mean()),
                    "reorder_point": float(last["reorder_point"]),
                    "safety_stock": float(last["safety_stock"]),
                    "lead_time_days": float(prod_lead.get(pid, 14)),
                    "unit_cost": float(last["unit_cost_brl"]), "currency": "BRL",
                    "is_synthetic": True,
                })
        if ws in ("pharma", "both"):
            from analytics.eda.descriptive import load_synthetic_pharma
            syn = load_synthetic_pharma()
            pricing = {r["atc_code"]: r for _, r in syn["pricing"].iterrows()}
            avg_lead = float(syn["suppliers"]["avg_lead_days"].mean()) if len(syn["suppliers"]) else 14
            forecast_avg = {}
            try:
                from ml.forecasting.predictor import get_forecast
                for code in pricing:
                    fc = get_forecast("pharma", code, horizon=30)
                    if fc and fc.get("values"):
                        forecast_avg[code] = sum(fc["values"]) / len(fc["values"])
            except Exception:
                forecast_avg = {}
            for code, g in syn["inventory"].groupby("atc_code"):
                last = g.sort_values("inventory_date").iloc[-1]
                row = {
                    "item_id": str(code), "workspace": "pharma",
                    "current_stock": float(last["closing_stock"]),
                    "avg_daily_demand": float(g["observed_sales"].mean()),
                    "reorder_point": float(last["reorder_point"]),
                    "safety_stock": float(last["safety_stock"]),
                    "lead_time_days": avg_lead,
                    "unit_cost": float(pricing.get(code, {}).get("unit_cost_eur", last["unit_cost_eur"])),
                    "currency": "EUR", "is_synthetic": True,
                }
                if code in forecast_avg:
                    row["demand_forecast_daily"] = float(forecast_avg[code])
                items.append(row)
        return items

    def load_supplier_inputs(self, workspace: str) -> tuple[list, list]:
        ws = _normalize(workspace)
        pos, suppliers = [], []
        if ws in ("ecommerce", "both"):
            from analytics.eda.descriptive import load_synthetic_olist
            syn = load_synthetic_olist()
            pos += syn["po"].to_dict("records")
            suppliers += syn["suppliers"].to_dict("records")
        if ws in ("pharma", "both"):
            from analytics.eda.descriptive import load_synthetic_pharma
            syn = load_synthetic_pharma()
            pos += syn["po"].to_dict("records")
            suppliers += syn["suppliers"].to_dict("records")
        return pos, suppliers

    def load_profitability_records(self, workspace: str) -> list[dict]:
        ws = _normalize(workspace)
        records: list[dict] = []
        if ws == "pharma":
            from analytics.eda.descriptive import load_synthetic_pharma, load_pharma
            syn = load_synthetic_pharma()
            units = syn["inventory"].groupby("atc_code")["observed_sales"].sum()
            for _, r in syn["pricing"].iterrows():
                u = float(units.get(r["atc_code"], 0) or 0)
                records.append({
                    "entity": str(r["atc_code"]), "workspace": "pharma",
                    "revenue": u * float(r["unit_price_eur"]),
                    "cost": u * float(r["unit_cost_eur"]),
                    "units": u, "currency": "EUR", "data_labels": ["SIMULATED"],
                })
            return records
        # ecommerce (and both -> ecommerce categories; pharma appended when both)
        from analytics.eda.descriptive import load_olist, load_synthetic_olist
        olist, syn = load_olist(), load_synthetic_olist()
        cat_map = dict(zip(olist["cat_trans"]["product_category_name"],
                           olist["cat_trans"]["product_category_name_english"]))
        items = olist["items"].copy()
        items = items.merge(olist["products"][["product_id", "product_category_name"]],
                            on="product_id", how="left")
        items["category_en"] = items["product_category_name"].map(cat_map).fillna("unknown")
        cost_map = dict(zip(syn["costs"]["product_id"], syn["costs"]["unit_cost_brl"]))
        items["unit_cost"] = items["product_id"].map(cost_map)
        items = items.dropna(subset=["unit_cost"])
        grp = items.groupby("category_en").agg(revenue=("price", "sum"),
                                                cost=("unit_cost", "sum"), units=("price", "count"))
        for cat, r in grp.iterrows():
            records.append({"entity": str(cat), "workspace": "ecommerce",
                            "revenue": float(r["revenue"]), "cost": float(r["cost"]),
                            "units": int(r["units"]), "currency": "BRL",
                            "data_labels": ["SIMULATED"]})
        if ws == "both":
            records += self.load_profitability_records("pharma")
        return records

    def baseline_for_workspace(self, workspace: str) -> dict:
        ws = _normalize(workspace)
        if ws == "both":
            raise ValueError("What-if baseline needs a single workspace ('ecommerce' or 'pharma'); BRL/EUR must not be mixed.")
        if ws == "pharma":
            records = self.load_profitability_records("pharma")
            revenue = sum(r["revenue"] for r in records)
            units = sum(r["units"] for r in records)
            items = self.load_inventory_items("pharma")
            return {
                "workspace": "pharma", "currency": "EUR",
                "revenue": revenue, "volume": units,
                "unit_price": revenue / units if units else 0,
                "unit_cost": (sum(r["cost"] for r in records) / units if units else 0),
                "operating_cost": 0.0, "discount_pct": 0.0,
                "inventory_units": sum(i["current_stock"] for i in items),
                "lead_time_days": items[0]["lead_time_days"] if items else 14,
                "data_labels": ["SIMULATED"],
            }
        from analytics.eda.descriptive import load_olist, load_synthetic_olist
        from analytics.kpis.sales_kpis import compute_sales_kpis
        olist, syn = load_olist(), load_synthetic_olist()
        kpis = compute_sales_kpis(olist["orders"], olist["items"], olist["payments"],
                                  olist["products"], olist["cat_trans"],
                                  costs_df=syn["costs"], discounts_df=syn["discounts"])
        sim = kpis["simulated_profitability"]
        volume = float(kpis["total_item_count"] or 0)
        net_rev = float(sim.get("net_revenue_brl") or kpis["total_gmv_brl"])
        cogs = float(sim.get("cogs_brl") or 0)
        items = self.load_inventory_items("ecommerce")
        return {
            "workspace": "ecommerce", "currency": "BRL",
            "revenue": net_rev, "volume": volume,
            "unit_price": net_rev / volume if volume else 0,
            "unit_cost": cogs / volume if volume else 0,
            "operating_cost": 0.0,
            "discount_pct": float(sim.get("avg_discount_pct") or 0)
            if isinstance(sim.get("avg_discount_pct"), (int, float)) else 0.0,
            "inventory_units": sum(i["current_stock"] for i in items),
            "lead_time_days": float(syn["suppliers"]["avg_lead_days"].mean()),
            "data_labels": ["REAL", "SIMULATED"],
        }

    # ── recommendation bundles ────────────────────────────────────────────
    def inventory_recommendations(self, workspace: str = "both", limit: int = 10,
                                  items: list[dict] | None = None) -> dict:
        ws = _normalize(workspace)
        rows = items if items is not None else self.load_inventory_items(ws)
        recs = prioritize_recommendations(
            replenishment_recommendations(rows, limit=limit)
            + overstock_recommendations(rows, limit=limit))
        return {"workspace": ws, "recommendations": recs,
                "approval_required": True, "requires_approval": True}

    def expiry_recommendations(self, workspace: str = "pharma", limit: int = 10) -> dict:
        ws = _normalize(workspace)
        if ws != "pharma":
            return {"workspace": ws, "recommendations": [], "approval_required": True,
                    "requires_approval": True,
                    "error": "Expiry-risk batches exist only in the pharma workspace."}
        from analytics.eda.descriptive import load_synthetic_pharma
        syn = load_synthetic_pharma()
        unit_costs = dict(zip(syn["pricing"]["atc_code"], syn["pricing"]["unit_cost_eur"]))
        ref = syn["inventory"]["inventory_date"].max()
        recs = expiry_risk_recommendations(
            syn["batches"].to_dict("records"), unit_costs=unit_costs,
            reference_date=str(ref)[:10], limit=limit)
        return {"workspace": ws, "recommendations": prioritize_recommendations(recs),
                "approval_required": True, "requires_approval": True}

    def supplier_scorecard(self, workspace: str = "both", purchase_orders=None,
                           suppliers=None) -> dict:
        ws = _normalize(workspace)
        pos, sups = (purchase_orders, suppliers) if purchase_orders is not None \
            else self.load_supplier_inputs(ws)
        cards, recs = supplier_recommendations(pos, sups, workspace=ws)
        return {"workspace": ws, "scorecard": cards,
                "recommendations": prioritize_recommendations(recs),
                "approval_required": True, "requires_approval": True}

    def profitability(self, workspace: str = "both", records: list[dict] | None = None) -> dict:
        ws = _normalize(workspace)
        rows = records if records is not None else self.load_profitability_records(ws)
        ranking, recs = profitability_recommendations(rows, workspace=ws)
        return {"workspace": ws, "ranking": ranking,
                "recommendations": prioritize_recommendations(recs),
                "approval_required": True, "requires_approval": True}

    def recommendations_for_question(self, workspace: str = "both", question: str = "",
                                     intent: dict | None = None, limit: int = 5) -> dict:
        """Aggregate the sections relevant to a question (used by the Decision Agent)."""
        ws = _normalize(workspace)
        q = (question or "").lower()
        intent = intent or {}
        wants = {
            "inventory": bool(intent.get("inventory") or any(w in q for w in
                            ("inventory", "stock", "reorder", "stockout", "overstock", "expiry", "expire"))),
            "supplier": bool(intent.get("supplier") or any(w in q for w in
                             ("supplier", "procurement", "purchase order", "vendor"))),
            "profitability": bool(intent.get("profitability") or intent.get("sales") or any(w in q for w in
                                  ("profit", "margin", "pricing", "price", "discount", "revenue", "category", "categor"))),
            "customer": bool(intent.get("customer") or any(w in q for w in
                              ("customer", "retention", "segment", "upsell", "churn", "campaign"))),
        }
        if not any(wants.values()):
            wants["inventory"] = wants["profitability"] = True
        recs: list[dict] = []
        sections: dict = {}
        if wants["inventory"]:
            out = self.inventory_recommendations(ws, limit=limit)
            recs += out["recommendations"]; sections["inventory"] = out
            if ws in ("pharma", "both"):
                exp = self.expiry_recommendations("pharma", limit=limit)
                recs += exp["recommendations"]; sections["expiry"] = exp
        if wants["supplier"]:
            out = self.supplier_scorecard(ws)
            recs += out["recommendations"]; sections["supplier"] = out
        if wants["profitability"]:
            out = self.profitability(ws)
            recs += out["recommendations"]; sections["profitability"] = out
        if wants["customer"] and ws != "pharma":
            objective = "re-engagement" if any(w in q for w in ("re-engage", "reengage", "win back", "lost")) \
                else "upsell" if "upsell" in q else "retention"
            tgt = customer_targeting(objective, workspace=ws)
            sections["customer_targeting"] = tgt
            if tgt.get("recommendation"):
                recs.append(tgt["recommendation"])
        recs = prioritize_recommendations(recs)[:limit]
        evidence = []
        for r in recs:
            for e in r.get("evidence") or []:
                evidence.append({"source": e["source"], "value": e["value"]})
        labels = sorted({lab for r in recs for lab in r.get("data_labels", [])})
        return {"workspace": ws, "recommendations": recs, "evidence": evidence,
                "data_labels": labels, "sections": {k: ("error" in v or "recommendations" in v)
                                                    for k, v in sections.items()},
                "approval_required": True, "requires_approval": True}

    # ── what-if simulation ────────────────────────────────────────────────
    def simulate_workspace(self, workspace: str, params: dict | None = None,
                           baseline: dict | None = None) -> dict:
        base = baseline if baseline is not None else self.baseline_for_workspace(workspace)
        result = simulate(base, params)
        result["scenario_id"] = f"sim-{uuid.uuid4().hex[:12]}"
        result["recommendation"] = scenario_recommendation(result)
        result["approval_required"] = True
        self._scenarios[result["scenario_id"]] = result
        self._scenario_order.append(result["scenario_id"])
        result["persisted"] = self._persist(result)
        return result

    def list_scenarios(self) -> list[dict]:
        return [self._scenarios[i] for i in self._scenario_order]

    def _persist(self, result: dict) -> bool:
        if not self.db_url:
            return False
        try:
            from sqlalchemy import create_engine
            from backend.database.models import SimulationLog
            engine = create_engine(self.db_url)
            with engine.begin() as conn:
                conn.execute(SimulationLog.__table__.insert(), {
                    "workspace": result["workspace"], "parameters": result["parameters"],
                    "baseline": result["baseline"], "simulated": result["simulated"]})
            return True
        except Exception:
            return False


_service: DecisionSupportService | None = None


def get_decision_support_service(db_url: Optional[str] = None) -> DecisionSupportService:
    global _service
    if _service is None or db_url:
        _service = DecisionSupportService(db_url=db_url)
    return _service
