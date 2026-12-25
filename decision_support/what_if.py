"""
BizIntel AI — What-If Scenario Simulation Engine (Phase 7, tasks T-183..T-185).

Deterministic, side-by-side baseline vs simulated calculations. Nothing
here writes to any business table; outputs are estimates under explicitly
stated assumptions, never guaranteed results.

Baseline input (plain dict):
    {revenue, volume, unit_price, unit_cost, operating_cost,
     inventory_units, lead_time_days, discount_pct, holding_cost_rate,
     workspace, currency, data_labels}
Scenario parameters (all optional, percentages are % changes unless noted):
    price_change_pct, discount_change_pct (percentage points added to the
    baseline discount %, clipped to [0, 100]), demand_change_pct,
    procurement_cost_change_pct, inventory_change_pct,
    operating_cost_change_pct (negative = cost reduction),
    lead_time_change_days

Formulas:
    simulated_volume      = baseline_volume x (1 + demand_change_pct/100)
    effective_price       = unit_price x (1 + price_change_pct/100)
                            x (1 - simulated_discount_pct/100)
    revenue               = effective_price x simulated_volume
    procurement_unit_cost = unit_cost x (1 + procurement_cost_change_pct/100)
    gross_profit          = revenue - procurement_unit_cost x simulated_volume
    margin_pct            = gross_profit / revenue x 100
    operating_cost        = baseline_operating_cost x (1 + operating_cost_change_pct/100)
    net_profit            = gross_profit - operating_cost
    inventory_units       = baseline_inventory x (1 + inventory_change_pct/100)
    holding_cost          = inventory_units x procurement_unit_cost x holding_rate / 52
                            (weekly holding cost over a 52-week horizon is
                             reported simply as inventory_value x rate x
                             (52/52); see assumption note in output)
    days_cover            = inventory_units / (simulated_volume / 365)
    stockout_risk         = HIGH if days_cover < simulated_lead_time else
                            MEDIUM if days_cover < 2 x lead else LOW
"""
from __future__ import annotations
from decision_support.models import make_recommendation, validate_inputs

PARAM_KEYS = ("price_change_pct", "discount_change_pct", "demand_change_pct",
              "procurement_cost_change_pct", "inventory_change_pct",
              "operating_cost_change_pct", "lead_time_change_days")

FORMULAS = {
    "volume": "baseline_volume x (1 + demand_change_pct/100)",
    "revenue": "unit_price x (1+price_change_pct/100) x (1-sim_discount_pct/100) x simulated_volume",
    "gross_profit": "revenue - unit_cost x (1+procurement_cost_change_pct/100) x simulated_volume",
    "margin_pct": "gross_profit / revenue x 100",
    "operating_cost": "baseline_operating_cost x (1 + operating_cost_change_pct/100)",
    "net_profit": "gross_profit - operating_cost",
    "inventory_value": "simulated_inventory_units x simulated_unit_cost",
    "holding_cost": "inventory_value x holding_cost_rate (annual)",
    "days_cover": "simulated_inventory_units / (simulated_volume / 365)",
}


def _pct_change(base: float, sim: float) -> float | None:
    if base == 0:
        return None
    return round((sim - base) / abs(base) * 100.0, 4)


def simulate(baseline: dict, params: dict | None = None) -> dict:
    """Run one deterministic what-if scenario. Raises ValueError on invalid inputs."""
    params = params or {}
    unknown = set(params) - set(PARAM_KEYS)
    if unknown:
        raise ValueError(f"Unknown scenario parameters: {sorted(unknown)}")
    validate_inputs(
        revenue=baseline.get("revenue"), volume=baseline.get("volume"),
        unit_price=baseline.get("unit_price"), unit_cost=baseline.get("unit_cost"),
        operating_cost=baseline.get("operating_cost", 0),
        inventory_units=baseline.get("inventory_units", 0),
        discount_pct=baseline.get("discount_pct", 0))
    revenue0 = float(baseline.get("revenue") or 0)
    volume0 = float(baseline.get("volume") or 0)
    price0 = float(baseline.get("unit_price") or (revenue0 / volume0 if volume0 else 0))
    if price0 <= 0:
        raise ValueError("unit_price must be > 0 (or provide revenue and volume > 0)")
    cost0 = float(baseline.get("unit_cost") or 0)
    op0 = float(baseline.get("operating_cost", 0) or 0)
    inv0 = float(baseline.get("inventory_units", 0) or 0)
    disc0 = float(baseline.get("discount_pct", 0) or 0)
    lead0 = float(baseline.get("lead_time_days", 14) or 14)
    holding_rate = float(baseline.get("holding_cost_rate", 0.20))

    p = {k: float(params.get(k, 0) or 0) for k in PARAM_KEYS}
    for k in ("price_change_pct", "demand_change_pct",
              "procurement_cost_change_pct", "inventory_change_pct",
              "operating_cost_change_pct"):
        if p[k] <= -100:
            raise ValueError(f"{k} must be > -100 (got {p[k]}); a -100% or worse change is not meaningful")
    if disc0 < 0 or disc0 > 100:
        raise ValueError(f"discount_pct must be within [0, 100] (got {disc0})")
    sim_discount = min(100.0, max(0.0, disc0 + p["discount_change_pct"]))
    sim_lead = lead0 + p["lead_time_change_days"]
    if sim_lead < 0:
        raise ValueError("lead_time_days + lead_time_change_days must be >= 0")

    def metrics(volume, price, cost, op, inv, lead, discount):
        eff_price = price * (1 - discount / 100.0)
        rev = eff_price * volume
        gross = rev - cost * volume
        inv_value = inv * cost
        daily = volume / 365.0
        cover = inv / daily if daily > 0 else None
        return {
            "volume": round(volume, 4),
            "unit_price": round(price, 6), "effective_unit_price": round(eff_price, 6),
            "discount_pct": round(discount, 4),
            "unit_cost": round(cost, 6),
            "revenue": round(rev, 4),
            "gross_profit": round(gross, 4),
            "margin_pct": round(gross / rev * 100.0, 4) if rev else 0.0,
            "operating_cost": round(op, 4),
            "net_profit": round(gross - op, 4),
            "inventory_units": round(inv, 4),
            "inventory_value": round(inv_value, 4),
            "holding_cost": round(inv_value * holding_rate, 4),
            "lead_time_days": round(lead, 4),
            "days_cover": None if cover is None else round(cover, 4),
            "stockout_risk": "HIGH" if (cover is not None and cover < lead) else
                             "MEDIUM" if (cover is not None and cover < 2 * lead) else "LOW",
        }

    base = metrics(volume0, price0, cost0, op0, inv0, lead0, disc0)
    sim = metrics(
        volume=volume0 * (1 + p["demand_change_pct"] / 100.0),
        price=price0 * (1 + p["price_change_pct"] / 100.0),
        cost=cost0 * (1 + p["procurement_cost_change_pct"] / 100.0),
        op=op0 * (1 + p["operating_cost_change_pct"] / 100.0),
        inv=inv0 * (1 + p["inventory_change_pct"] / 100.0),
        lead=sim_lead, discount=sim_discount)

    comparison = []
    for key in ("volume", "revenue", "gross_profit", "margin_pct", "operating_cost",
                "net_profit", "inventory_units", "inventory_value", "holding_cost",
                "days_cover"):
        b, s = base[key], sim[key]
        comparison.append({
            "metric": key, "baseline": b, "simulated": s,
            "delta": None if (b is None or s is None) else round(s - b, 4),
            "pct_change": _pct_change(b, s) if (b is not None and s is not None) else None,
            "formula": FORMULAS.get(key, ""),
        })
    assumptions = [
        "Volume responds to demand_change_pct independently of price (no elasticity model in this dataset).",
        f"Holding cost rate {holding_rate:.0%} of inventory value per year applied to both scenarios.",
        "Discount change is in percentage points on top of the baseline discount, clipped to [0, 100].",
        "Baseline figures are taken as given; simulated outcomes are estimates, not guaranteed results.",
    ]
    return {
        "workspace": baseline.get("workspace", "both"),
        "currency": baseline.get("currency", ""),
        "parameters": p,
        "baseline": base, "simulated": sim, "comparison": comparison,
        "formulas": dict(FORMULAS), "assumptions": assumptions,
        "data_labels": baseline.get("data_labels", ["SIMULATED"]),
        "disclaimer": "Simulated scenario estimate under the stated assumptions; not a guaranteed outcome.",
        "approval_required": True, "requires_approval": True,
    }


def scenario_recommendation(result: dict) -> dict:
    """Wrap a simulation result as an approval-gated recommendation record."""
    sim, base = result["simulated"], result["baseline"]
    return make_recommendation(
        category="what_if_scenario",
        problem=(f"Simulated net profit {sim['net_profit']} vs baseline {base['net_profit']} "
                 f"({result['currency']}) under the stated scenario parameters."),
        action="Review the scenario with stakeholders; approve before applying any parameter change.",
        evidence=[{"source": f"Simulated {c['metric']}",
                   "value": f"{c['simulated']} (baseline {c['baseline']})"}
                  for c in result["comparison"][:4]],
        estimated_impact={"revenue": sim["revenue"], "gross_profit": sim["gross_profit"],
                          "net_profit": sim["net_profit"], "currency": result["currency"]},
        risk_level=sim["stockout_risk"], workspace=result["workspace"],
        assumptions=result["assumptions"],
        limitations=[result["disclaimer"]],
        data_labels=result.get("data_labels", ["SIMULATED"]))
