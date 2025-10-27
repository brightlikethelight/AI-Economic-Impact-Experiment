
from __future__ import annotations
import pandas as pd
from typing import List

BLS_SCHEDULE_URL = "https://www.bls.gov/schedule/{year}/home.htm"

def _parse_bls_schedule_year(year: int, keywords=("Consumer Price Index","Employment Situation")) -> pd.DataFrame:
    url = BLS_SCHEDULE_URL.format(year=year)
    try:
        tables = pd.read_html(url)
        frames = []
        for tab in tables:
            if {"Date","Time","Release"}.issubset(set(tab.columns)):
                frames.append(tab[["Date","Time","Release"]])
        if not frames:
            return pd.DataFrame(columns=["date","release"])
        df = pd.concat(frames, ignore_index=True)
        mask = df["Release"].astype(str).apply(lambda s: any(k in s for k in keywords))
        df = df.loc[mask].copy()
        df["date"] = pd.to_datetime(df["Date"]).dt.date
        df["release"] = df["Release"].astype(str)
        df = df[["date","release"]].drop_duplicates()
        return df
    except Exception:
        return pd.DataFrame(columns=["date","release"])

def macro_release_calendar(years: List[int]) -> pd.DataFrame:
    frames = []
    for y in years:
        frames.append(_parse_bls_schedule_year(y))
    df = pd.concat(frames, ignore_index=True).dropna()
    df["date"] = pd.to_datetime(df["date"])
    return df

def flag_macro_in_window(window_df: pd.DataFrame, macro_df: pd.DataFrame) -> pd.DataFrame:
    m = macro_df.copy()
    m["date"] = pd.to_datetime(m["date"]).dt.normalize()
    w = window_df.copy()
    w["date_norm"] = pd.to_datetime(w["date"]).dt.normalize()
    w = w.merge(m, left_on="date_norm", right_on="date", how="left", suffixes=("","_macro"))
    w["macro_flag"] = w["release"].notna()
    w["macro_release"] = w["release"].fillna("")
    return w.drop(columns=["date_macro","release"])
