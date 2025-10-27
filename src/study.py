
from __future__ import annotations
import pandas as pd, numpy as np
from typing import Dict, Tuple
from dataclasses import dataclass
from .events import load_events, nyse_trading_days
from .data import get_yields, align_to_trading_days, compute_deltas_bp
from .models import expected_change_market, expected_change_fallback
from .utils import rng

@dataclass
class Config:
    pre: int = 5
    post: int = 5
    est_lo: int = 120
    est_hi: int = 20
    maturities: Tuple[str, ...] = ("DGS10","DGS30")
    pca_mats: Tuple[str, ...] = ("DGS2","DGS5","DGS10","DGS30")
    allow_overlap: bool = False
    placebo_sets: int = 1000
    bootstrap_B: int = 10000
    exclude_macro: bool = False

def build_trading_index(min_date: str, max_date: str) -> pd.DatetimeIndex:
    return nyse_trading_days(min_date, max_date).tz_localize(None)

def relative_window(index: pd.DatetimeIndex, center: pd.Timestamp, k_lo: int, k_hi: int) -> pd.DatetimeIndex:
    pos = index.get_indexer([center], method="nearest")[0]
    lo = max(0, pos - k_lo)
    hi = min(len(index)-1, pos + k_hi)
    return index[lo:hi+1]

def estimation_window(index: pd.DatetimeIndex, center: pd.Timestamp, est_lo: int, est_hi: int) -> pd.DatetimeIndex:
    pos = index.get_indexer([center], method="nearest")[0]
    lo = max(0, pos - est_lo)
    hi = max(0, pos - est_hi)
    return index[lo:hi]

def attach_estimation_index(event_idx: pd.DatetimeIndex, est_idx: pd.DatetimeIndex) -> pd.DatetimeIndex:
    event_idx.event_estimation_index = est_idx
    return event_idx

def prepare_yield_data(events_primary: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    min_day = (events_primary["event_trading_day"].min() - pd.Timedelta(days=365)).date().isoformat()
    max_day_target = (events_primary["event_trading_day"].max() + pd.Timedelta(days=365)).tz_localize(None)
    # Cap at today to avoid requesting future data from FRED
    today = pd.Timestamp.now().normalize()
    max_day = min(max_day_target, today).date().isoformat()
    raw = get_yields(min_day, max_day, list(cfg.pca_mats))
    aligned = align_to_trading_days(raw, min_day, max_day)
    res = compute_deltas_bp(aligned)
    return res

def build_event_frames(deltas: pd.DataFrame, events_primary: pd.DataFrame, cfg: Config) -> Tuple[pd.DataFrame, Dict[int, pd.DatetimeIndex]]:
    idx = deltas.index
    id2idx = {}
    rows = []
    for e_id, (_i, row) in enumerate(events_primary.reset_index(drop=True).iterrows(), start=1):
        center = row["event_trading_day"].tz_localize(None)
        if center not in idx:
            nearest = idx.asof(center) if center > idx[0] else idx[0]
            center = nearest
        win_idx = relative_window(idx, center, cfg.pre, cfg.post)
        est_idx = estimation_window(idx, center, cfg.est_lo, cfg.est_hi)
        win_idx = attach_estimation_index(win_idx, est_idx)
        id2idx[e_id] = win_idx
        for k, d in enumerate(win_idx, start=-cfg.pre):
            rows.append({"event_id": e_id, "k": k, "date": d})
    df_w = pd.DataFrame(rows)
    return df_w, id2idx

def compute_abnormal_and_cac(deltas: pd.DataFrame, df_w: pd.DataFrame, id2idx: Dict[int, pd.DatetimeIndex], cfg: Config,
                             model: str="constant") -> pd.DataFrame:
    out = []
    for e_id, win_idx in id2idx.items():
        est_idx = win_idx.event_estimation_index
        for mat in cfg.maturities:
            y = deltas.loc[win_idx, f"d_{mat}"]
            if model == "constant":
                mu = deltas.loc[est_idx, f"d_{mat}"].mean()
                yhat = pd.Series(mu, index=win_idx)
            elif model == "market":
                try:
                    yhat = expected_change_market(deltas, win_idx, mat, list(cfg.pca_mats))
                except Exception:
                    yhat = expected_change_fallback(deltas, win_idx, mat)
            else:
                raise ValueError("model must be 'constant' or 'market'")
            eps = y - yhat
            cac = eps.cumsum()
            tmp = pd.DataFrame({
                "event_id": e_id,
                "date": win_idx,
                "k": range(-cfg.pre, -cfg.pre+len(win_idx)),
                "maturity": mat,
                "model": model,
                "eps": eps.values,
                "cac": cac.values,
            })
            out.append(tmp)
    df = pd.concat(out, ignore_index=True)
    return df

def mean_cac_with_ci(df: pd.DataFrame, cfg: Config) -> pd.DataFrame:
    res = []
    rng_ = rng()
    for mat in cfg.maturities:
        for mod in df["model"].unique():
            sub = df[(df["maturity"]==mat) & (df["model"]==mod)]
            pivot = sub.pivot_table(index="event_id", columns="k", values="cac")
            mean = pivot.mean(axis=0)
            B = cfg.bootstrap_B
            E = pivot.shape[0]
            draws = rng_.integers(0, E, size=(B, E))
            boot_means = []
            for b in range(B):
                idx = draws[b]
                boot_means.append(pivot.values[idx].mean(axis=0))
            boot_means = np.vstack(boot_means)
            lo = np.percentile(boot_means, 2.5, axis=0)
            hi = np.percentile(boot_means, 97.5, axis=0)
            mdf = pd.DataFrame({"k": pivot.columns, "mean_cac": mean.values, "ci_lo": lo, "ci_hi": hi})
            mdf["maturity"] = mat
            mdf["model"] = mod
            res.append(mdf)
    return pd.concat(res, ignore_index=True)

def generate_placebos(deltas: pd.DataFrame, events_primary: pd.DataFrame, cfg: Config,
                      model: str="constant") -> pd.DataFrame:
    """Build placebo envelope by sampling non-event trading days matched on month, excluding ±15d around real events."""
    rng_ = rng()
    idx = deltas.index
    real_days = events_primary["event_trading_day"].dt.tz_localize(None).tolist()
    real_months = [d.month for d in real_days]
    exclude = set()
    for d in real_days:
        pos = idx.get_indexer([d], method="nearest")[0]
        lo = max(0, pos-15); hi = min(len(idx)-1, pos+15)
        for j in range(lo, hi+1): exclude.add(idx[j])
    by_month = {m: [d for d in idx if d.month==m and d not in exclude] for m in range(1,13)}

    placebo_means = []
    for b in range(cfg.placebo_sets):
        sampled_centers = []
        for m in real_months:
            sampled_centers.append(rng_.choice(by_month[m]) if by_month[m] else idx[len(idx)//2])
        fake_ev = pd.DataFrame({"event_trading_day": pd.to_datetime(sampled_centers)})
        df_w, id2idx = build_event_frames(deltas, fake_ev, cfg)
        df_evt = compute_abnormal_and_cac(deltas, df_w, id2idx, cfg, model=model)
        mean_cac = df_evt.groupby(["maturity","model","k"])["cac"].mean().reset_index()
        mean_cac["placebo_id"] = b+1
        placebo_means.append(mean_cac)
    return pd.concat(placebo_means, ignore_index=True)

def max_abs_cac_test(mean_df: pd.DataFrame, placebo_df: pd.DataFrame) -> pd.DataFrame:
    out = []
    for (mat, mod), g in mean_df.groupby(["maturity","model"]):
        max_real = np.abs(g["mean_cac"]).max()
        pl = placebo_df[(placebo_df["maturity"]==mat) & (placebo_df["model"]==mod)]
        pl_max = pl.groupby("placebo_id")["cac"].apply(lambda s: np.abs(s).max())
        pval = (pl_max >= max_real).mean()
        out.append({"maturity": mat, "model": mod, "max_abs_cac": float(max_real), "pval": float(pval)})
    return pd.DataFrame(out)
