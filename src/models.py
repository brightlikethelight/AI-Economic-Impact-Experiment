
from __future__ import annotations
import numpy as np
import pandas as pd
from typing import Tuple, List
from sklearn.decomposition import PCA
import statsmodels.api as sm

def winsorize(s: pd.Series, p_low=0.005, p_high=0.995) -> pd.Series:
    lo, hi = s.quantile(p_low), s.quantile(p_high)
    return s.clip(lower=lo, upper=hi)

def estimate_mu(deltas: pd.DataFrame, est_idx: pd.Index, mat: str) -> float:
    return float(deltas.loc[est_idx, f"d_{mat}"].mean())

def level_factor_pca(deltas: pd.DataFrame, est_idx: pd.Index, mats: List[str]) -> pd.Series:
    X = deltas.loc[est_idx, [f"d_{m}" for m in mats]].copy()
    for c in X.columns:
        X[c] = winsorize(X[c])
    X = X.dropna()
    pca = PCA(n_components=1, random_state=42)
    pc1 = pca.fit_transform(X.values)[:, 0]
    F = pd.Series(pc1, index=X.index, name="FLevel")
    F = (F - F.mean()) / (F.std(ddof=0) + 1e-12)
    return F

def expected_change_market(deltas: pd.DataFrame, event_idx: pd.Index, mat: str,
                           mats_for_pca: List[str]) -> pd.Series:
    est_idx = event_idx.event_estimation_index
    X_all = deltas.loc[est_idx.union(event_idx), [f"d_{m}" for m in mats_for_pca]].copy()

    # Drop rows with any NaN values
    X_all = X_all.dropna()
    if len(X_all) < 10:  # Need at least some observations
        raise ValueError("Insufficient non-NaN observations for PCA")

    # Separate estimation and event windows after dropping NaN
    X_est = X_all.loc[X_all.index.isin(est_idx)]
    if len(X_est) < 10:
        raise ValueError("Insufficient estimation window observations after dropping NaN")

    est_quant = {c: (X_est[c].quantile(0.005), X_est[c].quantile(0.995)) for c in X_all.columns}
    for c in X_all.columns:
        lo, hi = est_quant[c]
        X_all[c] = X_all[c].clip(lo, hi)

    pca = PCA(n_components=1, random_state=42)
    X_est_clip = X_all.loc[X_all.index.isin(est_idx)]
    pc1_est = pca.fit_transform(X_est_clip.values)[:, 0]
    F_est = pd.Series(pc1_est, index=X_est_clip.index)
    F_est = (F_est - F_est.mean()) / (F_est.std(ddof=0) + 1e-12)
    pc1_all = pca.transform(X_all.values)[:, 0]
    F_all = pd.Series(pc1_all, index=X_all.index)
    F_all = (F_all - F_est.mean()) / (F_est.std(ddof=0) + 1e-12)

    # Align y with F for regression
    y_est = deltas.loc[est_idx, f"d_{mat}"]
    common_idx = F_est.index.intersection(y_est.index)
    if len(common_idx) < 10:
        raise ValueError("Insufficient common observations for regression")

    X_reg = sm.add_constant(F_est.loc[common_idx].values)
    model = sm.OLS(y_est.loc[common_idx].values, X_reg).fit()
    alpha, beta = float(model.params[0]), float(model.params[1])

    # Predict for event window - use available F values
    F_evt = F_all.loc[F_all.index.isin(event_idx)]
    yhat = pd.Series(alpha + beta * F_evt.values, index=F_evt.index)

    # For missing dates in event window, use alpha (mean)
    yhat = yhat.reindex(event_idx, fill_value=alpha)
    return yhat

def expected_change_fallback(deltas: pd.DataFrame, event_idx: pd.Index, mat: str) -> pd.Series:
    if mat == "DGS10":
        f = "DGS5"
    elif mat == "DGS30":
        f = "DGS10"
    else:
        f = "DGS10"

    est_idx = event_idx.event_estimation_index

    # Get estimation data and drop NaN
    y_est = deltas.loc[est_idx, f"d_{mat}"]
    x_est = deltas.loc[est_idx, f"d_{f}"]
    est_df = pd.DataFrame({'y': y_est, 'x': x_est}).dropna()

    if len(est_df) < 10:
        # If not enough data, just use mean
        mu = y_est.mean()
        if pd.isna(mu):
            mu = 0.0
        return pd.Series(mu, index=event_idx)

    # Fit model on estimation window
    X_reg = sm.add_constant(est_df['x'].values)
    model = sm.OLS(est_df['y'].values, X_reg).fit()
    alpha, beta = float(model.params[0]), float(model.params[1])

    # Predict for event window
    x_evt = deltas.loc[event_idx, f"d_{f}"]
    yhat = alpha + beta * x_evt.fillna(0).values  # Fill missing with 0 (no change)

    return pd.Series(yhat, index=event_idx)
