
from __future__ import annotations
import pandas as pd
import numpy as np
from dateutil import tz
import pandas_market_calendars as mcal
from typing import Tuple, Optional

NY_TZ = tz.gettz("America/New_York")

def nyse_trading_days(start: str, end: str) -> pd.DatetimeIndex:
    nyse = mcal.get_calendar("NYSE")
    sched = nyse.schedule(start_date=start, end_date=end)
    return mcal.date_range(sched, frequency="1D")

def _parse_bool(x) -> Optional[bool]:
    if pd.isna(x) or x == "":
        return None
    s = str(x).strip().upper()
    if s in {"TRUE","T","1","YES","Y"}:
        return True
    if s in {"FALSE","F","0","NO","N"}:
        return False
    return None

def load_events(path_csv: str, allow_overlap: bool=False, cluster_k: int=2) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """
    Load events.csv and compute 'event_trading_day' with after-close shifting.
    De-duplicate clustered events ≤ cluster_k trading days apart by keeping the first.
    Returns (events_all, events_primary)
    """
    df = pd.read_csv(path_csv, comment="#")
    assert {"date","title","source","time_utc","after_close","shift_override"}.issubset(df.columns),         "events.csv must have columns: date,title,source,time_utc,after_close,shift_override"
    # Parse date and time_utc
    df["date"] = pd.to_datetime(df["date"], utc=True)
    # time_utc may be empty; parse where present
    def parse_time(x):
        if pd.isna(x) or x=="":
            return pd.NaT
        return pd.to_datetime(x, utc=True, errors="coerce")
    df["time_utc"] = df["time_utc"].apply(parse_time)
    df["after_close"] = df["after_close"].apply(_parse_bool)

    # Define approximate US cash equity close = 16:00 NY time
    close_ny = pd.Timestamp("16:00", tz=NY_TZ).time()

    # Compute initial event day = date (UTC) converted to NY date
    df["date_ny"] = df["date"].dt.tz_convert(NY_TZ).dt.normalize()
    # If time known, use that timestamp in NY
    df["time_ny"] = df["time_utc"].dt.tz_convert(NY_TZ)
    df["ts_ny"] = np.where(df["time_ny"].notna(), df["time_ny"], df["date_ny"])

    # Build a broad trading-day index for shifting decisions
    start = (df["date_ny"].min() - pd.Timedelta(days=10)).strftime("%Y-%m-%d")
    end   = (df["date_ny"].max() + pd.Timedelta(days=10)).strftime("%Y-%m-%d")
    tdays = nyse_trading_days(start, end)

    # Map each timestamp to its trading day (same day if in tdays; else next/prev business day)
    def to_trading_day(ts: pd.Timestamp) -> pd.Timestamp:
        # If ts's date is a trading day, choose that; else next trading day
        day = pd.Timestamp(ts.date(), tz=NY_TZ)
        # tdays is already timezone-aware from pandas_market_calendars
        tdays_norm = tdays.tz_convert(NY_TZ).normalize() if tdays.tz is not None else tdays.tz_localize(NY_TZ).normalize()
        if day.normalize() in tdays_norm:
            return day.normalize()
        # if not a trading day, shift forward to next trading day
        tdays_naive = tdays.tz_localize(None) if tdays.tz is not None else tdays
        idx = np.searchsorted(tdays_naive, pd.Timestamp(day.date()), side="left")
        idx = min(idx, len(tdays)-1)
        result = tdays[idx]
        if result.tz is None:
            result = result.tz_localize("UTC")
        return result.tz_convert(NY_TZ).normalize()

    df["event_trading_day"] = df["ts_ny"].apply(to_trading_day)

    # After-close logic: if explicitly after_close==True,
    # OR time known and time-of-day > close, then shift to next trading day (unless shift_override present)
    def apply_after_close(row):
        if (pd.notna(row.get("shift_override")) and str(row["shift_override"]).strip()!=""):
            # Allow explicit override to any YYYY-MM-DD
            try:
                return pd.to_datetime(str(row["shift_override"]), utc=True).tz_convert(NY_TZ).normalize()
            except Exception:
                pass  # fall back
        shift = False
        if row["after_close"] is True:
            shift = True
        elif pd.notna(row["time_ny"]):
            if row["time_ny"].time() > close_ny:
                shift = True
        if shift:
            # next trading day
            cur = row["event_trading_day"].normalize()
            try:
                tdays_naive = tdays.tz_localize(None) if tdays.tz is not None else tdays
                i = int(np.searchsorted(tdays_naive.normalize(), cur.tz_convert(None), side="right"))
            except Exception:
                i = 0
            i = min(i, len(tdays)-1)
            result = tdays[i]
            if result.tz is None:
                result = result.tz_localize("UTC")
            return result.tz_convert(NY_TZ).normalize()
        return row["event_trading_day"].normalize()

    df["event_trading_day"] = df.apply(apply_after_close, axis=1)

    # Deduplicate clustered events (≤ cluster_k trading days apart): keep first
    df = df.sort_values(["event_trading_day", "date"])
    df["keep_primary"] = True
    if not allow_overlap:
        keep_mask = np.ones(len(df), dtype=bool)
        last_kept_day = None
        for i, day in enumerate(df["event_trading_day"]):
            if last_kept_day is None:
                last_kept_day = day
                continue
            # Count trading days between last kept and current
            diff = np.busday_count(last_kept_day.date(), day.date())
            if diff <= cluster_k:
                keep_mask[i] = False
            else:
                last_kept_day = day
        df["keep_primary"] = keep_mask

    # Output two dataframes
    primary = df[df["keep_primary"]].copy()
    return df, primary
