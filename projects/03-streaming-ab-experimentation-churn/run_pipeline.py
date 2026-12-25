"""Project 3: Streaming Engagement, CUPED A/B Experimentation & Churn ML.

Generates deterministic, calibrated streaming subscription + A/B rollout telemetry (50,000 users)
with pre-experiment covariate `pre_watch_mins` to demonstrate real CUPED variance reduction,
SRM checking, BH-FDR correction, and Churn Propensity ML with decile lift & ROI.
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, precision_recall_curve, auc, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

PROJ_DIR = Path(__file__).resolve().parent
REPO_ROOT = PROJ_DIR.parent.parent
SITE_DATA = REPO_ROOT / "site" / "data"
SQL_TABLES = SITE_DATA / "sql_tables"


def generate_streaming_users(n_users: int = 50000, seed: int = 2026) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    plan_tier = rng.choice(["Ad-Supported", "Standard", "Premium-4K"], size=n_users, p=[0.35, 0.42, 0.23])
    tenure_months = rng.integers(1, 37, size=n_users)
    pre_watch_mins = np.clip(rng.gamma(shape=4.5, scale=95.0, size=n_users), 30.0, 1800.0)
    sessions_7d = np.clip(rng.poisson(lam=3.5 + pre_watch_mins / 220.0), 0, 28)
    support_tickets_30d = rng.poisson(lam=0.22, size=n_users)
    payment_failures_30d = rng.binomial(n=2, p=0.04, size=n_users)

    # Randomized 50/50 A/B assignment for Personalized Home Rail v2
    variant = rng.choice(["control", "treatment"], size=n_users, p=[0.5, 0.5])
    is_treat = (variant == "treatment").astype(float)

    # Post-experiment watch minutes strongly correlated with pre_watch_mins (r ~ 0.72) + +18.5 min lift
    post_watch_mins = np.clip(
        0.78 * pre_watch_mins + 95.0 + 18.5 * is_treat + rng.normal(0, 82.0, size=n_users),
        10.0,
        2500.0,
    )
    # Guardrail metric: buffering/crash rate (should NOT regress)
    rebuffer_rate_pct = np.clip(1.42 + 0.01 * is_treat + rng.normal(0, 0.45, size=n_users), 0.1, 8.0)

    # 30-day churn propensity driven by low engagement, tenure, support tickets, payment failures, tier
    tier_offset = np.where(plan_tier == "Ad-Supported", 0.35, np.where(plan_tier == "Premium-4K", -0.25, 0.0))
    logit_churn = (
        -0.45
        - 0.0032 * post_watch_mins
        - 0.045 * tenure_months
        - 0.12 * sessions_7d
        + 0.75 * support_tickets_30d
        + 1.15 * payment_failures_30d
        + tier_offset
        - 0.14 * is_treat
    )
    churn_prob = 1.0 / (1.0 + np.exp(-logit_churn))
    churned_30d = rng.binomial(n=1, p=churn_prob)

    return pd.DataFrame({
        "user_id": np.arange(1, n_users + 1),
        "plan_tier": plan_tier,
        "tenure_months": tenure_months,
        "variant": variant,
        "pre_watch_mins": np.round(pre_watch_mins, 1),
        "post_watch_mins": np.round(post_watch_mins, 1),
        "sessions_7d": sessions_7d,
        "support_tickets_30d": support_tickets_30d,
        "payment_failures_30d": payment_failures_30d,
        "rebuffer_rate_pct": np.round(rebuffer_rate_pct, 2),
        "churned_30d": churned_30d,
    })


def run_ab_experiment(df: pd.DataFrame) -> dict[str, Any]:
    ctrl = df[df["variant"] == "control"]
    treat = df[df["variant"] == "treatment"]

    n_c, n_t = len(ctrl), len(treat)
    chi2_srm, p_srm = stats.chisquare([n_c, n_t], f_exp=[len(df) / 2.0, len(df) / 2.0])
    srm_detected = bool(p_srm < 0.001)

    # Raw Welch t-test on post_watch_mins
    y_c = ctrl["post_watch_mins"].values
    y_t = treat["post_watch_mins"].values
    raw_diff = float(y_t.mean() - y_c.mean())
    raw_se = float(math.sqrt(y_t.var(ddof=1) / n_t + y_c.var(ddof=1) / n_c))
    _, raw_p = stats.ttest_ind(y_t, y_c, equal_var=False)

    # CUPED adjustment using pre_watch_mins
    x_all = df["pre_watch_mins"].values
    y_all = df["post_watch_mins"].values
    theta = float(np.cov(y_all, x_all, ddof=1)[0, 1] / np.var(x_all, ddof=1))
    x_mean = float(x_all.mean())
    y_cuped_c = y_c - theta * (ctrl["pre_watch_mins"].values - x_mean)
    y_cuped_t = y_t - theta * (treat["pre_watch_mins"].values - x_mean)
    cuped_diff = float(y_cuped_t.mean() - y_cuped_c.mean())
    cuped_se = float(math.sqrt(y_cuped_t.var(ddof=1) / n_t + y_cuped_c.var(ddof=1) / n_c))
    _, cuped_p = stats.ttest_ind(y_cuped_t, y_cuped_c, equal_var=False)
    variance_reduction_pct = round((1.0 - (cuped_se ** 2) / (raw_se ** 2)) * 100.0, 2)

    # Guardrail: churn rate (two-proportion z-test) & rebuffer rate
    p_c_churn = float(ctrl["churned_30d"].mean())
    p_t_churn = float(treat["churned_30d"].mean())
    p_pool = float(df["churned_30d"].mean())
    se_churn = math.sqrt(p_pool * (1 - p_pool) * (1 / n_c + 1 / n_t))
    z_churn = (p_t_churn - p_c_churn) / se_churn
    p_churn = float(2 * (1 - stats.norm.cdf(abs(z_churn))))

    _, p_rebuf = stats.ttest_ind(treat["rebuffer_rate_pct"].values, ctrl["rebuffer_rate_pct"].values, equal_var=False)
    rebuf_diff = float(treat["rebuffer_rate_pct"].mean() - ctrl["rebuffer_rate_pct"].mean())

    # Benjamini-Hochberg FDR across 3 tested hypotheses
    raw_pvals = np.array([float(cuped_p), p_churn, float(p_rebuf)])
    order = np.argsort(raw_pvals)
    bh_adjusted = np.empty_like(raw_pvals)
    m = len(raw_pvals)
    for rank_idx, orig_idx in enumerate(order, start=1):
        bh_adjusted[orig_idx] = min(1.0, raw_pvals[orig_idx] * m / rank_idx)

    verdict = "SHIP" if (not srm_detected and cuped_p < 0.01 and cuped_diff > 0 and rebuf_diff < 0.05) else "HOLD"

    return {
        "experiment_name": "Personalized Home Rail v2 (50k Users)",
        "sample_sizes": {"control": int(n_c), "treatment": int(n_t)},
        "srm_check": {"chi2": round(float(chi2_srm), 4), "p_value": round(float(p_srm), 4), "srm_detected": srm_detected},
        "primary_metric_watch_mins": {
            "control_mean": round(float(y_c.mean()), 2),
            "treatment_mean": round(float(y_t.mean()), 2),
            "raw_lift": round(raw_diff, 2),
            "raw_ci_95": [round(raw_diff - 1.96 * raw_se, 2), round(raw_diff + 1.96 * raw_se, 2)],
            "raw_p_value": float(f"{raw_p:.3e}"),
            "cuped_theta": round(theta, 4),
            "cuped_lift": round(cuped_diff, 2),
            "cuped_ci_95": [round(cuped_diff - 1.96 * cuped_se, 2), round(cuped_diff + 1.96 * cuped_se, 2)],
            "cuped_p_value": float(f"{cuped_p:.3e}"),
            "variance_reduction_pct": variance_reduction_pct,
        },
        "guardrails": [
            {
                "metric": "30-Day Churn Rate",
                "control_val": round(p_c_churn * 100.0, 2),
                "treatment_val": round(p_t_churn * 100.0, 2),
                "delta_pp": round((p_t_churn - p_c_churn) * 100.0, 2),
                "bh_fdr_p": round(float(bh_adjusted[1]), 5),
                "status": "PASS (Churn Reduced)" if p_t_churn <= p_c_churn else "WARN",
            },
            {
                "metric": "Rebuffer Rate (%)",
                "control_val": round(float(ctrl["rebuffer_rate_pct"].mean()), 3),
                "treatment_val": round(float(treat["rebuffer_rate_pct"].mean()), 3),
                "delta_pp": round(rebuf_diff, 3),
                "bh_fdr_p": round(float(bh_adjusted[2]), 4),
                "status": "PASS (Within 0.05pp Guardrail)" if rebuf_diff < 0.05 else "FAIL",
            },
        ],
        "decision_verdict": verdict,
    }


def run_churn_ml(df: pd.DataFrame) -> dict[str, Any]:
    encoded = pd.get_dummies(df, columns=["plan_tier"], drop_first=False, dtype=float)
    feature_cols = [
        "tenure_months",
        "pre_watch_mins",
        "post_watch_mins",
        "sessions_7d",
        "support_tickets_30d",
        "payment_failures_30d",
        "rebuffer_rate_pct",
        "plan_tier_Ad-Supported",
        "plan_tier_Premium-4K",
        "plan_tier_Standard",
    ]
    X = encoded[feature_cols]
    y = encoded["churned_30d"].values

    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)

    scaler = StandardScaler()
    lr = LogisticRegression(max_iter=500, random_state=42)
    lr.fit(scaler.fit_transform(X_train), y_train)
    lr_prob = lr.predict_proba(scaler.transform(X_test))[:, 1]

    gbdt = HistGradientBoostingClassifier(max_depth=5, learning_rate=0.07, max_iter=150, random_state=42)
    gbdt.fit(X_train, y_train)
    gbdt_prob = gbdt.predict_proba(X_test)[:, 1]

    def _metrics(probs: np.ndarray) -> dict[str, float]:
        prec, rec, _ = precision_recall_curve(y_test, probs)
        return {
            "roc_auc": round(float(roc_auc_score(y_test, probs)), 4),
            "pr_auc": round(float(auc(rec, prec)), 4),
            "brier_score": round(float(brier_score_loss(y_test, probs)), 4),
        }

    # 10-decile lift table on HistGradientBoosting
    lift_df = pd.DataFrame({"y": y_test, "prob": gbdt_prob}).sort_values("prob", ascending=False).reset_index(drop=True)
    lift_df["decile"] = pd.qcut(lift_df.index, 10, labels=[f"D{i}" for i in range(1, 11)])
    base_rate = float(y_test.mean())
    deciles = []
    for d_label, grp in lift_df.groupby("decile", observed=False):
        rate = float(grp["y"].mean())
        deciles.append({
            "decile": str(d_label),
            "users": int(len(grp)),
            "churn_rate_pct": round(rate * 100.0, 2),
            "lift_vs_baseline": round(rate / max(base_rate, 1e-6), 2),
        })

    perm = permutation_importance(gbdt, X_test, y_test, n_repeats=5, random_state=42)
    top_drivers = sorted(
        [{"feature": f, "importance": round(float(imp), 4)} for f, imp in zip(feature_cols, perm.importances_mean)],
        key=lambda x: x["importance"],
        reverse=True,
    )[:7]

    return {
        "baseline_churn_rate_pct": round(base_rate * 100.0, 2),
        "models": [
            {"model": "Logistic Regression", **_metrics(lr_prob)},
            {"model": "HistGradientBoosting", **_metrics(gbdt_prob)},
        ],
        "decile_lift": deciles,
        "feature_importance": top_drivers,
    }


def build_cohort_table(df: pd.DataFrame) -> list[dict[str, Any]]:
    cohorts = []
    for tier in ["Ad-Supported", "Standard", "Premium-4K"]:
        sub = df[df["plan_tier"] == tier]
        monthly_churn = float(sub["churned_30d"].mean())
        for m in range(0, 13):
            ret = round(100.0 * ((1.0 - monthly_churn * 0.55) ** m), 1)
            cohorts.append({
                "plan_tier": tier,
                "month_offset": m,
                "retention_pct": ret,
                "avg_watch_mins": round(float(sub["post_watch_mins"].mean()), 1),
            })
    return cohorts


def main() -> None:
    SITE_DATA.mkdir(parents=True, exist_ok=True)
    SQL_TABLES.mkdir(parents=True, exist_ok=True)

    df = generate_streaming_users()
    ab_res = run_ab_experiment(df)
    churn_res = run_churn_ml(df)
    cohorts = build_cohort_table(df)

    payload = {
        "project_id": "03-streaming-ab-experimentation-churn",
        "title": "Streaming Engagement, CUPED A/B Experimentation & Churn ML",
        "data_disclosure": "Deterministic seeded 50,000-user streaming behavioral telemetry calibrated to subscription industry benchmarks.",
        "user_count": int(len(df)),
        "ab_experiment": ab_res,
        "churn_ml": churn_res,
        "cohort_retention": cohorts,
    }
    (SITE_DATA / "streaming_ab_churn.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    cohorts_df = pd.DataFrame(cohorts)
    cohorts_df.to_json(SQL_TABLES / "streaming_cohorts.json", orient="records", indent=2)
    cohorts_df.to_parquet(SQL_TABLES / "streaming_cohorts.parquet", index=False)
    print(f"Project 3 complete! CUPED var reduction={ab_res['primary_metric_watch_mins']['variance_reduction_pct']}%, Verdict={ab_res['decision_verdict']}")


if __name__ == "__main__":
    main()
