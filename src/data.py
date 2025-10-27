
from __future__ import annotations
import os
import pandas as pd
from pandas_datareader import data as pdr
from typing import List
from .events import nyse_trading_days

FRED_SERIES = ["DGS2","DGS5","DGS10","DGS30"]

def _pull_fred_pandas_datareader(series: List[str], start: str, end: str) -> pd.DataFrame:
    # pandas_datareader fallback (no API key required)
    df = pd.DataFrame()
    for s in series:
        d = pdr.DataReader(s, "fred", start, end)
        d.columns = [s]
        if df.empty: df = d
        else: df = df.join(d, how="outer")
    return df

def _pull_fred_fredapi(series: List[str], start: str, end: str) -> pd.DataFrame:
    from fredapi import Fred
    key = os.environ.get("FRED_API_KEY", None)
    fred = Fred(api_key=key)
    frames = []
    for s in series:
        ser = fred.get_series(s, observation_start=start, observation_end=end)
        df = ser.to_frame(name=s)
        frames.append(df)
    df = pd.concat(frames, axis=1)
    return df

def get_yields(start: str, end: str, series: List[str]=None) -> pd.DataFrame:
    """Download daily yield series from FRED. Returns a DataFrame indexed by date (UTC‑naive).
    Values are in PERCENT (as reported by FRED). No forward-filling here."""
    if series is None: series = FRED_SERIES
    try:
        df = _pull_fred_fredapi(series, start, end)
    except Exception:
        df = _pull_fred_pandas_datareader(series, start, end)
    df.index = pd.to_datetime(df.index)
    df = df.sort_index()
    return df

def align_to_trading_days(df: pd.DataFrame, start: str, end: str) -> pd.DataFrame:
    """Reindex to **NYSE trading days only** between start and end.
    Forward-fill within-maturity to align maturities on those days (do not create synthetic days)."""
    tdays = nyse_trading_days(start, end).tz_localize(None).normalize()
    df_trading = df[df.index.normalize().isin(tdays)].copy()
    df_trading = df_trading.reindex(tdays)
    df_trading = df_trading.ffill()
    return df_trading

def compute_deltas_bp(df_trading: pd.DataFrame) -> pd.DataFrame:
    """Compute daily first differences in basis points for each series."""
    diff = df_trading.diff() * 100.0  # percent -> bp delta
    diff.columns = [f"d_{c}" for c in diff.columns]
    res = pd.concat([df_trading, diff], axis=1)
    return res
