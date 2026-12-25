"""
BizIntel AI — Agent Tools

Thin wrappers that expose existing Phase 2–5 services (analytics KPIs,
Text-to-SQL + SQL guard, saved ML forecasts / segmentation / anomaly
artifacts, FAISS RAG document store, report service) as reusable agent
tools. No business logic is duplicated here and no models or indexes are
rebuilt — every tool reads pre-computed artifacts or calls the existing
service with its existing signature.

All calculations stay deterministic Python; the LLM is never used here.
Every tool returns ``{"evidence": [{"source", "value"}], "data_labels": []}``
(plus tool-specific payloads) and fails gracefully with an ``error`` key.
"""
from __future__ import annotations
import glob
import json
import re
import sys
from pathlib import Path
from typing import Optional

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

_WORKSPACE_ALIASES = {
    "olist": "ecommerce", "ecommerce": "ecommerce", "e_commerce": "ecommerce",
    "pharma": "pharma", "pharmaceutical": "pharma",
    "both": "both",
}


def normalize_workspace(workspace: Optional[str]) -> str:
    """Map user/workspace aliases onto the canonical ecommerce|pharma|both."""
    if not workspace:
        return "both"
    return _WORKSPACE_ALIASES.get(str(workspace).strip().lower(), "both")


def _pharma_target(question: str) -> Optional[str]:
    m = re.search(r"\b(M01AB|M01AE|N02BA|N02BE|N05B|N05C|R03|R06)\b", question or "", re.IGNORECASE)
    return m.group(1).upper() if m else None


# ─── PostgreSQL / Text-to-SQL (existing rag.sql_generator + rag.sql_guard) ───

def run_sql_query(question: str, workspace: str = "both",
                  db_url: Optional[str] = None, text_to_sql=None) -> dict:
    """Generate + guard-validate SQL via TextToSQL; execute only if a DB is configured.

    Read-only is enforced by the existing SQL guard inside TextToSQL
    (INSERT/UPDATE/DELETE/DROP/semicolons rejected) and the read-only role.
    """
    try:
        svc = text_to_sql
        if svc is None:
            from rag.sql_generator import TextToSQL
            svc = TextToSQL(db_url=db_url)
        result = svc.answer(question)
    except Exception as e:  # graceful: graph continues with other evidence
        return {"evidence": [], "data_labels": [], "error": str(e)[:300], "status": "error"}
    evidence = []
    if result.get("sql"):
        evidence.append({"source": "Validated read-only SQL", "value": result["sql"]})
    if result.get("status") == "success" and result.get("data"):
        evidence.append({"source": "SQL result rows",
                         "value": f"{result['data'].get('row_count', 0)} rows returned"})
    return {"evidence": evidence, "data_labels": ["REAL"],
            "status": result.get("status", "unknown"),
            "sql": result.get("sql"), "data": result.get("data")}


def execute_sql_tool(sql: str, db_url: Optional[str] = None, text_to_sql=None) -> dict:
    """Execute already-validated SQL through TextToSQL.execute (guard re-checked by caller)."""
    from rag.sql_guard import is_safe
    safe, verdict = is_safe(sql)
    if not safe:
        return {"evidence": [], "data_labels": [], "error": verdict, "status": "blocked"}
    svc = text_to_sql
    if svc is None:
        from rag.sql_generator import TextToSQL
        svc = TextToSQL(db_url=db_url)
    data = svc.execute(sql)
    return {"evidence": [], "data_labels": ["REAL"], "data": data,
            "status": "success" if "error" not in data else "db_error"}


# ─── KPI / sales / customer / inventory analysis (existing analytics via copilot gatherers) ───

def _gather(fn_name: str, *args) -> list[dict]:
    try:
        from rag import copilot
        return list(getattr(copilot, fn_name)(*args))
    except Exception as e:
        return [{"source": fn_name, "value": f"Error: {str(e)[:200]}"}]


def sales_analysis_tool(workspace: str = "both") -> dict:
    ws = normalize_workspace(workspace)
    evidence = _gather("_gather_sales_evidence", ws)
    return {"evidence": evidence, "data_labels": ["REAL"] if ws != "both" or evidence else []}


def customer_analysis_tool(workspace: str = "both") -> dict:
    # Customer identifiers exist only in the Olist/ecommerce workspace.
    if normalize_workspace(workspace) == "pharma":
        return {"evidence": [], "data_labels": [],
                "note": "No customer identifiers in pharma workspace."}
    evidence = _gather("_gather_customer_evidence")
    return {"evidence": evidence, "data_labels": ["REAL"]}


def inventory_analysis_tool(workspace: str = "both") -> dict:
    ws = normalize_workspace(workspace)
    evidence = _gather("_gather_inventory_evidence", ws)
    return {"evidence": evidence, "data_labels": ["SIMULATED"]}


def business_kpi_tool(workspace: str = "both", intent: Optional[dict] = None) -> dict:
    """Combined KPI evidence selected by intent (deterministic, workspace-isolated)."""
    intent = intent or {}
    ws = normalize_workspace(workspace)
    parts: list[dict] = []
    labels: list[str] = []
    if intent.get("sales") or not any(intent.values()):
        parts.append(sales_analysis_tool(ws)); labels.append("REAL")
    if intent.get("customer"):
        parts.append(customer_analysis_tool(ws)); labels.append("REAL")
    if intent.get("inventory"):
        parts.append(inventory_analysis_tool(ws)); labels.append("SIMULATED")
    if intent.get("report"):
        parts.append(report_tool(ws)); labels.append("REAL")
    evidence = [e for p in parts for e in p.get("evidence", [])]
    return {"evidence": evidence, "data_labels": labels,
            "error": next((p["error"] for p in parts if p.get("error")), None)}


def report_tool(workspace: str = "both") -> dict:
    """Executive dashboard figures from the existing ReportService."""
    ws = normalize_workspace(workspace)
    try:
        from analytics.reporting.report_service import ReportService
        dash = ReportService().executive_dashboard()
    except Exception as e:
        return {"evidence": [], "data_labels": [], "error": str(e)[:300]}
    evidence = []
    if ws in ("ecommerce", "both"):
        ec = dash.get("ecommerce", {})
        evidence += [
            {"source": "Report: Olist GMV (REAL)", "value": f"BRL {ec.get('total_gmv_brl', 0):,.0f}"},
            {"source": "Report: Olist orders (REAL)", "value": f"{ec.get('total_order_count', 0):,}"},
        ]
    if ws in ("pharma", "both"):
        ph = dash.get("pharma", {})
        evidence += [
            {"source": "Report: Pharma units sold (REAL)", "value": f"{ph.get('total_units_sold', 0):,.1f}"},
            {"source": "Report: Pharma best category (REAL)", "value": str(ph.get("best_category", "N/A"))},
        ]
    return {"evidence": evidence,
            "data_labels": ["REAL"] if evidence else []}


# ─── Forecasting / segmentation / anomaly (existing saved ML artifacts; no retraining) ───

def demand_forecast_tool(workspace: str = "both", question: str = "",
                         horizon: int = 30, target: Optional[str] = None) -> dict:
    """Saved-model forecast via ml.forecasting.predictor.get_forecast."""
    ws = normalize_workspace(workspace)
    try:
        from ml.forecasting.predictor import get_forecast, list_trained_models
        models = [m for m in list_trained_models()
                  if ws == "both" or m.get("domain") == ws]
        chosen_target = target or _pharma_target(question)
        if chosen_target:
            pick = next((m for m in models if m.get("target") == chosen_target), None)
        else:
            pick = next((m for m in models if m.get("target") == "gmv_brl"), models[0] if models else None)
        if not pick:
            return {"evidence": [], "data_labels": ["ML_FORECAST"],
                    "error": "No trained forecast model for workspace."}
        fc = get_forecast(pick["domain"], pick["target"], horizon=horizon)
        if not fc:
            return {"evidence": [], "data_labels": ["ML_FORECAST"],
                    "error": "Forecast artifact not found."}
    except Exception as e:
        return {"evidence": [], "data_labels": ["ML_FORECAST"], "error": str(e)[:300]}
    values = fc.get("values") or []
    avg = sum(values) / len(values) if values else 0.0
    evidence = [{
        "source": f"Forecast {fc['domain']}/{fc['target']} [{fc.get('best_model')}]",
        "value": f"avg {avg:.2f} units/day over {fc.get('horizon_days')} days (PREDICTED)",
    }]
    # Sums/means above are computed here in Python, never by the LLM.
    return {"evidence": evidence, "data_labels": ["ML_PREDICTED"],
            "forecast": {k: fc.get(k) for k in
                         ("domain", "target", "horizon_days", "best_model",
                          "test_metrics", "ci_note", "data_type")},
            "forecast_summary": {"avg_per_day": round(avg, 4),
                                 "points": len(values)}}


def customer_segmentation_tool() -> dict:
    """Latest saved RFM/KMeans segmentation summary (no pipeline re-run)."""
    try:
        files = sorted(glob.glob(str(ROOT / "ml" / "artifacts" / "ecommerce_rfm_kmeans_*_results.json")))
        if not files:
            return {"evidence": [], "data_labels": ["REAL"],
                    "error": "No segmentation artifact found."}
        with open(files[-1], encoding="utf-8") as f:
            data = json.load(f)
    except Exception as e:
        return {"evidence": [], "data_labels": ["REAL"], "error": str(e)[:300]}
    evidence = []
    for seg in (data.get("rule_segment_summary") or [])[:3]:
        evidence.append({
            "source": f"Customer segment {seg.get('segment')} (REAL)",
            "value": f"{seg.get('customer_count', 0):,} customers ({seg.get('pct_of_total')}%)",
        })
    return {"evidence": evidence, "data_labels": ["REAL"],
            "segmentation": {"customers_scored": data.get("customers_scored"),
                             "best_k": data.get("best_k")}}


def _slim(obj, depth: int = 0):
    if depth > 2:
        return "..."
    if isinstance(obj, list):
        return {"count": len(obj), "sample": _slim(obj[0], depth + 1) if obj else None}
    if isinstance(obj, dict):
        return {k: _slim(v, depth + 1) for k, v in list(obj.items())[:12]}
    return obj


def anomaly_tool(domain: str = "pharma") -> dict:
    """Latest saved anomaly-detection summary via detector.get_anomaly_summary."""
    dom = "ecommerce" if normalize_workspace(domain) == "ecommerce" else "pharma"
    try:
        from ml.anomaly_detection.detector import get_anomaly_summary
        summary = get_anomaly_summary(dom)
    except Exception as e:
        return {"evidence": [], "data_labels": ["REAL"], "error": str(e)[:300]}
    if "error" in summary:
        return {"evidence": [], "data_labels": ["REAL"], "error": summary["error"]}
    slim = _slim(summary)
    evidence = [{"source": f"Anomaly summary ({dom})",
                 "value": f"{len(summary)} result groups; generated_at={summary.get('generated_at', 'n/a')}"}]
    return {"evidence": evidence, "data_labels": ["REAL"], "anomaly_summary": slim}


# ─── RAG policy retrieval (existing FAISS DocumentStore; index reused as-is) ───

def policy_retrieval_tool(query: str, workspace: str = "both") -> dict:
    ws = normalize_workspace(workspace)
    doc_ws = None if ws == "both" else ws
    try:
        from rag.document_store import get_document_store
        chunks = get_document_store().retrieve(query, top_k=4, workspace=doc_ws)
    except Exception as e:
        return {"evidence": [], "citations": [], "data_labels": [], "error": str(e)[:300]}
    return {
        "evidence": [{"source": c.get("citation", "policy document"),
                      "value": (c.get("text") or "")[:300]} for c in chunks],
        "citations": [c["citation"] for c in chunks if c.get("citation")],
        "chunks": [{k: c.get(k) for k in ("chunk_id", "policy_id", "title", "workspace", "score", "citation")}
                   for c in chunks],
        "data_labels": ["POLICY_DOCUMENT"] if chunks else [],
    }


# ─── Decision support (Phase 7 deterministic optimization) ───────────────────

def decision_support_tool(workspace: str = "both", question: str = "",
                          intent: Optional[dict] = None, service=None) -> dict:
    """Prioritized, approval-gated recommendations from decision_support.service.

    Evidence entries include each recommendation's estimated-impact figures
    verbatim so the Validation Agent can trace every number in the answer.
    """
    try:
        svc = service
        if svc is None:
            from decision_support.service import get_decision_support_service
            svc = get_decision_support_service()
        bundle = svc.recommendations_for_question(workspace, question, intent)
    except Exception as e:
        return {"evidence": [], "data_labels": [], "recommendations": [],
                "error": str(e)[:300], "status": "error"}
    evidence = list(bundle.get("evidence") or [])
    for r in bundle.get("recommendations") or []:
        impact = r.get("estimated_impact") or {}
        if impact:
            evidence.append({"source": f"{r.get('entity', r.get('category'))} estimated impact",
                             "value": ", ".join(f"{k}={v}" for k, v in impact.items())})
    citations = [c for r in bundle.get("recommendations") or [] for c in r.get("citations") or []]
    return {"evidence": evidence, "data_labels": bundle.get("data_labels") or [],
            "recommendations": bundle.get("recommendations") or [],
            "citations": citations, "status": "success",
            "approval_required": True, "tool": "decision_support_tool"}


# ─── Shared helpers for specialised agents ───

def collect_evidence(state: dict) -> list[dict]:
    """De-duplicated evidence from every agent result + reducer-merged state list."""
    seen, out = set(), []
    sources = [state.get(k) for k in
               ("sql_result", "analytics_result", "forecast_result", "rag_result", "decision_result")]
    flat = list(state.get("evidence") or [])
    for res in sources:
        if isinstance(res, dict):
            flat += list(res.get("evidence") or [])
    for e in flat:
        if not isinstance(e, dict) or "source" not in e:
            continue
        key = (str(e["source"]), str(e.get("value", "")))
        if key not in seen:
            seen.add(key)
            out.append({"source": key[0], "value": key[1]})
    return out


def collect_labels(state: dict) -> list[str]:
    labels = set(state.get("data_labels") or [])
    for key in ("sql_result", "analytics_result", "forecast_result", "rag_result"):
        res = state.get(key)
        if isinstance(res, dict):
            labels.update(res.get("data_labels") or [])
            for e in res.get("evidence") or []:
                src = str(e.get("source", ""))
                for tag in ("REAL", "SIMULATED", "PREDICTED", "ML_PREDICTED"):
                    if tag in src:
                        labels.add("REAL" if tag == "REAL" else
                                   "SIMULATED" if tag == "SIMULATED" else "PREDICTED")
    return sorted(labels)
