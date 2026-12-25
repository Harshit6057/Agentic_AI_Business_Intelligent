"""
BizIntel AI — Supplier & Procurement Optimization (Phase 7, task T-181).

Scorecard per supplier from purchase-order history:
  on_time_rate_pct  = POs delivered on/before expected date / total POs
  avg_delay_days    = mean max(0, actual - expected) over delivered POs
  po_completion_pct = delivered POs / total POs
  composite score   = 0.40*on_time + 0.25*completion + 0.20*(reliability*100)
                      + 0.15*lead_score,  lead_score = max(0, 100 - avg_delay*5)
All supplier/PO data in this project is the SIMULATED synthetic overlay and
is labelled as such. Weights are documented assumptions, not learned params.
"""
from __future__ import annotations
from collections import defaultdict
from datetime import date

from decision_support.models import make_recommendation

_WEIGHTS = {"on_time": 0.40, "completion": 0.25, "reliability": 0.20, "lead": 0.15}


def _to_date(value):
    if value is None:
        return None
    if isinstance(value, date):
        return value
    if hasattr(value, "date"):
        return value.date()
    try:
        from datetime import datetime
        return datetime.fromisoformat(str(value)[:19]).date()
    except ValueError:
        return None


def score_suppliers(purchase_orders: list[dict], suppliers: list[dict] | None = None,
                    workspace: str = "both") -> list[dict]:
    """Deterministic supplier scorecards ranked by composite score (desc)."""
    meta = {s.get("supplier_id"): s for s in (suppliers or []) if s.get("supplier_id")}
    agg: dict[str, dict] = {}
    for po in purchase_orders or []:
        sid = po.get("supplier_id", "unknown")
        a = agg.setdefault(sid, {"total": 0, "on_time": 0, "delivered": 0,
                                 "delay_sum": 0.0, "delay_n": 0, "spend": 0.0})
        a["total"] += 1
        expected, actual = _to_date(po.get("expected_delivery")), _to_date(po.get("actual_delivery"))
        if actual is not None:
            a["delivered"] += 1
            a["spend"] += float(po.get("total_cost", po.get("total_cost_brl", po.get("total_cost_eur", 0))) or 0)
            if expected is not None:
                delay = max(0, (actual - expected).days)
                a["delay_sum"] += delay
                a["delay_n"] += 1
                if delay == 0:
                    a["on_time"] += 1
            else:
                a["on_time"] += 1
    cards = []
    for sid, a in agg.items():
        on_time_pct = round(100.0 * a["on_time"] / a["total"], 2) if a["total"] else 0.0
        completion_pct = round(100.0 * a["delivered"] / a["total"], 2) if a["total"] else 0.0
        avg_delay = round(a["delay_sum"] / a["delay_n"], 2) if a["delay_n"] else 0.0
        reliability = float(meta.get(sid, {}).get("reliability_score", 0) or 0)
        lead_score = max(0.0, 100.0 - avg_delay * 5.0)
        score = (_WEIGHTS["on_time"] * on_time_pct + _WEIGHTS["completion"] * completion_pct
                 + _WEIGHTS["reliability"] * reliability * 100.0 + _WEIGHTS["lead"] * lead_score)
        cards.append({
            "supplier_id": sid,
            "supplier_name": meta.get(sid, {}).get("supplier_name", sid),
            "workspace": meta.get(sid, {}).get("domain", workspace),
            "total_purchase_orders": a["total"],
            "on_time_rate_pct": on_time_pct,
            "avg_delay_days": avg_delay,
            "po_completion_rate_pct": completion_pct,
            "reliability_score": reliability,
            "avg_lead_days": meta.get(sid, {}).get("avg_lead_days"),
            "total_spend": round(a["spend"], 2),
            "score_weights": dict(_WEIGHTS),
            "composite_score": round(score, 2),
            "risk_level": "HIGH" if score < 50 else "MEDIUM" if score < 75 else "LOW",
            "data_labels": ["SIMULATED"],
        })
    return sorted(cards, key=lambda c: c["composite_score"], reverse=True)


def supplier_recommendations(purchase_orders: list[dict], suppliers: list[dict] | None = None,
                             workspace: str = "both", limit: int = 5) -> tuple[list[dict], list[dict]]:
    """Scorecards + procurement recommendations (prefer top, review bottom, dual-source risk)."""
    cards = score_suppliers(purchase_orders, suppliers, workspace)
    recs: list[dict] = []
    if not cards:
        return cards, recs
    top, bottom = cards[0], cards[-1]
    recs.append(make_recommendation(
        category="supplier_ranking",
        problem=f"Supplier {top['supplier_name']} is the strongest performer (score {top['composite_score']}).",
        action=f"Prefer {top['supplier_name']} for scheduled replenishment orders, subject to price checks.",
        evidence=[
            {"source": f"{top['supplier_name']} on-time rate", "value": f"{top['on_time_rate_pct']}% on time"},
            {"source": f"{top['supplier_name']} score", "value": f"{top['composite_score']} composite score"},
            {"source": f"{top['supplier_name']} avg delay", "value": f"{top['avg_delay_days']} days avg delay"},
        ],
        estimated_impact={"composite_score": top["composite_score"],
                          "on_time_rate_pct": top["on_time_rate_pct"]},
        risk_level="LOW", workspace=workspace, entity=str(top["supplier_id"]),
        assumptions=[f"Score weights: {_WEIGHTS}."],
        limitations=["Supplier/PO data is the SIMULATED synthetic overlay."],
        data_labels=["SIMULATED"]))
    if bottom["supplier_id"] != top["supplier_id"] and bottom["risk_level"] in ("HIGH", "MEDIUM"):
        recs.append(make_recommendation(
            category="supplier_risk",
            problem=(f"{bottom['supplier_name']} scores {bottom['composite_score']} with "
                     f"{bottom['on_time_rate_pct']}% on-time and {bottom['avg_delay_days']}d avg delay."),
            action=(f"Review/qualify {bottom['supplier_name']}; dual-source critical items and "
                    "confirm lead times before the next purchase order."),
            evidence=[
                {"source": f"{bottom['supplier_name']} on-time rate", "value": f"{bottom['on_time_rate_pct']}% on time"},
                {"source": f"{bottom['supplier_name']} score", "value": f"{bottom['composite_score']} composite score"},
                {"source": f"{bottom['supplier_name']} completion", "value": f"{bottom['po_completion_rate_pct']}% PO completion"},
            ],
            estimated_impact={"composite_score": bottom["composite_score"],
                              "on_time_rate_pct": bottom["on_time_rate_pct"]},
            risk_level=bottom["risk_level"], workspace=workspace, entity=str(bottom["supplier_id"]),
            assumptions=[f"Score weights: {_WEIGHTS}."],
            limitations=["Supplier/PO data is the SIMULATED synthetic overlay."],
            data_labels=["SIMULATED"]))
    return cards, recs[:limit]
