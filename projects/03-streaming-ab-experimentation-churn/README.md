# Project 03: Streaming Engagement, CUPED A/B Experimentation & Churn ML

## Overview
End-to-end Product Analytics, Statistical Experimentation, and Churn Propensity ML (`run_pipeline.py`):
- **A/B Experimentation Engine:** Sample Ratio Mismatch (Pearson $\chi^2$), Welch's t-test, **CUPED** pre-experiment variance reduction, Benjamini-Hochberg FDR correction, and automated `SHIP / HOLD` guardrail verdict.
- **Churn Propensity ML:** Stratified Logistic Regression vs HistGradientBoostingClassifier evaluated via ROC-AUC, PR-AUC, Brier calibration, 10-decile lift, and permutation feature importance.
