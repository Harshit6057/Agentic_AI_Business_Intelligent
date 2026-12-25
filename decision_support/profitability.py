"""
BizIntel AI — Revenue & Profitability Optimization (Phase 7, tasks T-179/T-180).

Pure functions over plain records:
  rank_profitability(records)  -> margin ranking, bottom-quartile flags
  customer_targeting(...)      -> segment(s) for retention/upsell/re-engagement
Loaders (service) build records from existing analytics/segmentation artifacts.
Margins use SIMULATED costs in this project and are labelled accordingly.
"""
from __future__ import annotations
import glob
import json
from pathlib import Path

from decision_support.models import make_recommendation

ROOT = Path(__file__).resolve().parent.parent

_OBJECTIVE_SEGMENTS = {
    "retention": ["Champions", "Loyal"],
    "upsell": ["Champions", "Potential Loyalist"],
    "re-engagement": ["At Risk", "Cannot Lose"],
    "reengagement": ["At Risk", "Cannot Lose"],
}


def rank_profitability(records: list[dict], workspace: str = "both") -> list[dict]:
    """Sort by gross margin % desc; flag bottom quartile (T-180)."""
    rows = []
    for r in records or []:
        revenue = float(r.get("revenue", 0) or 0)
        cost = float(r.get("cost", r.get("cogs", 0)) or 0)
        if revenue <= 0:
            continue
        margin = r.get("gross_margin_pct")
        margin = float(margin) if margin is not None else (revenue - cost) / revenue * 100.0
        rows.append({
            "entity": str(r.get("entity", r.get("category", r.get("product_id", "unknown")))),
            "workspace": r.get("workspace", workspace),
            "revenue": round(revenue, 4), "cost": round(cost, 4),
            "gross_profit": round(revenue - cost, 4),
            "gross_margin_pct": round(margin, 4),
            "units": r.get("units"),
            "currency": r.get("currency", ""),
            "data_labels": r.get("data_labels", ["SIMULATED"]),
        })
    rows.sort(key=lambda x: x["gross_margin_pct"], reverse=True)
    n = len(rows)
    for i, row in enumerate(rows):
        row["rank"] = i + 1
        row["bottom_quartile"] = i >= (3 * n) // 4 and n >= 4
    return rows


def profitability_recommendations(records: list[dict], workspace: str = "both",
                                  limit: int = 5) -> tuple[list[dict], list[dict]]:
    ranking = rank_profitability(records, workspace)
    recs: list[dict] = []
    if not ranking:
        return ranking, recs
    top, bottoms = ranking[0], [r for r in ranking if r["bottom_quartile"]]
    recs.append(make_recommendation(
        category="profitability_top_performer",
        problem=f"{top['entity']} leads profitability at {top['gross_margin_pct']}% gross margin.",
        action=f"Protect growth in {top['entity']}: ensure availability and consider assortment expansion.",
        evidence=[
            {"source": f"{top['entity']} gross margin", "value": f"{top['gross_margin_pct']}%"},
            {"source": f"{top['entity']} gross profit", "value": f"{top['gross_profit']} {top['currency']}".strip()},
        ],
        estimated_impact={"gross_margin_pct": top["gross_margin_pct"],
                          "gross_profit": top["gross_profit"], "currency": top["currency"]},
        risk_level="LOW", workspace=workspace, entity=top["entity"],
        assumptions=["Margins computed from the stated revenue/cost inputs (SIMULATED costs where labelled)."],
        limitations=["Pricing actions need demand-elasticity evidence not present in this dataset."],
        data_labels=top["data_labels"]))
    for b in bottoms[:limit]:
        recs.append(make_recommendation(
            category="profitability_review",
            problem=f"{b['entity']} is in the bottom margin quartile at {b['gross_margin_pct']}%.",
            action=(f"Review pricing, discount depth and cost for {b['entity']} before increasing volume; "
                    "test a price increase via what-if simulation."),
            evidence=[
                {"source": f"{b['entity']} gross margin", "value": f"{b['gross_margin_pct']}%"},
                {"source": f"{b['entity']} revenue", "value": f"{b['revenue']} {b['currency']}".strip()},
            ],
            estimated_impact={"gross_margin_pct": b["gross_margin_pct"],
                              "gross_profit": b["gross_profit"], "currency": b["currency"]},
            risk_level="MEDIUM", workspace=workspace, entity=b["entity"],
            assumptions=["Margins computed from the stated revenue/cost inputs (SIMULATED costs where labelled)."],
            limitations=["No elasticity data: price recommendations must be validated in what-if scenarios."],
            data_labels=b["data_labels"]))
    return ranking, recs


def load_segment_summary() -> list[dict]:
    """Rule-segment summary from the saved RFM/KMeans artifact (no re-run)."""
    files = sorted(glob.glob(str(ROOT / "ml" / "artifacts" / "ecommerce_rfm_kmeans_*_results.json")))
    if not files:
        return []
    with open(files[-1], encoding="utf-8") as f:
        data = json.load(f)
    return list(data.get("rule_segment_summary") or [])


def customer_targeting(objective: str = "retention", workspace: str = "ecommerce",
                       segment_summary: list[dict] | None = None) -> dict:
    """Top segment(s) for a campaign objective (T-179). Returns targeting + recommendation."""
    if workspace == "pharma":
        return {"objective": objective, "workspace": workspace, "segments": [],
                "recommendation": None,
                "error": "Pharma workspace has no customer identifiers; targeting not applicable."}
    objective = (objective or "retention").lower()
    wanted = _OBJECTIVE_SEGMENTS.get(objective, _OBJECTIVE_SEGMENTS["retention"])
    summary = segment_summary if segment_summary is not None else load_segment_summary()
    by_name = {str(s.get("segment")): s for s in summary}
    chosen = [by_name[w] for w in wanted if w in by_name] or summary[:2]
    rec = None
    if chosen:
        total = sum(float(s.get("customer_count", 0) or 0) for s in chosen)
        names = ", ".join(str(s.get("segment")) for s in chosen)
        rec = make_recommendation(
            category="customer_retention",
            problem=f"Campaign objective '{objective}' has no segment targeting applied yet.",
            action=f"Target {names} ({total:.0f} customers) with the {objective} campaign.",
            evidence=[{"source": f"Segment {s.get('segment')}",
                       "value": f"{s.get('customer_count')} customers ({s.get('pct_of_total')}%)"}
                      for s in chosen],
            estimated_impact={"customers_targeted": total},
            risk_level="LOW", workspace="ecommerce", entity=names,
            limitations=["Response rates are not in this dataset; impact is reach, not conversion."],
            data_labels=["REAL"])
    return {"objective": objective, "workspace": "ecommerce",
            "segments": chosen, "recommendation": rec}
