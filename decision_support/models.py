"""
BizIntel AI — Decision Support recommendation schema (Phase 7).

Every recommendation carries the full evidence chain required by tasks
T-175/T-182 and the user spec: problem, evidence, action, estimated impact,
priority, risk, assumptions/limitations and policy citations. All outputs
are flagged ``approval_required=True`` — nothing here executes a
business-changing action.
"""
from __future__ import annotations
import math
import uuid

_RISK_SCORE = {"HIGH": 3, "MEDIUM": 2, "LOW": 1}
_DEFAULT_ASSUMPTIONS = [
    "Estimates are deterministic calculations on the stated inputs, not forecasts of guaranteed outcomes.",
    "Human approval is required before any ordering, pricing or supplier action.",
]


def _clean_number(value):
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return None
    return value


def make_recommendation(category: str, problem: str, action: str,
                        evidence: list[dict] | None = None,
                        estimated_impact: dict | None = None,
                        risk_level: str = "MEDIUM", workspace: str = "both",
                        entity: str = "", citations: list[str] | None = None,
                        assumptions: list[str] | None = None,
                        limitations: list[str] | None = None,
                        data_labels: list[str] | None = None) -> dict:
    return {
        "id": f"rec-{uuid.uuid4().hex[:10]}",
        "category": category,
        "workspace": workspace,
        "entity": entity,
        "problem": problem,
        "evidence": evidence or [],
        "action": action,
        "estimated_impact": estimated_impact or {},
        "risk_level": str(risk_level).upper() if risk_level else "MEDIUM",
        "assumptions": list(assumptions or _DEFAULT_ASSUMPTIONS),
        "limitations": limitations or [],
        "citations": citations or [],
        "data_labels": data_labels or ["SIMULATED"],
        # Priority is assigned by prioritize_recommendations(); placeholder until then.
        "priority": "MEDIUM",
        "priority_score": 0.0,
        "approval_required": True,
        "requires_approval": True,
        "status": "pending_approval",
    }


def _impact_magnitude(rec: dict) -> float:
    impact = rec.get("estimated_impact") or {}
    total = 0.0
    for key in ("estimated_saving", "value_at_risk", "reduction_quantity",
                "recommended_order_quantity", "gross_profit", "revenue"):
        v = impact.get(key)
        if isinstance(v, (int, float)) and not isinstance(v, bool):
            total += abs(float(v))
    return total


def prioritize_recommendations(recommendations: list[dict]) -> list[dict]:
    """Rank by risk level, then estimated monetary/quantity impact (deterministic)."""
    for rec in recommendations:
        score = _RISK_SCORE.get(str(rec.get("risk_level", "MEDIUM")).upper(), 2) * 1000.0 \
            + _impact_magnitude(rec)
        rec["priority_score"] = round(score, 2)
        rec["priority"] = "HIGH" if score >= 3000 else "MEDIUM" if score >= 2000 else "LOW"
        rec["approval_required"] = True
        rec["requires_approval"] = True
    ordered = sorted(recommendations, key=lambda r: r["priority_score"], reverse=True)
    for i, rec in enumerate(ordered, 1):
        rec["priority_rank"] = i
    return ordered


def validate_inputs(**checks) -> None:
    """Raise ValueError listing every invalid (negative/NaN) numeric input."""
    bad = []
    for name, value in checks.items():
        if value is None:
            continue
        try:
            v = float(value)
        except (TypeError, ValueError):
            bad.append(f"{name}={value!r} is not numeric")
            continue
        if math.isnan(v) or math.isinf(v):
            bad.append(f"{name}={value!r} is not finite")
        elif v < 0:
            bad.append(f"{name}={value} must be >= 0")
    if bad:
        raise ValueError("; ".join(bad))
