"""Forecasting Agent — saved demand-forecast, segmentation and anomaly artifacts."""
from __future__ import annotations
from agents import tools as _tools


def make_forecasting_agent_node(forecast_tool=None, segmentation_tool=None, anomaly_tool=None):
    forecast_fn = forecast_tool or _tools.demand_forecast_tool
    segment_fn = segmentation_tool or _tools.customer_segmentation_tool
    anomaly_fn = anomaly_tool or _tools.anomaly_tool

    def forecasting_agent(state: dict) -> dict:
        intent = state.get("intent") or {}
        ws, q = state.get("workspace", "both"), state.get("question", "")
        evidence, labels, calls, parts = [], [], [], {}
        if intent.get("forecast") or intent.get("demand"):
            r = forecast_fn(ws, q)
            parts["forecast"] = r
            evidence += r.get("evidence") or []; labels += r.get("data_labels") or []
            calls.append({"tool": "demand_forecast_tool", "status": "ok" if not r.get("error") else "error"})
        if intent.get("segment") or intent.get("customer"):
            if ws in ("ecommerce", "both"):
                r = segment_fn()
                parts["segmentation"] = r
                evidence += r.get("evidence") or []; labels += r.get("data_labels") or []
                calls.append({"tool": "customer_segmentation_tool", "status": "ok"})
        if intent.get("anomaly"):
            dom = "pharma" if ws == "pharma" else "ecommerce" if ws == "ecommerce" else "pharma"
            r = anomaly_fn(dom)
            parts["anomaly"] = r
            evidence += r.get("evidence") or []; labels += r.get("data_labels") or []
            calls.append({"tool": "anomaly_tool", "status": "ok" if not r.get("error") else "error"})
        result = {"evidence": evidence, "data_labels": labels, "parts": parts,
                  "tool": "forecasting_agent"}
        return {"forecast_result": result, "evidence": evidence,
                "data_labels": labels, "tool_calls": calls}

    return forecasting_agent


forecasting_agent_node = make_forecasting_agent_node()
