"""
BizIntel AI — Intelligent Inventory Optimization (Phase 7, tasks T-175..T-178).

Pure deterministic calculations over plain item records; data loading lives
in the service. Supports both workspaces through the same record shape:

    {item_id, workspace, current_stock, avg_daily_demand (or monthly_demand
     or demand_forecast_daily), reorder_point?, safety_stock?,
     lead_time_days?, unit_cost?, currency?}

Formulas (documented, no LLM):
  reorder_point       = avg_daily_demand x lead_time_days + safety_stock
  recommended_qty     = (demand_forecast_daily x lead_time_days) - current_stock + safety_stock
  days_of_inventory   = current_stock / avg_daily_demand
  stockout HIGH risk  = days_of_inventory < lead_time_days                      (T-176)
  overstock           = current_stock > 3 x monthly_demand                        (T-177)
  holding cost/year   = current_stock x unit_cost x holding_cost_rate (default 20%)
Safety stock defaults to 25% of lead-time demand when not supplied.
"""
from __future__ import annotations
import math
from datetime import date, timedelta

from decision_support.models import make_recommendation, validate_inputs

DEFAULT_LEAD_TIME_DAYS = 14
DEFAULT_HOLDING_COST_RATE = 0.20  # annual, assumption stated in every output
DEFAULT_EXPIRY_WINDOW_DAYS = 60


def _daily_demand(item: dict) -> float:
    for key in ("demand_forecast_daily", "avg_daily_demand"):
        if item.get(key) is not None:
            return float(item[key])
    if item.get("monthly_demand") is not None:
        return float(item["monthly_demand"]) / 30.0
    return 0.0


def assess_item(item: dict, lead_time_days: float | None = None,
                holding_cost_rate: float = DEFAULT_HOLDING_COST_RATE) -> dict:
    """Compute replenishment/stockout/overstock metrics for one item record."""
    stock = float(item.get("current_stock", item.get("on_hand", 0)) or 0)
    demand = _daily_demand(item)
    monthly = float(item["monthly_demand"]) if item.get("monthly_demand") is not None \
        else demand * 30.0
    lead = float(lead_time_days if lead_time_days is not None
                 else item.get("lead_time_days") or DEFAULT_LEAD_TIME_DAYS)
    safety = float(item["safety_stock"]) if item.get("safety_stock") is not None \
        else 0.25 * demand * lead
    unit_cost = float(item.get("unit_cost") or 0)
    validate_inputs(current_stock=stock, avg_daily_demand=demand,
                    lead_time_days=lead, safety_stock=safety, unit_cost=unit_cost)

    reorder_point = float(item["reorder_point"]) if item.get("reorder_point") is not None \
        else demand * lead + safety
    doi = stock / demand if demand > 0 else math.inf
    order_qty = max(0, math.ceil(demand * lead - stock + safety)) if demand > 0 else 0
    overstock_excess = max(0.0, stock - 3.0 * monthly) if monthly > 0 else 0.0
    inventory_value = stock * unit_cost
    holding_cost = inventory_value * holding_cost_rate
    low_stock = demand > 0 and stock <= reorder_point
    return {
        "item_id": str(item.get("item_id", item.get("product_id", item.get("atc_code", "unknown")))),
        "workspace": item.get("workspace", "both"),
        "current_stock": stock, "avg_daily_demand": round(demand, 6),
        "monthly_demand": round(monthly, 4), "lead_time_days": lead,
        "safety_stock": round(safety, 4), "reorder_point": round(reorder_point, 4),
        "days_of_inventory": None if math.isinf(doi) else round(doi, 2),
        "recommended_order_quantity": int(order_qty) if low_stock else 0,
        "below_reorder_point": bool(low_stock),
        "stockout_risk": "HIGH" if (demand > 0 and doi < lead) else
                          "MEDIUM" if low_stock else "LOW",
        "overstock": bool(monthly > 0 and stock > 3.0 * monthly),
        "overstock_excess_units": round(overstock_excess, 4),
        "slow_moving": bool(demand == 0 or doi > 365),
        "unit_cost": unit_cost, "currency": item.get("currency", ""),
        "inventory_value": round(inventory_value, 4),
        "annual_holding_cost": round(holding_cost, 4),
        "holding_cost_rate": holding_cost_rate,
        "potential_holding_saving": round(overstock_excess * unit_cost * holding_cost_rate, 4),
    }


def replenishment_recommendations(items: list[dict], limit: int = 10,
                                  holding_cost_rate: float = DEFAULT_HOLDING_COST_RATE,
                                  **kwargs) -> list[dict]:
    """Ranked replenishment + stockout recommendations (T-175/T-176)."""
    recs: list[dict] = []
    for item in items or []:
        a = assess_item(item, holding_cost_rate=holding_cost_rate, **kwargs)
        ws, cur = a["workspace"], a["currency"]
        if a["below_reorder_point"] or a["stockout_risk"] == "HIGH":
            evidence = [
                {"source": f"{a['item_id']} days of inventory", "value": f"{a['days_of_inventory']} days of inventory"},
                {"source": f"{a['item_id']} reorder point", "value": f"{a['reorder_point']} units"},
                {"source": f"{a['item_id']} current stock", "value": f"{a['current_stock']} units"},
                {"source": f"{a['item_id']} avg daily demand", "value": f"{a['avg_daily_demand']} units/day"},
            ]
            recs.append(make_recommendation(
                category="inventory_replenishment",
                problem=(f"{a['item_id']} is at/below reorder point with "
                         f"{a['days_of_inventory']} days of inventory vs {a['lead_time_days']}d lead time."),
                action=(f"Order {a['recommended_order_quantity']} units "
                        f"(demand x lead time - stock + safety stock {a['safety_stock']})."),
                evidence=evidence,
                estimated_impact={"recommended_order_quantity": a["recommended_order_quantity"],
                                  "estimated_order_cost": round(a["recommended_order_quantity"] * a["unit_cost"], 4),
                                  "currency": cur,
                                  "days_of_inventory": a["days_of_inventory"]},
                risk_level=a["stockout_risk"], workspace=ws, entity=a["item_id"],
                limitations=["Order quantity assumes constant demand at the stated average daily rate."],
                data_labels=["SIMULATED"] if item.get("is_synthetic") else ["REAL", "PREDICTED"],
            ))
    recs.sort(key=lambda r: r["estimated_impact"].get("days_of_inventory") or 0)
    return recs[:limit]


def overstock_recommendations(items: list[dict], limit: int = 10,
                              holding_cost_rate: float = DEFAULT_HOLDING_COST_RATE,
                              **kwargs) -> list[dict]:
    """Overstock / slow-moving reduction recommendations (T-177)."""
    recs: list[dict] = []
    for item in items or []:
        a = assess_item(item, holding_cost_rate=holding_cost_rate, **kwargs)
        ws, cur = a["workspace"], a["currency"]
        if a["overstock"] or a["slow_moving"]:
            kind = "overstock" if a["overstock"] else "slow_moving"
            target = round(3.0 * a["monthly_demand"], 4)
            evidence = [
                {"source": f"{a['item_id']} current stock", "value": f"{a['current_stock']} units"},
                {"source": f"{a['item_id']} monthly demand", "value": f"{a['monthly_demand']} units/month"},
                {"source": f"{a['item_id']} days of inventory", "value": f"{a['days_of_inventory']} days of inventory"},
            ]
            recs.append(make_recommendation(
                category=f"inventory_{kind}",
                problem=(f"{a['item_id']} holds {a['current_stock']} units against "
                         f"{a['monthly_demand']} units/month demand (target max {target})."),
                action=(f"Reduce/pause replenishment by {a['overstock_excess_units']} units; "
                        f"review {a['item_id']} for promotion, transfer or clearance."),
                evidence=evidence,
                estimated_impact={"reduction_quantity": a["overstock_excess_units"],
                                  "capital_released": round(a["overstock_excess_units"] * a["unit_cost"], 4),
                                  "estimated_saving": a["potential_holding_saving"],
                                  "currency": cur,
                                  "annual_holding_cost": a["annual_holding_cost"]},
                risk_level="MEDIUM" if a["overstock"] else "LOW",
                workspace=ws, entity=a["item_id"],
                assumptions=[f"Holding cost rate {holding_cost_rate:.0%} of inventory value per year."],
                limitations=["Savings are estimates on synthetic overlay data where labelled SIMULATED."],
                data_labels=["SIMULATED"] if item.get("is_synthetic") else ["REAL"],
            ))
    return recs[:limit]


def expiry_risk_recommendations(batches: list[dict], unit_costs: dict | None = None,
                                reference_date: date | str | None = None,
                                window_days: int = DEFAULT_EXPIRY_WINDOW_DAYS,
                                limit: int = 10) -> list[dict]:
    """Pharma batches expiring within ``window_days`` (default 60, T-178), by value at risk."""
    unit_costs = unit_costs or {}
    parsed = []
    for b in batches or []:
        exp = b.get("expiry_date")
        if exp is None:
            continue
        if isinstance(exp, str):
            exp = date.fromisoformat(exp[:10])
        elif hasattr(exp, "date"):
            exp = exp.date()
        qty = float(b.get("initial_quantity", b.get("quantity", 0)) or 0)
        validate_inputs(quantity=qty)
        parsed.append({**b, "expiry_date": exp, "quantity": qty})
    if not parsed:
        return []
    ref = reference_date
    if ref is None:
        ref = min(b["expiry_date"] for b in parsed)
    elif isinstance(ref, str):
        ref = date.fromisoformat(ref[:10])
    elif hasattr(ref, "date"):
        ref = ref.date()

    recs: list[dict] = []
    for b in parsed:
        days = (b["expiry_date"] - ref).days
        if days < 0 or days > window_days or b["quantity"] <= 0:
            continue
        cost = float(unit_costs.get(b.get("atc_code"), 0) or 0)
        value = round(b["quantity"] * cost, 4)
        entity = str(b.get("atc_code", "unknown"))
        recs.append(make_recommendation(
            category="pharma_expiry_risk",
            problem=f"Batch {b.get('batch_id', '')} of {entity} expires in {days} days with {b['quantity']} units.",
            action=("Apply FEFO dispensing, prioritise this batch in sales/dispensing, "
                    "and contact the supplier about return/credit before expiry."),
            evidence=[
                {"source": f"{entity} batch expiry", "value": f"{days} days to expiry"},
                {"source": f"{entity} batch quantity", "value": f"{b['quantity']} units"},
                {"source": f"{entity} value at risk", "value": f"{value} EUR at risk"},
            ],
            estimated_impact={"value_at_risk": value, "quantity": b["quantity"],
                              "days_to_expiry": days, "currency": "EUR"},
            risk_level="HIGH" if days <= 30 else "MEDIUM",
            workspace="pharma", entity=entity,
            limitations=["Expiry mitigation value depends on dispensing/sales velocity before the expiry date."],
            data_labels=["SIMULATED"],
        ))
    recs.sort(key=lambda r: r["estimated_impact"]["value_at_risk"], reverse=True)
    return recs[:limit]
