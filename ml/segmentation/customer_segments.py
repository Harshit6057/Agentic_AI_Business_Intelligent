"""
BizIntel AI — Customer Segmentation (K-Means on RFM)
Olist e-commerce only — pharma has no customer identifiers.

Pipeline:
  1. Compute RFM features (reuses analytics.eda.rfm)
  2. StandardScaler
  3. K-Means k=2..8, select best by Silhouette score
  4. Assign rule-based business segment labels
  5. Save model artifact

Usage:
    python ml/segmentation/customer_segments.py
"""

from __future__ import annotations
import json
import sys
from pathlib import Path
from datetime import datetime

import numpy as np
import pandas as pd
import joblib

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

ARTIFACTS = ROOT / "ml" / "artifacts"
ARTIFACTS.mkdir(parents=True, exist_ok=True)

from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import silhouette_score

from analytics.eda.descriptive import load_olist
from analytics.eda.rfm import compute_rfm, rfm_segment_summary


# ─── Business labels for clusters ────────────────────────────────────────────

SEGMENT_PRIORITY = ["Champions", "Loyal", "Potential Loyalist",
                     "New Customer", "At Risk", "Cannot Lose", "Lost", "Other"]


def assign_business_labels(rfm_df: pd.DataFrame,
                             labels: np.ndarray) -> pd.DataFrame:
    """
    Map K-Means cluster IDs to business segment labels using RFM quintile rules.
    Clusters are ordered by mean Monetary (highest M = best customers).
    """
    rfm_df = rfm_df.copy()
    rfm_df["cluster_id"] = labels

    # Map K-Means cluster → rule-based segment (majority vote per cluster)
    # Use existing rule-based segments from compute_rfm
    cluster_map = {}
    for cid in sorted(rfm_df["cluster_id"].unique()):
        mask    = rfm_df["cluster_id"] == cid
        # Most common rule-based segment in this cluster
        top_seg = rfm_df.loc[mask, "segment"].value_counts().idxmax()
        cluster_map[cid] = top_seg

    rfm_df["ml_segment"] = rfm_df["cluster_id"].map(cluster_map)
    return rfm_df


# ─── Main pipeline ────────────────────────────────────────────────────────────

def run_segmentation(k_min: int = 2, k_max: int = 8) -> dict:
    """
    Full K-Means segmentation pipeline.
    Returns results dict with metrics, cluster profiles, and artifact paths.
    """
    print("Loading Olist data...")
    olist = load_olist()
    print("Computing RFM features...")
    rfm = compute_rfm(olist["orders"], olist["payments"], olist["customers"])

    # Feature matrix: Recency, Frequency, Monetary
    X = rfm[["recency_days", "frequency", "monetary_brl"]].values.astype(float)
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)

    # ── Elbow + Silhouette ──────────────────────────────────────────────────
    print(f"Evaluating k={k_min}..{k_max}...")
    inertias    = []
    silhouettes = []

    for k in range(k_min, k_max + 1):
        km = KMeans(n_clusters=k, init="k-means++", n_init=10,
                    random_state=42, max_iter=300)
        labels = km.fit_predict(X_scaled)
        inertias.append(float(km.inertia_))
        sil = silhouette_score(X_scaled, labels, sample_size=min(5000, len(X_scaled)),
                                random_state=42)
        silhouettes.append(float(sil))
        print(f"  k={k}: inertia={km.inertia_:,.0f}  silhouette={sil:.4f}")

    best_k_idx = int(np.argmax(silhouettes))
    best_k     = k_min + best_k_idx
    best_sil   = silhouettes[best_k_idx]
    print(f"\nBest k={best_k} (silhouette={best_sil:.4f})")

    # ── Final model ──────────────────────────────────────────────────────────
    final_km = KMeans(n_clusters=best_k, init="k-means++", n_init=10,
                       random_state=42, max_iter=300)
    labels = final_km.fit_predict(X_scaled)

    rfm_labeled = assign_business_labels(rfm, labels)

    # ── Cluster profiles ─────────────────────────────────────────────────────
    profiles = []
    for cid in sorted(rfm_labeled["cluster_id"].unique()):
        sub = rfm_labeled[rfm_labeled["cluster_id"] == cid]
        profiles.append({
            "cluster_id":          int(cid),
            "ml_segment":          sub["ml_segment"].iloc[0],
            "customer_count":      int(len(sub)),
            "pct_of_base":         round(len(sub) / len(rfm_labeled) * 100, 2),
            "avg_recency_days":    round(float(sub["recency_days"].mean()), 1),
            "avg_frequency":       round(float(sub["frequency"].mean()), 2),
            "avg_monetary_brl":    round(float(sub["monetary_brl"].mean()), 2),
            "total_monetary_brl":  round(float(sub["monetary_brl"].sum()), 2),
            "centroid_recency":    round(float(scaler.inverse_transform(
                final_km.cluster_centers_[cid:cid+1])[0][0]), 1),
            "centroid_frequency":  round(float(scaler.inverse_transform(
                final_km.cluster_centers_[cid:cid+1])[0][1]), 2),
            "centroid_monetary":   round(float(scaler.inverse_transform(
                final_km.cluster_centers_[cid:cid+1])[0][2]), 2),
        })
    profiles.sort(key=lambda x: -x["avg_monetary_brl"])

    # ── Business recommendations per segment ─────────────────────────────────
    RECO = {
        "Champions":           "Reward and retain. Offer VIP perks, early access to new products.",
        "Loyal":               "Upsell to higher-value products. Loyalty programme enrolment.",
        "Potential Loyalist":  "Second-purchase incentive. Personalised follow-up email.",
        "New Customer":        "Onboarding campaign. 10% discount on next order.",
        "At Risk":             "Re-engagement win-back offer. Urgency messaging.",
        "Cannot Lose":         "Personal outreach. Significant discount or service recovery.",
        "Lost":                "Low-cost passive re-engagement. Consider sunset.",
        "Other":               "Review manually. Mixed profile.",
    }
    for p in profiles:
        p["business_recommendation"] = RECO.get(p["ml_segment"], "Review manually.")

    # ── Save artifacts ────────────────────────────────────────────────────────
    ts   = datetime.now().strftime("%Y%m%d")
    slug = f"ecommerce_rfm_kmeans_{ts}"

    model_path  = ARTIFACTS / f"{slug}_model.pkl"
    joblib.dump({"kmeans": final_km, "scaler": scaler, "best_k": best_k,
                  "feature_order": ["recency_days","frequency","monetary_brl"]},
                model_path)

    result = {
        "domain":           "ecommerce",
        "workspace":        "olist",
        "customers_scored": int(len(rfm_labeled)),
        "best_k":           best_k,
        "silhouette_score": round(best_sil, 4),
        "k_evaluation": [
            {"k": k_min + i, "inertia": inertias[i], "silhouette": round(silhouettes[i], 4)}
            for i in range(len(inertias))
        ],
        "cluster_profiles":    profiles,
        "rule_segment_summary": rfm_segment_summary(rfm).to_dict("records"),
        "artifact_model":       str(model_path),
        "trained_at":           ts,
        "data_type":            "REAL — Olist customer transaction history",
        "note":                 "Pharma workspace has no customer identifiers — segmentation not applicable.",
    }

    json_path = ARTIFACTS / f"{slug}_results.json"
    with open(json_path, "w") as f:
        json.dump(result, f, indent=2, default=str)

    # Persist assignments on rfm_labeled for external use
    assignments_path = ARTIFACTS / f"{slug}_assignments.csv"
    rfm_labeled[["customer_unique_id","recency_days","frequency","monetary_brl",
                   "R","F","M","segment","cluster_id","ml_segment"]].to_csv(
        assignments_path, index=False
    )

    print(f"\nArtifacts saved:")
    print(f"  model       → {model_path.name}")
    print(f"  results     → {json_path.name}")
    print(f"  assignments → {assignments_path.name}")

    return result


def predict_segment(customer_data: dict) -> dict:
    """
    Predict segment for a new customer given recency/frequency/monetary.
    Loads the most recent saved model.

    Parameters
    ----------
    customer_data: {"recency_days": int, "frequency": int, "monetary_brl": float}
    """
    model_files = sorted(ARTIFACTS.glob("ecommerce_rfm_kmeans_*_model.pkl"))
    if not model_files:
        return {"error": "No segmentation model trained. Run customer_segments.py first."}

    artifact = joblib.load(model_files[-1])
    km, scaler = artifact["kmeans"], artifact["scaler"]
    features   = artifact["feature_order"]

    X = np.array([[customer_data.get(f, 0) for f in features]])
    X_scaled  = scaler.transform(X)
    cluster_id = int(km.predict(X_scaled)[0])

    return {
        "cluster_id":   cluster_id,
        "data_type":    "REAL",
        "input_features": customer_data,
    }


if __name__ == "__main__":
    result = run_segmentation()
    print(f"\nBest k={result['best_k']}  silhouette={result['silhouette_score']}")
    print("\nCluster Profiles:")
    for p in result["cluster_profiles"]:
        print(f"  Cluster {p['cluster_id']} [{p['ml_segment']:<22}] "
              f"n={p['customer_count']:>5,}  "
              f"avg_monetary=BRL {p['avg_monetary_brl']:>7.2f}  "
              f"avg_recency={p['avg_recency_days']:.0f}d")
